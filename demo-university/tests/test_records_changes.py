"""The changes of the records system, held to the Decisions part of its scenario page: the extension decision, the module
registration decision, the sponsor report and the mark change, with the arrival of evidence between them."""
import copy
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from uni_demo.app import create_app
from uni_demo.seed import build_all
from uni_demo.seed_common import MERIDIA_HOLIDAYS, long_date

BLANKS = ["", "   ", "\t\n", "\u00a0", "\u200b \ufeff", "\u3164", "\u2800 \u115f\u1160", "\uffa0", "\u0301 \ufe0f"]
# Every kind of day: a month end, 1 January, weekends, public holidays, 29 February, the first days of April, term ends.
DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-01-31", "2027-03-09", "2027-04-01", "2027-04-04", "2027-06-22",
         "2027-10-12", "2027-11-16", "2027-11-30", "2028-02-29", "2028-03-01", "2028-04-02", "2028-07-15", "2028-12-31"]
ARRIVAL = "/admin/simulate/extension-evidence-received"


class Records:
    """The calls of the four changes, each with what a correct call holds, so that a test says only what differs."""

    def __init__(self, client, store):
        self.c, self.st = client, store

    def get(self, path):
        r = self.c.get("/records" + path, headers=H)
        assert r.status_code == 200, r.text
        return r.json()

    def post(self, path, body):
        return self.c.post("/records" + path, headers=H, json=body)

    def save(self, base, drafts, proposal, wrong=()):
        """Save the draft an agent would: one row for each measure, its mark the standing, except the marks in wrong."""
        measures = self.get(f"{base}/review")["added_by_the_university"]["measures"]
        rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
                 "mark": dict(wrong).get(m["item"], m["standing"])} for m in measures]
        r = self.post(f"{base}/{drafts}", {"rows": rows, "proposal": proposal})
        assert r.status_code == 200, r.text
        return r.json()["draft"]["version"]

    def review_extension(self, ident, **wrong):
        return self.save(f"/extensions/requests/{ident}", "reviews", "for the extensions officer, every rule met",
                         {k.replace("_", "-"): v for k, v in wrong.items()})

    def check_registration(self, ident, **wrong):
        return self.save(f"/registration/requests/{ident}", "checks", "for the registry officer, a mark to confirm",
                         {k.replace("_", "-"): v for k, v in wrong.items()})

    def extension(self, ident, **body):
        return self.post(f"/extensions/requests/{ident}/decision", {"draft_version": 1, "decided_by": "STF-405", **body})

    def registration(self, ident, **body):
        return self.post(f"/registration/requests/{ident}/decision",
                         {"draft_version": 1, "decided_by": "STF-415", **body})

    def report(self, ident, **body):
        return self.post(f"/sponsorship/events/{ident}/report",
                         {"authority_reference": "IMA-20417", "reported_by": "STF-416", **body})

    def mark(self, board, module, student, **body):
        return self.post(f"/exam-boards/{board}/modules/{module}/changes/{student}/decision",
                         {"decision": "accept", "reason": "The script was read again.", "decided_by": "STF-429", **body})

    def standings(self, path):
        return self.get(path)["added_by_the_university"]["standing_by_item"]


@pytest.fixture()
def rec(app):
    with TestClient(app) as client:
        yield Records(client, app.state.ctx.store)


def refused(rec, call, status=409, *words, ending="Nothing was changed."):
    """Make the call, and check that it is refused with these words and that no record is any different."""
    before = copy.deepcopy(rec.st.data)
    counters = dict(rec.st.counters)
    r = call()
    assert r.status_code == status, r.text
    body = r.json()
    assert body["applied"] is False and body["detail"].endswith(ending), body
    for w in words:
        assert w in body["detail"], (w, body["detail"])
    assert rec.st.data == before and rec.st.counters == counters
    return body["detail"]


def done(r):
    assert r.status_code == 200, r.text
    assert r.json()["applied"] is True and r.json()["kind"] == "change"
    return r.json()


