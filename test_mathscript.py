"""mathscript 自测：python test_mathscript.py"""
import io
import os
import sys
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mathscript as ms
from fractions import Fraction

from mathscript import DigitalNumber, RationalNumber, PluralNumber, PhysicsNumber, MathSet, Sequence

fails = []


def check(name, got, want):
    ok = got == want
    print(("  ok   " if ok else "  FAIL ") + f"{name}: {got!r}" + ("" if ok else f" != {want!r}"))
    if not ok:
        fails.append(name)


print("== 命名空间 ==")
check("默认 digital", ms.namespace, "digital")
ms.use(ms.rational)
check("切换到 rational", ms.namespace, "rational")

print("== rational 符号运算 ==")
a = ms.new.number("1/3") + ms.new.number("1/6")
check("1/3+1/6 latex", a.latex(), r"\frac{1}{2}")
check("sqrt(12) 化简", ms.new.expr(r"\sqrt{12}").latex(), r"2 \cdot \sqrt{3}")
check("pi/6 latex", (ms.pi / 6).latex(), r"\frac{\pi}{6}")
check("sin(pi/6)", ms.function.math.sin(ms.pi / 6).latex(), r"\frac{1}{2}")
import math as _math
check("sin(pi/12) 精确值=sin15°", round(float(ms.function.math.sin(ms.pi / 12)), 15), round(_math.sin(_math.radians(15)), 15))
check("sin(pi/12) 保留根式", "sqrt" in ms.function.math.sin(ms.pi / 12).latex(), True)
check("展开 (x+1)^2 后求导", ms.function.rational.expand("(x+1)^2").latex(), "x^2 + 2 \\cdot x + 1")
check("因式分解", ms.function.rational.factor("2*x+2*y").latex(), r"2 \cdot \left(x + y\right)")
check("退化为浮点", isinstance(ms.new.number("1/2") + 0.5, DigitalNumber), True)
check("1/2+0.5 值", (ms.new.number("1/2") + 0.5).value, 1.0)

print("== 微积分 ==")
d = ms.function.calculus.derivative("x^3 + 2*x", "x")
check("d/dx(x^3+2x)", d.latex(), "3 \\cdot x^2 + 2")
check("sin 求导", ms.function.calculus.derivative("sin(x)", "x").latex(), "\\cos\\left(x\\right)")

print("== 集合 ==")
ms.use(ms.digital)
S = ms.new.set("(-8,-6) ∪ {1} ∪ [2,3]")
check("区间解析", repr(S), "(-8, -6) ∪ [1, 1] ∪ [2, 3]")
check("1 在集合里", 1 in S, True)
check("-7 在集合里", S.contains(-7), True)
check("-8 不在", S.contains(-8), False)
check("2 在（闭）", S.contains(2), True)
check("并集", repr(ms.function.set.union(S, "(5,7)")), "(-8, -6) ∪ [1, 1] ∪ [2, 3] ∪ (5, 7)")
check("交集", repr(ms.function.set.intersect(S, "[1,6]")), "[1, 1] ∪ [2, 3]")
check("差集", repr(ms.function.set.difference(S, "{1}")), "(-8, -6) ∪ [2, 3]")
check("自己减自己=空", ms.function.set.is_empty(ms.function.set.difference(S, S)), True)
check("N 含 0", ms.function.set.N.contains(0), True)
check("N 不含 1.5", ms.function.set.N.contains(1.5), False)

print("== 数列 ==")
q = ms.new.seq("n^2", N=5)
check("前五项", [float(v) for v in q], [1.0, 4.0, 9.0, 16.0, 25.0])
q.set_value(2, 100)
check("改值后表达式弃用", q.expr is None, True)
check("改值生效", float(q[2]), 100.0)

print("== plural ==")
ms.use(ms.plural)
z = ms.new.number("3+4i")
check("复数 repr", repr(z), "(3+4i)")
check("模", ms.plural.function.abs(z).value, 5.0)
check("共轭", repr(ms.plural.function.conj(z)), "(3-4i)")
check("实部", ms.plural.function.real(z).value, 3.0)

