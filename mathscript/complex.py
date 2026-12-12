"""复变函数：初等复函数、欧拉公式/极坐标、柯西-黎曼检验、留数、围道积分、复根。"""
import cmath
import math
from fractions import Fraction

from .exprtree import (
    Const, Symbol, Add, Mul, Pow, Func, simplify, substitute, differentiate,
    latex as tree_latex,
)
from .parser import parse_expr
from .values import PluralNumber, RationalNumber, DigitalNumber

PI = math.pi


def _c(z):
    return z.value if isinstance(z, PluralNumber) else complex(z)


def _wrap(w):
    return PluralNumber(w)


class ComplexFuncs:
    # ---------- 初等复函数 ----------
    def exp(self, z):
        return _wrap(cmath.exp(_c(z)))

    def ln(self, z):
        """主值对数 ln|z| + i·arg z（-π < arg ≤ π）。"""
        return _wrap(cmath.log(_c(z)))

    def sqrt(self, z):
        return _wrap(cmath.sqrt(_c(z)))

    def pow(self, z, w):
        return _wrap(cmath.exp(_c(w) * cmath.log(_c(z))))

    def sin(self, z):
        return _wrap(cmath.sin(_c(z)))

    def cos(self, z):
        return _wrap(cmath.cos(_c(z)))

    def tan(self, z):
        return _wrap(cmath.tan(_c(z)))

    def sinh(self, z):
        return _wrap(cmath.sinh(_c(z)))

    def cosh(self, z):
        return _wrap(cmath.cosh(_c(z)))

    def tanh(self, z):
        return _wrap(cmath.tanh(_c(z)))

    def asin(self, z):
        return _wrap(cmath.asin(_c(z)))

    def acos(self, z):
        return _wrap(cmath.acos(_c(z)))

    def atan(self, z):
        return _wrap(cmath.atan(_c(z)))

    # ---------- 极坐标 / 欧拉 ----------
    def polar(self, z):
        w = _c(z)
        return PluralNumber(abs(w)), PluralNumber(cmath.phase(w))

    def from_polar(self, r, theta):
        return PluralNumber(cmath.rect(float(r), float(theta)))

    def euler(self, theta):
        """e^{iθ} = cosθ + i·sinθ"""
        return PluralNumber(cmath.rect(1.0, float(theta)))

    def expi_pi(self):
        return PluralNumber(cmath.exp(1j * PI))

    def is_real(self, z, tol=1e-12):
        return abs(_c(z).imag) <= tol

    # ---------- 柯西-黎曼 ----------
    def analytic(self, u, v, x="x", y="y"):
        """f = u(x,y) + i·v(x,y) 是否解析：u_x = v_y 且 u_y = -v_x。"""
        ut, vt = parse_expr(u), parse_expr(v)
        ux = simplify(differentiate(ut, x))
        uy = simplify(differentiate(ut, y))
        vx = simplify(differentiate(vt, x))
        vy = simplify(differentiate(vt, y))
        r1 = simplify(Add(ux, Mul(vy, Const(-1))))
        r2 = simplify(Add(uy, vx))
        ok = isinstance(r1, Const) and r1.v == 0 and isinstance(r2, Const) and r2.v == 0
        return {
            "analytic": ok,
            "u_x": RationalNumber(ux), "u_y": RationalNumber(uy),
            "v_x": RationalNumber(vx), "v_y": RationalNumber(vy),
            "u_x-v_y": RationalNumber(r1), "u_y+v_x": RationalNumber(r2),
        }

    # ---------- 留数 ----------
    def residue(self, f, z0=0, order=1, var="z"):
        """Res_{z=z0} f：符号可算则精确，否则小圆周数值。"""
        try:
            tree = parse_expr(f)
        except Exception:
            return _residue_numeric(f, z0, order, var)
        m = int(order)
        try:
            if isinstance(z0, (complex, PluralNumber)):
                raise TypeError("复极点交给数值")
            from .calculus import as_rational, _div_linear, _poly_eval, _poly_deriv
            rat = as_rational(tree, var)
            if rat is not None:
                num, den = rat
                while True:  # 约掉公共的 (z - z0)
                    qn, qd = _div_linear(num, z0), _div_linear(den, z0)
                    if qn is None or qd is None:
                        break
                    num, den = qn, qd
                mult, d = 0, den
                while _poly_eval(d, z0) == 0:
                    q = _div_linear(d, z0)
                    if q is None:
                        break
                    d, mult = q, mult + 1
                if mult == 0:
                    return RationalNumber(0)  # 连续点，留数为 0
                if mult == 1 and _poly_eval(num, z0) != 0:  # 简单极点：num(z0)/den'(z0)
                    return RationalNumber(_poly_eval(num, z0) / _poly_eval(_poly_deriv(den), z0))
            base = Symbol(var) if z0 == 0 else Add(Symbol(var), Const(-z0))
            g = simplify(Mul(tree, Pow(base, Const(m))))
            for _ in range(m - 1):
                g = differentiate(g, var)
            value = simplify(substitute(g, var, z0))
            if isinstance(value, Const):
                return RationalNumber(value.v / Fraction(math.factorial(m - 1)))
        except (TypeError, ZeroDivisionError, ValueError):
            pass
        return _residue_numeric(f, z0, order, var)

    def residue_numeric(self, f, z0=0, order=1, var="z"):
        return _residue_numeric(f, z0, order, var)

    def contour(self, f, center=0, radius=1, n=2000, var="z"):
        """沿圆 |z - center| = radius 逆时针积分 ∮ f dz（数值）。"""
        tree = parse_expr(f) if isinstance(f, str) else f
        c = complex(center.value if isinstance(center, PluralNumber) else center)
        r = float(radius)
        total = 0j
        h = 2 * PI / n
        for i in range(n):
            theta = i * h
            z = c + r * cmath.exp(1j * theta)
            dz_dtheta = 1j * r * cmath.exp(1j * theta)
            total += _eval_complex(tree, {var: z}) * dz_dtheta
        return _wrap(total * h)

    def residues_sum(self, f, poles, orders=None, var="z"):
        """闭合围道内各极点留数之和乘以 2πi（留数定理）。"""
        if orders is None:
            orders = [1] * len(poles)
        total = 0
        for p, m in zip(poles, orders):
            res = self.residue(f, p, m, var)
            total += _c(res)
        return _wrap(2j * PI * total)

    # ---------- 多项式复根 ----------
    def roots(self, coeffs, tol=1e-12, max_iter=500):
        """多项式全部复根（Durand-Kerner）。coeffs 按降幂。"""
        cs = [complex(x.value if isinstance(x, PluralNumber) else x) for x in coeffs]
        while cs and abs(cs[0]) == 0:
            cs.pop(0)
        if len(cs) <= 1:
            return []
        n = len(cs) - 1
        lead = cs[0]
        cs = [c / lead for c in cs]
        roots = [0.4 + 0.9j]
        for k in range(1, n):
            roots.append(roots[-1] * (0.4 + 0.9j))
        for _ in range(max_iter):
            delta = 0.0
            for i in range(n):
                num = _poly_eval_complex(cs, roots[i])
                den = 1 + 0j
                for j in range(n):
                    if i != j:
                        den *= roots[i] - roots[j]
                if den == 0:
                    continue
                step = num / den
                roots[i] -= step
                delta = max(delta, abs(step))
            if delta < tol:
                break
        return [_clean_root(r) for r in roots]


