"""The two changes of the stores and tills systems: an area manager signs the report of a visit, and an auditor closes a till
row. What holds for every change, such as odd input, is in test_changes.py."""
from datetime import date

import pytest

from change_checks import EVERY_DAY, HALF, SOME_DAYS, accepted, refused, send, set_day, state
from conftest import H
from retailer.seed_base import period_of
from retailer.seed_tills import breaks, why_within

MANAGERS = {"SV-2610-01": "Isaura Vennick-Dray", "SV-2610-02": "Brannock Teague-Lowell", "SV-2610-03": "Odalys Fenwright-Mourne",
            "SV-2610-04": "Brannock Teague-Lowell", "SV-2610-05": "Isaura Vennick-Dray", "SV-2610-06": "Odalys Fenwright-Mourne"}
TODAY = "2026-11-24"
# month ends and starts, the turn of a year, 29 February 2028, weekend days, and the first days of April
DAYS = [d for d in SOME_DAYS if d.day in (1, 29, 31)] + [date(2027, 4, 1), date(2027, 4, 4), date(2028, 4, 1), date(2028, 4, 2)]


def read(client, path, **params):
    r = client.get(path, params=params, headers=H)
    assert r.status_code == 200, r.text[:300]
    return r.json()


def save(client, path, body):
    r = send(client, path, body)
    assert r.status_code == 200, r.text[:300]
    return r.json()["draft"]


# ---------------------------------------------------------------- the report of a visit
def report_of(store, visit_id) -> dict:
    """The right report of a visit: every finding with its standard, and the vague sentences apart."""
    answer = store.data["visit_answers"][visit_id]
    return {"findings": [{"standard": x["standard"], "source": "checklist", "checklist_item": x["item_no"],
                          "what_was_found": "As the checklist says."} for x in answer["from_checklist"]]
            + [{"standard": x["standard"], "source": "notes", "what_was_found": x["what"]} for x in answer["from_notes"]],
            "to_clarify": answer["to_clarify"]}


def signature(report, by, due=TODAY, **more) -> dict:
    return {"draft_version": 1, "signed_by": by, **more,
            "actions": [{"standard": f["standard"], "what": f"Put {f['standard']} right.", "owner_role": "site manager",
                         "due_date": due} for f in report["findings"]]}


def saved(client, store, visit_id):
    report = report_of(store, visit_id)
    save(client, f"/stores/visits/{visit_id}/report", report)
    return report, f"/stores/visits/{visit_id}/report/sign"


@pytest.mark.parametrize("visit_id", MANAGERS)
def test_each_visit_is_signed_by_the_manager_who_made_it_with_an_action_for_each_finding(client, store, visit_id):
    visit = read(client, f"/stores/visits/{visit_id}")
    assert (visit["actions"], visit["signed_by"], visit["signed_on"], visit["signed_at"], visit["signed_version"],
            visit["sign_note"]) == ([], "", "", "", None, "")
    report, path = saved(client, store, visit_id)
    body = signature(report, MANAGERS[visit_id], note="Agreed with the site.")
    answer = accepted(client, path, body)
    assert answer["status"] == "signed" and answer["visit_id"] == visit_id and answer["to_clarify"] == report["to_clarify"]
    after = read(client, f"/stores/visits/{visit_id}")
    for place in (answer, after):
        assert place["signed_by"] == MANAGERS[visit_id] and place["signed_on"] == TODAY and place["signed_at"]
        assert place["signed_version"] == 1 and place["sign_note"] == "Agreed with the site." and place["actions"] == body["actions"]
    # the scores, the notes and the report stay
    kept = ("checklist", "score", "notes", "area_manager", "date")
    assert {k: after[k] for k in kept} == {k: visit[k] for k in kept} and len(after["reports"]) == 1
    rows = {v["visit_id"]: v["signed_on"] for v in read(client, "/stores/visits")["items"]}
    assert rows == {v: TODAY if v == visit_id else "" for v in MANAGERS}
    refused(client, store, path, body, "already signed", MANAGERS[visit_id], TODAY)


