"""function.* 实用函数库，按数学分支分组。"""
import math

from .exprtree import (
    Const, Symbol, Func, simplify, expand as tree_expand, factor as tree_factor,
    differentiate, latex as tree_latex, PI, E,
)
from .parser import parse_expr
from .sets import MathSet
from .seq import Sequence
from .values import DigitalNumber, RationalNumber, PluralNumber, PhysicsNumber
from .units import resolve_unit, dim_label
from .complex import ComplexFuncs
from .linalg import Matrix

_FLOAT_FUNCS = {
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "asin": math.asin, "acos": math.acos, "atan": math.atan,
    "ln": math.log, "log": math.log10, "exp": math.exp,
    "abs": abs, "sqrt": math.sqrt, "floor": math.floor, "ceil": math.ceil,
}


def _exact_or_float(name, x):
    if isinstance(x, RationalNumber):
        return RationalNumber(Func(name, x.tree))
    if isinstance(x, PluralNumber):
        raise TypeError(f"plural 请用 ms.plural.function，如 {name} 只对实数值定义")
    if isinstance(x, PhysicsNumber):
        if x.unit.vec != tuple([0] * 7):
            raise ValueError(f"{name} 需要无量纲输入，得到 {x.unit}")
        x = x.value
    if isinstance(x, str):
        x = RationalNumber(x)
        return RationalNumber(Func(name, x.tree))
    return _FLOAT_FUNCS[name](float(x))


class MathFuncs:
    def sin(self, x):
        return _exact_or_float("sin", x)

    def cos(self, x):
        return _exact_or_float("cos", x)

    def tan(self, x):
        return _exact_or_float("tan", x)

    def asin(self, x):
        return _exact_or_float("asin", x)

    def acos(self, x):
        return _exact_or_float("acos", x)

    def atan(self, x):
        return _exact_or_float("atan", x)

    def ln(self, x):
        return _exact_or_float("ln", x)

    def log(self, x):
        return _exact_or_float("log", x)

    def exp(self, x):
        return _exact_or_float("exp", x)

    def abs(self, x):
        if isinstance(x, RationalNumber):
            tree = simplify(x.tree) if x.tree is not None else None
            if isinstance(tree, Const):
                return RationalNumber(abs(tree.v))
            return DigitalNumber(abs(float(x)))
        return abs(float(x))

    def sqrt(self, x):
        if isinstance(x, RationalNumber):
            return RationalNumber(Func("sqrt", x.tree))
        return math.sqrt(float(x))

    def pow(self, x, n):
        return RationalNumber(x) ** n if isinstance(x, RationalNumber) else DigitalNumber(float(x) ** float(n))

    def gcd(self, a, b):
        return math.gcd(int(float(a)), int(float(b)))

    def perm(self, n, k):
        return math.perm(int(float(n)), int(float(k)))

    def comb(self, n, k):
        return math.comb(int(float(n)), int(float(k)))

    def factorial(self, n):
        return math.factorial(int(float(n)))


class CalculusFuncs:
    def derivative(self, f, var="x", order=1):
        tree = parse_expr(f)
        for _ in range(order):
            tree = differentiate(tree, var)
        return RationalNumber(tree)

    def value_at(self, f, var="x", at=0):
        tree = parse_expr(f)
        from .exprtree import substitute
        return RationalNumber(substitute(tree, var, at))

    def limit(self, f, var="x", to=0, direction="both"):
        """极限。有理式/洛必达可精确；否则数值逼近（整数附近自动取精确值）。"""
        from .calculus import limit as _limit
        return _limit(f, var, to, direction)

    def limit_left(self, f, var="x", to=0):
        return self.limit(f, var, to, "left")

    def limit_right(self, f, var="x", to=0):
        return self.limit(f, var, to, "right")

    def integrate(self, f, var="x"):
        """不定积分（返回原函数，不含 +C）。"""
        from .calculus import integrate as _integrate
        try:
            return RationalNumber(_integrate(f, var))
        except Exception as exc:
            raise ValueError(f"无法解析积分：{exc}") from exc

    def integral(self, f, var="x", a=0, b=1):
        """定积分 ∫_a^b；符号失败自动转 Simpson 数值。"""
        from .calculus import definite_integral
        return definite_integral(f, var, a, b)

    def taylor(self, f, var="x", at=0, order=5):
        from .calculus import taylor as _taylor
        return _taylor(f, var, at, order)

    def gradient(self, f, variables=("x", "y")):
        from .calculus import gradient as _gradient
        return _gradient(f, variables)

    def limit_numeric(self, f, var="x", to=0, side="both"):
        """纯数值极限，不做符号化简。"""
        from .calculus import _numeric_limit, _parse_target
        tree = parse_expr(f)
        target, is_inf = _parse_target(to)
        return _numeric_limit(tree, var, target, is_inf, side)


