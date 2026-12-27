"""The ground every change stands on: the helper systems/decisions.py, the rules of who decides with their reads, and what
every change of every system must refuse. The cases of each system's changes are in its own test file."""
import json
import re
from datetime import date
from pathlib import Path
from typing import ClassVar, Literal

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import Field

from company_risk_compliance.common import make_subapp, reg
from company_risk_compliance.seed import build_all
from company_risk_compliance.seed_register import employee_of
from company_risk_compliance.systems import decisions as D
from company_risk_compliance.systems.picking import not_shown
from conftest import ALL_SYSTEMS, H, TODAY, took

END = "Nothing was granted."
BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "\u1160", "\u2800", "\ufeff", "\u00ad", " \u200b\t"]
HALVES = ["x\ud800", "\udfff", "\ude00\ud83d"]
NOT_WHOLE = [True, False, "1", 1.5, float("inf"), float("nan"), None, [1], {}]
NOT_AN_OBJECT = ["[]", "null", "1", '"x"', "", "{", "[{}]"]
SENT = {**H, "Content-Type": "application/json"}
# The set that holds the record a rule's holder is found on, for each change with a holder that depends on the record.
RECORDS = {"decide_declaration": "cp_declarations", "decide_remediation_action": "ct_remediation_actions",
           "set_self_assessment_ratings": "rk_self_assessments"}


def refused(call, *args, **kwargs) -> str:
    """The reason of a refusal of 409, which ends with the closing sentence."""
    with pytest.raises(HTTPException) as stop:
        call(*args, **kwargs)
    assert stop.value.status_code == 409 and stop.value.detail.endswith(" " + END)
    return stop.value.detail


# ------------------------------------------------------------------ the rules of who decides, and their reads

def test_every_rule_names_people_of_the_register(store):
    d = store.data
    rules = D.authority_rules(d)
    assert D.own_request_rule(d)["id"] == "RX-AU-1" and D.own_request_rule(d)["held_by"] == []
    for i, rule in rules.items():
        assert i == rule["id"] and rule["title"] and rule["words"].rstrip(")").rstrip("0123456789").strip()
        if rule["operation_id"] is None:
            continue
        assert rule["decision"] and rule["held_by"] and any(not h.get("when") for h in rule["held_by"]), i
        for h in rule["held_by"]:
            fixed = h["who"].startswith(("EMP-", "title "))
            records = [{}] if fixed else d[RECORDS[rule["operation_id"]]].values()
            assert records, i
            for record in records:
                people = D.found(d, h["who"], record)
                assert people, (i, h, record.get("id"))
                assert all(employee_of(d, e) for e in people), (i, h, record.get("id"))


def test_every_change_is_named_by_a_rule_and_decides_in_its_words(client, store):
    rules = D.authority_rules(store.data).values()
    for system, _, op, body in changes(client):
        mine = [r for r in rules if r["operation_id"] == op["operationId"]]
        assert mine, f"{op['operationId']}: no rule says who decides"
        assert "decided_by" in body["required"], op["operationId"]
        for field in ("decision", "rating", "class"):  # the fields that say what is decided
            words = set(enum_of(body["properties"].get(field, {})))
            if not words:
                continue
            assert words == {w for r in mine for w in r["decision"]}, op["operationId"]


@pytest.mark.parametrize("system, ids", [
    ("compliance", [11, 12, 13]), ("risk", [21, 22]), ("controls", [31, 32]), ("thirdparty", [41, 42, 43, 44, 45]),
    ("audit", [51, 52]), ("privacy", [61, 62])])
def test_each_system_reads_its_rules_after_the_one_for_every_change(client, store, system, ids):
    r = client.get(f"/{system}/authority-rules", headers=H)
    body = r.json()
    assert r.status_code == 200 and [x["id"] for x in body["items"]] == [f"RX-AU-{n}" for n in [1, *ids]]
    assert body["count"] == len(ids) + 1 and "RX-AU-1 stands for every change." in body["sentence"]
    for item in body["items"]:
        assert {k: v for k, v in item.items() if k != "held_now"} == D.authority_rules(store.data)[item["id"]]
        assert [h["employee_id"] for h in item["held_now"]] == [h["who"] for h in item["held_by"] if h["who"].startswith("EMP-")]
        assert all(h["title"] == employee_of(store.data, h["employee_id"])["title"] for h in item["held_now"])
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": f"get_{system}_authority_rules", "arguments": {}}}
    said = client.post(f"/{system}/mcp", headers=H, json=call).json()["result"]
    assert not said.get("isError") and json.loads(said["content"][0]["text"])["items"] == body["items"]
    assert client.get(f"/{system}/authority-rules").status_code == 401
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_a_rule_changed_in_one_store_is_not_changed_at_the_start_of_another(store):
    for rule in D.authority_rules(store.data).values():
        rule["held_by"].append({"as": "nobody", "who": "EMP-9999"})
        for part in (rule["decision"], rule["limit"]):
            if part:
                part.clear()
    rules = D.authority_rules(build_all(date.fromisoformat(TODAY))).values()
    assert all(h["who"] != "EMP-9999" for r in rules for h in r["held_by"])
    assert all(r["decision"] for r in rules if r["operation_id"]) and any(r["limit"] for r in rules)


