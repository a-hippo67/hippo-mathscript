"""符号表达式树：有理数 / 根式 / pi / e 的精确表示与化简。纯标准库。"""
from fractions import Fraction
import math

PI = "pi"
E = "e"


class Node:
    __slots__ = ()

    def __add__(self, other):
        return Add(self, node(other))

    def __radd__(self, other):
        return Add(node(other), self)

    def __sub__(self, other):
        return Add(self, Mul(node(other), Const(-1)))

    def __rsub__(self, other):
        return Add(node(other), Mul(self, Const(-1)))

    def __mul__(self, other):
        return Mul(self, node(other))

    def __rmul__(self, other):
        return Mul(node(other), self)

    def __truediv__(self, other):
        o = node(other)
        return Mul(self, Pow(o, Const(-1)))

    def __rtruediv__(self, other):
        return Mul(node(other), Pow(self, Const(-1)))

    def __pow__(self, other):
        return Pow(self, node(other))

    def __neg__(self):
        return Mul(self, Const(-1))

    def diff(self, var):
        return differentiate(self, var)

    def evalf(self, env=None):
        return evaluate(self, env or {})


class Const(Node):
    __slots__ = ("v",)

    def __init__(self, v):
        self.v = Fraction(v) if not isinstance(v, Fraction) else v

    def __repr__(self):
        return f"{self.v.numerator}/{self.v.denominator}" if self.v.denominator != 1 else str(self.v.numerator)


class Symbol(Node):
    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return self.name


class Add(Node):
    __slots__ = ("children",)

    def __init__(self, *children):
        self.children = tuple(children)

    def __repr__(self):
        return "(" + "+".join(map(repr, self.children)) + ")"


class Mul(Node):
    __slots__ = ("children",)

    def __init__(self, *children):
        self.children = tuple(children)

    def __repr__(self):
        return "(" + "*".join(map(repr, self.children)) + ")"


class Pow(Node):
    __slots__ = ("base", "exp")

    def __init__(self, base, exp):
        self.base, self.exp = base, exp

    def __repr__(self):
        return f"({repr(self.base)}^{repr(self.exp)})"


class Func(Node):
    __slots__ = ("name", "arg")

    def __init__(self, name, arg):
        self.name, self.arg = name, arg

    def __repr__(self):
        return f"{self.name}({repr(self.arg)})"


def node(value):
    if isinstance(value, Node):
        return value
    if isinstance(value, bool):
        return Const(int(value))
    if isinstance(value, (int, Fraction)):
        return Const(value)
    if isinstance(value, float):
        raise TypeError("rational 命名空间不接受浮点数字面量；用 ms.new.number 按当前命名空间构造")
    raise TypeError(f"不能转为表达式节点: {value!r}")


# ---------- 化简 ----------

def _flatten(children, kind):
    out = []
    for child in children:
        if isinstance(child, kind):
            out.extend(_flatten(child.children, kind))
        else:
            out.append(simplify(child))
    return out


def _sqrt_int(n):
    """sqrt(n) -> (outside, inside)，如 sqrt(12) -> (2, 3)。"""
    if n < 0:
        return None
    outside, inside = 1, n
    p = 2
    while p * p <= inside:
        count = 0
        while inside % (p * p) == 0:
            inside //= p * p
            count += 1
        outside *= p ** count
        p += 1
    return outside, inside


def _as_const(node_):
    return node_.v if isinstance(node_, Const) else None


def _degree(node_):
    """多项式次数，用于把 x^3 排在 x^2 前面。"""
    if isinstance(node_, Symbol):
        return 1
    if isinstance(node_, Pow):
        e = _as_const(node_.exp)
        return _degree(node_.base) * (e if e is not None else 1)
    if isinstance(node_, Mul):
        return sum(_degree(c) for c in node_.children)
    if isinstance(node_, Func):
        return 0
    return 0


def _pi_ratio(node_):
    """若 node_ 是 r*pi，返回 Fraction r。"""
    if isinstance(node_, Symbol) and node_.name == PI:
        return Fraction(1)
    if isinstance(node_, Mul):
        coeff = Fraction(1)
        found = False
        for f in node_.children:
            if isinstance(f, Symbol) and f.name == PI:
                found = True
            elif isinstance(f, Const):
                coeff *= f.v
            else:
                return None
        return coeff if found else None
    return None