print("== physics ==")
ms.use(ms.physics)
v = ms.new.number("5m")
check("5m -> km", ms.physics.function.convert(v, "km").value, 0.005)
check("量纲", ms.physics.function.dimensionality(v), "L")
f = ms.new.number("10N")
check("N 量纲", ms.physics.function.dimensionality(f), "L · M · T^-2")
check("5m + 30cm", (v + ms.new.number("30cm")).value, 5.3)
try:
    ms.new.set("(1,2)")
    check("physics 禁止集合", False, True)
except ValueError:
    check("physics 禁止集合", True, True)

print("== stream ==")
ms.use(ms.rational)
buf = io.StringIO()
with redirect_stdout(buf):
    ms.stream.output("请输入一个数：")
    ms.stream.output(ms.new.number("1/3"))
    ms.stream.output(ms.new.number("1/3"), "plain")
    ms.stream.output(ms.new.number("1/3"), "json")
out = buf.getvalue().splitlines()
check("output 字符串直出", out[0], "请输入一个数：")
check("output 默认 latex", out[1], r"\frac{1}{3}")
check("output plain", out[2], "0.3333333333333333")
check("output json", out[3], "0.3333333333333333")

_stdin = sys.stdin
class _Fake(io.StringIO):
    def readline(self, *a):
        return "1/4\n"
sys.stdin = _Fake()
try:
    x = ms.stream.input("number")
finally:
    sys.stdin = _stdin
check("input number", x.latex(), r"\frac{1}{4}")

print("== 统计 ==")
data = [ms.new.number("1/2"), ms.new.number("1/2"), ms.new.number(1)]
check("mean", ms.function.stat.mean(data).latex(), r"\frac{2}{3}")
check("median", ms.function.stat.median(data).value, 0.5)

print("== 极限 ==")
ms.use(ms.rational)
calc = ms.function.calculus
check("(x^2-1)/(x-1) @1", calc.limit("(x^2-1)/(x-1)", "x", 1).latex(), "2")
check("sin(x)/x @0", calc.limit("sin(x)/x", "x", 0).latex(), "1")
check("有理式 @inf", calc.limit("(2*x^2+3)/(x^2-1)", "x", "inf").latex(), "2")
check("1/x @inf", calc.limit("1/x", "x", "inf").latex(), "0")
check("1/x @0+ 发散", float(calc.limit("1/x", "x", 0, "right")), float("inf"))
check("x^3 @inf", float(calc.limit("x^3", "x", "inf")), float("inf"))

print("== 积分 ==")
check("∫x^2", calc.integrate("x^2").latex(), r"\frac{x^3}{3}")
check("∫sin(x)", calc.integrate("sin(x)").latex(), r"-\cos\left(x\right)")
check("∫1/x", calc.integrate("1/x").latex(), r"\ln\left|x\right|")
check("∫(2x+1)^3", calc.integrate("(2*x+1)^3").latex(), r"\frac{\left(2 \cdot x + 1\right)^4}{8}")
check("∫0..1 x^2", calc.integral("x^2", "x", 0, 1).latex(), r"\frac{1}{3}")
check("∫0..pi sin = 2", round(float(calc.integral("sin(x)", "x", 0, _math.pi)), 10), 2.0)
check("∫0..1 e^{-x^2} 数值", round(float(calc.integral("exp(-x^2)", "x", 0, 1)), 6), 0.746824)

print("== 泰勒 / 梯度 ==")
check("e^x 3 阶", calc.taylor("exp(x)", "x", 0, 3).latex(),
      r"\frac{x^3}{6} + \frac{x^2}{2} + x + 1")
check("sin 在 0 的 3 阶", calc.taylor("sin(x)", "x", 0, 3).latex(), r"-\frac{x^3}{6} + x")
g = calc.gradient("x^2*y + y^3", ("x", "y"))
check("梯度 x 分量", g[0].latex(), r"2 \cdot x \cdot y")
check("梯度 y 分量", g[1].latex(), r"x^2 + 3 \cdot y^2")

