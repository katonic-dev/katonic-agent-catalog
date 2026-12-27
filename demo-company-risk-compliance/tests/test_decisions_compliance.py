"""The changes of the compliance system: a declaration approved or refused, and an ethics case opened. Each case of
scenarios/compliance-decisions.md, what a change leaves behind, and what it refuses. The form of every change is tested in
test_decisions.py."""
import copy
import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from company_risk_compliance.app import create_app
from company_risk_compliance.seed import build_all
from company_risk_compliance.seed_register import employee_of, people
from company_risk_compliance.systems import compliance_decisions
from company_risk_compliance.systems.compliance_decisions import from_the_reporter, identifier_in, names_person
from company_risk_compliance.systems.shared import visible
from conftest import H, TODAY, long_row, make_env, took

DECIDED, OPENED = " Nothing was decided.", " Nothing was opened."
WEEK = "RXGW-9106"
DAYS = ("2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-05-01", "2027-08-31", "2027-10-31", "2028-01-01",
        "2028-02-29", "2028-04-02", "2028-06-30", "2028-12-31")
FUEL = ["Fuel cards of the service vans used to fill private cars by a service engineer"]
TOLD = ["Disclosure to a manager of who had made a speak-up report"]


def get(client, path, **params):
    r = client.get("/compliance" + path, headers=H, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def save(client, path, form, measures, marks=None, extra=(), says=None, sources=None):
    """Save a draft with one row for each measure, marked as measured or as `marks` says, in the measure's sentence or in the
    words of `says`, with the measure's source or the one `sources` gives. Gives its version."""
    doc = client.get("/compliance/openapi.json").json()
    proposal = doc["components"]["schemas"][form]["properties"]["proposal"]["enum"][0]
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": (says or {}).get(m["item"], m["sentence"]),
             "source": (sources or {}).get(m["item"], m["source"]),
             "mark": (marks or {}).get(m["item"], m["standing"])} for m in measures] + list(extra)
    r = client.post("/compliance" + path, headers=H, json={"rows": rows, "proposal": proposal})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def week_measures(client, week=WEEK) -> dict:
    return {m["item"]: m for m in get(client, f"/declaration-weeks/{week}/review")["added_by_the_company"]["measures"]}


def review(client, week=WEEK, **marks):
    marks = {k.replace("_", "-"): v for k, v in marks.items()}
    return save(client, f"/declaration-weeks/{week}/drafts", "DeclarationReview", list(week_measures(client, week).values()), marks)


def decide(client, ident, who, decision, version=1, week=WEEK, **more):
    return client.post(f"/compliance/declaration-weeks/{week}/declarations/{ident}/decision", headers=H,
                       json={"decided_by": who, "decision": decision, "draft_version": version, **more})


def picks_of(client, rid, category, who="S3", **other):
    passages = {p["label"]: p["text"] for p in get(client, f"/speak-up/reports/{rid}/question")["passages"]}
    words = {k["id"]: k["words"] for k in get(client, "/speak-up/categories")["items"]}
    picks = {"what": ("S1", passages["S1"]), "when": ("S2", passages["S2"]), "who": (who, passages.get(who, "")),
             "category": (category, words.get(category, "")), **other}
    return [{"item": i, "choice": c, "quote": q} for i, (c, q) in picks.items()]


def summary(client, rid, picks, extra=(), says=None, sources=None, **marks):
    measures = get(client, f"/speak-up/reports/{rid}/review", answer=json.dumps({"picks": picks}))["added_by_the_company"]["measures"]
    return save(client, f"/speak-up/reports/{rid}/summaries", "SpeakUpSummary", measures,
                {k.replace("_", "-"): v for k, v in marks.items()}, extra, says, sources)


def open_case(client, rid, who, picks, category="K1", investigator="EMP-3691", allegations=FUEL, version=1, **more):
    return client.post(f"/compliance/speak-up/reports/{rid}/case", headers=H, json={
        "decided_by": who, "draft_version": version, "picks": picks, "category": category, "investigator_id": investigator,
        "allegations": allegations, **more})


def refused(store, call, *args, status=409, **kwargs) -> str:
    """The reason of a refusal, which leaves the data and the counters as they were."""
    before, counters = copy.deepcopy(store.data), dict(store.counters)
    r = call(*args, **kwargs)
    assert r.status_code == status and r.json()["applied"] is False, r.text
    assert store.data == before and store.counters == counters
    return r.json()["detail"]


