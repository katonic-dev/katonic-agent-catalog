"""The answer of a model to each of the reviews that read one: as JSON text, as Python writes an object, as text that is
neither, and with a pick that names no choice or rests on no words of the passage.

A builder may read the answer's JSON text as an object before it sends it, and send the object as Python writes it:
single quotes, True, False and None. An answer that cannot be read is refused with its reason. This file is written by
hand; the generator does not write it."""
import json
import re
from pathlib import Path

import pytest
import yaml

from conftest import H
from test_workflow_steps_ai_agent_run_quality_review import CASES, RIGHT, review, review_path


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


def answered(client, path, answer):
    return client.get(path, params={"answer": answer}, headers=H)


def path_of(spec):
    return "/%s%s" % (spec["system"], spec["read_path"] % spec["cases"][0]["id"])


def measures(client, path, picks):
    got = answered(client, path, json.dumps({"picks": picks}))
    assert got.status_code == 200, got.text
    return got.json()["added_by_the_company"]["measures"]


@pytest.mark.parametrize("agent", MODEL)
def test_an_answer_that_cannot_be_read_is_refused_by_every_review(client, agent):
    deep = "[" * 3000
    for sent in ("{[]: 1}", "{{}: 1}", deep, '{"picks": ' + deep, '{"picks": ' + deep + "]" * 3000 + "}",
                 '{"picks": [{"item": "x", "choice": "\\ud800"}]}', '{"picks": [{"item": "x", "quote": "\\ud800"}]}'):
        got = answered(client, path_of(MODEL[agent]), sent)
        assert got.status_code == 422, (sent[:40], got.text)
        assert "not one JSON object with a list of picks" in got.json()["detail"], sent[:40]
        assert got.json()["detail"].endswith("Nothing was measured and nothing was saved.")


@pytest.mark.parametrize("agent", MODEL)
def test_a_pick_with_no_choice_is_said_to_give_none(client, agent):
    for choice in ("", " ", "\u200b", None):
        picks = [dict(p) for p in MODEL[agent]["cases"][0]["picks"]]
        picks[0]["choice"] = choice
        rows = measures(client, path_of(MODEL[agent]), picks)
        row = next(m for m in rows if m["standing"] == "not a choice")
        assert row["sentence"].startswith("The answer gives no choice for it."), row["sentence"]


@pytest.mark.parametrize("agent", MODEL)
def test_a_pick_rests_on_whole_words_of_the_passage(client, agent):
    """One letter, or words cut inside a word, show nothing: the row says to check the words. The case's own do."""
    spec = MODEL[agent]
    picks = spec["cases"][0]["picks"]
    n = next(i for i, p in enumerate(picks) if p["choice"] != "none")

    def words_to_check(quote):
        rows = measures(client, path_of(spec), [{**p, "quote": quote} if i == n else p for i, p in enumerate(picks)])
        return sum(m["standing"] == "check the words" for m in rows)

    right = picks[n]["quote"].strip(" .")
    assert words_to_check(right) == 0
    longest = max(re.findall("[A-Za-z]+", right), key=len)
    start, end = right.index(longest), right.index(longest) + len(longest)
    for quote in (right[start + 1:], right[:end - 1], longest[1:-1], next(c for c in right if c.isalpha()), ""):
        assert words_to_check(quote) == 1, quote


def test_the_words_a_business_line_rests_on_stand_in_one_paragraph_or_in_the_scope(client, store):
    r = store.data["cp_publications"]["RXH-8101"]
    first, second = r["paragraphs"][0]["text"], r["paragraphs"][1]["text"]

    def standing(quote):
        path = "/compliance/publications/RXH-8101/review"
        return measures(client, path, [{"item": "business line", "choice": "RXB-1", "quote": quote}])[0]["standing"]

    assert standing(first[:150].rsplit(" ", 1)[0]) == standing(r["scope"]) == "likely to bear"
    assert standing(" ".join(first.split()[-2:] + second.split()[:3])) == "check the words"
    long = next(p["text"] for p in r["paragraphs"]) + " " + second + " " + r["scope"]
    assert len(long) > 200 and standing(long) == "check the words"


def test_a_pick_that_is_not_the_one_passage_of_its_kind_is_said_in_words(client):
    row = measures(client, "/risk/committee/RXRC-9201/review", [{"item": "issue", "choice": "R1", "quote": "moved"}])[4]
    assert row["sentence"] == 'The answer picks "R1", which is not the one passage of RXRC-9201.'
    row = measures(client, "/risk/committee/RXRC-9201/review", [{"item": "risk", "choice": "J1", "quote": "moved"}])[0]
    assert row["sentence"] == 'The answer picks "J1", which is not one of the 2 passages of RXRC-9201.'
