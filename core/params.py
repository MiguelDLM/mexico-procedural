# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Parameter declarations for recipes."""

from __future__ import annotations


def _label(label, name):
    if label is None:
        return {"es": name, "en": name}
    if isinstance(label, (tuple, list)):
        return {"es": label[0], "en": label[1]}
    return dict(label)


class _Param:
    kind = "param"

    def __init__(self, default, label=None, description=None):
        self.default = default
        self.label = label
        self.description = description or {}
        self.name = None

    def bind(self, name):
        self.name = name
        self.label = _label(self.label, name)
        return self

    def check(self, value):
        return value

    def extremes(self):
        return []


class Float(_Param):
    kind = "float"

    def __init__(self, default, min, max, unit=None, label=None, step=None, description=None):  # noqa: A002
        super().__init__(float(default), label, description)
        self.min, self.max, self.unit, self.step = float(min), float(max), unit, step
        if not (self.min <= self.default <= self.max):
            raise ValueError(f"default {default} outside [{min}, {max}]")

    def check(self, value):
        v = float(value)
        tol = 1e-6 * max(1.0, abs(self.min), abs(self.max))   # Blender stores floats as float32
        if not (self.min - tol <= v <= self.max + tol):
            raise ValueError(f"{self.name}={v} outside [{self.min}, {self.max}]")
        return min(max(v, self.min), self.max)

    def extremes(self):
        return [self.min, self.max]


class Int(_Param):
    kind = "int"

    def __init__(self, default, min, max, label=None, description=None):  # noqa: A002
        super().__init__(int(default), label, description)
        self.min, self.max = int(min), int(max)
        if not (self.min <= self.default <= self.max):
            raise ValueError(f"default {default} outside [{min}, {max}]")

    def check(self, value):
        v = int(value)
        if not (self.min <= v <= self.max):
            raise ValueError(f"{self.name}={v} outside [{self.min}, {self.max}]")
        return v

    def extremes(self):
        return [self.min, self.max]


class Bool(_Param):
    kind = "bool"

    def __init__(self, default, label=None, description=None):
        super().__init__(bool(default), label, description)

    def check(self, value):
        return bool(value)

    def extremes(self):
        return [False, True]


class Choice(_Param):
    kind = "choice"

    def __init__(self, default, options, label=None, option_labels=None, description=None):
        super().__init__(str(default), label, description)
        self.options = [str(o) for o in options]
        if self.default not in self.options:
            raise ValueError(f"default {default!r} not in options")
        self.option_labels = option_labels or {}

    def check(self, value):
        v = str(value)
        if v not in self.options:
            raise ValueError(f"{self.name}={v!r} not one of {self.options}")
        return v

    def extremes(self):
        return list(self.options)


class Values:
    """Read-only parameter namespace passed to ``build(p, rng)``."""

    __slots__ = ("data",)

    def __init__(self, data: dict):
        object.__setattr__(self, "data", dict(data))

    def __getattr__(self, name):
        try:
            return object.__getattribute__(self, "data")[name]
        except KeyError:
            raise AttributeError(f"no parameter named {name!r}") from None

    def __setattr__(self, name, value):
        raise AttributeError("parameters are read-only")

    def get(self, name, default=None):
        return self.data.get(name, default)

    def as_dict(self) -> dict:
        return dict(self.data)


class Params:
    """Ordered parameter declarations: ``Params(largo=Float(...), n_bancos=Int(...))``."""

    def __init__(self, **specs):
        self.specs = {name: spec.bind(name) for name, spec in specs.items()}

    def __iter__(self):
        return iter(self.specs.values())

    def __len__(self):
        return len(self.specs)

    def defaults(self) -> dict:
        return {n: s.default for n, s in self.specs.items()}

    def resolve(self, values: dict | None = None) -> Values:
        data = self.defaults()
        for k, v in (values or {}).items():
            if k not in self.specs:
                raise KeyError(f"unknown parameter {k!r}")
            data[k] = v
        return Values({k: self.specs[k].check(v) for k, v in data.items()})
