"""MathScript 顶层对象：所有语法都是点链式表达。"""
import re

from .exprtree import Symbol, PI, E
from .parser import parse_expr
from .sets import MathSet
from .seq import Sequence
from .stream import StreamNamespace
from .functions import FunctionNamespace
from .values import DigitalNumber, RationalNumber, PluralNumber, PhysicsNumber

NAMESPACES = ("digital", "rational", "plural", "physics")


class NewNamespace:
    """new.xxx：构造变量。无参数 -> 空对象。"""

    def __init__(self, context, namespace=None):
        self._ctx = context
        self._ns = namespace

    @property
    def namespace(self):
        return self._ns or self._ctx.namespace

    def number(self, raw=None):
        ns = self.namespace
        if ns == "physics":
            if raw is None:
                return PhysicsNumber(0, "m")
            return PhysicsNumber(raw) if isinstance(raw, str) else PhysicsNumber(float(raw), "m")
        if ns == "rational":
            return RationalNumber(raw)
        if ns == "plural":
            return _parse_complex(raw)
        if raw is None:
            return DigitalNumber(0)
        if isinstance(raw, str):
            try:
                return DigitalNumber(float(raw))
            except ValueError:
                return DigitalNumber(float(RationalNumber(raw)))
        return DigitalNumber(float(raw))

    def set(self, raw=None):
        if self.namespace == "physics":
            raise ValueError("physics 命名空间不定义集合（避免无定义集合）")
        if self.namespace == "plural":
            raise NotImplementedError("复数域集合的存储规范尚未确定")
        return MathSet.parse(raw) if raw else MathSet.empty()

    def seq(self, expr=None, N=None):
        return Sequence(expr, N=N or self._ctx.seq_length, namespace=self.namespace)

    def expr(self, raw=None):
        return RationalNumber(raw)

    def latex(self, raw):
        return str(raw)


class NamespaceProxy:
    """ms.rational.function.simplify(...) / ms.rational.new.number(...)"""

    def __init__(self, name, context):
        self.name = name
        self._ctx = context
        self.function = FunctionNamespace(context, name)
        self.new = NewNamespace(context, name)

    def __repr__(self):
        return f"<namespace {self.name}>"


class MathScript:
    def __init__(self):
        self._namespace = "digital"
        self.seq_length = 10
        self.digital = NamespaceProxy("digital", self)
        self.rational = NamespaceProxy("rational", self)
        self.plural = NamespaceProxy("plural", self)
        self.physics = NamespaceProxy("physics", self)
        self.new = NewNamespace(self)
        self.function = FunctionNamespace(self)
        self.stream = StreamNamespace(self)
        self.pi = RationalNumber(Symbol(PI))
        self.e = RationalNumber(Symbol(E))

    @property
    def namespace(self):
        return self._namespace

    def use(self, ns):
        """using namespace xxx;"""
        name = ns.name if isinstance(ns, NamespaceProxy) else str(ns)
        if name not in NAMESPACES:
            raise ValueError(f"未知命名空间: {name}；可用: {', '.join(NAMESPACES)}")
        self._namespace = name
        return self

    def make_number(self, raw):
        return NewNamespace(self).number(raw)

    def matrix(self, rows):
        from .linalg import Matrix
        return Matrix(rows)

    def eye(self, n):
        from .linalg import Matrix
        return Matrix.identity(int(n))

    def __repr__(self):
        return f"<MathScript namespace={self._namespace}>"


def _parse_complex(raw):
    if raw is None:
        return PluralNumber(0)
    if isinstance(raw, (int, float, complex, PluralNumber)):
        return PluralNumber(raw if not isinstance(raw, PluralNumber) else raw.value)
    text = str(raw).replace(" ", "")
    m = re.match(r"^(-?\d*\.?\d*)([+-]?\d*\.?\d*)i$", text)
    if m:
        real = float(m.group(1)) if m.group(1) not in ("", "+", "-") else (1.0 if m.group(1) == "" else float(m.group(1) + "1"))
        imag_txt = m.group(2)
        if imag_txt in ("", "+"):
            imag = 1.0
        elif imag_txt == "-":
            imag = -1.0
        else:
            imag = float(imag_txt)
        return PluralNumber(real, imag)
    return PluralNumber(complex(text))
