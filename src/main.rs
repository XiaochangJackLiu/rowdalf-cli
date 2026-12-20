mod reader_probe;

use rowdalf::{Approved, Command, Failure, Field, Request, serve_once};
use std::{io, process::ExitCode};

fn synthetic_catalog(request: &Request) -> Result<Approved, Failure> {
    match &request.command {
        Command::Discover {} => Ok(Approved::Discovery {
            datasets: vec!["demo/TA".into()],
        }),
        Command::Describe { dataset } if dataset == "demo/TA" => Ok(Approved::Description {
            fields: vec![Field {
                name: "ARMCD".into(),
                data_type: "string".into(),
                label: Some("Planned Arm Code".into()),
            }],
        }),
        _ => Err(Failure::Denied),
    }
}

fn main() -> ExitCode {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let synthetic = match args.as_slice() {
        [mode] if mode == "verify-fixtures" => return reader_probe::run(),
        [mode] if mode == "contract" => false,
        [mode, scope] if mode == "contract" && scope == "--synthetic-catalog" => true,
        _ => {
            use std::io::Write;
            let out = io::stdout();
            return ExitCode::from(
                if writeln!(out.lock(), r#"{{"version":1,"error":"invalid_request"}}"#).is_ok() {
                    2
                } else {
                    1
                },
            );
        }
    };
    let code = serve_once(io::stdin().lock(), io::stdout().lock(), |req| {
        if synthetic {
            synthetic_catalog(req)
        } else {
            Err(Failure::Denied)
        }
    });
    ExitCode::from(code.unwrap_or(1))
}