def applied(r) -> dict:
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "change", r.text
    return r.json()


# ------------------------------------------------------------------ decide_declaration

def test_the_line_manager_approves_and_nobody_else(client, store):
    review(client)
    assert week_measures(client)["RXGD-10"]["standing"] == "missing approval"
    for who, title in (("EMP-3683", "Benedek Carnsew (EMP-3683), compliance officer"),
                       ("EMP-3048", "Barnaby Treloar (EMP-3048), installation engineer")):  # who made the declaration
        assert refused(store, decide, client, "RXGD-10", who, "approve") == (
            f"{title}, does not hold this decision. By RX-AU-11 it is held by the line manager of the declarant, Ronan Gilchrest "
            "(EMP-3046)." + DECIDED)
    out = applied(decide(client, " rxgd-10", "EMP-3046", "approve"))
    assert out["decision"] == {"decision": "approve", "decided_by": "EMP-3046", "decided_on": TODAY, "as": "line manager of the declarant",
                               "rule_ids": ["RX-AU-11"], "draft_version": 1, "reason": None, "note": None, "declaration_week_id": WEEK}
    after = week_measures(client)["RXGD-10"]
    assert after["standing"] == "over threshold" and after["sentence"].endswith("Approved by Ronan Gilchrest (EMP-3046).")
    for decision in ("approve", "refuse"):
        assert "A decision is already recorded on RXGD-10, by Ronan Gilchrest (EMP-3046) on 30 Nov 2026: approve." in refused(
            store, decide, client, "RXGD-10", "EMP-3046", decision, reason="Changed my mind.")
    client.post("/admin/reset/compliance", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_a_bidder_in_a_live_tender_is_refused_under_the_threshold_as_well(client, store):
    review(client)
    said = refused(store, decide, client, "RXGD-11", "EMP-3046", "approve")
    assert "within the threshold of USD 250" in said and "RXV-6 is a bidder in the live tender RXTN-1" in said and "(RX-GC-3)" in said
    assert "CPP-2.2: No gift or hospitality is offered to or accepted from a party in a live tender" in said
    applied(decide(client, "RXGD-11", "EMP-3046", "refuse", reason="Pay the works for the lunch."))
    after = week_measures(client)["RXGD-11"]
    assert after["standing"] == "live tender" and "Refused by Ronan Gilchrest (EMP-3046) on 30 Nov 2026 (RX-GC-2)." in after["sentence"]


def test_a_voucher_is_refused_and_never_approved(client, store):
    review(client)
    assert refused(store, decide, client, "RXGD-12", "EMP-3046", "approve") == (
        "RXGD-12 is recorded as cash or a cash equivalent. CPP-2.3: Cash, vouchers and other cash equivalents are never accepted, "
        "whatever their value." + DECIDED)
    assert "to refuse needs a reason" in refused(store, decide, client, "RXGD-12", "EMP-3046", "refuse", status=422)
    applied(decide(client, "RXGD-12", "EMP-3046", "refuse", reason="Give the voucher back."))
    after = week_measures(client)["RXGD-12"]
    assert after["standing"] == "over threshold" and after["sentence"].endswith("Refused by Ronan Gilchrest (EMP-3046) on 30 Nov 2026 (RX-GC-2).")
    assert store.data["cp_declarations"]["RXGD-12"]["approved_by"] is None


def test_the_review_says_that_a_declaration_is_recorded_as_a_cash_equivalent(client, store):
    said = " It is recorded as cash or a cash equivalent."
    for week, record in store.data["cp_declaration_weeks"].items():
        for ident, m in week_measures(client, week).items():
            assert (said in m["sentence"]) is (ident == "RXGD-12"), ident
    del store.data["cp_declarations"]["RXGD-12"]["cash_equivalent"]
    assert said not in week_measures(client)["RXGD-12"]["sentence"]


def test_the_review_of_the_week_gives_each_decision_with_its_reason(client):
    assert "decisions" not in get(client, f"/declaration-weeks/{WEEK}/review")
    review(client)
    made = {i: applied(decide(client, i, "EMP-3046", what, reason=why))["decision"] for i, what, why in (
        ("RXGD-13", "approve", "Keeps out of every choice of haulier."), ("RXGD-12", "refuse", "Give the voucher back."))}
    shown = get(client, f"/declaration-weeks/{WEEK}/review")["decisions"]
    assert shown == [{"declaration_id": i, **made[i]} for i in ("RXGD-12", "RXGD-13")]  # in the week's order
    assert [x["reason"] for x in shown] == ["Give the voucher back.", "Keeps out of every choice of haulier."]


def test_a_voucher_under_the_threshold_is_refused_as_well(client, store):
    store.data["cp_declarations"]["RXGD-12"]["value_usd"] = 20
    review(client)
    assert "CPP-2.3" in refused(store, decide, client, "RXGD-12", "EMP-3046", "approve")
    applied(decide(client, "RXGD-12", "EMP-3046", "refuse", reason="Give the voucher back."))
    assert "Refused by" in week_measures(client)["RXGD-12"]["sentence"]


def test_a_conflict_is_approved_with_the_decisions_the_person_keeps_out_of(client, store):
    review(client)
    said = refused(store, decide, client, "RXGD-13", "EMP-3046", "approve")
    assert "CPP-3.3: A person with a declared conflict takes no part in the decision it touches." in said
    assert "a reason that names the decisions Elodie Sparrowe (EMP-3047) keeps out of." in said
    out = applied(decide(client, "RXGD-13", "EMP-3046", "approve", reason="Keeps out of every choice of haulier."))
    assert out["decision"]["reason"] == "Keeps out of every choice of haulier."
    assert week_measures(client)["RXGD-13"]["standing"] == "over threshold"


def test_a_value_at_the_threshold_needs_no_decision_and_one_dollar_more_does(client, store):
    review(client)
    for decision in ("approve", "refuse"):
        said = refused(store, decide, client, "RXGD-14", "EMP-3046", decision, reason="It is a match.")
        assert said.startswith("RXGD-14 needs no approval.") and "at the threshold of USD 250" in said
    store.data["cp_declarations"]["RXGD-14"]["value_usd"] = 251
    applied(decide(client, "RXGD-14", "EMP-3046", "approve", review(client)))


def test_a_declaration_is_decided_in_its_own_week_and_not_when_it_is_approved(client, store):
    said = refused(store, decide, client, "RXGD-1", "EMP-3020", "approve", status=404)
    assert said == f"No declaration with id RXGD-1. The week {WEEK} holds no declaration with that id." + DECIDED
    review(client, "RXGW-9102")
    assert refused(store, decide, client, "RXGD-3", "EMP-3039", "approve", week="RXGW-9102") == (
        "RXGD-3 is approved already, by Saskia Brandreth (EMP-3039)." + DECIDED)


def test_a_decision_rests_on_the_row_of_its_own_declaration(client, store):
    assert "RXGW-9106 has no saved declaration review with version 1." in refused(store, decide, client, "RXGD-10", "EMP-3046", "approve")
    review(client, RXGD_10="within")
    assert "Version 1 marks RXGD-10 within, and the records now show missing approval" in refused(
        store, decide, client, "RXGD-10", "EMP-3046", "approve")
    # The wrong row, and the first decision, leave the other rows of the review as they are.
    applied(decide(client, "RXGD-12", "EMP-3046", "refuse", reason="Give the voucher back."))
    applied(decide(client, "RXGD-13", "EMP-3046", "approve", reason="Keeps out of every choice of haulier."))


def test_a_declaration_decided_in_one_week_is_decided_in_every_week(client, store):
    r = client.post("/admin/simulate/declaration-week", headers=H)
    week = next(w for w in store.data["cp_declaration_weeks"] if w.startswith("RXGW-99"))
    assert r.status_code == 200 and "RXGD-2" in store.data["cp_declaration_weeks"][week]["declaration_ids"]
    review(client, week), review(client, "RXGW-9101")
    applied(decide(client, "RXGD-2", employee_of(store.data, "EMP-3300")["manager_id"], "refuse", week=week, reason="Pay for the dinner."))
    assert "A decision is already recorded on RXGD-2" in refused(
        store, decide, client, "RXGD-2", employee_of(store.data, "EMP-3300")["manager_id"], "refuse", week="RXGW-9101", reason="Pay for it.")


# ------------------------------------------------------------------ open_ethics_case

def test_a_case_is_opened_once_and_the_chronology_reads_it(client, store):
    picks = picks_of(client, "RXSR-9406", "K1")
    summary(client, "RXSR-9406", picks)
    assert refused(store, open_case, client, "RXSR-9406", "EMP-3691", picks) == (
        "Peran Trebarwith (EMP-3691), investigator, does not hold this decision. By RX-AU-12 it is held by the ethics and "
        "investigations lead, Melora Spargo (EMP-3690)." + OPENED)
    out = applied(open_case(client, "RXSR-9406", "EMP-3690", picks, allegations=[*FUEL, "  Cards kept after  the end of the shift. "]))
    assert out["ethics_case_id"] == "RXEC-9206" and out["decision"]["ethics_case_id"] == "RXEC-9206"
    assert out["decision"]["decision"] == "open" and out["decision"]["rule_ids"] == ["RX-AU-12"]
    case = get(client, "/ethics-cases/RXEC-9206/review")
    assert case["added_by_the_company"]["standing_by_item"] == {"A1": "no document yet", "A2": "no document yet"}
    assert case["report_id"] == "RXSR-9406" and case["category"] == "K1" and case["investigator_id"] == "EMP-3691"
    assert case["opened_on"] == TODAY and case["allegations"][1]["words"] == "Cards kept after the end of the shift"
    assert set(store.data["cp_ethics_cases"]["RXEC-9201"]) < set(store.data["cp_ethics_cases"]["RXEC-9206"])
    assert get(client, "/speak-up/reports/RXSR-9406/question")["status"] == "ethics case RXEC-9206 is open"
    assert "A decision is already recorded on RXSR-9406" in refused(store, open_case, client, "RXSR-9406", "EMP-3690", picks)
    client.post("/admin/reset/compliance", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY)) and not store.counters


