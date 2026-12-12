"""LaTeX 风格字符串 -> 表达式树。支持 \\frac{}{} \\sqrt{} \\pi 与 1/3 之类的分数。"""
import re
from fractions import Fraction

from .exprtree import Const, Symbol, Add, Mul, Pow, Func, PI, E, node

_FUNC_NAMES = {"sin", "cos", "tan", "asin", "acos", "atan", "ln", "log", "exp", "abs", "sqrt"}
_TOKEN = re.compile(
    r"\\(?:frac|sqrt|pi|cdot|times|sin|cos|tan|ln|log|exp|abs|left|right)"
    r"|\d+(?:\.\d+)?(?:/\d+)?"
    r"|[A-Za-z]+"
    r"|[+\-*/^(){},]"
)


def tokenize(text):
    out, pos = [], 0
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        m = _TOKEN.match(text, pos)
        if not m:
            raise ValueError(f"无法解析字符 {text[pos]!r} (位置 {pos})")
        out.append(m.group())
        pos = m.end()
    return out


class _Parser:
    def __init__(self, tokens):
        self.t = tokens
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self):
        v = self.peek()
        self.i += 1
        return v

    def expect(self, token):
        got = self.take()
        if got != token:
            raise ValueError(f"期望 {token!r}，得到 {got!r}")

    def parse(self):
        n = self.expr()
        if self.peek() is not None:
            raise ValueError(f"多余的符号: {self.t[self.i:]}")
        return n

    def expr(self):
        n = self.term()
        while self.peek() in ("+", "-"):
            op = self.take()
            rhs = self.term()
            n = Add(n, rhs) if op == "+" else Add(n, Mul(rhs, Const(-1)))
        return n

    def term(self):
        n = self.factor()
        while True:
            p = self.peek()
            if p in ("*", "/", r"\cdot", r"\times"):
                self.take()
                n = Mul(n, self.factor()) if p != "/" else Mul(n, Pow(self.factor(), Const(-1)))
            elif p is None or p in (")", "}", ",", "+", "-"):
                break
            elif self._starts_atom(p):  # 隐式乘法：3x, 2(x+1)
                n = Mul(n, self.factor())
            else:
                break
        return n

    @staticmethod
    def _starts_atom(p):
        return bool(re.match(r"^[A-Za-z\\0-9(]$", p))

    def factor(self):
        n = self.atom()
        if self.peek() == "^":
            self.take()
            exp = self.factor() if self.peek() != "-" else self.atom()
            return Pow(n, exp)
        return n

    def atom(self):
        tok = self.take()
        if tok is None:
            raise ValueError("表达式意外结束")
        if tok == "-":
            return Mul(self.factor(), Const(-1))  # -x^2 读作 -(x^2)
        if tok == "+":
            return self.atom()
        if tok == "(":
            n = self.expr()
            self.expect(")")
            return n
        if tok.startswith("\\"):
            if tok == r"\pi":
                return Symbol(PI)
            if tok == r"\cdot" or tok == r"\times" or tok in (r"\left", r"\right"):
                raise ValueError(f"符号位置错误: {tok}")
            if tok == r"\frac":
                self.expect("{")
                num = self.expr()
                self.expect("}")
                self.expect("{")
                den = self.expr()
                self.expect("}")
                return Mul(num, Pow(den, Const(-1)))
            if tok == r"\sqrt":
                self.expect("{")
                inner = self.expr()
                self.expect("}")
                return Pow(inner, Const(Fraction(1, 2)))
            name = tok[1:]
            if name in _FUNC_NAMES:
                arg = self.atom()
                return Func(name, arg)
            raise ValueError(f"未知 LaTeX 命令: {tok}")
        if re.match(r"^\d", tok):
            if "/" in tok:
                a, b = tok.split("/")
                return Const(Fraction(int(a), int(b)))
            if "." in tok:
                raise TypeError("rational 命名空间不接受浮点字面量")
            return Const(int(tok))
        if tok in _FUNC_NAMES:
            arg = self.atom()
            return Func(tok, arg)
        return Symbol(tok)


def parse_expr(text):
    if hasattr(text, "tree"):
        return text.tree
    from .exprtree import Node
    if isinstance(text, Node):
        return text
    return _Parser(tokenize(text)).parse()