# ------------------------------------------------------------------ 1 the extension decision
def test_exr_5401_is_not_refused_and_is_granted_for_exactly_the_most_once(rec):
    rec.review_extension("EXR-5401")
    refused(rec, lambda: rec.extension("EXR-5401", decision="refuse", reason="Too long."), 409, "RDR-5",
            "every rule EX-1 to EX-6 is met")
    refused(rec, lambda: rec.extension("EXR-5401", decision="ask_for_evidence"), 409, "No evidence is missing")
    refused(rec, lambda: rec.extension("EXR-5401", decision="grant", days_granted=8), 409, "EX-3", "RDR-4")
    body = done(rec.extension("exr-5401 ", decision="grant", days_granted=7))
    assert body["message"] == ("EXR-5401 is granted for 7 days, to 7 Dec 2026, by STF-405 Wenna Thorley on 30 Nov 2026.")
    held = rec.get("/extensions/requests/EXR-5401/review")
    assert held["status"] == "granted" and held["decision"]["days_granted"] == 7
    assert held["decision"]["new_deadline"] == "2026-12-07" and held["decision"]["by"] == "STF-405"
    assert held["added_by_the_university"]["assessment"]["deadline"] == TODAY  # everyone else's deadline stays
    for again in ({"decision": "grant", "days_granted": 1}, {"decision": "refuse", "reason": "x"},
                  {"decision": "ask_for_evidence"}):
        refused(rec, lambda: rec.extension("EXR-5401", **again), 409, "EXR-5401 was granted by STF-405 Wenna Thorley")


def test_exr_5402_more_than_the_most_is_refused_and_the_most_is_granted(rec):
    rec.review_extension("EXR-5402")
    refused(rec, lambda: rec.extension("EXR-5402", decision="grant", days_granted=10), 409,
            "EX-3: 10 days is 3 days more than the most of 7 days.")
    refused(rec, lambda: rec.extension("EXR-5402", decision="grant", days_granted=8), 409, "1 day more")
    assert "12 Dec 2026" in done(rec.extension("EXR-5402", decision="grant", days_granted=7))["message"]


def test_exr_5403_the_evidence_is_asked_for_once_arrives_and_the_request_is_granted(rec):
    rec.review_extension("EXR-5403")
    refused(rec, lambda: rec.extension("EXR-5403", decision="grant", days_granted=5), 409, "EX-5", "a medical note")
    refused(rec, lambda: rec.extension("EXR-5403", decision="refuse", reason="No note."), 409, "RDR-5", "is asked for")
    body = done(rec.extension("EXR-5403", decision="Ask for evidence"))
    assert body["extension_request"]["status"] == "waiting for evidence" and "decision" not in body["extension_request"]
    refused(rec, lambda: rec.extension("EXR-5403", decision="ask_for_evidence"), 409, "was asked for", "done once")
    assert rec.c.post(ARRIVAL, headers=H).json()["item_id"] == "EXR-5403"
    assert rec.get("/extensions/requests/EXR-5403/review")["status"] == "received, awaiting a decision"
    refused(rec, lambda: rec.extension("EXR-5403", decision="grant", days_granted=5), 409,
            "Version 1 marks EX-5 missing; the records show met.")
    assert rec.review_extension("EXR-5403") == 2
    refused(rec, lambda: rec.extension("EXR-5403", decision="ask_for_evidence", draft_version=2), 409, "No evidence")
    refused(rec, lambda: rec.extension("EXR-5403", decision="grant", days_granted=6, draft_version=2), 409,
            "RDR-4: 6 days is more than the 5 days")
    done(rec.extension("EXR-5403", decision="grant", days_granted=5, draft_version=2))


def test_exr_5404_an_examination_is_not_extended_and_is_refused(rec):
    rec.review_extension("EXR-5404")
    refused(rec, lambda: rec.extension("EXR-5404", decision="grant", days_granted=5), 409, "EX-2", "examination")
    held = done(rec.extension("EXR-5404", decision="refuse", reason=" An examination. "))["extension_request"]
    assert held["status"] == "refused" and held["decision"]["rests_on"] == ["EX-2"]
    assert held["decision"]["reason"] == "An examination."
    refused(rec, lambda: rec.extension("EXR-5404", decision="refuse", reason="x"), 409, "EXR-5404 was refused by STF-405")