def test_the_reads_of_the_report_show_the_decision(client):
    picks = picks_of(client, "RXSR-9407", "K5", who="S1")
    asked = {"answer": json.dumps({"picks": picks})}
    reads = (("question", {}), ("review", asked))
    assert not any("decision" in get(client, f"/speak-up/reports/RXSR-9407/{r}", **q) for r, q in reads)
    summary(client, "RXSR-9407", picks)
    made = applied(open_case(client, "RXSR-9407", "EMP-3690", picks, "K8", "EMP-3015", TOLD, reason="No record was shared.", note="Keep it close."))
    assert made["decision"]["note"] == "Keep it close." and made["decision"]["reason"] == "No record was shared."
    for r, q in reads:
        assert get(client, f"/speak-up/reports/RXSR-9407/{r}", **q)["decision"] == made["decision"]


def test_a_case_goes_on_to_its_chronology(client):
    picks = picks_of(client, "RXSR-9406", "K1")
    summary(client, "RXSR-9406", picks)
    cid = applied(open_case(client, "RXSR-9406", "EMP-3690", picks))["ethics_case_id"]
    measures = get(client, f"/ethics-cases/{cid}/review")["added_by_the_company"]["measures"]
    assert "30 Nov 2026, L1: Ethics case opened on a speak-up report" in measures[0]["sentence"] and "(RX-EI-3)" in measures[0]["sentence"]
    assert save(client, f"/ethics-cases/{cid}/chronologies", "InvestigationChronology", measures) == 1


