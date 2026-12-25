"""The decisions of the hydrocarbons system: a cargo nomination, a joint interest billing, a well test and a month's
production return, each made in the name of a member of the shore staff, and what each changes in the other reads."""
import copy
from datetime import date

import pytest

from conftest import H
from decision_tools import BLANKS, changed_sets, company, data_of, refused, save_as_the_rules_give

# Month ends, first days of a year and of April, weekend days, the 15th (the due day of a return) and the day after it.
DAYS = ("2026-11-30", "2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-07-15",
        "2027-07-16", "2027-10-31", "2028-01-01", "2028-02-29", "2028-04-01", "2028-04-02", "2028-12-31")
SYS = "/hydrocarbons"
CHECKED = {"NOM": ("nominations", "check"), "JIB": ("billings", "check"), "WTR": ("well-tests", "validation")}
BY = {"NOM": "PER-3103", "JIB": "PER-3102", "WTR": "PER-3105"}


def case_path(ident):
    if ident[:3] in CHECKED:
        folder, check = CHECKED[ident[:3]]
        return f"{SYS}/{folder}/{ident}/{check}"
    return f"{SYS}/returns/{ident}/draft"


def path(ident):
    return f"{SYS}/{CHECKED[ident[:3]][0]}/{ident}/decision" if ident[:3] in CHECKED else f"{SYS}/returns/{ident}/filing"


def worked(c, ident):
    return c.get(case_path(ident), headers=H).json()["added_by_the_company"]


def row(c, ident, rule):
    return next(m for m in worked(c, ident)["rule_measures"] if m["rule"] == rule)


def save(c, ident):
    return save_as_the_rules_give(c, case_path(ident))


def body(ident, decision, version=1, **more):
    return {"decision": decision, "decided_by": BY[ident[:3]], "draft_version": version, **more}


def done(c, ident, sent):
    r = c.post(path(ident), headers=H, json=sent)
    assert r.status_code == 200, r.text
    assert r.json()["applied"] is True and r.json()["kind"] == "change"
    return r.json()


def arrive(c, kind, n=1):
    for _ in range(n):
        made = c.post(f"/admin/simulate/{kind}", headers=H).json()
    return made["item_id"]


def months(c):
    """The four months of the returns, the last closed one first."""
    return list(data_of(c)["hc_returns"])


# ------------------------------------------------------------ the planted cases, on every date

@pytest.mark.parametrize("day", DAYS)
def test_the_nominations_on_every_date(day):
    with company(day) as c:
        for ident in ("NOM-5501", "NOM-5502", "NOM-5503", "NOM-5504"):
            assert save(c, ident) == 1
        refused(c, path("NOM-5502"), body("NOM-5502", "accept"), "80,000 bbl more than available", "inside no slot", "LN-1, LN-2")
        refused(c, path("NOM-5503"), body("NOM-5503", "accept"), "vetting ends on", "LN-3 and AR-12")
        refused(c, path("NOM-5504"), body("NOM-5504", "accept"), "Tolland condensate", "rules silent", "LN-5 and AR-12")
        got = done(c, "NOM-5501", body("NOM-5501", "accept"))
        assert got["nomination"]["decision"] == {"decision": "accepted", "by": "PER-3103", "on": day, "draft_version": 1,
                                                 "cargo": "CGO-5901"}
        cargo = c.get(f"{SYS}/lifting-schedule", headers=H).json()["cargoes"]
        assert [(x["id"], x["nomination"], x["slot"], x["vessel"], x["quantity_bbl"]) for x in cargo] == \
            [("CGO-5901", "NOM-5501", "LS-5701", "VSL-5801", 600000)]
        for ident in ("NOM-5502", "NOM-5503", "NOM-5504"):
            held = done(c, ident, body(ident, "reject", reason="It cannot be lifted."))["nomination"]["decision"]
            assert held["decision"] == "rejected" and "cargo" not in held
        assert len(data_of(c)["hc_cargoes"]) == 1
        # The same cargo arrives again: the slot, the vessel and the barrels are gone.
        again = arrive(c, "nomination-received")
        assert again == "NOM-5570"
        assert "0 bbl available" in row(c, again, "LN-1")["sentence"] and row(c, again, "LN-1")["standing"] == "not met"
        slot = row(c, again, "LN-2")
        assert slot["standing"] == "not met" and slot["source"] == "CGO-5901"
        assert "slot is taken by the accepted NOM-5501" in slot["sentence"] and "Vessel VSL-5801 is taken" in slot["sentence"]
        save(c, again)
        refused(c, path(again), body(again, "accept"), "600,000 bbl more than available")
        done(c, again, body(again, "reject", reason="NOM-5501 took the slot."))


