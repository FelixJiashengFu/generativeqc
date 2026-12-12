# Self-consistency and the RHF energy budget

The mean field felt by an electron depends on where the other electrons are. Their distribution in turn depends on the orbitals of that field. Hartree–Fock handles this circular dependence with a self-consistent field (SCF) iteration.

## From density to new orbitals

Collect the doubly occupied spatial orbitals in $C_{\mathrm{occ}}$. For real orbitals the spin-summed density matrix is $P=2 C_{\mathrm{occ}} C_{\mathrm{occ}}^\mathsf{T}$. One update involves three steps.

1. Given $P$, combine the kinetic and electron–nuclear terms in $h$ with Coulomb and exchange contributions to form $F=h+J[P]-K[P]/2$.
2. Solve $FC=SC\varepsilon$. Here $S$ is the full overlap matrix and the orbitals obey $C^\mathsf{T}SC=I$.
3. Occupy orbitals for the chosen state, update $P$ and check changes in energy and density together with any required residuals. Repeat until the criteria are satisfied.

In minimal-basis H₂, symmetry already fixes the shape of the bonding orbital. With the coefficients from the previous chapter all four entries of $P$ are about 0.602657. Using 1 on the diagonal of $S$ and 0.659318 off the diagonal gives $\mathrm{Tr}(PS)\approx2$, exactly the expected electron count. Orbital mixing in larger molecules usually requires more work.

## Count the electron pair once

H₂ has one doubly occupied orbital $g$. Define

$$
J_{gg}=(gg|gg)=\iint
\frac{|\phi_g(\mathbf r_1)|^2|\phi_g(\mathbf r_2)|^2}
{|\mathbf r_1-\mathbf r_2|}
\,d\mathbf r_1\,d\mathbf r_2.
$$

The orbital energy $\varepsilon_g=h_{gg}+J_{gg}$ already includes the mean repulsion from the other electron. Adding both orbital energies counts that pair twice. Keep one copy of the repulsion and include the repulsion between the two protons.

$$
E_{\mathrm{RHF}}=2h_{gg}+J_{gg}+\frac{1}{R}.
$$

At $R=1.4$ bohr these terms are approximately $-2.5055941252$, $+0.6745940858$ and $+0.7142857143$ Hartree. Summing before rounding gives $-1.1167143252$ Hartree, within the tolerance of the [native regression test](../../tests/native/test_rhf.cpp).

## Independent calculation

This optional check uses PySCF 2.13.0 with the repository's hydrogen basis. It runs independently of GenerativeQC. Run it from the repository root and keep `mf` and `mol` for the next two chapters.

```python
import json
from pathlib import Path

import numpy as np
from pyscf import gto, scf

pack = json.loads(Path("data/basis_pack.json").read_text())
s = pack["bases"]["sto-3g"]["elements"]["1"][0]
pairs = zip(s["exponents"], s["coefficients"], strict=True)
basis = {"H": [[0, *[[float(a), float(c)] for a, c in pairs]]]}
mol = gto.M(atom="H 0 0 -0.7; H 0 0 0.7", unit="Bohr", basis=basis, verbose=0)
mf = scf.RHF(mol).run(conv_tol=1e-13)
assert mf.converged
c = mf.mo_coeff[:, 0]
eri = mol.intor("int2e")
J = np.einsum("pqrs,p,q,r,s", eri, c, c, c, c)
print(2 * (c @ mf.get_hcore() @ c), J, mol.energy_nuc(), mf.e_tot)
```

## Exercise

If the basis, state and geometry stay fixed, will tightening SCF convergence recover all electron correlation?

**Answer.** No. A tighter tolerance solves the same equations more precisely. RHF still uses a single determinant. See [SCF theory](../../docs/learn/hf-and-scf.md) and [Coulomb and exchange construction](../../docs/developer/fock_build.md).
