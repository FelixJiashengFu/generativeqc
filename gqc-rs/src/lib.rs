//! Closed-shell reference and correlated singlet H₂ in the minimal STO-3G basis, in atomic units.
//! Inversion symmetry fixes the occupied orbital to the normalized sum of
//! the two 1s contractions. No SCF iteration or native library is needed.

use std::f64::consts::PI;

// data/basis_pack.json, bases → sto-3g → elements → 1, (exponent, coefficient).
const HYDROGEN: [(f64, f64); 3] = [
    (3.425250914, 0.1543289673),
    (0.6239137298, 0.5353281423),
    (0.1688554040, 0.4446345422),
];

/// F₀(t) = ∫₀¹ exp(-t u²) du. Expand exp[t (1-u²)] to avoid cancellation.
/// For t ≥ 40, extending the integral to infinity costs < exp(-t)/(2t).
fn boys(t: f64) -> f64 {
    if t >= 40.0 {
        return 0.5 * (PI / t).sqrt();
    }
    let mut sum = 1.0;
    let mut term = 1.0;
    for k in 1..=200 {
        term *= 2.0 * t / f64::from(2 * k + 1);
        sum += term;
        if term <= f64::EPSILON * sum {
            break;
        }
    }
    (-t).exp() * sum
}

// One term in the product of two molecular orbitals. The product
// of two Gaussians is itself Gaussian, centered on the internuclear axis.
struct Product {
    p: f64,
    z: f64,
    weight: [f64; 3], // integrated gg, uu and gu products, before MO normalization
}

impl Product {
    fn attraction(&self, nucleus_z: f64) -> f64 {
        let t = self.p * (self.z - nucleus_z).powi(2);
        -2.0 * (self.p / PI).sqrt() * boys(t)
    }

    fn repulsion(&self, other: &Self) -> f64 {
        let rho = self.p * other.p / (self.p + other.p);
        let t = rho * (self.z - other.z).powi(2);
        2.0 * (rho / PI).sqrt() * boys(t)
    }
}

/// Total energies (including 1/R) and enough information to reconstruct the
/// gerade singlet Hamiltonian. The sign of the off-diagonal element uses the
/// same determinant ordering in both doubly occupied configurations.
#[derive(Debug, Clone, Copy)]
pub struct Energies {
    pub rhf: f64,
    pub mp2: f64,
    pub fci: f64,
    pub doubly_excited: f64,
    pub coupling: f64,
    pub orbital_gap: f64,
    pub occupation_u: f64,
}

fn energies(r: f64) -> Energies {
    let nuclei = [-r / 2.0, r / 2.0];
    let primitives: Vec<_> = nuclei
        .iter()
        .enumerate()
        .flat_map(|(i, &z)| HYDROGEN.map(|(a, c)| (z, a, c, if i == 0 { 1.0 } else { -1.0 })))
        .collect();
    let mut norm = [0.0; 2];
    let mut h = [0.0; 2];
    let mut products = Vec::with_capacity(21);
    for (i, &(za, a, ca, sa)) in primitives.iter().enumerate() {
        for (j, &(zb, b, cb, sb)) in primitives[..=i].iter().enumerate() {
            let p = a + b;
            let mu = a * b / p;
            let t = mu * (za - zb).powi(2);
            let overlap = (2.0 * (a * b).sqrt() / p).powf(1.5) * (-t).exp();
            let multiplicity = if i == j { 1.0 } else { 2.0 };
            let weight = multiplicity * ca * cb * overlap;
            // In gu, summing both orderings cancels the cross-centre terms.
            let pair = Product {
                p,
                z: (a * za + b * zb) / p,
                weight: [weight, weight * sa * sb, weight * (sa + sb) / 2.0],
            };
            let kinetic = mu * (3.0 - 2.0 * t);
            let core = kinetic + pair.attraction(nuclei[0]) + pair.attraction(nuclei[1]);
            for k in 0..2 {
                norm[k] += pair.weight[k];
                h[k] += pair.weight[k] * core;
            }
            products.push(pair);
        }
    }
    let [ng, nu] = norm;
    let (hg, hu) = (h[0] / ng, h[1] / nu);
    let mut jgg = 0.0;
    let mut juu = 0.0;
    let mut jgu = 0.0;
    let mut kgu = 0.0;
    for (i, left) in products.iter().enumerate() {
        for (j, right) in products[..=i].iter().enumerate() {
            let multiplicity = if i == j { 1.0 } else { 2.0 };
            let v = multiplicity * left.repulsion(right);
            let (a, b) = (&left.weight, &right.weight);
            jgg += v * a[0] * b[0];
            juu += v * a[1] * b[1];
            jgu += v * (a[0] * b[1] + a[1] * b[0]) / 2.0;
            kgu += v * a[2] * b[2];
        }
    }
    jgg /= ng * ng;
    juu /= nu * nu;
    jgu /= ng * nu;
    kgu /= ng * nu;

    let rhf = 2.0 * hg + jgg + 1.0 / r;
    let doubly_excited = 2.0 * hu + juu + 1.0 / r;
    let orbital_gap = (hu + 2.0 * jgu - kgu) - (hg + jgg);
    let mp2 = rhf - kgu.powi(2) / (2.0 * orbital_gap);
    let delta = doubly_excited - rhf;
    let splitting = delta.hypot(2.0 * kgu);
    // Lower eigenvalue of the even-parity singlet block. A singly excited
    // configuration has odd parity and cannot mix with this ground state.
    let fci = (rhf + doubly_excited - splitting) / 2.0;
    let occupation_u = 1.0 - delta / splitting;
    Energies {
        rhf,
        mp2,
        fci,
        doubly_excited,
        coupling: kgu,
        orbital_gap,
        occupation_u,
    }
}

