"""The restricted runner of the legacy system: it runs a converted program, written by someone else, against test cases.

What it is. The legacy system can run converted Python code against test cases and against the recorded inputs of the
old program's job runs, to compare what the code gives with what is expected. The code is written by a model or a
person outside the bank, so it is treated as untrusted:

- It is held to an allowed set of Python before anything runs. Only these are allowed: function definitions with plain
  arguments (no decorators, no annotations), assignments, if, for, while, break, continue, pass, return, raise, the
  arithmetic and comparison operators (no power, no shifts, no bit operators), calls, names, constants, lists, tuples,
  dicts, sets, comprehensions and subscripts. Refused: import of any kind, class definitions, try, with, lambda, global,
  nonlocal, yield, await, del, assert, f-strings, string formatting with %, any name that starts with an underscore,
  and any attribute that is not on a short list of plain methods and fields (quantize, strip, split, get, items, year,
  toordinal and the like). A name the code may call is one of a small set given to it: int, str, len, range, min, max,
  abs, round, sum, sorted, list, dict, tuple, set, enumerate, zip, any, all, bool, float, divmod, reversed, isinstance,
  Decimal with its rounding modes, date, timedelta, ValueError and NotImplementedError. There is no open, no print, no
  eval, no getattr and no import.
- Every attribute is read through a gate that checks the name against the list, so no step can reach a name that starts
  with an underscore. Joining, adding and repeating text or lists is checked against a size limit before it is done.
- It runs in a separate Python process, started in isolated mode with no environment of the bank's, killed after a
  fixed time. Each test case has a budget of steps; a case that runs past it stops and is reported, and the others go
  on. On Linux the process also has a limit on memory and on processor time.
- One run at a time. A second run that arrives while one is going is refused with a sentence and can be sent again.
- The setting BANK_CODE_RUNNER=off switches the runner off: every run is then refused with a sentence, and the rest
  of the legacy system works as before. Set it where the service can be reached by people you do not know.

What it is not. It is not a security boundary to rely on against code written to break out of it. It is a simulated
bank's check for converted programs, kept narrow so that a mistaken or careless program cannot reach the bank. A real
bank runs converted code in an isolated container with no network and no access to production data.

This file is also the program the separate process runs: python -I -S legacy_runner.py, with the job on its input.
"""

from __future__ import annotations

import ast
import json
import sys

MAX_CODE = 20000           # characters of code
MAX_CASES = 80             # test cases and records in one run
MAX_SIZE = 100000          # items of a text or a list the code may build
MAX_BITS = 4096            # bits of a whole number the code may build by multiplying or adding
STEPS = 200000             # lines one test case may run
SECONDS = 20               # the whole run, then the process is killed
MEMORY = 192 * 1024 * 1024  # bytes, on Linux

ALLOWED_NODES = (
    ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Assign, ast.AugAssign, ast.If, ast.For,
    ast.While, ast.Break, ast.Continue, ast.Pass, ast.Expr, ast.Raise, ast.BoolOp, ast.And, ast.Or, ast.BinOp, ast.Add,
    ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.UnaryOp, ast.USub, ast.UAdd, ast.Not, ast.Compare, ast.Eq,
    ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.Is, ast.IsNot, ast.Call, ast.keyword, ast.IfExp,
    ast.Name, ast.Load, ast.Store, ast.Constant, ast.Attribute, ast.Subscript, ast.Slice, ast.List, ast.Tuple, ast.Dict,
    ast.Set, ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp, ast.comprehension,
)
ATTRIBUTES = frozenset({
    "quantize", "copy_abs", "copy_negate", "is_signed", "is_zero", "to_integral_value", "adjusted",
    "strip", "rstrip", "lstrip", "startswith", "endswith", "upper", "lower", "isdigit", "isspace", "split", "join",
    "replace", "find", "count", "zfill", "rjust", "ljust",
    "get", "items", "keys", "values", "append", "extend", "pop", "insert", "index", "copy", "setdefault", "update",
    "year", "month", "day", "toordinal", "fromordinal", "weekday", "isoformat", "days",
})


