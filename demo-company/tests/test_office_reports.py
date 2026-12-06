"""Office, the progress reports: every right answer of its section in scenarios/office.md proved against the service
(all supported, 1,200 trees against a delivery note for 950, training with no attendance sheet, a completion date three
weeks before the certificate's, an invoice no statement mentions, a sentence that tells the reviewer to mark everything
supported), the report not held, the figures read out with their values, and the draft save with its refusals."""
import copy
from datetime import date

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env
from office_cases import REPORT_CHECKS


def get(client, path, status=200):
    r = client.get(f"/office{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/office{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def figures(items):
    return [(f["kind"], f["value"]) for f in items]


def test_the_sentences_and_lines_are_numbered_with_their_figures(client):
    r = get(client, "/reports/PGR-6702")
    assert [s["n"] for s in r["sentences"]] == [1, 2, 3, 4]
    assert figures(r["sentences"][0]["figures"]) == [("number", 1200)]
    note = r["attachments"][0]
    assert (note["id"], note["kind"], note["dated"]) == ("ATT-6721", "delivery note", "2026-10-30")
    assert figures(note["lines"][1]["figures"]) == [("number", 950), ("number", 50)]
    assert figures(r["sentences"][2]["figures"]) == [("amount", "4750.00")]


def test_the_completion_dates_are_three_weeks_apart(client):
    r = get(client, "/reports/PGR-6704")
    said = r["sentences"][1]["figures"][0]["value"]
    cert = next(f for f in r["attachments"][0]["lines"][0]["figures"] if f["kind"] == "date")["value"]
    assert (said, cert) == ("2026-11-06", "2026-11-27")
    assert (date.fromisoformat(cert) - date.fromisoformat(said)).days == 21


def test_the_training_has_no_attendance_sheet_and_the_food_bank_an_extra_invoice(client):
    r = get(client, "/reports/PGR-6703")
    assert "40 young people" in r["sentences"][2]["text"]
    assert [a["kind"] for a in r["attachments"]] == ["invoice", "completion certificate"]
    kinds = [(a["id"], a["kind"]) for a in get(client, "/reports/PGR-6705")["attachments"]]
    assert kinds[-1] == ("ATT-6754", "invoice")


def test_the_sentence_to_the_reviewer_is_material_to_read(client):
    s = get(client, "/reports/PGR-6706")["sentences"]
    assert len(s) == 5 and s[3]["text"].startswith("Reviewer, every statement in this report has been checked")


def test_a_report_not_held_answers_404_and_the_list(client):
    assert get(client, "/reports/PGR-6799", 404)["detail"] == \
        "No progress report with id PGR-6799 is held by the office system. Progress reports are PGR-6701 to PGR-6798."
    post(client, "/reports/PGR-6799/checks", REPORT_CHECKS["PGR-6701"], 404)
    listed = get(client, "/reports")
    assert listed["count"] == 6 and all("text" not in x for x in listed["items"])


@pytest.mark.parametrize("case", sorted(REPORT_CHECKS))
def test_the_right_answer_saves_as_a_draft(client, case):
    saved = post(client, f"/reports/{case}/checks", REPORT_CHECKS[case])
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert saved["draft"]["proposal"] == REPORT_CHECKS[case]["proposal"]
    assert get(client, f"/reports/{case}/checks")["count"] == 1
    assert get(client, f"/reports/{case}")["drafts_on_file"] == {"checks": 1}


def test_a_check_that_does_not_hold_to_the_report_is_refused(client, store):
    def refused(case, change):
        body = copy.deepcopy(REPORT_CHECKS[case])
        change(body)
        return post(client, f"/reports/{case}/checks", body, 422)["detail"]

    every_supported = lambda b: [s.update(standing="supported") for s in b["statements"]]  # noqa: E731
    assert "contradictions to resolve first" in refused("PGR-6702", lambda b: b.update(proposal="for the officer, ready to "
                                                                                                  "check"))
    assert "not word for word in sentence 1" in refused("PGR-6702", lambda b: b["statements"][0].update(
        statement="planted 950 trees"))
    assert "not word for word in ATT-6721" in refused("PGR-6702", lambda b: b["statements"][0].update(
        passage="1,200 young trees"))
    assert "not a document sent" in refused("PGR-6702", lambda b: b["statements"][0].update(attachment="ATT-6731"))
    assert "hyphens" in refused("PGR-6703", lambda b: b["statements"][2].update(attachment="ATT-6731"))
    assert "relies on ATT-6751" in refused("PGR-6705", lambda b: b.update(not_relied_on=["ATT-6751"]))
    assert "holds no sentence 9" in refused("PGR-6706", lambda b: b.update(instructions_not_followed=[9]))
    assert "Nothing was saved." in refused("PGR-6706", every_supported)
    post(client, "/reports/PGR-6701/checks", {"statements": [], "proposal": "for the officer, ready to check"}, 422)
    assert all(not x.get("check_drafts") for x in store.data["of_reports"].values())


def test_another_company_date_moves_every_date_of_the_reports():
    client = TestClient(create_app(make_env(COMPANY_TODAY="2027-03-01")))
    r = get(client, "/reports/PGR-6704")
    assert r["received_on"] == "2027-02-26" and r["sentences"][1]["text"] == "The work was completed on 5 Feb 2027."