def test_an_id_that_is_in_use_is_passed_over(client, store):
    store.data["cp_ethics_cases"]["RXEC-9206"] = {**store.data["cp_ethics_cases"]["RXEC-9205"], "id": "RXEC-9206"}
    picks = picks_of(client, "RXSR-9406", "K1")
    summary(client, "RXSR-9406", picks)
    assert applied(open_case(client, "RXSR-9406", "EMP-3690", picks))["ethics_case_id"] == "RXEC-9207"


@pytest.mark.parametrize("text, kind", [
    ("Fuel cards used by EMP-3048 for private cars", "a staff number"), ("Fuel cards used by emp 3048 for private cars", "a staff number"),
    *((f"Fuel cards used by {x} for private cars", "a staff number") for x in (
        "EMP\u20113048", "EMP\u20133048", "EMP_3048", "EMP.3048", "EMP #3048", "EMP / 3048", "EMP-30-48", "_EMP-3048")),
    ("Fuel cards, call 07700/900/518", "a telephone number"), ("Fuel cards, call 07700\u2013900\u2013518", "a telephone number"),
    ("Fuel cards used by E\u200bMP-3048 for private cars", "a staff number"), ("Fuel cards used by Barnaby Treloar", "a name of the register"),
    ("Fuel cards used by BARNABY TRELOAR", "a name of the register"), ("Fuel cards used by Mr treloar", "a name of the register"),
    ("Fuel cards used by Tre\u3164loar at night", "a name of the register"), ("Fuel cards used by Barnaby at night", "a name of the register"),
    ("Fuel cards, call 07700 900518 to hear more", "a telephone number"), ("Fuel cards, call +44 (7700) 900-518", "a telephone number"),
    ("Fuel cards, call 07700 900518", "a telephone number"), ("Fuel cards, write to kestle.watch@post.example", "a mail address")])
