use gqc_h2::evaluate;
use std::{
    env,
    io::{self, Write},
    process::ExitCode,
};

const USAGE: &str = "Usage: gqc-h2 <R_bohr|scan>
  R_bohr  H-H distance, 0.60 to 4.00 Bohr
  scan    CSV at 0.01 Bohr intervals, including both endpoints
  Force is the z component on the atom at +R/2.";

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args().skip(1);
    let arg = args.next().ok_or(USAGE)?;
    if args.next().is_some() {
        return Err(USAGE.into());
    }
    if matches!(arg.as_str(), "--help" | "-h") {
        println!("{USAGE}");
        return Ok(());
    }
    let points = if arg == "scan" {
        (60..=400)
            .map(|i| evaluate(f64::from(i) / 100.0))
            .collect::<Result<Vec<_>, _>>()?
    } else {
        vec![evaluate(arg.parse().map_err(|_| USAGE)?)?]
    };
    let mut out = io::BufWriter::new(io::stdout().lock());
    writeln!(out, "r_bohr,energy_hartree,force_hartree_per_bohr")?;
    for point in points {
        writeln!(
            out,
            "{},{:.14},{:.14}",
            point.r_bohr, point.energy_hartree, point.force_hartree_per_bohr
        )?;
    }
    out.flush()?;
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(err) => {
            eprintln!("{err}");
            ExitCode::FAILURE
        }
    }
}