_SIN = {
    Fraction(0): Const(0), Fraction(1, 12): Add(Mul(Pow(Const(6), Const(Fraction(1, 2))), Const(Fraction(1, 4))), Mul(Pow(Const(2), Const(Fraction(1, 2))), Const(Fraction(-1, 4)))),
    Fraction(1, 6): Const(Fraction(1, 2)), Fraction(1, 4): Mul(Pow(Const(2), Const(Fraction(1, 2))), Const(Fraction(1, 2))),
    Fraction(1, 3): Mul(Pow(Const(3), Const(Fraction(1, 2))), Const(Fraction(1, 2))),
    Fraction(5, 12): Add(Mul(Pow(Const(6), Const(Fraction(1, 2))), Const(Fraction(1, 4))), Mul(Pow(Const(2), Const(Fraction(1, 2))), Const(Fraction(1, 4)))),
    Fraction(1, 2): Const(1),
}
_COS = {
    Fraction(0): Const(1),
    Fraction(1, 12): Add(Mul(Pow(Const(6), Const(Fraction(1, 2))), Const(Fraction(1, 4))), Mul(Pow(Const(2), Const(Fraction(1, 2))), Const(Fraction(1, 4)))),
    Fraction(1, 6): Mul(Pow(Const(3), Const(Fraction(1, 2))), Const(Fraction(1, 2))),
    Fraction(1, 4): Mul(Pow(Const(2), Const(Fraction(1, 2))), Const(Fraction(1, 2))),
    Fraction(1, 3): Const(Fraction(1, 2)),
    Fraction(5, 12): Add(Mul(Pow(Const(6), Const(Fraction(1, 2))), Const(Fraction(1, 4))), Mul(Pow(Const(2), Const(Fraction(1, 2))), Const(Fraction(-1, 4)))),
    Fraction(1, 2): Const(0),
}
_TAN = {
    Fraction(0): Const(0), Fraction(1, 6): Mul(Pow(Const(3), Const(Fraction(1, 2))), Const(Fraction(1, 3))),
    Fraction(1, 4): Const(1), Fraction(1, 3): Pow(Const(3), Const(Fraction(1, 2))),
}


def _exact_func(name, arg):
    ratio = _pi_ratio(arg)
    if ratio is None:
        return None
    r = ratio % 2
    sign = 1
    if r > 1:
        r -= 1
        sign = -1 if name in ("sin", "tan") else -1  # sin/cos 在第三象限同为负
    table = {"sin": _SIN, "cos": _COS, "tan": _TAN}.get(name)
    if table is None or r not in table:
        return None
    value = table[r]
    return simplify(Mul(value, Const(sign))) if sign == -1 else value