def test_the_planted_visits_have_the_findings_the_cases_rest_on(store):
    count = {v: len(report_of(store, v)["findings"]) for v in MANAGERS}
    assert count == {"SV-2610-01": 4, "SV-2610-02": 3, "SV-2610-03": 0, "SV-2610-04": 3, "SV-2610-05": 3, "SV-2610-06": 2}


def test_only_the_area_manager_on_the_visit_signs(client, store):
    report, path = saved(client, store, "SV-2610-01")
    for other in ("Brannock Teague-Lowell", "Odalys Fenwright-Mourne", "Isaura", "I. Vennick-Dray", "Isaura Vennick Dray"):
        refused(client, store, path, signature(report, other), "made by Isaura Vennick-Dray", other)
    for blank in ("", " ", "\t", "\u00a0", "\u3164"):
        refused(client, store, path, signature(report, blank), "signed_by", status=422)
    # capital letters and spaces do not make another person, and the record keeps the name of the visit
    answer = accepted(client, path, signature(report, "  isaura\u00a0 VENNICK-DRAY "))
    assert answer["signed_by"] == "Isaura Vennick-Dray"


def test_a_signature_needs_the_latest_report(client, store):
    path = "/stores/visits/SV-2610-01/report/sign"
    report = report_of(store, "SV-2610-01")
    body = signature(report, MANAGERS["SV-2610-01"])
    refused(client, store, path, body, "No report is saved for visit SV-2610-01", "save_visit_report")
    save(client, "/stores/visits/SV-2610-01/report", report)
    save(client, "/stores/visits/SV-2610-01/report", {**report, "summary": "Second version."})
    refused(client, store, path, body, "Version 1 is not the latest report", "the latest is version 2")
    refused(client, store, path, {**body, "draft_version": 3}, "Version 3 is not the latest report")
    assert accepted(client, path, {**body, "draft_version": 2})["signed_version"] == 2
    # a report saved later does not change what was signed, and is not signed in its turn
    save(client, "/stores/visits/SV-2610-01/report", {"findings": []})
    assert read(client, "/stores/visits/SV-2610-01")["signed_version"] == 2
    refused(client, store, path, {**body, "draft_version": 3}, "already signed")


def test_every_finding_needs_an_action_and_every_action_a_finding(client, store):
    report, path = saved(client, store, "SV-2610-05")
    body = signature(report, MANAGERS["SV-2610-05"])
    assert [a["standard"] for a in body["actions"]] == ["BS-2.2", "BS-8.1", "BS-7.3"]
    refused(client, store, path, {**body, "actions": body["actions"][:2]}, "No action is given for the finding on BS-7.3", status=422)
    refused(client, store, path, {**body, "actions": []}, "BS-2.2, BS-8.1, BS-7.3", status=422)
    refused(client, store, path, {k: v for k, v in body.items() if k != "actions"}, "No action is given", status=422)
    extra = {**body["actions"][0], "standard": "BS-3.1"}
    refused(client, store, path, {**body, "actions": body["actions"] + [extra]}, "Action 4", "BS-3.1", status=422)
    second = {**body["actions"][0], "what": "Order two name badges."}
    assert len(accepted(client, path, {**body, "actions": body["actions"] + [second]})["actions"]) == 4


def test_a_visit_with_no_finding_takes_no_action(client, store):
    report, path = saved(client, store, "SV-2610-03")
    body = signature(report, MANAGERS["SV-2610-03"])
    action = {"standard": "BS-1.1", "what": "Clean the sign.", "owner_role": "restaurant manager", "due_date": TODAY}
    refused(client, store, path, {**body, "actions": [action]}, "BS-1.1", "It has no finding", status=422)
    assert accepted(client, path, body)["actions"] == []


def test_a_report_that_leaves_out_a_checklist_finding_is_not_signed(client, store):
    report = report_of(store, "SV-2610-01")
    for left, said in ((report["findings"][1:], "item 3 (BS-2.1, scored 1)"), ([], "item 6 (BS-3.2, scored 0)")):
        part = {**report, "findings": left}
        version = save(client, "/stores/visits/SV-2610-01/report", part)["version"]
        refused(client, store, "/stores/visits/SV-2610-01/report/sign",
                {**signature(part, MANAGERS["SV-2610-01"]), "draft_version": version}, said, "Brand Standards, version 2.0")


