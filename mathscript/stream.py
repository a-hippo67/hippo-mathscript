"""stream.input / stream.output。output 只输出一个变量，默认 LaTeX。"""
import json

from .values import RationalNumber, DigitalNumber, PluralNumber, PhysicsNumber
from .sets import MathSet
from .seq import Sequence
from .linalg import Matrix

FORMATS = ("plain", "latex", "json", "csv", "table")
TYPES = ("number", "set", "seq", "expr", "latex", "auto")


def _latex_of(value):
    if hasattr(value, "latex"):
        return value.latex()
    if isinstance(value, (list, tuple)):
        return r"\left[" + ", ".join(_latex_of(v) for v in value) + r"\right]"
    if isinstance(value, str):
        return value
    return str(value)


def _plain_of(value):
    if isinstance(value, (Sequence, MathSet)):
        return value.plain()
    if isinstance(value, (RationalNumber, DigitalNumber, PluralNumber, PhysicsNumber)):
        return value.plain()
    return str(value)


def _json_of(value):
    def conv(v):
        if isinstance(v, (DigitalNumber, RationalNumber, PluralNumber, PhysicsNumber)):
            return v.value if hasattr(v, "value") else float(v)
        if isinstance(v, Sequence):
            return list(v)
        if isinstance(v, MathSet):
            return [repr(p) for p in v.parts] or v.domain
        if isinstance(v, Matrix):
            return [[int(x) if getattr(x, "denominator", None) == 1 else (float(x) if isinstance(x, float) else str(x))
                     for x in row] for row in v.data]
        raise TypeError(v)
    return json.dumps(value, default=conv, ensure_ascii=False)


class StreamNamespace:
    def __init__(self, context):
        self._ctx = context

    def output(self, value, fmt=None):
        if isinstance(value, str) and fmt is None:
            print(value)
            return None
        if fmt is not None and fmt not in FORMATS:
            raise ValueError(f"未知格式 {fmt!r}；可用: {', '.join(FORMATS)}")
        fmt = fmt or "latex"
        if fmt == "plain":
            print(_plain_of(value))
        elif fmt == "latex":
            print(_latex_of(value))
        elif fmt == "json":
            print(_json_of(value))
        elif fmt == "csv":
            rows = value.values if isinstance(value, Sequence) else value
            print(",".join(_plain_of(v) for v in rows))
        elif fmt == "table":
            rows = value.values if isinstance(value, Sequence) else value
            for i, v in enumerate(rows, 1):
                print(f"{i:>4} | {_plain_of(v)}")
        return None

    def input(self, type_spec="auto", prompt=None):
        if type_spec not in TYPES:
            raise ValueError(f"未知类型说明符 {type_spec!r}；可用: {', '.join(TYPES)}")
        if prompt:
            print(prompt)
        raw = input().strip()
        return self._convert(raw, type_spec)

    def _convert(self, raw, type_spec):
        ctx = self._ctx
        if type_spec == "latex":
            return raw
        if type_spec == "set":
            return MathSet.parse(raw)
        if type_spec == "seq":
            return Sequence(raw, N=ctx.seq_length, namespace=ctx.namespace)
        if type_spec == "expr":
            return RationalNumber(raw)
        if type_spec == "number":
            return ctx.make_number(raw)
        if type_spec == "auto":
            if raw in ("N", "Z", "Q", "R") or any(ch in raw for ch in "∪[]{}"):
                return MathSet.parse(raw)
            return ctx.make_number(raw)
        raise ValueError(type_spec)