def simplify(n):
    if isinstance(n, (Const, Symbol, Func)):
        if isinstance(n, Func):
            arg = simplify(n.arg)
            exact = _exact_func(n.name, arg)
            if exact is not None:
                return simplify(exact)
            if n.name == "ln" and isinstance(arg, Symbol) and arg.name == E:
                return Const(1)
            if n.name == "exp" and isinstance(arg, Const) and arg.v == 0:
                return Const(1)
            return Func(n.name, arg)
        return n

    if isinstance(n, Add):
        const_sum = Fraction(0)
        coeffs = {}
        items = {}
        for term in _flatten(n.children, Add):
            c = _as_const(term)
            if c is not None:
                const_sum += c
                continue
            coeff = Fraction(1)
            rest = term
            if isinstance(term, Mul):
                inner = []
                for f in term.children:
                    fc = _as_const(f)
                    if fc is not None:
                        coeff *= fc
                    else:
                        inner.append(f)
                if not inner:
                    const_sum += coeff
                    continue
                rest = inner[0] if len(inner) == 1 else Mul(*inner)
            k = repr(rest)
            coeffs[k] = coeffs.get(k, Fraction(0)) + coeff
            items[k] = rest
        parts = []
        for k in sorted(items, key=lambda key: (-_degree(items[key]), key)):
            c = coeffs[k]
            if not c:
                continue
            parts.append(items[k] if c == 1 else Mul(Const(c), items[k]))
        if const_sum:
            parts.append(Const(const_sum))
        if not parts:
            return Const(0)
        return parts[0] if len(parts) == 1 else Add(*parts)

    if isinstance(n, Mul):
        const_prod = Fraction(1)
        powers = {}
        for factor in _flatten(n.children, Mul):
            c = _as_const(factor)
            if c is not None:
                const_prod *= c
                continue
            base, exp = (factor.base, factor.exp) if isinstance(factor, Pow) else (factor, Const(1))
            k = repr(base)
            powers[k] = (base, powers[k][1] + exp if k in powers else exp)
        parts = []
        for k in sorted(powers):
            base, exp = powers[k]
            e = _as_const(exp)
            if e is not None:
                if e == 0:
                    continue
                if e == 1:
                    parts.append(base)
                    continue
                bc = _as_const(base)
                if bc is not None:
                    if e.denominator == 1:
                        const_prod *= bc ** int(e)
                        continue
                    if e == Fraction(1, 2) and bc.denominator == 1 and bc >= 0:
                        sq = _sqrt_int(int(bc))
                        if sq:
                            outside, inside = sq
                            const_prod *= outside
                            if inside == 1:
                                continue
                            parts.append(Pow(Const(inside), Const(Fraction(1, 2))))
                            continue
                    if e == Fraction(-1, 2) and bc.denominator == 1 and bc > 0:
                        sq = _sqrt_int(int(bc))
                        if sq:
                            outside, inside = sq
                            root = Const(inside) if inside == 1 else Pow(Const(inside), Const(Fraction(1, 2)))
                            const_prod /= outside
                            parts.append(Pow(root, Const(-1)))
                            continue
                if isinstance(base, Pow):
                    base = Pow(base.base, simplify(Mul(base.exp, exp)))
                    parts.append(base)
                    continue
            parts.append(Pow(base, exp) if e != 1 else base)
        if const_prod == 0:
            return Const(0)
        if const_prod != 1:
            parts.insert(0, Const(const_prod))
        if not parts:
            return Const(1)
        return parts[0] if len(parts) == 1 else Mul(*parts)

    if isinstance(n, Pow):
        base, exp = simplify(n.base), simplify(n.exp)
        be, ee = _as_const(base), _as_const(exp)
        if ee is not None:
            if ee == 0:
                return Const(1)
            if ee == 1:
                return base
            if be is not None:
                if ee.denominator == 1:
                    return Const(be ** int(ee))
                if ee == Fraction(1, 2) and be >= 0 and be.denominator == 1:
                    sq = _sqrt_int(int(be))
                    if sq:
                        outside, inside = sq
                        if inside == 1:
                            return Const(outside)
                        if outside == 1:
                            return Pow(Const(inside), Const(Fraction(1, 2)))
                        return simplify(Mul(Const(outside), Pow(Const(inside), Const(Fraction(1, 2)))))
            if isinstance(base, Mul) and ee.denominator == 1:
                return simplify(Mul(*[Pow(f, exp) for f in base.children]))
            if isinstance(base, Pow):
                return simplify(Pow(base.base, Mul(base.exp, exp)))
        return Pow(base, exp)

    return n


def substitute(n, var, value):
    """把表达式中的变量替换为常数（用于数列求值）。"""
    if isinstance(n, Symbol):
        return Const(value) if n.name == var else n
    if isinstance(n, Const):
        return n
    if isinstance(n, Add):
        return simplify(Add(*[substitute(c, var, value) for c in n.children]))
    if isinstance(n, Mul):
        return simplify(Mul(*[substitute(c, var, value) for c in n.children]))
    if isinstance(n, Pow):
        return simplify(Pow(substitute(n.base, var, value), substitute(n.exp, var, value)))
    if isinstance(n, Func):
        return Func(n.name, substitute(n.arg, var, value))
    raise TypeError(n)


# ---------- 求值 ----------

