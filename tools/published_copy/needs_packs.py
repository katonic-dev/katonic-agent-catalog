"""Which tests of a simulated company need the agent packs next to it.

The published copy holds the companies and not the agent packs, so a test that reads a pack cannot run there.
This module finds those tests by reading the source of a company's tests folder. Nothing is run.

A test needs the packs when it, or anything it uses, builds a path that climbs above the company's own folder:
a constant, a helper, a fixture, a decorator, or a name imported from another file of the tests folder or from a
script of the company's tools folder. A file that reads such a path while it is being imported, or imports a
module that is not in the company's folder, cannot be collected at all, so the whole file is left out.

Use:  python tools/published_copy/needs_packs.py demo-bank        (prints what it finds, changes nothing)
"""
from __future__ import annotations

import ast
import sys
from dataclasses import dataclass, field
from pathlib import Path

# A call that fails on a path that is not there. A glob over a folder that is not there finds nothing and is safe.
READS = {"read_text", "read_bytes", "open", "iterdir", "stat", "exec_module", "listdir", "scandir", "samefile"}
THIRD_PARTY = {"fastapi", "fastapi_offline", "uvicorn", "pytest", "_pytest", "httpx", "openapi_spec_validator", "mcp",
               "yaml", "starlette", "pydantic", "pydantic_core", "anyio", "jsonschema", "typing_extensions", "httpx_sse",
               "sse_starlette"}


@dataclass
class Place:
    """A path worked out from __file__: how many folders above the file it is, and the highest it climbed."""
    level: int | None
    peak: int


@dataclass
class Module:
    name: str
    tree: ast.Module
    places: dict[str, Place] = field(default_factory=dict)
    outside: set[str] = field(default_factory=set)
    defs: dict[str, ast.AST] = field(default_factory=dict)
    statements: list[tuple[set[str], ast.stmt]] = field(default_factory=list)  # run when the file is imported
    imports: list[tuple[str, list[tuple[str, str]], bool]] = field(default_factory=list)  # module, names, whole module
    aliases: dict[str, str] = field(default_factory=dict)  # import helper as h -> {"h": "helper"}
    fixtures: set[str] = field(default_factory=set)
    autouse: set[str] = field(default_factory=set)
    broken: str | None = None


def _up(place: Place | None, by: int) -> Place | None:
    if place is None:
        return None
    if place.level is None:
        return Place(None, place.peak)
    return Place(place.level + by, max(place.peak, place.level + by))


def _down(place: Place | None, segments: list[ast.expr]) -> Place | None:
    """The place after joining segments on: '..' climbs, anything else goes down and the level is no longer known."""
    if place is None:
        return None
    level, peak = place.level, place.peak
    for segment in segments:
        parts = segment.value.split("/") if isinstance(segment, ast.Constant) and isinstance(segment.value, str) else [None]
        for part in parts:
            if part == ".." and level is not None:
                level += 1
                peak = max(peak, level)
            elif part not in ("", "."):
                level = None
    return Place(level, peak)


def place_of(node: ast.AST, places: dict[str, Place]) -> Place | None:
    """The place an expression stands for, when it is worked out from __file__."""
    if isinstance(node, ast.Name):
        return Place(0, 0) if node.id == "__file__" else places.get(node.id)
    if isinstance(node, ast.Attribute):
        if node.attr == "parent":
            return _up(place_of(node.value, places), 1)
        return None
    if isinstance(node, ast.Subscript):
        value = node.value
        if (isinstance(value, ast.Attribute) and value.attr == "parents" and isinstance(node.slice, ast.Constant)
                and isinstance(node.slice.value, int)):
            return _up(place_of(value.value, places), node.slice.value + 1)
        return None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _down(place_of(node.left, places), [node.right])
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Name) and func.id in ("Path", "PurePath", "str") and len(node.args) == 1:
            return place_of(node.args[0], places)
        if isinstance(func, ast.Attribute):
            if func.attr in ("resolve", "absolute", "expanduser"):
                return place_of(func.value, places)
            if func.attr in ("abspath", "realpath", "normpath", "Path", "fspath") and len(node.args) == 1:
                return place_of(node.args[0], places)
            if func.attr == "dirname" and len(node.args) == 1:
                return _up(place_of(node.args[0], places), 1)
            if func.attr == "joinpath":
                return _down(place_of(func.value, places), list(node.args))
            if func.attr == "join" and node.args:
                return _down(place_of(node.args[0], places), list(node.args[1:]))
    return None