@pytest.mark.parametrize("day", DAYS)
def test_the_billings_on_every_date(day):
    with company(day) as c:
        first, second = arrive(c, "billing-received"), arrive(c, "billing-received")
        assert (first, second) == ("JIB-5170", "JIB-5171")
        for ident in ("JIB-5101", "JIB-5102", "JIB-5103", "JIB-5104", first, second):
            save(c, ident)
        clear = "for the joint venture accountant, nothing to query"
        assert worked(c, first)["proposal_the_rules_give"] == worked(c, second)["proposal_the_rules_give"] == clear
        assert "; 1 line; USD 102,000.00 billed" in worked(c, first)["headline"]
        assert "; 2 lines; USD 178,500.00 billed" in worked(c, "JIB-5101")["headline"]
        # JIB-5101 is over the accountant's limit, and exactly USD 150,000.00 is within it.
        refused(c, path("JIB-5101"), {**body("JIB-5101", "approve"), "decided_by": "PER-3101"}, "USD 150,000.00",
                "USD 178,500.00", "AR-13")
        refused(c, path("JIB-5102"), body("JIB-5102", "approve"), "USD 30,000.00", "USD 600.00", "USD 2,600.00")
        refused(c, path("JIB-5103"), body("JIB-5103", "approve"), "USD 40,000.00 over what is left")
        refused(c, path("JIB-5104"), body("JIB-5104", "approve"), "community donations, a category the operating agreement does not name")
        refused(c, path(first), body(first, "query"), "nothing to query with the operator")
        for ident, rows in (("JIB-5102", ["JV-1", "JV-3", "JV-4"]), ("JIB-5103", ["JV-2", "JV-3"]), ("JIB-5104", ["JV-1"])):
            held = done(c, ident, {**body(ident, "query", note="Please correct it."), "decided_by": "PER-3101"})["billing"]["decision"]
            assert held["decision"] == "queried" and [r["rule"] for r in held["rows"]] == rows and held["note"]
        got = done(c, "JIB-5101", body("JIB-5101", "approve"))
        assert got["billing"]["decision"]["approved_usd"] == 178500.0 and "Nothing was paid." in got["message"]
        # What was left of the workover budget is used up, and the saved check of the second invoice no longer holds.
        refused(c, path(first), body(first, "approve"), 'proposes "for the joint venture accountant, nothing to query"', "AR-3")
        line = row(c, first, "JV-2")
        assert line["standing"] == "query" and "USD 400,000.00 was approved on JIB-5101" in line["sentence"]
        assert "the line is USD 400,000.00 over what is left" in line["sentence"]
        assert save(c, first) == 2
        refused(c, path(first), body(first, "approve", 2), "USD 0.00 left before this line", "JV-2 and AR-13")
        held = done(c, second, {**body(second, "approve"), "decided_by": "PER-3101"})["billing"]["decision"]
        assert held["approved_usd"] == 150000.0 and held["by"] == "PER-3101"