def evaluate(n, env=None):
    env = env or {}
    if isinstance(n, Const):
        return float(n.v)
    if isinstance(n, Symbol):
        if n.name == PI:
            return math.pi
        if n.name == E:
            return math.e
        if n.name in env:
            return float(env[n.name])
        raise ValueError(f"未绑定的符号: {n.name}")
    if isinstance(n, Add):
        return sum(evaluate(c, env) for c in n.children)
    if isinstance(n, Mul):
        out = 1.0
        for c in n.children:
            out *= evaluate(c, env)
        return out
    if isinstance(n, Pow):
        b, e = evaluate(n.base, env), evaluate(n.exp, env)
        if b < 0 and abs(e - round(e)) > 1e-12:
            return complex(b) ** e
        return b ** e
    if isinstance(n, Func):
        a = evaluate(n.arg, env)
        f = {
            "sin": math.sin, "cos": math.cos, "tan": math.tan,
            "asin": math.asin, "acos": math.acos, "atan": math.atan,
            "ln": math.log, "log": math.log10, "exp": math.exp,
            "abs": abs, "sqrt": math.sqrt,
        }.get(n.name)
        if f is None:
            raise ValueError(f"未知函数: {n.name}")
        return f(a)
    raise TypeError(n)


# ---------- 求导 / 展开 / 因式分解 ----------

def differentiate(n, var):
    n = simplify(n)
    if isinstance(n, Const):
        return Const(0)
    if isinstance(n, Symbol):
        return Const(1) if n.name == var else Const(0)
    if isinstance(n, Add):
        return simplify(Add(*[differentiate(c, var) for c in n.children]))
    if isinstance(n, Mul):
        terms = []
        for i, f in enumerate(n.children):
            d = differentiate(f, var)
            if not (isinstance(d, Const) and d.v == 0):
                terms.append(Mul(*(n.children[:i] + (d,) + n.children[i + 1:])))
        return simplify(Add(*terms)) if terms else Const(0)
    if isinstance(n, Pow):
        e = _as_const(n.exp)
        if e is not None:
            return simplify(Mul(n.exp, Pow(n.base, n.exp - Const(1)), differentiate(n.base, var)))
        return simplify(Mul(n, Add(Mul(differentiate(n.base, var), Pow(n.base, Const(-1))),
                                    Mul(differentiate(n.exp, var), Func("ln", n.base)))))
    if isinstance(n, Func):
        d = differentiate(n.arg, var)
        outer = {
            "sin": lambda a: Func("cos", a),
            "cos": lambda a: Mul(Func("sin", a), Const(-1)),
            "tan": lambda a: Pow(Func("cos", a), Const(-2)),
            "exp": lambda a: Func("exp", a),
            "ln": lambda a: Pow(a, Const(-1)),
            "log": lambda a: Mul(Pow(a, Const(-1)), Pow(Const(10), Const(-1))),
            "sqrt": lambda a: Mul(Const(Fraction(1, 2)), Pow(a, Const(Fraction(-1, 2)))),
            "asin": lambda a: Pow(Add(Const(1), Mul(a, Const(-1)) ** Const(2)), Const(Fraction(-1, 2))),
            "acos": lambda a: Mul(Pow(Add(Const(1), Mul(a, Const(-1)) ** Const(2)), Const(Fraction(-1, 2))), Const(-1)),
            "atan": lambda a: Pow(Add(Const(1), Pow(a, Const(2))), Const(-1)),
        }.get(n.name)
        if outer is None:
            raise ValueError(f"无法求导: {n.name}")
        return simplify(Mul(outer(n.arg), d))
    raise TypeError(n)


def _mul_expand(a, b):
    if isinstance(a, Add) and isinstance(b, Add):
        return simplify(Add(*[simplify(Mul(x, y)) for x in a.children for y in b.children]))
    if isinstance(a, Add):
        return simplify(Add(*[simplify(Mul(x, b)) for x in a.children]))
    if isinstance(b, Add):
        return simplify(Add(*[simplify(Mul(a, y)) for y in b.children]))
    return simplify(Mul(a, b))


def expand(n):
    n = simplify(n)
    if isinstance(n, (Const, Symbol)):
        return n
    if isinstance(n, Add):
        return simplify(Add(*[expand(c) for c in n.children]))
    if isinstance(n, Mul):
        out = Const(1)
        for f in n.children:
            out = _mul_expand(out, expand(f))
        return out
    if isinstance(n, Pow):
        e = _as_const(n.exp)
        if e is None or e.denominator != 1 or e <= 0:
            return n
        base = expand(n.base)
        out = Const(1)
        for _ in range(int(e)):
            out = _mul_expand(out, base)
        return out
    if isinstance(n, Func):
        return Func(n.name, expand(n.arg))
    return n


