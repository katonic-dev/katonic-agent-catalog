"""The answer of a model to each of the reviews that read one: as JSON text, as Python writes an object, and as text that
is neither; and the words a pick rests on.

A builder may read the answer's JSON text as an object before it sends it, and send the object as Python writes it:
single quotes, True, False and None. An answer that cannot be read is refused with its reason. This file is written by
hand; the generator does not write it."""
import json
import re
from pathlib import Path

import pytest
import yaml

from conftest import H

SPECS = [yaml.safe_load(p.read_text(encoding="utf-8"))
         for p in sorted((Path(__file__).resolve().parents[1] / "tools" / "specs").glob("*.yaml"))]
MODEL = {s["id"]: s for s in SPECS if s.get("kind") == "model"}


def answered(client, spec, answer, case=0):
    path = "/%s%s" % (spec["system"], spec["read_path"] % spec["cases"][case]["id"])
    return client.get(path, params={"answer": answer}, headers=H)


def measures(client, spec, picks):
    got = answered(client, spec, json.dumps({"picks": picks}))
    assert got.status_code == 200, got.text
    return got.json()["added_by_the_company"]["measures"]


def test_the_five_reviews_that_read_an_answer_are_here():
    assert len(MODEL) == 5


@pytest.mark.parametrize("agent", MODEL)
def test_an_answer_sent_as_python_writes_an_object_is_measured_the_same(client, agent):
    spec = MODEL[agent]
    for n, case in enumerate(spec["cases"]):
        as_json = json.dumps({"picks": case["picks"]})
        as_python = str(json.loads(as_json))
        assert as_python != as_json
        assert answered(client, spec, as_python, n).json() == answered(client, spec, as_json, n).json()


@pytest.mark.parametrize("agent", MODEL)
def test_an_answer_that_cannot_be_read_is_refused_by_every_review(client, agent):
    deep = "[" * 3000
    for sent in ("__import__('os').getcwd()", "{'picks': open}", "['picks']", "picks", "{[]: 1}", "{{}: 1}", deep,
                 '{"picks": ' + deep, '{"picks": ' + deep + "]" * 3000 + "}",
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
    row = next(m for m in measures(client, spec, picks) if m["standing"] == "not a choice")
    assert row["sentence"] == "The answer gives no choice for the %s." % picks[0]["item"]


@pytest.mark.parametrize("agent", MODEL)
def test_the_words_of_a_pick_are_whole_words_of_three_letters_or_more(client, agent):
    spec = MODEL[agent]
    for n, pick in enumerate(spec["cases"][0]["picks"]):
        word = max(re.findall(r"\w+", pick["quote"]), key=len)
        for quote in (word[0], word[:-1], word[1:]):  # one letter, and a word with one letter cut off
            picks = [dict(p) for p in spec["cases"][0]["picks"]]
            picks[n]["quote"] = quote
            assert "check the words" in [m["standing"] for m in measures(client, spec, picks)], (pick["item"], quote)
        assert "check the words" not in [m["standing"] for m in measures(client, spec, spec["cases"][0]["picks"])]


def test_a_name_of_a_query_stands_in_it_without_its_schema(client):
    spec = MODEL["table-documentation-draft"]
    picks = [dict(p) for p in spec["cases"][0]["picks"]]
    for quote, standing in (("DailyRevenue", "proposed"), ("sales.Orders", "proposed"), ("Orders", "proposed"),
                            ("aily", "check the words"), ("DESC", "check the words")):
        picks[0]["quote"] = quote
        assert measures(client, spec, picks)[0]["standing"] == standing, quote
