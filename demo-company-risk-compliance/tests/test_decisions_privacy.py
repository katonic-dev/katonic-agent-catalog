"""The changes of the privacy and AI governance system: an impact assessment concluded, and an AI system classified.

The cases are the assessments RXDA-9306 to RXDA-9309 and the classification requests RXCQ-9306 to RXCQ-9308. The form of
every change is tested in test_decisions.py.
"""
import copy
import json
from datetime import date
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_risk_compliance.app import create_app
from company_risk_compliance.seed import build_all
from conftest import H, TODAY, long_row, make_env, took

# The pinned date, then days spread to the end of 2028: a month end, 1 January, weekend days, 29 February, early April.
DAYS = [TODAY, "2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-15", "2027-10-31",
        "2028-01-01", "2028-02-29", "2028-03-01", "2028-04-02", "2028-07-04", "2028-12-31"]
OFFICER, LEAD, ABOVE = "EMP-3692", "EMP-3693", "EMP-3680"
GO, CONDITIONS, STOP = "may go ahead", "may go ahead with conditions", "may not go ahead"
SPECS = Path(__file__).resolve().parents[1] / "tools" / "specs"


def picks(*chosen) -> list:
    return [{"item": i, "choice": c, "quote": q} for i, (c, q) in zip(("purpose", "data", "processor", "retention"), chosen)]


PICKS = {
    "RXDA-9306": picks(("B1", "issues parking permits to staff and visitors"), ("B2", "a name and a number plate"),
                       ("V1", "data centre in Meridia"), ("B3", "kept for 12 months")),
    "RXDA-9307": picks(("B1", "calls for help when an engineer working alone does not answer"),
                       ("B2", "any medical condition a rescuer must know"), ("V1", "data centre in Meridia"),
                       ("B3", "kept for 24 months")),
    "RXDA-9308": picks(("B1", "Staff order a meal the day before"), ("B2", "a name and a meal"),
                       ("V1", "data centre in Meridia"), ("none", "")),
    "RXDA-9309": picks(("B1", "tracks each request"), ("B2", "a name, a mail address and the request"),
                       ("V1", "data centre in Meridia"), ("B3", "kept for three years")),
    "RXDA-9303": picks(("B1", "to plan routes and log mileage"), ("B2", "the route and the speed"),
                       ("V1", "processed in the vendor's centre in Ostland"), ("B3", "kept for 12 months")),
}


def start(day=TODAY) -> dict:
    return build_all(date.fromisoformat(day))


def base(ident: str) -> str:
    return ("/privacy/impact-assessments/" if ident.upper().startswith("RXDA") else "/privacy/classification-requests/") + ident


def review(client, ident: str, chosen=None) -> dict:
    asked = {"answer": json.dumps({"picks": chosen or PICKS[ident]})} if ident.startswith("RXDA") else None
    r = client.get(base(ident) + "/review", headers=H, params=asked)
    assert r.status_code == 200, r.text
    return r.json()


def standings(client, ident: str, chosen=None) -> dict:
    return review(client, ident, chosen)["added_by_the_company"]["standing_by_item"]


def drafted(client, ident: str, chosen=None, change=lambda row: row) -> int:
    """Save a draft as the agent of the record writes it. `change` may alter a row."""
    proposal = ("for the data protection officer, every section has a source: read the assessment and conclude it"
                if ident.startswith("RXDA") else
                "for the AI governance committee, an answer touches a high-risk area of the Act: classify the system")
    rows = [change({"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
                    "mark": m["standing"]}) for m in review(client, ident, chosen)["added_by_the_company"]["measures"]]
    r = client.post(base(ident) + "/drafts", headers=H, json={"rows": rows, "proposal": proposal})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def path_of(ident: str) -> str:
    return base(ident) + ("/conclusion" if ident.upper().startswith("RXDA") else "/classification")


def refused(client, store, ident: str, body: dict, status: int, *words) -> str:
    """A refusal: its status and words, and the data as it was."""
    held = copy.deepcopy(store.data)
    r = client.post(path_of(ident), headers=H, json=body)
    assert r.status_code == status and r.json()["applied"] is False, r.text
    said = r.json()["detail"]
    assert all(w in said for w in words), said
    assert store.data == held
    if status != 422:
        assert said.endswith(" Nothing was concluded." if ident.startswith("RXDA") else " Nothing was classified."), said
    return said


