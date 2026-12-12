use gqc_h2::{compare, evaluate, minima, separated_atoms, Comparison};
use std::{
    env,
    io::{self, Write},
    process::ExitCode,
};

const USAGE: &str = "Usage: gqc-h2 <R_bohr|scan|compare [R_bohr]|minima>
  R_bohr  H-H distance, 0.60 to 4.00 Bohr
  scan    CSV at 0.01 Bohr intervals, including both endpoints
  compare  RHF, MP2 and FCI over 0.60 to 8.00 Bohr or at a supplied R
  minima   near-equilibrium roots and potential curvatures (atomic units)
  Force is the z component on the atom at +R/2.";

fn write_comparison(out: &mut impl Write, row: Comparison) -> io::Result<()> {
    let e = row.energy;
    let [fr, fm, ff] = row.force;
    writeln!(
        out,
        "{},{:.14},{:.14},{:.14},{:.14},{:.14},{:.14},{:.14},{:.14},{:.14},{:.14}",
        row.r_bohr,
        e.rhf,
        e.mp2,
        e.fci,
        fr,
        fm,
        ff,
        e.doubly_excited,
        e.coupling,
        e.orbital_gap,
        e.occupation_u
    )
}

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args().skip(1);
    let arg = args.next().ok_or(USAGE)?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    if arg == "compare" {
        let single = args
            .next()
            .map(|value| compare(value.parse().map_err(|_| USAGE)?))
            .transpose()?;
        if args.next().is_some() {
            return Err(USAGE.into());
        }
        writeln!(out,"r_bohr,rhf_eh,mp2_eh,fci_eh,rhf_force_au,mp2_force_au,fci_force_au,u2_eh,coupling_eh,gap_eh,fci_occupation_u")?;
        if let Some(row) = single {
            write_comparison(&mut out, row)?;
        } else {
            for i in 60..=800 {
                write_comparison(&mut out, compare(f64::from(i) / 100.0)?)?;
            }
        }
        out.flush()?;
        return Ok(());
    }
    if args.next().is_some() {
        return Err(USAGE.into());
    }
    if matches!(arg.as_str(), "--help" | "-h") {
        println!("{USAGE}");
        return Ok(());
    }
    if arg == "minima" {
        writeln!(out, "method,r_bohr,energy_eh,curvature_au,two_atoms_eh")?;
        for (name, m) in ["RHF", "MP2", "FCI"].into_iter().zip(minima()) {
            writeln!(
                out,
                "{},{:.12},{:.14},{:.12},{:.14}",
                name,
                m.r_bohr,
                m.energy,
                m.curvature,
                separated_atoms()
            )?;
        }
        out.flush()?;
        return Ok(());
    }
    let points = if arg == "scan" {
        (60..=400)
            .map(|i| evaluate(f64::from(i) / 100.0))
            .collect::<Result<Vec<_>, _>>()?
    } else {
        vec![evaluate(arg.parse().map_err(|_| USAGE)?)?]
    };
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
