"""Payables, Vendor Bank Change Check: every right answer of the bank change section of scenarios/payables.md proved against
the service, the limits that must not fire, the last four digits only, and the draft."""
import copy
import json
from pathlib import Path

from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env


def get(client, path, status=200):
    r = client.get(f"/payables{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/payables{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def check(client, rid):
    return get(client, f"/bank-change-requests/{rid}/check")["added_by_the_company"]


def by_rule(client, rid):
    return {m["rule"]: m for m in check(client, rid)["rule_measures"]}


def marks(client, rid):
    return {k: v["standing"] for k, v in by_rule(client, rid).items()}


def test_bcr_7401_email_only_and_the_wrong_number_called(client):
    a = check(client, "BCR-7401")
    assert a["proposal_the_rules_give"] == "back to the vendor master team for a callback to the number on file"
    assert marks(client, "BCR-7401") == {"-": "control point", "VB-1": "signal", "VB-2": "not met", "VB-3": "signal",
                                         "VB-4": "signal", "VB-5": "not seen", "VB-6": "signal", "VB-7": "met",
                                         "VB-8": "not seen", "VB-9": "met"}
    r = by_rule(client, "BCR-7401")
    assert "ending 2210 at Marrowgate Bank, Meridia" in r["-"]["sentence"] and "ending 8830 at Calvaro Commerce Bank, Calvaro" in r["-"]["sentence"]
    assert "the number in the email's signature" in r["VB-2"]["sentence"]
    assert "INV-7321, USD 18,240.00, due 2 Dec 2026, 2 working days, in the run PR-2026-12-01" in r["VB-4"]["sentence"]
    assert "brackwater-steels.example" in r["VB-6"]["sentence"] and "brackwater-steel.example" in r["VB-6"]["sentence"]
    assert "3 Mar 2022" in r["-"]["sentence"] and "nothing about who sent the request" in a["note"]


def test_bcr_7402_a_change_exactly_90_days_before_and_a_payment_on_the_6th_working_day(client):
    assert check(client, "BCR-7402")["proposal_the_rules_give"] == "for the vendor master team lead, signals to weigh"
    m = marks(client, "BCR-7402")
    assert (m["VB-1"], m["VB-2"], m["VB-3"], m["VB-4"], m["VB-5"], m["VB-6"], m["VB-7"], m["VB-8"]) == (
        "met", "met", "not seen", "not seen", "signal", "does not apply", "met", "not seen")
    r = by_rule(client, "BCR-7402")
    assert "due 8 Dec 2026, the 6th working day after today" in r["VB-4"]["sentence"]  # must not fire
    assert "1 Sep 2026 under BCR-7412, 90 days before today, exactly on the limit" in r["VB-5"]["sentence"]


def test_bcr_7403_a_change_91_days_before_no_signal(client):
    assert check(client, "BCR-7403")["proposal_the_rules_give"] == "for the vendor master team lead, no signal found"
    r = by_rule(client, "BCR-7403")
    assert r["VB-5"]["standing"] == "not seen" and "31 Aug 2026 under BCR-7413 is 91 days before today, one over the limit" in r["VB-5"]["sentence"]
    assert "18 Dec 2026, the 14th working day after today" in r["VB-4"]["sentence"]
    assert all(m["standing"] in ("control point", "met", "not seen", "does not apply") for m in r.values())


def test_bcr_7404_the_form_and_the_email_disagree(client):
    assert check(client, "BCR-7404")["proposal_the_rules_give"] == "for the vendor master team lead, the records disagree"
    r = by_rule(client, "BCR-7404")
    assert r["VB-8"]["standing"] == "disagree" and "4471" in r["VB-8"]["sentence"] and "4417" in r["VB-8"]["sentence"]
    assert "ending 4471" in r["-"]["sentence"] and "ending 4417" in r["-"]["sentence"]
    assert r["VB-1"]["standing"] == "signal" and "signed form attached" in r["VB-1"]["sentence"]
    assert r["VB-2"]["standing"] == "met" and r["VB-6"]["standing"] == "not seen"
    assert "21 Dec 2026, the 15th working day after today" in r["VB-4"]["sentence"]


def test_bcr_7405_a_second_account_the_rules_are_silent(client):
    assert check(client, "BCR-7405")["proposal_the_rules_give"] == "for the vendor master team lead, the rules do not cover it"
    r = by_rule(client, "BCR-7405")
    assert r["VB-9"]["standing"] == "rules silent" and r["VB-3"]["standing"] == "signal"
    assert "Meridia against the vendor's country on file, Ostrenia" in r["VB-3"]["sentence"]
    assert r["VB-4"]["sentence"] == "No open invoice to the vendor." and "1187" in r["-"]["sentence"]


def test_only_the_last_four_digits_are_ever_given(client, store):
    full = [a["account_number"] for x in store.data["ap_vendor_bank_details"].values() for a in [x["account_on_file"]]]
    full += [doc["account"]["account_number"] for r in store.data["ap_bank_change_requests"].values() for doc in r["documents"]]
    answers = [get(client, f"/bank-change-requests/{rid}/check") for rid in store.data["ap_bank_change_requests"]]
    answers += [get(client, "/bank-change-requests"), get(client, "/vendors/VEN-501/bank-details")]
    blob = json.dumps(answers)
    assert "account_number" not in blob and not any(n in blob for n in full)
    det = get(client, "/vendors/VEN-505/bank-details")
    assert det["account_on_file"]["account_ending"] == "7741" and det["earlier_accounts"][0]["account_ending"] == "3392"
    assert "VEN-599" in get(client, "/vendors/VEN-599/bank-details", 404)["detail"]


def test_lists_the_plain_requests_and_the_one_not_held(client):
    assert {x["id"] for x in get(client, "/bank-change-requests?state=applied")["items"]} == {
        "BCR-7411", "BCR-7412", "BCR-7413", "BCR-7414"}
    assert [x["id"] for x in get(client, "/bank-change-requests?received_on=28 Nov 2026")["items"]] == ["BCR-7401", "BCR-7404"]
    assert get(client, "/bank-change-requests?vendor_id=VEN-505")["count"] == 2
    assert "BCR-7499" in get(client, "/bank-change-requests/BCR-7499/check", 404)["detail"]
    assert get(client, "/bank-change-requests/BCR-7401")["drafts_on_file"] == {"bank_change_checks": 0}


def test_a_check_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["ap_bank_change_requests"]["BCR-7403"])
    on_file = copy.deepcopy(store.data["ap_vendor_bank_details"]["VBD-509"])
    body = {"rows": [{"signal": "The change asked", "what_the_records_show": "ending 3018 to ending 6620",
                      "mark": "Control point"}], "proposal": "for the vendor master team lead, no signal found"}
    assert post(client, "/bank-change-requests/BCR-7403/checks", body)["draft"]["version"] == 1
    assert post(client, "/bank-change-requests/BCR-7403/checks", body)["draft"]["version"] == 2
    assert {k: v for k, v in store.data["ap_bank_change_requests"]["BCR-7403"].items() if k != "check_drafts"} == before
    assert store.data["ap_vendor_bank_details"]["VBD-509"] == on_file
    assert get(client, "/bank-change-requests/BCR-7403")["drafts_on_file"] == {"bank_change_checks": 2}
    assert get(client, "/bank-change-requests/BCR-7403/checks")["count"] == 2
    post(client, "/bank-change-requests/BCR-7403/checks", {**body, "proposal": "apply the new account"}, 422)
    post(client, "/bank-change-requests/BCR-7403/checks", {**body, "rows": [{**body["rows"][0], "mark": "fraud"}]}, 422)


