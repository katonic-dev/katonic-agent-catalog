"""Every system that reads a model's picks reads them whether the answer comes as JSON or as Python writes it.

Found on a first build on a cluster: a workflow builder read the JSON answer as an object before it sent it, and sent
that object as Python writes it, with single quotes. The systems that read only JSON answered 422 and the run stopped.
Each reader is taken from its file and run on its own, so the test holds every copy, wherever it sits."""
import ast
import json
import pathlib
import textwrap

import pytest
from fastapi import HTTPException

ROOT = pathlib.Path(__file__).resolve().parents[2]
NAMES = {"parsed", "_parsed", "picks_of"}


def readers():
    for path in sorted(ROOT.glob("demo-*/*/systems/*.py")):
        text = path.read_text(encoding="utf-8")
        if "picks" not in text or "json.loads(answer)" not in text:
            continue
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.FunctionDef) and node.name in NAMES and "json.loads(answer)" in ast.get_source_segment(text, node):
                yield pytest.param(path, node, id=f"{path.parent.parent.parent.name}/{path.name}:{node.name}")


def reader(path, node):
    body = textwrap.dedent(" " * node.col_offset + ast.get_source_segment(path.read_text(encoding="utf-8"), node))
    space = {"json": json, "ast": ast, "HTTPException": HTTPException}
    exec(compile(body, str(path), "exec"), space)
    return space[node.name]


PICKS = [{"item": "run 1", "choice": "none", "quote": "", "ok": True, "note": None}]


READ = ("item", "choice", "quote")


def what_is_read(picks):
    """The fields a measure reads. A reader gives each pick whole, or these fields of it alone."""
    return [{field: pick[field] for field in READ} for pick in picks]


@pytest.mark.parametrize("path,node", list(readers()))
def test_a_reader_takes_json_and_the_same_answer_as_python_writes_it(path, node):
    read = reader(path, node)
    from_json, from_python = read(json.dumps({"picks": PICKS})), read(repr({"picks": PICKS}))
    assert what_is_read(from_json) == what_is_read(PICKS)
    assert from_python == from_json


@pytest.mark.parametrize("path,node", list(readers()))
def test_a_reader_still_refuses_an_answer_that_is_neither(path, node):
    read = reader(path, node)
    for bad in ("picks: none", "__import__('os').system('x')", "[1, 2]", ""):
        with pytest.raises(HTTPException):
            read(bad)


def test_the_readers_are_found():
    # A service may hold one reader that all its systems share, so the readers are not counted: each company whose
    # systems read a model's picks must have one that is found.
    found = {case.id.split("/")[0] for case in readers()}
    assert found >= {"demo-company-data-analytics", "demo-company-it", "demo-company-risk-compliance",
                     "demo-company-security", "demo-energy"}