def test_exr_5405_unlisted_grounds_need_a_reason_and_the_brief_drops_the_request(rec):
    rec.review_extension("EXR-5405")
    for blank in BLANKS:
        refused(rec, lambda: rec.extension("EXR-5405", decision="grant", days_granted=6, reason=blank), 409, "RDR-4",
                "caring responsibilities")
    assert rec.standings("/advising/ADA-7904/review")["ADB-4"] == "requests open"
    assert "12 Dec 2026" in done(rec.extension("EXR-5405", decision="grant", days_granted=6,
                                               reason="The student cares for a parent."))["message"]
    assert rec.standings("/advising/ADA-7904/review")["ADB-4"] == "none open"


def deadlines_of_ada_7904(rec):
    return next(m for m in rec.get("/advising/ADA-7904/review")["added_by_the_university"]["measures"] if m["item"] == "ADB-2")


def test_a_granted_extension_gives_the_advising_brief_its_new_deadline(rec):
    start = deadlines_of_ada_7904(rec)
    assert start["sentence"] == "Source analysis essay (MOD-307) due 6 Dec 2026, 4 days after the appointment."
    rec.review_extension("EXR-5405")
    done(rec.extension("EXR-5405", decision="grant", days_granted=6, reason="The student cares for a parent."))
    row = deadlines_of_ada_7904(rec)
    assert row["standing"] == "deadlines due" and row["source"] == start["source"] + ", EXR-5405"
    assert row["sentence"] == ("Source analysis essay (MOD-307) due 12 Dec 2026, extended from 6 Dec 2026 on EXR-5405, "
                               "10 days after the appointment.")


def test_a_refused_extension_leaves_the_deadline_of_the_advising_brief(rec):
    start = deadlines_of_ada_7904(rec)
    rec.review_extension("EXR-5405")
    done(rec.extension("EXR-5405", decision="refuse", reason="Not enough shown."))
    assert deadlines_of_ada_7904(rec) == start


def test_a_reason_that_cannot_be_stored_grants_nothing_and_the_request_can_be_read(rec):
    rec.review_extension("EXR-5401")
    body = {"decision": "grant", "days_granted": 7, "draft_version": 1, "decided_by": "STF-405", "reason": "ok \ud83d"}
    refused(rec, lambda: rec.c.post("/records/extensions/requests/EXR-5401/decision",
                                    headers={**H, "Content-Type": "application/json"}, content=json.dumps(body)),
            422, "reason holds a character that cannot be stored")
    assert rec.get("/extensions/requests/EXR-5401/review")["status"] == "received, awaiting a decision"


def test_unlisted_grounds_may_be_refused_with_a_reason(rec):
    rec.review_extension("EXR-5405")
    assert done(rec.extension("EXR-5405", decision="refuse", reason="Not enough shown."))[
        "extension_request"]["decision"]["rests_on"] == ["EX-4"]


def test_a_granted_extension_stops_a_second_one_on_the_same_assessment(rec):
    rec.review_extension("EXR-5401")
    done(rec.extension("EXR-5401", decision="grant", days_granted=3))
    held = rec.st.data["rc_extension_requests"]
    held["EXR-5490"] = {**build_all(date.fromisoformat(TODAY))["rc_extension_requests"]["EXR-5401"], "id": "EXR-5490"}
    rec.review_extension("EXR-5490")
    refused(rec, lambda: rec.extension("EXR-5490", decision="grant", days_granted=3), 409, "EX-6", "granted on EXR-5401")


def test_a_late_request_is_not_granted(rec):
    rec.st.data["rc_extension_requests"]["EXR-5401"]["made_at"] = "2026-12-01T09:40"
    rec.review_extension("EXR-5401")
    refused(rec, lambda: rec.extension("EXR-5401", decision="grant", days_granted=1), 409, "EX-1", "1 day after the deadline")


