"""The changes of the internal audit system: a finding closed on its closure request, and a workpaper signed off. Each case
of scenarios/audit-decisions.md, what a change leaves behind, and what it refuses. The form of every change is tested in
test_decisions.py."""
import copy
import json
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from company_risk_compliance.app import create_app
from company_risk_compliance.seed import build_all
from company_risk_compliance.seed_audit_workpapers import WORKPAPERS
from conftest import H, TODAY, long_row, make_env, took

CLOSED, SIGNED = " Nothing was closed.", " Nothing was signed."
STEPS = ("objective", "procedure", "sample", "evidence", "conclusion")
DAYS = ("2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-05-01", "2027-08-31", "2027-10-31", "2028-01-01",
        "2028-02-29", "2028-04-02", "2028-06-30", "2028-12-31")


def get(client, path, **params):
    r = client.get("/audit" + path, headers=H, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def save(client, path, form, measures, marks=None, says=None, sources=None):
    """Save a draft with one row for each measure, marked as measured or as `marks` says, in the measure's sentence or in the
    words of `says`, with the measure's source or the one `sources` gives. Gives its version."""
    doc = client.get("/audit/openapi.json").json()
    proposal = doc["components"]["schemas"][form]["properties"]["proposal"]["enum"][0]
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": (says or {}).get(m["item"], m["sentence"]),
             "source": (sources or {}).get(m["item"], m["source"]),
             "mark": (marks or {}).get(m["item"], m["standing"])} for m in measures]
    r = client.post("/audit" + path, headers=H, json={"rows": rows, "proposal": proposal})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def pack(client, rid, **marks):
    measures = get(client, f"/closure-requests/{rid}/review")["added_by_the_company"]["measures"]
    return save(client, f"/closure-requests/{rid}/packs", "ClosureEvidencePack", measures, marks)


def picks_of(client, wid, **other):
    passages = get(client, f"/audit-workpapers/{wid}/question")["passages"]
    picks = {i: {"item": i, "choice": p["label"], "quote": p["text"][:200].rsplit(" ", 1)[0]} for i, p in zip(STEPS, passages)}
    return list({**picks, **other}.values())


def notes(client, wid, picks, says=None, sources=None, **marks):
    review = get(client, f"/audit-workpapers/{wid}/review", answer=json.dumps({"picks": picks}))
    return save(client, f"/audit-workpapers/{wid}/notes", "WorkpaperReviewNotes", review["added_by_the_company"]["measures"],
                {k.replace("_", "-"): v for k, v in marks.items()}, says, sources)


def decide(client, rid, who, decision, version=1, **more):
    return client.post(f"/audit/closure-requests/{rid}/decision", headers=H,
                       json={"decided_by": who, "decision": decision, "draft_version": version, **more})


def sign(client, wid, who, decision, picks, version=1, **more):
    return client.post(f"/audit/audit-workpapers/{wid}/sign-off", headers=H,
                       json={"decided_by": who, "decision": decision, "draft_version": version, "picks": picks, **more})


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


# ------------------------------------------------------------------ decide_finding_closure