/// Twice the one-centre one-electron variational energy, in the same basis.
pub fn separated_atoms() -> f64 {
    let (mut h, mut s) = (0.0, 0.0);
    for (a, ca) in HYDROGEN {
        for (b, cb) in HYDROGEN {
            let p = a + b;
            let w = ca * cb * (2.0 * (a * b).sqrt() / p).powf(1.5);
            s += w;
            h += w * (3.0 * a * b / p - 2.0 * (p / PI).sqrt());
        }
    }
    2.0 * h / s
}

/// Ordered samples in Hartree and Hartree/bohr. Each force is on the right H.
#[derive(Debug, Clone, Copy)]
pub struct Comparison {
    pub r_bohr: f64,
    pub energy: Energies,
    pub force: [f64; 3],
}

fn totals(e: Energies) -> [f64; 3] {
    [e.rhf, e.mp2, e.fci]
}

pub fn compare(r: f64) -> Result<Comparison, &'static str> {
    if !(0.60..=8.00).contains(&r) {
        return Err("R must be a finite distance from 0.60 to 8.00 Bohr");
    }
    let h = 0.0005;
    let energy = energies(r);
    if !(energy.orbital_gap > 0.0 && energy.occupation_u.is_finite()) {
        return Err("invalid orbital gap or occupation");
    }
    let [a, b, c, d] = [-2.0, -1.0, 1.0, 2.0].map(|n| totals(energies(r + n * h)));
    let force = std::array::from_fn(|i| ((d[i] - a[i]) - 8.0 * (c[i] - b[i])) / (12.0 * h));
    Ok(Comparison {
        r_bohr: r,
        energy,
        force,
    })
}

/// Minimum of the bound well only. MP2 also turns down unphysically at large R.
pub struct Minimum {
    pub r_bohr: f64,
    pub energy: f64,
    pub curvature: f64,
}

pub fn minima() -> [Minimum; 3] {
    std::array::from_fn(|i| {
        let (mut lo, mut hi) = (1.0, 2.0);
        for _ in 0..42 {
            let mid = 0.5 * (lo + hi);
            if compare(mid).expect("finite well").force[i] > 0.0 {
                lo = mid;
            } else {
                hi = mid;
            }
        }
        let r = (lo + hi) / 2.0;
        let h = 0.002;
        let [a, b, e, c, d] = [-2.0, -1.0, 0.0, 1.0, 2.0].map(|n| totals(energies(r + n * h))[i]);
        let curvature = (16.0 * ((b - e) + (c - e)) - ((a - e) + (d - e))) / (12.0 * h * h);
        Minimum {
            r_bohr: r,
            energy: e,
            curvature,
        }
    })
}

#[derive(Debug, Clone, Copy)]
pub struct Point {
    pub r_bohr: f64,
    pub energy_hartree: f64,
    /// z force on the nucleus at +R/2, in Hartree/Bohr.
    pub force_hartree_per_bohr: f64,
}

/// Return the total energy and the force −dE/dR from a five-point stencil.
/// The supported range covers the interactive example, including its ends.
pub fn evaluate(r: f64) -> Result<Point, &'static str> {
    if !(0.60..=4.00).contains(&r) {
        return Err("R must be a finite distance from 0.60 to 4.00 Bohr");
    }
    let result = compare(r)?;
    Ok(Point {
        r_bohr: r,
        energy_hartree: result.energy.rhf,
        force_hartree_per_bohr: result.force[0],
    })
}
