# Predicting H₂, HD and D₂ vibrations from curvature

Replace one hydrogen atom by deuterium. Its nuclear charge stays the same while its mass nearly doubles. How much does the vibration slow down? Hold the electronic potential fixed and vary only the masses. All frequencies below are harmonic estimates.

## Locate the zero of the force

[Chapter 4](04-forces_en.md) brackets a minimum with neighboring grid points. The [Rust solver](../../gqc-rs/src/lib.rs) bisects the force between 1 and 2 bohr to find the local equilibrium distance $R_e$ of the bound well. It estimates $k=E''(R_e)$ using a five-point stencil with a 0.002 bohr step. Positive curvature indicates a local minimum along the bond.

$$
E(R)\approx E(R_e)+\frac12 k(R-R_e)^2.
$$

| Method | $R_e$ / bohr | $k$ / Hartree bohr⁻² |
|---|---:|---:|
| RHF | 1.34591936 | 0.57293433 |
| MP2 | 1.36767717 | 0.52467820 |
| FCI | 1.38869402 | 0.47709767 |

All three calculations use STO-3G. The [independent check](../../gqc-rs/check_correlation.py) evaluates the analytic force at each minimum, then estimates curvature from two forces 0.0002 bohr apart. A stiffer well gives a larger restoring force for the same small displacement.

## From two masses to one vibrational coordinate

Set $R=z_B-z_A$ and keep the center of mass fixed. The displacements satisfy $m_A\delta z_A+m_B\delta z_B=0$ and $\delta z_B-\delta z_A=\delta R$. Substituting into the kinetic energy gives

$$
T=\tfrac12\mu\dot R^2,\qquad \mu=\frac{m_A m_B}{m_A+m_B}.
$$

The angular frequency is $\omega=\sqrt{k/\mu}$. In atomic units $\hbar=1$, so the vibrational quantum has numerical value $\omega$ and the zero-point energy is $\omega/2$ Hartree. Convert the reduced mass from u to electron masses before taking the square root. The example uses [NIST neutral isotope masses](https://physics.nist.gov/cgi-bin/Compositions/stand_alone.pl?ele=H) and [2022 CODATA conversions](https://physics.nist.gov/cuu/Constants/Table/allascii.txt).

```python
from math import sqrt

H, D = 1.00782503223, 2.01410177812
electron_mass_u = 5.485799090441e-4
hartree_to_cm = 219474.63136314
k = 0.47709766654
for name, m1, m2 in [("H2", H, H), ("HD", H, D), ("D2", D, D)]:
    mu_u = m1 * m2 / (m1 + m2)
    quantum = sqrt(k * electron_mass_u / mu_u)
    print(name, round(quantum * hartree_to_cm, 2), quantum / 2)
```

The FCI/STO-3G estimates are 5001.85, 4332.28 and 3538.20 cm⁻¹ for H₂, HD and D₂. The native workbench uses average atomic weights, so its H₂ result differs slightly even at a matching electronic level. These estimates omit anharmonicity, nonadiabatic corrections and empirical scaling. They predict neither measured fundamentals nor IR intensities.

## Exercise

Why does replacing only one hydrogen give a frequency ratio larger than $1/\sqrt{2}$? Which atom should move farther in HD?

**Answer.** Approximating $m_D=2m_H$ gives $\mu_{HH}=m_H/2$ and $\mu_{HD}=2m_H/3$. The frequency ratio is about $\sqrt{3}/2$. Fixing the center of mass makes the lighter atom move about twice as far as the heavier one. Replacing both gives D₂ a frequency close to $1/\sqrt{2}$ of the H₂ value.