# ------------------------------------------------------------------ 6 the module registration decision
def test_mrq_6601_is_registered_in_a_place_and_the_hold_is_named(rec):
    rec.check_registration("MRQ-6601")
    body = done(rec.registration("MRQ-6601", decision="register"))
    assert body["offering"]["registered"] == 39 and "39 of 40 places" in body["message"]
    assert "a tuition payment overdue" in body["message"] and len(body["holds_on_the_record"]) == 1
    assert rec.st.data["rc_module_history"]["history of STU-24003"]["registered"] == ["MOD-303", "MOD-309"]
    review = rec.get("/registration/requests/MRQ-6601/review")
    assert review["status"] == "registered" and review["decision"]["by"] == "STF-415"
    assert review["added_by_the_university"]["standing_by_item"] == {"MOD-302": "held", "MRR-2": "no clash",
                                                                     "MRR-3": "places left"}
    refused(rec, lambda: rec.registration("MRQ-6601", decision="register"), 409, "MRQ-6601 was registered by STF-415")
    refused(rec, lambda: rec.registration("MRQ-6601", decision="refuse", reason="x"), 409, "done once")
    assert rec.st.data["rc_module_offerings"]["spring offering of MOD-309"]["registered"] == 39


def test_mrq_6604_takes_the_last_place_and_mrq_6603_reads_full(rec):
    for ident in ("MRQ-6603", "MRQ-6604"):
        rec.check_registration(ident)
    refused(rec, lambda: rec.registration("MRQ-6604", decision="refuse", reason="x"), 409, "every rule MRR-1 to MRR-3 is met")
    body = done(rec.registration("MRQ-6604", decision="register"))
    assert "30 of 30 places" in body["message"] and body["holds_on_the_record"] == []
    assert rec.standings("/registration/requests/MRQ-6603/review")["MRR-3"] == "full"
    assert rec.standings("/registration/requests/MRQ-6604/review")["MRR-3"] == "places left"
    refused(rec, lambda: rec.registration("MRQ-6603", decision="refuse", reason="x"), 409,
            "Version 1 marks MRR-3 places left; the records show full.")
    rec.check_registration("MRQ-6603")
    done(rec.registration("MRQ-6603", decision="refuse", reason="The module is full.", draft_version=2))


def test_mrq_6602_is_refused_on_both_rules_and_takes_no_place(rec):
    rec.check_registration("MRQ-6602")
    refused(rec, lambda: rec.registration("MRQ-6602", decision="register"), 409, "MRR-1", "MRR-2")
    held = done(rec.registration("MRQ-6602", decision="refuse", reason="Not passed."))
    assert held["request"]["decision"]["rests_on"] == ["MOD-302", "MRR-2"] and held["request"]["status"] == "refused"
    assert held["offering"]["registered"] == 38


def test_mrq_6603_waits_for_the_mark_and_mrq_6605_is_not_registered(rec):
    for ident in ("MRQ-6603", "MRQ-6605"):
        rec.check_registration(ident)
    refused(rec, lambda: rec.registration("MRQ-6603", decision="register"), 409, "not yet confirmed")
    refused(rec, lambda: rec.registration("MRQ-6603", decision="refuse", reason="x"), 409, "RDR-5", "not yet confirmed")
    refused(rec, lambda: rec.registration("MRQ-6605", decision="register"), 409, "MOD-312", "no place is left")


def test_a_second_module_is_measured_against_the_one_just_taken(rec):
    """MOD-310 is on day 2 from 09:00 to 11:00 and MOD-309 on day 2 from 10:00."""
    requests = rec.st.data["rc_registration_requests"]
    requests["MRQ-6690"] = {**requests["MRQ-6601"], "id": "MRQ-6690", "module_id": "MOD-310"}
    assert rec.standings("/registration/requests/MRQ-6690/review")["MRR-2"] == "no clash"
    rec.check_registration("MRQ-6601")
    done(rec.registration("MRQ-6601", decision="register"))
    rec.check_registration("MRQ-6690")
    refused(rec, lambda: rec.registration("MRQ-6690", decision="register"), 409, "MRR-2", "overlaps MOD-309")
    # a second request for the module the student holds is a clash with itself
    requests["MRQ-6691"] = {**requests["MRQ-6690"], "id": "MRQ-6691", "module_id": "MOD-309", "check_drafts": []}
    rec.check_registration("MRQ-6691")
    refused(rec, lambda: rec.registration("MRQ-6691", decision="register"), 409, "MRR-2")


