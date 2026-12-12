# H₂ teaching model and the correlated singlet well

Status: implemented
Date: 2026-12-12

## Problem

The study edition previously displayed a single RHF branch with an artificial
dissociation limit. The minimum of a sampled table also depends on grid spacing.

## Decision

Use the normalized symmetric and antisymmetric contractions of the repository's
STO-3G hydrogen shell. In this two-electron, two-orbital problem the even
singlet block contains just the two paired determinants. Its lower eigenvalue is
the finite-basis ground-state FCI energy. The MP2 denominator instead uses the
RHF orbital gap. Keep the full signed MP2 curve even where it violates a
variational bound. Preserve the original 341-point RHF CSV and add a separate
741-point comparison. These computations remain outside all production paths.

## Invariants and evidence

Use the analytical Gaussian integrals in gqc-rs. Constrain distances to the
documented interval. Forces on the right H use a five-point stencil with
h = 0.0005 bohr. A separate 0.002 bohr five-point second derivative at each
local minimum supplies a harmonic force constant. Use bisection inside [1,2]
bohr to select the physical well, independently of the MP2 tail.

Run gqc-rs/check_correlation.py against regenerated minima and comparison CSVs.
It checks every geometry against PySCF RHF, MP2 and full-space CASCI(2,2),
including analytic gradients, the RHF gap and the projected 1-RDM. Energy
and right-force tolerances are 2e-10 Hartree and 2e-9 Hartree/bohr. Each
minimum must have an analytic force below that threshold and a positive
curvature within 1e-7 Hartree/bohr² of the independent force slope.

## Limitations

Changing the molecule, charge, parity, spin, or orbital space would invalidate
the two-state argument. Atomic isotope masses affect only the reduced mass in
the harmonic estimate. This teaching model makes no prediction of measured
intensities, anharmonic transitions or reaction energies outside this system.