def test_an_action_is_due_on_the_retailer_date_or_later(client, store):
    report, path = saved(client, store, "SV-2610-06")
    for due, says in (("2026-11-23", "before the retailer date, 2026-11-24"), ("2026-02-30", "is not a date"), ("", "is not a date"),
                      ("tomorrow", "is not a date"), ("2026-12-01T09:00:00Z", "is not a date"), ("20261201", "is not a date")):
        refused(client, store, path, signature(report, MANAGERS["SV-2610-06"], due), "Action 1: due_date", says, status=422)
    accepted(client, path, signature(report, MANAGERS["SV-2610-06"], TODAY))


def test_odd_actions_are_refused(client, store):
    report, path = saved(client, store, "SV-2610-06")
    body = signature(report, MANAGERS["SV-2610-06"])
    good = body["actions"][0]
    for odd in ("text", 7, None, {}, [None], ["text"], [{}], [{**good, "name": "x"}]):
        refused(client, store, path, {**body, "actions": odd}, status=422)
    for field in good:
        for odd in (None, 7, [], HALF, "") + (("\u00a0",) if field != "standard" else ()):
            refused(client, store, path, {**body, "actions": [{**good, field: odd}, body["actions"][1]]}, status=422)


def test_a_visit_that_arrives_is_signed_the_same_way(client, store):
    kinds = [client.post("/admin/simulate/site-visit", headers=H).json()["item_id"] for _ in range(4)]
    for visit_id in kinds:
        report, path = saved(client, store, visit_id)
        accepted(client, path, signature(report, read(client, f"/stores/visits/{visit_id}")["area_manager"]))


# ---------------------------------------------------------------- the review of a till row
REVIEW = {"outcome": "explained", "draft_version": 1, "what_was_found": "The approval is on the paper slip of the day.",
          "reviewed_by": "P. Auditor"}


def audit(client, store, period="2026-10", site_id="", leave_out=()) -> dict:
    """The right audit of a month: every row outside a rule, with its rules."""
    rows = [{"row_id": k, "rules": breaks(x)} for k, x in store.data["till_rows"].items()
            if breaks(x) and k not in leave_out and site_id in ("", x["site_id"])]
    return save(client, f"/tills/audits/{period}", {"rows": rows, "site_id": site_id})


def path_of(row_id):
    return f"/tills/entries/{row_id}/review"


def row_of(client, row_id):
    return next(x for x in read(client, "/tills/entries", limit=500)["items"] if x["row_id"] == row_id)


def test_a_row_outside_one_rule_is_closed_once_and_the_till_record_stays(client, store):
    audit(client, store)
    before = row_of(client, "TR-2610-0016")
    assert before["review"] is None and before["amount"] == 84.50 and before["approver_id"] == ""
    answer = accepted(client, path_of("TR-2610-0016"), {**REVIEW, "note": "Seen with the slip."})
    review = answer["row"]["review"]
    assert answer["status"] == "reviewed" and review.pop("reviewed_at")
    assert review == {"reviewed_by": "P. Auditor", "reviewed_on": TODAY, "outcome": "explained", "audit_version": 1,
                      "rules": ["TC-1"], "entries_asked_for": ["the approver's id"], "missing_entry": "",
                      "what_was_found": REVIEW["what_was_found"], "note": "Seen with the slip."}
    after = row_of(client, "TR-2610-0016")
    assert after["review"]["reviewed_by"] == "P. Auditor" and {**after, "review": None} == before
    assert sum(1 for x in read(client, "/tills/entries", limit=500)["items"] if x["review"]) == 1
    for again in (REVIEW, {**REVIEW, "outcome": "passed_to_loss_prevention", "reviewed_by": "Q. Auditor"}):
        refused(client, store, path_of("TR-2610-0016"), again, "already reviewed, by P. Auditor on 2026-11-24")
    # the row is still outside its rule, so an audit still lists it, and a later audit opens nothing again
    audit(client, store)
    refused(client, store, path_of("TR-2610-0016"), {**REVIEW, "draft_version": 2}, "already reviewed")


