# Density functionals and electron correlation

Knowing where each electron is found on average still leaves a question. How does the position of one change where we expect to find the other? Even H₂ illustrates the distinction. We can approach electron interactions through the density or through the wavefunction.

## Route one builds an energy from the density

Kohn–Sham density functional theory (DFT) constructs a density $n(\mathbf r)=\sum_i f_i|\phi_i(\mathbf r)|^2$ from occupied orbitals. Alongside the noninteracting kinetic energy, external potential, classical Coulomb energy and nuclear repulsion, we choose an exchange–correlation functional. PBE uses the density and its gradient. The program approximates the integral on a spatial grid.

To probe quadrature sensitivity, hold the method, basis, coordinates and spin fixed while changing the grid. Here `tight` moves PBE exchange–correlation quadrature from the default level 3 to level 4. See [grid options](../../docs/user/ks_options.md).

```python
from generativeqc import Calculator, KsOptions

atoms = [("H", (0.0, 0.0, -0.7)), ("H", (0.0, 0.0, 0.7))]
for options in [KsOptions(), KsOptions(grid_accuracy="tight")]:
    calc = Calculator(
        method="pbe-rks", basis="sto-3g", device="cpu", ks_options=options
    )
    result = calc.singlepoint(atoms, properties=("energy", "forces"))
    print(result.energy, result.forces[1, 2])
```

Compare both energies and both forces to measure sensitivity to this refinement. Close agreement still leaves basis and functional errors.

## Route two adds a second-order correction to RHF

For conventional closed-shell MP2, $i,j$ denote occupied spatial orbitals and $a,b$ denote virtual orbitals. Write $g=(ia|jb)$, $x=(ib|ja)$ and $D=\varepsilon_i+\varepsilon_j-\varepsilon_a-\varepsilon_b$. The [repository equations](../../python/generativeqc_compiler/mp2/equations.py) sum over ordered index tuples, with opposite-spin and same-spin contributions

$$
E_{\mathrm{OS}}=\sum_{ijab}\frac{g^2}{D},
\qquad
E_{\mathrm{SS}}=\sum_{ijab}\frac{g(g-x)}{D}.
$$

H₂/STO-3G has one occupied spatial orbital and one virtual orbital. Hence $g=x$ and the same-spin term vanishes. Continue the PySCF calculation from Chapter 3 to check the sole remaining term.

```python
from pyscf import mp

a = mf.mo_coeff[:, 1]
g = np.einsum("pqrs,p,q,r,s", eri, c, a, c, a)
D = 2 * (mf.mo_energy[0] - mf.mo_energy[1])
print(g, D, g * g / D, mp.MP2(mf).run().e_corr)
```

At 1.4 bohr, $g\approx0.18125791$ and $D\approx-2.49694147$, giving a correction near $-0.01315787$ Hartree. Adding it to the RHF energy gives about $-1.12987220$ Hartree. Perturbation theory can break down for near-zero denominators, a concern for stretched bonds.

## Exercise

Can you switch to coupled cluster and obtain forces by changing only the method name?

**Answer.** First check `calc.capabilities.supported_properties` and explicitly request `("energy", "forces")`. The [restricted method table](../../docs/user/correlated_methods.md) gives energy alone as the default for `rccsd`. The `df-ccsd(t)` selector additionally requires CUDA and an explicit auxiliary basis. CCSD iteratively solves for single and double excitation amplitudes, and (T) adds a noniterative triples correction. A two-electron example cannot test a genuine triple excitation.
