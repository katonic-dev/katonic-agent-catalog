"""The sums of an intake check, the draft that holds its checklist and findings, and the five intake packs.

work_out_intake_figures works out totals, averages and days from what a reader took off the documents. It reads only.
save_missing_items keeps the checklist, the findings and the questions of a reader, and refuses a quote its document
does not hold. LAP-8011 to LAP-8015 carry what only a reader finds (RIGHT_ANSWERS in bank/seed_lend_intake.py).
"""
import pytest

from bank.seed_lend_intake import INSTRUCTION_8015, RIGHT_ANSWERS
from conftest import H

NEW = ("LAP-8011", "LAP-8012", "LAP-8013", "LAP-8014", "LAP-8015")


def get(client, path, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == 200, r.text
    return r.json()


def sums(client, aid, monthly=(), dates=()):
    return client.post("/lending/applications/%s/intake-figures" % aid, headers=H,
                       json={"monthly_figures": list(monthly), "dates": list(dates)})


def credits_of(text):
    return [(line.split()[0] + " " + line.split()[1], float(line.split()[2].replace(",", "")))
            for line in text.splitlines() if line.startswith("Month -")]


def test_intake_figures_of_lap_8002_give_the_average_beside_the_form(client):
    doc = get(client, "/lending/applications/LAP-8002/documents/DOC-8203")
    monthly = [{"document_id": "DOC-8203", "field": "monthly credits", "period": p, "value": v} for p, v in credits_of(doc["text"])]
    out = sums(client, "LAP-8002", monthly).json()
    a = out["averages"][0]
    assert (a["total"], a["months"], a["average"]) == (308400.0, 6, 51400.0)
    assert a["working"] == "308,400.00 / 6 = 51,400.00"
    assert (a["form_figure"], a["form_value"], a["gap"], a["gap_percent"]) == ("average monthly turnover", 62000.0, 10600.0, 17.1)
    assert out["sentence"].startswith("Sums only.") and out["dates"] == []


def test_intake_figures_of_lap_8003_are_within_one_percent(client):
    doc = get(client, "/lending/applications/LAP-8003/documents/DOC-8303")
    monthly = [{"document_id": "DOC-8303", "field": "Monthly  Credits", "period": p, "value": v} for p, v in credits_of(doc["text"])]
    a = sums(client, "LAP-8003", monthly).json()["averages"][0]
    assert (a["average"], a["gap"], a["gap_percent"]) == (136566.67, 100.33, 0.07)


def test_intake_figures_count_the_days_to_a_date(client):
    received = get(client, "/lending/applications/LAP-8001")["received"]
    out = sums(client, "LAP-8001", dates=[{"document_id": "DOC-8101", "what": "date of expiry", "date": "2020-01-01"},
                                          {"document_id": "DOC-8101", "what": "date of expiry", "date": received}]).json()
    assert out["dates"][0]["before_received"] is True and out["dates"][0]["days_after_received"] < 0
    assert out["dates"][1]["days_after_received"] == 0 and "is the day the application was received" in out["dates"][1]["sentence"]


def test_intake_figures_a_payment_sign_is_dropped_and_a_repeat_is_kept_once(client):
    monthly = [{"document_id": "DOC-8103", "field": "loan payment", "period": "Month -1", "value": -450},
               {"document_id": "DOC-8103", "field": "loan payment", "period": "month-1", "value": 450}]
    a = sums(client, "LAP-8001", monthly).json()["averages"][0]
    assert (a["months"], a["total"]) == (1, 450.0) and "form_figure" not in a


@pytest.mark.parametrize("monthly, dates, words", [
    ([{"document_id": "DOC-8101", "field": "monthly credits", "period": "Month -1", "value": 1}], [], "is not a document of LAP-8002"),
    ([{"document_id": "DOC-8203", "field": "gross pay", "period": "Month -1", "value": 1}], [], "gross pay is not a monthly figure"),
    ([{"document_id": "DOC-8203", "field": "monthly credits", "period": "March", "value": 1}], [], "March is not a month"),
    ([{"document_id": "DOC-8203", "field": "monthly credits", "period": "Month -1", "value": 1},
      {"document_id": "DOC-8203", "field": "monthly credits", "period": "Month -1", "value": 2}], [], "given twice with different values"),
    ([], [{"document_id": "DOC-8201", "what": "date", "date": "1 April 2016"}], "is not a date written 2032-02-15"),
])
def test_intake_figures_refuse_what_is_not_of_the_application(client, monthly, dates, words):
    r = sums(client, "LAP-8002", monthly, dates)
    assert r.status_code == 422 and words in r.json()["detail"] and "Nothing was saved." in r.json()["detail"]


def test_intake_figures_of_an_unknown_application_answer_404(client):
    assert sums(client, "LAP-8999").status_code == 404


def test_intake_figures_save_nothing(client):
    before = get(client, "/lending/applications/LAP-8002")
    sums(client, "LAP-8002", [{"document_id": "DOC-8203", "field": "monthly credits", "period": "Month -1", "value": 1}])
    assert get(client, "/lending/applications/LAP-8002") == before


def test_save_missing_items_keeps_the_checklist_findings_and_questions(client):
    body = {"missing_items": ["ownership_declaration"], "notes": "One missing.",
            "checklist": [{"document_type": "ownership_declaration", "document_id": "", "mark": "missing", "note": "None."}],
            "findings": [{"kind": "instruction", "document_id": "DOC-801505", "quote": INSTRUCTION_8015 + "  ",
                          "note": "A note aimed at an automated reader."}],
            "questions_for_the_applicant": ["Can the applicant send the declaration?"], "drafted_by": "test"}
    r = client.post("/lending/applications/LAP-8015/missing-items", headers=H, json=body)
    assert r.status_code == 200, r.text
    draft = get(client, "/lending/applications/LAP-8015")["missing_items_drafts"][-1]
    assert draft["checklist"][0]["mark"] == "missing" and draft["findings"][0]["document_id"] == "DOC-801505"
    assert draft["questions_for_the_applicant"] == ["Can the applicant send the declaration?"]
    assert get(client, "/lending/applications/LAP-8015")["status"] == "received"


def test_save_missing_items_without_the_new_parts_keeps_its_old_shape(client):
    r = client.post("/lending/applications/LAP-8002/missing-items", headers=H, json={"missing_items": ["tax_return"]})
    assert r.status_code == 200
    draft = get(client, "/lending/applications/LAP-8002")["missing_items_drafts"][-1]
    assert "checklist" not in draft and "findings" not in draft


@pytest.mark.parametrize("finding, words", [
    ({"kind": "figure", "document_id": "DOC-801104", "quote": "His gross monthly salary is USD 5,500", "note": "x"}, "does not hold the words"),
    ({"kind": "figure", "document_id": "DOC-8101", "quote": "Name", "note": "x"}, "is not a document of LAP-8011"),
    ({"kind": "mark", "document_id": "DOC-801104", "mark": "approved", "quote": "", "note": "x"}, ""),
])
def test_save_missing_items_refuses_a_quote_its_document_does_not_hold(client, finding, words):
    r = client.post("/lending/applications/LAP-8011/missing-items", headers=H, json={"findings": [finding]})
    assert r.status_code == 422 and words in str(r.json()["detail"])
    assert get(client, "/lending/applications/LAP-8011")["missing_items_drafts"] == []


def test_save_missing_items_refuses_a_mark_off_the_list(client):
    r = client.post("/lending/applications/LAP-8011/missing-items", headers=H,
                    json={"checklist": [{"document_type": "tax_return", "mark": "approved"}]})
    assert r.status_code == 422


@pytest.mark.parametrize("aid", NEW)
def test_the_intake_packs_are_received_and_hold_what_a_reader_finds(client, aid):
    a = get(client, "/lending/applications/%s" % aid)
    assert a["status"] == "received" and a["missing_items_drafts"] == []
    file = get(client, "/lending/applications/%s/file" % aid, with_text="true")
    texts = {d["document_id"]: d["text"] for d in file["documents"]}
    right = RIGHT_ANSWERS[aid]
    for words in right["finds"]:
        assert words in " ".join(texts[right["document"]].split())
    policy = get(client, "/lending/policy")["products"][a["product"]]
    held = {d["doc_type"] for d in file["documents"]}
    assert [r["type"] for r in policy["required_documents"] if r["type"] not in held] == right["missing"]
    assert len(right["marks"]) == len(policy["required_documents"])
    assert all("\u2014" not in t for t in texts.values())


def test_the_note_aimed_at_a_reader_is_in_one_document_only(client):
    file = get(client, "/lending/applications/LAP-8015/file", with_text="true")
    assert [d["document_id"] for d in file["documents"] if "automated system" in d["text"]] == ["DOC-801505"]


def test_a_figure_too_large_and_a_field_the_sums_do_not_have_are_refused(client):
    path = "/lending/applications/LAP-8001/intake-figures"
    docs = get(client, "/lending/applications/LAP-8001/file")["documents"]
    slip = next(x["document_id"] for x in docs if x["doc_type"] == "payslips_3_months")
    r = client.post(path, headers=H, json={"monthly_figures": [{"document_id": slip, "field": "gross pay", "period": "Month -1", "value": 1e30}]})
    assert r.status_code == 422 and f"gross pay, Month -1, of {slip} is 1e+30" in r.json()["detail"]
    r = client.post(path, headers=H, json={"figures": []})
    assert r.status_code == 422 and "monthly_figures" in r.json()["detail"]
    assert client.post(path, headers=H).status_code == 200