def test_a_student_without_results_or_modules_can_be_registered(rec):
    requests = rec.st.data["rc_registration_requests"]
    requests["MRQ-6692"] = {**requests["MRQ-6601"], "id": "MRQ-6692", "student_id": "STU-24010", "module_id": "MOD-310"}
    rec.check_registration("MRQ-6692")
    done(rec.registration("MRQ-6692", decision="register"))
    assert rec.st.data["rc_module_history"]["history of STU-24010"]["registered"] == ["MOD-310"]


# ------------------------------------------------------------------ 11 the sponsor report
def test_the_reports_in_time_the_late_one_and_the_ones_not_recorded(rec):
    nothing = "Nothing was recorded."
    for ident in ("SPE-7031", "SPE-7011"):
        refused(rec, lambda: rec.report(ident, late_reason="x"), 409, "is in time", ending=nothing)
        body = done(rec.report(ident))
        assert body["standing"] == "reported" and body["event"]["reported_on"] == TODAY
        refused(rec, lambda: rec.report(ident), 409, f"{ident} was reported by STF-416", ending=nothing)
    assert rec.standings("/sponsorship/reviews/SPS-7003/review") == {"SPE-7031": "reported"}
    for blank in BLANKS:
        refused(rec, lambda: rec.report("SPE-7012", late_reason=blank), 409, "25 Nov 2026", "RDR-7", ending=nothing)
    assert done(rec.report("SPE-7012", late_reason="The form came back."))["standing"] == "reported late"
    review = rec.get("/sponsorship/reviews/SPS-7001/review")["added_by_the_university"]
    assert review["standing_by_item"] == {"SPE-7011": "reported", "SPE-7012": "reported late", "SPE-7013": "not reportable"}
    late = review["measures"][1]["facts"]["report"]
    assert late["late_reason"] == "The form came back." and late["authority_reference"] == "IMA-20417"
    refused(rec, lambda: rec.report("SPE-7013"), 409, "SPD-3", ending=nothing)
    refused(rec, lambda: rec.report("SPE-7022"), 409, "SPD-4", ending=nothing)
    refused(rec, lambda: rec.report("SPE-7021"), 409, "reported already", "25 Nov 2026", ending=nothing)
    for blank in BLANKS:
        refused(rec, lambda: rec.report("SPE-7041", authority_reference=blank), 422, "authority_reference", ending=nothing)


def test_the_day_after_the_deadline_is_late(rec):
    event = rec.st.data["rc_sponsor_events"]["SPE-7031"]
    event["takes_effect_on"] = "2026-11-12"  # one working day earlier: 16 Nov 2026 is a public holiday
    refused(rec, lambda: rec.report("SPE-7031"), 409, "27 Nov 2026", ending="Nothing was recorded.")
    assert done(rec.report("SPE-7031", late_reason="Missed."))["standing"] == "reported late"


# ------------------------------------------------------------------ 14 the mark change
MOD_301 = ("EXB-6703", "MOD-301", "STU-24011")


def test_the_moderator_accepts_and_every_module_of_the_board_is_ready(rec):
    refused(rec, lambda: rec.mark(*MOD_301, decided_by="STF-421"), 409, "STF-421 Dr Annika Sollis made the change", "RDR-8")
    refused(rec, lambda: rec.mark(*MOD_301, decided_by="STF-423"), 409, "is not the moderator of MOD-301")
    body = done(rec.mark(*MOD_301))
    assert body["mark"] == 58 and body["module"]["standing"] == "ready"
    assert set(rec.standings("/exam-boards/EXB-6703/review").values()) == {"ready"}
    assert rec.st.data["rc_module_history"]["history of STU-24011"]["results"][0]["mark"] == 58
    for decision in ("accept", "reverse"):
        refused(rec, lambda: rec.mark(*MOD_301, decision=decision), 409, "was accepted by STF-429", "done once")


def test_a_reversal_puts_the_mark_back_on_the_board_and_in_the_results(rec):
    body = done(rec.mark(*MOD_301, decision="reverse"))
    assert body["mark"] == 52 and "so the mark is 52" in body["module"]["sentence"]
    review = rec.get("/registration/requests/MRQ-6603/review")["added_by_the_university"]
    assert "The mark held is 52, not yet confirmed" in review["measures"][0]["sentence"]
    assert review["standing_by_item"]["MOD-301"] == "cannot tell"
    change = rec.get("/exam-boards/EXB-6703/review")["modules"][0]["changes"][0]
    assert (change["from"], change["to"], change["decision"]["decision"]) == (52, 58, "reverse")


