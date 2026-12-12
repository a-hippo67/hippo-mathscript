"""集合：区间 / 点 / 并集的数组表示。不使用空集、补集、并集符号作为存储。"""
import math
import re

from .parser import parse_expr
from .exprtree import evaluate

INF = math.inf
_DOMAIN_ORDER = {"N": 0, "Z": 1, "Q": 2, "R": 3}


class Interval:
    __slots__ = ("lo", "hi", "lo_open", "hi_open")

    def __init__(self, lo, hi, lo_open=True, hi_open=True):
        if lo > hi:
            raise ValueError(f"区间下界大于上界: {lo} > {hi}")
        self.lo, self.hi = lo, hi
        self.lo_open, self.hi_open = lo_open or lo == -INF, hi_open or hi == INF

    @property
    def is_point(self):
        return self.lo == self.hi and not self.lo_open and not self.hi_open

    def contains(self, x):
        x = float(x)
        lo_ok = x > self.lo or (x == self.lo and not self.lo_open)
        hi_ok = x < self.hi or (x == self.hi and not self.hi_open)
        return lo_ok and hi_ok

    def __repr__(self):
        l = "(" if self.lo_open else "["
        r = ")" if self.hi_open else "]"
        return f"{l}{_fmt(self.lo)}, {_fmt(self.hi)}{r}"

    def latex(self):
        l = "(" if self.lo_open else "["
        r = ")" if self.hi_open else "]"
        return f"{l}{_fmt(self.lo)}, {_fmt(self.hi)}{r}"


def _fmt(v):
    if v == INF:
        return r"\infty"
    if v == -INF:
        return r"-\infty"
    if isinstance(v, int):
        return str(v)
    return f"{v:g}" if isinstance(v, float) else str(v)


def _endpoint(text):
    text = text.strip()
    if text.lower() in ("inf", "+inf", r"\infty"):
        return INF
    if text.lower() in ("-inf", r"-\infty"):
        return -INF
    return evaluate(parse_expr(text))


def _parse_part(text):
    text = text.strip()
    if text.startswith("{") and text.endswith("}"):
        x = _endpoint(text[1:-1])
        return Interval(x, x, False, False)
    m = re.match(r"^([\[(])\s*(.*?)\s*,\s*(.*?)\s*([\])])$", text)
    if m:
        return Interval(_endpoint(m.group(2)), _endpoint(m.group(3)), m.group(1) == "(", m.group(4) == ")")
    # 单点未写花括号
    return Interval(_endpoint(text), _endpoint(text), False, False)


def _merge(intervals):
    items = sorted(intervals, key=lambda i: (i.lo, i.lo_open))
    out = []
    for cur in items:
        if not out:
            out.append(cur)
            continue
        prev = out[-1]
        touch = prev.hi < cur.lo or (prev.hi == cur.lo and (prev.hi_open or cur.lo_open))
        if touch:
            out.append(cur)
            continue
        hi, hi_open = (prev.hi, prev.hi_open) if prev.hi > cur.hi else (cur.hi, cur.hi_open)
        if prev.hi == cur.hi:
            hi_open = prev.hi_open and cur.hi_open
        out[-1] = Interval(prev.lo, hi, prev.lo_open, hi_open)
    return out


def _intersect_iv(a, b):
    lo, lo_open = (a.lo, a.lo_open) if a.lo > b.lo else (b.lo, b.lo_open)
    if a.lo == b.lo:
        lo_open = a.lo_open or b.lo_open
    hi, hi_open = (a.hi, a.hi_open) if a.hi < b.hi else (b.hi, b.hi_open)
    if a.hi == b.hi:
        hi_open = a.hi_open or b.hi_open
    if lo > hi or (lo == hi and (lo_open or hi_open)):
        return None
    return Interval(lo, hi, lo_open, hi_open)


def _complement_iv(iv):
    out = []
    if iv.lo > -INF:
        out.append(Interval(-INF, iv.lo, True, not iv.lo_open))
    if iv.hi < INF:
        out.append(Interval(iv.hi, INF, not iv.hi_open, True))
    return out