@pytest.mark.parametrize("day", DAYS)
def test_the_well_tests_on_every_date(day):
    with company(day) as c:
        ta09, ta07 = arrive(c, "well-test-recorded"), arrive(c, "well-test-recorded")
        assert (ta09, ta07) == ("WTR-1270", "WTR-1271")
        for ident in ("WTR-1203", "WTR-1206", "WTR-1207", "WTR-1208", ta09, ta07):
            save(c, ident)
        refused(c, path("WTR-1203"), body("WTR-1203", "accept"), "WTR-1203 is already accepted", "AR-2")
        refused(c, path("WTR-1204"), body("WTR-1204", "reject", reason="Too short."), "WTR-1204 is already rejected", "AR-2")
        refused(c, path("WTR-1206"), body("WTR-1206", "accept"), "a change of 30.0%", "no query_answer", "WTV-4 and AR-11")
        refused(c, path("WTR-1207"), body("WTR-1207", "accept"), "multiphase meter", "WTV-5 and AR-11")
        refused(c, path("WTR-1208"), body("WTR-1208", "accept", query_answer="It is fine."), "The gas rate is not recorded")
        refused(c, path(ta07), body(ta07, "accept"), "ran for 4 hours", "WTV-1, WTV-2 and AR-11")
        for ident in ("WTR-1207", "WTR-1208", ta07):
            assert done(c, ident, body(ident, "reject", reason="It cannot be used."))["well_test"]["decision"] == "rejected"
        # The read of a test says beforehand what accepting it does, and the change says the same.
        for ident, more, changes in (
                (ta09, {}, "WIS-1601, well TA-09: from test needed to candidate"),
                ("WTR-1206", {"query_answer": "The well was cleaned out."},
                 "DPR-1101, well TA-05 (AST-2208): from on target to no cause recorded; "
                 "DPR-1102, well TA-05 (AST-2208): from on target to no cause recorded")):
            told = worked(c, ident)["if_accepted"]
            assert told.endswith(f": {changes}.") and "would change" in told
            assert done(c, ident, body(ident, "accept", **more))["message"].endswith(f": {changes}.")
            assert "if_accepted" not in worked(c, ident)
        report = c.get(f"{SYS}/daily-reports/DPR-1101/variance", headers=H).json()["added_by_the_company"]
        assert report["proposal_the_rules_give"] == "for the production engineer, wells off target to look into"
        assert "against an expected 3,900 bbl a day" in report["rule_measures"][1]["sentence"]
        assert "-21.79%" in report["rule_measures"][1]["sentence"]
        screen = c.get(f"{SYS}/intervention-screens/WIS-1601/candidates", headers=H).json()["added_by_the_company"]
        assert [m["standing"] for m in screen["rule_measures"]] == ["not a candidate", "candidate", "intervened recently", "candidate"]


@pytest.mark.parametrize("day", DAYS)
def test_the_returns_on_every_date(day):
    with company(day) as c:
        ready, gap, apart, unlicensed = months(c)
        for ident in (ready, gap, apart, unlicensed):
            save(c, ident)
        sent = {"filed_by": "PER-3104", "draft_version": 1}
        late = {**sent, "late_reason": "The flare meter was read again."}
        refused(c, path(gap), late, "no reading on", "FPR-3 and AR-14")
        refused(c, path(apart), late, "3.23%", "FPR-2 and AR-14")
        refused(c, path(unlicensed), late, "was granted from", "FPR-4 and AR-14")
        days_late = max(0, date.fromisoformat(day).day - 15)
        if days_late:
            refused(c, path(ready), sent, "was due on 15 ", f"{days_late} day", "no late_reason", "FPR-4 and AR-14")
        got = done(c, ready, late)["production_return"]["filing"]
        assert (got["decision"], got["by"], got["on"], got["days_late"]) == ("filed", "PER-3104", day, days_late)
        assert ("late_reason" in got) == bool(days_late)
        assert got["figures"]["field_total_bbl"] == sum(x["oil_bbl"] for x in got["figures"]["well_lines"]) == 300000
        assert got["figures"]["flared_gas_ksm3"] == 1500.0


def test_the_figures_filed_are_the_records_whatever_the_rows_of_the_draft_say(client):
    rows = [{"check": m["item"], "what_the_records_show": "1 barrel of oil", "mark": m["standing"]}
            for m in worked(client, "2026-10")["rule_measures"]]
    saved = client.post(f"{SYS}/returns/2026-10/draft/drafts", headers=H, json={
        "rows": rows, "proposal": worked(client, "2026-10")["proposal_the_rules_give"]})
    assert saved.status_code == 200, saved.text
    got = done(client, "2026-10", {"filed_by": "PER-3104", "draft_version": 1, "late_reason": "Read again."})
    assert got["production_return"]["filing"]["figures"]["well_lines"][0]["oil_bbl"] == 151500
    assert "with the figures the closed records give" in got["message"]
    document = client.get(f"{SYS}/openapi.json").json()
    op = document["paths"]["/returns/{period}/filing"]["post"]
    field = document["components"]["schemas"]["ReturnFiling"]["properties"]["draft_version"]["description"]
    assert "the figures filed are read again from the closed records" in field
    assert "The rows of the saved return are not compared" in op["description"]


