# 从方法定义到计算内核

上一章手算的 MP2 修正，怎样成为可执行的程序？沿着同一组指标 $i,j,a,b$ 追踪，可以看到 GenerativeQC 如何把数学表达式变成适合特定硬件的运算。

## 先在解释器里算一项

[方程源文件](../../python/generativeqc_compiler/mp2/equations.py)里的 `energy_program` 接收四个轴的长度，记录哪些轴对应占据轨道，哪些对应虚轨道。`_energy_outputs` 把四组轨道能量分别沿自己的轴展开，按 $+,+,-,-$ 构造分母，最后分别求和得到两个自旋通道的标量。

这种记录运算及其依赖关系的数据结构称为中间表示（IR）。这里使用 TensorIR。下面给它上一章的近似轨道能量和积分，每个轴只有一个元素。在仓库根目录、具备 NumPy 等 Python 依赖的环境中，用 `PYTHONPATH=python python3` 启动解释器即可试算。

```python
import numpy as np
from generativeqc_compiler.mp2.equations import energy_program
from generativeqc_compiler.tensor import execute

shape = (1, 1, 1, 1)
g = np.full(shape, 0.181257914143585)
ei = np.array([-0.57820298])
ea = np.array([0.67026776])
feeds = {"g": g, "x": g, "ei": ei, "ej": ei, "ea": ea, "eb": ea}
out = execute(energy_program(shape), feeds).outputs
print(out)
assert abs(float(out["opposite_spin"]) + 0.01315787) < 1e-8
assert float(out["same_spin"]) == 0.0
```

这里直接提供了已经变换到分子轨道基底的积分。我们只检查了 MP2 求和公式，尚未计算原子轨道积分、求解 RHF 或运行 GPU 内核。

## 沿代码走到 CPU

| 读哪一处 | 追踪哪个问题 |
| --- | --- |
| [生成脚本](../../tools/generate_mp2_native.py) | `cpu_header` 为形状 $(1,1,t,t)$ 的小块准备 CPU 代码，$t$ 取 1、2、4、8。 |
| [生成的 C++ 头文件](../../src/posthf/mp2_cpu_generated.hpp) | 从 `tile_1` 找到输入、广播、运算和输出，观察分母的四项是怎样合并的。 |
| [原生执行入口](../../src/posthf/mp2_energy.cpp) | `conventional_energy` 核对参考态、积分来源和资源，检查分母，再选用可执行的小块。 |
| [独立测试](../../tests/python/test_mp2_energy.py) | 对照显式自旋求和，并用各轴长度不同的小块检查交换项的次序。 |

这条路径说明了[科学编译器](../../docs/developer/compiler_architecture.md)和运行时的分工。编译器描述并转换运算，运行时决定这次计算能否执行、如何分配资源。要了解分子接口实际能返回的性质，还需查[能力查询说明](../../docs/reference/capabilities.md)。

## 练习

假设误把任意输入都写成 `x=g`，为什么上面的 H₂ 检查发现不了错误？

**解答**　这里只有一个虚轨道，交换两个虚轨道指标不会改变积分。对多个虚轨道，交换项可能来自另一个数据块。可以用 $g=0.2$、$x=0.1$、$D=-2$ 的单个测试项检查，同自旋贡献应为 $0.2(0.2-0.1)/(-2)=-0.01$，错误实现会得到零。
