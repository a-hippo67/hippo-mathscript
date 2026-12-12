"""高等数学引擎：极限、积分（不定/定）、泰勒展开、梯度。"""
import math
from fractions import Fraction

from .exprtree import (
    Const, Symbol, Add, Mul, Pow, Func, simplify, expand, substitute,
    differentiate, evaluate, latex as tree_latex,
)
from .parser import parse_expr
from .values import RationalNumber, DigitalNumber

MAX_DEG = 16
MAX_TERMS = 400


class IntegrationError(ValueError):
    pass


def _const_of(t):
    return t.v if isinstance(t, Const) else None


# ---------- 多项式 ----------

def _convolve(a, b):
    if len(a) * len(b) > MAX_TERMS:
        return None
    out = {}
    for ka, va in a.items():
        for kb, vb in b.items():
            k = ka + kb
            if k > MAX_DEG:
                return None
            out[k] = out.get(k, Fraction(0)) + va * vb
    return out


def _poly_pow(a, n):
    out = {0: Fraction(1)}
    for _ in range(n):
        out = _convolve(out, a)
        if out is None:
            return None
    return out


def poly_coeffs(t, var):
    """t 关于 var 的多项式系数 {次数: 系数}；不是多项式返回 None。"""
    return _poly(expand(simplify(t)), var)


def _poly(t, var):
    if isinstance(t, Const):
        return {0: t.v}
    if isinstance(t, Symbol):
        return {1: Fraction(1)} if t.name == var else None
    if isinstance(t, Add):
        out = {}
        for c in t.children:
            p = _poly(c, var)
            if p is None:
                return None
            for k, v in p.items():
                out[k] = out.get(k, Fraction(0)) + v
        return out or {0: Fraction(0)}
    if isinstance(t, Mul):
        out = {0: Fraction(1)}
        for c in t.children:
            p = _poly(c, var)
            if p is None:
                return None
            out = _convolve(out, p)
            if out is None:
                return None
        return out
    if isinstance(t, Pow):
        e = _const_of(t.exp)
        if e is None or e.denominator != 1 or e < 0:
            return None
        base = _poly(t.base, var)
        if base is None:
            return None
        return _poly_pow(base, int(e))
    return None


def poly_tree(coeffs, var):
    terms = []
    for deg in sorted(coeffs, reverse=True):
        c = coeffs[deg]
        if c == 0:
            continue
        if deg == 0:
            terms.append(Const(c))
        elif deg == 1:
            terms.append(Mul(Const(c), Symbol(var)) if c != 1 else Symbol(var))
        else:
            p = Pow(Symbol(var), Const(deg))
            terms.append(Mul(Const(c), p) if c != 1 else p)
    if not terms:
        return Const(0)
    return simplify(Add(*terms))


def _div_linear(coeffs, root):
    """多项式除以 (x - root)；整除返回商系数，否则 None。"""
    deg = _degree(coeffs)
    if deg < 1:
        return None
    dense = [coeffs.get(k, Fraction(0)) for k in range(deg, -1, -1)]
    out = [dense[0]]
    for a in dense[1:]:
        out.append(a + root * out[-1])
    if out[-1] != 0:
        return None
    return {deg - 1 - i: c for i, c in enumerate(out[:-1])}


def _poly_deriv(coeffs):
    return {deg - 1: c * deg for deg, c in coeffs.items() if deg > 0 and c != 0}


def _poly_eval(coeffs, x):
    out = Fraction(0)
    for deg, c in coeffs.items():
        out += c * Fraction(x) ** deg
    return out


def _degree(coeffs):
    return max((d for d, c in coeffs.items() if c != 0), default=-1)


def as_rational(t, var):
    """把表达式写成 (分子多项式, 分母多项式)；不能表示为有理式返回 None。"""
    t = simplify(t)
    p = _poly(t, var)
    if p is not None:
        return p, {0: Fraction(1)}
    if isinstance(t, Pow):
        e = _const_of(t.exp)
        if e is not None and e.denominator == 1 and e < 0:
            inner = as_rational(t.base, var)
            if inner is None:
                return None
            n, d = inner
            k = -int(e)
            return _poly_pow(d, k), _poly_pow(n, k)
        return None
    if isinstance(t, Mul):
        num, den = {0: Fraction(1)}, {0: Fraction(1)}
        for c in t.children:
            part = as_rational(c, var)
            if part is None:
                return None
            num = _convolve(num, part[0])
            den = _convolve(den, part[1])
            if num is None or den is None:
                return None
        return num, den
    if isinstance(t, Add):
        parts = [as_rational(c, var) for c in t.children]
        if any(p is None for p in parts):
            return None
        den = {0: Fraction(1)}
        for _, d in parts:
            den = _convolve(den, d)
            if den is None:
                return None
        num = {0: Fraction(0)}
        for i, (n, d) in enumerate(parts):
            others = {0: Fraction(1)}
            for j, (_, dj) in enumerate(parts):
                if i != j:
                    others = _convolve(others, dj)
                    if others is None:
                        return None
            term = _convolve(n, others)
            if term is None:
                return None
            for k, v in term.items():
                num[k] = num.get(k, Fraction(0)) + v
        return num, den
    return None


