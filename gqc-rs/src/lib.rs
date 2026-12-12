//! Closed-shell H₂ in the minimal STO-3G basis, in atomic units.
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

// One term in the square of the unnormalized bonding orbital. The product
// of two Gaussians is itself Gaussian, centered on the internuclear axis.
struct Product {
    p: f64,
    z: f64,
    weight: f64, // integrated product, including both contraction coefficients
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

fn energy(r: f64) -> f64 {
    let nuclei = [-r / 2.0, r / 2.0];
    let primitives: Vec<_> = nuclei
        .iter()
        .flat_map(|&z| HYDROGEN.map(|(a, c)| (z, a, c)))
        .collect();

    let mut norm_squared = 0.0;
    let mut one_body = 0.0;
    let mut products = Vec::with_capacity(21);
    for (i, &(za, a, ca)) in primitives.iter().enumerate() {
        for (j, &(zb, b, cb)) in primitives[..=i].iter().enumerate() {
            let p = a + b;
            let mu = a * b / p;
            let t = mu * (za - zb).powi(2);
            let overlap = (2.0 * (a * b).sqrt() / p).powf(1.5) * (-t).exp();
            let multiplicity = if i == j { 1.0 } else { 2.0 };
            let pair = Product {
                p,
                z: (a * za + b * zb) / p,
                weight: multiplicity * ca * cb * overlap,
            };
            norm_squared += pair.weight;
            let kinetic = mu * (3.0 - 2.0 * t);
            one_body +=
                pair.weight * (kinetic + pair.attraction(nuclei[0]) + pair.attraction(nuclei[1]));
            products.push(pair);
        }
    }

    // One alpha and one beta electron occupy the same spatial orbital.
    // Their Coulomb repulsion enters exactly once.
    let mut coulomb = 0.0;
    for (i, left) in products.iter().enumerate() {
        for (j, right) in products[..=i].iter().enumerate() {
            let multiplicity = if i == j { 1.0 } else { 2.0 };
            coulomb += multiplicity * left.weight * right.weight * left.repulsion(right);
        }
    }
    2.0 * one_body / norm_squared + coulomb / norm_squared.powi(2) + 1.0 / r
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
    let h = 0.0005;
    let inner = energy(r + h) - energy(r - h);
    let outer = energy(r + 2.0 * h) - energy(r - 2.0 * h);
    Ok(Point {
        r_bohr: r,
        energy_hartree: energy(r),
        force_hartree_per_bohr: (outer - 8.0 * inner) / (12.0 * h),
    })
}