def refusal(code: str) -> str:
    """Why the code may not run, in one plain sentence, or "" when it may."""
    if not isinstance(code, str) or not code.strip():
        return "The code is empty."
    if len(code) > MAX_CODE:
        return "The code is %d characters long; the runner takes at most %d." % (len(code), MAX_CODE)
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return "The code is not valid Python: %s, at line %s." % (exc.msg, exc.lineno)
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.Assign)) and not (
                isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)):
            return "Line %d: only function definitions, assignments and text at the top level are allowed." % node.lineno
    for node in ast.walk(tree):
        line = getattr(node, "lineno", 0)
        for op in [getattr(node, "op", None)] + list(getattr(node, "ops", [])):
            if op is not None and not isinstance(op, ALLOWED_NODES):
                return "Line %d: the operator %s is not allowed in a converted program here." % (line, type(op).__name__)
        if not isinstance(node, ALLOWED_NODES):
            return "Line %d: %s is not allowed in a converted program here." % (line, type(node).__name__)
        if isinstance(node, ast.Name) and node.id.startswith("_"):
            return "Line %d: the name %s starts with an underscore, which is not allowed." % (line, node.id)
        if isinstance(node, ast.Attribute):
            if node.attr not in ATTRIBUTES:
                return "Line %d: the attribute %s is not on the list of attributes the runner allows." % (line, node.attr)
            if isinstance(node.ctx, ast.Store):
                return "Line %d: setting an attribute is not allowed." % line
        if isinstance(node, ast.FunctionDef):
            if node.name.startswith("_"):
                return "Line %d: the function name %s starts with an underscore, which is not allowed." % (line, node.name)
            if node.decorator_list or node.returns:
                return "Line %d: decorators and return annotations are not allowed." % line
            if node.args.vararg or node.args.kwarg:
                return "Line %d: *args and **kwargs are not allowed." % line
        if isinstance(node, ast.arg) and (node.annotation is not None or node.arg.startswith("_")):
            return "Line %d: an argument with an annotation or a leading underscore is not allowed." % line
        if isinstance(node, ast.Raise) and node.cause is not None:
            return "Line %d: raise ... from is not allowed." % line
        if isinstance(node, ast.Constant):
            v = node.value
            if not (v is None or isinstance(v, (bool, int, float, str))):
                return "Line %d: a constant of the kind %s is not allowed." % (line, type(v).__name__)
            if isinstance(v, str) and len(v) > 2000:
                return "Line %d: a text constant longer than 2000 characters is not allowed." % line
            if isinstance(v, int) and not isinstance(v, bool) and abs(v) > 10 ** 18:
                return "Line %d: a whole number above 10 to the 18th is not allowed." % line
        if isinstance(node, ast.keyword) and node.arg is None:
            return "Line %d: **keywords are not allowed." % line
        if isinstance(node, ast.Call) and any(isinstance(a, ast.Starred) for a in node.args):
            return "Line %d: *arguments are not allowed." % line
    return ""


def defined_functions(code: str) -> list:
    """The names of the functions the code defines at its top level, in order."""
    try:
        return [n.name for n in ast.parse(code).body if isinstance(n, ast.FunctionDef)]
    except SyntaxError:
        return []


# ---------------------------------------------------------------- the separate process

class _Gate(ast.NodeTransformer):
    """Rewrites every attribute read and method call to go through the gate, and every +, * and % through the size
    check. The helpers have names that start with an underscore, which the code itself may not use."""

    def visit_BinOp(self, node):
        self.generic_visit(node)
        name = {ast.Add: "_add", ast.Mult: "_mul", ast.Mod: "_mod"}.get(type(node.op))
        if not name:
            return node
        return ast.copy_location(ast.Call(func=ast.Name(id=name, ctx=ast.Load()), args=[node.left, node.right], keywords=[]), node)

    def visit_AugAssign(self, node):
        target_load = ast.parse(ast.unparse(node.target), mode="eval").body
        value = self.visit(ast.copy_location(ast.BinOp(left=target_load, op=node.op, right=node.value), node))
        target = self.visit(node.target)
        return ast.copy_location(ast.Assign(targets=[target], value=value), node)

    def visit_Call(self, node):
        if isinstance(node.func, ast.Attribute):
            obj = self.visit(node.func.value)
            args = [self.visit(a) for a in node.args]
            keywords = [self.visit(k) for k in node.keywords]
            return ast.copy_location(ast.Call(func=ast.Name(id="_call", ctx=ast.Load()),
                                              args=[obj, ast.Constant(node.func.attr)] + args, keywords=keywords), node)
        self.generic_visit(node)
        return node

    def visit_Attribute(self, node):
        self.generic_visit(node)
        return ast.copy_location(ast.Call(func=ast.Name(id="_attr", ctx=ast.Load()), args=[node.value, ast.Constant(node.attr)],
                                          keywords=[]), node)


class _OutOfSteps(BaseException):
    """Raised by the step counter. The code cannot catch it: try is not allowed."""


def _sized(value):
    if isinstance(value, (str, list, tuple)) and len(value) > MAX_SIZE:
        raise ValueError("a text or a list longer than %d items is not allowed" % MAX_SIZE)
    return value


