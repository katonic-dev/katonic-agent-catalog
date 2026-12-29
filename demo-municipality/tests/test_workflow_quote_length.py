"""A quote must say something: each workflow of the government pack that holds a quote to its source refuses a quote
shorter than its QUOTE_LEAST, unless the quote is the whole of a text that is shorter.

Before this rule the check asked only that the quoted words stand somewhere in the source, so a single letter passed as
a quote. The test finds, in each workflow's step.py, every function that reads QUOTE_LEAST and calls it with a source
it builds from the names of the function's arguments.
"""
import ast
import importlib.util
import inspect
from pathlib import Path

import pytest

PACK = Path(__file__).resolve().parents[2] / "government" / "agents"
LONG = "theengineofthevehiclewasreplacedentirelyinmarch"     # no space, capital or mark a check could tidy away
SHORT = "ab"
QUOTE_NAMES = ("quote", "words")
TEXT_NAMES = ("text",)
LIST_NAMES = ("texts", "lines", "places")
PAGE_NAMES = ("page", "paper")


def _checks():
    found = []
    for path in sorted(PACK.glob("*/workflow/step.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and "QUOTE_LEAST" in ast.unparse(node):
                found.append(pytest.param(path, node.name, id="%s-%s" % (path.parts[-3], node.name)))
    return found


CHECKS = _checks()


def _load(path):
    spec = importlib.util.spec_from_file_location("step_%s" % path.parts[-3].replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _ask(module, name, quote, source):
    """Call the check with the quote and with the source in the shape each of its arguments takes."""
    for helper in ("words_of", "message_words", "item_words", "record_words"):
        if hasattr(module, helper):
            setattr(module, helper, lambda *given: [source])
    arguments = []
    for argument in inspect.signature(getattr(module, name)).parameters:
        if argument in QUOTE_NAMES:
            arguments.append(quote)
        elif argument in TEXT_NAMES:
            arguments.append(source)
        elif argument in LIST_NAMES:
            arguments.append([source])
        elif argument in PAGE_NAMES:
            arguments.append({"text": source})
        elif argument == "meet":
            arguments.append({"texts": {"S-1": source}})
        elif argument == "cons":
            arguments.append({"responses": {"S-1": {"text": source}}})
        elif argument in ("source", "rid"):
            arguments.append("S-1")
        elif argument == "item":
            arguments.append({"words": [source]})
        else:
            arguments.append("S-1")      # a part or a field name, or a record the helpers above answer for
    return getattr(module, name)(*arguments)


def test_every_pack_workflow_with_the_rule_is_tested():
    assert CHECKS, "no step.py of the pack reads QUOTE_LEAST"


@pytest.mark.parametrize("path, name", CHECKS)
def test_a_quote_shorter_than_the_least_length_is_refused(path, name):
    module = _load(path)
    least = module.QUOTE_LEAST
    assert least >= 4
    assert _ask(module, name, LONG[0], LONG) is False, "one letter passed as a quote"
    assert _ask(module, name, LONG[3:3 + least - 1], LONG) is False, "%d characters passed as a quote" % (least - 1)


@pytest.mark.parametrize("path, name", CHECKS)
def test_a_quote_of_the_least_length_and_the_whole_of_a_short_text_are_accepted(path, name):
    module = _load(path)
    least = module.QUOTE_LEAST
    assert _ask(module, name, LONG[3:3 + least], LONG) is True, "a quote of %d characters was refused" % least
    assert _ask(module, name, LONG, LONG) is True
    assert _ask(module, name, SHORT, SHORT) is True, "the whole of a short text was refused"
    assert _ask(module, name, "zz", LONG) is False, "words that are not in the source passed"