def test_a_return_filed_on_its_due_day_is_in_time_and_the_day_after_is_not():
    for day, in_time in (("2027-07-15", True), ("2027-07-16", False)):
        with company(day) as c:
            ident = months(c)[0]
            save(c, ident)
            sent = {"filed_by": "PER-3104", "draft_version": 1}
            if in_time:
                assert "in time" in done(c, ident, sent)["message"]
            else:
                refused(c, path(ident), sent, "1 day before 16 Jul 2027")
                assert "1 day after its due day" in done(c, ident, {**sent, "late_reason": "One day."})["message"]


# ------------------------------------------------------------ what every decision holds to

ALLOWED = [("NOM-5501", {"decision": "accept"}, "decided_by", {"hc_nominations", "hc_cargoes"}),
           ("NOM-5503", {"decision": "reject", "reason": "The vetting ends."}, "decided_by", {"hc_nominations"}),
           ("JIB-5101", {"decision": "approve"}, "decided_by", {"hc_billings"}),
           ("JIB-5104", {"decision": "query"}, "decided_by", {"hc_billings"}),
           ("WTR-1206", {"decision": "accept", "query_answer": "Cleaned out."}, "decided_by", {"hc_well_tests"}),
           ("WTR-1207", {"decision": "reject", "reason": "The method."}, "decided_by", {"hc_well_tests"}),
           ("2026-10", {"late_reason": "Read again."}, "filed_by", {"hc_returns"})]
HOLDER = {**BY, "202": "PER-3104"}


@pytest.mark.parametrize("ident, sent, person, sets", ALLOWED, ids=[a[0] for a in ALLOWED])
def test_who_which_draft_and_once(client, ident, sent, person, sets):
    good = {**sent, person: HOLDER[ident[:3]], "draft_version": 1}
    refused(client, path(ident), good, "has no saved", "AR-3")
    save(client, ident)
    refused(client, path(ident), {**good, person: "PER-3999"}, "holds no person with id PER-3999", "AR-1")
    refused(client, path(ident), {**good, person: "PER-3009"}, "does not hold the authority of the", "AR-1")
    refused(client, path(ident), {**good, "draft_version": 2}, "Versions saved: 1.", "AR-3")
    for blank in BLANKS:
        refused(client, path(ident), {**good, person: blank}, status=422)
    for key in good:
        if key not in ("reason", "late_reason", "query_answer"):
            refused(client, path(ident), {k: v for k, v in good.items() if k != key}, status=422)
    before = copy.deepcopy(data_of(client))
    done(client, ident, good)
    after = data_of(client)
    assert {name for name in after if after[name] != before[name]} == sets
    refused(client, path(ident), good, "already", "AR-2")
    if ident[:3] in ("NOM", "JIB"):
        other = {"accept": "reject", "reject": "accept", "approve": "query", "query": "approve"}[sent["decision"]]
        more = {"reason": "x"} if ident.startswith("NOM") else {}
        refused(client, path(ident), {**good, "decision": other, **more}, "already recorded", "AR-2")
    assert "PER-31" in worked(client, ident)["headline"] or ident.startswith("WTR")
    client.post("/admin/reset/hydrocarbons", headers=H)
    assert changed_sets(client) == set()


@pytest.mark.parametrize("ident, needs", [("NOM-5503", "reason"), ("WTR-1207", "reason"), ("WTR-1206", "query_answer"),
                                          ("2026-10", "late_reason")])
def test_a_blank_reason_is_no_reason(client, ident, needs):
    save(client, ident)
    sent = {"decision": "accept" if needs == "query_answer" else "reject", "decided_by": HOLDER[ident[:3]], "draft_version": 1}
    if needs == "late_reason":
        sent = {"filed_by": "PER-3104", "draft_version": 1}
    for blank in (None, *BLANKS):
        refused(client, path(ident), {**sent, needs: blank}, "no ")


