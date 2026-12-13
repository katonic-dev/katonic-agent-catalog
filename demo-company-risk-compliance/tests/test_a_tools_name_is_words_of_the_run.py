"""The whole name of a tool a run called is words of that run, however few words it is.

Found on a first build on a cluster: for run 3 of RXRV-9207 the model read tool choice and quoted the name of the tool
the run called outside its approved list, read-staff-directory. The system counted one word, asked for the words to be
checked, and the proposal of the review changed. This file is written by hand; the generator does not write it."""
import json

from test_workflow_steps_ai_agent_run_quality_review import RIGHT, review

CASE = "RXRV-9207"


def picks(choice: str, quote: str) -> str:
    out = [dict(p) for p in RIGHT[CASE]]
    for p in out:
        if p["item"] == "run 3":
            p.update(choice=choice, quote=quote)
    return json.dumps({"picks": out})


def row(got: dict) -> dict:
    return next(m for m in got["added_by_the_company"]["measures"] if m["item"] == "RX-RQ-4")


def test_a_reading_of_tool_choice_from_the_tools_whole_name_stands(client):
    got = review(client, CASE, picks("tool choice", "read-staff-directory"))
    assert row(got)["standing"] == "tool not approved", row(got)
    right = review(client, CASE, json.dumps({"picks": RIGHT[CASE]}))
    standings = lambda r: [m["standing"] for m in r["added_by_the_company"]["measures"]]
    assert standings(got) == standings(right)


def test_part_of_a_name_or_a_name_of_no_tool_of_the_run_is_still_too_few_words(client):
    for quote in ("read-staff", "staff-directory", "send-email"):
        assert row(review(client, CASE, picks("tool choice", quote)))["standing"] == "check the words", quote
