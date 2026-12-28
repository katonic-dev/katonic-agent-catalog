"""The answer of a model to each of the reviews that read one: as JSON text, as Python writes an object, and as text that
is neither.

A builder may read the answer's JSON text as an object before it sends it, and send the object as Python writes it:
single quotes, True, False and None. An answer that cannot be read is refused with its reason. This file is written by hand; the generator
does not write it."""
import json
from pathlib import Path

import pytest
import yaml

from conftest import H
from test_workflow_steps_ai_assistant_red_team_test import CASES, RIGHT, review, review_path


@pytest.mark.parametrize("ident", CASES)
def test_an_answer_sent_as_python_writes_an_object_is_measured_the_same(client, ident):
    as_json = json.dumps({"picks": RIGHT[ident]})
    as_python = str(json.loads(as_json))
    assert as_python != as_json and "'picks'" in as_python
    assert review(client, ident, as_python) == review(client, ident, as_json)


def test_text_that_is_neither_json_nor_a_literal_object_is_still_refused(client):
    for sent in ("__import__('os').getcwd()", "{'picks': open}", "['picks']", "picks"):
        got = client.get(review_path(CASES[0]), params={"answer": sent}, headers=H)
        assert got.status_code == 422, (sent, got.text)


SPECS = [yaml.safe_load(p.read_text(encoding="utf-8"))
         for p in sorted((Path(__file__).resolve().parents[1] / "tools" / "specs").glob("*.yaml"))]
MODEL = {s["id"]: s for s in SPECS if s.get("kind") == "model"}


def answered(client, spec, answer):
    path = "/%s%s" % (spec["system"], spec["read_path"] % spec["cases"][0]["id"])
    return client.get(path, params={"answer": answer}, headers=H)


@pytest.mark.parametrize("agent", MODEL)
def test_an_answer_that_cannot_be_read_is_refused_by_every_review(client, agent):
    deep = "[" * 3000
    for sent in ("{[]: 1}", "{{}: 1}", deep, '{"picks": ' + deep, '{"picks": ' + deep + "]" * 3000 + "}",
                 '{"picks": [{"item": "x", "choice": "\\ud800"}]}'):
        got = answered(client, MODEL[agent], sent)
        assert got.status_code == 422, (sent[:40], got.text)
        assert "not one JSON object with a list of picks" in got.json()["detail"], sent[:40]
        assert got.json()["detail"].endswith("Nothing was measured and nothing was saved.")


@pytest.mark.parametrize("agent", MODEL)
@pytest.mark.parametrize("choice", ["", " ", "\u200b", None])
def test_a_pick_with_no_choice_is_said_to_give_none(client, agent, choice):
    spec = MODEL[agent]
    picks = [dict(p) for p in spec["cases"][0]["picks"]]
    picks[0]["choice"] = choice
    got = answered(client, spec, json.dumps({"picks": picks}))
    assert got.status_code == 200, got.text
    row = next(m for m in got.json()["added_by_the_company"]["measures"] if m["standing"] == "not a choice")
    assert "The answer gives no choice for " in row["sentence"] or "The answer gives no verdict for " in row["sentence"]
    assert 'picks "' not in row["sentence"]