class StatFuncs:
    @staticmethod
    def _values(data):
        if isinstance(data, Sequence):
            return list(data)
        return [v for v in data]

    def sum(self, data):
        vals = self._values(data)
        if not vals:
            return DigitalNumber(0)
        total = vals[0]
        for v in vals[1:]:
            total = total + v
        return total

    def product(self, data):
        vals = self._values(data)
        total = DigitalNumber(1) if not vals else vals[0]
        for v in vals[1:]:
            total = total * v
        return total

    def mean(self, data):
        vals = self._values(data)
        if not vals:
            raise ValueError("空数据没有均值")
        return self.sum(vals) / len(vals)

    def median(self, data):
        vals = sorted(float(v) for v in self._values(data))
        n = len(vals)
        if not n:
            raise ValueError("空数据没有中位数")
        return DigitalNumber(vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2)

    def variance(self, data, ddof=0):
        vals = [float(v) for v in self._values(data)]
        if not vals:
            raise ValueError("空数据没有方差")
        m = sum(vals) / len(vals)
        return DigitalNumber(sum((x - m) ** 2 for x in vals) / (len(vals) - ddof))

    def std(self, data, ddof=0):
        return DigitalNumber(math.sqrt(self.variance(data, ddof).value))

    def max(self, data):
        return self._values(data) and max(self._values(data), key=float)

    def min(self, data):
        return self._values(data) and min(self._values(data), key=float)

    def count(self, data):
        return len(self._values(data))


class SetFuncs:
    N = MathSet.named("N")
    Z = MathSet.named("Z")
    Q = MathSet.named("Q")
    R = MathSet.named("R")

    def union(self, a, b):
        return MathSet.parse(a).union(b)

    def intersect(self, a, b):
        return MathSet.parse(a).intersect(b)

    def difference(self, a, b):
        return MathSet.parse(a).difference(b)

    def complement(self, a, universe=None):
        return MathSet.parse(a).complement(universe)

    def contains(self, a, x):
        return MathSet.parse(a).contains(x)

    def is_empty(self, a):
        return not MathSet.parse(a).parts


class RationalFuncs:
    def simplify(self, e):
        return RationalNumber(e)

    def expand(self, e):
        return RationalNumber(tree_expand(parse_expr(e)))

    def factor(self, e):
        return RationalNumber(tree_factor(parse_expr(e)))

    def numerator(self, e):
        tree = simplify(parse_expr(e))
        if isinstance(tree, Const):
            return RationalNumber(tree.v.numerator)
        return RationalNumber(tree)

    def denominator(self, e):
        tree = simplify(parse_expr(e))
        if isinstance(tree, Const):
            return RationalNumber(tree.v.denominator)
        return RationalNumber(1)

    def to_float(self, e):
        return DigitalNumber(float(RationalNumber(e)))

    def is_exact(self, e):
        return isinstance(e, RationalNumber)


class PluralFuncs(ComplexFuncs):
    """复数域：初等复函数 + 复变（柯西-黎曼、留数、围道积分、复根）。"""

    def make(self, real, imag=0):
        return PluralNumber(real, imag)

    def real(self, z):
        return DigitalNumber(PluralNumber(z.value if isinstance(z, PluralNumber) else z).value.real)

    def imag(self, z):
        return DigitalNumber(PluralNumber(z.value if isinstance(z, PluralNumber) else z).value.imag)

    def conj(self, z):
        v = PluralNumber(z.value if isinstance(z, PluralNumber) else z).value
        return PluralNumber(v.conjugate())

    def arg(self, z):
        v = PluralNumber(z.value if isinstance(z, PluralNumber) else z).value
        return DigitalNumber(math.atan2(v.imag, v.real))

    def abs(self, z):
        v = PluralNumber(z.value if isinstance(z, PluralNumber) else z).value
        return DigitalNumber(abs(v))


