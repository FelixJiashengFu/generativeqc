# 力、梯度与键长扫描

在 $R=1.4$ bohr 时松开两个氢核，键长最初会增大还是减小？能量的绝对值回答不了这个问题。需要看能量曲线在这一点的斜率。

## 从两个原子的力得到一条曲线

设左核 $A$ 位于 $z_A=-R/2$，右核 $B$ 位于 $z_B=+R/2$。力等于能量对核坐标的负梯度。对孤立分子，整体平移不改变能量，所以 $F_{Az}+F_{Bz}=0$。由链式法则，

$$
\frac{dE}{dR}
=\frac{F_{Az}}{2}-\frac{F_{Bz}}{2}
=-F_{Bz}.
$$

右核的 $z$ 向力恰好等于整条键长曲线斜率的相反数。虽然每个核只移动键长变化量的一半，两项加起来抵消了这个因子。

## 用两次能量计算检查解析力

下面复现[原生测试](../../tests/native/test_rhf.cpp)的思路。间距改变 $h=10^{-4}$ bohr，左右核各移动 $h/2$。中心差分的截断误差对光滑曲线为 $O(h^2)$，步长太小时两次能量相减会放大舍入误差和收敛误差。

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

用第 3 章的独立参考计算，`-mf.nuc_grad_method().kernel()[1, 2]` 给出约 $-0.02845406$ Hartree/bohr。右核受力向左，左核受力向右。若从静止释放，两个核会先靠近。解析力推导需考虑随核一起移动的基函数带来的 Pulay 项，详见[能量导数](../../docs/learn/energy-force-hessian.md)。

## 读出平衡位置的范围

用相同的 PySCF 参考设置改变键长，得到以下数值。注意看力的符号。

| $R$（bohr） | $E$（Hartree） | $F_{Bz}$（Hartree/bohr） |
| ---: | ---: | ---: |
| 1.30 | −1.11687114 | +0.02834004 |
| 1.34 | −1.11749578 | +0.00342372 |
| 1.35 | −1.11750114 | −0.00232274 |
| 1.40 | −1.11671433 | −0.02845406 |

## 练习

用相邻两点间的力做线性插值，估计力为零的位置。它和表格中最低能点有什么区别？

**解答**　零点约为 $1.34+0.01\times0.00342372/(0.00342372+0.00232274)=1.34596$ bohr。采样点中 1.35 bohr 的能量最低，而插值给出了点与点之间的估计。这个结果只适用于 RHF/STO-3G 模型。拉长到解离区时，双占据同一轨道的约束会使能量失真。