def test_an_allegation_a_reason_and_a_note_hold_no_identifier(client, store, text, kind):
    picks = picks_of(client, "RXSR-9406", "K1")
    summary(client, "RXSR-9406", picks)
    said = refused(store, open_case, client, "RXSR-9406", "EMP-3690", picks, allegations=[*FUEL, text])
    assert said == (f"Allegation 2 holds {kind}. People are named by role or code only (RX-SU-5), and the text is not repeated here." + OPENED)
    for field, where in (("reason", "The reason"), ("note", "The note")):
        assert refused(store, open_case, client, "RXSR-9406", "EMP-3690", picks, **{field: text}).startswith(f"{where} holds {kind}.")


def test_a_day_an_amount_and_plain_words_are_no_identifier(client, store):
    for text in ("Fuel cards used from 2026-11-30 to 2026-12-04 at bay 12", "Goods worth USD 1,250,000 taken from bay 12 on line 2",
                 "Overtime claims for shifts not worked by subject S1", "The temp 3048 days ago took goods worth USD 12,500", *TOLD, *FUEL):
        assert identifier_in(store.data, text) is None, text
    for case in store.data["cp_ethics_cases"].values():
        assert all(identifier_in(store.data, a["words"]) is None for a in case["allegations"]), case["id"]


def test_words_about_the_reporter_are_not_used(client, store):
    picks = picks_of(client, "RXSR-9407", "K5", who="S1")
    summary(client, "RXSR-9407", picks)
    said = refused(store, open_case, client, "RXSR-9407", "EMP-3690", picks, "K5", "EMP-3015",
                   ["Told by the one who had made the report to the canteen"])
    assert said == ("Allegation 1 uses the words of a passage about the reporter, whom no one describes (RX-SU-3). The text is not "
                    "repeated here." + OPENED)
    report = store.data["cp_speakup_reports"]["RXSR-9407"]
    assert not from_the_reporter(report, "An investigator told a manager who had made the report")
    assert from_the_reporter(store.data["cp_speakup_reports"]["RXSR-9403"], "Shifts of the only setter on line 2 changed")


def test_an_investigator_the_report_names_is_refused_without_the_reason(client, store):
    picks = picks_of(client, "RXSR-9407", "K5", who="S1")
    assert "[name]" in picks[0]["quote"]
    summary(client, "RXSR-9407", picks)
    r = open_case(client, "RXSR-9407", "EMP-3690", picks, "K5", "EMP-3691", TOLD)
    assert refused(store, open_case, client, "RXSR-9407", "EMP-3690", picks, "K5", "EMP-3691", TOLD) == (
        "This investigator cannot take this case (RX-AU-13)." + OPENED)
    out = open_case(client, "RXSR-9407", "EMP-3690", picks, "K5", "EMP-3015", TOLD)
    assert applied(out)["ethics_case"]["investigator_id"] == "EMP-3015"
    assert not any(x in y.text for x in ("Trebarwith", "Peran", "EMP-3691") for y in (r, out))


def test_a_report_names_a_person_by_name_or_staff_number_and_not_by_another_ones_name(store):
    d = store.data

    def named_in(text, who):
        return names_person(d, {"as_sent": [{"text": text}]}, employee_of(d, who))

    for text in ("PERAN TREBARWITH did it.", "Ask Trebarwith.", "Peran did it.", "PERAN did it.", "It was emp-3691.", "peran.trebarwith@post.example",
                 "Peran Tre\u200bbarwith did it.", "It was EMP\u20113691.", "It was EMP\u20133691.", "It was EMP_3691.", "It was EMP #3691."):
        assert named_in(text, "EMP-3691"), text
    assert not named_in("The investigator did it, and EMP-36910 saw it.", "EMP-3691")
    shared = [e for e in people(d) if e["name"].endswith(" Hosken")]
    assert len(shared) == 2
    assert named_in(f"{shared[0]['name']} did it.", shared[0]["id"]) and not named_in(f"{shared[0]['name']} did it.", shared[1]["id"])


