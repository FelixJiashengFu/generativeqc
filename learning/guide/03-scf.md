# 自洽场与能量账本

要算电子所感受到的平均场，就得先知道其他电子分布在哪里。但电子分布又来自这个场中的轨道。Hartree–Fock 用自洽场（SCF）迭代解这个循环依赖。

## 从密度矩阵到新轨道

把所有双占据空间轨道的系数放入 $C_{\mathrm{occ}}$。对实轨道，含两个自旋分量的密度矩阵为 $P=2 C_{\mathrm{occ}} C_{\mathrm{occ}}^\mathsf{T}$。一次更新可分为三步。

1. 给定 $P$，由动能和电子与核之间的吸引得到单电子矩阵 $h$，再加入库仑项和交换项，形成 $F=h+J[P]-K[P]/2$。
2. 求解 $FC=SC\varepsilon$。这里的 $S$ 是完整的重叠矩阵，轨道满足 $C^\mathsf{T}SC=I$。
3. 依电子态选择占据轨道，更新 $P$，检查能量、密度的变化及方法要求的残差。未达到要求时继续迭代。

在对称的 H₂ 极小基组里，对称性已经确定了成键轨道的形状。用上一章的系数，$P$ 的四个元素都约为 0.602657。把 $S$ 的对角元取为 1，非对角元取为 0.659318，得到 $\mathrm{Tr}(PS)\approx2$，恰好有两个电子。一般分子的轨道混合没有这么简单。

## 为什么要修正双重计数

对 H₂ 只有一个双占据轨道 $g$。定义

$$
J_{gg}=(gg|gg)=\iint
\frac{|\phi_g(\mathbf r_1)|^2|\phi_g(\mathbf r_2)|^2}
{|\mathbf r_1-\mathbf r_2|}
\,d\mathbf r_1\,d\mathbf r_2.
$$

轨道能量 $\varepsilon_g=h_{gg}+J_{gg}$ 已包含另一个电子的平均排斥。两个电子的轨道能量直接相加就把这对电子算了两次。总能量中只保留一次排斥，再计入两个质子间的排斥。

$$
E_{\mathrm{RHF}}=2h_{gg}+J_{gg}+\frac{1}{R}.
$$

在 $R=1.4$ bohr，三项分别约为 $-2.5055941252$、$+0.6745940858$、$+0.7142857143$ Hartree。用未舍入的数相加得到 $-1.1167143252$ Hartree，与[原生回归测试](../../tests/native/test_rhf.cpp)的参考值在容差内一致。

## 独立复算

下面的可选代码使用 PySCF 2.13.0 和仓库的氢基组复算上述三项能量，供核对数值。它不调用 GenerativeQC。请在仓库根目录运行，保留 `mf` 和 `mol` 可继续复算后两章的数据。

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

## 练习

如果基组、电子态和几何构型都不变，把 SCF 收敛阈值收紧，能恢复全部电子相关能吗？

**解答**　不能。收紧阈值会更精确地求解同一组方程。RHF 的单行列式限制仍然存在。参见[自洽场原理](../../docs/learn/hf-and-scf.md)与[库仑和交换矩阵的构造](../../docs/developer/fock_build.md)。
