"""Prove bounds for pure unsigned reductions over a zero-based range."""

import ast

from .model import INTEGERS, Value, integer, limits


def reduction_bound(loop: ast.For, t: str, outer: dict[str, Value]) -> tuple[Value, int] | None:
    """Return the accumulator and per-iteration upper bound, or decline.

    Only loop-local assignments and a final += may occur. The only input is
    the counter. Every intermediate must fit independently of the trip count.
    Restrict to >=32 bits to avoid signed integer promotions in C.
    """
    if t not in ("u32", "u64") or len(loop.iter.args) != 1:
        return None
    last = loop.body[-1]
    if not (
        isinstance(last, ast.AugAssign)
        and isinstance(last.op, ast.Add)
        and isinstance(last.target, ast.Name)
        and last.target.id != loop.target.id
    ):
        return None
    acc = outer.get(last.target.id)
    if not acc or acc.type != t:
        return None

    maximum = limits(t)[1]
    bounds = {loop.target.id: maximum}

    def bound(expr):
        if isinstance(expr, ast.Name):
            return bounds.get(expr.id)
        n = integer(expr)
        if n is not None:
            return n if 0 <= n <= maximum else None
        if not isinstance(expr, ast.BinOp):
            return None
        left = bound(expr.left)
        right = bound(expr.right)
        if left is None or right is None:
            return None
        if isinstance(expr.op, ast.BitAnd):
            return min(left, right)
        if isinstance(expr.op, ast.Add):
            n = left + right
        elif isinstance(expr.op, ast.Mult):
            n = left * right
        else:
            return None
        return n if n <= maximum else None

    for stmt in loop.body[:-1]:
        if not (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
        ):
            return None
        key = stmt.targets[0].id
        if key in bounds or key in outer:
            return None
        n = bound(stmt.value)
        # A literal-only binding infers i64, so never change its arithmetic.
        if n is None or not any(isinstance(v, ast.Name) for v in ast.walk(stmt.value)):
            return None
        bounds[key] = n
    term = bound(last.value)
    if term is None or term == maximum:
        return None
    return acc, term


def bulk_append(loop: ast.For, outer: dict[str, Value], lists: dict[str, str]):
    """Recognize one non-failing numeric append per iteration.

    Calls, subscripts, control flow, mutable element types and arithmetic
    which could trap must keep the normal incremental evaluation order.
    """
    if len(loop.iter.args) != 1 or len(loop.body) != 1:
        return None
    stmt = loop.body[0]
    if not isinstance(stmt, ast.Expr) or not isinstance(stmt.value, ast.Call):
        return None
    call = stmt.value
    if not (
        isinstance(call.func, ast.Attribute)
        and call.func.attr == "append"
        and isinstance(call.func.value, ast.Name)
        and len(call.args) == 1
        and not call.keywords
    ):
        return None
    name = call.func.value.id
    dest = outer.get(name)
    if name == loop.target.id or not dest or lists.get(dest.type) not in INTEGERS:
        return None
    allowed = (ast.Name, ast.Load, ast.Constant, ast.BinOp, ast.BitAnd, ast.BitOr, ast.BitXor)
    if any(not isinstance(e, allowed) for e in ast.walk(call.args[0])):
        return None
    return dest, call.args[0]
