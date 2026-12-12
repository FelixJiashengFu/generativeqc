use gqc_h2::evaluate;
use std::process::Command;

#[test]
fn matches_bundled_sdk_reference() {
    // Same point, constants and tolerances as tests/native/test_basis_catalog_sdk.cpp.
    let point = evaluate(1.4).unwrap();
    assert!((point.energy_hartree + 1.1167143251757694).abs() < 2e-10);
    assert!((point.force_hartree_per_bohr + 0.028454057162517143).abs() < 2e-9);
}

#[test]
fn matches_independent_energies_and_gradients() {
    // PySCF 2.13.0, see check_pyscf.py. Include both limits of the public range.
    for (r, energy, force) in [
        (0.60, -0.6682564092432381, 2.086108440192716),
        (1.00, -1.065999461556569, 0.3650434982275792),
        (1.35, -1.1175011357098197, -0.002322744937751864),
        (2.00, -1.0491709025712677, -0.1580194714028021),
        (4.00, -0.7610822475271615, -0.09722427817356127),
    ] {
        let point = evaluate(r).unwrap();
        assert!((point.energy_hartree - energy).abs() < 2e-10, "E at R={r}");
        assert!(
            (point.force_hartree_per_bohr - force).abs() < 2e-9,
            "F at R={r}"
        );
    }
}

fn cli(args: &[&str]) -> std::process::Output {
    Command::new(env!("CARGO_BIN_EXE_gqc-h2"))
        .args(args)
        .output()
        .unwrap()
}

#[test]
fn rejects_bad_input_without_partial_csv() {
    for args in [
        &[][..],
        &["1.0", "1.1"],
        &["NaN"],
        &["inf"],
        &["-1"],
        &["0.59"],
        &["4.01"],
        &["a"],
    ] {
        let output = cli(args);
        assert!(!output.status.success(), "accepted {args:?}");
        assert!(output.stdout.is_empty());
        assert!(!output.stderr.is_empty());
    }
}

#[test]
fn scan_covers_all_distances_and_agrees_with_single_point() {
    let scan = cli(&["scan"]);
    let single = cli(&["1.4"]);
    assert!(scan.status.success() && single.status.success());
    let header = "r_bohr,energy_hartree,force_hartree_per_bohr";
    let csv = String::from_utf8(scan.stdout).unwrap();
    let mut lines = csv.lines();
    assert_eq!(lines.next(), Some(header));
    for i in 60..=400 {
        let row = lines.next().unwrap();
        let values: Vec<f64> = row.split(',').map(|n| n.parse().unwrap()).collect();
        assert_eq!(values.len(), 3);
        assert_eq!(values[0], f64::from(i) / 100.0);
        assert!(values.iter().all(|x| x.is_finite()));
        if i == 140 {
            assert_eq!(single.stdout, format!("{header}\n{row}\n").as_bytes());
        }
    }
    assert_eq!(lines.next(), None);
}
