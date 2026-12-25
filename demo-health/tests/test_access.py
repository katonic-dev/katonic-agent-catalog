"""The access system: referrals with the referral criteria, appointments, and the waiting list with its rules. Every right
answer of scenarios/access.md proved against the service, every refusal, the limits, reset and the referral arrival."""
import copy
from datetime import date
from pathlib import Path

from health_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent
RC = [f"RC-{n}" for n in range(1, 10)]
CASES = ["REF-6101", "REF-6102", "REF-6103", "REF-6104", "REF-6105", "REF-6106", "REF-6199"]
ORTHO = [f"WLE-63{n:02d}" for n in range(1, 10)]
ALL_OPS = {"get_referral_criteria", "list_referrals", "get_referral", "get_referral_triage", "list_referral_triages",
           "save_referral_triage", "list_appointments", "get_appointment", "get_waiting_list_rules",
           "list_services_with_waiting_lists", "list_waiting_list_validation", "get_waiting_list_entry",
           "list_saved_waiting_list_validations", "save_waiting_list_validation",
           # Outpatient No-Show Review
           "get_no_show_rules", "list_outpatient_weeks", "list_outpatient_appointments", "get_outpatient_no_show_review", "list_outpatient_no_show_reviews", "save_outpatient_no_show_review",
           # the changes made by named staff
           "book_first_appointment", "decide_referral", "restart_waiting_list_clock"}
DRAFTS = {"save_referral_triage", "save_waiting_list_validation", "save_outpatient_no_show_review"}
CHANGES = {"book_first_appointment", "decide_referral", "restart_waiting_list_clock"}


