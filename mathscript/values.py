"""四种数值类型：digital / rational / plural / physics。"""
from fractions import Fraction

from .exprtree import Const, Symbol, PI, E, node, simplify, latex, evaluate
from .parser import parse_expr
from .units import resolve_unit, combine_units, dim_label


class DigitalNumber:
    """IEEE 754 浮点，近似计算。"""

    def __init__(self, value):
        self.value = float(value)

    def _bin(self, other, op):
        if isinstance(other, (DigitalNumber, RationalNumber, PluralNumber, int, float, Fraction)):
            return DigitalNumber(op(self.value, float(other)))
        return NotImplemented

    __add__ = lambda s, o: s._bin(o, lambda a, b: a + b)
    __radd__ = __add__
    __sub__ = lambda s, o: s._bin(o, lambda a, b: a - b)
    __rsub__ = lambda s, o: DigitalNumber(float(o) - s.value) if isinstance(o, (int, float, Fraction, RationalNumber)) else NotImplemented
    __mul__ = lambda s, o: s._bin(o, lambda a, b: a * b)
    __rmul__ = __mul__
    __truediv__ = lambda s, o: s._bin(o, lambda a, b: a / b)
    __rtruediv__ = lambda s, o: DigitalNumber(float(o) / s.value) if isinstance(o, (int, float, Fraction, RationalNumber)) else NotImplemented
    __pow__ = lambda s, o: DigitalNumber(s.value ** float(o))
    __neg__ = lambda s: DigitalNumber(-s.value)
    __float__ = lambda s: s.value
    __repr__ = lambda s: repr(s.value)
    __str__ = lambda s: str(s.value)
    __eq__ = lambda s, o: s.value == float(o) if isinstance(o, (DigitalNumber, RationalNumber, int, float, Fraction)) else NotImplemented

    def latex(self):
        return str(self.value)

    plain = __str__


class RationalNumber:
    """符号表达式树：分式、根式、pi、e 精确保留；混入浮点即退化为 digital。"""

    def __init__(self, source=None):
        if source is None:
            self.tree = None
        elif isinstance(source, str):
            self.tree = simplify(parse_expr(source))
        elif hasattr(source, "tree"):
            self.tree = simplify(source.tree)
        else:
            self.tree = simplify(node(source))

    @property
    def value(self):
        return evaluate(self.tree) if self.tree is not None else None

    def _other(self, other):
        if isinstance(other, RationalNumber):
            return other.tree
        if isinstance(other, (int, Fraction)) and not isinstance(other, bool):
            return node(other)
        if isinstance(other, float):
            return None  # 退化
        return NotImplemented

    def _bin(self, other, op, rop=None):
        o = self._other(other)
        if o is None:
            return DigitalNumber(op(float(self), float(other)))
        if o is NotImplemented:
            return NotImplemented
        if self.tree is None or o is None:
            return RationalNumber()
        return RationalNumber(op(self.tree, o) if rop is None else rop(self.tree, o))

    __add__ = lambda s, o: s._bin(o, lambda a, b: a + b)
    __radd__ = lambda s, o: s._bin(o, lambda a, b: b + a)
    __sub__ = lambda s, o: s._bin(o, lambda a, b: a - b)
    __rsub__ = lambda s, o: s._bin(o, lambda a, b: b - a)
    __mul__ = lambda s, o: s._bin(o, lambda a, b: a * b)
    __rmul__ = lambda s, o: s._bin(o, lambda a, b: b * a)
    __truediv__ = lambda s, o: s._bin(o, lambda a, b: a / b)
    __rtruediv__ = lambda s, o: s._bin(o, lambda a, b: b / a)
    __pow__ = lambda s, o: s._bin(o, lambda a, b: a ** b)
    __neg__ = lambda s: RationalNumber(s.tree * Const(-1)) if s.tree is not None else RationalNumber()

    def __float__(self):
        return self.value

    def __eq__(self, other):
        o = self._other(other)
        if o is NotImplemented:
            return NotImplemented
        if self.tree is None:
            return o is None
        return repr(simplify(self.tree - o)) == repr(Const(0))

    def __repr__(self):
        return self.latex()

    def latex(self):
        return latex(self.tree) if self.tree is not None else "∅"

    def plain(self):
        return str(self.value) if self.tree is not None else "∅"

    def diff(self, var="x"):
        from .exprtree import differentiate
        return RationalNumber(differentiate(self.tree, var))

    def evalf(self, env=None):
        return evaluate(self.tree, env or {})


