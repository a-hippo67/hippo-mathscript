"""mathscript —— 把 Math Script 的命名空间语法改写成 Python 点链式调用。

    import mathscript as ms
    ms.use(ms.rational)
    f = ms.new.expr("x^2 + 3*x + 1")
    ms.stream.output(ms.function.calculus.derivative(f, "x"))
"""
from .core import MathScript
from .values import DigitalNumber, RationalNumber, PluralNumber, PhysicsNumber
from .sets import MathSet, Interval
from .seq import Sequence
from .linalg import Matrix

ms = MathScript()

# 显式绑定，避免子模块名（stream / core 等）盖住同名对象
new = ms.new
function = ms.function
stream = ms.stream
digital = ms.digital
rational = ms.rational
plural = ms.plural
physics = ms.physics
use = ms.use
pi = ms.pi
e = ms.e


def __getattr__(name):
    """让 `import mathscript as ms` 后 ms.digital / ms.use / ms.namespace 直接可用。"""
    if name.startswith("__"):
        raise AttributeError(name)
    return getattr(ms, name)


__version__ = "0.1.0"
__all__ = [
    "ms", "MathScript",
    "DigitalNumber", "RationalNumber", "PluralNumber", "PhysicsNumber",
    "MathSet", "Interval", "Sequence", "Matrix",
]