def test_a_fixed_holder_has_the_title_the_rule_names(store):
    for i, rule in D.authority_rules(store.data).items():
        for h in rule["held_by"]:
            if h["who"].startswith("EMP-"):
                assert employee_of(store.data, h["who"])["title"] == h["as"], i


def test_the_titles_the_readme_says_nobody_has_are_held_by_nobody(store):
    page = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    titles = ("chief audit executive", "chief risk officer", "risk manager", "issue manager")
    assert "by a title that nobody in the register has: the {}, the {}, the {} and the {}.".format(*titles) in page
    assert not {e["title"] for e in store.data["rg_employees"].values()} & set(titles)


def test_a_rule_cites_only_rules_the_service_holds(store):
    held = {i for name, rows in store.data.items() if name.endswith("_rules") for i in rows}
    cited = {i for r in D.authority_rules(store.data).values() for i in re.findall(r"RX-[A-Z]{2}-[0-9]+", r["words"])}
    assert len(cited) >= 10 and cited <= held, cited - held


# ------------------------------------------------------------------ the helper

def test_the_parts_use_only_the_public_names_of_the_helper():
    for part in Path(D.__file__).parent.glob("*.py"):
        for names in re.findall(r"^from \.decisions import (\([^)]*\)|.*)$", part.read_text(encoding="utf-8"), re.M):
            assert not re.search(r"\b_\w", names), part.name


def test_a_holder_is_found_by_id_by_title_by_a_field_and_by_a_field_of_a_named_record(store):
    d = store.data
    declared, action = d["cp_declarations"]["RXGD-1"], d["ct_remediation_actions"]["RXRA-1"]
    assert D.found(d, "EMP-3683", {}) == ["EMP-3683"]
    assert D.found(d, "title compliance officer", {}) == ["EMP-3683"] and D.found(d, "title of nobody", {}) == []
    assert D.found(d, "declarant_id", declared) == ["EMP-3021"]
    assert D.found(d, "manager_id of rg_employees of declarant_id", declared) == ["EMP-3020"]
    assert D.found(d, "head_id of rg_departments of function_id", action) == ["EMP-3001"]
    assert D.found(d, "name of rg_departments of department_id of rg_employees of declarant_id", declared) == ["Procurement"]
    for record in ({}, {"declarant_id": "EMP-9999"}):
        assert D.found(d, "manager_id of rg_employees of declarant_id", record) == []


def test_the_role_is_held_or_the_refusal_names_who_holds_it(store):
    d = store.data
    declared = d["cp_declarations"]["RXGD-1"]
    assert D.must_hold(d, "RX-AU-11", declared, "EMP-3020", END) == "line manager of the declarant"
    said = refused(D.must_hold, d, "RX-AU-11", declared, "EMP-3683", END)
    assert said == ("Benedek Carnsew (EMP-3683), compliance officer, does not hold this decision. By RX-AU-11 it is held by "
                    f"the line manager of the declarant, Magnus Threlfall (EMP-3020). {END}")
    said = refused(D.must_hold, d, "RX-AU-52", {}, "EMP-3696", END)
    assert "the senior internal auditor, Elwyn Treganna (EMP-3694) or the internal audit manager, Gideon Ferrars (EMP-3058)" in said
    at_tier_1 = ("third-party risk manager",)  # who holds it only when the tier is tier 1
    assert D.must_hold(d, "RX-AU-43", {}, "EMP-3688", END, roles=at_tier_1) == "third-party risk manager"
    assert "held by the third-party risk analyst, Kenwyn Rowe" in refused(D.must_hold, d, "RX-AU-43", {}, "EMP-3688", END)
    assert "held by nobody the records name" in refused(D.must_hold, d, "RX-AU-11", {}, "EMP-3020", END)


def test_nobody_decides_on_their_own_request(store):
    d, words = store.data, {"declarant_id": "made the declaration RXGD-1"}
    declared = d["cp_declarations"]["RXGD-1"]
    D.not_own(d, declared, words, "EMP-3020", END)
    said = refused(D.not_own, d, declared, words, "EMP-3021", END, "The line manager decides.")
    assert ("(EMP-3021) made the declaration RXGD-1, and nobody decides on their own request (RX-AU-1). "
            "The line manager decides. ") in said