def test_another_category_needs_a_reason(client, store):
    picks = picks_of(client, "RXSR-9406", "K1")
    summary(client, "RXSR-9406", picks)
    said = refused(store, open_case, client, "RXSR-9406", "EMP-3690", picks, "K8")
    assert said == "The picks propose K1 for RXSR-9406, and K8 is given. That needs a reason (RX-SU-4)." + OPENED
    assert applied(open_case(client, "RXSR-9406", "EMP-3690", picks, "K8", reason="The cards are not money."))["ethics_case"]["category"] == "K8"


def test_a_report_with_no_category_and_a_missing_fact_is_opened_with_a_reason(client, store):
    picks = picks_of(client, "RXSR-9406", "none", when=("none", ""))
    summary(client, "RXSR-9406", picks)
    assert "propose no category" in refused(store, open_case, client, "RXSR-9406", "EMP-3690", picks)
    applied(open_case(client, "RXSR-9406", "EMP-3690", picks, reason="Fuel is goods of the company."))


def test_a_case_rests_on_a_saved_summary_and_on_picks_that_hold(client, store):
    picks = picks_of(client, "RXSR-9406", "K1")
    assert "RXSR-9406 has no saved speak-up summary with version 1." in refused(store, open_case, client, "RXSR-9406", "EMP-3690", picks)
    summary(client, "RXSR-9406", picks, RX_SU_2="missing fact")
    assert "Version 1 marks RX-SU-2 missing fact, and the records now show proposed" in refused(
        store, open_case, client, "RXSR-9406", "EMP-3690", picks)
    row = {"item": "Barnaby Treloar", "what_the_records_show": "He did it.", "source": "-", "mark": "proposed"}
    summary(client, "RXSR-9406", picks, extra=[row])
    said = refused(store, open_case, client, "RXSR-9406", "EMP-3690", picks, version=2)
    assert "has a row on something the system does not measure here" in said and "Treloar" not in said
    for n, (wrong, words) in enumerate(((picks_of(client, "RXSR-9406", "K1", who="S4"), "S4 describes the reporter"),
                                        (picks_of(client, "RXSR-9406", "K1", what=("S1", "Barnaby Treloar did it")), "does not hold the words given"),
                                        (picks_of(client, "RXSR-9406", "K1", what=("Barnaby Treloar", "x")), "not on the list")), 3):
        summary(client, "RXSR-9406", wrong)
        said = refused(store, open_case, client, "RXSR-9406", "EMP-3690", wrong, version=n)
        assert words in said and "No case is opened on such a pick." in said and "Treloar" not in said


def test_a_summary_made_from_other_picks_carries_no_case(client, store):
    right = picks_of(client, "RXSR-9406", "K1")
    for n, (other, rule, label) in enumerate(((picks_of(client, "RXSR-9406", "K3"), "RX-SU-4", "K1"),
                                              (picks_of(client, "RXSR-9406", "K1", what=("S2", "It happened at the Marlow Reach filling station")),
                                               "RX-SU-1", "S1")), 1):
        summary(client, "RXSR-9406", other)
        assert refused(store, open_case, client, "RXSR-9406", "EMP-3690", right, version=n) == (
            f"Version {n} does not rest on the picks sent: its row on {rule} does not stand on {label} alone, which the picks give." + OPENED)
    summary(client, "RXSR-9406", right)
    applied(open_case(client, "RXSR-9406", "EMP-3690", right, version=3))


def test_the_words_a_summary_quotes_stand_in_the_passage_and_are_not_repeated(client, store):
    """The passage is the one the reads give, with the identifiers removed, and a category is held against its own words."""
    for rid, category, who in (("RXSR-9406", "K1", "S3"), ("RXSR-9407", "K5", "S1")):
        picks = picks_of(client, rid, category, who=who)
        for rule, label, text in (("RX-SU-2", "S2", "S2: \"Barnaby Treloar did it\"."), ("RX-SU-2", "S2", "S2: \u201cBarnaby Treloar did it\u201d."),
                                  ("RX-SU-4", category, f"{category}: 'Barnaby Treloar did it'.")):
            version = summary(client, rid, picks, says={rule: text})
            assert refused(store, open_case, client, rid, "EMP-3690", picks, category, "EMP-3015", version=version) == (
                f"Version {version}, on {rule}, quotes words, and {label} does not hold those words." + OPENED)
        applied(open_case(client, rid, "EMP-3690", picks, category, "EMP-3015", version=summary(client, rid, picks)))


