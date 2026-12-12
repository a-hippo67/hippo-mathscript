"""按 Math Script 文档改写后的点链式用法演示（非交互）。"""
import mathscript as ms
from mathscript import PluralNumber

print("=== 1. 命名空间 ===")
print("默认:", ms.namespace)
ms.use(ms.rational)
print("切换后:", ms.namespace)

print("\n=== 2. rational 精确值 ===")
third = ms.new.number("1/3")
sixth = ms.new.number("1/6")
ms.stream.output(third + sixth)              # \frac{1}{2}
ms.stream.output(ms.new.expr(r"\sqrt{48}"))  # 4\sqrt{3}
ms.stream.output(ms.pi / 4)                  # \frac{\pi}{4}
ms.stream.output(ms.function.math.sin(ms.pi / 4))
ms.stream.output(ms.function.math.cos(ms.pi / 12))

print("\n=== 3. 符号运算与微积分 ===")
f = ms.new.expr("x^3 + 2*x + 1")
ms.stream.output("原函数：")
ms.stream.output(f)
ms.stream.output("导数：")
ms.stream.output(ms.function.calculus.derivative(f, "x"))
ms.stream.output("展开 (x+1)^3：")
ms.stream.output(ms.function.rational.expand("(x+1)^3"))
ms.stream.output("因式分解 6*x+9：")
ms.stream.output(ms.function.rational.factor("6*x+9"))

print("\n=== 4. 数列 ===")
s = ms.new.seq("1/n", N=5)
ms.stream.output(s, "table")
s.set_value(2, ms.new.number("99"))
ms.stream.output("手动改第 2 项后：", "plain")
ms.stream.output(s, "table")

print("\n=== 5. 集合 ===")
ms.use(ms.digital)
A = ms.new.set("(-8,-6) ∪ {1} ∪ [2,3]")
print("A =", A)
print("A ∪ (5,7) =", ms.function.set.union(A, "(5,7)"))
print("A ∩ [1,6] =", ms.function.set.intersect(A, "[1,6]"))
print("A - {1}   =", ms.function.set.difference(A, "{1}"))
print("A 的补集  =", ms.function.set.complement(A))
print("N 含 0 ?", ms.function.set.N.contains(0), "| Z 含 -3 ?", ms.function.set.Z.contains(-3))

print("\n=== 6. 复数 ===")
ms.use(ms.plural)
z = ms.new.number("3+4i")
print("z =", z, "| |z| =", ms.plural.function.abs(z), "| conj =", ms.plural.function.conj(z),
      "| arg =", ms.plural.function.arg(z))

print("\n=== 7. 带单位 ===")
ms.use(ms.physics)
v = ms.new.number("5m")
print("5m =", ms.physics.function.convert(v, "km"))
print("10N 量纲:", ms.physics.function.dimensionality(ms.new.number("10N")))
print("5m + 30cm =", v + ms.new.number("30cm"))

print("\n=== 8. 数字命名空间下的数字与统计 ===")
ms.use(ms.digital)
x = ms.new.number("0.1") + ms.new.number("0.2")
ms.stream.output(x, "plain")
ms.stream.output("epsilon =", "plain")
ms.stream.output(ms.digital.function.epsilon(), "plain")
data = [1, 2, 3, 4, 5]
print("mean =", ms.function.stat.mean(data), "| std =", ms.function.stat.std(data))

print("\n=== 9. 极限 ===")
ms.use(ms.rational)
calc = ms.function.calculus
ms.stream.output("lim (x^2-1)/(x-1), x->1：")
ms.stream.output(calc.limit("(x^2-1)/(x-1)", "x", 1), "plain")
ms.stream.output("lim sin(x)/x, x->0：")
ms.stream.output(calc.limit("sin(x)/x", "x", 0), "plain")
ms.stream.output("lim (2x^2+3)/(x^2-1), x->∞：")
ms.stream.output(calc.limit("(2*x^2+3)/(x^2-1)", "x", "inf"), "plain")

print("\n=== 10. 积分 ==")
ms.stream.output("∫ x^2 dx：")
ms.stream.output(calc.integrate("x^2"))
ms.stream.output("∫ sin(x) dx：")
ms.stream.output(calc.integrate("sin(x)"))
ms.stream.output("∫_0^1 x^2 dx：")
ms.stream.output(calc.integral("x^2", "x", 0, 1))
ms.stream.output("∫_0^1 e^(-x^2) dx（数值）：")
ms.stream.output(calc.integral("exp(-x^2)", "x", 0, 1), "plain")

print("\n=== 11. 泰勒展开 ===")
ms.stream.output("e^x 在 0 的 4 阶：")
ms.stream.output(calc.taylor("exp(x)", "x", 0, 4))

print("\n=== 12. 矩阵与行列式 ===")
A = ms.matrix([[1, 2], [3, 4]])
lg = ms.function.linalg
print("A ="); print(A)
print("det(A) =", lg.det(A), "| trace(A) =", lg.trace(A))
print("A^-1 ="); print(lg.inv(A))
B = ms.matrix([[1, 2, 3], [4, 5, 6], [7, 8, 10]])
print("det(B) =", lg.det(B), "| rank([[1,2],[2,4]]) =", lg.rank(ms.matrix([[1, 2], [2, 4]])))
print("解 2x+y=3, x+3y=5："); print(lg.solve(ms.matrix([[2, 1], [1, 3]]), [3, 5]))
ms.stream.output("A 的 LaTeX：")
ms.stream.output(A)

print("\n=== 13. 复变 ===")
ms.use(ms.plural)
cf = ms.plural.function
z = ms.new.number("1+i")
print("z =", z, "| ln z =", cf.ln(z), "| z^z =", cf.pow(z, z))
print("e^{iπ} =", cf.euler(3.141592653589793))
cr = cf.analytic("x^2 - y^2", "2*x*y")
print("u=x²-y², v=2xy 解析?", cr["analytic"], "| u_x-v_y =", cr["u_x-v_y"])
print("Res 1/(z^2+1) 在 z=i：", cf.residue("1/(z^2+1)", PluralNumber(0, 1)))
print("∮_{|z|=1} dz/z =", cf.contour("1/z", 0, 1))
print("z^3-1 的根：", [r for r in cf.roots([1, 0, 0, -1])])
