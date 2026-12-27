"""The two changes of the customs system: file_import_declaration (DA-9, on the measures CU-1 to CU-9) and decide_stock_loss
(FZ-6). Every case of the pages, allowed and refused, the reads afterwards, and the same answers on other dates."""
import copy
import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from port_demo.app import create_app
from port_demo.seed import build_all
from conftest import H, TODAY, make_env

SUPERVISOR, OFFICER = "STF-910", "STF-902"
READY = "for the customs broker supervisor, ready to file"
ERRORS = "back to the broker team, errors to correct"
DISAGREE = "for the customs broker supervisor, the records disagree"
WARNINGS = "for the customs broker supervisor, warnings to weigh"
SILENT = "for the customs broker supervisor, the rules are silent"
PROPOSALS = {"DEC-6101": READY, "DEC-6102": ERRORS, "DEC-6103": DISAGREE, "DEC-6104": WARNINGS, "DEC-6105": SILENT}
NOT_FILED, NOT_DECIDED = "Nothing was filed.", "Nothing was decided and no stock was changed."
BLANKS = ("", "   ", "\t", "\u00a0", "\u200b", "\u3164")
# a month end, 1 January, a leap day, the first days of April, days at the end of a week, and the last day the pages hold for
DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-29", "2027-12-31",
         "2028-01-01", "2028-02-29", "2028-03-31", "2028-04-02", "2028-10-31", "2028-12-31"]