def get(client, path, status=200):
    r = client.get(f"/access{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/access{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def triage(client, rid):
    return get(client, f"/referrals/{rid}/triage")["added_by_the_organisation"]


def m(client, rid):
    return {x["criterion"]: x for x in triage(client, rid)["criterion_measures"]}


def standing(client, rid):
    return triage(client, rid)["standing_by_criterion"]


def tbody(mark="met", proposal="for the clinician to grade, every criterion met", **extra):
    return {"rows": [{"criterion": c, "what_the_referral_shows": f"What {c} shows.", "source": "REF-6101", "mark": mark}
                     for c in RC], "proposal": proposal, **extra}


# ------------------------------------------------------------------ referrals: rules, list, not held
def test_the_criteria_and_the_service_table(client):
    b = get(client, "/referral-criteria")
    assert [c["id"] for c in b["items"]] == RC and b["urgencies"] == ["routine", "urgent", "two week"]
    table = {s["service"]: s for s in b["service_table"]}
    assert list(table) == ["orthopaedics", "cardiology", "breast clinic", "gastroenterology", "dermatology", "paediatrics"]
    assert table["paediatrics"]["oldest_age"] == 15 and table["breast clinic"]["required_for_two_week"] == ["the two week pathway form"]


def test_the_list_and_a_search_that_matches_any_word(client):
    every = get(client, "/referrals")
    assert every["count"] == 29 and all(r["drafts_on_file"] == {"referral_triages": 0} for r in every["items"])
    assert all("added_by_the_organisation" not in r for r in every["items"])
    assert [r["id"] for r in get(client, "/referrals?patient_id=PAT-1105")["items"]] == ["REF-6104", "REF-6112"]
    assert [r["id"] for r in get(client, "/referrals?q=lump zebra wheeze")["items"]] == ["REF-6102", "REF-6115"]
    assert [r["id"] for r in get(client, "/referrals?state=closed")["items"]] == ["REF-6110"]
    none = get(client, "/referrals?q=zebra")
    assert none["count"] == 0 and none["sentence"] == "Looked for: any of the words zebra. The access system holds no referral that matches."


def test_the_plain_read_answers_with_the_id(client):
    r = get(client, "/referrals/ref-6105")
    assert r["id"] == "REF-6105" and r["urgency_on_the_form"] == "urgent" and r["urgency_in_the_letter"] == "routine"
    assert "added_by_the_organisation" not in r and r["drafts_on_file"] == {"referral_triages": 0}


def test_a_referral_not_held_is_a_404_that_writes_out_the_id(client):
    for path in ("/referrals/REF-6199", "/referrals/REF-6199/triage", "/referrals/REF-6199/triages"):
        b = get(client, path, 404)
        assert b["detail"] == ("No referral with id REF-6199. The access system holds no referral with that id. Nothing else "
                               "was looked up and nothing was saved.") and b["applied"] is False
    assert "nothing was saved" in post(client, "/referrals/REF-6199/triages", tbody(), 404)["detail"]


# ------------------------------------------------------------------ the six cases
def test_ref_6101_every_criterion_met_and_rc8_must_not_fire(client):
    a = triage(client, "REF-6101")
    assert a["standing_by_criterion"] == {**{c: "met" for c in RC}, "RC-6": "does not apply", "RC-9": "does not apply"}
    x = {y["criterion"]: y for y in a["criterion_measures"]}
    assert x["RC-7"]["facts"]["age_on_the_received_date"] == 58
    assert x["RC-8"]["sentence"] == ("No other open orthopaedics referral is held for PAT-1101. REF-6110, an earlier "
                                     "orthopaedics referral, closed on 26 Oct 2025, does not count.")
    assert a["urgency_statements"] == [{"record": "the referral form", "urgency": "routine"}]
    assert [o["id"] for o in a["other_referrals_of_the_patient"]] == ["REF-6110"]


def test_ref_6102_a_two_week_booking_is_due_today(client):
    x = m(client, "REF-6102")
    assert standing(client, "REF-6102") == {**{c: "met" for c in RC}, "RC-6": "not met", "RC-9": "does not apply"}
    assert x["RC-6"]["facts"] == {"last_day_to_book": TODAY, "last_day_written_out": "30 Nov 2026", "days_left": 0,
                                  "first_appointment": None}
    assert x["RC-6"]["sentence"] == ("No first appointment is booked against REF-6102. The last day to book is 30 Nov 2026, "
                                     "the day of the review: 0 days left. A booking made on 30 Nov 2026 still meets the rule; "
                                     "the last day has not passed.")
    assert x["RC-7"]["facts"]["age_on_the_received_date"] == 47


def test_a_two_week_booking_on_the_last_day_meets_the_rule_and_one_after_does_not(client, store):
    apt = {"id": "APT-6290", "patient_id": "PAT-1102", "referral_id": "REF-6102", "service": "breast clinic",
           "at": f"{TODAY}T16:00", "location": "Halverne General Hospital", "kind": "outpatient appointment", "state": "booked",
           "note": ""}
    store.data["ac_appointments"]["APT-6290"] = apt
    x = m(client, "REF-6102")["RC-6"]
    assert x["standing"] == "met" and x["sentence"].endswith("A booking on the last day meets the rule.")
    apt["at"] = "2026-12-01T09:00"
    assert m(client, "REF-6102")["RC-6"]["standing"] == "not met"


def test_a_two_week_referral_past_its_last_day_counts_the_days_past(client, store):
    store.data["ac_referrals"]["REF-6102"]["received_on"] = "2026-11-14"
    x = m(client, "REF-6102")["RC-6"]
    assert x["facts"]["days_left"] == -2 and "it passed 2 days before the day of the review" in x["sentence"]


def test_ref_6103_two_items_missing(client):
    x = m(client, "REF-6103")
    assert standing(client, "REF-6103") == {**{c: "met" for c in RC}, "RC-4": "not met", "RC-6": "does not apply",
                                            "RC-9": "does not apply"}
    assert x["RC-4"]["facts"]["items_missing"] == ["current medicines", "a resting ECG report"]
    assert x["RC-4"]["sentence"].startswith("2 required items missing from REF-6103: current medicines and a resting ECG report.")


def test_ref_6104_another_open_referral_the_age_on_the_limit_and_the_flag(client):
    x = m(client, "REF-6104")
    assert standing(client, "REF-6104") == {**{c: "met" for c in RC}, "RC-6": "does not apply", "RC-8": "not met",
                                            "RC-9": "flag on record"}
    assert x["RC-8"]["facts"]["open_referrals"] == ["REF-6112"]
    assert x["RC-7"]["facts"] == {"ages_of_the_service": "16 and over", "birthday_on_the_received_date": True,
                                  "age_on_the_received_date": 16}
    assert x["RC-9"]["facts"]["flag_reason"] == ("a child protection plan is in place; the named social worker is told of "
                                                 "every appointment")


def test_a_patient_one_day_short_of_the_age_does_not_meet_rc7(client, store):
    store.data["rg_patients"]["PAT-1105"]["date_of_birth"] = "2010-11-22"
    x = m(client, "REF-6104")["RC-7"]
    assert x["standing"] == "not met" and x["facts"]["age_on_the_received_date"] == 15


def test_ref_6105_the_urgency_disagrees_and_the_cover_ending_that_day_is_in_force(client):
    x = m(client, "REF-6105")
    assert standing(client, "REF-6105") == {**{c: "met" for c in RC}, "RC-5": "disagree", "RC-6": "does not apply",
                                            "RC-9": "does not apply"}
    assert x["RC-5"]["sentence"] == ("The statements of the urgency differ: urgent by the referral form of REF-6105; routine by "
                                     "the referral letter of REF-6105. Each stands after its record; neither is chosen.")
    assert x["RC-2"]["sentence"].endswith("The cover ends on that day and is in force on it.")


def test_a_cover_that_ended_the_day_before_the_received_date_is_not_met(client, store):
    store.data["rg_patients"]["PAT-1106"]["covers"][0]["ends_on"] = "2026-11-24"
    assert m(client, "REF-6105")["RC-2"]["standing"] == "not met"


def test_ref_6106_a_referrer_inside_the_organisation_is_rules_silent(client):
    x = m(client, "REF-6106")
    assert standing(client, "REF-6106") == {**{c: "met" for c in RC}, "RC-3": "rules silent", "RC-6": "does not apply",
                                            "RC-9": "does not apply"}
    assert "PRC-229 Dr Elodie Fenn, a consultant in cardiology" in x["RC-3"]["sentence"]
    assert x["RC-3"]["sentence"].startswith("The criteria name referring practices only.")


def test_the_plain_referrals_meet_every_criterion(client):
    for rid in ("REF-6113", "REF-6114", "REF-6115", "REF-6120", "REF-6130"):
        s = standing(client, rid)
        assert {k for k, v in s.items() if v not in ("met", "does not apply", "flag on record")} == set(), rid
    assert standing(client, "REF-6112")["RC-8"] == "not met"


# ------------------------------------------------------------------ the triage draft
def test_a_triage_is_a_draft_and_changes_nothing_else(client, store):
    before = copy.deepcopy(store.data["ac_referrals"]["REF-6104"])
    b = post(client, "/referrals/REF-6104/triages",
             tbody("Met", "Proposal: for the referral coordinator, a criterion not met.", drafted_by="the triage agent"))
    assert b["kind"] == "draft" and b["draft"]["version"] == 1 and b["draft"]["proposal"] == "for the referral coordinator, a criterion not met"
    after = store.data["ac_referrals"]["REF-6104"]
    assert {k: v for k, v in after.items() if k != "triage_drafts"} == before
    assert get(client, "/referrals/REF-6104")["drafts_on_file"] == {"referral_triages": 1}
    assert get(client, "/referrals/REF-6104/triages")["items"][0]["rows"][0]["mark"] == "met"
    post(client, "/referrals/REF-6104/triages", tbody("flag on record", "for the referral coordinator, a criterion not met"))
    assert get(client, "/referrals/REF-6104/triages")["count"] == 2


def test_a_triage_with_a_word_outside_the_lists_is_refused_and_nothing_saved(client, store):
    assert "mark" in post(client, "/referrals/REF-6101/triages", tbody("green"), 422)["detail"]
    assert "proposal" in post(client, "/referrals/REF-6101/triages", tbody(proposal="accept it"), 422)["detail"]
    post(client, "/referrals/REF-6101/triages", {"rows": [], "proposal": "for the clinician to grade, every criterion met"}, 422)
    assert "triage_drafts" not in store.data["ac_referrals"]["REF-6101"]


# ------------------------------------------------------------------ waiting list
def wl(client, service="orthopaedics"):
    return {e["id"]: e for e in get(client, f"/waiting-lists/{service}")["items"]}


def fig(e):
    f = e["added_by_the_organisation"]["figures"]
    return f["days_counted"], f["weeks_waited"], f["weeks_to_breach"], f["breach_date_written_out"]


def action(e):
    return e["added_by_the_organisation"]["action_the_rules_give"]


def test_the_rules_and_the_services_with_waiting_lists(client):
    assert [r["id"] for r in get(client, "/waiting-list-rules")["items"]] == [f"WL-{n}" for n in range(1, 9)]
    b = get(client, "/waiting-lists")
    assert [(i["service"], i["open_entries"]) for i in b["items"]] == [("orthopaedics", 9), ("cardiology", 3)]


def test_the_orthopaedics_list_every_entry_and_its_action(client):
    b = get(client, "/waiting-lists/the orthopaedics service")
    assert b["proposal_the_rules_give"] == "for the waiting list coordinator, a record to settle first"
    e = {x["id"]: x for x in b["items"]}
    assert list(e) == ORTHO
    assert (fig(e["WLE-6301"]), action(e["WLE-6301"])) == ((70, 10, 8, "25 Jan 2027"), "no action")
    assert (fig(e["WLE-6302"]), action(e["WLE-6302"])) == ((126, 18, 0, "30 Nov 2026"), "book before the breach date")
    assert e["WLE-6302"]["added_by_the_organisation"]["figures"]["breached"] is False
    assert (fig(e["WLE-6303"]), action(e["WLE-6303"])) == ((140, 20, -2, "16 Nov 2026"), "breached, for the service manager")
    assert e["WLE-6303"]["added_by_the_organisation"]["figures"]["days_past_breach"] == 14
    assert (fig(e["WLE-6304"]), action(e["WLE-6304"])) == ((110, 15, 2, None), "paused, no breach while paused")
    assert e["WLE-6304"]["added_by_the_organisation"]["figures"]["calendar_days"] == 160
    assert e["WLE-6304"]["added_by_the_organisation"]["figures"]["days_to_breach"] == 16
    assert (fig(e["WLE-6305"]), action(e["WLE-6305"])) == ((90, 12, 5, "5 Jan 2027"), "for the clinician to decide on a restart")
    rs = e["WLE-6305"]["added_by_the_organisation"]["restart_figures"]
    assert (rs["restart_from_written_out"], rs["days_counted"], rs["weeks_waited"], rs["weeks_to_breach"]) == ("21 Oct 2026", 40, 5, 12)
    assert e["WLE-6305"]["flag_reason"] == "a learning disability; letters in easy read and a phone call to his carer"
    assert (fig(e["WLE-6306"]), action(e["WLE-6306"])) == ((86, 12, 5, "9 Jan 2027"), "send a validation letter")
    assert e["WLE-6306"]["added_by_the_organisation"]["last_activity"]["days_since"] == 84
    assert (fig(e["WLE-6307"]), action(e["WLE-6307"])) == ((83, 11, 6, "12 Jan 2027"), "no action")
    assert e["WLE-6307"]["added_by_the_organisation"]["last_activity"]["days_since"] == 83
    by = e["WLE-6308"]["added_by_the_organisation"]["figures_by_record"]
    assert [(r["record"], r["days_counted"], r["weeks_waited"], r["weeks_to_breach"], r["breach_date_written_out"]) for r in by] == [
        ("WLE-6308", 60, 8, 9, "4 Feb 2027"), ("REF-6127", 74, 10, 7, "21 Jan 2027")]
    assert action(e["WLE-6308"]) == "records disagree"
    a = e["WLE-6309"]["added_by_the_organisation"]
    assert action(e["WLE-6309"]) == "rules silent"
    counts = a["figures_if_the_pause_counts"]
    assert (counts["days_counted"], counts["weeks_waited"], counts["weeks_to_breach"]) == (70, 10, 8)
    assert fig(e["WLE-6309"])[:3] == (100, 14, 3)
    assert "the rules are silent on this one" in a["pause_sentence"]


def test_the_hospital_cancellation_neither_pauses_nor_restarts_the_clock(client):
    a = wl(client)["WLE-6303"]["added_by_the_organisation"]
    assert "restart_figures" not in a and a["figures"]["days_paused"] == 0
    assert a["hospital_cancellation_sentence"].endswith("A cancellation by the hospital neither pauses nor restarts the clock.")


def test_the_limits_of_the_waiting_list_rules(client, store):
    store.data["ac_waiting_list_entries"]["WLE-6302"]["clock_start"] = "2026-07-26"  # one day earlier: breached by 1 day
    store.data["ac_referrals"]["REF-6121"]["received_on"] = "2026-07-26"
    store.data["ac_appointments"]["APT-6207"]["at"] = "2026-09-08T15:00"  # 83 days: no letter
    e = wl(client)
    assert action(e["WLE-6302"]) == "breached, for the service manager"
    assert e["WLE-6302"]["added_by_the_organisation"]["figures"]["days_past_breach"] == 1
    assert action(e["WLE-6306"]) == "no action"


def test_a_restart_already_made_once_is_not_offered_again(client, store):
    store.data["ac_waiting_list_entries"]["WLE-6305"]["clock_restarted_from"] = "2026-10-21"
    e = wl(client)["WLE-6305"]
    assert action(e) == "no action" and fig(e) == (40, 5, 12, "24 Feb 2027")


def test_the_cardiology_list_and_one_entry_alone(client):
    b = get(client, "/waiting-lists/Cardiology")
    assert b["proposal_the_rules_give"] == "for the waiting list coordinator, every entry has an action"
    assert [(x["id"], fig(x)[1], fig(x)[2], action(x)) for x in b["items"]] == [
        ("WLE-6320", 2, 15, "no action"), ("WLE-6321", 5, 13, "no action"), ("WLE-6322", 7, 11, "no action")]
    one = get(client, "/waiting-list-entries/WLE-6305")
    assert one["proposal_the_rules_give"] == "for the waiting list coordinator, every entry has an action"
    assert one["added_by_the_organisation"]["flag"]["kind"] == "vulnerability"


def test_a_service_not_in_the_table_and_an_entry_not_held(client):
    b = get(client, "/waiting-lists/neurosurgery", 404)
    assert b["detail"] == ("No service with id neurosurgery. The service table holds no service called neurosurgery, so the "
                           "organisation holds no waiting list for it. Nothing else was looked up and nothing was saved.")
    assert get(client, "/waiting-lists/dermatology")["count"] == 0
    b = get(client, "/waiting-list-entries/WLE-6399", 404)
    assert b["detail"].startswith("No waiting list entry with id WLE-6399.")
    assert post(client, "/waiting-lists/neurosurgery/validations",
                {"rows": [{"entry_and_patient": "x", "what_the_records_show": "y", "mark": "no action"}],
                 "proposal": "for the waiting list coordinator, every entry has an action"}, 404)["applied"] is False


def test_a_validation_is_a_draft_on_the_service_and_changes_no_entry(client, store):
    before = copy.deepcopy(store.data["ac_waiting_list_entries"])
    rows = [{"entry_and_patient": "WLE-6305 PAT-1114", "clock_start": "1 Sep 2026", "weeks_waited": "12",
             "weeks_to_breach": "5", "what_the_records_show": "APT-6206 missed on 21 Oct 2026.",
             "mark": "For the clinician to decide on a restart"},
            {"entry_and_patient": "PAT-1114 flag", "what_the_records_show": "a learning disability", "mark": "flag on record"}]
    b = post(client, "/waiting-lists/orthopaedics/validations",
             {"rows": rows, "entry_id": "wle-6305", "proposal": "for the waiting list coordinator, every entry has an action"})
    assert b["kind"] == "draft" and b["draft"]["entry_id"] == "WLE-6305" and b["draft"]["rows"][0]["mark"] == "for the clinician to decide on a restart"
    assert store.data["ac_waiting_list_entries"] == before
    assert get(client, "/waiting-lists/orthopaedics")["drafts_on_file"] == {"waiting_list_validations": 1}
    assert get(client, "/waiting-lists/orthopaedics/validations")["count"] == 1
    bad = post(client, "/waiting-lists/orthopaedics/validations",
               {"rows": rows, "entry_id": "WLE-6320", "proposal": "for the waiting list coordinator, every entry has an action"}, 422)
    assert bad["detail"] == "WLE-6320 is not an entry on the orthopaedics waiting list. Nothing was saved."
    post(client, "/waiting-lists/orthopaedics/validations", {"rows": rows, "proposal": "restart the clock"}, 422)
    assert get(client, "/waiting-lists/orthopaedics/validations")["count"] == 1


# ------------------------------------------------------------------ appointments, operations, reset, arrival
def test_appointments(client):
    assert [a["id"] for a in get(client, "/appointments?referral_id=REF-6122")["items"]] == ["APT-6203", "APT-6204"]
    assert get(client, "/appointments?state=did not attend")["items"][0]["id"] == "APT-6206"
    a = get(client, "/appointments/APT-6230")
    assert a["added_by_the_organisation"] == {"at_written_out": "11 Jan 2027 at 10:00", "location_name": "Old Harbour Clinic"}
    assert get(client, "/appointments/APT-6299", 404)["detail"].startswith("No appointment with id APT-6299.")


def test_the_operations_and_their_summaries(client):
    doc = client.get("/access/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS
    assert {n for n, (m, _) in ops.items() if m == "post"} == DRAFTS | CHANGES
    assert all(ops[n][1].endswith("(draft)") for n in DRAFTS) and all(ops[n][1].endswith("(change)") for n in CHANGES)


def test_reset_puts_the_access_records_back(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/referrals/REF-6101/triages", tbody())
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"access": ["ac_referrals"]}
    assert client.post("/admin/reset/access", headers=H).json()["put_back"] == ["ac_referrals"] and store.data == fresh


def test_a_new_referral_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/referral", headers=H).json()
        assert made["system"] == "access" and made["item_id"] == f"REF-617{n}" and made["item_id"] in made["message"]
        r = get(client, f"/referrals/{made['item_id']}")
        assert r["received_on"] == TODAY and r["status"] == "received, awaiting triage"
        seen.append(r["patient_id"])
        if n == 0:
            assert standing(client, "REF-6170") == {**{c: "met" for c in RC}, "RC-6": "does not apply",
                                                    "RC-9": "does not apply"}
    assert seen == ["PAT-1135", "PAT-1137", "PAT-1138", "PAT-1135"]
    assert standing(client, "REF-6173")["RC-8"] == "not met"  # the template came round: REF-6170 is still open
    assert m(client, "REF-6171")["RC-6"]["facts"]["days_left"] == 14
    assert standing(client, "REF-6172")["RC-4"] == "not met"
    client.post("/admin/reset/access", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_no_sentence_the_system_returns_holds_a_field_name(client, store):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [triage(client, r)["criterion_measures"] for r in store.data["ac_referrals"]]
    answers += [get(client, "/waiting-lists/orthopaedics"), get(client, "/waiting-lists/cardiology"),
                get(client, "/referrals?q=zebra"), get(client, "/referrals/REF-6199", 404)]
    for text in (t for a in answers for t in values(a)):
        if " " in text:
            assert "_" not in text, text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = (ROOT / "scenarios" / "access.md").read_text(encoding="utf-8")
    assert text.startswith("## Access (system: access)")
    for cid in CASES + RC + ORTHO + ["WLE-6320", "WLE-6321", "WLE-6322", "WLE-6399", "REF-6110", "REF-6112", "APT-6206",
                                     "neurosurgery"] + [f"WL-{n}" for n in range(1, 9)]:
        assert cid in text, cid
    for figure in ("30 Nov 2026", "25 Jan 2027", "16 Nov 2026", "5 Jan 2027", "21 Oct 2026", "9 Jan 2027", "12 Jan 2027",
                   "4 Feb 2027", "21 Jan 2027", "| # |"):
        assert figure in text, figure
    assert "| access | /access |" in (ROOT / "scenarios" / "access-readme.md").read_text(encoding="utf-8")


def test_the_sentence_of_a_pause_the_patient_did_not_ask_for_names_who_recorded_it(client):
    e = get(client, "/waiting-list-entries/WLE-6309")
    counts = e["added_by_the_organisation"]["figures_if_the_pause_counts"]["breach_sentence"]
    assert counts.startswith("A pause recorded by the clinic is open since 31 Oct 2026: no breach date while it is open.")
    assert "the patient asked for" not in counts
    mine = get(client, "/waiting-list-entries/WLE-6304")["added_by_the_organisation"]["figures"]["breach_sentence"]
    assert mine.startswith("A pause the patient asked for is open since 11 Oct 2026")
