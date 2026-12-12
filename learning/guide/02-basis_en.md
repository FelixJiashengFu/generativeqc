# From Gaussian functions to molecular orbitals

Why does STO-3G give only two spatial molecular orbitals for H₂? Count primitives, contracted functions and molecular orbitals separately.

## Read one basis record

Follow `bases → sto-3g → elements → 1` in the [basis data](../../data/basis_pack.json) to find hydrogen. Zero angular momentum denotes a spherically symmetric $s$ function. On each hydrogen nucleus $A$, three primitive Gaussians combine in fixed proportions to make one contracted function.

| Primitive | Exponent $\alpha_p$ ($\mathrm{bohr}^{-2}$) | Coefficient $d_p$ |
| --- | ---: | ---: |
| 1 | 3.425250914 | 0.1543289673 |
| 2 | 0.6239137298 | 0.5353281423 |
| 3 | 0.1688554040 | 0.4446345422 |

$$
\chi_A(\mathbf r) = N_c \sum_{p=1}^3 d_p
\left(\frac{2\alpha_p}{\pi}\right)^{3/4}
e^{-\alpha_p|\mathbf r-\mathbf A|^2}.
$$

The power in parentheses normalizes each primitive. $N_c$ normalizes the contraction. The first term is compact and the third has a longer tail. The orbital calculation varies the weights of the two contracted functions. Keeping the three $d_p$ fixed on each center leaves just two independent basis functions for the molecule.

## Compute the overlap

Let $S=\langle\chi_A|\chi_B\rangle$. Completing the square and integrating two normalized primitives with exponents $a,b$ gives

$$
s(a,b,R)=
\left(\frac{2\sqrt{ab}}{a+b}\right)^{3/2}
\exp\left(-\frac{ab}{a+b}R^2\right).
$$

Run this standard-library example from the repository root. All nine primitive pairs contribute. Both centers use identical contractions, so the zero-distance value supplies the normalization.

```python
import json
from math import exp, sqrt
from pathlib import Path

pack = json.loads(Path("data/basis_pack.json").read_text())
h = pack["bases"]["sto-3g"]["elements"]["1"][0]
terms = list(
    zip(map(float, h["exponents"]), map(float, h["coefficients"]), strict=True)
)


def overlap(r: float) -> float:
    return sum(
        c * d * (2 * sqrt(a * b) / (a + b)) ** 1.5 * exp(-a * b * r * r / (a + b))
        for a, c in terms
        for b, d in terms
    )


S = overlap(1.4) / overlap(0)
print(S, 1 / sqrt(2 * (1 + S)), 1 / sqrt(2 * (1 - S)))
```

This gives $S\approx0.65931821$. The symmetric combination adds constructively between the nuclei. The antisymmetric combination has a nodal plane halfway between them. Squaring each combination yields a cross term of $\pm 2S$, so their normalization factors differ.

$$
\phi_g=\frac{\chi_A+\chi_B}{\sqrt{2(1+S)}},
\qquad
\phi_u=\frac{\chi_A-\chi_B}{\sqrt{2(1-S)}}.
$$

Each bonding coefficient is about $0.548934$. The antibonding coefficients have magnitudes near $1.211464$. In a nonorthogonal basis, squared coefficients cannot be read directly as probabilities.

## Exercise

What norm squared would you obtain for $(\chi_A+\chi_B)/\sqrt{2}$?

**Answer.** The integral is $(2+2S)/2=1+S\approx1.659318$. This discrepancy explains the overlap matrix in the [orbital equations](../../docs/learn/hf-and-scf.md).