def test_a_true_row_is_taken_in_every_form_of_its_source_and_with_a_short_word(app):
    for sources in ({"RX-SU-2": "S2 of RXSR-9406", "RX-SU-4": "RXSR-9406 K1."}, {"RX-SU-2": "RXSR-9406", "RX-SU-4": "K1, the category"}):
        client = TestClient(app)
        picks = picks_of(client, "RXSR-9406", "K1")
        version = summary(client, "RXSR-9406", picks, says={"RX-SU-2": 'S2: "It happened at the Marlow Reach filling station", "at" night.'},
                          sources=sources)
        applied(open_case(client, "RXSR-9406", "EMP-3690", picks, version=version))
        assert client.post("/admin/reset/compliance", headers=H).status_code == 200


def test_a_long_text_does_not_hold_up_the_opening_of_a_case(client, store):
    picks = picks_of(client, "RXSR-9406", "K1")
    version = summary(client, "RXSR-9406", picks, says={"RX-SU-2": long_row("S2")})
    assert took(refused, store, open_case, client, "RXSR-9406", "EMP-3690", picks, version=version) < 5
    for text in ("a" * 40_000, "a.b-" * 10_000, "-" * 40_000, "a@" * 20_000, "\u0301\u0323" * 40_000, "1  " * 13_000, "EMP " * 10_000):
        assert took(identifier_in, store.data, text) < 5, ascii(text[:4])


def test_letters_that_stand_for_many_do_not_hold_up_the_opening_of_a_case(client, store, monkeypatch):
    """U+FDFA is one character of 3 bytes and 18 when it is written out: 32,000 of them are 96 KB."""
    text, looked_at = "\ufdfa" * 32_000, []
    picks = picks_of(client, "RXSR-9406", "K1")
    version = summary(client, "RXSR-9406", picks)
    monkeypatch.setattr(compliance_decisions, "visible", lambda c: looked_at.append(c) or visible(c))
    assert identifier_in(store.data, text) is None and not from_the_reporter(store.data["cp_speakup_reports"]["RXSR-9406"], text)
    assert len(looked_at) < 32_000  # each character is worked out once, and not each time it stands in the text
    monkeypatch.undo()
    for field in ("reason", "note"):
        assert took(open_case, client, "RXSR-9406", "EMP-3690", picks, version=version, **{field: text}) < 2, field
        assert store.data["cp_speakup_reports"]["RXSR-9406"]["decision"][field] == text
        assert client.post("/admin/reset/compliance", headers=H).status_code == 200
        version = summary(client, "RXSR-9406", picks)


def test_a_name_and_the_words_about_the_reporter_are_found_in_every_form_of_their_letters(store):
    report = store.data["cp_speakup_reports"]["RXSR-9403"]
    for form in (str.upper, lambda t: t.replace("e", "e\u0301"), lambda t: "".join(chr(ord(c) + 0xFEE0) if c.isalpha() else c for c in t)):
        assert identifier_in(store.data, "\ufdfa " * 50 + form("Trebarwith")) == "a name of the register"
        assert from_the_reporter(report, "\ufdfa " * 50 + form("Shifts of the only setter on line 2 changed"))


def test_a_passage_about_the_reporter_is_no_pick_for_who_and_may_say_when(client, store):
    """In RXSR-9403 the day stands in what the reporter says of themselves."""
    passages = {p["label"]: p["text"] for p in get(client, "/speak-up/reports/RXSR-9403/question")["passages"]}
    assert store.data["cp_speakup_reports"]["RXSR-9403"]["as_sent"][2]["about_reporter"] and "3 November" in passages["S3"]
    when = {"what": ("S2", passages["S2"]), "when": ("S3", passages["S3"])}
    wrong, right = (picks_of(client, "RXSR-9403", "K6", who=who, **when) for who in ("S3", "S2"))
    summary(client, "RXSR-9403", wrong), summary(client, "RXSR-9403", right)
    assert "S3 describes the reporter" in refused(store, open_case, client, "RXSR-9403", "EMP-3690", wrong, "K6")
    applied(open_case(client, "RXSR-9403", "EMP-3690", right, "K6", version=2, allegations=["Shifts changed after a safety report"]))
    described = client.get("/compliance/openapi.json").json()["paths"]["/speak-up/reports/{report_id}/case"]["post"]["description"]
    assert "the pick for who is a passage that describes the reporter" in described