def test_a_draft_that_says_something_else_than_the_rules_is_no_ground(client):
    wrong = {"NOM-5503": "for the lifting coordinator, in line with entitlement and schedule",
             "JIB-5102": "for the joint venture accountant, nothing to query",
             "WTR-1208": "for the production engineer, valid for allocation",
             "2026-09": "for the hydrocarbon accountant, return ready to review"}
    for ident, proposal in wrong.items():
        rows = [{"check": "x", "what_the_records_show": "x", "mark": worked(client, ident)["rule_measures"][0]["standing"]}]
        r = client.post(case_path(ident) + "/drafts", headers=H, json={"rows": rows, "proposal": proposal})
        assert r.status_code == 200, r.text
        sent = {"filed_by": "PER-3104", "draft_version": 1} if ident == "2026-09" else \
            body(ident, "approve" if ident.startswith("JIB") else "accept")
        refused(client, path(ident), sent, f'proposes "{proposal}"', "AR-3")


@pytest.mark.parametrize("ident", ["NOM-5501", "JIB-5101", "WTR-1206", "2026-10"])
def test_odd_input_is_refused_and_never_an_error(client, ident):
    save(client, ident)
    person = "filed_by" if ident == "2026-10" else "decided_by"
    good = {person: HOLDER[ident[:3]], "draft_version": 1}
    if ident != "2026-10":
        good["decision"] = "approve" if ident.startswith("JIB") else "accept"
    for sent in ([], "x", 5, None, {}, {**good, "draft_version": 0}, {**good, "draft_version": -1}, {**good, "draft_version": True},
                 {**good, "draft_version": 1.5}, {**good, "draft_version": "x"}, {**good, person: 3103}, {**good, person: ["PER-3103"]}):
        refused(client, path(ident), sent, status=422)
    if ident != "2026-10":
        for word in ("maybe", "", None, ["accept"]):
            refused(client, path(ident), {**good, "decision": word}, status=422)
    refused(client, path(ident), {**good, "draft_version": 10 ** 30}, "has no saved")
    for odd in (ident[:-1] + "x", "0", "%20", "2027-13", "NOM-9999"):
        refused(client, path(ident).replace(ident, odd), good, "Nothing else was looked up", status=404)
    if ident != "2026-10":
        answer = {"query_answer": "Cleaned out."} if ident.startswith("WTR") else {}
        assert done(client, ident, {**good, "decision": good["decision"].upper(), person: f" {good[person].lower()} ", **answer})


# ------------------------------------------------------------ what a decision changes elsewhere, and what it leaves

def test_only_one_of_two_nominations_for_a_slot_can_go_whichever_is_first(client):
    again = arrive(client, "nomination-received")
    save(client, "NOM-5501"), save(client, again)
    assert row(client, again, "LN-1")["standing"] == "met"
    done(client, again, body(again, "accept"))
    refused(client, path("NOM-5501"), body("NOM-5501", "accept"), "points that do not agree", "AR-3")
    done(client, "NOM-5501", body("NOM-5501", "reject", save(client, "NOM-5501"), reason="The slot is gone."))
    assert list(data_of(client)["hc_cargoes"]) == ["CGO-5901"]


def test_a_nomination_already_accepted_reads_as_it_did_and_a_rejected_one_takes_nothing(client):
    for ident in ("NOM-5501", "NOM-5502"):
        save(client, ident)
    before = worked(client, "NOM-5501")["rule_measures"]
    done(client, "NOM-5502", body("NOM-5502", "reject", reason="No slot."))
    assert worked(client, "NOM-5501")["rule_measures"] == before
    done(client, "NOM-5501", body("NOM-5501", "accept"))
    assert worked(client, "NOM-5501")["rule_measures"] == before
    assert "held as cargo CGO-5901" in worked(client, "NOM-5501")["headline"]


def test_a_cargo_takes_its_slot_and_its_vessel_even_where_barrels_are_left(client):
    d = data_of(client)
    d["hc_nominations"]["NOM-5501"]["quantity_bbl"] = 300000
    save(client, "NOM-5501")
    done(client, "NOM-5501", body("NOM-5501", "accept"))
    again = arrive(client, "nomination-received")
    d["hc_nominations"][again]["quantity_bbl"] = 300000
    assert row(client, again, "LN-1")["standing"] == "met" and "300,000 bbl available" in row(client, again, "LN-1")["sentence"]
    assert row(client, again, "LN-2")["standing"] == "not met"
    # Another partner's nomination of the vessel on a day of the laycan is refused it; the day after, the vessel is free.
    last = d["hc_cargoes"]["CGO-5901"]["laycan_to"]
    other = d["hc_nominations"]["NOM-5503"]
    d["hc_lifting_slots"]["LS-5703"]["from"] = last
    other.update(vessel="VSL-5801", laycan_from=last)
    assert "and the slot is free. Vessel VSL-5801 is taken" in row(client, "NOM-5503", "LN-2")["sentence"]
    other["laycan_from"] = d["hc_nominations"]["NOM-5502"]["laycan_from"]
    assert row(client, "NOM-5503", "LN-2")["standing"] == "met"