def _helpers():
    def _add(a, b):
        if isinstance(a, (str, list, tuple)) and isinstance(b, (str, list, tuple)) and len(a) + len(b) > MAX_SIZE:
            raise ValueError("a text or a list longer than %d items is not allowed" % MAX_SIZE)
        if isinstance(a, int) and isinstance(b, int) and max(a.bit_length(), b.bit_length()) > MAX_BITS:
            raise ValueError("a whole number of more than %d bits is not allowed" % MAX_BITS)
        return a + b

    def _mul(a, b):
        for seq, n in ((a, b), (b, a)):
            if isinstance(seq, (str, list, tuple)) and isinstance(n, int) and len(seq) * max(n, 0) > MAX_SIZE:
                raise ValueError("a text or a list longer than %d items is not allowed" % MAX_SIZE)
        if isinstance(a, int) and isinstance(b, int) and a.bit_length() + b.bit_length() > MAX_BITS:
            raise ValueError("a whole number of more than %d bits is not allowed" % MAX_BITS)
        return a * b

    def _mod(a, b):
        if isinstance(a, str):
            raise ValueError("formatting text with % is not allowed")
        return a % b

    def _attr(obj, name):
        if name not in ATTRIBUTES:
            raise ValueError("the attribute %s is not allowed" % name)
        return getattr(obj, name)

    def _call(obj, name, *args, **kwargs):
        if name not in ATTRIBUTES:
            raise ValueError("the method %s is not allowed" % name)
        if name == "join":
            items = list(args[0]) if args else []
            if sum(len(x) for x in items if isinstance(x, str)) + len(obj) * len(items) > MAX_SIZE:
                raise ValueError("a text longer than %d characters is not allowed" % MAX_SIZE)
            return obj.join(items)
        if name == "replace" and isinstance(obj, str) and len(args) >= 2:
            grow = (obj.count(args[0]) if args[0] else len(obj) + 1) * len(args[1])
            if len(obj) + grow > MAX_SIZE:
                raise ValueError("a text longer than %d characters is not allowed" % MAX_SIZE)
        if name in ("zfill", "rjust", "ljust") and args and isinstance(args[0], int) and args[0] > MAX_SIZE:
            raise ValueError("a text longer than %d characters is not allowed" % MAX_SIZE)
        if name == "extend" and isinstance(obj, list) and args:
            more = list(args[0])
            if len(obj) + len(more) > MAX_SIZE:
                raise ValueError("a list longer than %d items is not allowed" % MAX_SIZE)
            return obj.extend(more)
        return getattr(obj, name)(*args, **kwargs)

    return {"_add": _add, "_mul": _mul, "_mod": _mod, "_attr": _attr, "_call": _call}


def _given():
    import builtins
    from datetime import date, timedelta
    from decimal import (ROUND_CEILING, ROUND_DOWN, ROUND_FLOOR, ROUND_HALF_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP,
                         ROUND_UP, Decimal)

    def capped_range(*args):
        r = range(*args)
        if len(r) > MAX_SIZE:
            raise ValueError("a range longer than %d is not allowed" % MAX_SIZE)
        return r

    def plain_str(*args):
        if args and isinstance(args[0], (list, tuple, dict, set)):
            raise ValueError("str of a list, a tuple, a dict or a set is not allowed")
        return _sized(str(*args))

    def plain_sum(items, start=0):
        if not isinstance(start, (int, float, Decimal)):
            raise ValueError("sum takes numbers only")
        return sum(items, start)

    names = {n: getattr(builtins, n) for n in ("int", "len", "min", "max", "abs", "round", "sorted", "list", "dict", "tuple",
                                               "set", "enumerate", "zip", "any", "all", "bool", "float", "divmod",
                                               "reversed", "isinstance", "ValueError", "NotImplementedError")}
    names.update(range=capped_range, str=plain_str, sum=plain_sum, Decimal=Decimal, date=date, timedelta=timedelta,
                 ROUND_HALF_UP=ROUND_HALF_UP, ROUND_HALF_EVEN=ROUND_HALF_EVEN, ROUND_HALF_DOWN=ROUND_HALF_DOWN,
                 ROUND_DOWN=ROUND_DOWN, ROUND_UP=ROUND_UP, ROUND_FLOOR=ROUND_FLOOR, ROUND_CEILING=ROUND_CEILING)
    return names


def _plain_value(value, depth=0):
    """What the code gave, as JSON: a Decimal as its text, a date as YYYY-MM-DD."""
    from datetime import date
    from decimal import Decimal
    if depth > 6:
        raise ValueError("the value is nested too deeply")
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, str):
        return value[:2000]
    if isinstance(value, float):
        return value if value == value and value not in (float("inf"), float("-inf")) else str(value)
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (list, tuple)):
        return [_plain_value(v, depth + 1) for v in list(value)[:200]]
    if isinstance(value, dict):
        return {str(k)[:200]: _plain_value(v, depth + 1) for k, v in list(value.items())[:200]}
    raise ValueError("a value of the kind %s cannot be given back" % type(value).__name__)


