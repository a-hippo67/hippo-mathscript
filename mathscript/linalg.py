"""矩阵与行列式。元素默认精确分数（Fraction），含浮点时自动转为浮点矩阵。"""
from fractions import Fraction

from .values import RationalNumber, DigitalNumber
from .exprtree import Const


def _scalar(x):
    if isinstance(x, Matrix):
        raise TypeError("矩阵不能作为元素")
    if isinstance(x, RationalNumber):
        if isinstance(x.tree, Const):
            return x.tree.v
        return float(x)
    if isinstance(x, DigitalNumber):
        return x.value
    if isinstance(x, bool):
        return Fraction(int(x))
    if isinstance(x, (int, Fraction)):
        return Fraction(x)
    if isinstance(x, float):
        return x
    if isinstance(x, str):
        return Fraction(x) if "/" in x else Fraction(x) if "." not in x else float(x)
    raise TypeError(f"不支持的矩阵元素: {x!r}")


class Matrix:
    def __init__(self, rows):
        if isinstance(rows, Matrix):
            self.data = [row[:] for row in rows.data]
            self.float_mode = rows.float_mode
            return
        data = [[_scalar(x) for x in row] for row in rows]
        if not data or any(not row for row in data):
            raise ValueError("矩阵不能为空")
        width = len(data[0])
        if any(len(row) != width for row in data):
            raise ValueError("每行列数必须相同")
        self.float_mode = any(isinstance(x, float) for row in data for x in row)
        if self.float_mode:
            data = [[float(x) for x in row] for row in data]
        self.data = data

    # ---------- 基本信息 ----------
    @property
    def shape(self):
        return len(self.data), len(self.data[0])

    @property
    def nrows(self):
        return len(self.data)

    @property
    def ncols(self):
        return len(self.data[0])

    @property
    def is_square(self):
        return self.nrows == self.ncols

    @property
    def T(self):
        return Matrix([list(col) for col in zip(*self.data)])

    def __getitem__(self, index):
        return self.data[index]

    def __len__(self):
        return self.nrows

    def copy(self):
        return Matrix(self)

    def _check_same(self, other, op):
        if self.shape != other.shape:
            raise ValueError(f"{op} 要求同型矩阵: {self.shape} vs {other.shape}")

    # ---------- 运算 ----------
    def __add__(self, other):
        other = other if isinstance(other, Matrix) else Matrix([[other]])
        self._check_same(other, "加法")
        return Matrix([[a + b for a, b in zip(ra, rb)] for ra, rb in zip(self.data, other.data)])

    def __sub__(self, other):
        other = other if isinstance(other, Matrix) else Matrix([[other]])
        self._check_same(other, "减法")
        return Matrix([[a - b for a, b in zip(ra, rb)] for ra, rb in zip(self.data, other.data)])

    def __neg__(self):
        return Matrix([[-x for x in row] for row in self.data])

    def __mul__(self, other):
        if isinstance(other, Matrix):
            if self.ncols != other.nrows:
                raise ValueError(f"矩阵乘法维度不匹配: {self.shape} × {other.shape}")
            out = []
            for i in range(self.nrows):
                row = []
                for j in range(other.ncols):
                    s = Fraction(0) if not self.float_mode and not other.float_mode else 0.0
                    for k in range(self.ncols):
                        s += self.data[i][k] * other.data[k][j]
                    row.append(s)
                out.append(row)
            return Matrix(out)
        scalar = _scalar(other)
        return Matrix([[x * scalar for x in row] for row in self.data])

    def __rmul__(self, other):
        scalar = _scalar(other)
        return Matrix([[scalar * x for x in row] for row in self.data])

    def __matmul__(self, other):
        return self.__mul__(other)

    def __pow__(self, n):
        n = int(n)
        if not self.is_square:
            raise ValueError("只有方阵可以求幂")
        if n < 0:
            return self.inv() ** (-n)
        result = Matrix.identity(self.nrows)
        for _ in range(n):
            result = result * self
        return result

    def __eq__(self, other):
        return isinstance(other, Matrix) and self.data == other.data

    # ---------- 初等行变换 ----------
    def _augment(self, other):
        return Matrix([ra + rb for ra, rb in zip(self.data, other.data)])

    def rref(self):
        """返回 (行最简形, 主元列列表)。"""
        m = self.copy()
        rows, cols = m.shape
        pivots = []
        r = 0
        for c in range(cols):
            pivot = None
            for i in range(r, rows):
                v = m.data[i][c]
                if (abs(v) > 1e-12) if isinstance(v, float) else (v != 0):
                    pivot = i
                    break
            if pivot is None:
                continue
            m.data[r], m.data[pivot] = m.data[pivot], m.data[r]
            pv = m.data[r][c]
            m.data[r] = [x / pv for x in m.data[r]]
            for i in range(rows):
                if i != r and m.data[i][c] != 0:
                    factor = m.data[i][c]
                    m.data[i] = [a - factor * b for a, b in zip(m.data[i], m.data[r])]
                    m.data[i] = [_clean(x) for x in m.data[i]]
            m.data[r] = [_clean(x) for x in m.data[r]]
            pivots.append(c)
            r += 1
            if r == rows:
                break
        return m, pivots

    def rank(self):
        _, pivots = self.rref()
        return len(pivots)

    def trace(self):
        if not self.is_square:
            raise ValueError("只有方阵有迹")
        total = 0.0 if self.float_mode else Fraction(0)
        for i in range(self.nrows):
            total += self.data[i][i]
        return total

    def det(self):
        if not self.is_square:
            raise ValueError(f"行列式要求方阵，得到 {self.shape}")
        n = self.nrows
        if n == 1:
            return self.data[0][0]
        m = self.copy()
        sign = 1
        result = Fraction(1) if not self.float_mode else 1.0
        for c in range(n):
            pivot = None
            for i in range(c, n):
                v = m.data[i][c]
                if (abs(v) > 1e-12) if isinstance(v, float) else (v != 0):
                    pivot = i
                    break
            if pivot is None:
                return Fraction(0) if not self.float_mode else 0.0
            if pivot != c:
                m.data[c], m.data[pivot] = m.data[pivot], m.data[c]
                sign = -sign
            pv = m.data[c][c]
            result *= pv
            for i in range(c + 1, n):
                factor = m.data[i][c] / pv
                if factor != 0:
                    m.data[i] = [a - factor * b for a, b in zip(m.data[i], m.data[c])]
        return result * sign

    def inv(self):
        if not self.is_square:
            raise ValueError("只有方阵可逆")
        n = self.nrows
        aug = self._augment(Matrix.identity(n))
        rref, pivots = aug.rref()
        if pivots[:n] != list(range(n)):
            raise ValueError("矩阵奇异，不可逆")
        return Matrix([row[n:] for row in rref.data])

    def solve(self, b):
        """解 A x = b；b 是矩阵列或列表。"""
        if isinstance(b, Matrix):
            rhs = b
        else:
            vals = [_scalar(x) for x in b]
            rhs = Matrix([[v] for v in vals])
        if rhs.nrows != self.nrows:
            raise ValueError(f"右端项行数不匹配: {self.nrows} vs {rhs.nrows}")
        aug = self._augment(rhs)
        rref, pivots = aug.rref()
        n = self.ncols
        for i in range(self.nrows):
            if all(x == 0 for x in rref.data[i][:n]) and rref.data[i][n] != 0:
                raise ValueError("方程组无解（出现 0 = 非零）")
        if len([p for p in pivots if p < n]) < n:
            raise ValueError("方程组有无穷多解（秩小于未知数个数）")
        return Matrix([[rref.data[i][n]] for i in range(n)])

    # ---------- 输出 ----------
    def to_list(self):
        return [[float(x) if isinstance(x, float) else x for x in row] for row in self.data]

    def __repr__(self):
        return "\n".join("[" + ", ".join(_fmt(x) for x in row) + "]" for row in self.data)

    def plain(self):
        return repr(self)

    def latex(self):
        body = r" \\ ".join(" & ".join(_latex_scalar(x) for x in row) for row in self.data)
        return rf"\begin{{pmatrix}}{body}\end{{pmatrix}}"

    # ---------- 构造器 ----------
    @classmethod
    def identity(cls, n):
        return cls([[1 if i == j else 0 for j in range(n)] for i in range(n)])

    @classmethod
    def zeros(cls, rows, cols=None):
        cols = rows if cols is None else cols
        return cls([[0] * cols for _ in range(rows)])

    @classmethod
    def diag(cls, values):
        n = len(values)
        return cls([[values[i] if i == j else 0 for j in range(n)] for i in range(n)])

    @classmethod
    def from_matrix_list(cls, rows):
        return cls(rows)


def _clean(x):
    if isinstance(x, float):
        return 0.0 if abs(x) < 1e-15 else x
    return x


def _fmt(x):
    if isinstance(x, float):
        return f"{x:g}"
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def _latex_scalar(x):
    if isinstance(x, float):
        return f"{x:g}"
    if x.denominator == 1:
        return str(x.numerator)
    sign = "-" if x < 0 else ""
    return rf"{sign}\frac{{{abs(x.numerator)}}}{{{x.denominator}}}"
