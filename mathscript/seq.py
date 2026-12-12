"""数列：表达式 + 值（索引 1..N）。手动改某一项 -> 表达式弃用。"""
from .exprtree import Const, substitute, latex as tree_latex
from .parser import parse_expr
from .values import RationalNumber, DigitalNumber


class Sequence:
    def __init__(self, expr=None, N=10, namespace="digital"):
        self.N = int(N)
        self.namespace = namespace
        self.expr = None
        self._tree = None
        self.values = []
        if expr is not None:
            self.update_expr(expr)

    def _evaluate(self, n):
        tree = substitute(self._tree, "n", n)
        if self.namespace == "rational":
            return RationalNumber(tree)
        return DigitalNumber(tree.evalf())

    def update_expr(self, expr):
        self._tree = parse_expr(expr)
        self.expr = tree_latex(self._tree)
        self.values = [self._evaluate(n) for n in range(1, self.N + 1)]
        return self

    def extend(self, N):
        self.N = int(N)
        if self._tree is not None:
            self.values = [self._evaluate(n) for n in range(1, self.N + 1)]
        return self

    def set_value(self, index, value):
        """手动改第 index 项（从 1 开始）-> 表达式弃用。"""
        if not 1 <= index <= self.N:
            raise IndexError(f"索引超出范围 1..{self.N}: {index}")
        self.values[index - 1] = value
        self.expr = None
        self._tree = None
        return self

    def __getitem__(self, index):
        if isinstance(index, slice):
            return self.values[index]
        return self.values[index - 1]

    def __len__(self):
        return self.N

    def __iter__(self):
        return iter(self.values)

    def __repr__(self):
        shown = ", ".join(repr(v) for v in self.values[:6])
        tail = ", ..." if self.N > 6 else ""
        expr = self.expr if self.expr is not None else "（表达式已弃用）"
        return f"[{shown}{tail}]  (N={self.N}, 表达式: {expr})"

    def latex(self):
        shown = ", ".join(v.latex() for v in self.values[:6])
        tail = r", \ldots" if self.N > 6 else ""
        return rf"\left\{{{shown}{tail}\right\}}"

    plain = __repr__