def test_a_row_outside_two_rules_keeps_both(client, store):
    audit(client, store)
    body = {**REVIEW, "outcome": "record_completed", "missing_entry": "Approver M-717 and receipt RC-106-44102"}
    review = accepted(client, path_of("TR-2610-0064"), body)["row"]["review"]
    assert review["rules"] == ["TC-1", "TC-2"] and review["missing_entry"] == body["missing_entry"]
    assert review["entries_asked_for"] == ["the approver's id", "the original receipt number"]


def test_a_row_within_the_rules_is_refused_with_its_figure(client, store):
    audit(client, store)
    refused(client, store, path_of("TR-2610-0019"), REVIEW, "within every rule of Till Controls, version 1.3",
            "refund of 50.00 with its receipt number and no approver", "TC-1", "above 50.00")
    refused(client, store, path_of("TR-2610-0002"), REVIEW, "discount of 20 percent with no reason code", "TC-3", "above 20 percent")
    # and so is every other row within them, listed in the audit or not
    said = set()
    for row_id, row in store.data["till_rows"].items():
        if not breaks(row):
            said.add(refused(client, store, path_of(row_id), REVIEW, why_within(row)).split(": ", 1)[1][:24])
    assert len(said) >= 4
    save(client, "/tills/audits/2026-10", {"rows": [{"row_id": "TR-2610-0019", "rules": ["TC-1"]}]})
    refused(client, store, path_of("TR-2610-0019"), {**REVIEW, "draft_version": 2}, "within every rule")


def test_a_review_rests_on_the_latest_audit_that_lists_the_row(client, store):
    path = path_of("TR-2610-0020")  # at S-101
    refused(client, store, path, REVIEW, "No audit is saved for S-101 in 2026-10", "save_till_audit")
    audit(client, store, leave_out=("TR-2610-0020",))
    refused(client, store, path, REVIEW, "Version 1 of the audit for 2026-10 does not list row TR-2610-0020", "TC-1")
    audit(client, store)
    refused(client, store, path, REVIEW, "Version 1 is not the latest audit", "the latest is version 2")
    refused(client, store, path, {**REVIEW, "draft_version": 3}, "Version 3 is not the latest audit")
    # an audit of another site only says nothing on this row, and does not stand in for the audit of every site
    audit(client, store, site_id="S-106")
    refused(client, store, path, {**REVIEW, "draft_version": 3}, "the latest is version 2")
    refused(client, store, path_of("TR-2610-0016"), {**REVIEW, "draft_version": 2}, "the latest is version 3")
    accepted(client, path, {**REVIEW, "draft_version": 2})
    accepted(client, path_of("TR-2610-0016"), {**REVIEW, "draft_version": 3})


def test_the_missing_entry_goes_with_record_completed_only(client, store):
    audit(client, store)
    path = path_of("TR-2610-0016")
    for blank in ("", " ", "\u00a0", "\u3164", "-"):
        refused(client, store, path, {**REVIEW, "outcome": "record_completed", "missing_entry": blank},
                "record_completed needs missing_entry", "the approver's id that TC-1 asks for", status=422)
    for outcome in ("explained", "passed_to_loss_prevention"):
        refused(client, store, path, {**REVIEW, "outcome": outcome, "missing_entry": "M-717"}, outcome, status=422)
    for odd in ("closed", "", None, 1):
        refused(client, store, path, {**REVIEW, "outcome": odd}, "outcome", status=422)
    accepted(client, path, {**REVIEW, "missing_entry": " "})
    assert row_of(client, "TR-2610-0016")["review"]["missing_entry"] == ""


