# 从高斯函数到分子轨道

氢分子有两个原子，为什么 STO-3G 基组只给出两个空间分子轨道？关键在于区分原始高斯函数、收缩基函数和分子轨道。

## 读一条基组记录

在[基组数据](../../data/basis_pack.json)里沿 `bases → sto-3g → elements → 1` 查找氢。角动量为零，对应球对称的 $s$ 函数。每个氢核 $A$ 上的三个原始高斯函数按固定比例相加，得到一个收缩函数。

| 原始函数 | 指数 $\alpha_p$（$\mathrm{bohr}^{-2}$） | 系数 $d_p$ |
| --- | ---: | ---: |
| 1 | 3.425250914 | 0.1543289673 |
| 2 | 0.6239137298 | 0.5353281423 |
| 3 | 0.1688554040 | 0.4446345422 |

$$
\chi_A(\mathbf r) = N_c \sum_{p=1}^3 d_p
\left(\frac{2\alpha_p}{\pi}\right)^{3/4}
e^{-\alpha_p|\mathbf r-\mathbf A|^2}.
$$

括号的幂归一化每个原始函数，$N_c$ 让整个收缩函数归一。第一项较集中，第三项衰减较慢。计算过程中变化的是两中心收缩函数的组合系数。每个中心的三个 $d_p$ 固定，因此整个分子只有两个独立的基函数。

## 亲手算重叠

设 $S=\langle\chi_A|\chi_B\rangle$。对指数为 $a,b$ 的两个归一化原始函数，配方并积分得到

$$
s(a,b,R)=
\left(\frac{2\sqrt{ab}}{a+b}\right)^{3/2}
\exp\left(-\frac{ab}{a+b}R^2\right).
$$

在仓库根目录运行以下标准库代码。九个原始函数对的贡献都要计入。两核上的收缩参数相同，所以用零间距的结果作归一化分母。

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

得到 $S\approx0.65931821$。对称组合在核间相长，反对称组合在中点平面上有节点。展开模平方会出现交叉项 $\pm 2S$，因此两种组合的归一化系数不同。

$$
\phi_g=\frac{\chi_A+\chi_B}{\sqrt{2(1+S)}},
\qquad
\phi_u=\frac{\chi_A-\chi_B}{\sqrt{2(1-S)}}.
$$

此时成键轨道的两个系数均约为 $0.548934$。反键轨道系数的绝对值约为 $1.211464$。非正交基中的系数平方不能直接当作概率。

## 练习

如果误用 $(\chi_A+\chi_B)/\sqrt{2}$，轨道模平方的积分是多少？

**解答**　积分为 $(2+2S)/2=1+S\approx1.659318$。正是这项偏差，使[轨道方程](../../docs/learn/hf-and-scf.md)必须包含重叠矩阵。