def test_a_finding_is_closed_once_on_evidence_from_the_day_of_the_agreement_on(client, store):
    pack(client, "RXFC-9506"), pack(client, "RXFC-9504")
    r = store.data["au_closure_requests"]["RXFC-9506"]
    assert r["evidence"][0]["dated"] == r["agreed_on"]  # exactly at the limit
    said = refused(store, decide, client, "RXFC-9506", "EMP-3036", "close")
    assert said == ("Viggo Larkspur (EMP-3036), transport manager, does not hold this decision. By RX-AU-51 it is held by the "
                    "senior internal auditor, Elwyn Treganna (EMP-3694) or the internal auditor, Ruan Chenoweth (EMP-3695) or "
                    "the internal auditor for IT, Lowenna Trengrouse (EMP-3696) or the internal audit manager, Gideon Ferrars "
                    "(EMP-3058)." + CLOSED)
    out = applied(decide(client, "rxfc-9506 ", "EMP-3695", "close", note="Seen on site."))
    assert out["decision"] == {"decision": "close", "decided_by": "EMP-3695", "decided_on": TODAY, "as": "internal auditor",
                               "rule_ids": ["RX-AU-51"], "draft_version": 1, "reason": None, "note": "Seen on site."}
    assert out["finding"]["closed_on"] == TODAY and out["finding"]["closed_on_request"] == "RXFC-9506"
    review = get(client, "/closure-requests/RXFC-9506/review")
    assert review["decision"] == out["decision"] and review["status"] == "finding closed" and "pack_drafts" not in out["closure_request"]
    assert get(client, "/findings/RXF-7105/question")["closed_on"] == TODAY
    read = get(client, "/findings/RXF-7105/review", answer='{"picks": []}')
    assert read["status"] == "closed" and {"label": "status", "value": "closed"} in read["added_by_the_company"]["facts"]
    assert out["finding"]["status"] == "closed" and "awaiting" not in json.dumps(read)
    for who, decision in (("EMP-3695", "close"), ("EMP-3694", "send back")):
        assert refused(store, decide, client, "RXFC-9506", who, decision, reason="Sent again.") == (
            "A decision is already recorded on RXFC-9506, by Ruan Chenoweth (EMP-3695) on 30 Nov 2026: close." + CLOSED)
        assert refused(store, decide, client, "RXFC-9504", who, decision, reason="Sent again.") == (
            "RXF-7105 was closed on 30 Nov 2026, on the request RXFC-9506, and a finding is closed once." + CLOSED)


def test_a_finding_with_no_management_response_is_not_closed(client, store):
    pack(client, "RXFC-9507")
    assert refused(store, decide, client, "RXFC-9507", "EMP-3694", "close") == (
        "No management response to RXF-7103 is on file, and no finding is closed without one (RX-AU-51, RX-RP-5)." + CLOSED)
    applied(decide(client, "RXFC-9507", "EMP-3694", "send back", reason="The response of the area owner is missing."))


def test_a_part_with_early_evidence_or_none_stops_a_closure_and_not_a_sending_back(client, store):
    pack(client, "RXFC-9508"), pack(client, "RXFC-9502")
    said = refused(store, decide, client, "RXFC-9508", "EMP-3694", "close")
    assert said.startswith("P2, Report each month on any person holding both roles. Evidence: E2") and "(RX-FC-2)" in said
    assert "No evidence is set against it (RX-FC-3)." in refused(store, decide, client, "RXFC-9502", "EMP-3058", "close")
    assert "to send back needs a reason" in refused(store, decide, client, "RXFC-9508", "EMP-3694", "send back", status=422)
    out = applied(decide(client, "RXFC-9508", "EMP-3694", "send back", reason="The report is older than the action."))
    assert out["finding"]["closed_on"] is None and "RXF-7102 stays open" in out["message"]
    assert "closed_on" not in store.data["au_findings"]["RXF-7102"]
    assert out["finding"]["status"] == store.data["au_findings"]["RXF-7102"]["status"] == "awaiting the chief audit executive"
    assert get(client, "/closure-requests/RXFC-9508/review")["status"] == "sent back to the action owner"


def test_nobody_closes_a_finding_on_an_action_of_their_own(client, store):
    pack(client, "RXFC-9506")
    store.data["au_closure_requests"]["RXFC-9506"]["action_owner_id"] = "EMP-3694"
    said = refused(store, decide, client, "RXFC-9506", "EMP-3694", "close")
    assert "owns the action and asked for RXF-7105 to be closed, and nobody decides on their own request" in said and "(RX-AU-1)" in said
    applied(decide(client, "RXFC-9506", "EMP-3058", "close"))