def test_the_line_manager_decides_in_place_of_a_person_whose_own_work_it_is(store):
    d, words = store.data, "prepared the workpaper"
    direct = {"as": "senior internal auditor", "rule_ids": ["RX-AU-52"]}
    assert D.who_decides(d, "RX-AU-52", {}, "EMP-3694", {"EMP-3695": words, None: words}, END) == direct
    # the preparer holds the role: the other holder decides, in the role the rule gives and not as a line manager
    own = {"EMP-3694": words}
    assert D.who_decides(d, "RX-AU-52", {}, "EMP-3058", own, END) == {"as": "internal audit manager", "rule_ids": ["RX-AU-52"]}
    assert refused(D.who_decides, d, "RX-AU-52", {}, "EMP-3694", own, END) == (
        "Elwyn Treganna (EMP-3694) prepared the workpaper, and nobody decides on their own request or their own work "
        f"(RX-AU-1). By RX-AU-52 the decision is then held by the internal audit manager, Gideon Ferrars (EMP-3058). {END}")
    # the one holder: the line manager in the register, found by the relation of the rule
    action, own = {"id": "RXRA-0", "function_id": "DEP-17"}, {"EMP-3030": "owns the action"}
    assert D.who_decides(d, "RX-AU-31", action, "EMP-3023", own, END) == {
        "as": "line manager of the head of the function", "rule_ids": ["RX-AU-31", "RX-AU-1"]}
    assert "then held by the line manager of the head of the function, Greer Ashworthy (EMP-3023)." in refused(
        D.who_decides, d, "RX-AU-31", action, "EMP-3030", own, END)
    said = refused(D.who_decides, d, "RX-AU-31", action, "EMP-3686", own, END)
    assert said.startswith("Clemency Bawden (EMP-3686), controls testing lead, does not hold this decision. By RX-AU-31 it is held by the line manager")
    # one whose work it is and who holds nothing hears who holds it
    assert "does not hold this decision" in refused(D.who_decides, d, "RX-AU-31", action, "EMP-3031", {"EMP-3031": "owns it"}, END)
    # the line manager is concerned as well: the next one up decides
    both = {"EMP-3030": "owns the action", "EMP-3023": "asked for the action"}
    assert D.who_decides(d, "RX-AU-31", action, "EMP-3060", both, END)["rule_ids"] == ["RX-AU-31", "RX-AU-1"]
    assert "held by nobody the records name" in refused(
        D.who_decides, d, "RX-AU-31", action, "EMP-3030", {**both, "EMP-3060": "asked as well"}, END)
    # with two members to decide, each keeps a place
    own = {"EMP-3693": "owns the system"}
    assert D.who_decides(d, "RX-AU-62", {}, "EMP-3692", own, END)["as"] == "data protection officer"
    assert D.who_decides(d, "RX-AU-62", {}, "EMP-3680", own, END)["as"] == "line manager of the AI governance lead"


def test_one_person_gives_one_of_several_decisions(store):
    d = store.data
    record = d["pv_classification_requests"]["RXCQ-9301"]
    D.not_twice(d, record, "EMP-3693", END)
    D.decide(store, record, decision="high risk", decided_by="EMP-3693", held_as="AI governance lead", rule_ids=["RX-AU-62"],
             field="approvals", one_of_several=True)
    D.not_twice(d, record, "EMP-3692", END)
    assert refused(D.not_twice, d, record, "EMP-3693", END) == (
        f"Talan Nancarrow (EMP-3693) has decided on RXCQ-9301 already, on 30 Nov 2026: high risk. One person decides once. {END}")


def test_a_decision_is_written_in_one_shape_and_made_once(store):
    d = store.data
    record = d["au_closure_requests"]["RXFC-9501"]
    D.once(d, record, END)
    made = D.decide(store, record, decision="send back", decided_by="EMP-3695", held_as="internal auditor", rule_ids=["RX-AU-51"], reason="Not all is done.")
    assert record["decision"] == made == {"decision": "send back", "decided_by": "EMP-3695", "decided_on": TODAY,
                                          "as": "internal auditor", "rule_ids": ["RX-AU-51"], "draft_version": None,
                                          "reason": "Not all is done.", "note": None}
    assert refused(D.once, d, record, END) == (
        f"A decision is already recorded on RXFC-9501, by Ruan Chenoweth (EMP-3695) on 30 Nov 2026: send back. {END}")
    case = d["rk_notification_cases"]["RXNC-9001"]
    same = dict(decided_by="EMP-3683", held_as="compliance officer", rule_ids=["RX-AU-21"], field="regime_decisions")
    D.decide(store, case, decision="notify", item="RXNM-2", **same)
    D.once(d, case, END, field="regime_decisions", item="RXNM-1")
    assert "recorded on RXNM-2 in RXNC-9001" in refused(D.once, d, case, END, field="regime_decisions", item="RXNM-2")
    D.decide(store, case, decision="do not notify", item="RXNM-1", **same)
    assert [x["item"] for x in case["regime_decisions"]] == ["RXNM-2", "RXNM-1"]


def measure(item, standing):
    return {"item": item, "title": "Title", "standing": standing, "sentence": f"The sentence on {item}.", "source": "-"}


def draft(*rows, version=2):
    return {"version": version, "rows": [{"item": i, "mark": m, "what_the_records_show": t, "source": s} for i, m, t, s in rows]}


def test_a_draft_is_found_by_its_version(store):
    record = {"id": "RXFC-9501", "preparation_drafts": [draft(version=1), draft(version=2)]}
    assert D.saved_draft(record, "preparation_drafts", 2, "preparation", END)["version"] == 2
    assert "RXFC-9501 has no saved preparation with version 3. The saved versions are 1 and 2." in refused(
        D.saved_draft, record, "preparation_drafts", 3, "preparation", END)
    assert "None is saved." in refused(D.saved_draft, {"id": "RXFC-9501"}, "preparation_drafts", 1, "preparation", END)