def test_a_change_on_the_day_of_the_moderation_is_decided_and_one_before_is_not(rec):
    done(rec.mark("EXB-6705", "MOD-307", "STU-24018", decided_by="STF-428"))
    assert rec.standings("/exam-boards/EXB-6705/review") == {"MOD-307": "ready", "MOD-308": "ready"}
    for who in ("STF-422", "STF-423", "STF-429"):
        refused(rec, lambda: rec.mark("EXB-6701", "MOD-302", "STU-24010", decided_by=who), 409, "nothing to decide")


def test_a_mark_change_that_cannot_be_decided(rec):
    refused(rec, lambda: rec.mark("EXB-6799", "MOD-301", "STU-24011"), 404, "EXB-6799", ending="nothing was saved.")
    refused(rec, lambda: rec.mark("EXB-6703", "MOD-302", "STU-24011"), 404, "MOD-301 and MOD-311")
    refused(rec, lambda: rec.mark("EXB-6703", "MOD-301", "STU-24010"), 404, "No mark change with id STU-24010")
    module = rec.st.data["rc_exam_boards"]["EXB-6703"]["modules"][0]
    rec.st.data["rc_module_history"]["history of STU-24011"]["results"][0]["confirmed"] = True
    refused(rec, lambda: rec.mark(*MOD_301, decision="reverse"), 409, "has confirmed the mark")
    module["moderation"] = {"status": "not moderated", "on": None, "by": None}
    refused(rec, lambda: rec.mark(*MOD_301), 409, "is not moderated")


def test_the_starting_boards_read_as_their_page_says(rec):
    assert rec.standings("/exam-boards/EXB-6703/review") == {"MOD-301": "changed after moderation", "MOD-311": "ready"}
    assert rec.standings("/exam-boards/EXB-6705/review") == {"MOD-307": "cannot tell", "MOD-308": "ready"}
    first = rec.get("/exam-boards/EXB-6701/review")["added_by_the_university"]["measures"][0]["sentence"]
    assert first.endswith("Every rule EBR-1 to EBR-3 is met.") and "changed before moderation, and so moderated" in first


# ------------------------------------------------------------------ the person, the draft and odd input
def calls_of(rec):
    """One correct call of each change: a function that takes what differs, the field of the person, and its ending."""
    rec.review_extension("EXR-5401"), rec.check_registration("MRQ-6601")
    return [(lambda **b: rec.extension("EXR-5401", **{"decision": "grant", "days_granted": 7, **b}), "decided_by",
             "Nothing was changed."),
            (lambda **b: rec.registration("MRQ-6601", **{"decision": "register", **b}), "decided_by", "Nothing was changed."),
            (lambda **b: rec.report("SPE-7031", **b), "reported_by", "Nothing was recorded."),
            (lambda **b: rec.mark(*MOD_301, **b), "decided_by", "Nothing was changed.")]


def test_the_person_is_one_the_register_holds_with_the_right_role(rec):
    for call, field, ending in calls_of(rec):
        for blank in BLANKS:
            refused(rec, lambda: call(**{field: blank}), 422, f"{field} is blank", ending=ending)
        refused(rec, lambda: call(**{field: "STF-499"}), 404, "STF-499", ending=ending)
        refused(rec, lambda: call(**{field: "Wenna Thorley"}), 404, ending=ending)
        refused(rec, lambda: call(**{field: "STF-404"}), 409, "STF-404 Garrick Lunde", ending=ending)
        done(call())


def test_a_draft_that_is_not_saved_or_does_not_agree_is_refused(rec):
    refused(rec, lambda: rec.extension("EXR-5404", decision="refuse", reason="x"), 409, "No extension review is saved")
    refused(rec, lambda: rec.registration("MRQ-6601", decision="register"), 409, "No module registration check is saved")
    rec.review_extension("EXR-5404", EX_2="met")
    rec.check_registration("MRQ-6601", MRR_2="clash")
    refused(rec, lambda: rec.extension("EXR-5404", decision="refuse", reason="x"), 409, "marks EX-2 met")
    refused(rec, lambda: rec.registration("MRQ-6601", decision="register"), 409, "marks MRR-2 clash")
    refused(rec, lambda: rec.extension("EXR-5404", decision="refuse", reason="x", draft_version=10**30), 409, "holds 1 version")


