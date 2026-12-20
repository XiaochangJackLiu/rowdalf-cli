use std::{io, process::ExitCode};

fn main() -> ExitCode {
    ExitCode::from(rowdalf::gateway::cli(
        std::env::args_os().skip(1).collect(),
        io::stdin().lock(),
        io::stdout().lock(),
    ))
}
