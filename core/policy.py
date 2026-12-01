# SPDX-FileCopyrightText: 2026 México Procedural contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Static policy linter for recipes (docs/specs/recipe-api.md#restrictions).

This is a guard rail, not a sandbox: it catches mistakes and low-effort attacks. Human review is the barrier.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass

ALLOWED_IMPORTS = {"math", "mxp.recipe"}
MAX_LINES = 1500

FORBIDDEN_NAMES = {
    "open", "exec", "eval", "compile", "__import__", "getattr", "setattr", "delattr", "globals", "locals",
    "vars", "input", "breakpoint", "memoryview", "type", "object", "super", "help", "exit", "quit", "dir",
    "id", "hash", "classmethod", "staticmethod", "property", "bytearray", "bytes", "__builtins__",
}

# Attributes that reach files, raw memory or interpreter internals from objects recipes can legitimately hold
# (e.g. NumPy arrays inside a Mesh). Underscore-prefixed attributes are rejected separately.
FORBIDDEN_ATTRS = {
    "tofile", "fromfile", "dump", "dumps", "load", "loads", "save", "savez", "savetxt", "loadtxt", "memmap",
    "ctypes", "ctypeslib", "lib", "os", "sys", "system", "popen", "subprocess", "builtins", "importlib",
    "gen", "data",
}
FORBIDDEN_ATTR_PREFIXES = ("_", "gi_", "f_", "co_", "cr_", "ag_", "tb_")


@dataclass
class Violation:
    line: int
    message: str

    def __str__(self) -> str:
        return f"line {self.line}: {self.message}"


class PolicyError(Exception):
    def __init__(self, path: str, violations: list[Violation]):
        self.path = path
        self.violations = violations
        super().__init__(f"{path}: recipe policy violations:\n" + "\n".join(f"  {v}" for v in violations))


class _Checker(ast.NodeVisitor):
    def __init__(self):
        self.v: list[Violation] = []

    def bad(self, node, msg):
        self.v.append(Violation(getattr(node, "lineno", 0), msg))

    # imports
    def visit_Import(self, node):
        for a in node.names:
            if a.name not in ALLOWED_IMPORTS:
                self.bad(node, f"import of {a.name!r} is not allowed (only math, mxp.recipe)")

    def visit_ImportFrom(self, node):
        if node.level:
            self.bad(node, "relative imports are not allowed")
        elif node.module not in ALLOWED_IMPORTS:
            self.bad(node, f"import from {node.module!r} is not allowed (only math, mxp.recipe)")
        for a in node.names:
            if a.name == "*":
                self.bad(node, "star imports are not allowed")
            elif a.name.startswith("_"):
                self.bad(node, f"importing private name {a.name!r}")

    # names and attributes
    def visit_Name(self, node):
        if node.id in FORBIDDEN_NAMES:
            self.bad(node, f"use of {node.id!r} is not allowed")
        elif node.id.startswith("_") and node.id != "_":
            self.bad(node, f"names starting with '_' are not allowed ({node.id!r})")

    def visit_Attribute(self, node):
        a = node.attr
        if a in FORBIDDEN_ATTRS or a.startswith(FORBIDDEN_ATTR_PREFIXES):
            self.bad(node, f"attribute {a!r} is not allowed")
        self.generic_visit(node)

    def visit_arg(self, node):
        if node.arg.startswith("_") and node.arg != "_":
            self.bad(node, f"argument names starting with '_' are not allowed ({node.arg!r})")

    def visit_FunctionDef(self, node):
        if node.decorator_list:
            self.bad(node, "decorators are not allowed")
        if node.name.startswith("_"):
            self.bad(node, f"function names starting with '_' are not allowed ({node.name!r})")
        self.generic_visit(node)

    # forbidden constructs
    def _forbid(self, what):
        def visit(self, node):
            self.bad(node, f"{what} is not allowed in recipes")
        return visit

    visit_ClassDef = _forbid(None, "class definition")
    visit_Global = _forbid(None, "'global'")
    visit_Nonlocal = _forbid(None, "'nonlocal'")
    visit_AsyncFunctionDef = _forbid(None, "async code")
    visit_Await = _forbid(None, "async code")
    visit_AsyncFor = _forbid(None, "async code")
    visit_AsyncWith = _forbid(None, "async code")
    visit_Yield = _forbid(None, "'yield' (generators)")
    visit_YieldFrom = _forbid(None, "'yield from' (generators)")
    visit_Try = _forbid(None, "try/except (let errors surface)")
    visit_With = _forbid(None, "'with' statements")
    visit_Delete = _forbid(None, "'del'")


def check_source(source: str, path: str = "<recipe>") -> list[Violation]:
    """Return policy violations for recipe source (empty list = OK)."""
    violations: list[Violation] = []
    n_lines = source.count("\n") + 1
    if n_lines > MAX_LINES:
        violations.append(Violation(0, f"recipe has {n_lines} lines (max {MAX_LINES})"))
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as e:
        return [Violation(e.lineno or 0, f"syntax error: {e.msg}")]
    c = _Checker()
    c.visit(tree)
    violations.extend(c.v)
    top = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    top |= {t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    if "PARAMS" not in top:
        violations.append(Violation(0, "recipe must define PARAMS at top level"))
    if "build" not in top:
        violations.append(Violation(0, "recipe must define build(p, rng) at top level"))
    return sorted(violations, key=lambda v: v.line)


def enforce(source: str, path: str = "<recipe>") -> None:
    v = check_source(source, path)
    if v:
        raise PolicyError(path, v)