def _counted(fn, *args):
    """Run fn with a budget of lines. Gives the value, or raises _OutOfSteps."""
    left = [STEPS]

    def local(frame, event, arg):
        if event == "line":
            left[0] -= 1
            if left[0] < 0:
                raise _OutOfSteps()
        return local

    def tracer(frame, event, arg):
        return local

    sys.settrace(tracer)
    try:
        return fn(*args)
    finally:
        sys.settrace(None)


def child(job: dict) -> dict:
    """Run in the separate process: load the code, then run each case. Gives the functions and each case's outcome."""
    import json as _json
    code, entry = job["code"], job["entry"]
    why = refusal(code)
    if why:
        return {"refused": why}
    tree = ast.fix_missing_locations(_Gate().visit(ast.parse(code)))
    space = {"__builtins__": _given()}
    space.update(_helpers())
    try:
        _counted(exec, compile(tree, "<converted code>", "exec"), space)
    except _OutOfSteps:
        return {"refused": "The code ran past its budget of steps while it was loaded."}
    except Exception as exc:  # noqa: BLE001 - the code's own fault, reported in a sentence
        return {"refused": "The code stopped while it was loaded: %s: %s." % (type(exc).__name__, str(exc)[:300])}
    fn = space.get(entry)
    if not callable(fn) or entry not in defined_functions(code):
        return {"refused": "The code defines no function %s(record), which the runner calls for each record." % entry}
    out = []
    for case in job["cases"]:
        record = _json.loads(_json.dumps(case["inputs"]))
        try:
            got = _counted(fn, record)
            out.append({"id": case["id"], "got": _plain_value(got), "error": ""})
        except _OutOfSteps:
            out.append({"id": case["id"], "got": None, "error": "the case ran past its budget of %d steps" % STEPS})
        except RecursionError:
            out.append({"id": case["id"], "got": None, "error": "RecursionError: the calls went too deep"})
        except Exception as exc:  # noqa: BLE001 - the code's own fault, reported per case
            out.append({"id": case["id"], "got": None, "error": "%s: %s" % (type(exc).__name__, str(exc)[:300])})
    return {"refused": "", "functions": defined_functions(code), "cases": out}


WINDOWS_NAMES = ("SYSTEMROOT", "SystemRoot", "WINDIR", "SYSTEMDRIVE", "TEMP", "TMP", "COMSPEC", "PATHEXT",
                 "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE")
NOT_STARTED = (3221225794, -1073741502)  # Windows: the process could not start (0xC0000142)
SWITCHED_OFF = "The restricted runner is switched off on this service (BANK_CODE_RUNNER=off), so no code was run."
BUSY = "The restricted runner is running another program. It runs one at a time; send the run again in a moment."


_ONE_RUN = __import__("threading").Lock()


def run_in_a_process(code: str, entry: str, cases: list) -> dict:
    """Run the code in a separate process. Gives {"refused": sentence} or {"refused": "", "functions", "cases"}."""
    import os
    import subprocess
    if os.environ.get("BANK_CODE_RUNNER", "on").strip().lower() == "off":
        return {"refused": SWITCHED_OFF}
    why = refusal(code)
    if why:
        return {"refused": why}
    if not _ONE_RUN.acquire(blocking=False):
        return {"refused": BUSY}
    try:
        return _run(code, entry, cases)
    finally:
        _ONE_RUN.release()


def _run(code: str, entry: str, cases: list) -> dict:
    import os
    import subprocess
    env = {"PYTHONIOENCODING": "utf-8"}
    for name in WINDOWS_NAMES:  # what Windows needs to start a process; none is set elsewhere
        if os.environ.get(name):
            env[name] = os.environ[name]

    def limits():  # pragma: no cover - Linux only
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
        resource.setrlimit(resource.RLIMIT_CPU, (SECONDS, SECONDS))

    for attempt in range(2):  # a process Windows could not start is started once more
        try:
            done = subprocess.run([sys.executable, "-I", "-S", os.path.abspath(__file__)], input=json.dumps(
                {"code": code, "entry": entry, "cases": cases}), capture_output=True, text=True, timeout=SECONDS, env=env,
                preexec_fn=limits if os.name == "posix" else None, encoding="utf-8")
        except subprocess.TimeoutExpired:
            return {"refused": "The run was stopped after %d seconds, so no case ran to the end." % SECONDS}
        if done.returncode not in NOT_STARTED:
            break
    try:
        return json.loads(done.stdout)
    except ValueError:
        return {"refused": "The run ended without an answer (exit code %s)." % done.returncode}


if __name__ == "__main__":
    print(json.dumps(child(json.loads(sys.stdin.read()))))