class PluralNumber:
    """所有数字都是复数，虚部可为 0。"""

    def __init__(self, real=0, imag=0):
        if isinstance(real, complex):
            self.value = complex(real)
        else:
            self.value = complex(float(real), float(imag))

    def _coerce(self, other):
        if isinstance(other, PluralNumber):
            return other.value
        if isinstance(other, (int, float, Fraction, RationalNumber, DigitalNumber)):
            return complex(float(other))
        return NotImplemented

    def __add__(self, o):
        v = self._coerce(o)
        return PluralNumber(self.value + v) if v is not NotImplemented else NotImplemented

    __radd__ = __add__

    def __sub__(self, o):
        v = self._coerce(o)
        return PluralNumber(self.value - v) if v is not NotImplemented else NotImplemented

    def __rsub__(self, o):
        v = self._coerce(o)
        return PluralNumber(v - self.value) if v is not NotImplemented else NotImplemented

    def __mul__(self, o):
        v = self._coerce(o)
        return PluralNumber(self.value * v) if v is not NotImplemented else NotImplemented

    __rmul__ = __mul__

    def __truediv__(self, o):
        v = self._coerce(o)
        return PluralNumber(self.value / v) if v is not NotImplemented else NotImplemented

    def __rtruediv__(self, o):
        v = self._coerce(o)
        return PluralNumber(v / self.value) if v is not NotImplemented else NotImplemented

    def __pow__(self, o):
        v = self._coerce(o)
        return PluralNumber(self.value ** v) if v is not NotImplemented else NotImplemented

    def __repr__(self):
        r, i = self.value.real, self.value.imag
        if i == 0:
            return f"{r:g}"
        if r == 0:
            return f"{i:g}i"
        return f"({r:g}{'+' if i > 0 else '-'}{abs(i):g}i)"

    def latex(self):
        r, i = self.value.real, self.value.imag
        if i == 0:
            return f"{r:g}"
        sign = "+" if i > 0 else "-"
        return f"{r:g} {sign} {abs(i):g}i" if r else f"{i:g}i"

    def plain(self):
        return repr(self)


class PhysicsNumber:
    """数值 + 单位；量纲不一致的加减会报错。"""

    def __init__(self, value, unit="m"):
        if isinstance(value, str):
            import re
            m = re.match(r"^\s*(-?\d+(?:\.\d+)?)\s*([A-Za-z°/·\^]+(?:/[A-Za-z]+)?)\s*$", value)
            if not m:
                raise ValueError(f"无法解析带单位数值: {value!r}")
            value, unit = float(m.group(1)), m.group(2)
        if isinstance(value, (int, float, Fraction, RationalNumber, DigitalNumber)):
            self.value = float(value)
        else:
            raise TypeError(value)
        self.unit = resolve_unit(unit)

    @property
    def si_value(self):
        return self.value * self.unit.factor

    def _scalar(self, other, op, rop=False):
        if isinstance(other, (int, float, Fraction, RationalNumber, DigitalNumber)):
            v = float(other)
            return PhysicsNumber(op(v, self.value) if rop else op(self.value, v), self.unit)
        return NotImplemented

    def __add__(self, o):
        if isinstance(o, PhysicsNumber):
            if self.unit.vec != o.unit.vec:
                raise ValueError(f"量纲不一致: {self.unit} 与 {o.unit}")
            return PhysicsNumber((self.si_value + o.si_value) / self.unit.factor, self.unit)
        return self._scalar(o, lambda a, b: a + b)

    __radd__ = __add__

    def __sub__(self, o):
        if isinstance(o, PhysicsNumber):
            if self.unit.vec != o.unit.vec:
                raise ValueError(f"量纲不一致: {self.unit} 与 {o.unit}")
            return PhysicsNumber((self.si_value - o.si_value) / self.unit.factor, self.unit)
        return self._scalar(o, lambda a, b: a - b)

    def __rsub__(self, o):
        return self._scalar(o, lambda a, b: b - a, rop=True)

    def __mul__(self, o):
        if isinstance(o, PhysicsNumber):
            return PhysicsNumber(self.value * o.value, combine_units(self.unit, o.unit))
        return self._scalar(o, lambda a, b: a * b)

    __rmul__ = __mul__

    def __truediv__(self, o):
        if isinstance(o, PhysicsNumber):
            return PhysicsNumber(self.value / o.value, combine_units(self.unit, o.unit, -1))
        return self._scalar(o, lambda a, b: a / b)

    def __rtruediv__(self, o):
        return self._scalar(o, lambda a, b: b / a, rop=True)

    def __repr__(self):
        return f"{self.value:g} {self.unit.name}"

    def latex(self):
        return rf"{self.value:g}\,\mathrm{{{self.unit.name}}}"

    def plain(self):
        return repr(self)

    def dimensionality(self):
        return dim_label(self.unit.vec)