# ---------- 极限 ----------

def _contains(t, var):
    if isinstance(t, Symbol):
        return t.name == var
    if isinstance(t, Const):
        return False
    if isinstance(t, (Add, Mul)):
        return any(_contains(c, var) for c in t.children)
    if isinstance(t, Pow):
        return _contains(t.base, var) or _contains(t.exp, var)
    if isinstance(t, Func):
        return _contains(t.arg, var)
    return False


def _subst_value(t, var, x):
    """代入后若得到常数返回 Fraction，否则 None。"""
    try:
        s = simplify(substitute(t, var, x))
    except (ZeroDivisionError, ValueError, OverflowError):
        return None
    if isinstance(s, Const):
        return s.v
    if not _contains(s, var):
        try:  # sin(0)、exp(0) 这类要数值算一下才成常数
            v = evaluate(s, {})
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            return None
        if isinstance(v, complex) or not math.isfinite(v):
            return None
        return Fraction(v).limit_denominator(10 ** 9)
    return None


def _wrap(v):
    if isinstance(v, Fraction):
        return RationalNumber(Const(v))
    if v == math.inf:
        return DigitalNumber(math.inf)
    if v == -math.inf:
        return DigitalNumber(-math.inf)
    if abs(v - round(v)) < 1e-9 and abs(v) < 1e15:
        return RationalNumber(round(v))
    return DigitalNumber(v)


def _parse_target(to):
    if isinstance(to, str):
        s = to.strip().lower()
        if s in ("inf", "+inf", "oo", "+oo", "∞", r"\infty"):
            return math.inf, True
        if s in ("-inf", "-oo", "-∞", r"-\infty"):
            return -math.inf, True
        return float(parse_expr(to).evalf()), False
    value = float(to)
    return value, math.isinf(value)


def limit(expr, var="x", to=0, direction="both"):
    tree = parse_expr(expr)
    target, is_inf = _parse_target(to)

    if not is_inf:
        v = _subst_value(tree, var, target)
        if v is not None:
            return _wrap(v)
        # 0/0 型：洛必达，最多 6 次
        cur = tree
        for _ in range(6):
            rat = as_rational(cur, var)
            if rat is None:
                break
            num, den = rat
            if _poly_eval(den, target) != 0 or _poly_eval(num, target) != 0:
                break
            dnum = differentiate(poly_tree(num, var), var)
            dden = differentiate(poly_tree(den, var), var)
            if isinstance(dden, Const) and dden.v == 0:
                break
            cur = simplify(Mul(dnum, Pow(dden, Const(-1))))
            v = _subst_value(cur, var, target)
            if v is not None:
                return _wrap(v)
        # 有理函数在极点处可能在别的方向发散，交给数值
    else:
        rat = as_rational(tree, var)
        if rat is not None:
            num, den = rat
            dn, dd = _degree(num), _degree(den)
            if dn < dd:
                return RationalNumber(0)
            if dn == dd:
                return _wrap(num[dn] / den[dd])
            lead = num[dn] / den[dd]
            sign = 1 if lead > 0 else -1
            if (direction == "left" and (dn - dd) % 2 == 1):
                sign = -sign
            return DigitalNumber(math.inf * sign)

    return _numeric_limit(tree, var, target, is_inf, direction)


def _numeric_limit(tree, var, target, is_inf, direction):
    def f(x):
        return evaluate(substitute(tree, var, x), {})

    if is_inf:
        vals = []
        for k in (2, 3, 4, 5, 6):
            try:
                vals.append(f(10.0 ** k if target > 0 else -(10.0 ** k)))
            except (OverflowError, ZeroDivisionError, ValueError):
                vals.append(float("nan"))
        good = [v for v in vals if not isinstance(v, complex) and math.isfinite(v)]
        if not good:
            return DigitalNumber(math.inf)
        if len(good) >= 2 and abs(good[-1] - good[-2]) < 1e-6 * max(1.0, abs(good[-1])):
            return _wrap(good[-1])
        if all(good[i] < good[i + 1] for i in range(len(good) - 1)):
            return DigitalNumber(math.inf)
        if all(good[i] > good[i + 1] for i in range(len(good) - 1)):
            return DigitalNumber(-math.inf)
        return _wrap(good[-1])

    sides = {"both": (1, -1), "left": (-1,), "right": (1,)}[direction]
    samples = []
    for eps in (1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7):
        for sgn in sides:
            try:
                samples.append(f(target + sgn * eps))
            except (ZeroDivisionError, ValueError, OverflowError):
                pass
    good = [v for v in samples if isinstance(v, (int, float)) and math.isfinite(v)]
    if not good:
        return DigitalNumber(math.nan)
    if abs(good[-1]) > 1e6:
        return DigitalNumber(math.inf if good[-1] > 0 else -math.inf)
    tail = good[-3:] if len(good) >= 3 else good
    return _wrap(sum(tail) / len(tail))