def test_all_28_rows_can_be_closed_and_the_tills_reset_opens_them_again(client, store):
    audit(client, store)
    for row_id in store.data["till_planted"]:
        accepted(client, path_of(row_id), {**REVIEW, "outcome": "passed_to_loss_prevention"})
    assert sum(1 for x in store.data["till_rows"].values() if x["review"]) == 28
    assert client.post("/admin/reset/tills", headers=H).status_code == 200
    assert not any(x["review"] for x in store.data["till_rows"].values()) and store.data["till_audits"] == {}


# ---------------------------------------------------------------- texts that no answer can carry
def test_a_text_with_half_a_character_is_refused_by_the_drafts_of_these_systems(client, store):
    report = report_of(store, "SV-2610-06")
    for path, body in (("/stores/visits/SV-2610-06/report", {**report, "summary": HALF}),
                       ("/stores/visits/SV-2610-06/report", {**report, "to_clarify": [HALF]}),
                       ("/stores/incident-accounts/IA-2611-01/submit", {"submitted_by": "M. Manager", "note": HALF}),
                       ("/tills/audits/2026-10", {"summary": HALF}), ("/tills/audits/2026-10", {"site_id": HALF}),
                       ("/tills/audits/2026-10", {"rows": [{"row_id": "TR-2610-0016", "rules": ["TC-1"], "note": HALF}]})):
        refused(client, store, path, body, status=422)


# ---------------------------------------------------------------- other dates
def test_the_planted_cases_hold_on_other_dates(client, store):
    assert len(DAYS) >= 12 and date(2028, 2, 29) in DAYS and any(d.weekday() > 4 for d in DAYS)
    for day in DAYS:
        set_day(store, day)
        today = day.isoformat()
        clean = state(store)
        visits = list(store.data["site_visits"])
        report, path = saved(client, store, visits[0])
        body = signature(report, "Isaura Vennick-Dray", today)
        refused(client, store, path, {**body, "signed_by": "Brannock Teague-Lowell"}, "Isaura Vennick-Dray")
        assert accepted(client, path, body)["signed_on"] == today
        report, path = saved(client, store, visits[2])
        assert accepted(client, path, signature(report, "Odalys Fenwright-Mourne"))["actions"] == []
        report, path = saved(client, store, visits[4])
        body = signature(report, "Isaura Vennick-Dray", today)
        refused(client, store, path, {**body, "actions": body["actions"][:2]}, "BS-7.3", status=422)

        rows = store.data["till_rows"]
        audit(client, store, period_of(day))
        for amount, rules in ((84.50, ["TC-1"]), (76.00, ["TC-1", "TC-2"])):
            row_id = next(k for k, x in rows.items() if (x["kind"], x["site_id"], x["amount"]) == ("refund", "S-106", amount)
                          and breaks(x) == rules)
            assert accepted(client, path_of(row_id), REVIEW)["row"]["review"]["rules"] == rules
        for figure, says in ((("refund", 50.00), "refund of 50.00"), (("discount", 20.0), "discount of 20 percent")):
            row_id = next(k for k, x in rows.items() if not breaks(x) and not x["approver_id"] and not x["reason_code"]
                          and (x["kind"], x["amount"] if x["kind"] == "refund" else x["discount_percent"]) == figure)
            refused(client, store, path_of(row_id), REVIEW, says)
        set_day(store, day)
        assert state(store) == clean


def test_every_month_holds_the_till_rows_and_the_visits_the_cases_need():
    from retailer.seed_tills import build_tills
    from retailer.seed_visits import build_visits
    for day in {(d.year, d.month): d for d in EVERY_DAY}.values():
        rows = build_tills(day)["till_rows"].values()
        within = [x for x in rows if not breaks(x)]
        assert sum(1 for x in rows if breaks(x)) == 28 and all(x["review"] is None for x in rows), day
        assert any(x["kind"] == "refund" and x["amount"] == 50 and not x["approver_id"] for x in within), day
        assert any(x["kind"] == "discount" and x["discount_percent"] == 20 and not x["reason_code"] for x in within), day
        visits = list(build_visits(day)["site_visits"].values())
        assert [v["area_manager"] for v in visits] == list(MANAGERS.values()) and not any(v["signed_by"] for v in visits), day