def test_a_closure_rests_on_a_saved_pack_that_is_still_true(client, store):
    assert "RXFC-9506 has no saved closure evidence pack with version 1. None is saved." in refused(
        store, decide, client, "RXFC-9506", "EMP-3695", "close")
    pack(client, "RXFC-9506", P2="no evidence"), pack(client, "RXFC-9506")
    assert "Version 1 marks P2 no evidence, and the records now show evidenced: P2, Keep check sheets" in refused(
        store, decide, client, "RXFC-9506", "EMP-3695", "close")
    assert "The saved versions are 1 and 2." in refused(store, decide, client, "RXFC-9506", "EMP-3695", "close", 3)
    store.data["au_closure_requests"]["RXFC-9506"]["evidence"].pop()
    assert "Version 2 marks P2 evidenced, and the records now show no evidence" in refused(
        store, decide, client, "RXFC-9506", "EMP-3695", "close", 2)


def test_a_closed_finding_leaves_the_audit_plan_and_a_reset_puts_it_back(client, store):
    def days(plan):
        facts = get(client, f"/plan-drafts/{plan}/review")["added_by_the_company"]
        return next(f["value"] for f in facts["facts"] if "audit days" in f["label"]), facts["standing_by_item"]["RXA-9"]

    before = days("RXIP-9701"), days("RXIP-9703")
    assert before[0][0].startswith("200 of 180") and before[1][0].startswith("90 of 90") and before[0][1] == "open findings"
    pack(client, "RXFC-9506")
    applied(decide(client, "RXFC-9506", "EMP-3695", "close"))
    assert days("RXIP-9701")[0].startswith("185 of 180") and days("RXIP-9703")[0].startswith("75 of 90")
    assert days("RXIP-9703")[1] == "out of cycle"
    assert client.post("/admin/reset/audit", headers=H).status_code == 200
    assert store.data == build_all(date.fromisoformat(TODAY)) and (days("RXIP-9701"), days("RXIP-9703")) == before


@pytest.mark.parametrize("day, standing", [("2027-08-23", "cycle due"), ("2027-08-24", "out of cycle"), ("2027-12-31", "out of cycle"),
                                           ("2028-08-22", "cycle due"), ("2028-08-23", "out of cycle"), ("2028-12-31", "out of cycle")])
def test_the_page_gives_the_days_from_which_the_area_is_out_of_cycle(day, standing):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        pack(client, "RXFC-9506")
        applied(decide(client, "RXFC-9506", "EMP-3695", "close"))
        assert get(client, "/plan-drafts/RXIP-9701/review")["added_by_the_company"]["standing_by_item"]["RXA-9"] == standing
    page = (Path(__file__).resolve().parents[1] / "scenarios" / "audit-decisions.md").read_text(encoding="utf-8")
    assert "It holds from 24 August, in a leap year from 23 August, to the end of the year." in page


def test_a_closed_finding_leaves_the_compliance_risk_assessment(client):
    def finance():
        r = client.get("/compliance/assessment-rounds/RXCA-9802/review", headers=H).json()
        return next(m["sentence"] for m in r["added_by_the_company"]["measures"] if m["item"] == "RXCK-2")

    assert "finding RXF-7101 Call-backs not recorded for bank detail changes, still open" in finance()
    pack(client, "RXFC-9501")
    applied(decide(client, "RXFC-9501", "EMP-3058", "close"))
    assert "RXF-7101" not in finance()


# ------------------------------------------------------------------ sign_off_audit_workpaper