# ---------- 积分 ----------

def _const_wrt(t, var):
    if isinstance(t, Const):
        return True
    if isinstance(t, Symbol):
        return t.name != var
    if isinstance(t, Add) or isinstance(t, Mul):
        return all(_const_wrt(c, var) for c in t.children)
    if isinstance(t, Pow):
        return _const_wrt(t.base, var) and _const_wrt(t.exp, var)
    if isinstance(t, Func):
        return _const_wrt(t.arg, var)
    return True


def _linear(t, var):
    """若 t = a*var + b，返回 (a, b)。"""
    p = poly_coeffs(t, var)
    if p is None or _degree(p) > 1:
        return None
    return p.get(1, Fraction(0)), p.get(0, Fraction(0))


def integrate(expr, var="x"):
    tree = parse_expr(expr) if not hasattr(expr, "kind") else expr
    return _integ(simplify(tree), var)


def _integ(t, var):
    if _const_wrt(t, var):
        return simplify(Mul(t, Symbol(var)))
    if isinstance(t, Symbol) and t.name == var:
        return simplify(Mul(Const(Fraction(1, 2)), Pow(t, Const(2))))
    if isinstance(t, Add):
        return simplify(Add(*[_integ(c, var) for c in t.children]))
    if isinstance(t, Mul):
        consts = [c for c in t.children if _const_wrt(c, var)]
        deps = [c for c in t.children if not _const_wrt(c, var)]
        if len(deps) == 1:
            factor = consts[0] if len(consts) == 1 else (Mul(*consts) if consts else Const(1))
            return simplify(Mul(factor, _integ(deps[0], var)))
        raise IntegrationError(f"乘积无法逐项积分: {tree_latex(t)}")
    if isinstance(t, Pow):
        e = _const_of(t.exp)
        lin = _linear(t.base, var)
        if e is not None and lin is not None:
            a, _b = lin
            if a == 0:
                return simplify(Mul(t, Symbol(var)))
            if e == -1:
                return simplify(Mul(Const(1 / a), Func("ln", Func("abs", t.base))))
            return simplify(Mul(Const(1 / (a * (e + 1))), Pow(t.base, Const(e + 1))))
        raise IntegrationError(f"幂函数无法积分: {tree_latex(t)}")
    if isinstance(t, Func):
        lin = _linear(t.arg, var)
        a = lin[0] if lin else Fraction(0)
        if a != 0:
            if t.name == "sin":
                return simplify(Mul(Const(-1 / a), Func("cos", t.arg)))
            if t.name == "cos":
                return simplify(Mul(Const(1 / a), Func("sin", t.arg)))
            if t.name == "exp":
                return simplify(Mul(Const(1 / a), Func("exp", t.arg)))
        if t.name == "ln" and isinstance(t.arg, Symbol) and t.arg.name == var:
            x = Symbol(var)
            return simplify(Add(Mul(x, Func("ln", x)), Mul(Const(-1), x)))
        raise IntegrationError(f"函数无法积分: {tree_latex(t)}")
    raise IntegrationError(f"无法积分: {tree_latex(t)}")


def _simpson(tree, var, a, b, n=2000):
    if n % 2:
        n += 1
    h = (b - a) / n

    def f(x):
        return evaluate(substitute(tree, var, x), {})

    total = f(a) + f(b)
    for i in range(1, n):
        total += (4 if i % 2 else 2) * f(a + i * h)
    return total * h / 3


def definite_integral(expr, var="x", a=0, b=1):
    tree = parse_expr(expr)
    try:
        F = _integ(simplify(tree), var)
        va, vb = _subst_value(F, var, a), _subst_value(F, var, b)
        if va is not None and vb is not None:
            return _wrap(vb - va)
    except IntegrationError:
        pass
    return DigitalNumber(_simpson(tree, var, a, b))


# ---------- 级数 / 梯度 ----------

def taylor(expr, var="x", at=0, order=5):
    tree = parse_expr(expr)
    total = Const(0)
    base = Symbol(var) if at == 0 else Add(Symbol(var), Const(-at))
    for k in range(order + 1):
        d = tree
        for _ in range(k):
            d = differentiate(d, var)
        coef = _subst_value(d, var, at)
        if coef is None:
            raise ValueError(f"在 {at} 处第 {k} 阶导数不存在")
        term = Const(coef / Fraction(math.factorial(k)))
        total = Add(total, term if k == 0 else Mul(term, Pow(base, Const(k))))
    return RationalNumber(simplify(total))


def gradient(expr, variables=("x", "y")):
    tree = parse_expr(expr)
    return [RationalNumber(differentiate(tree, v)) for v in variables]