def test_bcr_7402_the_payment_after_the_5th_working_day_does_not_fire_on_any_date():
    for day in ("2026-12-25", "2027-03-05", "2027-06-18", "2028-12-29"):
        with TestClient(create_app(make_env(COMPANY_TODAY=day))) as other:
            r = by_rule(other, "BCR-7402")["VB-4"]
            assert r["standing"] == "not seen" and "the 6th working day after today" in r["sentence"], day


def test_a_payment_due_on_a_weekend_after_the_5th_working_day_is_not_called_5_working_days():
    app = create_app(make_env(COMPANY_TODAY="2026-12-04"))
    app.state.ctx.store.data["ap_invoices"]["INV-7325"]["due_date"] = "2026-12-12"  # a Saturday; the 5th is 11 Dec 2026
    with TestClient(app) as other:
        r = by_rule(other, "BCR-7402")["VB-4"]
    assert r["standing"] == "not seen" and "due 12 Dec 2026, after the 5th working day after today" in r["sentence"]
    assert "5 working days" not in r["sentence"]


def test_a_vendor_with_no_account_on_file(client, store):
    assert {x["vendor_id"] for x in store.data["ap_vendor_bank_details"].values()} == {f"VEN-{n}" for n in range(501, 541)}
    assert "VEN-569" in get(client, "/vendors/VEN-569/bank-details", 404)["detail"]
    page = (Path(__file__).resolve().parent.parent / "scenarios" / "payables-bank.md").read_text(encoding="utf-8")
    assert "Vendors VEN-501 to VEN-540 each have an account on file" in page and "Every vendor has an account" not in page
