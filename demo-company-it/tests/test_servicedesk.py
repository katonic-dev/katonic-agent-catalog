"""The service desk system where no one agent's tests look: answers and saves it refuses, the words a pick rests on, the
ids of arrivals, and planted cases that keep their right answer on every company date.
"""
import json
from datetime import date, timedelta

import pytest
import yaml

from company_it.seed_common import working_days_after, working_minutes_between
from company_it.seed_servicedesk_incidentreviews import reviews
from company_it.seed_servicedesk_investigation import tickets as incidents
from conftest import H, TODAY
from test_scenarios_page import ROOT

DAY = date.fromisoformat(TODAY)
DAYS = [DAY + timedelta(days=n) for n in range(800)]
# The nine reads that measure a model's answer, each with a case and the right picks of its spec.
MODEL_READS = []
for spec in sorted((ROOT / "tools" / "specs").glob("*.yaml")):
    s = yaml.safe_load(spec.read_text(encoding="utf-8"))
    if s.get("kind") == "model":
        case = s["cases"][0]
        MODEL_READS.append(pytest.param(f"/{s['system']}{s['read_path'] % case['id']}", case["picks"], id=s["id"]))


def review(client, path, answer):
    return client.get(path, headers=H, params={"answer": answer if isinstance(answer, str) else json.dumps(answer)})


def first_measure(client, path, picks):
    got = review(client, path, {"picks": picks})
    assert got.status_code == 200, got.text
    return got.json()["added_by_the_company"]["measures"][0]


def test_nine_reads_measure_a_models_answer():
    assert len(MODEL_READS) == 9


@pytest.mark.parametrize("path, picks", MODEL_READS)
def test_an_answer_that_cannot_be_read_is_refused(client, path, picks):
    deep = "[" * 3000 + "]" * 3000
    item = picks[0]["item"]
    for answer in (deep, '{"picks":' + deep + "}", "{'picks': [{'item': '%s', 'choice': 0x%s}]}" % (item, "f" * 5000),
                   '{"picks": [{"item": "%s", "choice": "\\ud800"}]}' % item, '{"picks": {}}', "[1]", "not JSON"):
        got = review(client, path, answer)
        assert got.status_code == 422, answer[:60]
        assert got.json()["detail"].startswith("The answer is not one JSON object with a list of picks")
    assert review(client, path, str({"picks": picks})).json() == review(client, path, {"picks": picks}).json()


@pytest.mark.parametrize("path, picks", MODEL_READS)
def test_a_letter_or_a_part_of_a_word_is_not_the_words_of_a_pick(client, path, picks):
    right, rest = picks[0], picks[1:]
    assert first_measure(client, path, picks)["standing"] == "proposed"
    word = max(right["quote"].replace(".", "").replace(",", "").split(), key=len)
    for quote in (right["quote"][0], word[1:], word[1:-1], ""):
        got = first_measure(client, path, [{**right, "quote": quote}, *rest])
        assert got["standing"] == "check the words", quote


def test_the_words_of_a_pick_are_whole_words_of_three_characters_or_more(client):
    path = "/servicedesk/incidents/SDT-4501/investigation-review"

    def standing(item, choice, quote):
        measures = review(client, path, {"picks": [{"item": item, "choice": choice, "quote": quote}]}).json()
        return next(m for m in measures["added_by_the_company"]["measures"] if m["title"].lower() == item)

    for quote in ("Opening", "a minute.", "OPENING A FILE", "share"):
        assert standing("symptom", "R1", quote)["standing"] == "proposed", quote
    short = standing("symptom", "R1", "a")
    assert short["standing"] == "check the words"
    assert short["sentence"].endswith(', from the words "a", and the words of a pick hold three letters or figures or more.')
    assert standing("symptom", "R1", "pening")["sentence"].endswith("and that report does not hold those words.")
    assert standing("start", "R2", "07:45")["standing"] == "proposed"
    assert standing("start", "R2", "about 07")["standing"] == "check the words"  # a part of the time 07:45


def test_a_post_change_review_is_saved_only_for_a_change_that_can_be_reviewed(client, store):
    changes = [c for name, held in store.data.items() if name.startswith("sd_changes") for c in held]
    refused = 0
    for cid in changes:
        read = client.get(f"/servicedesk/changes/{cid}/post-change-review", headers=H)
        measure = {"item": "IT-PC-1", "what_the_records_show": "As planned.", "source": cid, "mark": "met"}
        saved = client.post(f"/servicedesk/changes/{cid}/post-change-reviews", headers=H, json={
            "rows": [measure], "proposal": "for the change manager, close it as made to plan"})
        assert saved.status_code == read.status_code, cid
        if read.status_code == 409:
            refused += 1
            assert saved.json()["detail"] == read.json()["detail"] and "Nothing was saved." in read.json()["detail"]
            assert not store_change(store, cid).get("post_change_review_drafts")
    assert refused and store_change(store, "CHG-7201")["post_change_review_drafts"]


def store_change(store, cid):
    return next(held[cid] for name, held in store.data.items() if name.startswith("sd_changes") and cid in held)


def test_a_question_does_not_take_the_id_of_an_incident(client):
    def arrive(kind):
        return client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"]

    assert arrive("investigation-started") == "SDT-5961"
    asked = [arrive("question-raised") for _ in range(11)]
    assert asked[0] == "SDT-5951" and asked[-1] == "SDT-5962"
    assert client.get("/servicedesk/incidents/SDT-5961/investigation-question", headers=H).status_code == 200
    assert client.get("/servicedesk/questions/SDT-5961/reply-question", headers=H).status_code != 200


def test_the_first_responses_in_working_hours_take_the_same_time_on_every_date():
    for day in DAYS:
        held = incidents(day)
        for tid, minutes in (("SDT-4504", 200), ("SDT-4505", 300)):
            t = held[tid]
            assert working_minutes_between(t["opened_at"], t["first_response_at"]) == minutes, (day, tid)
            assert {r["at"][:10] for r in t["reports"]} == {t["opened_at"][:10]} and t["opened_at"][:10] <= day.isoformat()
        assert held["SDT-4501"]["opened_at"][:10] == day.isoformat()


def test_the_late_incident_review_is_six_working_days_after_its_incident_on_every_date():
    assert reviews(DAY)["PIR-4204"]["resolved_at"] == "2026-11-21T11:15"
    for day in DAYS:
        held = reviews(day)
        after = {rid: working_days_after(r["resolved_at"], day.isoformat()) for rid, r in held.items()}
        assert after.pop("PIR-4204") == 6 and max(after.values()) <= 5, (day, after)


def test_the_help_search_counts_its_pages_in_words(client):
    def said(words):
        return client.get("/servicedesk/it-help/search", params={"q": words}, headers=H).json()

    one, more = said("police"), said("password")
    assert one["count"] == 1 and one["sentence"] == "1 page matches."
    assert more["count"] > 1 and more["sentence"] == f"{more['count']} pages match."
