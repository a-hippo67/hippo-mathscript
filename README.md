# hippo-mathscript

零依赖的 Python 数学引擎：符号运算、精确分数、集合、单位量纲、微积分、线性代数、复变函数。
纯标准库实现（不依赖 sympy / numpy）。

## 装

```bash
pip install -e .
```

或直接把 `mathscript/` 目录拷走用。

## 用

```python
import mathscript as ms

ms.use(ms.rational)          # 精确分数模式
ms.new.number("1/3") + ms.new.number("1/6")   # 1/2

# 符号
ms.function.rational.simplify(r"\sqrt{48}")   # 4·√3
ms.function.rational.expand("(x+1)^3")
ms.function.rational.factor("x^2-1")

# 微积分
ms.function.calculus.limit("sin(x)/x", "x", 0)        # 1
ms.function.calculus.derivative("x^3+2*x", "x")       # 3x²+2
ms.function.calculus.integrate("x^2", "x")            # x³/3
ms.function.calculus.integral("exp(-x^2)", "x", 0, 1) # 0.746824…
ms.function.calculus.taylor("exp(x)", "x", 0, 4)
ms.function.calculus.gradient("x^2*y+y^3", ("x", "y"))

# 线代
A = ms.matrix([[1, 2], [3, 4]])
A.det()        # -2
A.inv()        # 精确分数
A.solve([5, 11])

# 复变
ms.function.complex.exp(1j * ms.pi)            # ≈ -1
ms.function.complex.residue("1/(z-1)", 1)      # 1
ms.function.complex.contour("1/z", 0, 1, 2048) # ≈ 2πi

# 单位
ms.use(ms.physics)
ms.physics.function.convert("5km", "m")
```

## 结构

| 文件 | 内容 |
|---|---|
| `exprtree.py` | 符号表达式树（Fraction + π/e + 根式）、化简/展开/因式分解/求导/LaTeX |
| `parser.py` | LaTeX 风格解析：`\frac{}{}` `\sqrt{}` `\pi` `1/3` |
| `values.py` | Digital / Rational / Plural / Physics 四种数值类型 |
| `sets.py` | 区间 + 点 + 并集，交并差补，N/Z/Q/R |
| `seq.py` / `stream.py` | 数列、输入输出（plain / latex / json / csv / table） |
| `units.py` | 单位与量纲（L M T I Θ N J） |
| `calculus.py` | 极限、积分、泰勒展开、梯度 |
| `linalg.py` | 矩阵、行列式、逆、秩、RREF、线性方程组 |
| `complex.py` | 复初等函数、柯西-黎曼、留数、围道积分、复根 |
| `functions.py` | 命名空间：math / calculus / linalg / stat / set / rational / plural / physics / digital / complex |

## 测试

```bash
python test_mathscript.py   # 90 条断言
python demo.py
```

## 已知边界

- 积分只覆盖初等可积形式；乘积型（`x·sin x`）会明确报"无法解析"，不会给出假结果。
- 符号留数只处理有理式；本质奇点走数值路径，精度约 1e-8。
- 复平面集合未实现，按规范抛 `NotImplementedError`。
- 表达式树里只接受分数，parser 遇到 `0.5` 直接抛 `TypeError`（浮点会污染精确运算）。