class Folder:
    """The tests folder of one company, read and worked through."""

    def __init__(self, company: Path):
        self.company = company
        self.tests = company / "tests"
        self.own_level = 2  # tests/x.py: one folder up is tests, two is the company; anything higher is outside
        self.modules: dict[str, Module] = {}
        self.test_files: set[str] = set()
        self.inside = {p.stem for p in company.glob("*.py")} | {p.name for p in company.iterdir() if p.is_dir()}
        # A test can import a script of the company's tools folder, and such a script can reach a pack or the
        # catalogue's own tools. It stands as deep in the company as a test file does, so it is read the same way.
        for path in sorted((company / "tools").glob("*.py")) if (company / "tools").is_dir() else []:
            self.modules[path.stem] = self._read(path)
        for path in sorted(self.tests.glob("*.py")):
            self.modules[path.stem] = self._read(path)
            self.test_files.add(path.stem)
        self._settle()

    # ------------------------------------------------------------------ reading one file

    def _read(self, path: Path) -> Module:
        module = Module(path.stem, ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path)))
        for stmt in module.tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                module.defs[stmt.name] = stmt
                marks = [ast.unparse(d) for d in stmt.decorator_list]
                if any("fixture" in m for m in marks):
                    module.fixtures.add(stmt.name)
                    if any("autouse=True" in m.replace(" ", "") for m in marks):
                        module.autouse.add(stmt.name)
            elif isinstance(stmt, ast.Import):
                for alias in stmt.names:
                    module.imports.append((alias.name.split(".")[0], [], True))
                    module.aliases[alias.asname or alias.name.split(".")[0]] = alias.name.split(".")[0]
            elif isinstance(stmt, ast.ImportFrom):
                if stmt.level == 0 and stmt.module:
                    names = [(a.name, a.asname or a.name) for a in stmt.names]
                    module.imports.append((stmt.module.split(".")[0], names, False))
            elif isinstance(stmt, ast.If) and ast.unparse(stmt.test).replace('"', "'") == "__name__ == '__main__'":
                continue  # runs when the file is started as a script, not when it is imported
            else:
                stored = {n.id for n in ast.walk(stmt) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
                module.statements.append((stored, stmt))
                if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
                    place = place_of(stmt.value, module.places)
                    if place is not None:
                        module.places[stmt.targets[0].id] = place
        return module

    # ------------------------------------------------------------------ what a piece of code touches

    def _climbs(self, node: ast.AST, module: Module) -> bool:
        for sub in ast.walk(node):
            place = place_of(sub, module.places)
            if place is not None and place.peak > self.own_level:
                return True
        return False

    def _uses_outside(self, node: ast.AST, module: Module) -> bool:
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load) and sub.id in module.outside:
                return True
            if (isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name)
                    and sub.value.id in module.aliases):
                other = self.modules.get(module.aliases[sub.value.id])
                if other is not None and sub.attr in other.outside:
                    return True
        return False

    def _outside_fixtures(self, module: Module) -> set[str]:
        shared = self.modules.get("conftest")
        found = {f for f in shared.fixtures if f in shared.outside} if shared and shared is not module else set()
        found -= {f for f in module.fixtures if f not in module.outside}  # a fixture of the file's own replaces it
        return found | {f for f in module.fixtures if f in module.outside}

    def _takes_outside_fixture(self, node: ast.AST, module: Module) -> bool:
        fixtures = self._outside_fixtures(module)
        if not fixtures:
            return False
        for sub in ast.walk(node):
            if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if {a.arg for a in sub.args.args + sub.args.kwonlyargs} & fixtures:
                    return True
        return False

    def _touches(self, node: ast.AST, module: Module) -> bool:
        return self._climbs(node, module) or self._uses_outside(node, module) or self._takes_outside_fixture(node, module)

    @staticmethod
    def _reads(node: ast.AST, module: Module) -> bool:
        for sub in ast.walk(node):
            if not isinstance(sub, ast.Call):
                continue
            func = sub.func
            if isinstance(func, ast.Attribute) and func.attr in READS:
                return True
            if isinstance(func, ast.Name) and (func.id == "open" or (func.id in module.outside and func.id in module.defs)):
                return True
        return False

    # ------------------------------------------------------------------ working it through

    def _settle(self) -> None:
        changed = True
        while changed:
            changed = False
            for module in self.modules.values():
                before = (len(module.outside), len(module.places), module.broken)
                for source_name, names, whole in module.imports:
                    source = self.modules.get(source_name)
                    if source is None or whole:
                        continue
                    for name, as_name in names:
                        wanted = [n for n in self._public(source)] if name == "*" else [name]
                        for each in wanted:
                            local = each if name == "*" else as_name
                            if each in source.outside:
                                module.outside.add(local)
                            if each in source.places:
                                module.places.setdefault(local, source.places[each])
                for stored, stmt in module.statements:
                    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
                        place = place_of(stmt.value, module.places)
                        if place is not None:
                            module.places.setdefault(stmt.targets[0].id, place)
                    if self._touches(stmt, module):
                        module.outside |= stored
                for name, node in module.defs.items():
                    if self._touches(node, module):
                        module.outside.add(name)
                if module.broken is None:
                    module.broken = self._why_broken(module)
                if before != (len(module.outside), len(module.places), module.broken):
                    changed = True

    @staticmethod
    def _public(module: Module) -> list[str]:
        names = set(module.defs) | {n for stored, _ in module.statements for n in stored}
        for _, imported, whole in module.imports:
            names |= {as_name for _, as_name in imported if not whole}
        return sorted(n for n in names if not n.startswith("_"))

    def _why_broken(self, module: Module) -> str | None:
        for source_name, _, _ in module.imports:
            source = self.modules.get(source_name)
            if source is not None and source.broken:
                return f"imports {source_name}.py, which cannot be imported without the packs"
            if (source is None and source_name not in self.inside and source_name not in THIRD_PARTY
                    and source_name not in sys.stdlib_module_names):
                return f"imports {source_name}, which is not in the company's folder"
        for _, stmt in module.statements:
            if (self._climbs(stmt, module) or self._uses_outside(stmt, module)) and self._reads(stmt, module):
                return f"reads the packs when it is imported (line {stmt.lineno})"
        for name, node in module.defs.items():  # decorators and defaults run at import too
            heads = list(getattr(node, "decorator_list", []))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                heads += node.args.defaults + [d for d in node.args.kw_defaults if d is not None]
            for head in heads:
                if (self._climbs(head, module) or self._uses_outside(head, module)) and self._reads(head, module):
                    return f"reads the packs when it is imported (line {head.lineno})"
        return None

    # ------------------------------------------------------------------ the answer

    def tests_of(self, module: Module) -> dict[str, bool]:
        """Every test the file gives pytest, and whether it needs the packs."""
        all_need = any(f in module.outside for f in module.autouse)
        shared = self.modules.get("conftest")
        if shared is not None and any(f in shared.outside for f in shared.autouse):
            all_need = True
        found: dict[str, bool] = {}
        for name, node in module.defs.items():
            if isinstance(node, ast.ClassDef) and name.startswith("Test"):
                whole = any(self._touches(part, module) for part in node.decorator_list + node.bases)
                for part in node.body:
                    if isinstance(part, (ast.FunctionDef, ast.AsyncFunctionDef)) and part.name.startswith("test"):
                        found[part.name] = all_need or whole or self._touches(part, module)
            elif name.startswith("test") and not isinstance(node, ast.ClassDef):
                found[name] = all_need or name in module.outside
        for source_name, names, whole in module.imports:
            source = self.modules.get(source_name)
            if source is None or whole:
                continue
            for name, as_name in names:
                for each in (self._public(source) if name == "*" else [name]):
                    local = each if name == "*" else as_name
                    if local.startswith("test") and each in source.defs and local not in found:
                        found[local] = all_need or each in source.outside
        return found

    def answer(self) -> dict:
        """{"leave_out": {file: reason}, "tests": {file: [test, ...]}, "carried": n, "left": n}"""
        shared = self.modules.get("conftest")
        if shared is not None and shared.broken:
            raise SystemExit(f"STOP: {self.company.name}/tests/conftest.py {shared.broken}; no test could run in the copy")
        leave_out: dict[str, str] = {}
        tests: dict[str, list[str]] = {}
        carried = left = 0
        for name, module in sorted(self.modules.items()):
            if name not in self.test_files or (not name.startswith("test_") and not name.endswith("_test")):
                continue  # pytest collects only files named test_*.py; a helper is read through the files that import it
            found = self.tests_of(module)
            file = f"tests/{name}.py"
            need = sorted(t for t, needs in found.items() if needs)
            if module.broken:
                leave_out[file] = module.broken
                left += len(found)
            elif found and len(need) == len(found):
                leave_out[file] = "every test in it checks the agent packs"
                left += len(found)
            else:
                if need:
                    tests[file] = need
                left += len(need)
                carried += len(found) - len(need)
        return {"leave_out": leave_out, "tests": tests, "carried": carried, "left": left}


def needs_packs(company: Path) -> dict:
    return Folder(company).answer()


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    for arg in sys.argv[1:] or sorted(p.name for p in root.glob("demo-*") if (p / "tests").is_dir()):
        result = needs_packs(root / arg)
        print(f"{arg}: {result['carried']} test functions carried, {result['left']} left in the catalogue, "
              f"{len(result['leave_out'])} files left out whole")
        if len(sys.argv) > 1:
            for file, why in result["leave_out"].items():
                print(f"  left out  {file}: {why}")
            for file, names in result["tests"].items():
                print(f"  in part   {file}: {len(names)} tests")