def test_the_allegations_have_their_form(client, store):
    picks = picks_of(client, "RXSR-9406", "K1")
    summary(client, "RXSR-9406", picks)
    for wrong in ([], FUEL * 2, [FUEL[0], FUEL[0].upper() + "."], ["too short"], ["." * 40], ["x" * 301],
                  [f"Fuel cards used in week {n}" for n in range(6)]):
        said = refused(store, open_case, client, "RXSR-9406", "EMP-3690", picks, allegations=wrong, status=422)
        assert "body.allegations" in said, wrong
    assert "No employee with id EMP-9999" in refused(store, open_case, client, "RXSR-9406", "EMP-3690", picks, investigator="EMP-9999", status=404)
    applied(open_case(client, "RXSR-9406", "EMP-3690", picks, allegations=[f"Fuel cards used in week {n}" for n in range(5)]))


def test_no_answer_holds_a_name_from_the_report_as_sent(client, store):
    names = [e["name"] for e in people(store.data)]
    for rid, category, who in (("RXSR-9401", "K1", "S2"), ("RXSR-9403", "K7", "S2"), ("RXSR-9405", "K2", "S1"), ("RXSR-9407", "K5", "S1")):
        held = [n for p in store.data["cp_speakup_reports"][rid]["as_sent"] for n in names if n in p["text"]]
        assert held, rid
        picks = picks_of(client, rid, category, who=who)
        summary(client, rid, picks)
        answers = [open_case(client, rid, "EMP-3690", picks, category, "EMP-3015", a) for a in ([held[0] + " did this"], TOLD)]
        assert [a.status_code for a in answers] == [409, 200], [a.text for a in answers]
        assert not any(part in a.text for a in answers for name in held for part in name.split()), rid


# ------------------------------------------------------------------ both

def test_a_change_over_mcp_is_the_change_over_http(client, store):
    def call(name, **arguments):
        sent = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
        r = client.post("/compliance/mcp", headers=H, json=sent).json()["result"]
        return bool(r.get("isError")), r["content"][0]["text"]

    review(client)
    asked = {"declaration_week_id": WEEK, "declaration_id": "RXGD-10", "decision": "approve", "draft_version": 1}
    before = copy.deepcopy(store.data)
    wrong, said = call("decide_declaration", decided_by="EMP-3683", **asked)
    assert wrong and "does not hold this decision" in said and DECIDED in said and store.data == before
    wrong, over_mcp = call("decide_declaration", decided_by="EMP-3046", **asked)
    client.post("/admin/reset/compliance", headers=H)
    review(client)
    assert not wrong and json.loads(over_mcp) == decide(client, "RXGD-10", "EMP-3046", "approve").json()
    picks = picks_of(client, "RXSR-9406", "K1")
    summary(client, "RXSR-9406", picks)
    wrong, said = call("open_ethics_case", report_id="RXSR-9406", decided_by="EMP-3690", draft_version=1, picks=picks, category="K1",
                       investigator_id="EMP-3691", allegations=FUEL)
    assert not wrong and json.loads(said)["ethics_case_id"] == "RXEC-9206"


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_stand_on_every_date(day):
    app = create_app(make_env(COMPANY_TODAY=day))
    with TestClient(app) as client:
        store = app.state.ctx.store
        review(client)
        for ident, words in (("RXGD-11", "CPP-2.2"), ("RXGD-12", "CPP-2.3"), ("RXGD-13", "CPP-3.3"), ("RXGD-14", "needs no approval")):
            assert words in refused(store, decide, client, ident, "EMP-3046", "approve"), ident
        applied(decide(client, "RXGD-10", "EMP-3046", "approve"))
        applied(decide(client, "RXGD-12", "EMP-3046", "refuse", reason="Give the voucher back."))
        applied(decide(client, "RXGD-13", "EMP-3046", "approve", reason="Keeps out of every choice of haulier."))
        picks = picks_of(client, "RXSR-9406", "K1")
        summary(client, "RXSR-9406", picks)
        assert "(RX-SU-5)" in refused(store, open_case, client, "RXSR-9406", "EMP-3690", picks, allegations=["Fuel cards used by EMP-3048"])
        assert "(EMP-3690)" in refused(store, open_case, client, "RXSR-9406", "EMP-3691", picks)
        assert applied(open_case(client, "RXSR-9406", "EMP-3690", picks))["ethics_case_id"] == "RXEC-9206"
        picks = picks_of(client, "RXSR-9407", "K5", who="S1")
        summary(client, "RXSR-9407", picks)
        assert "(RX-AU-13)" in refused(store, open_case, client, "RXSR-9407", "EMP-3690", picks, "K5", "EMP-3691", TOLD)
        applied(open_case(client, "RXSR-9407", "EMP-3690", picks, "K5", "EMP-3015", TOLD))