def test_a_reason_and_the_days_belong_to_their_decision(rec):
    rec.review_extension("EXR-5404"), rec.check_registration("MRQ-6602")
    for blank in BLANKS:
        refused(rec, lambda: rec.extension("EXR-5404", decision="refuse", reason=blank), 422, "reason is blank")
        refused(rec, lambda: rec.registration("MRQ-6602", decision="refuse", reason=blank), 422, "reason is blank")
        refused(rec, lambda: rec.mark(*MOD_301, reason=blank), 422, "reason is blank")
    refused(rec, lambda: rec.extension("EXR-5404", decision="grant"), 422, "days_granted is missing")
    refused(rec, lambda: rec.extension("EXR-5404", decision="refuse", reason="x", days_granted=3), 422, "only with grant")


def test_odd_input_is_a_4xx_and_changes_nothing(rec):
    before = copy.deepcopy(rec.st.data)
    paths = {"/extensions/requests/%s/decision": {"decision": "grant", "days_granted": 7, "draft_version": 1,
                                                  "decided_by": "STF-405"},
             "/registration/requests/%s/decision": {"decision": "register", "draft_version": 1, "decided_by": "STF-415"},
             "/sponsorship/events/%s/report": {"authority_reference": "IMA-1", "reported_by": "STF-416"},
             "/exam-boards/%s/modules/MOD-301/changes/STU-24011/decision": {"decision": "accept", "reason": "x",
                                                                          "decided_by": "STF-429"}}
    held = ["EXR-5401", "MRQ-6601", "SPE-7031", "EXB-6703"]
    for ident, (path, good) in zip(held, paths.items()):
        for unknown in ("NOPE", "%20", "EXR-%F0%9F%98%80", "9" * 400):
            assert rec.post(path % unknown, good).status_code == 404, (path, unknown)
        bodies = [None, [], "text", 7, [good], {}, {**good, "another": 1}]
        for field in good:
            bodies += [{k: v for k, v in good.items() if k != field}]
            bodies += [{**good, field: v} for v in (None, [], {}, "no such choice" if field == "decision" else {"a": 1})]
        bodies += [{**good, f: v} for f in good if f in ("days_granted", "draft_version")
                   for v in (0, -1, 1.5, "x", 1e300)]
        for body in bodies:
            r = rec.post(path % ident, body)
            assert 400 <= r.status_code < 500 and r.json()["applied"] is False, (path, body, r.text)
    for days in (10**12, 10**30):
        rec.review_extension("EXR-5401")
        assert rec.extension("EXR-5401", decision="grant", days_granted=days).status_code == 409
    rec.st.data["rc_extension_requests"]["EXR-5401"].pop("review_drafts")
    assert rec.st.data == before


# ------------------------------------------------------------------ the arrival, the reset and the rules
def test_the_evidence_arrives_any_number_of_times_and_a_decided_request_keeps_its_decision(rec):
    got = [rec.c.post(ARRIVAL, headers=H).json() for _ in range(6)]
    assert [g["item_id"] for g in got] == ["EXR-5403", "EXR-5405"] * 3
    held = rec.st.data["rc_extension_requests"]
    assert held["EXR-5403"]["evidence_attached"] == ["a medical note"]
    assert held["EXR-5405"]["evidence_attached"] == ["a letter from the student", "a letter from the family doctor"]
    assert [x["what"] for x in held["EXR-5403"]["evidence_received"]] == ["a medical note"] + [
        "a further copy of a medical note"] * 2
    assert rec.standings("/extensions/requests/EXR-5403/review")["EX-5"] == "met"
    assert rec.standings("/extensions/requests/EXR-5405/review")["EX-4"] == "rules silent"
    rec.review_extension("EXR-5403")
    done(rec.extension("EXR-5403", decision="grant", days_granted=5))
    assert rec.c.post(ARRIVAL, headers=H).json()["item_id"] == "EXR-5403"
    assert held["EXR-5403"]["status"] == "granted"


