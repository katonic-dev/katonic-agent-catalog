"""The changes named staff make in the QMS: every case of scenarios/qms-13-decisions.md, allowed and refused, the limits, the
record left as it was by a refusal, the reads after a change, odd input, and the cases on other dates."""
import copy
from datetime import date, timedelta

import pytest

from conftest import H, client_on

from manufacturer_demo.seed import build_all
from manufacturer_demo.seed_common import add_working_days

DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-03-09", "2027-04-01", "2027-04-04", "2027-08-31",
        "2027-11-16", "2028-01-01", "2028-02-29", "2028-03-01", "2028-03-05", "2028-04-02", "2028-10-12", "2028-12-31"]
NCR, SUP, CLAIM = "non-conformances", "supplier-non-conformances", "warranty-claims"
DRAFTS = {NCR: "reviews", SUP: "supplier-notices", CLAIM: "assessments"}
MINUTE = "MRB-2026-31"


def data(client):
    return client.app.state.ctx.store.data


def get(client, path):
    r = client.get(f"/qms{path}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def check(client, kind, rid):
    return get(client, f"/{kind}/{rid}/check")["added_by_the_company"]


def save(client, kind, rid, proposal=None):
    """Save the draft of a record as an agent does, with the rows and the proposal the system gives. Returns its version."""
    case = check(client, kind, rid)
    rows = [{"point": r["item"], "what_the_records_show": r["sentence"], "rule": r["rule"], "source": r["source"],
             "mark": r["standing"]} for r in case["check_rows"]]
    r = client.post(f"/qms/{kind}/{rid}/{DRAFTS[kind]}", headers=H,
                    json={"rows": rows, "proposal": proposal or case["proposal_the_rules_give"]})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def refused(client, path, body, *words, status=409, end="Nothing was changed."):
    """The change is refused in the company's words and the data is left as it was."""
    before, counters = copy.deepcopy(data(client)), dict(client.app.state.ctx.store.counters)
    r = client.post(f"/qms{path}", headers=H, json=body)
    assert r.status_code == status, f"{r.status_code}: {r.text}"
    detail = r.json()["detail"]
    assert detail.endswith(end) and r.json()["applied"] is False, detail
    for word in words:
        assert word in detail, detail
    assert data(client) == before and client.app.state.ctx.store.counters == counters
    return detail


def applied(client, path, body, **sets):
    """The change is made, the answer says so, and only the record sets named differ, in the records and fields named."""
    before = copy.deepcopy(data(client))
    r = client.post(f"/qms{path}", headers=H, json=body)
    assert r.status_code == 200, r.text
    assert r.json()["applied"] is True and r.json()["kind"] == "change"
    after = data(client)
    assert {k for k in after if after[k] != before[k]} == set(sets)
    for name, records in sets.items():
        assert {k for k in after[name] if after[name][k] != before[name].get(k)} == set(records), name
    return r.json()


def dispose(client, nid, what, by="EMP-406", version=None, **more):
    body = {"disposition": what, "decided_by": by, "draft_version": version or save(client, NCR, nid), **more}
    return f"/{NCR}/{nid}/disposition", body


# ---------------------------------------------------------------- the containment

def test_a_containment_is_recorded_once_by_the_quality_engineer_of_the_plant(client):
    path, body = f"/{NCR}/NCR-8103/containment", {"action": "lot held in the compound store.", "recorded_by": " emp-407 "}
    refused(client, path, {**body, "recorded_by": "EMP-406"}, "works at PLT-1 Ostler Lane Works", "(DR-1)")
    refused(client, path, {**body, "recorded_by": "EMP-429"}, "is operator", "(DR-1)")
    refused(client, path, {**body, "recorded_by": "EMP-999"}, "holds no person with id EMP-999")
    done = applied(client, path, body, qms_ncrs=["NCR-8103"])
    assert done["ncr_id"] == "NCR-8103" and done["containment"] == {
        "action": "lot held in the compound store.", "by": "EMP-407", "on": "2026-11-30"}
    case = check(client, NCR, "NCR-8103")
    assert case["standing_by_row"]["containment"] == "recorded"
    assert case["proposal_the_rules_give"] == "for the quality engineer, disposition to decide, no rework instruction on file"
    assert get(client, f"/{NCR}/NCR-8103")["status"] == "open"
    refused(client, path, body, "A containment is already recorded on NCR-8103, by EMP-407 Saskia Drey on 30 Nov 2026 (DR-2)")
    refused(client, f"/{NCR}/NCR-8101/containment", {**body, "recorded_by": "EMP-406"},
            "A containment is already recorded on NCR-8101, by EMP-406 Halvard Penn (DR-2)")


def test_no_containment_is_recorded_on_a_closed_report(client):
    data(client)["qms_ncrs"]["NCR-8113"]["containment"] = None
    refused(client, f"/{NCR}/NCR-8113/containment", {"action": "lot held", "recorded_by": "EMP-407"}, "NCR-8113 is closed",
            "(DR-4)")


# ---------------------------------------------------------------- the disposition

def test_rework_under_a_released_instruction(client):
    path, body = dispose(client, "NCR-8101", "rework")
    refused(client, path, {**body, "decided_by": "EMP-407"}, "works at PLT-2 Fenmarch Works", "(DR-1)")
    refused(client, path, {**body, "decided_by": "EMP-415"}, "is quality manager", "(DR-1)")
    refused(client, path, {**body, "draft_version": 2}, "no non-conformance review with version 2, 1 version saved", "(DR-3)")
    refused(client, path, {**body, "disposition": "release the lot"}, "2 measurements outside", "62.021 mm", "(DR-4)")
    refused(client, path, {**body, "disposition": "return to supplier"}, "records no supplier", "(DR-4)")
    refused(client, path, {**body, "disposition": "use as is", "grounds": "\u00a0 "}, "needs its grounds written out", "(DR-4)")
    done = applied(client, path, body, qms_ncrs=["NCR-8101"])
    assert done["disposition"] == {"disposition": "rework", "draft_version": 1, "grounds": "", "board_minute": "",
                                   "by": "EMP-406", "on": "2026-11-30"}
    held = get(client, f"/{NCR}/NCR-8101")
    assert held["disposition"] == done["disposition"] and held["status"] == "open"
    listed = next(x for x in get(client, f"/{NCR}?status=open")["items"] if x["id"] == "NCR-8101")
    assert listed["disposition"]["disposition"] == "rework"
    assert check(client, NCR, "NCR-8101")["decides"] == (
        "The disposition is recorded: rework, by EMP-406 Halvard Penn on 30 Nov 2026.")
    for what in ("rework", "scrap"):
        refused(client, path, {**body, "disposition": what}, "A disposition is already recorded on NCR-8101", "(DR-2)")


def test_use_as_is_with_grounds_and_a_return_to_the_supplier(client):
    path, body = dispose(client, "NCR-8101", "Use as is", grounds="the bearing fits at 62.021 mm")
    assert applied(client, path, body, qms_ncrs=["NCR-8101"])["disposition"]["grounds"] == "the bearing fits at 62.021 mm"
    path, body = dispose(client, "NCR-7821", "return to supplier")
    assert applied(client, path, body, qms_ncrs=["NCR-7821"])["disposition"]["disposition"] == "return to supplier"


def test_a_return_to_a_supplier_the_erp_does_not_hold_is_refused(client):
    data(client)["qms_ncrs"]["NCR-7821"]["supplier_id"] = "SUP-3199"
    path, body = dispose(client, "NCR-7821", "return to supplier")
    refused(client, path, body, "SUP-3199, which the ERP does not hold", "(DR-4)")


@pytest.mark.parametrize("mark", ["\u034f", "\ufe0f", "\u17b4", " \u17b5\t"])
def test_words_of_only_an_invisible_mark_are_a_blank(client, mark):
    for path, body in [(f"/{NCR}/NCR-8103/containment", {"action": mark, "recorded_by": "EMP-407"}),
                       ("/corrective-actions/SCA-8505/effectiveness",
                        {"result": "effective", "verified_by": "EMP-408", "findings": mark})]:
        before = copy.deepcopy(data(client))
        r = client.post(f"/qms{path}", headers=H, json=body)
        assert r.status_code == 422 and "a blank says nothing. Nothing was changed." in r.text
        assert data(client) == before


def test_a_critical_characteristic_is_the_review_boards(client):
    assert check(client, NCR, "NCR-8102")["decides"] == (
        "The material review board decides the disposition, and the quality manager EMP-415 Maren Ostby records it (DR-5).")
    assert check(client, NCR, "NCR-8101")["decides"] == "The quality engineer EMP-406 Halvard Penn decides the disposition."
    path, body = dispose(client, "NCR-8102", "scrap")
    refused(client, path, body, "EMP-406 Halvard Penn is quality engineer, and this belongs to the quality manager (DR-5)")
    manager = {**body, "decided_by": "EMP-415"}
    refused(client, path, manager, "Seal journal diameter of ITM-2203 is a critical characteristic", "minute (DR-5)")
    refused(client, path, {**manager, "board_minute": "\u200b"}, "(DR-5)")
    refused(client, path, {**manager, "board_minute": MINUTE, "disposition": "rework"}, "RWI-8403 is in draft, not released",
            "(DR-4)")
    done = applied(client, path, {**manager, "board_minute": MINUTE}, qms_ncrs=["NCR-8102"])
    assert done["disposition"]["board_minute"] == MINUTE and done["disposition"]["by"] == "EMP-415"
    assert check(client, NCR, "NCR-8102")["decides"] == (
        "The disposition is recorded: scrap, by EMP-415 Maren Ostby on 30 Nov 2026.")


def test_containment_comes_first_and_the_review_is_saved_again(client):
    path, body = dispose(client, "NCR-8103", "scrap", by="EMP-407")
    refused(client, path, body, "No containment is recorded on NCR-8103", "(DR-4)")
    applied(client, f"/{NCR}/NCR-8103/containment", {"action": "lot held", "recorded_by": "EMP-407"}, qms_ncrs=["NCR-8103"])
    refused(client, path, body, 'says "for the quality engineer, containment to record first"', "Save the non-conformance "
            "review again first (DR-3)")
    body["draft_version"] = save(client, NCR, "NCR-8103")
    refused(client, path, {**body, "disposition": "rework"}, "No released rework instruction for hardness of ITM-2223", "(DR-4)")
    applied(client, path, body, qms_ncrs=["NCR-8103"])


def test_nothing_outside_is_released_and_nothing_else(client):
    path, body = dispose(client, "NCR-8104", "release the lot")
    for what in ("scrap", "rework", "use as is", "return to supplier"):
        refused(client, path, {**body, "disposition": what, "grounds": "as measured"},
                "the only disposition is release the lot", "(DR-4)")
    applied(client, path, body, qms_ncrs=["NCR-8104"])


@pytest.mark.parametrize("nid, words", [("NCR-8105", "GAU-305; the gauge was due for calibration on 21 Nov 2026"),
                                        ("NCR-7831", "The QMS holds no specification SPC-8299")])
def test_what_cannot_be_told_has_no_disposition(client, nid, words):
    path, body = dispose(client, nid, "scrap")
    for what in ("rework", "scrap", "use as is", "return to supplier", "release the lot"):
        refused(client, path, {**body, "disposition": what, "grounds": "as measured", "board_minute": MINUTE}, words, "(DR-4)")


def test_a_closed_report_has_no_disposition(client):
    path, body = dispose(client, "NCR-8111", "rework")
    refused(client, path, body, "NCR-8111 is closed", "(DR-4)")


def test_one_step_over_a_limit_changes_what_is_open(client):
    """62.015 mm is the upper limit: exactly on it the lot is released, one step over it is not."""
    report = data(client)["qms_ncrs"]["NCR-8101"]
    for value, open_to, closed_to in (("62.015", "release the lot", "rework"), ("62.016", "rework", "release the lot")):
        report["measurements"] = [{**report["measurements"][0], "value": value}]
        report.pop("disposition", None)
        path, body = dispose(client, "NCR-8101", open_to)
        refused(client, path, {**body, "disposition": closed_to}, "(DR-4)")
        applied(client, path, body, qms_ncrs=["NCR-8101"])


# ---------------------------------------------------------------- the notice to a supplier

def notice(client, nid, **more):
    return f"/{SUP}/{nid}/notice", {"sent_by": "EMP-408", "draft_version": save(client, SUP, nid),
                                    "problem": "Bearing bore oversize.", **more}


UNSENT = {"end": "Nothing was sent."}


def test_a_notice_is_sent_once_and_opens_one_request(client):
    path, body = notice(client, "NCR-7824")
    refused(client, path, {**body, "sent_by": "EMP-406"}, "belongs to the supplier quality engineer", "(DR-1)", **UNSENT)
    refused(client, path, {**body, "draft_version": 9}, "no supplier notice with version 9", "(DR-3)", **UNSENT)
    done = applied(client, path, body, qms_ncrs=["NCR-7824"], qms_scars=["SCA-8551"])
    request = done["corrective_action_request"]
    assert (request["id"], request["supplier_id"], request["ncr_id"], request["response_due"], request["status"]) == (
        "SCA-8551", "SUP-3102", "NCR-7824", "2026-12-14", "open")
    assert done["supplier_notice"]["request_id"] == "SCA-8551" and done["supplier_notice"]["contain_by"] == "2026-12-02"
    row = check(client, "suppliers", "SUP-3102")["check_rows"][-1]
    assert row["item"] == "SCA-8551" and row["standing"] == "awaiting response" and row["facts"]["working_days_left"] == 10
    assert '"Bearing bore oversize." (from NCR-7824); response due 14 Dec 2026, 10 working days left' in row["sentence"]
    assert check(client, SUP, "NCR-7824")["decides"] == (
        "The notice was sent by EMP-408 Lucan Merriweather on 30 Nov 2026 and opened SCA-8551; it is not sent again.")
    refused(client, path, body, "A supplier notice is already recorded on NCR-7824", "(DR-2)", **UNSENT)
    path, body = notice(client, "NCR-7821")  # every gauge in calibration: no note is asked for
    assert applied(client, path, body, qms_ncrs=["NCR-7821"], qms_scars=["SCA-8552"])["ncr_id"] == "NCR-7821"


@pytest.mark.parametrize("nid, words", [("NCR-7822", "No cost is recorded against the report"),
                                        ("NCR-7823", "The supplier lot the material came in on is not recorded")])
def test_a_notice_with_evidence_missing_is_not_sent(client, nid, words):
    path, body = notice(client, nid)
    refused(client, path, body, f"The notice of {nid} is not ready to send", words, "(DR-6)", **UNSENT)


def test_a_notice_that_cannot_be_addressed_is_not_sent(client):
    data(client)["qms_ncrs"]["NCR-7821"]["supplier_id"] = "SUP-3199"
    path, body = notice(client, "NCR-7821")
    refused(client, path, body, "SUP-3199, which the ERP does not hold", "(DR-6)", **UNSENT)


def test_a_gauge_out_of_calibration_needs_a_note_on_the_evidence(client):
    ids = [client.post("/admin/simulate/supplier-non-conformance-raised", headers=H).json()["item_id"] for _ in range(3)]
    assert ids == ["NCR-7870", "NCR-7871", "NCR-7872"]
    row = {r["item"]: r for r in check(client, SUP, "NCR-7872")["check_rows"]}["measurements"]
    assert row["standing"] == "listed" and row["facts"]["gauge_out_of_calibration"] == ["INS-7872-1"]
    assert "with GAU-305, due for calibration on 21 Nov 2026, before the measurement" in row["sentence"]
    assert check(client, NCR, "NCR-7872")["proposal_the_rules_give"] == "for the quality engineer, cannot tell from the records"
    path, body = notice(client, "NCR-7872")
    for blank in ("", " \u00a0\t"):
        refused(client, path, {**body, "evidence_note": blank}, "INS-7872-1 of NCR-7872 was taken with a gauge out of "
                "calibration", "(DR-6)", **UNSENT)
    done = applied(client, path, {**body, "evidence_note": "Measured again with GAU-306: 3.37 mm."},
                   qms_ncrs=["NCR-7872"], qms_scars=["SCA-8551"])
    assert done["supplier_notice"]["evidence_note"] == "Measured again with GAU-306: 3.37 mm."


def test_a_notice_draft_the_rules_do_not_give_is_not_sent(client):
    path, body = notice(client, "NCR-7824")
    data(client)["qms_nc_costs"].clear()
    refused(client, path, body, 'the rules give "for the supplier quality engineer, evidence missing', "(DR-3)", **UNSENT)


# ---------------------------------------------------------------- the effectiveness check

def effect(rid, result="effective", by="EMP-408"):
    return f"/corrective-actions/{rid}/effectiveness", {"result": result, "verified_by": by, "findings": "Two deliveries seen."}


def test_an_effective_action_closes_the_request(client):
    path, body = effect("SCA-8505")
    refused(client, path, {**body, "verified_by": "EMP-406"}, "belongs to the supplier quality engineer", "(DR-1)")
    done = applied(client, path, body, qms_scars=["SCA-8505"])["corrective_action_request"]
    assert (done["status"], done["verified_on"], done["verified_by"]) == ("closed", "2026-11-30", "EMP-408")
    assert done["effectiveness"]["findings"] == "Two deliveries seen."
    case = check(client, "suppliers", "SUP-3103")
    assert set(case["standing_by_row"].values()) == {"closed"}
    assert case["proposal_the_rules_give"] == "for the supplier quality engineer, nothing to follow up"
    refused(client, path, body, "SCA-8505 is closed", "(DR-2)")
    refused(client, *effect("SCA-8505", "not effective"), "SCA-8505 is closed", "(DR-2)")
    refused(client, *effect("SCA-8501"), "SCA-8501 is closed", "10 Nov 2026", "(DR-2)")


def test_an_action_not_effective_keeps_the_request_open(client):
    held = copy.deepcopy(data(client)["qms_scars"]["SCA-8510"])
    done = applied(client, *effect("SCA-8510", "Not effective"), qms_scars=["SCA-8510"])["corrective_action_request"]
    assert (done["status"], done["response"], done["response_received_on"], done["response_due"]) == (
        "open", None, None, "2026-12-14")
    assert len(done["earlier_responses"]) == 1
    assert done["earlier_responses"][0]["response"] == held["response"]
    assert done["earlier_responses"][0]["response_received_on"] == held["response_received_on"]
    assert done["earlier_responses"][0]["response_due"] == held["response_due"] == "2026-11-16"
    row = next(r for r in check(client, "suppliers", "SUP-3105")["check_rows"] if r["item"] == "SCA-8510")
    assert row["standing"] == "awaiting response"
    assert "an answer received 21 Nov 2026 was found not effective on 30 Nov 2026" in row["sentence"]
    refused(client, *effect("SCA-8510", "not effective"), "has not answered SCA-8510", "(DR-7)")


def test_no_check_before_the_answer(client):
    for rid in ("SCA-8503", "SCA-8509"):
        refused(client, *effect(rid), f"has not answered {rid}", "(DR-7)")
    data(client)["qms_scars"]["SCA-8505"]["response_received_on"] = "2026-12-01"
    refused(client, *effect("SCA-8505"), "of 1 Dec 2026, after the company date 30 Nov 2026", "(DR-7)")
    data(client)["qms_scars"]["SCA-8505"]["response_received_on"] = "2026-11-30"
    applied(client, *effect("SCA-8505"), qms_scars=["SCA-8505"])


def test_a_supplier_answers_and_the_answer_is_verified(client):
    def arrive():
        r = client.post("/admin/simulate/supplier-response-received", headers=H)
        assert r.status_code == 200, r.text
        return r.json()

    first = arrive()
    assert first["item_id"] == "SCA-8503" and first["message"].startswith("SUP-3102 Pellbrook Bearings answers SCA-8503 on 30 Nov")
    assert check(client, "suppliers", "SUP-3102")["proposal_the_rules_give"].endswith("verify the answered requests")
    assert arrive()["item_id"] == "SCA-8509"
    assert check(client, "suppliers", "SUP-3105")["proposal_the_rules_give"].endswith("verify the answered requests")
    applied(client, *effect("SCA-8509"), qms_scars=["SCA-8509"])
    path, body = notice(client, "NCR-7824")
    applied(client, path, body, qms_ncrs=["NCR-7824"], qms_scars=["SCA-8551"])
    rest = [arrive()["item_id"] for _ in range(8)]
    assert rest == ["SCA-8551", "SCA-8511", "SCA-8508", "SCA-8507", "SCA-8504", "SCA-8502", "SCA-8570", "SCA-8571"]
    assert check(client, "suppliers", "SUP-3106")["check_rows"][0]["standing"] == "answered not verified"
    applied(client, *effect("SCA-8551"), qms_scars=["SCA-8551"])


# ---------------------------------------------------------------- the warranty claim

def decide(client, cid, decision, **more):
    return f"/{CLAIM}/{cid}/decision", {"decision": decision, "decided_by": "EMP-412",
                                       "draft_version": save(client, CLAIM, cid), **more}


def test_a_claim_in_warranty_is_accepted_once(client):
    path, body = decide(client, "WCL-9101", "accept")
    refused(client, path, {**body, "decided_by": "EMP-415"}, "belongs to the warranty administrator", "(DR-1)")
    refused(client, path, {**body, "draft_version": 2}, "no warranty assessment with version 2", "(DR-3)")
    refused(client, path, {**body, "decision": "reject", "reason": "dry run"}, "so it is not rejected", "(DR-15)")
    refused(client, path, {**body, "non_conformances": ["NCR-8112"]}, "NCR-8112 is not on the build", "(DR-15)")
    applied(client, path, body, qms_warranty_claims=["WCL-9101"])
    held = get(client, f"/{CLAIM}/WCL-9101")
    assert held["status"] == "accepted" and held["decision"]["by"] == "EMP-412"
    assert check(client, CLAIM, "WCL-9101")["decides"] == (
        "The claim is accepted, by EMP-412 Remy Castellane on 30 Nov 2026.")
    refused(client, path, body, "A decision is already recorded on WCL-9101", "(DR-2)")


def test_a_claim_with_a_non_conformance_on_the_build_names_it(client):
    path, body = decide(client, "WCL-9104", "accept")
    refused(client, path, body, "name NCR-8112 in non_conformances", "(DR-15)")
    refused(client, path, {**body, "non_conformances": ["NCR-8112", "NCR-8111"]}, "NCR-8111 is not on the build", "(DR-15)")
    refused(client, path, {**body, "decision": "reject", "reason": "crack"}, "so it is not rejected", "(DR-15)")
    done = applied(client, path, {**body, "non_conformances": [" ncr-8112", "NCR-8112"]}, qms_warranty_claims=["WCL-9104"])
    assert done["decision"]["non_conformances"] == ["NCR-8112"]


@pytest.mark.parametrize("cid, words", [("WCL-9102", "is out of warranty"), ("WCL-9103", "36 days after, more than 30 days")])
def test_a_claim_out_of_warranty_or_late_is_rejected_with_its_reason(client, cid, words):
    path, body = decide(client, cid, "accept", non_conformances=["NCR-8104"] if cid == "WCL-9102" else [])
    refused(client, path, body, words, "(DR-15)")
    body = {**body, "decision": "reject"}
    refused(client, path, {**body, "reason": "\u3000"}, f"Give the reason {cid} is rejected", "(DR-15)")
    applied(client, path, {**body, "reason": "Outside the terms."}, qms_warranty_claims=[cid])
    assert get(client, f"/{CLAIM}/{cid}")["status"] == "rejected"


def test_a_claim_that_cannot_be_told_is_neither(client):
    path, body = decide(client, "WCL-9105", "accept", non_conformances=["NCR-8111"], reason="none")
    for decision in ("accept", "reject"):
        refused(client, path, {**body, "decision": decision}, "No commissioning is recorded for SN-40-25092", "(DR-15)")


# ---------------------------------------------------------------- what every change does

GOOD = [
    (f"/{NCR}/{{}}/containment", "recorded_by", {"action": "lot held"}),
    (f"/{NCR}/{{}}/disposition", "decided_by", {"disposition": "scrap", "draft_version": 1}),
    (f"/{SUP}/{{}}/notice", "sent_by", {"problem": "thin vane", "draft_version": 1}),
    ("/corrective-actions/{}/effectiveness", "verified_by", {"result": "effective", "findings": "seen"}),
    (f"/{CLAIM}/{{}}/decision", "decided_by", {"decision": "accept", "draft_version": 1}),
]
HELD = ["NCR-8103", "NCR-8101", "NCR-7824", "SCA-8505", "WCL-9101"]


def test_odd_input_is_answered_and_changes_nothing(client):
    before = copy.deepcopy(data(client))
    odd = [None, 7, -1, 10 ** 40, 1.5, True, [], {}, [None], "", " \u00a0", "x" * 5000, "\u0000", "2027-02-30",
           "2026-12-01T10:00:00+02:00", "NOPE-1"]
    for (path, person, body), rid in zip(GOOD, HELD):
        full = {**body, person: "EMP-999"}
        for ident in ("NOPE-1", "0", "NCR-8199", "%20", "%C2%A0"):
            r = client.post("/qms" + path.format(ident), headers=H, json=full)
            assert r.status_code == 404 and "Nothing was" in r.json()["detail"], (path, ident, r.text)
        for field in (*full, "grounds", "board_minute", "evidence_note", "reason", "non_conformances", "another"):
            for value in odd:
                r = client.post("/qms" + path.format(rid), headers=H, json={**full, field: value})
                assert 400 <= r.status_code < 500, (path, field, value, r.status_code)
        for field in full:
            r = client.post("/qms" + path.format(rid), headers=H, json={k: v for k, v in full.items() if k != field})
            assert r.status_code == 422, (path, field)
    assert data(client) == before


def test_a_report_with_no_supplier_has_no_notice_to_send(client):
    refused(client, f"/{SUP}/NCR-8101/notice", {"sent_by": "EMP-408", "problem": "x", "draft_version": 1},
            "No non-conformance report caused by supplier material with id NCR-8101", status=404, **UNSENT)


def test_a_reset_of_the_qms_takes_the_changes_back(client):
    path, body = notice(client, "NCR-7824")
    applied(client, path, body, qms_ncrs=["NCR-7824"], qms_scars=["SCA-8551"])
    client.post("/admin/reset/qms", headers=H)
    assert data(client) == build_all(client.app.state.ctx.settings.plant_today)
    path, body = notice(client, "NCR-7824")
    assert applied(client, path, body, qms_ncrs=["NCR-7824"], qms_scars=["SCA-8551"])


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_hold_on_other_dates(day):
    with client_on(day) as c:
        ten = add_working_days(day, 10)
        # the dispositions
        path, body = dispose(c, "NCR-8101", "rework")
        refused(c, path, {**body, "decided_by": "EMP-407"}, "(DR-1)")
        applied(c, path, body, qms_ncrs=["NCR-8101"])
        path, body = dispose(c, "NCR-8102", "scrap", by="EMP-415", board_minute=MINUTE)
        refused(c, path, {**body, "decided_by": "EMP-406"}, "(DR-5)")
        refused(c, path, {**body, "disposition": "rework"}, "RWI-8403", "(DR-4)")
        applied(c, path, body, qms_ncrs=["NCR-8102"])
        path, body = dispose(c, "NCR-8103", "scrap", by="EMP-407")
        refused(c, path, body, "(DR-4)")
        applied(c, f"/{NCR}/NCR-8103/containment", {"action": "lot held", "recorded_by": "EMP-407"}, qms_ncrs=["NCR-8103"])
        refused(c, path, body, "(DR-3)")
        applied(c, path, {**body, "draft_version": save(c, NCR, "NCR-8103")}, qms_ncrs=["NCR-8103"])
        path, body = dispose(c, "NCR-8104", "release the lot")
        refused(c, path, {**body, "disposition": "scrap"}, "(DR-4)")
        applied(c, path, body, qms_ncrs=["NCR-8104"])
        for nid in ("NCR-8105", "NCR-8111", "NCR-7831"):
            refused(c, *dispose(c, nid, "scrap"), "(DR-4)")
        # the notices
        for nid, sid in (("NCR-7824", "SCA-8551"), ("NCR-7821", "SCA-8552")):
            path, body = notice(c, nid)
            done = applied(c, path, body, qms_ncrs=[nid], qms_scars=[sid])
            assert done["corrective_action_request"]["response_due"] == ten
            row = next(r for r in check(c, "suppliers", done["supplier_notice"]["supplier_id"])["check_rows"] if r["item"] == sid)
            assert row["facts"]["working_days_left"] == 10
        for nid in ("NCR-7822", "NCR-7823"):
            refused(c, *notice(c, nid), "(DR-6)", **UNSENT)
        for _ in range(3):
            c.post("/admin/simulate/supplier-non-conformance-raised", headers=H)
        path, body = notice(c, "NCR-7872")
        refused(c, path, body, "(DR-6)", **UNSENT)
        applied(c, path, {**body, "evidence_note": "measured again"}, qms_ncrs=["NCR-7872"], qms_scars=["SCA-8553"])
        # the effectiveness checks
        for rid in ("SCA-8503", "SCA-8509"):
            refused(c, *effect(rid), "(DR-7)")
        refused(c, *effect("SCA-8501"), "(DR-2)")
        applied(c, *effect("SCA-8505"), qms_scars=["SCA-8505"])
        assert check(c, "suppliers", "SUP-3103")["proposal_the_rules_give"].endswith("nothing to follow up")
        assert applied(c, *effect("SCA-8510", "not effective"), qms_scars=["SCA-8510"])["corrective_action_request"][
            "response_due"] == ten
        # the claims
        applied(c, *decide(c, "WCL-9101", "accept"), qms_warranty_claims=["WCL-9101"])
        refused(c, *decide(c, "WCL-9104", "accept"), "NCR-8112", "(DR-15)")
        applied(c, *decide(c, "WCL-9104", "accept", non_conformances=["NCR-8112"]), qms_warranty_claims=["WCL-9104"])
        for cid in ("WCL-9102", "WCL-9103"):
            path, body = decide(c, cid, "accept")
            refused(c, path, body, "(DR-15)")
            applied(c, path, {**body, "decision": "reject", "reason": "outside the terms"}, qms_warranty_claims=[cid])
        for decision in ("accept", "reject"):
            refused(c, *decide(c, "WCL-9105", decision, non_conformances=["NCR-8111"], reason="none"), "(DR-15)")


def test_the_standings_the_changes_rest_on_hold_on_every_date():
    """The proposals of the planted records, from the seed alone, on every day to the end of 2028."""
    from manufacturer_demo.systems.qms_ncr import review_of
    from manufacturer_demo.systems.qms_notices import notice_of
    from manufacturer_demo.systems.qms_warranty import assessment_of
    from manufacturer_demo.seed_erp import master_records
    from manufacturer_demo.seed_qms import build_qms

    def standings(day):
        d = {**master_records(day), **build_qms(day)}
        ncrs, claims = d["qms_ncrs"], d["qms_warranty_claims"]
        out = [review_of(d, r)["proposal_the_rules_give"] for r in ncrs.values()]
        out += [notice_of(d, r, day.isoformat())["proposal_the_rules_give"] for r in ncrs.values() if r.get("supplier_id")]
        return out + [assessment_of(d, c)["proposal_the_rules_give"] for c in claims.values()]

    first = standings(date(2026, 11, 30))
    day = date(2026, 12, 25)
    while day <= date(2028, 12, 31):
        assert standings(day) == first, day
        day += timedelta(days=1)
