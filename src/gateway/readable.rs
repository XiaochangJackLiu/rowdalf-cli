//! Short spellings compile to the exact same audited data protocol.
//! Project content arrives via stdin. Never open a caller-supplied path.
use serde_json::{Value, json};
use std::{ffi::OsString, io::Read};
pub(super) fn request(args: &[OsString], input: impl Read) -> Option<Vec<u8>> {
    let args = args
        .iter()
        .map(|s| s.to_str())
        .collect::<Option<Vec<_>>>()?;
    let command = match args.as_slice() {
        [op @ ("inventory" | "discover")] => json!({"op":op}),
        [op @ ("initialize" | "refresh"), base, epoch, datasets @ ..] => {
            json!({"op":op,"base":base.parse::<u64>().ok()?,"epoch":epoch.parse::<u64>().ok()?,"datasets":datasets})
        }
        ["apply", base, epoch] => {
            let mut project = String::new();
            input
                .take(crate::REQUEST_LIMIT + 1)
                .read_to_string(&mut project)
                .ok()?;
            json!({"op":"apply","base":base.parse::<u64>().ok()?,"epoch":epoch.parse::<u64>().ok()?,"project":project})
        }
        ["describe", dataset] => json!({"op":"describe","dataset":dataset}),
        ["explain", dataset, field] => json!({"op":"explain","dataset":dataset,"field":field}),
        ["lookup", role] => json!({"op":"lookup","role":role}),
        [
            op @ ("query" | "validate"),
            dataset,
            column,
            literal,
            columns @ ..,
        ] if !columns.is_empty() => {
            let value: Value = serde_json::from_str(literal).ok()?;
            json!({"op":op,"dataset":dataset,"equals":{"column":column,"value":value},"columns":columns})
        }
        _ => return None,
    };
    Some(
        json!({"version":1,"command":command})
            .to_string()
            .into_bytes(),
    )
}
