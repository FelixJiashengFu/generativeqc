use gqc_h2::{compare, evaluate, minima, separated_atoms};
use std::process::Command;

#[test]
fn singlet_sector_matches_unrestricted_configuration_space() {
    // PySCF CASCI(2,2) and MP2 analytic gradients with the same normalized AOs.
    for (r, mp, fci, f_mp, f_ci, nu) in [
        (
            0.6,
            -0.6743856209658264,
            -0.6765108086077938,
            2.0915370165345633,
            2.094770685483108,
            0.005216819628785094,
        ),
        (
            1.4,
            -1.1298721952219788,
            -1.1372759437826967,
            -0.016093900693719077,
            -0.005292214817695373,
            0.025409590492543738,
        ),
        (
            3.0,
            -0.9368590488523977,
            -0.9851568255248055,
            -0.1118858696587555,
            -0.07235160919304331,
            0.3057586113031464,
        ),
        (
            8.0,
            -1.0264342484799798,
            -0.9331663834148589,
            0.06832277390118924,
            -6.496898538755486e-6,
            0.9948272710254298,
        ),
    ] {
        let point = compare(r).unwrap();
        let e = point.energy;
        assert!((e.mp2 - mp).abs() < 2e-10);
        assert!((e.fci - fci).abs() < 2e-10);
        assert!((point.force[1] - f_mp).abs() < 2e-9);
        assert!((point.force[2] - f_ci).abs() < 2e-9);
        assert!((e.occupation_u - nu).abs() < 2e-9);
    }
    assert!((separated_atoms() + 0.9331637007569724).abs() < 2e-10);
}

#[test]
fn the_mp2_curve_falls_below_fci_but_rhf_obeys_the_variational_bound() {
    let mut n = 0.0;
    for i in 60..=800 {
        let r = f64::from(i) / 100.0;
        let x = compare(r).unwrap();
        let e = x.energy;
        assert!(e.fci < e.rhf && e.orbital_gap > 0.0);
        assert!(e.occupation_u > n && e.occupation_u < 1.0);
        n = e.occupation_u;
        assert!(((e.rhf - e.fci) * (e.doubly_excited - e.fci) - e.coupling.powi(2)).abs() < 1e-12);
        if r <= 4.0 {
            let y = evaluate(r).unwrap();
            assert_eq!(
                (e.rhf, x.force[0]),
                (y.energy_hartree, y.force_hartree_per_bohr)
            );
        }
    }
    let stretched = compare(8.0).unwrap();
    assert!(stretched.energy.mp2 < stretched.energy.fci);
    assert!(stretched.force[1] > 0.0 && stretched.force[2] < 0.0);
}

#[test]
fn wells_have_positive_curvature_and_zero_force() {
    let wells = minima();
    for (i, expected) in [0.572934341, 0.524678206, 0.477097674].iter().enumerate() {
        let well = &wells[i];
        assert!(well.r_bohr > 1.0 && well.r_bohr < 2.0);
        assert!(compare(well.r_bohr).unwrap().force[i].abs() < 2e-9);
        assert!((well.curvature - expected).abs() < 1e-7);
    }
}

#[test]
fn cli_comparison_has_bounded_inputs_and_a_stable_schema() {
    let run = |args: &[&str]| {
        Command::new(env!("CARGO_BIN_EXE_gqc-h2"))
            .args(args)
            .output()
            .unwrap()
    };
    for bad in [
        vec!["compare", "nan"],
        vec!["compare", "0.59"],
        vec!["compare", "8.001"],
        vec!["compare", "1", "2"],
        vec!["minima", "1"],
    ] {
        let invalid = run(&bad);
        assert!(!invalid.status.success() && invalid.stdout.is_empty());
    }
    let scan = String::from_utf8(run(&["compare"]).stdout).unwrap();
    let one = String::from_utf8(run(&["compare", "1.40"]).stdout).unwrap();
    assert_eq!(scan.lines().count(), 742);
    assert!(scan.lines().all(|line| line.split(',').count() == 11));
    assert_eq!(scan.lines().nth(81), one.lines().nth(1));
    assert_eq!(
        String::from_utf8(run(&["minima"]).stdout)
            .unwrap()
            .lines()
            .count(),
        4
    );
}