def test_a_draft_agrees_only_when_every_row_shows_the_present_standing():
    measures = [measure("R-1", "met"), measure("R-10", "missing"), measure("R-1.2", "met"), measure("Untagged", "met")]
    rows = [("R-1 Title", "met", "x", "-"), ("r-10", "missing", "x", "-"), ("R-1.2: Title", "met", "x", "-"), ("Untagged  cost", "met", "x", "-")]
    D.draft_agrees(draft(*rows), measures, END)
    said = refused(D.draft_agrees, draft(rows[0], ("R-10 Title", "met", "x", "-"), *rows[2:]), measures, END)
    assert said == f"Version 2 marks R-10 met, and the records now show missing: The sentence on R-10. {END}"
    assert "has no row on R-10, and the records now show missing" in refused(D.draft_agrees, draft(rows[0], *rows[2:]), measures, END)
    assert 'has a row on "R-11 Title", which the system does not measure here' in refused(
        D.draft_agrees, draft(*rows, ("R-11 Title", "met", "x", "-")), measures, END)
    assert "marks R-1 missing" in refused(D.draft_agrees, draft(*rows, ("R-1 again", "missing", "x", "-")), measures, END)
    stale = draft(rows[0], ("R-10", "met", "x", "-"))
    D.draft_agrees(stale, measures, END, item="R-1")
    refused(D.draft_agrees, stale, measures, END, item="R-10")
    refused(D.draft_agrees, stale, measures, END, item="R-1.2")


def test_the_words_a_draft_quotes_stand_in_the_note_it_names():
    def fault(quote, text, missing):
        return None if quote in text else missing

    entries = {"N1": 'The client says "expired".', "N2": "Renewed it."}
    good = ("IT-RS-1 Cause", "proposed", 'N1 of 28 Nov 2026 at 09:00: "client says "expired"".', "SDT-1 n1")
    assert D.quotes_hold(draft(good, ("IT-RS-4", "met", "In time.", "SDT-1")), entries, END, fault) == {
        "IT-RS-1 Cause": {"note": "N1", "quote": 'client says "expired"'}}
    for text, source, said in (('N2: "Replaced it"', "SDT-1 N2", 'quotes "Replaced it", and N2 does not hold those words.'),
                               ('N7: "Renewed it"', "SDT-1 N7", 'rests on "SDT-1 N7", which is not one of the 2 notes'),
                               ("Renewed it", "SDT-1 N2", "quotes no words of N2"), ('""', "SDT-1 N2", "quotes no words of N2"),
                               ('"Renewed it"', "-", 'rests on "-"')):
        assert said in refused(D.quotes_hold, draft(("IT-RS-2", "proposed", text, source)), entries, END, fault)


def test_each_run_of_quoted_words_is_held_against_the_note_in_every_kind_of_quotation_mark():
    entries = {"N1": 'The drivers\' cards were changed. A sign says "closed".', "N2": "Nothing."}

    def said_of(text, mark="proposed", **more):
        rows = draft(("RX-1 Aim", mark, text, "SDT-1 N1"))
        return D.quotes_hold(rows, entries, END, not_shown, may=("short",), **more)

    for left, right in ('""', "\u201c\u201d", "\u201e\u201c", "\u00ab\u00bb", "\u2039\u203a", "''", "\u2018\u2019", "``"):
        true, false = f"{left}cards were changed{right}", f"{left}cards were sold{right}"
        assert said_of(f"N1: {true}, and {left}a sign says{right}.")["RX-1 Aim"]["quote"] == "cards were changed, a sign says"
        for text in (f"N1: {false}.", f"N1: {true} and {false}", f"N1: {false} and {true}"):
            for mark in ("proposed", "short"):
                assert 'quotes "cards were sold", and N1 does not hold those words.' in refused(said_of, text, mark)
    assert 'quotes "cards were sold"' in refused(said_of, 'N1: "cards were sold')  # a mark that is not closed
    assert said_of('N1: "A sign says "closed"".')["RX-1 Aim"]["quote"] == 'A sign says "closed"'
    assert 'quotes "cards were sold"' in refused(said_of, "N1: \"A sign says \"closed\"\", 'cards were sold'.")
    # an apostrophe is no quotation mark, and a row that need not quote may quote none
    assert said_of("The drivers' cards and the owner's sign.", "short") == {}
    assert "quotes no words of N1" in refused(said_of, "The drivers' cards and the owner's sign.")
    # with the ids of what is measured, a refusal repeats no words of the draft
    assert refused(said_of, 'N1: "cards were sold"', ids=["RX-1"]) == (
        f"Version 2, on RX-1, quotes words, and N1 does not hold those words. {END}")
    assert refused(D.quotes_hold, draft(("RX-1 Aim", "proposed", '"cards"', "A name")), entries, END, not_shown, ids=["RX-1"]) == (
        f"Version 2, on RX-1, rests on a source that is not one of the 2 notes of the record. {END}")