def applied(client, ident: str, body: dict, *words) -> dict:
    r = client.post(path_of(ident), headers=H, json=body)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["applied"] is True and out["kind"] == "change" and all(w in out["message"] for w in words), out
    return out


def concludes(ident: str, person: str, decision: str, version: int = 1, **more) -> dict:
    return {"decided_by": person, "draft_version": version, "picks": PICKS[ident], "decision": decision, **more}


def gives(person: str, given: str, version: int = 1, **more) -> dict:
    return {"decided_by": person, "draft_version": version, "class": given, **more}


def call(client, name: str, **arguments):
    sent = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    said = client.post("/privacy/mcp", headers=H, json=sent).json()["result"]
    return bool(said.get("isError")), said["content"][0]["text"]


# ------------------------------------------------------------------ the planted cases, on every date

@pytest.mark.parametrize("day", DAYS)
def test_the_cases_of_the_assessments_hold_on_any_date(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        store = client.app.state.ctx.store
        sound = {f"RX-DP-{n}": "proposed" for n in (1, 2, 3, 4)}
        assert standings(client, "RXDA-9306") == standings(client, "RXDA-9309") == sound
        assert standings(client, "RXDA-9307") == {**sound, "RX-DP-2": "special category"}
        assert standings(client, "RXDA-9308") == {**sound, "RX-DP-4": "open question"}
        for ident in ("RXDA-9306", "RXDA-9307", "RXDA-9308", "RXDA-9309"):
            drafted(client, ident)

        out = applied(client, "RXDA-9306", concludes("RXDA-9306", OFFICER, GO), "RXDA-9306 is concluded: Parking permit register may go ahead.")
        assert out["decision"] == {
            "decision": GO, "decided_by": OFFICER, "decided_on": day, "as": "data protection officer", "rule_ids": ["RX-AU-61"],
            "draft_version": 1, "reason": None, "note": None, "conditions": []}
        for read in (review(client, "RXDA-9306"), client.get(base("RXDA-9306") + "/question", headers=H).json()):
            assert read["decision"] == out["decision"] and read["status"] == "concluded"

        refused(client, store, "RXDA-9307", concludes("RXDA-9307", OFFICER, GO), 409,
                "B2 shows health data, special category data (RX-DP-2).", "only with a condition (RX-AU-61)")
        kept = "The medical condition is shown only while an alarm is open"
        out = applied(client, "RXDA-9307", concludes("RXDA-9307", OFFICER, CONDITIONS, conditions=[kept]), "with 1 condition")
        assert out["decision"]["conditions"] == [kept]

        for decision, more in ((GO, {}), (CONDITIONS, {"conditions": ["Set the retention first"]})):
            refused(client, store, "RXDA-9308", concludes("RXDA-9308", OFFICER, decision, **more), 409,
                    "RX-DP-4 Retention is marked open question", "an open question for the project (RX-DP-4)")

        refused(client, store, "RXDA-9309", concludes("RXDA-9309", OFFICER, GO), 409,
                "Wenna Rosewarne (EMP-3692) asked for RXDA-9309, and nobody decides on their own request or their own work (RX-AU-1)",
                "then held by the line manager of the data protection officer, Rosamund Carvosso (EMP-3680)")
        out = applied(client, "RXDA-9309", concludes("RXDA-9309", ABOVE, GO))
        assert out["decision"]["rule_ids"] == ["RX-AU-61", "RX-AU-1"]


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_of_the_classes_hold_on_any_date(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        store = client.app.state.ctx.store
        for ident in ("RXCQ-9301", "RXCQ-9306", "RXCQ-9307", "RXCQ-9308"):
            drafted(client, ident)
        out = applied(client, "RXCQ-9306", gives(LEAD, "high risk"), "1 of 2 members gave RXCQ-9306 the class high risk.",
                      "the data protection officer, Wenna Rosewarne (EMP-3692)")
        open_still = review(client, "RXCQ-9306")
        assert open_still["approvals"] == [out["decision"]] and "decision" not in open_still
        assert open_still["status"] == "awaiting the AI governance committee"
        refused(client, store, "RXCQ-9306", gives(LEAD, "high risk"), 409,
                "Talan Nancarrow (EMP-3693) has decided on RXCQ-9306 already", "One person decides once.")
        out = applied(client, "RXCQ-9306", gives(OFFICER, "high risk"),
                      "RXAI-3 Press vision guard is high risk, with 2 conditions: AM-2 and AM-5.")
        done = review(client, "RXCQ-9306")
        assert done["decision"] == out["decision"] and done["status"] == "classified"
        assert out["decision"]["approved_by"] == [LEAD, OFFICER] and out["decision"]["decided_on"] == day
        assert [c["control_id"] for c in out["decision"]["conditions"]] == ["AM-2", "AM-5"]

        refused(client, store, "RXCQ-9307", gives(LEAD, "no duty"), 409, "No duty is below what the answers touch. RXUQ-3: ",
                "Answered yes, which touches RXAC-3 ", "The class is high risk or above (RX-AU-62)")
        refused(client, store, "RXCQ-9308", gives("EMP-3034", "high risk"), 409,
                "Linnea Torbett (EMP-3034), warehouse supervisor, does not hold this decision",
                "the AI governance lead, Talan Nancarrow (EMP-3693) or the data protection officer, Wenna Rosewarne (EMP-3692)")
        refused(client, store, "RXCQ-9301", gives(LEAD, "high risk"), 409, "RXUQ-8: ",
                "Not answered, so this cannot be set aside: RXAC-8 ", "(RX-AC-3)")


# ------------------------------------------------------------------ impact assessments, at the edges

def test_an_assessment_is_concluded_once(client, store):
    drafted(client, "RXDA-9306")
    applied(client, "RXDA-9306", concludes("RXDA-9306", OFFICER, GO))
    for person in (OFFICER, ABOVE):
        refused(client, store, "RXDA-9306", concludes("RXDA-9306", person, STOP, reason="Seen again, and refused."), 409,
                "A decision is already recorded on RXDA-9306, by Wenna Rosewarne (EMP-3692) on 30 Nov 2026: may go ahead.")


def test_a_project_with_an_open_question_may_be_stopped(client, store):
    drafted(client, "RXDA-9308")
    refused(client, store, "RXDA-9308", concludes("RXDA-9308", OFFICER, STOP), 422, "to may not go ahead needs a reason")
    out = applied(client, "RXDA-9308", concludes("RXDA-9308", OFFICER, STOP, reason="No retention is set."), "may not go ahead")
    assert out["decision"]["reason"] == "No retention is set."


def test_data_that_leaves_the_country_needs_a_condition(client, store):
    drafted(client, "RXDA-9303")
    refused(client, store, "RXDA-9303", concludes("RXDA-9303", OFFICER, GO), 409, "outside Meridia: a transfer (RX-DP-3)")
    applied(client, "RXDA-9303", concludes("RXDA-9303", OFFICER, CONDITIONS, conditions=["Trips are held in Meridia", "Speed is not kept"]),
            "with 2 conditions")


def test_a_pick_that_does_not_show_its_section_stops_the_project(client, store):
    for wrong, mark in (({"choice": "B9"}, "not a choice"), ({"quote": "kept for a year"}, "check the words"),
                        ({"choice": "V1", "quote": "data centre in Meridia"}, "check the source")):
        chosen = PICKS["RXDA-9306"][:3] + [{**PICKS["RXDA-9306"][3], **wrong}]
        version = drafted(client, "RXDA-9306", chosen)
        refused(client, store, "RXDA-9306", concludes("RXDA-9306", OFFICER, GO, version, picks=chosen), 409,
                f"RX-DP-4 Retention is marked {mark}: ")


def test_a_conclusion_rests_on_the_draft_its_picks_were_measured_for(client, store):
    asked = concludes("RXDA-9306", OFFICER, GO)
    refused(client, store, "RXDA-9306", asked, 409, "RXDA-9306 has no saved impact assessment with version 1. None is saved.")
    drafted(client, "RXDA-9306", change=lambda row: {**row, "mark": "transfer"} if row["item"].startswith("RX-DP-3") else row)
    refused(client, store, "RXDA-9306", asked, 409, "Version 1 marks RX-DP-3 transfer, and the records now show proposed")
    drafted(client, "RXDA-9306", change=lambda row: {**row, "what_the_records_show": 'B3: "kept for ever".'}
            if row["item"].startswith("RX-DP-4") else row)
    refused(client, store, "RXDA-9306", {**asked, "draft_version": 2}, 409, 'quotes "kept for ever", and B3 does not hold those words')
    # the draft rests the purpose on another passage of the brief than the picks sent
    drafted(client, "RXDA-9306", picks(("B2", "a name and a number plate")) + PICKS["RXDA-9306"][1:])
    refused(client, store, "RXDA-9306", {**asked, "draft_version": 3}, 409,
            "Version 3 does not rest on the picks sent: its row on RX-DP-1 does not stand on B1 alone, which the picks give.")
    drafted(client, "RXDA-9306")
    refused(client, store, "RXDA-9306", {**asked, "draft_version": 4, "picks": PICKS["RXDA-9306"][:3]}, 409,
            "Version 4 marks RX-DP-4 proposed, and the records now show not a choice: The answer gives no pick for it.")
    applied(client, "RXDA-9306", {**asked, "draft_version": 4})


@pytest.mark.parametrize("ident, rule, picked, other, false", [
    ("RXDA-9307", "RX-DP-2", "B2", "B1", "the alarm holds nothing about health"), ("RXDA-9303", "RX-DP-3", "V1", "V9", "data stays in Meridia")])
def test_a_row_that_a_condition_turns_on_rests_on_its_pick_as_well(client, store, ident, rule, picked, other, false):
    """The row of special category data and of a transfer names its passage. The review gives no words for it, so it quotes
    none; words it does quote stand in the passage."""
    asked = concludes(ident, OFFICER, CONDITIONS, conditions=["Seen only by those who need it"])

    def row_says(text, label):
        return drafted(client, ident, change=lambda row: {**row, "what_the_records_show": text, "source": f"{ident} {label}"}
                       if row["item"].startswith(rule) else row)

    for text, label, words in ((f'{other}: "{false}"', other, f"its row on {rule} does not stand on {picked} alone, which the picks give."),
                               (f'{picked}: "{false}"', picked, f'quotes "{false}", and {picked} does not hold those words.')):
        refused(client, store, ident, {**asked, "draft_version": row_says(text, label)}, 409, words)
    for left, right in ("\u201c\u201d", "\u2018\u2019", "''", "\u00ab\u00bb"):
        refused(client, store, ident, {**asked, "draft_version": row_says(f"{picked}: {left}{false}{right}", picked)}, 409,
                f'quotes "{false}", and {picked} does not hold those words.')
    quoted = next(p["quote"] for p in PICKS[ident] if p["choice"] == picked)
    applied(client, ident, {**asked, "draft_version": row_says(f'{picked}: "{quoted}".', picked)})


def test_a_row_may_quote_two_runs_of_its_passage(client, store):
    applied(client, "RXDA-9307", concludes("RXDA-9307", OFFICER, CONDITIONS, drafted(client, "RXDA-9307", change=lambda row: {
        **row, "what_the_records_show": 'B2: "medical condition" and "rescuer"'} if row["item"].startswith("RX-DP-2") else row),
        conditions=["Seen only by those who need it"]))


@pytest.mark.parametrize("source", ["B1 of RXDA-9307", "RXDA-9307 B1.", "RXDA-9307 (B1)", "RXDA-9307 B1, purpose", "RXDA-9307"])
def test_a_true_row_is_taken_in_every_form_of_its_source_and_with_a_short_word(client, source):
    version = drafted(client, "RXDA-9307", change=lambda row: {**row, "source": source, "what_the_records_show":
                      'B1: "an engineer working alone", and not "an" office.'} if row["item"].startswith("RX-DP-1") else row)
    applied(client, "RXDA-9307", concludes("RXDA-9307", OFFICER, CONDITIONS, version, conditions=["Seen only by those who need it"]))


def test_a_long_row_of_quotation_marks_does_not_hold_up_a_conclusion(client, store):
    drafted(client, "RXDA-9307", change=lambda row: {**row, "what_the_records_show": long_row("B2")}
            if row["item"].startswith("RX-DP-2") else row)
    asked = concludes("RXDA-9307", OFFICER, CONDITIONS, conditions=["Seen only by those who need it"])
    # a row of special category data need not quote, and marks that close no run quote nothing
    assert took(applied, client, "RXDA-9307", asked) < 5


def test_an_assessment_refuses_a_record_a_person_and_a_form_it_does_not_take(client, store):
    drafted(client, "RXDA-9307")
    asked = concludes("RXDA-9307", OFFICER, CONDITIONS, conditions=["Shown only while an alarm is open"])
    refused(client, store, "RXDA-9399", asked, 404, "RXDA-9399")
    refused(client, store, "RXDA-9307", {**asked, "decided_by": "EMP-9999"}, 404, "EMP-9999")
    refused(client, store, "RXDA-9307", {**asked, "decided_by": LEAD}, 409, "AI governance lead, does not hold this decision")
    refused(client, store, "RXDA-9307", {**asked, "decided_by": "EMP-3050"}, 409, "Cormick Bale (EMP-3050)")
    for more, words in (({"conditions": []}, "needs one condition or more"), ({"decision": GO}, "sent only for"),
                        ({"decision": STOP, "reason": "No safeguard is offered."}, "sent only for"),
                        ({"conditions": ["Shown  once", "shown once"]}, "is given twice"),
                        ({"conditions": ["Shown once", "\u3164"]}, "this text is blank"),
                        ({"picks": PICKS["RXDA-9307"] + PICKS["RXDA-9307"][:1]}, "two picks are for")):
        refused(client, store, "RXDA-9307", {**asked, **more}, 422, words, "Nothing was changed.")
    applied(client, "rxda-9307", asked)


# ------------------------------------------------------------------ classes, at the edges

def test_two_members_with_two_classes_leave_the_request_open(client, store):
    drafted(client, "RXCQ-9308")
    applied(client, "RXCQ-9308", gives(OFFICER, "high risk"), "the AI governance lead, Talan Nancarrow (EMP-3693)")
    refused(client, store, "RXCQ-9308", gives(LEAD, "prohibited", reason="It scores the drivers."), 409,
            "Wenna Rosewarne (EMP-3692) gave RXCQ-9308 the class high risk, and Talan Nancarrow (EMP-3693) gives prohibited.",
            "the request stays open")
    # a class given is not taken back, which the page and the description say
    refused(client, store, "RXCQ-9308", gives(OFFICER, "prohibited", reason="It scores the drivers."), 409, "One person decides once.")
    said = "A class given is not taken back, so the request stays open until the other member gives the same class."
    described = client.get("/privacy/openapi.json").json()["paths"]["/classification-requests/{classification_request_id}/classification"]
    page = (SPECS.parents[1] / "scenarios" / "privacy-decisions.md").read_text(encoding="utf-8")
    assert said in described["post"]["description"] and said in page
    out = applied(client, "RXCQ-9308", gives(LEAD, "high risk"), "with 6 conditions: AM-1, AM-2, AM-3, AM-4, AM-5 and AM-6")
    assert out["decision"]["approved_by"] == [OFFICER, LEAD]
    for person in (LEAD, OFFICER):
        refused(client, store, "RXCQ-9308", gives(person, "high risk"), 409, "A decision is already recorded on RXCQ-9308")


@pytest.mark.parametrize("ident, least, above", [("RXCQ-9304", "no duty", "transparency duty"), ("RXCQ-9302", "transparency duty", "high risk"),
                                                 ("RXCQ-9305", "high risk", "prohibited"), ("RXCQ-9303", "prohibited", None)])
def test_a_class_is_never_below_the_answers_and_above_them_needs_a_reason(client, store, ident, least, above):
    order = ["no duty", "transparency duty", "high risk", "prohibited"]
    drafted(client, ident)
    for given in order[:order.index(least)]:
        refused(client, store, ident, gives(LEAD, given, reason="It does little harm."), 409, f"The class is {least} or above (RX-AU-62).")
    if above:
        refused(client, store, ident, gives(LEAD, above), 409, f"is above what the answers touch, which is {least}")
        applied(client, ident, gives(LEAD, above, reason="Its use is to grow."))
        refused(client, store, ident, gives(OFFICER, above), 409, "needs a reason (RX-AU-62)")
        refused(client, store, ident, gives(OFFICER, least), 409, "the request stays open")
    else:
        applied(client, ident, gives(LEAD, least))
        out = applied(client, ident, gives(OFFICER, least), "RXAI-5 Workforce mood monitor is prohibited.")
        assert out["decision"]["conditions"] == []


def test_a_class_refuses_a_draft_a_record_and_a_person_that_do_not_hold(client, store):
    refused(client, store, "RXCQ-9306", gives(LEAD, "high risk"), 409, "RXCQ-9306 has no saved AI classification preparation with version 1")
    drafted(client, "RXCQ-9306", change=lambda row: {**row, "mark": "touches none"})
    refused(client, store, "RXCQ-9306", gives(LEAD, "high risk"), 409,
            "Version 1 marks RXUQ-5 touches none, and the records now show high-risk area")
    drafted(client, "RXCQ-9306")
    refused(client, store, "RXCQ-9399", gives(LEAD, "high risk", 2), 404, "RXCQ-9399")
    refused(client, store, "RXCQ-9306", gives("EMP-9999", "high risk", 2), 404, "EMP-9999")
    refused(client, store, "RXCQ-9306", gives(ABOVE, "high risk", 2), 409, "Rosamund Carvosso (EMP-3680)")
    refused(client, store, "RXCQ-9306", {**gives(LEAD, "low risk", 2)}, 422, "body.class")
    applied(client, "RXCQ-9306", gives(LEAD, "High Risk", 2))
    # an answer that changes between the two leaves the second member's draft untrue
    store.data["pv_ai_systems"]["RXAI-3"]["answers"][1]["answer"] = "yes"
    refused(client, store, "RXCQ-9306", gives(OFFICER, "high risk", 2), 409, "Version 2 marks RXUQ-2 touches none")


def test_a_member_who_owns_the_system_gives_no_class_on_it(client, store):
    store.data["pv_ai_systems"]["RXAI-3"]["owner_id"] = LEAD
    drafted(client, "RXCQ-9306")
    refused(client, store, "RXCQ-9306", gives(LEAD, "high risk"), 409, "owns RXAI-3 Press vision guard", "(RX-AU-1)",
            "the line manager of the AI governance lead, Rosamund Carvosso (EMP-3680)")
    applied(client, "RXCQ-9306", gives(OFFICER, "high risk"), "until the other member gives the same class.")
    out = applied(client, "RXCQ-9306", gives(ABOVE, "high risk"))
    assert out["decision"]["rule_ids"] == ["RX-AU-62", "RX-AU-1"]


# ------------------------------------------------------------------ both doors, the reset and the cases of the agents

def test_the_changes_are_the_same_over_mcp_and_the_reset_gives_the_start_back(client, store):
    asked = [("conclude_impact_assessment", {"assessment_id": "RXDA-9307"},
              concludes("RXDA-9307", OFFICER, CONDITIONS, conditions=["Shown only while an alarm is open"])),
             ("classify_ai_system", {"classification_request_id": "RXCQ-9306"}, gives(LEAD, "high risk"))]
    answers = {}
    for door in ("http", "mcp"):
        for name, ids, body in asked:
            ident = next(iter(ids.values()))
            drafted(client, ident)
            if door == "http":
                answers[name] = applied(client, ident, body)
                refused(client, store, ident, body, 409, "already")
            else:
                wrong, text = call(client, name, **ids, **body)
                assert not wrong and json.loads(text) == answers[name]
                wrong, text = call(client, name, **ids, **body)
                assert wrong and "HTTP 409" in text and "already" in text
        assert client.post("/admin/reset/privacy", headers=H).status_code == 200
        assert store.data == start()


def test_the_cases_of_the_agents_read_the_same_without_the_records_of_the_changes(client, store):
    specs = [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(SPECS.glob("*.yaml"))]
    asked = [(f"/{s['system']}" + s["read_path"] % c["id"], {"answer": json.dumps({"picks": c["picks"]})} if c.get("picks") else None)
             for s in specs if s["system"] == "privacy" for c in s["cases"]]
    assert len(asked) >= 30
    full = [client.get(p, headers=H, params=q).json() for p, q in asked]
    for name, idents in (("pv_dpia_requests", [f"RXDA-{n}" for n in range(9306, 9310)]),
                         ("pv_classification_requests", ["RXCQ-9306", "RXCQ-9307", "RXCQ-9308"])):
        for ident in idents:
            del store.data[name][ident]
    assert [client.get(p, headers=H, params=q).json() for p, q in asked] == full
