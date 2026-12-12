# 从 DFT 到电子相关

如果只知道两个电子平均出现在哪里，仍然不知道其中一个靠近某处时另一个会怎样避开它。这个差别在 H₂ 中就能看出来。我们从密度泛函和波函数两条路径考察电子间的相互作用。

## 路径一，用密度构造能量

Kohn–Sham 密度泛函理论（DFT）从占据轨道构造电子密度 $n(\mathbf r)=\sum_i f_i|\phi_i(\mathbf r)|^2$。除了非相互作用动能、外势能、经典库仑能和核排斥能，还要选取交换相关泛函。PBE 使用密度及其梯度，程序用空间网格近似相应积分。

想知道网格误差有多大，可以固定方法、基组、坐标和自旋，只改变积分网格。下面的 `tight` 将 PBE 交换相关积分的网格从默认的第 3 级提高到第 4 级，具体定义见[积分网格选项](../../docs/user/ks_options.md)。

```python
from generativeqc import Calculator, KsOptions

atoms = [("H", (0., 0., -0.7)), ("H", (0., 0., 0.7))]
for options in [KsOptions(), KsOptions(grid_accuracy="tight")]:
    calc = Calculator(method="pbe-rks", basis="sto-3g",
                      device="cpu", ks_options=options)
    result = calc.singlepoint(atoms, properties=("energy", "forces"))
    print(result.energy, result.forces[1, 2])
```

比较两行能量和力的变化，可以判断结果对这次网格加密的敏感性。即使两行非常接近，基组误差和泛函误差仍然存在。

## 路径二，从 RHF 计算二阶修正

在标准闭壳层 MP2 中，$i,j$ 指占据空间轨道，$a,b$ 指虚轨道。记 $g=(ia|jb)$、$x=(ib|ja)$、$D=\varepsilon_i+\varepsilon_j-\varepsilon_a-\varepsilon_b$。按[仓库的方程](../../python/generativeqc_compiler/mp2/equations.py)，对所有有序指标求和，异自旋和同自旋分别贡献

$$
E_{\mathrm{OS}}=\sum_{ijab}\frac{g^2}{D},
\qquad
E_{\mathrm{SS}}=\sum_{ijab}\frac{g(g-x)}{D}.
$$

H₂/STO-3G 只有一个占据空间轨道和一个虚轨道，故 $g=x$，同自旋项恰好消失。沿用第 3 章的 PySCF 计算，检查唯一一项。

```python
from pyscf import mp

a = mf.mo_coeff[:, 1]
g = np.einsum("pqrs,p,q,r,s", eri, c, a, c, a)
D = 2 * (mf.mo_energy[0] - mf.mo_energy[1])
print(g, D, g*g/D, mp.MP2(mf).run().e_corr)
```

在 1.4 bohr 时，$g\approx0.18125791$，$D\approx-2.49694147$，二阶修正约为 $-0.01315787$ Hartree。将它加到 RHF 能量上得到约 $-1.12987220$ Hartree。分母接近零时微扰展开可能失效，尤其要警惕拉伸的化学键。

## 练习

想把同样的计算改成耦合簇并请求力，只改方法名够吗？

**解答**　先检查 `calc.capabilities.supported_properties` 并显式请求 `("energy", "forces")`。在[闭壳层相关方法表](../../docs/user/correlated_methods.md)里，`rccsd` 默认只返回能量，`df-ccsd(t)` 还要求 CUDA 和显式辅助基组。CCSD 迭代求解单激发与双激发振幅，(T) 再加入非迭代三激发修正。这里只有两个电子，因此无法用这个例子检验真正的三激发贡献。