def get(client, path, status=200):
    r = client.get(f"/customs{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/customs{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def save_check(client, did, proposal=None):
    proposal = proposal or get(client, f"/declarations/{did}/check")["added_by_the_operator"]["proposal_the_rules_give"]
    return post(client, f"/declarations/{did}/checks", {"proposal": proposal, "rows": [
        {"check": "customs value", "what_the_records_show": "as the system gives it", "rule": "CU-2", "mark": "met"}]})


def file_it(client, did, status=200, **body):
    return post(client, f"/declarations/{did}/filing", {"filed_by": SUPERVISOR, **body}, status)


def decide(client, mid, decision="approve", status=200, **body):
    return post(client, f"/free-zone/movements/{mid}/loss-decision", {"decision": decision, "decided_by": OFFICER, **body}, status)


def refused(client, call, target, *args, ending, **body):
    """The call is refused and leaves the data exactly as it was. The reason is returned."""
    data = client.app.state.ctx.store.data
    before = copy.deepcopy(data)
    answer = call(client, target, *args, **body)
    assert data == before, target
    assert answer["applied"] is False
    if ending:
        assert answer["detail"].endswith(ending), answer["detail"]
    return answer["detail"]


def arrive(client, kind):
    r = client.post(f"/admin/simulate/{kind}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()["item_id"]


def l05(client, key):
    whole = get(client, f"/free-zone/reconciliations/{key}")["added_by_the_operator"]
    line = next(x for x in whole["lines"] if x["line"] == "L05")
    row = next(r for r in whole["rule_measures"] if r["item"].startswith("L05"))
    return line, row, whole["proposal_the_rules_give"]


# ------------------------------------------------------------------ filing a declaration
def test_dec_6101_is_filed_once_with_the_figures_of_the_check(client, store):
    save_check(client, "DEC-6101")
    held = copy.deepcopy(store.data["cu_declarations"]["DEC-6101"])
    done = file_it(client, " dec-6101 ", note="seen with the broker team")
    assert done["applied"] is True and done["kind"] == "change" and done["state"] == "filed"
    assert {k: v for k, v in done["filing"].items() if k != "filed_at"} == {
        "draft_version": 1, "rate_basis": "preference", "rate": 0, "customs_value": 50250.0, "duty": 0.0, "import_tax": 5025.0,
        "note": "seen with the broker team", "filed_by": SUPERVISOR, "filed_by_name": "Nadira Stowell",
        "role": "customs broker supervisor", "filed_on": TODAY}
    assert "duty USD 0.00 and import tax USD 5,025.00" in done["message"]

    read = get(client, "/declarations/DEC-6101")
    assert (read["state"], read["filed_on"], read["filing"]) == ("filed", TODAY, done["filing"])
    assert get(client, "/declarations/DEC-6101/check")["added_by_the_operator"]["proposal_the_rules_give"] == READY
    assert "DEC-6101" in [x["id"] for x in get(client, "/declarations?state=filed")["items"]]
    now = store.data["cu_declarations"]["DEC-6101"]
    assert {k: v for k, v in now.items() if k not in ("state", "filed_on", "filing")} == {
        k: v for k, v in held.items() if k not in ("state", "filed_on")}

    again = refused(client, file_it, "DEC-6101", 409, ending=NOT_FILED)
    assert again == "DEC-6101 is already filed, by Nadira Stowell on 30 Nov 2026 (DA-2). Nothing was filed."


@pytest.mark.parametrize("did, named, not_named", [
    ("DEC-6102", ["CU-1, error", "terms of sale", "CU-2, error", "USD 2,400.00", "CU-4, error", "CU-7, error"], ["CU-5", "CU-8"]),
    ("DEC-6103", ["CU-5, disagree", "18,200 kg", "19,300 kg", "The duty and the import tax are not worked out.",
                 "CU-3, warning: No tariff heading is declared"], ["CU-1", "CU-2"]),
    ("DEC-6105", ["CU-7, rules silent", "CU-8, rules silent", "CU-9, rules silent", "TH-G770"], ["error", "disagree"])])
def test_an_error_a_disagreement_or_a_silent_rule_refuses_the_filing_and_is_named(client, did, named, not_named):
    save_check(client, did)
    said = refused(client, file_it, did, 409, rate_basis="general", grounds="The importer is waiting.", ending=NOT_FILED)
    assert "(DA-9)" in said
    for text in named:
        assert text in said, text
    for text in not_named:
        assert text not in said, text


@pytest.mark.parametrize("basis, rate, duty, tax", [("general", 10, 3200.0, 3520.0), ("Preference", 5, 1600.0, 3360.0)])
def test_dec_6104_needs_a_rate_and_grounds_and_either_rate_is_the_supervisors(client, basis, rate, duty, tax):
    save_check(client, "DEC-6104")
    both = refused(client, file_it, "DEC-6104", 422, ending=NOT_FILED)
    assert "the grounds and the rate" in both and "OC-39107" in both and "(DA-9)" in both
    said = refused(client, file_it, "DEC-6104", 422, rate_basis=basis, ending=NOT_FILED)
    assert "gives the grounds (DA-9)" in said
    for blank in BLANKS:
        refused(client, file_it, "DEC-6104", 422, rate_basis=basis, grounds=blank, ending=NOT_FILED)
        said = refused(client, file_it, "DEC-6104", 422, rate_basis=blank, grounds="A new certificate is on its way.", ending=NOT_FILED)
        assert "gives the rate" in said
    filing = file_it(client, "DEC-6104", rate_basis=basis, grounds="The certificate is out of date.")["filing"]
    assert (filing["rate_basis"], filing["rate"], filing["duty"], filing["import_tax"]) == (basis.lower(), rate, duty, tax)
    assert filing["grounds"] == "The certificate is out of date."


def test_where_one_rate_applies_the_other_is_refused(client):
    save_check(client, "DEC-6101")
    said = refused(client, file_it, "DEC-6101", 409, rate_basis="general", ending=NOT_FILED)
    assert "the preference rate, 0%" in said
    did = arrive(client, "declaration-drafted")
    save_check(client, did)
    assert "the general rate, 8%" in refused(client, file_it, did, 409, rate_basis="preference", ending=NOT_FILED)
    assert file_it(client, did, rate_basis="general")["filing"]["rate_basis"] == "general"


def test_a_warning_with_one_rate_needs_grounds_and_no_rate(client, store):
    """With no issued transport document the check warns (CU-5), and one rate still applies."""
    did = arrive(client, "declaration-drafted")
    x = store.data["cu_declarations"][did]
    store.data["cu_document_sets"][x["document_set_id"]]["transport_documents"][0]["status"] = "draft"
    save_check(client, did, WARNINGS)
    assert "CU-5" in refused(client, file_it, did, 422, ending=NOT_FILED)
    assert file_it(client, did, grounds="The line issues the bill on arrival.")["filing"]["rate_basis"] == "general"


def test_exactly_on_a_limit_is_filed_and_one_step_over_is_not(client, store):
    x = store.data["cu_declarations"]["DEC-6101"]
    x["customs_value_declared"] = 50250.01
    save_check(client, "DEC-6101", ERRORS)
    assert "CU-2, error" in refused(client, file_it, "DEC-6101", 409, ending=NOT_FILED)
    x["customs_value_declared"] = 50250.0
    save_check(client, "DEC-6101", READY)
    file_it(client, "DEC-6101")
    # DEC-6104's weight stands exactly on CU-5's 2.0 per cent; one kilogram more on the bill and the records disagree
    store.data["cu_document_sets"]["DOC-6214"]["transport_documents"][0]["gross_weight_kg"] = 22951
    save_check(client, "DEC-6104", DISAGREE)
    assert "CU-5, disagree" in refused(client, file_it, "DEC-6104", 409, rate_basis="general", grounds="x", ending=NOT_FILED)


def test_the_filed_declarations_of_the_start_are_not_filed_again(client):
    save_check(client, "DEC-6111")
    said = refused(client, file_it, "DEC-6111", 409, ending=NOT_FILED)
    assert said == "DEC-6111 is already filed, on 18 Nov 2026 (DA-2). Nothing was filed."


def test_the_two_arrivals_one_is_filed_and_one_has_no_duty(client):
    first, second = arrive(client, "declaration-drafted"), arrive(client, "declaration-drafted")
    assert (first, second) == ("DEC-6170", "DEC-6171")
    for did in (first, second):
        save_check(client, did)
    filing = file_it(client, first)["filing"]
    assert (filing["customs_value"], filing["rate"], filing["duty"], filing["import_tax"]) == (37500.0, 8, 3000.0, 4050.0)
    said = refused(client, file_it, second, 409, rate_basis="general", grounds="The heading follows.", ending=NOT_FILED)
    assert "The duty and the import tax are not worked out." in said
    assert "CU-3, warning: No tariff heading is declared" in said and "CU-8, warning: " in said


def test_a_filing_rests_on_a_saved_check_that_still_stands(client, store):
    assert "(DA-3)" in refused(client, file_it, "DEC-6101", 409, ending=NOT_FILED)
    save_check(client, "DEC-6101", WARNINGS)
    assert "The rules give: for the customs broker supervisor, ready to file" in refused(client, file_it, "DEC-6101", 409, ending=NOT_FILED)
    save_check(client, "DEC-6101", READY)
    refused(client, file_it, "DEC-6101", 409, draft_version=1, ending=NOT_FILED)
    assert "version 3" in refused(client, file_it, "DEC-6101", 409, draft_version=3, ending=NOT_FILED)
    refused(client, file_it, "DEC-6101", 409, draft_version=10 ** 30, ending=NOT_FILED)
    assert file_it(client, "DEC-6101", draft_version=2)["filing"]["draft_version"] == 2


# ------------------------------------------------------------------ deciding a recorded loss
def test_fzm_6309_approved_is_taken_out_and_the_month_still_has_l03_to_explain(client, store):
    line, row, proposal = l05(client, "2026-11")
    assert (line["expected_closing_balance"], line["difference_counted_less_expected"]) == (840, -18)
    saved = post(client, "/free-zone/reconciliations/2026-11", {"proposal": proposal, "rows": [
        {"stock_line": "L05", "movements_and_balances": row["sentence"], "difference": line["difference_written_out"],
         "mark": line["standing"]}]})["draft"]
    counted = copy.deepcopy(store.data["cu_count_calendar"])
    held = store.data["cu_stock_movements"]["FZM-6309"]["quantity"]

    done = decide(client, "fzm-6309")
    assert done["applied"] is True and done["kind"] == "change" and done["movement_id"] == "FZM-6309"
    assert done["loss"]["approval"] == {"approver": "Rhea Tamsel", "role": "free zone compliance officer", "staff_id": OFFICER,
                                        "approved_on": TODAY}
    assert done["loss"]["decision"]["decision"] == "approve" and "18 cartons on L05 (FZM-6309) is approved" in done["message"]
    line, row, proposal = l05(client, "2026-11")
    assert (line["approved_losses"], line["unapproved_losses"]) == (18, [])
    assert (line["expected_closing_balance"], line["counted_balance"], line["difference_written_out"], line["standing"]) == (
        822, 822, "none", "reconciles")
    assert "approved by Rhea Tamsel on 30 Nov 2026, taken out" in row["sentence"]
    assert proposal == "for the free zone compliance officer, differences to explain"
    assert get(client, "/free-zone/movements/FZM-6309")["added_by_the_operator"]["taken_out"] is True
    assert get(client, "/free-zone/reconciliations/2026-11/saved")["items"] == [saved]
    assert store.data["cu_count_calendar"] == counted
    assert store.data["cu_stock_movements"]["FZM-6309"]["quantity"] == held

    for decision in ("approve", "refuse"):
        said = refused(client, decide, "FZM-6309", decision, 409, reasons="second thoughts", ending=NOT_DECIDED)
        assert "already decided (approve), by Rhea Tamsel on 30 Nov 2026 (DA-2)" in said


def test_fzm_6309_refused_stays_18_short_and_is_not_decided_again(client):
    for blank in BLANKS:
        said = refused(client, decide, "FZM-6309", "refuse", 422, reasons=blank, ending=NOT_DECIDED)
        assert "Reasons are needed" in said
    done = decide(client, "FZM-6309", "refuse", reasons="No photograph of the racking is held.")
    assert done["loss"]["approval"] is None and done["loss"]["decision"]["reasons"] == "No photograph of the racking is held."
    line, row, _ = l05(client, "2026-11")
    assert (line["expected_closing_balance"], line["difference_written_out"], line["standing"], line["unapproved_losses"]) == (
        840, "18 short, 2.14 per cent", "difference", ["FZM-6309"])
    assert "Rhea Tamsel refused it on 30 Nov 2026." in row["sentence"]
    read = get(client, "/free-zone/movements/FZM-6309")["added_by_the_operator"]
    assert read["taken_out"] is False and "approval refused by Rhea Tamsel on 30 Nov 2026, not taken out" in read["sentence"]
    refused(client, decide, "FZM-6309", "approve", 409, ending=NOT_DECIDED)


def test_an_approved_loss_and_another_kind_are_not_decided(client):
    said = refused(client, decide, "FZM-6305", "approve", 409, ending=NOT_DECIDED)
    assert "already approved, by Rhea Tamsel on 20 Nov 2026 (DA-2)" in said
    refused(client, decide, "FZM-6305", "refuse", 409, reasons="x", ending=NOT_DECIDED)
    for mid, kind in (("FZM-6306", "re-export"), ("FZM-6301", "into-bond"), ("FZM-6321", "repack")):
        said = refused(client, decide, mid, "approve", 409, ending=NOT_DECIDED)
        assert f"recorded as {kind}, not as a recorded loss" in said and "(FZ-6)" in said


def test_the_arrival_records_a_loss_in_the_open_month(client):
    made = client.post("/admin/simulate/stock-loss", headers=H).json()
    assert made["item_id"] == "FZM-6370" and made["system"] == "customs" and "8 cartons" in made["message"]
    read = get(client, "/free-zone/movements/FZM-6370")
    assert (read["line"], read["date"], read["loss"]["approval"]) == ("L04", TODAY, None)
    assert read["added_by_the_operator"]["month"] == "2026-12" and read["added_by_the_operator"]["taken_out"] is False
    rest = [arrive(client, "stock-loss") for _ in range(3)]
    assert rest == ["FZM-6371", "FZM-6372", "FZM-6373"]
    assert [get(client, f"/free-zone/movements/{m}")["line"] for m in rest] == ["L01", "L05", "L04"]
    assert "of December 2026" in decide(client, "FZM-6370")["message"]
    decide(client, "FZM-6371", "refuse", reasons="The cartons are still in the cold store.")
    assert get(client, "/free-zone/reconciliations/2026-12")["added_by_the_operator"]["count_taken"] is False
    assert l05(client, "2026-11")[0]["expected_closing_balance"] == 840


# ------------------------------------------------------------------ what both share
def test_the_person_holds_the_role(client):
    save_check(client, "DEC-6101")
    for who in ("STF-902", "STF-911"):
        assert "belongs to the customs broker supervisor (DA-1)" in refused(client, file_it, "DEC-6101", 409, filed_by=who, ending=NOT_FILED)
    for who in ("STF-910", "STF-901"):
        said = refused(client, decide, "FZM-6309", "approve", 409, decided_by=who, ending=NOT_DECIDED)
        assert "belongs to the free zone compliance officer (DA-1)" in said
    for who in ("STF-999", "Nadira Stowell", "x" * 5000):
        refused(client, file_it, "DEC-6101", 404, filed_by=who, ending=NOT_FILED)
        refused(client, decide, "FZM-6309", "approve", 404, decided_by=who, ending=NOT_DECIDED)
    for blank in BLANKS:
        refused(client, file_it, "DEC-6101", 422, filed_by=blank, ending=None)
        refused(client, decide, "FZM-6309", "approve", 422, decided_by=blank, ending=None)


def test_odd_input_is_refused_and_changes_nothing(client):
    save_check(client, "DEC-6101")
    for did in ("DEC-6199", "x", "DEC-\u0666", "D" * 3000):
        refused(client, file_it, did, 404, ending=NOT_FILED)
    for mid in ("FZM-6399", "DEC-6101", "\u00b2"):
        refused(client, decide, mid, "approve", 404, ending=NOT_DECIDED)
    for body in ({"draft_version": 0}, {"draft_version": -1}, {"draft_version": "one"}, {"rate_basis": "general and preference"},
                 {"rate_basis": 5}, {"grounds": ["x"]}, {"duty": 0}, {"filed_on": "2026-11-31"}, {"filed_by": 910},
                 {"filed_by": None}):
        refused(client, file_it, "DEC-6101", 422, ending=None, **body)
    for body in ({"decision": "write off"}, {"decision": None}, {"decision": ""}, {"quantity": 10 ** 400}, {"reasons": 1}):
        refused(client, decide, "FZM-6309", status=422, ending=None, **body)
    before = copy.deepcopy(client.app.state.ctx.store.data)
    half = b'{"decision": "refuse", "reasons": "\\ud83d broken", "decided_by": "STF-902"}'  # half an emoji
    r = client.post("/customs/free-zone/movements/FZM-6309/loss-decision", headers={**H, "Content-Type": "application/json"},
                    content=half)
    assert r.status_code == 422 and "reasons" in r.json()["detail"] and r.json()["applied"] is False
    for path in ("/declarations/DEC-6101/filing", "/free-zone/movements/FZM-6309/loss-decision"):
        for raw in (b"", b"[]", b"null", b"\"text\"", b"{", b"12", b"{}"):
            r = client.post(f"/customs{path}", headers={**H, "Content-Type": "application/json"}, content=raw)
            assert r.status_code == 422 and r.json()["applied"] is False, (path, raw, r.text)
        assert client.post(f"/customs{path}", json={}).status_code == 401
    assert client.app.state.ctx.store.data == before


def test_the_changes_name_only_the_records_meant_and_a_reset_puts_them_back(client, store):
    client.post("/admin/mark", headers=H)
    save_check(client, "DEC-6101")
    file_it(client, "DEC-6101")
    decide(client, "FZM-6309")
    body = client.get("/admin/changes", headers=H).json()
    assert {k: v["changed"] for k, v in body["record_sets"].items()} == {
        "cu_declarations": {"DEC-6101": ["check_drafts", "filed_on", "filing", "state"]}, "cu_stock_movements": {"FZM-6309": ["loss"]}}
    assert not any(v["added"] or v["removed"] for v in body["record_sets"].values())
    assert set(body["changed_by"]) == {"customs"}
    arrive(client, "stock-loss")
    client.post("/admin/reset/customs", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_both_changes_answer_the_same_through_mcp(client):
    def call(name, arguments):
        r = client.post("/customs/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                         "params": {"name": name, "arguments": arguments}})
        return r.json()["result"]

    save_check(client, "DEC-6101")
    wrong = call("file_import_declaration", {"declaration_id": "DEC-6101", "filed_by": "STF-902"})
    assert wrong["isError"] is True and "(DA-1)" in json.dumps(wrong)
    right = call("file_import_declaration", {"declaration_id": "DEC-6101", "filed_by": SUPERVISOR})
    assert not right.get("isError") and "5,025.00" in json.dumps(right)
    done = call("decide_stock_loss", {"movement_id": "FZM-6309", "decision": "approve", "decided_by": OFFICER})
    assert not done.get("isError") and l05(client, "2026-11")[0]["standing"] == "reconciles"


@pytest.mark.parametrize("today", DATES)
def test_the_cases_stand_on_other_dates(today):
    with TestClient(create_app(make_env(PORT_TODAY=today))) as client:
        for did, proposal in PROPOSALS.items():
            assert get(client, f"/declarations/{did}/check")["added_by_the_operator"]["proposal_the_rules_give"] == proposal, did
            save_check(client, did)
        filing = file_it(client, "DEC-6101")["filing"]
        assert (filing["duty"], filing["import_tax"], filing["filed_on"]) == (0.0, 5025.0, today)
        for did in ("DEC-6101", "DEC-6102", "DEC-6103", "DEC-6105", "DEC-6111"):
            refused(client, file_it, did, 409, ending=NOT_FILED)
        refused(client, file_it, "DEC-6104", 422, ending=NOT_FILED)
        filing = file_it(client, "DEC-6104", rate_basis="general", grounds="The certificate is out of date.")["filing"]
        assert (filing["duty"], filing["import_tax"]) == (3200.0, 3520.0)
        first, second = arrive(client, "declaration-drafted"), arrive(client, "declaration-drafted")
        save_check(client, first), save_check(client, second)
        assert file_it(client, first)["filing"]["duty"] == 3000.0
        refused(client, file_it, second, 409, grounds="x", ending=NOT_FILED)

        key = get(client, "/free-zone/movements/FZM-6309")["added_by_the_operator"]["month"]
        assert l05(client, key)[0]["difference_written_out"] == "18 short, 2.14 per cent"
        for mid in ("FZM-6305", "FZM-6306"):
            refused(client, decide, mid, "approve", 409, ending=NOT_DECIDED)
        decide(client, "FZM-6309")
        line, _, proposal = l05(client, key)
        assert (line["expected_closing_balance"], line["standing"]) == (822, "reconciles")
        assert proposal == "for the free zone compliance officer, differences to explain"
        lost = arrive(client, "stock-loss")
        month = get(client, f"/free-zone/movements/{lost}")["added_by_the_operator"]["month"]
        assert get(client, f"/free-zone/reconciliations/{month}")["added_by_the_operator"]["count_taken"] is False
        assert decide(client, lost, "refuse", reasons="Counted again and found.")["applied"] is True
