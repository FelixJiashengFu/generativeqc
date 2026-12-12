# Which curve can we trust as H₂ dissociates?

Stretch neutral singlet H₂ from 1.40 to 8.00 bohr without changing its STO-3G basis. RHF and MP2 both predict a minimum near the bonded geometry. Farther out, MP2 drops below full configuration interaction (FCI) in the same basis. To understand why, separate the space of available orbitals from the space of allowed electron configurations.

## Two configurations suffice here

Use the bonding $g$ and antibonding $u$ orbitals from [chapter 2](02-basis_en.md). Inversion leaves the former unchanged and reverses the latter. A singly excited $gu$ configuration has odd parity and cannot mix with the even ground state. The even singlet block therefore contains the two doubly occupied determinants $|g^2\rangle$ and $|u^2\rangle$.

For real orbitals in chemists’ notation, set $A=2h_{gg}+(gg|gg)+1/R$ and $B=2h_{uu}+(uu|uu)+1/R$. In the determinant phase convention used in the [solver](../../gqc-rs/src/lib.rs), the coupling is $K=(gu|gu)$. Both diagonal elements include nuclear repulsion.

$$
H=\begin{pmatrix}A&K\\K&B\end{pmatrix},\qquad
E_-=\frac{A+B-\sqrt{(B-A)^2+4K^2}}{2}.
$$

RHF occupies only $|g^2\rangle$, giving total energy $A$. The lower eigenvalue $E_-$ includes mixing with the second configuration and is the ground-state FCI total energy in this basis. Enlarging the basis still changes the answer.

## Why can an antibonding orbital have a fractional occupation?

Let the lower eigenvector be $(c_g,c_u)$. The two determinants differ by two spin orbitals. The one-particle density matrix is therefore diagonal in this orbital basis. Its eigenvalues are

$$
n_u=2|c_u|^2=1-\frac{B-A}{\sqrt{(B-A)^2+4K^2}},\quad n_g=2-n_u.
$$

At 1.40 bohr, $n_u$ is about 0.02541. At 8.00 bohr it reaches 0.99483. Expand the molecular orbitals into their atomic 1s functions. In the separated limit, the ionic terms with both electrons on the same atom cancel in $|g^2\rangle-|u^2\rangle$. A single RHF determinant cannot achieve this cancellation. The fractional occupations describe the reduced density of a pure state at zero temperature.

This standalone NumPy calculation diagonalizes the matrix at 1.40 bohr. Try entering matrix elements from a different geometry in the interactive comparison.

```python
import numpy as np

A = -1.11671432517577
B = 0.46057644652389
K = 0.18125791414359
levels, vectors = np.linalg.eigh([[A, K], [K, B]])
print(levels[0], 2 * vectors[1, 0] ** 2)
assert abs(levels[0] + 1.13727594378270) < 2e-10
assert abs(2 * vectors[1, 0] ** 2 - 0.02540959049) < 2e-9
```

## Why does MP2 turn down?

The expression in [chapter 5](05-methods_en.md) becomes $E_{\mathrm{MP2}}=A-K^2/(2\Delta)$ with the RHF orbital gap $\Delta=\varepsilon_u-\varepsilon_g$. This gap is distinct from the diagonal difference $B-A$. Stretching the bond shrinks the denominator, making the correction too large. MP2 has no variational upper-bound guarantee.

| Separation / bohr | RHF / Hartree | MP2 / Hartree | FCI / Hartree |
|---:|---:|---:|---:|
| 1.40 | −1.11671433 | −1.12987220 | −1.13727594 |
| 4.00 | −0.76108225 | −0.86270959 | −0.94377847 |
| 8.00 | −0.61003890 | −1.02643425 | −0.93316638 |

Twice the isolated hydrogen energy with these basis functions is −0.93316370 Hartree. FCI approaches this finite-basis limit at 8.00 bohr. At that point the right nucleus feels about +0.06832 Hartree/bohr in MP2 but −0.00000650 Hartree/bohr in FCI.

## Exercise

What changes when the sign of $K$ is reversed? What happens if you set $K=0$?

**Answer.** A sign reversal changes the phase convention of one determinant. The energy and occupations remain unchanged. With zero coupling and $A<B$, the lower energy is simply $A$ and $n_u=0$. See the [Strasbourg two-configuration exercise](https://lcqs.unistra.fr/wordpress/wp-content/uploads/dlm_uploads/2023/09/tutorial_h2_min_basis_dissociation_with_solution.pdf), [PySCF FCI guide](https://pyscf.org/user/ci.html) and the [pointwise reference check](../../gqc-rs/check_correlation.py).