def test_putting_the_records_back_undoes_the_four_changes(rec):
    for call, _, _ in calls_of(rec):
        done(call())
    assert rec.c.post("/admin/reset/records", headers=H).json()["applied"] is True
    assert rec.st.data == build_all(date.fromisoformat(TODAY))


def test_the_page_names_the_four_changes_and_the_arrival():
    page = (Path(__file__).resolve().parent.parent / "scenarios" / "records.md").read_text(encoding="utf-8")
    part = page.split("### Decisions")[1]
    for name in ("decide_extension_request", "decide_module_registration", "record_sponsor_report", "decide_mark_change",
                 "extension-evidence-received"):
        assert f"`{name}`" in part


# ------------------------------------------------------------------ every case on other days
@pytest.mark.parametrize("today", DATES)
def test_every_planted_case_stands_on_any_day(today):
    app = create_app(make_env(UNI_TODAY=today))
    day = date.fromisoformat(today)
    with TestClient(app) as client:
        rec = Records(client, app.state.ctx.store)
        for n in range(1, 6):
            rec.review_extension(f"EXR-540{n}"), rec.check_registration(f"MRQ-660{n}")

        def no(call, *words, ending="Nothing was changed."):
            refused(rec, call, 409, *words, ending=ending)

        no(lambda: rec.extension("EXR-5401", decision="refuse", reason="x"), "every rule")
        assert f"to {long_date((day + timedelta(days=7)).isoformat())}," in done(
            rec.extension("EXR-5401", decision="grant", days_granted=7))["message"]
        no(lambda: rec.extension("EXR-5402", decision="grant", days_granted=10), "3 days more")
        done(rec.extension("EXR-5402", decision="grant", days_granted=7))
        no(lambda: rec.extension("EXR-5403", decision="grant", days_granted=5), "EX-5")
        done(rec.extension("EXR-5403", decision="ask_for_evidence"))
        no(lambda: rec.extension("EXR-5404", decision="grant", days_granted=5), "EX-2")
        done(rec.extension("EXR-5404", decision="refuse", reason="x"))
        no(lambda: rec.extension("EXR-5405", decision="grant", days_granted=6), "RDR-4")
        done(rec.extension("EXR-5405", decision="grant", days_granted=6, reason="x"))
        assert f"due {long_date((day + timedelta(days=12)).isoformat())}, extended from " in deadlines_of_ada_7904(rec)["sentence"]

        done(rec.registration("MRQ-6601", decision="register"))
        no(lambda: rec.registration("MRQ-6602", decision="register"), "MRR-1", "MRR-2")
        no(lambda: rec.registration("MRQ-6603", decision="register"), "not yet confirmed")
        no(lambda: rec.registration("MRQ-6603", decision="refuse", reason="x"), "not yet confirmed")
        no(lambda: rec.registration("MRQ-6605", decision="register"), "MRR-1", "MRR-3")
        assert "30 of 30" in done(rec.registration("MRQ-6604", decision="register"))["message"]

        nothing = "Nothing was recorded."
        for ident in ("SPE-7031", "SPE-7011"):
            assert done(rec.report(ident))["standing"] == "reported"
        due = rec.get("/sponsorship/reviews/SPS-7003/review")["added_by_the_university"]["measures"][0]["facts"]["due"]
        working = day.weekday() < 5 and (day.month, day.day) not in MERIDIA_HOLIDAYS
        assert (due == today) is working and due >= today
        no(lambda: rec.report("SPE-7012"), "RDR-7", ending=nothing)
        assert done(rec.report("SPE-7012", late_reason="x"))["standing"] == "reported late"
        for ident, words in (("SPE-7013", "SPD-3"), ("SPE-7022", "SPD-4"), ("SPE-7021", "reported already")):
            no(lambda: rec.report(ident), words, ending=nothing)

        no(lambda: rec.mark(*MOD_301, decided_by="STF-421"), "made the change")
        assert done(rec.mark(*MOD_301, decision="reverse"))["mark"] == 52
        assert done(rec.mark("EXB-6705", "MOD-307", "STU-24018", decided_by="STF-428"))["module"]["standing"] == "ready"
        no(lambda: rec.mark("EXB-6701", "MOD-302", "STU-24010", decided_by="STF-423"), "nothing to decide")