class MathSet:
    """domain 为数集限制，parts 为区间/点的并集。"""

    def __init__(self, parts=None, domain="R"):
        self.domain = domain
        self.parts = _merge(list(parts or []))

    @classmethod
    def named(cls, domain):
        return cls([], domain)

    @classmethod
    def empty(cls):
        return cls([], "empty")

    @property
    def is_empty(self):
        return self.domain == "empty"

    @classmethod
    def parse(cls, text):
        if isinstance(text, MathSet):
            return text
        if text is None or text == "":
            return cls()
        text = text.strip()
        if text in ("N", "Z", "Q", "R"):
            return cls.named(text)
        pieces = re.split(r"∪|\bunion\b|\|", text)
        parts = []
        for p in pieces:
            p = p.strip()
            if not p:
                continue
            if re.match(r"^[\[({]", p):
                parts.append(_parse_part(p))
            else:
                parts.append(_parse_part(p))
        return cls(parts)

    def contains(self, x):
        if self.domain == "empty":
            return False
        x = float(x)
        if self.domain == "N" and (x < 0 or x != int(x)):
            return False
        if self.domain == "Z" and x != int(x):
            return False
        return any(p.contains(x) for p in self.parts) if self.parts else True

    def union(self, other):
        other = MathSet.parse(other)
        if self.is_empty:
            return other
        if other.is_empty:
            return self
        domain = max(self.domain, other.domain, key=lambda d: _DOMAIN_ORDER[d])
        return MathSet(self.parts + other.parts, domain)

    def intersect(self, other):
        other = MathSet.parse(other)
        if self.is_empty or other.is_empty:
            return MathSet.empty()
        domain = min(self.domain, other.domain, key=lambda d: _DOMAIN_ORDER[d])
        parts = [r for a in self.parts for b in other.parts if (r := _intersect_iv(a, b)) is not None]
        if not self.parts:
            parts = list(other.parts)
        elif not other.parts:
            parts = list(self.parts)
        return MathSet(parts, domain)

    def difference(self, other):
        other = MathSet.parse(other)
        parts = []
        for a in self.parts:
            chunks = [a]
            for b in other.parts:
                new = []
                for c in chunks:
                    for piece in _split_difference(c, b):
                        new.append(piece)
                chunks = new
            parts.extend(chunks)
        if not self.parts:
            # 全集减去 other
            parts = []
            current = [Interval(-INF, INF, True, True)]
            for b in other.parts:
                nxt = []
                for c in current:
                    nxt.extend(_split_difference(c, b))
                current = nxt
            parts = current
        if not parts:
            return MathSet.empty()
        return MathSet(parts, self.domain)

    def complement(self, universe=None):
        universe = MathSet.parse(universe) if universe is not None else MathSet.named("R")
        return universe.difference(self)

    def __or__(self, other):
        return self.union(other)

    def __and__(self, other):
        return self.intersect(other)

    def __sub__(self, other):
        return self.difference(other)

    def __contains__(self, x):
        return self.contains(x)

    def __repr__(self):
        if self.is_empty:
            return "∅"
        body = " ∪ ".join(repr(p) for p in self.parts)
        if self.domain != "R":
            return f"{self.domain}" + (f" ∩ ({body})" if body else "")
        return body if body else "R"

    def latex(self):
        if self.is_empty:
            return r"\varnothing"
        body = r" \cup ".join(p.latex() for p in self.parts)
        if self.domain != "R":
            return rf"{self.domain}" + (rf" \cap \left({body}\right)" if body else "")
        return body if body else r"\mathbb{R}"

    plain = __repr__


def _split_difference(a, b):
    """区间 a 减去区间 b，返回 0~2 个区间。"""
    inter = _intersect_iv(a, b)
    if inter is None:
        return [a]
    out = []
    if a.lo < inter.lo or (a.lo == inter.lo and a.lo_open and not inter.lo_open):
        out.append(Interval(a.lo, inter.lo, a.lo_open, not inter.lo_open))
    if inter.hi < a.hi or (inter.hi == a.hi and a.hi_open and not inter.hi_open):
        out.append(Interval(inter.hi, a.hi, not inter.hi_open, a.hi_open))
    return [x for x in out if x.lo < x.hi or (x.lo == x.hi and not x.lo_open and not x.hi_open)]