def factor(n):
    n = simplify(n)
    if not isinstance(n, Add):
        return n
    terms = [expand(t) for t in n.children]
    common = None
    for t in terms:
        coeff = _as_const(t)
        if coeff is None:
            if isinstance(t, Mul):
                for f in t.children:
                    c = _as_const(f)
                    if c is not None:
                        coeff = c
                        break
            if coeff is None:
                coeff = Fraction(1)
        common = coeff if common is None else _gcd_fraction(common, coeff)
    if common is None or common <= 0:
        return n
    rest = []
    for t in terms:
        c = _as_const(t)
        if c is not None:
            rest.append(Const(c / common))
        elif isinstance(t, Mul):
            fs = list(t.children)
            for i, f in enumerate(fs):
                fc = _as_const(f)
                if fc is not None:
                    left = fc / common
                    fs[i] = Const(left) if left != 1 else None
                    fs = [x for x in fs if x is not None]
                    break
            rest.append(Mul(*fs) if len(fs) > 1 else fs[0])
        else:
            rest.append(Mul(Const(1 / common), t))
    inner = simplify(Add(*rest))
    return simplify(Mul(Const(common), inner))


def _gcd_fraction(a, b):
    from math import gcd
    a, b = Fraction(a), Fraction(b)
    return Fraction(gcd(a.numerator, b.numerator), a.denominator * b.denominator // gcd(a.denominator, b.denominator))


# ---------- LaTeX 输出 ----------

def latex(n):
    if isinstance(n, Const):
        v = n.v
        if v.denominator == 1:
            return str(v.numerator)
        sign = "-" if v < 0 else ""
        return rf"{sign}\frac{{{abs(v.numerator)}}}{{{v.denominator}}}"
    if isinstance(n, Symbol):
        return r"\pi" if n.name == PI else (r"e" if n.name == E else n.name)
    if isinstance(n, Add):
        out = ""
        for c in n.children:
            s = latex(c)
            if not out:
                out = s
            elif s.startswith("-"):
                out += " - " + s[1:]
            else:
                out += " + " + s
        return out
    if isinstance(n, Mul):
        c = _as_const(n.children[0]) if n.children else None
        rest = n.children[1:] if c is not None else list(n.children)
        pieces = []
        for f in rest:
            s = latex(f)
            if isinstance(f, Add):
                s = rf"\left({s}\right)"
            pieces.append(s)
        body = r" \cdot ".join(pieces) if pieces else ""
        if c is None:
            return body
        if c == 1:
            return body
        if c == -1:
            return "-" + body if body else "-1"
        if body and c.denominator != 1:
            sign = "-" if c.numerator < 0 else ""
            num = "" if abs(c.numerator) == 1 else str(abs(c.numerator))
            core = f"{num}{body}" if num else body
            return rf"{sign}\frac{{{core}}}{{{c.denominator}}}"
        if c.denominator == 1:
            prefix = f"({c.numerator})" if c < 0 else str(c.numerator)
            return prefix + (r" \cdot " + body if body else "")
        return rf"\frac{{{c.numerator}}}{{{c.denominator}}}" + (r" \cdot " + body if body else "")
    if isinstance(n, Pow):
        b = latex(n.base)
        if isinstance(n.base, (Add, Mul)):
            b = rf"\left({b}\right)"
        e = n.exp
        ev = _as_const(e)
        if ev == Fraction(1, 2):
            return rf"\sqrt{{{latex(n.base)}}}"
        if ev is not None and ev.denominator == 1 and abs(ev) < 10:
            return f"{b}^{ev.numerator}"
        return f"{b}^{{{latex(e)}}}"
    if isinstance(n, Func):
        if n.name == "abs":
            return rf"\left|{latex(n.arg)}\right|"
        if n.name in ("ln", "log") and isinstance(n.arg, Func) and n.arg.name == "abs":
            return rf"\{n.name}\left|{latex(n.arg.arg)}\right|"
        name = {"asin": "arcsin", "acos": "arccos", "atan": "arctan", "ln": "ln", "log": "log"}.get(n.name, n.name)
        return rf"\{name}\left({latex(n.arg)}\right)"
    return str(n)
