"""The meter data system, part 3: the smart meter rollout batches and the rollout rules. Every right answer of
scenarios/meter-rollout.md proved against the service, and every refusal."""
from pathlib import Path

import pytest

from conftest import H

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "meter-rollout.md"
CASES = ["SMB-7101", "SMB-7102", "SMB-7103", "SMB-7104", "SMB-7199"]


def get(client, path, status=200):
    r = client.get(f"/meter{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/meter{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def body(mark="no revisit", proposal="for the rollout manager, no revisit needed"):
    return {"rows": [{"job_id": "SMB-7101", "what_the_records_show": "Shows.", "rule": "-", "source": "SMB-7101", "mark": mark}],
            "proposal": proposal}


def test_the_list_of_batches(client):
    every = get(client, "/rollout-batches")
    assert [b["id"] for b in every["items"]] == CASES[:4]
    assert all(b["drafts_on_file"] == {"exception_reviews": 0} and "added_by_the_utility" not in b for b in every["items"])


@pytest.mark.parametrize("bid, groups, revisits", [
    ("SMB-7101", "No failed installation to group.", "No revisit is needed."),
    ("SMB-7102", "No access (SM-1): SMJ-71021 and SMJ-71022. No signal (SM-3): SMJ-71023.",
     "Revisits needed: SMJ-71021 and SMJ-71022, with an appointment booked with the customer; SMJ-71023, with an external aerial kit."),
    ("SMB-7103", "Unsafe meter position (SM-2): SMJ-71031. Customer refused (SM-4): SMJ-71032.",
     "Revisits needed: SMJ-71031, with the meter position made safe by an electrician first."),
    ("SMB-7104", "No access (SM-1): SMJ-71041. Cause not recorded (SM-5): SMJ-71042.",
     "Revisits needed: SMJ-71041, with an appointment booked with the customer.")])
def test_each_batch_is_grouped_as_the_scenarios_say(client, bid, groups, revisits):
    w = get(client, f"/rollout-batches/{bid}")["added_by_the_utility"]
    assert w["groups_sentence"] == groups and w["revisits_sentence"] == revisits
    text = SCENARIOS.read_text(encoding="utf-8")
    assert groups in text and revisits in text


def test_the_counts_and_a_cause_not_recorded(client):
    assert get(client, "/rollout-batches/SMB-7102")["added_by_the_utility"]["counts_sentence"] == (
        "37 of 40 planned installations of SMB-7102 were completed; 3 failed.")
    w = get(client, "/rollout-batches/SMB-7104")["added_by_the_utility"]
    assert w["causes_not_recorded"] == ["SMJ-71042"] and w["installation_measures"][1]["standing"] == "cannot be told"


def test_a_batch_not_held(client):
    assert "No rollout batch with id SMB-7199" in get(client, "/rollout-batches/SMB-7199", status=404)["detail"]
    post(client, "/rollout-batches/SMB-7199/exception-reviews", body(), status=404)


def test_a_review_is_a_draft_with_versions_and_the_batch_is_unchanged(client):
    before = get(client, "/rollout-batches/SMB-7101")
    first = post(client, "/rollout-batches/SMB-7101/exception-reviews", body(proposal="Proposal: for the rollout manager, no revisit needed."))
    second = post(client, "/rollout-batches/SMB-7101/exception-reviews", body())
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert first["draft"]["proposal"] == "for the rollout manager, no revisit needed"
    after = get(client, "/rollout-batches/SMB-7101")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("bad", [body(mark="later"), body(proposal="book them all"), {"rows": [], "proposal": "for the rollout manager, no revisit needed"}])
def test_a_review_that_does_not_fit_is_refused(client, bad):
    post(client, "/rollout-batches/SMB-7101/exception-reviews", bad, status=422)
    assert get(client, "/rollout-batches/SMB-7101/exception-reviews")["count"] == 0


def test_a_review_names_the_batchs_installations_and_the_rollout_rules(client):
    path = "/rollout-batches/SMB-7102/exception-reviews"

    def row(job, rule):
        sent = body(mark="revisit", proposal="for the rollout manager, revisits to book")
        sent["rows"][0].update({"job_id": job, "rule": rule})
        return sent

    kept = post(client, path, row(" smj-71021 ", " sm-1 "))["draft"]["rows"][0]
    assert (kept["job_id"], kept["rule"]) == ("SMJ-71021", "SM-1")
    for job, rule, words in (("SMJ-71031", "SM-1", "SMJ-71031 is not in SMB-7102"), ("SMB-7101", "-", "SMB-7101 is not in SMB-7102"),
                             ("SMJ-71021", "SM-9", "SM-9, which is not a rollout rule"), ("SMJ-71021", "DR-1", "DR-1, which is not a rollout rule"),
                             ("SMJ-71021", "-", "-, which is not a rollout rule"), ("SMJ-71021", " ", "no rule, which is not a rollout rule")):
        detail = post(client, path, row(job, rule), status=422)["detail"]
        assert words in detail and detail.endswith("Nothing was saved."), (job, rule)
    assert get(client, path)["count"] == 1


def test_every_case_is_on_the_scenarios_page():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert all(c in text for c in CASES)