def test_a_short_run_that_stands_in_the_note_is_no_fault_beside_a_longer_one():
    entries = {"N1": "Sample: 25 shifts picked at random."}

    def said_of(text, mark="proposed"):
        return D.quotes_hold(draft(("RX-1 Aim", mark, text, "SDT-1 N1")), entries, END, not_shown, may=("short",))

    for text in ('N1: "Sample: 25 shifts picked at random.", so "25" were tested.', "N1: '25' of \u201c25 shifts\u201d."):
        assert "25" in said_of(text)["RX-1 Aim"]["quote"].split(", ")
    assert said_of('N1 gives "25".', "short")["RX-1 Aim"]["quote"] == "25"  # a row that need not quote rests on no words
    assert 'quotes "25", and the words of a pick hold three letters or figures or more.' in refused(said_of, 'N1: "25", of "at".')
    for text in ('N1: "25 shifts", so "24" were tested.', 'N1: "24", of "25 shifts".', 'N1: "25 shifts", "25" and "5".'):
        for mark in ("proposed", "short"):  # a short run that the note does not hold as a whole word
            assert "N1 does not hold those words" in refused(said_of, text, mark)


def test_with_the_measures_the_note_of_a_row_is_the_passage_picked_for_it():
    entries = {"W1": "The aim.", "W3": "Sample: 25 shifts."}
    measures = [{**measure("RX-1", "noted"), "facts": {"passage": "W1"}}, {**measure("RX-3", "noted"), "facts": {"passage": "W3"}},
                {**measure("RX-5", "none"), "facts": {}}]
    for source in ("W3 of WP-9", "WP-9 W3.", "WP-9 (W3)", "WP-9 W3, sample", "WP-9", "WP-9 W3", "WP-9 w3"):
        rows = draft(("RX-3 Sample", "proposed", 'W3: "25 shifts"', source))
        assert D.quotes_hold(rows, entries, END, not_shown, measures=measures)["RX-3 Sample"] == {"note": "W3", "quote": "25 shifts"}
        rows = draft(("RX-3 Sample", "proposed", 'W3: "the aim"', source))
        assert "W3 does not hold those words" in refused(D.quotes_hold, rows, entries, END, not_shown, measures=measures)
    # a measure with no passage leaves the note to the source
    rows = draft(("RX-5 End", "proposed", '"25 shifts"', "WP-9 W3."))
    assert 'rests on "WP-9 W3.", which is not one of the 2 notes' in refused(D.quotes_hold, rows, entries, END, not_shown, measures=measures)


LONG = 40_000  # characters


@pytest.mark.parametrize("unit", [*(f" {q}a" for q in "'\"\u2018\u2019\u201a\u201b\u0060\u00b4\u201c\u201d\u201e\u201f\u00ab\u00bb\u2039\u203a\uff02"),
                                  " 'a \u201cb \u2018c \u00abd `e \u201ef", "'", '"', "'\"", "a' ", "' ", "'cards were changed' "], ids=ascii)
