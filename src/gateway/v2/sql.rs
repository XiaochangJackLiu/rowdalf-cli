//! Consume only the nonrecursive subset of sqlparser that we support.
//! Never walk arbitrary expressions or send any SQL to a database.
use super::{Failure::*, Result, Step};
use crate::{Equality, Scalar};
use sqlparser::{
    dialect::AnsiDialect,
    keywords::Keyword,
    parser::Parser,
    tokenizer::{Token, Tokenizer, Whitespace},
};

fn identifier(p: &mut Parser<'_>) -> Result<String> {
    let name = match p.peek_token().token {
        Token::Word(w)
            if w.quote_style.is_none()
                && matches!(
                    w.keyword,
                    Keyword::SELECT
                        | Keyword::FROM
                        | Keyword::WHERE
                        | Keyword::DISTINCT
                        | Keyword::AND
                        | Keyword::OR
                        | Keyword::ORDER
                        | Keyword::BY
                        | Keyword::ASC
                        | Keyword::DESC
                        | Keyword::NULL
                        | Keyword::TRUE
                        | Keyword::FALSE
                ) =>
        {
            return Err(Syntax);
        }
        Token::Word(_) => p.parse_identifier().map_err(|_| Syntax)?.value,
        Token::SingleQuotedString(_) => return Err(Prohibited),
        Token::Mul | Token::LParen => return Err(Unsupported),
        _ => return Err(Syntax),
    };
    if name.is_empty()
        || name.len() > 100
        || !name
            .bytes()
            .enumerate()
            .all(|(i, b)| b == b'_' || b.is_ascii_alphabetic() || (i != 0 && b.is_ascii_digit()))
    {
        return Err(Prohibited);
    }
    Ok(name)
}

fn fields(p: &mut Parser<'_>, sort: bool) -> Result<Vec<String>> {
    let mut names = Vec::new();
    loop {
        let name = identifier(p)?;
        if names.len() >= 16 || names.contains(&name) {
            return Err(Unsupported);
        }
        names.push(name);
        if sort {
            let _ = p.parse_keyword(Keyword::ASC);
        }
        if !p.consume_token(&Token::Comma) {
            return Ok(names);
        }
    }
}

fn scalar(p: &mut Parser<'_>) -> Result<Scalar> {
    let negative = p.consume_token(&Token::Minus);
    match p.next_token().token {
        Token::SingleQuotedString(text) if !negative => Ok(Scalar::Text(text)),
        Token::Number(mut digits, false) => {
            if negative {
                digits.insert(0, '-');
            }
            // Preserve integers exactly. serde_json otherwise falls back to
            // f64 for overflowing integer literals.
            if !digits.contains(['.', 'E', 'e'])
                && digits.parse::<i64>().is_err()
                && digits.parse::<u64>().is_err()
            {
                return Err(Unsupported);
            }
            let n = digits.parse().map_err(|_| Syntax)?;
            Ok(Scalar::Number(n))
        }
        Token::Word(w) if !negative && w.quote_style.is_none() => match w.keyword {
            Keyword::TRUE => Ok(Scalar::Boolean(true)),
            Keyword::FALSE => Ok(Scalar::Boolean(false)),
            _ => Err(Unsupported),
        },
        _ => Err(Syntax),
    }
}

pub(super) fn parse(sql: &str) -> Result<(String, Step)> {
    if sql.contains('\0') {
        return Err(Syntax);
    }
    let dialect = AnsiDialect {};
    let mut tokens = Tokenizer::new(&dialect, sql)
        .tokenize()
        .map_err(|_| Syntax)?;
    tokens.retain(|t| {
        !matches!(
            t,
            Token::Whitespace(Whitespace::Space | Whitespace::Tab | Whitespace::Newline)
        )
    });
    if tokens.last() == Some(&Token::SemiColon) {
        tokens.pop();
    }
    if tokens
        .iter()
        .any(|t| matches!(t, Token::SemiColon | Token::Whitespace(_)))
    {
        return Err(Prohibited);
    }
    let mut p = Parser::new(&dialect).with_tokens(tokens);
    if !p.parse_keyword(Keyword::SELECT) {
        return Err(match p.peek_token().token {
            Token::Word(w) if w.keyword != Keyword::NoKeyword => Prohibited,
            _ => Syntax,
        });
    }
    let distinct = p.parse_keyword(Keyword::DISTINCT);
    let columns = fields(&mut p, false)?;
    if !p.parse_keyword(Keyword::FROM) {
        return Err(match p.peek_token().token {
            Token::EOF => Syntax,
            Token::Word(w) if w.keyword == Keyword::INTO => Prohibited,
            _ => Unsupported,
        });
    }
    let source = identifier(&mut p)?;
    if matches!(p.peek_token().token, Token::LParen | Token::Period) {
        return Err(Prohibited);
    }
    let mut predicates = Vec::new();
    if p.parse_keyword(Keyword::WHERE) {
        loop {
            if predicates.len() >= 32 {
                return Err(Unsupported);
            }
            let column = identifier(&mut p)?;
            if !p.consume_token(&Token::Eq) {
                return Err(if p.peek_token().token == Token::EOF {
                    Syntax
                } else {
                    Unsupported
                });
            }
            predicates.push(Equality {
                column,
                value: scalar(&mut p)?,
            });
            if !p.parse_keyword(Keyword::AND) {
                break;
            }
        }
    }
    let mut order = if p.parse_keyword(Keyword::ORDER) {
        p.expect_keyword(Keyword::BY).map_err(|_| Syntax)?;
        fields(&mut p, true)?
    } else {
        Vec::new()
    };
    if p.peek_token().token != Token::EOF || order.iter().any(|n| !columns.contains(n)) {
        return Err(Unsupported);
    }
    for name in &columns {
        if !order.contains(name) {
            order.push(name.clone());
        }
    }
    Ok((
        source,
        Step {
            columns,
            predicates,
            distinct,
            order,
        },
    ))
}
