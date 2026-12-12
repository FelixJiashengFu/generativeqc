# Forces, gradients and a bond scan

If we release both nuclei from rest at $R=1.4$ bohr, will the bond initially lengthen or shorten? The absolute energy cannot tell us. We need the slope of the energy curve at that point.

## Relate two atomic forces to one curve

Place the left nucleus $A$ at $z_A=-R/2$ and the right nucleus $B$ at $z_B=+R/2$. Force is the negative energy gradient with respect to nuclear coordinates. Translating this isolated molecule leaves the energy unchanged, so $F_{Az}+F_{Bz}=0$. The chain rule gives

$$
\frac{dE}{dR}
=\frac{F_{Az}}{2}-\frac{F_{Bz}}{2}
=-F_{Bz}.
$$

The right-hand force along $z$ equals the negative slope of the entire bond curve. Each atom moves by only half the distance change, but adding both contributions cancels the factor of two.

## Check an analytic force with two energies

This follows the [native test](../../tests/native/test_rhf.cpp). Change the separation by $h=10^{-4}$ bohr, moving each atom by $h/2$. The central difference has $O(h^2)$ truncation error on a smooth curve. Very small steps amplify the effect of rounding and convergence errors when we subtract two nearly identical energies.

```python
from generativeqc import Calculator, Result

calc = Calculator(method="rhf", basis="sto-3g", device="cpu")


def evaluate(r: float, props: tuple[str, ...] = ("energy",)) -> Result:
    atoms = [("H", (0.0, 0.0, -r / 2)), ("H", (0.0, 0.0, r / 2))]
    return calc.singlepoint(atoms, properties=props)


r, h = 1.4, 1e-4
fz = evaluate(r, ("energy", "forces")).forces[1, 2]
fd = -(evaluate(r + h).energy - evaluate(r - h).energy) / (2 * h)
print(fz, fd, abs(fz - fd))
assert abs(fz - fd) < 2e-6
```

With the independent calculation in Chapter 3, `-mf.nuc_grad_method().kernel()[1, 2]` gives about $-0.02845406$ Hartree/bohr. The right nucleus feels a force to the left and the left nucleus feels a force to the right. The bond initially shortens. The analytic derivative must account for Pulay terms from basis functions that move with the nuclei. See [energy derivatives](../../docs/learn/energy-force-hessian.md).

## Bracket the equilibrium distance

Varying the separation in the same PySCF reference calculation gives these values. Look for the change of force sign.

| $R$ (bohr) | $E$ (Hartree) | $F_{Bz}$ (Hartree/bohr) |
| ---: | ---: | ---: |
| 1.30 | −1.11687114 | +0.02834004 |
| 1.34 | −1.11749578 | +0.00342372 |
| 1.35 | −1.11750114 | −0.00232274 |
| 1.40 | −1.11671433 | −0.02845406 |

## Exercise

Interpolate linearly between neighboring force values to estimate the zero. How does this compare with the lowest sampled energy?

**Answer.** The zero lies near $1.34+0.01\times0.00342372/(0.00342372+0.00232274)=1.34596$ bohr. The lowest sampled energy occurs at 1.35 bohr. Interpolation estimates a position between samples. Both results describe the RHF/STO-3G model. At large separations, keeping both electrons in one spatial orbital distorts the dissociation curve.