print("== 矩阵 / 行列式 ==")
A = ms.matrix([[1, 2], [3, 4]])
lg = ms.function.linalg
check("2x2 行列式", lg.det(A).latex(), "-2")
check("迹", lg.trace(A).latex(), "5")
check("转置", lg.transpose(A).to_list(), [[1, 3], [2, 4]])
check("逆", lg.inv(A).latex(),
      r"\begin{pmatrix}-2 & 1 \\ \frac{3}{2} & -\frac{1}{2}\end{pmatrix}")
check("A·A^{-1}=I", lg.det(lg.inv(A) * A).latex(), "1")
B = ms.matrix([[1, 2, 3], [4, 5, 6], [7, 8, 10]])
check("3x3 行列式", lg.det(B).latex(), "-3")
check("奇异矩阵行列式", lg.det(ms.matrix([[1, 2], [2, 4]])).latex(), "0")
check("秩", lg.rank(ms.matrix([[1, 2], [2, 4]])), 1)
check("RREF 主元", lg.rref(ms.matrix([[1, 2], [3, 4]])).to_list(),
      [[Fraction(1), Fraction(0)], [Fraction(0), Fraction(1)]])
sol = lg.solve(ms.matrix([[2, 1], [1, 3]]), [3, 5])
check("解方程组", sol.to_list(), [[Fraction(4, 5)], [Fraction(7, 5)]])
check("2A", (A * 2).to_list(), [[2, 4], [6, 8]])
check("A²", (A * A).to_list(), [[7, 10], [15, 22]])
check("单位阵", lg.identity(3).to_list(), [[1, 0, 0], [0, 1, 0], [0, 0, 1]])

print("== 复变 ==")
ms.use(ms.plural)
cf = ms.plural.function
check("e^{iπ}+1", round(abs(cf.euler(_math.pi).value + 1), 12), 0.0)
check("ln(-1)=iπ", round(cf.ln(-1).value.imag, 12), round(_math.pi, 12))
check("√(-4)=2i", round(cf.sqrt(-4).value.imag, 12), 2.0)
check("i^i 是实数", round(cf.pow(PluralNumber(0, 1), PluralNumber(0, 1)).value.imag, 12), 0.0)
polar = cf.polar(PluralNumber(1, 1))
check("极坐标 r", round(polar[0].value.real, 12), round(_math.sqrt(2), 12))
check("极坐标 θ", round(polar[1].value.real, 12), round(_math.pi / 4, 12))

cr_ok = cf.analytic("x^2 - y^2", "2*x*y")
check("u=x²-y²,v=2xy 解析", cr_ok["analytic"], True)
cr_bad = cf.analytic("x^2", "y^2")
check("u=x²,v=y² 不解析", cr_bad["analytic"], False)
check("CR u_x-v_y", cr_ok["u_x-v_y"].latex(), "0")

check("Res 1/(z-1) @1", cf.residue("1/(z-1)", 1).latex(), "1")
check("Res 1/(z^2-1) @1", cf.residue("1/(z^2-1)", 1).latex(), r"\frac{1}{2}")
check("Res 1/z^2 @0", round(abs(cf.residue("1/z^2", 0, 2).value), 8), 0.0)
check("Res 1/(z^2+1) @i", round(abs(cf.residue("1/(z^2+1)", PluralNumber(0, 1)).value - complex(0, -0.5)), 8), 0.0)
check("∮1/z dz = 2πi", round(abs(cf.contour("1/z", 0, 1).value - 2j * _math.pi), 8), 0.0)
check("∮1/z^2 dz = 0", round(abs(cf.contour("1/z^2", 0, 1).value), 6), 0.0)
rts = cf.roots([1, 0, 1])
check("z^2+1 的根", sorted(round(r.value.imag, 8) for r in rts), [-1.0, 1.0])

print()
if fails:
    print(f"{len(fails)} 项失败: {fails}")
    sys.exit(1)
print("全部通过")