def _poly_eval_complex(cs, z):
    out = 0j
    for c in cs:
        out = out * z + c
    return out


def _clean_root(z):
    re = 0.0 if abs(z.real) < 1e-10 else z.real
    im = 0.0 if abs(z.imag) < 1e-10 else z.imag
    return PluralNumber(complex(re, im))


def _residue_numeric(f, z0, order, var):
    """Res = (1/2πi)∮ f dz，沿绕 z0 的小圆（半径足够小到只圈住这个奇点）。"""
    tree = parse_expr(f) if isinstance(f, str) else f
    c = complex(z0.value if isinstance(z0, PluralNumber) else z0)
    r = 1e-4
    n = 2880
    total = 0j
    for i in range(n):
        theta = 2 * PI * i / n
        z = c + r * cmath.exp(1j * theta)
        total += _eval_complex(tree, {var: z}) * r * cmath.exp(1j * theta)
    return _wrap(total / n)


_C_FUNCS = {
    "sin": cmath.sin, "cos": cmath.cos, "tan": cmath.tan,
    "asin": cmath.asin, "acos": cmath.acos, "atan": cmath.atan,
    "ln": cmath.log, "log": lambda z: cmath.log10(z), "exp": cmath.exp,
    "sqrt": cmath.sqrt, "abs": abs,
}


def _eval_complex(t, env):
    if isinstance(t, Const):
        return complex(t.v)
    if isinstance(t, Symbol):
        if t.name == "pi":
            return complex(PI)
        if t.name == "e":
            return complex(math.e)
        if t.name in env:
            return complex(env[t.name])
        raise ValueError(f"未绑定符号: {t.name}")
    if isinstance(t, Add):
        return sum(_eval_complex(c, env) for c in t.children)
    if isinstance(t, Mul):
        out = 1 + 0j
        for c in t.children:
            out *= _eval_complex(c, env)
        return out
    if isinstance(t, Pow):
        return _eval_complex(t.base, env) ** _eval_complex(t.exp, env)
    if isinstance(t, Func):
        f = _C_FUNCS.get(t.name)
        if f is None:
            raise ValueError(f"未知复函数: {t.name}")
        return f(_eval_complex(t.arg, env))
    raise TypeError(t)