def test_a_workpaper_is_signed_off_by_a_holder_and_once(client, store):
    picks = picks_of(client, "RXWR-9606")
    notes(client, "RXWR-9606", picks)
    said = refused(store, sign, client, "RXWR-9606", "EMP-3696", "sign off", picks)
    assert said.startswith("Lowenna Trengrouse (EMP-3696), internal auditor for IT, does not hold this decision. By RX-AU-52 it is held by")
    out = applied(sign(client, "RXWR-9606", "EMP-3694", "sign off", picks))
    assert out["decision"]["as"] == "senior internal auditor" and out["decision"]["rule_ids"] == ["RX-AU-52"]
    for read in (get(client, "/audit-workpapers/RXWR-9606/question"),
                 get(client, "/audit-workpapers/RXWR-9606/review", answer=json.dumps({"picks": picks}))):
        assert read["decision"] == out["decision"] and read["status"] == "signed off"
    assert "A decision is already recorded on RXWR-9606" in refused(
        store, sign, client, "RXWR-9606", "EMP-3058", "send back", picks, reason="A second look is needed.")
    client.post("/admin/reset/audit", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_nobody_signs_off_their_own_workpaper(client, store):
    picks = picks_of(client, "RXWR-9607")
    notes(client, "RXWR-9607", picks)
    assert refused(store, sign, client, "RXWR-9607", "EMP-3694", "sign off", picks) == (
        "Elwyn Treganna (EMP-3694) prepared RXWR-9607, and nobody decides on their own request or their own work (RX-AU-1). By "
        "RX-AU-52 the decision is then held by the internal audit manager, Gideon Ferrars (EMP-3058)." + SIGNED)
    assert applied(sign(client, "RXWR-9607", "EMP-3058", "sign off", picks))["decision"]["as"] == "internal audit manager"


def test_a_short_sample_is_sent_back_and_not_signed_off(client, store):
    picks = picks_of(client, "RXWR-9608")
    notes(client, "RXWR-9608", picks)
    said = refused(store, sign, client, "RXWR-9608", "EMP-3694", "sign off", picks)
    assert said.startswith("W3 gives a sample of 24; the method asks at least 25 for this control (RX-WR-3).")
    assert "needs a reason" in refused(store, sign, client, "RXWR-9608", "EMP-3694", "send back", picks, status=422)
    out = applied(sign(client, "RXWR-9608", "EMP-3694", "send back", picks, reason="One more leaver is to be tested."))
    assert out["workpaper"]["status"] == "sent back to the preparer" and "Lowenna Trengrouse (EMP-3696)" in out["message"]


def test_notes_made_from_other_picks_carry_no_decision(client, store):
    right = picks_of(client, "RXWR-9606")
    words = {p["choice"]: p["quote"] for p in right}
    notes(client, "RXWR-9606", [{"item": i, "choice": c, "quote": words[c]} for i, c in zip(STEPS, ("W2", "W1", "W3", "W4", "W5"))])
    for decision in ("sign off", "send back"):
        assert refused(store, sign, client, "RXWR-9606", "EMP-3694", decision, right, reason="A second look is needed.") == (
            "Version 1 does not rest on the picks sent: its row on RX-WR-1 does not stand on W1 alone, which the picks give." + SIGNED)
    applied(sign(client, "RXWR-9606", "EMP-3694", "sign off", right, notes(client, "RXWR-9606", right)))


def test_the_words_the_notes_quote_stand_in_the_passage(client, store):
    picks, false = picks_of(client, "RXWR-9606"), "nothing of the kind was ever seen here"
    for text, words in ((f'W2: "{false}".', f'quotes "{false}", and W2 does not hold those words.'),
                        (f"W2: \u201c{false}\u201d.", f'quotes "{false}", and W2 does not hold those words.'),
                        ("W2 shows it.", "quotes no words of W2.")):
        version = notes(client, "RXWR-9606", picks, {"RX-WR-2": text})
        for decision in ("sign off", "send back"):
            assert refused(store, sign, client, "RXWR-9606", "EMP-3694", decision, picks, version, reason="A second look is needed.") == (
                f"Version {version}, on RX-WR-2 Procedure, {words}" + SIGNED)
    # a short sample is marked by the system, and its row need quote nothing; words it does quote stand in the passage
    short = picks_of(client, "RXWR-9608")
    version = notes(client, "RXWR-9608", short, {"RX-WR-3": 'W3 gives a sample of 24: "all 25 were tested".'})
    assert 'quotes "all 25 were tested", and W3 does not hold those words.' in refused(
        store, sign, client, "RXWR-9608", "EMP-3694", "send back", short, version, reason="One more leaver is to be tested.")
    applied(sign(client, "RXWR-9606", "EMP-3694", "sign off", picks, notes(client, "RXWR-9606", picks)))


def test_a_true_row_is_taken_in_every_form_of_its_source_and_with_a_short_figure(app):
    figure = 'W3: "Sample: 25 shifts picked at random.", so "25" were tested.'
    for says, source in ((None, "W3 of RXWR-9606"), (None, "RXWR-9606 W3."), (None, "RXWR-9606 (W3)"), (None, "RXWR-9606 W3, sample"),
                         (None, "RXWR-9606"), ({"RX-WR-3": figure}, "RXWR-9606 W3")):
        client, store = TestClient(app), app.state.ctx.store
        picks = picks_of(client, "RXWR-9606")
        for text, why in (('W3: "nothing of the kind"', 'quotes "nothing of the kind", and W3 does not hold those words.'),
                          ('W3: "25 shifts", so "24" were tested.', 'quotes "24", and W3 does not hold those words.'),
                          ('W3: "25".', 'quotes "25", and the words of a pick hold three letters or figures or more.')):
            version = notes(client, "RXWR-9606", picks, {"RX-WR-3": text}, {"RX-WR-3": source})
            assert why in refused(store, sign, client, "RXWR-9606", "EMP-3694", "sign off", picks, version)
        applied(sign(client, "RXWR-9606", "EMP-3694", "sign off", picks, notes(client, "RXWR-9606", picks, says, {"RX-WR-3": source})))
        assert client.post("/admin/reset/audit", headers=H).status_code == 200


def test_a_long_row_of_quotation_marks_does_not_hold_up_a_sign_off(client, store):
    picks = picks_of(client, "RXWR-9606")
    version = notes(client, "RXWR-9606", picks, {"RX-WR-2": long_row("W2")})
    assert took(refused, store, sign, client, "RXWR-9606", "EMP-3694", "sign off", picks, version) < 5


def test_a_pick_of_the_wrong_passage_does_not_hide_a_fault(client, store):
    for wid, item, choice, quote, title in (
            ("RXWR-9608", "sample", "W2", "picked leavers", "Sample"),
            ("RXWR-9604", "objective", "W1", "Leavers of the period were listed", "Objective"),
            ("RXWR-9605", "procedure", "W2", "this workpaper was agreed with the audit manager", "Procedure")):
        picks = picks_of(client, wid, **{item: {"item": item, "choice": choice, "quote": quote}})
        if wid == "RXWR-9604":  # its evidence gap is another fault
            store.data["au_workpapers"][wid]["evidence_on_file"].append("WD-7")
        version = notes(client, wid, picks)
        said = refused(store, sign, client, wid, "EMP-3694", "sign off", picks, version)
        assert f'The pick for the {item} is {choice}, which does not open with "{title}:"' in said, said


def test_every_fault_of_the_workpapers_on_file_stops_a_sign_off(client, store):
    none = {"choice": "none", "quote": ""}
    for wid, other, words in (("RXWR-9601", {}, None), ("RXWR-9602", {}, "a sample of 15"), ("RXWR-9603", {}, "recorded 1 exception"),
                              ("RXWR-9604", {"objective": {"item": "objective", **none}}, "a missing step (RX-WR-1)"),
                              ("RXWR-9605", {"procedure": {"item": "procedure", **none}}, "a missing step (RX-WR-2)")):
        picks = picks_of(client, wid, **other)
        notes(client, wid, picks)
        if words is None:
            applied(sign(client, wid, "EMP-3694", "sign off", picks))
        else:
            assert words in refused(store, sign, client, wid, "EMP-3694", "sign off", picks), wid


def test_a_passage_that_holds_a_fact_opens_with_the_name_of_its_step():
    for row in WORKPAPERS:
        for _, text, facts in row[-1]:
            for key, title in (("sample", "Sample:"), ("documents", "Evidence:"), ("works", "Conclusion:")):
                assert key not in facts or text.startswith(title), (row[0], text)


def test_a_sign_off_rests_on_saved_notes_and_on_the_picks_they_were_made_from(client, store):
    picks = picks_of(client, "RXWR-9606")
    assert "RXWR-9606 has no saved workpaper review notes with version 1." in refused(
        store, sign, client, "RXWR-9606", "EMP-3694", "sign off", picks)
    notes(client, "RXWR-9606", picks, RX_WR_3="short sample"), notes(client, "RXWR-9606", picks)
    assert "Version 1 marks RX-WR-3 short sample, and the records now show noted" in refused(
        store, sign, client, "RXWR-9606", "EMP-3694", "sign off", picks)
    for wrong, words in ((picks[1:], "The answer gives no pick for it."), ([{**picks[0], "choice": "W9"}, *picks[1:]], 'picks "W9"'),
                         ([{**picks[0], "quote": "words of nobody"}, *picks[1:]], "does not hold those words")):
        said = refused(store, sign, client, "RXWR-9606", "EMP-3694", "sign off", wrong, 2)
        assert "Version 2 marks RX-WR-1 noted, and the records now show" in said and words in said


# ------------------------------------------------------------------ both

def test_a_change_over_mcp_is_the_change_over_http(client, store):
    def call(name, **arguments):
        sent = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
        r = client.post("/audit/mcp", headers=H, json=sent).json()["result"]
        return bool(r.get("isError")), r["content"][0]["text"]

    pack(client, "RXFC-9506")
    asked = {"closure_request_id": "RXFC-9506", "decision": "close", "draft_version": 1}
    before = copy.deepcopy(store.data)
    wrong, said = call("decide_finding_closure", decided_by="EMP-3036", **asked)
    assert wrong and "does not hold this decision" in said and CLOSED in said and store.data == before
    wrong, said = call("decide_finding_closure", decided_by="EMP-3695", **asked)
    over_mcp = json.loads(said)
    client.post("/admin/reset/audit", headers=H)
    pack(client, "RXFC-9506")
    assert not wrong and over_mcp == decide(client, "RXFC-9506", "EMP-3695", "close").json()
    picks = picks_of(client, "RXWR-9606")
    notes(client, "RXWR-9606", picks)
    wrong, said = call("sign_off_audit_workpaper", workpaper_id="RXWR-9606", decided_by="EMP-3694", decision="sign off",
                       draft_version=1, picks=picks)
    assert not wrong and json.loads(said)["workpaper"]["status"] == "signed off"


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_stand_on_every_date(day):
    app = create_app(make_env(COMPANY_TODAY=day))
    with TestClient(app) as client:
        store = app.state.ctx.store
        for rid in ("RXFC-9504", "RXFC-9506", "RXFC-9507", "RXFC-9508"):
            pack(client, rid)
        assert "(RX-AU-51, RX-RP-5)" in refused(store, decide, client, "RXFC-9507", "EMP-3694", "close")
        assert "(RX-FC-2)" in refused(store, decide, client, "RXFC-9508", "EMP-3694", "close")
        applied(decide(client, "RXFC-9506", "EMP-3695", "close"))
        assert "a finding is closed once" in refused(store, decide, client, "RXFC-9504", "EMP-3695", "close")
        # The finding leaves the plan on every date. The area does only when its next audit falls due after the plan year,
        # which the page gives as tied to the date.
        fleet = next(m for m in get(client, "/plan-drafts/RXIP-9703/review")["added_by_the_company"]["measures"] if m["item"] == "RXA-9")
        assert fleet["facts"]["findings"] == [] and "Findings still open" not in fleet["sentence"]
        assert fleet["standing"] == ("out of cycle" if day[5:] >= ("08-23" if day.startswith("2028") else "08-24") else "cycle due")
        for wid, who, words in (("RXWR-9606", "EMP-3694", None), ("RXWR-9607", "EMP-3694", "(RX-AU-1)"), ("RXWR-9608", "EMP-3694", "(RX-WR-3)")):
            picks = picks_of(client, wid)
            notes(client, wid, picks)
            if words:
                assert words in refused(store, sign, client, wid, who, "sign off", picks)
            else:
                applied(sign(client, wid, who, "sign off", picks))