class PhysicsFuncs:
    def convert(self, value, target):
        p = value if isinstance(value, PhysicsNumber) else PhysicsNumber(value)
        t = resolve_unit(target)
        if p.unit.vec != t.vec:
            raise ValueError(f"量纲不一致: {p.unit} ({dim_label(p.unit.vec)}) -> {t} ({dim_label(t.vec)})")
        return PhysicsNumber(p.si_value / t.factor, t)

    def dimensionality(self, value):
        p = value if isinstance(value, PhysicsNumber) else PhysicsNumber(value)
        return dim_label(p.unit.vec)

    def same_dimension(self, a, b):
        x = a if isinstance(a, PhysicsNumber) else PhysicsNumber(a)
        y = b if isinstance(b, PhysicsNumber) else PhysicsNumber(b)
        return x.unit.vec == y.unit.vec

    def to_si(self, value):
        p = value if isinstance(value, PhysicsNumber) else PhysicsNumber(value)
        return PhysicsNumber(p.si_value, "m") if p.unit.vec == resolve_unit("m").vec else p


class DigitalFuncs:
    def round(self, x, ndigits=0):
        return DigitalNumber(round(float(x), int(ndigits)))

    def epsilon(self):
        return DigitalNumber(2.220446049250313e-16)

    def abs(self, x):
        return DigitalNumber(abs(float(x)))

    def floor(self, x):
        return DigitalNumber(math.floor(float(x)))

    def ceil(self, x):
        return DigitalNumber(math.ceil(float(x)))

    def sqrt(self, x):
        return DigitalNumber(math.sqrt(float(x)))

    def pow(self, x, n):
        return DigitalNumber(float(x) ** float(n))

    def isclose(self, a, b, tol=1e-9):
        return abs(float(a) - float(b)) <= tol


def _scalar_out(v):
    from fractions import Fraction
    if isinstance(v, Fraction):
        return RationalNumber(v)
    if isinstance(v, float) and abs(v - round(v)) < 1e-12:
        return RationalNumber(int(round(v)))
    return DigitalNumber(v)


class LinalgFuncs:
    """矩阵 / 行列式 / 线性方程组。"""

    def matrix(self, rows):
        return Matrix(rows)

    def det(self, a):
        return _scalar_out(Matrix(a).det())

    def inv(self, a):
        return Matrix(a).inv()

    def rank(self, a):
        return Matrix(a).rank()

    def trace(self, a):
        return _scalar_out(Matrix(a).trace())

    def transpose(self, a):
        return Matrix(a).T

    def rref(self, a):
        return Matrix(a).rref()[0]

    def solve(self, a, b):
        return Matrix(a).solve(b)

    def identity(self, n):
        return Matrix.identity(int(n))

    def zeros(self, rows, cols=None):
        return Matrix.zeros(int(rows), int(cols) if cols is not None else None)

    def diag(self, values):
        return Matrix.diag(list(values))

    def is_singular(self, a):
        m = Matrix(a)
        if m.float_mode:
            return abs(m.det()) < 1e-12
        return m.det() == 0


class FunctionNamespace:
    def __init__(self, context=None, namespace=None):
        self._ctx = context
        self._ns = namespace
        self.math = MathFuncs()
        self.calculus = CalculusFuncs()
        self.stat = StatFuncs()
        self.set = SetFuncs()
        self.rational = RationalFuncs()
        self.plural = PluralFuncs()
        self.physics = PhysicsFuncs()
        self.digital = DigitalFuncs()
        self.linalg = LinalgFuncs()
        self.complex = self.plural  # ms.function.complex.* 等价于 ms.plural.function.*
        self._own = {
            "rational": self.rational,
            "plural": self.plural,
            "physics": self.physics,
            "digital": self.digital,
        }.get(namespace)

    def __getattr__(self, item):
        own = self.__dict__.get("_own")
        if own is not None and hasattr(own, item):
            return getattr(own, item)
        raise AttributeError(
            f"function.{item} 不存在；可用: math, calculus, stat, set, rational, plural, physics, digital, linalg"
        )