def test_the_budgets_add_up_and_an_approved_billing_reads_as_it_did(client):
    first = {b["id"]: b for b in client.get(f"{SYS}/budgets", headers=H).json()["items"]}
    assert all("left" not in b and "approved_billings" not in b for b in first.values())
    arrive(client, "billing-received")
    second = arrive(client, "billing-received")
    before = worked(client, "JIB-5101")["rule_measures"]
    for ident in ("JIB-5101", second):
        save(client, ident)
        done(client, ident, body(ident, "approve"))
        assert worked(client, "JIB-5101")["rule_measures"] == before
    b = {b["id"]: b for b in client.get(f"{SYS}/budgets", headers=H).json()["items"]}
    assert b["AFE-6202"]["approved_billings"] == [{"billing": "JIB-5101", "gross": 300000.0}, {"billing": second, "gross": 588235.29}]
    assert b["AFE-6202"]["left"] == 611764.71 and b["AFE-6201"]["left"] == 0.0 and "left" not in b["AFE-6203"]
    assert "left before this line (USD 300,000.00 was approved on JIB-5101)" in worked(client, second)["rule_measures"][0]["sentence"]
    assert "approved for payment by PER-3102 Edric Vale on 30 Nov 2026" in worked(client, "JIB-5101")["headline"]


def test_a_cent_over_the_accountants_limit_is_refused(client):
    arrive(client, "billing-received")
    ident = arrive(client, "billing-received")
    save(client, ident)
    data_of(client)["hc_billings"][ident]["billed_to_varrowby"] = 150000.01
    refused(client, path(ident), {**body(ident, "approve"), "decided_by": "PER-3101"}, "USD 150,000.01", "AR-1 and AR-13")


def test_a_rejected_test_gives_no_rate_and_a_closed_allocation_stays(client):
    allocations = copy.deepcopy(data_of(client)["hc_allocations"])
    report = client.get(f"{SYS}/daily-reports/DPR-1101/variance", headers=H).json()
    save(client, "WTR-1206")
    done(client, "WTR-1206", body("WTR-1206", "reject", reason="The rate is not explained."))
    assert client.get(f"{SYS}/daily-reports/DPR-1101/variance", headers=H).json() == report
    assert data_of(client)["hc_allocations"] == allocations
    held = next(t for t in client.get(f"{SYS}/well-tests", headers=H).json()["items"] if t["id"] == "WTR-1206")
    assert held["decision"] == "rejected" and held["decided"]["reason"] == "The rate is not explained."


def test_the_read_of_the_decision_rules(client):
    before = copy.deepcopy(data_of(client))
    got = client.get(f"{SYS}/authority-rules", headers=H).json()
    assert [r["id"] for r in got["items"]] == ["AR-1", "AR-2", "AR-3", "AR-11", "AR-12", "AR-13", "AR-14"]
    assert [(a["person_id"], a["limit_usd"]) for a in got["authorities"]] == [
        ("PER-3101", 150000), ("PER-3102", None), ("PER-3103", None), ("PER-3104", None), ("PER-3105", None)]
    for ident in ("NOM-5501", "JIB-5101", "WTR-1206", "2026-10"):
        worked(client, ident)
    assert data_of(client) == before


def test_an_agent_can_save_a_check_of_what_a_decision_left_behind():
    """The rules and standings after a decision are the ones the check has before it, so the packs' code reads them."""
    marks = {"LN-5": {"met"}, "LN-1": {"met", "not met"}, "LN-2": {"met", "not met"}, "LN-4": {"met"}, "LN-3": {"met"}}
    with company("2026-11-30") as c:
        save(c, "NOM-5501")
        done(c, "NOM-5501", body("NOM-5501", "accept"))
        again = arrive(c, "nomination-received")
        for ident in ("NOM-5501", again):
            assert all(m["standing"] in marks[m["rule"]] for m in worked(c, ident)["rule_measures"])