def test_a_long_row_of_quotation_marks_is_checked_in_time_that_grows_with_its_length(unit):
    """A pattern that looks for the end of a run again from every mark takes many times as long."""
    row = draft(("RX-1 Aim", "proposed", "N1: " + unit * (LONG // len(unit)), "SDT-1 N1"))

    def check():
        try:
            D.quotes_hold(row, {"N1": "The cards were changed."}, END, not_shown)
        except HTTPException as refusal:
            assert refusal.status_code == 409

    assert took(check) < 5


def test_quoted_runs_are_taken_from_left_to_right():
    for text, runs in (("'a' 'b'", ["a", "b"]), ("'a \"b\" c'", ["a \"b\" c"]), ("\"a 'b' c\" 'd'", ["a 'b' c", "d"]), ("''a'", ["'a"]),
                       ("'a b", []), ("'a \"b c", ["b c"]), ("drivers' and 'owners' cards'", ["owners"]), ("'it's so'", ["it's so"]),
                       ("' a' 'b '", []), ("a \"b", ["b"]), ("\"\"", [""])):
        assert [text[a:b] for a, b in D.quoted_spans(text)] == runs, text


def test_a_draft_rests_on_the_choices_picked_and_on_no_other():
    labels = ["W1", "W2", "W3"]
    measures = [{**measure("R-1", "met"), "facts": {"passage": "W1"}}, {**measure("R-2", "met"), "facts": {"passage": "W3"}},
                {**measure("R-3", "none"), "facts": {}}]
    good = [("R-1 Aim", "met", 'W1: "the aim".', "WP-9 W1"), ("R-2", "met", "The sample is short.", "WP-9 w3"), ("R-3", "none", "Not in W2.", "WP-9")]
    D.rests_on_the_picks(draft(*good), measures, labels, END)
    for text, source in (('W2: "the aim".', "WP-9 W2"), ('W2: "the aim".', "WP-9 W1"), ("The aim.", "WP-9"), ("The aim.", "WP-9 W12")):
        said = refused(D.rests_on_the_picks, draft(("R-1 Aim", "met", text, source), *good[1:]), measures, labels, END)
        assert said == f"Version 2 does not rest on the picks sent: its row on R-1 does not stand on W1 alone, which the picks give. {END}"


def test_the_pages_say_which_refusals_end_with_the_closing_sentence():
    here = Path(__file__).resolve().parents[1]
    pages = [*sorted((here / "scenarios").glob("*-decisions.md")), here / "README.md"]
    assert len(pages) == 7
    for page in pages:  # a refusal of 422 names the field, and ends as the form of the request does
        text = page.read_text(encoding="utf-8")
        assert not re.search(r"A refusal (ends|gives)", text), page.name
        assert page.name != "README.md" or "A refusal of 404 or 409 gives the reason and ends by saying that nothing was done" in text


def test_a_read_called_through_its_route_measures_as_over_http(app, client):
    def system(name):
        return next(r.app for r in app.routes if getattr(r, "path", "") == "/" + name)

    over_http = client.get("/audit/closure-requests/RXFC-9501/review", headers=H).json()
    assert {"demo_data": True, **D.measured(system("audit"), "get_closure_request_review", "RXFC-9501")} == over_http
    with pytest.raises(HTTPException) as stop:
        D.measured(system("audit"), "get_closure_request_review", "RXFC-9999")
    assert stop.value.status_code == 404
    picks = [D.Pick(item="category", choice="K1", quote="Fraud or theft")]
    rows = D.measured(system("compliance"), "get_speak_up_review", "RXSR-9401", answer=D.answer_of(picks))
    asked = {"answer": json.dumps({"picks": [{"item": "category", "choice": "K1", "quote": "Fraud or theft"}]})}
    assert {"demo_data": True, **rows} == client.get("/compliance/speak-up/reports/RXSR-9401/review", headers=H, params=asked).json()
    assert rows["added_by_the_company"]["standing_by_item"]["RX-SU-4"] == "proposed"


# ------------------------------------------------------------------ the fields of a change, on a change of the test's own

class TrialBody(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("send back",)
    decision: Literal["approve", "send back"] = Field(..., description="The decision.")
    title: D.Text = Field(..., description="A title.")
    draft_version: D.Version
    ends_on: D.Day = Field("2026-12-31", description="The last day.")
    sent_at: D.Minute = Field("2026-11-30T10:00", description="The time.")
    at: D.Clock = Field("09:30", description="The time on the company date.")
    picks: D.Picks = []
    seats: D.Whole = Field(1, description="The seats.")
    reason: D.Reason = ""
    why: D.NeededReason = "It is needed."
    note: D.Note = ""


@pytest.fixture()
def trial(app) -> TestClient:
    """A system with one change, built from the helper, on the closure requests of the store."""
    ctx = app.state.ctx
    sub: FastAPI = make_subapp(ctx, key="trial", title="Trial", summary_line="Trial", description="A trial.")

    def decide_trial(request_id: str, body: TrialBody):
        d = ctx.store.data
        record = D.record_or_404(d["au_closure_requests"], "closure request", request_id, END)
        D.person_or_404(d, body.decided_by, END)
        return {"applied": True, "decision": D.decide(ctx.store, record, decision=body.decision, decided_by=body.decided_by,
                held_as="", rule_ids=[], reason=body.reason, note=body.note, sent=body.model_dump())}

    reg(sub, "post", "/requests/{request_id}/decision", "decide_trial", "Decide a trial (change)", "A trial.")(decide_trial)
    return TestClient(sub, raise_server_exceptions=False)


RIGHT = {"decided_by": "EMP-3018", "decision": "approve", "title": "A title", "draft_version": 1}
PATH = "/requests/RXFC-9501/decision"


def send(client, path, body) -> tuple:
    r = client.post(path, headers=SENT, content=body if isinstance(body, str) else json.dumps(body))
    assert r.json()["applied"] is (r.status_code == 200), r.text
    return r.status_code, r.json().get("detail") or r.json()["decision"]


def test_the_fields_take_what_they_say(trial):
    for extra, field, kept in (({"decided_by": " emp-3018 "}, "decided_by", "EMP-3018"), ({"draft_version": 1.0}, "draft_version", 1),
                               ({"decision": "Send Back", "reason": "No way back out."}, "decision", "send back"),
                               ({"ends_on": "2028-02-29"}, "ends_on", "2028-02-29"),
                               # a year below 1000 is written with its zeros, and is taken as written on every system
                               *(({"ends_on": x}, "ends_on", x) for x in ("0001-01-01", "0999-12-31", "9999-12-31")),
                               ({"sent_at": "0001-01-01T00:00"}, "sent_at", "0001-01-01T00:00"), ({"reason": "ten chars."}, "reason", "ten chars."),
                               ({"title": "caf\u00e9 \U0001f600"}, "title", "caf\u00e9 \U0001f600"), ({"seats": 2.0}, "seats", 2),
                               ({"at": "00:00"}, "at", "00:00"),
                               ({"picks": [{"item": "who", "choice": "none"}]}, "picks", [{"item": "who", "choice": "none", "quote": ""}]),
                               *(({"note": b, "reason": b}, "note", "") for b in BLANKS)):
        status, made = send(trial, PATH, {**RIGHT, **extra})
        assert status == 200 and made["sent"][field] == kept, (extra, made)
    assert made["note"] is None and made["reason"] is None


def test_the_fields_refuse_what_they_do_not_take_and_change_nothing(trial, store):
    bad = [("title", x) for x in BLANKS + HALVES + [None, 5]] + [("note", x) for x in HALVES] + [("reason", x) for x in HALVES]
    bad += [("why", x) for x in (*BLANKS, *HALVES, "too short", None)]
    bad += [("reason", x) for x in ("ok", "too short", "a         b", "short\u200b\u200b\u200b\u200b\u200b\u200b", "a\u3164\u3164\u3164\u3164\u3164\u3164\u3164\u3164\u3164")]
    bad += [("decided_by", x) for x in (*BLANKS, *HALVES, "Kit Sandercock", "EMP-301", "EMP-30188", "EMP-\u0663\u0660\u0661\u0668", "EMP-3018\nx", 3018, None)]
    bad += [(f, x) for f in ("draft_version", "seats") for x in (*NOT_WHOLE, 0, -1)] + [("decision", x) for x in ("refuse", "", None, 1)]
    bad += [("ends_on", x) for x in ("2026-02-29", "2026-13-01", "2026-1-5", "30 Nov 2026", "2026-11-30T10:00", "", 5, None, "\u0662026-11-30", *HALVES)]
    bad += [("ends_on", x) for x in ("0000-01-01", "02026-11-30", "2026-11-30 ", "2026-11-30\n", "\uff12026-11-30", "2026/11/30", "20261130", "999-12-31")]
    bad += [("sent_at", x) for x in ("2026-11-30T24:00", "2026-11-30T10:60", "2026-11-30 10:00", "2026-11-30T10:00:00", "10:00", "")]
    bad += [("at", x) for x in ("24:00", "10:60", "9:30", "10:00:00", "10.00", "2026-11-30T10:00", "", 1000, None, "\u0661\u0660:00", *HALVES)]
    pick = {"item": "who", "choice": "S1", "quote": "the words"}
    bad += [("picks", x) for x in ([], None, "S1", {}, [None], ["who"], [[]], [{**pick, "sure": True}], [pick, {**pick, "item": " WHO "}])]
    bad += [("picks", [{**pick, f: x}]) for f in ("item", "choice") for x in (*BLANKS, *HALVES, None, 1)]
    bad += [("picks", [{**pick, "quote": x}]) for x in (*HALVES, None, 1)] + [("picks", [{"item": "who"}]), ("picks", [{"choice": "S1"}])]
    for field, value in bad:
        status, said = send(trial, PATH, {**RIGHT, field: value})
        assert status == 422 and f"body.{field}" in said, (field, ascii(value), said)
    status, said = send(trial, PATH, {**RIGHT, "decision": "send back"})
    assert status == 422 and "to send back needs a reason. Nothing was changed." in said
    assert send(trial, PATH, {**RIGHT, "decision": "send back", "reason": "\u3164"})[0] == 422
    assert send(trial, PATH, {**RIGHT, "role": "IT manager"})[0] == 422
    for body in NOT_AN_OBJECT:
        assert send(trial, PATH, body)[0] == 422, body
    assert send(trial, "/requests/RXFC-9999/decision", RIGHT) == (
        404, f"No closure request with id RXFC-9999. The system holds no closure request with that id. {END}")
    assert send(trial, PATH, {**RIGHT, "decided_by": "EMP-9999"}) == (
        404, f"No employee with id EMP-9999. The register holds no person with that id. {END}")
    assert store.data == build_all(date.fromisoformat(TODAY))


# ------------------------------------------------------------------ every change of every system

def whole(form, forms: dict):
    """A form with every form it refers to written out in its place."""
    if isinstance(form, list):
        return [whole(x, forms) for x in form]
    if not isinstance(form, dict):
        return form
    out = {k: whole(v, forms) for k, v in form.items() if k not in ("$ref", "allOf")}
    for part in ([form] if "$ref" in form else form.get("allOf", [])):
        out = {**(whole(forms[part["$ref"].split("/")[-1]], forms) if "$ref" in part else whole(part, forms)), **out}
    return out


def enum_of(form: dict) -> list:
    return [x for x in form.get("enum", []) if x is not None]


def changes(client) -> list:
    """Every change served: its system, its path with the example ids of its description, the operation and its body."""
    out = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        for path, item in doc["paths"].items():
            for op in item.values():
                if op["x-effect"] != "change":
                    continue
                body = whole(op["requestBody"]["content"]["application/json"]["schema"], doc.get("components", {}).get("schemas", {}))
                for p in op["parameters"]:
                    example = re.search(r"for example ([A-Z0-9-]+)", p["description"]).group(1)
                    path = path.replace("{" + p["name"] + "}", example)
                out.append((system, f"/{system}{path}", op, body))
    return out


def a_value(form: dict):
    """A value of the form of a field."""
    if enum_of(form):
        return enum_of(form)[0]
    if form["type"] == "array":
        return [a_value(form["items"])]
    if form["type"] == "object":
        inside = form.get("properties") or {"RXR-1": form["additionalProperties"]}
        return {name: a_value(held) for name, held in inside.items()}
    return {"integer": 1, "string": form.get("example") or "A text of some length", "boolean": True}[form["type"]]


def out_of_form(form: dict, needed: bool) -> list:
    """Values a field must refuse: of another kind, blank where a text is needed, and half of a character pair anywhere."""
    kind = form["type"]
    out = [] if form.get("nullable") else [None]
    if kind == "string":
        return out + HALVES + [1, [], {}] + (BLANKS if needed or enum_of(form) else [])
    if kind == "array":
        return out + ["x", 1, {}] + [[x] for x in out_of_form(form["items"], True)]
    if kind == "object":
        right, inside = a_value(form), form.get("properties", {})
        return out + ["x", 1, []] + [{**right, name: x} for name in right for x in out_of_form(
            inside.get(name) or form["additionalProperties"], name in form.get("required", []) or not inside)]
    return out + [x for x in NOT_WHOLE if x is not None] if kind == "integer" else out + ["x", 2, [], {}]


def right_form(body: dict) -> dict:
    """A body whose every field has its form. Whether the rules allow it is another question."""
    return {**{f: a_value(form) for f, form in body["properties"].items()}, "decided_by": "EMP-3018"}


def holds_half(value) -> bool:
    return bool(re.search("[\ud800-\udfff]", json.dumps(value, ensure_ascii=False)))


def refuses_what_is_out_of_form(client, store, name: str, path: str, op: dict, body: dict) -> None:
    start, right = build_all(date.fromisoformat(TODAY)), right_form(body)
    for sent in NOT_AN_OBJECT + [{}, {**right, "role": "IT manager"}]:
        assert send(client, path, sent)[0] == 422, (name, sent)
    for field, form in body["properties"].items():
        assert form.get("description"), (name, field)
        for value in out_of_form(form, field in body["required"]):
            status, said = send(client, path, {**right, field: value})
            assert status == 422 and f"body.{field}" in said, (name, field, ascii(value), said)
    assert store.data == start, name


def test_every_change_refuses_a_body_out_of_form_and_changes_nothing(app, store):
    with TestClient(app, raise_server_exceptions=False) as client:
        for system, path, op, body in changes(client):
            name, right = op["operationId"], right_form(body)
            refuses_what_is_out_of_form(client, store, name, path, op, body)
            for field, form in body["properties"].items():
                for value in [x for x in out_of_form(form, False) if holds_half(x)][:1]:
                    ids = dict(zip([p["name"] for p in op["parameters"]], re.findall(r"[A-Z]{2,4}-[0-9A-Z-]+", path)))
                    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                            "params": {"name": name, "arguments": {**ids, **right, field: value}}}
                    r = client.post(f"/{system}/mcp", headers=SENT, content=json.dumps(call)).json()["result"]
                    assert r["isError"] and r["content"][0]["text"].startswith("HTTP 422"), (name, field, r)
            assert store.data == build_all(date.fromisoformat(TODAY)), name


def test_the_check_of_every_change_reaches_into_lists_and_maps(app, trial, store):
    """The check above on the change of this file, which has a list of picks and is served by no system."""
    sub = trial.app
    form = sub.openapi()
    op = form["paths"]["/requests/{request_id}/decision"]["post"]
    body = whole(op["requestBody"]["content"]["application/json"]["schema"], form["components"]["schemas"])
    assert enum_of(body["properties"]["decision"]) == ["approve", "send back"]
    assert body["properties"]["picks"]["items"]["properties"].keys() == {"item", "choice", "quote"}
    refuses_what_is_out_of_form(trial, store, "decide_trial", PATH, op, body)
    mapped = {"type": "object", "additionalProperties": {"type": "string", "enum": ["low", "high"]}}
    assert a_value(mapped) == {"RXR-1": "low"} and {"RXR-1": HALVES[0]} in out_of_form(mapped, True)
    assert None not in out_of_form({"type": "string", "nullable": True}, False)


def test_every_change_refuses_a_record_and_a_person_that_are_not_held(app, store):
    start = build_all(date.fromisoformat(TODAY))
    with TestClient(app, raise_server_exceptions=False) as client:
        for system, path, op, body in changes(client):
            right = right_form(body)
            asked = [(path.replace(ident, "ZZZ-0"), right, "ZZZ-0") for ident in re.findall(r"[A-Z]{2,4}-[0-9A-Z-]+", path)]
            for wrong, sent, named in [*asked, (path, {**right, "decided_by": "EMP-9999"}, "EMP-9999")]:
                status, said = send(client, wrong, sent)
                assert status == 404 and named in said, (op["operationId"], status, said)
                assert re.search(r"Nothing was \w+\.$", said), (op["operationId"], said)
            assert store.data == start, op["operationId"]


def test_the_description_of_every_change_names_its_refusals(client):
    for _, _, op, _ in changes(client):
        assert all(code in op["description"] for code in ("422", "404", "409")), op["operationId"]
        assert re.search(r"Nothing was \w+\.$", op["description"]), op["operationId"]
