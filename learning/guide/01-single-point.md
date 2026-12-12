# 氢分子的第一次单点计算

把两个氢核固定在 $z=-0.7$ 和 $+0.7$，让电子在这个核构型下达到自洽。我们想知道两个量，体系的总能量，以及每个氢核此刻受到的力。单点计算只求这一处的结果，核坐标不会自动移到平衡位置。

## 先在纸上检查输入

[Python 接口的单位约定](../../docs/reference/units.md)是长度用 bohr，能量用 Hartree（$E_h$），力用 $E_h/\mathrm{bohr}$。两点之差才是键长。

$$
R = 0.7-(-0.7)=1.4\ \mathrm{bohr}
\approx 0.74085\ \text{Å}.
$$

如果手中的坐标来自以 Å 为单位的 XYZ 文件，把每个坐标除以 $0.529177210903$ 再传给这里的 `singlepoint`。直接填入键长 0.74085 会把两个核拉得过近。

对全电子体系，电子数 $N_e=\sum_A Z_A-q$，自旋多重度 $M=2S+1$。中性 H₂ 的两个氢核各贡献一个单位正电荷，$q=0$ 给出两个电子。这里选单重态 $S=0$，让两个自旋相反的电子占据同一个空间轨道，使用限制性 Hartree–Fock（RHF）。

## 做一次可以核对的计算

按[安装说明](../../docs/user/installation.md)准备好含原生库的 Python 环境后，运行下面的例子。显式写出 `properties`，便于日后换方法时保持同一计算任务。

```python
from generativeqc import Calculator

atoms = [("H", (0.0, 0.0, -0.7)), ("H", (0.0, 0.0, 0.7))]
calc = Calculator(method="rhf", basis="sto-3g", device="cpu")
result = calc.singlepoint(
    atoms, charge=0, multiplicity=1, properties=("energy", "forces")
)
print(result.energy, result.executed_backend)
print(result.forces)
assert abs(result.energy + 1.11671432506255) < 2e-9
assert abs(result.forces.sum(axis=0)).max() < 2e-10
```

第一个断言采用[仓库的 Python 测试](../../tests/python/test_calculator.py)中的能量与容差。第二个断言检查平移不变性。两行力依次对应输入的两个氢核，三列分别是 $x,y,z$ 分量。两个核可以各自受力，同时合力为零。若只要能量，改传 `properties=("energy",)`，此时 `result.forces` 是 `None`，应去掉第二个断言。

## 练习

核坐标不变，移去一个电子后，应怎样修改电子态？

**解答**　H₂⁺ 的 $q=+1$，剩一个电子，$S=1/2$，所以 $M=2$。在这个例子中可以改用 `method="uhf"`、`charge=1` 和 `multiplicity=2`。新体系有自己的能量，原来的断言不再适用。参见[电荷与自旋](../../docs/learn/molecules-charge-spin.md)。
