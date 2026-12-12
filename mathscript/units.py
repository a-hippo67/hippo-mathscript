"""单位与量纲表。SI 为默认单位制。"""
DIMS = ("L", "M", "T", "I", "Theta", "N", "J")


def dim(*values):
    base = [0] * len(DIMS)
    for name, power in values:
        base[DIMS.index(name)] += power
    return tuple(base)


class Unit:
    __slots__ = ("name", "factor", "vec")

    def __init__(self, name, factor, vec):
        self.name, self.factor, self.vec = name, factor, tuple(vec)

    def __repr__(self):
        return self.name


def _u(name, factor, vec):
    return Unit(name, factor, vec)


UNITS = {
    "m": _u("m", 1.0, dim(("L", 1))),
    "km": _u("km", 1000.0, dim(("L", 1))),
    "cm": _u("cm", 0.01, dim(("L", 1))),
    "mm": _u("mm", 0.001, dim(("L", 1))),
    "um": _u("um", 1e-6, dim(("L", 1))),
    "nm": _u("nm", 1e-9, dim(("L", 1))),
    "s": _u("s", 1.0, dim(("T", 1))),
    "ms": _u("ms", 0.001, dim(("T", 1))),
    "min": _u("min", 60.0, dim(("T", 1))),
    "h": _u("h", 3600.0, dim(("T", 1))),
    "kg": _u("kg", 1.0, dim(("M", 1))),
    "g": _u("g", 0.001, dim(("M", 1))),
    "mg": _u("mg", 1e-6, dim(("M", 1))),
    "N": _u("N", 1.0, dim(("M", 1), ("L", 1), ("T", -2))),
    "J": _u("J", 1.0, dim(("M", 1), ("L", 2), ("T", -2))),
    "W": _u("W", 1.0, dim(("M", 1), ("L", 2), ("T", -3))),
    "Pa": _u("Pa", 1.0, dim(("M", 1), ("L", -1), ("T", -2))),
    "Hz": _u("Hz", 1.0, dim(("T", -1))),
    "C": _u("C", 1.0, dim(("I", 1), ("T", 1))),
    "V": _u("V", 1.0, dim(("M", 1), ("L", 2), ("T", -3), ("I", -1))),
    "A": _u("A", 1.0, dim(("I", 1))),
    "K": _u("K", 1.0, dim(("Theta", 1))),
    "mol": _u("mol", 1.0, dim(("N", 1))),
    "cd": _u("cd", 1.0, dim(("J", 1))),
    "km/h": _u("km/h", 1 / 3.6, dim(("L", 1), ("T", -1))),
    "m/s": _u("m/s", 1.0, dim(("L", 1), ("T", -1))),
    "rad": _u("rad", 1.0, dim()),
    "deg": _u("deg", 3.141592653589793 / 180, dim()),
}


def resolve_unit(unit):
    if isinstance(unit, Unit):
        return unit
    if isinstance(unit, str) and unit in UNITS:
        return UNITS[unit]
    raise ValueError(f"未知单位: {unit}；可用: {', '.join(UNITS)}")


def combine_units(a, b, power=1):
    a, b = resolve_unit(a), resolve_unit(b)
    vec = tuple(x + power * y for x, y in zip(a.vec, b.vec))
    if vec == a.vec:
        return a
    label = f"{a.name}·{b.name}" + (f"^{power}" if power != 1 else "")
    return _u(label, a.factor * b.factor ** power, vec)


def dim_label(vec):
    parts = []
    for name, power in zip(DIMS, vec):
        if power:
            parts.append(f"{name}^{power}" if power != 1 else name)
    return " · ".join(parts) if parts else "1（无量纲）"
