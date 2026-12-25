"""What every change made by a named member of staff rests on: the helpers of systems/decisions.py, the decision rules, and
the things every change of every system must do."""
import copy
import json
from pathlib import Path

import pytest
from fastapi import HTTPException
from pydantic import Field, ValidationError

from manufacturer_demo.common import ForgivingModel
from manufacturer_demo.systems import decisions as dec
from conftest import ALL_SYSTEMS, H, TODAY

ROOT = Path(__file__).resolve().parent.parent
RULES_OF = {"erp": [1, 2, 3, 12, 13, 16], "qms": [1, 2, 3, 4, 5, 6, 7, 15], "cmms": [1, 2, 3, 9, 10, 11], "mes": [1, 2, 3, 8],
            "ehs": [1, 2, 14]}
RULES_PAGE = {"erp": "erp-8-decisions", "qms": "qms-13-decisions", "cmms": "cmms-6-decisions", "mes": "mes-6-decisions",
              "ehs": "ehs-2-decisions"}
BLANKS = ["", "   ", "\t\n", "\u00a0", "\u200b", " \u00a0\t\u3000\ufeff", "\u3164", "\u034f", "\ufe0f", "\ufe00 ",
          "\u17b4", "\u17b5\u180b", "\U000e0100"]


def refusal(call, *args, **kw) -> str:
    with pytest.raises(HTTPException) as caught:
        call(*args, **kw)
    assert caught.value.status_code == 409
    return caught.value.detail


class Body(ForgivingModel):
    decided_by: dec.StaffId = Field(..., description="Who decides.")
    grounds: dec.WrittenText = "as measured"
    note: dec.OptionalText = ""
    day: dec.Day = "2026-12-01"
    draft_version: dec.DraftVersion = 1


# ------------------------------------------------------------ the fields of a body

@pytest.mark.parametrize("blank", BLANKS)
def test_a_blank_is_nobody_and_says_nothing(blank):
    assert dec.clean(blank) == ""
    for field in ("decided_by", "grounds"):
        with pytest.raises(ValidationError) as caught:
            Body(**{"decided_by": "EMP-406", field: blank})
        assert "blank" in str(caught.value) and "Nothing was changed." in str(caught.value)
    assert Body(decided_by="EMP-406", note=blank).note == ""


def test_a_field_is_read_without_the_blanks_around_it():
    body = Body(decided_by="\u00a0emp-406 ", grounds=" two words\t", day=" 2028-02-29 ", draft_version=2)
    assert (body.decided_by, body.grounds, body.day, body.draft_version) == ("EMP-406", "two words", "2028-02-29", 2)


@pytest.mark.parametrize("field, value", [
    ("decided_by", None), ("decided_by", 406), ("decided_by", ["EMP-406"]), ("decided_by", "E" * 41), ("decided_by", "\ud800"),
    ("grounds", "x" * 2001), ("grounds", "a\ud800b"), ("note", 5), ("note", "\udfff"),
    ("day", "2026-02-30"), ("day", "2026-12-01T10:00:00+02:00"), ("day", "20261201"), ("day", "9999-12-31"), ("day", 20261201),
    ("day", "2026-W48-1"), ("day", ""), ("day", None),
    ("draft_version", 0), ("draft_version", -1), ("draft_version", True), ("draft_version", 10 ** 30), ("draft_version", 1.5),
    ("draft_version", None)])
def test_odd_input_is_refused_by_the_form(field, value):
    with pytest.raises(ValidationError):
        Body(**{"decided_by": "EMP-406", field: value})


# ------------------------------------------------------------ the person, the draft, the decision taken once

def test_a_refusal_gives_the_reason_the_rule_and_that_nothing_was_done():
    assert dec.refuse("The lot is short by 3.", "DR-12").detail == "The lot is short by 3 (DR-12). Nothing was changed."
    assert dec.refuse("It was sent before", end="Nothing was sent.").detail == "It was sent before. Nothing was sent."


def test_the_person_is_looked_up_with_role_and_plant(store):
    d = store.data
    assert dec.person_for(d, " emp-406", "quality engineer", "PLT-1")["id"] == "EMP-406"
    assert dec.person_for(d, "EMP-415", ("quality engineer", "quality manager"))["role"] == "quality manager"
    assert refusal(dec.person_for, d, "EMP-999", "quality engineer") == (
        "The ERP holds no person with id EMP-999 (DR-1). Nothing was changed.")
    assert refusal(dec.person_for, d, "EMP-420", ("quality engineer", "quality manager")) == (
        "EMP-420 Jonah Pike is operator, and this belongs to the quality engineer or the quality manager (DR-1). Nothing was "
        "changed.")
    assert refusal(dec.person_for, d, "EMP-407", "quality engineer", "PLT-1") == (
        "EMP-407 Saskia Drey works at PLT-2 Fenmarch Works, and this belongs to the quality engineer at PLT-1 Ostler Lane "
        "Works (DR-1). Nothing was changed.")
    for blank in BLANKS + [None]:
        assert refusal(dec.person_for, d, blank, "quality engineer") == "No person is named (DR-1). Nothing was changed."


def test_the_plant_of_a_place_is_told_or_the_change_is_refused(store):
    assert [dec.plant_at(store.data, x) for x in ("WC-111", "LN-21", "PLT-2")] == ["PLT-1", "PLT-2", "PLT-2"]
    for place in ("WC-999", None, ""):
        assert "cannot be told" in refusal(dec.plant_at, store.data, place)


def test_a_decision_rests_on_a_saved_draft_that_still_holds():
    record = {"id": "NCR-1"}
    assert refusal(dec.saved_draft, record, "drafts", 1, "review") == (
        "NCR-1 has no review with version 1, none saved. Save the review first (DR-3). Nothing was changed.")
    record["drafts"] = [{"version": 1, "proposal": "wait"}, {"version": 2, "proposal": "go"}]
    assert "with version 3, 2 versions saved" in refusal(dec.saved_draft, record, "drafts", 3, "review")
    draft = dec.saved_draft(record, "drafts", 1, "review")
    dec.still_true("NCR-1", draft, "wait", "review")
    assert refusal(dec.still_true, "NCR-1", draft, "go", "review") == (
        'Version 1 of the review of NCR-1 says "wait", and the rules give "go". Save the review again first (DR-3). Nothing '
        "was changed.")


def test_a_decision_is_taken_once_and_kept_with_who_and_when(app, store):
    ctx = app.state.ctx
    record = {"id": "NCR-1", "disposition": None}
    dec.once(store.data, record, "disposition", "a disposition")
    person = dec.person_for(store.data, "EMP-406", "quality engineer")
    record["disposition"] = dec.signed(ctx, person, kind="rework")
    assert record["disposition"] == {"kind": "rework", "by": "EMP-406", "on": TODAY}
    assert refusal(dec.once, store.data, record, "disposition", "a disposition") == (
        "A disposition is already recorded on NCR-1, by EMP-406 Halvard Penn on 30 Nov 2026 (DR-2). Nothing was changed.")
    record["containment"] = {"action": "lot set aside", "by": "EMP-406"}  # the shape of the starting data, with no day
    assert "by EMP-406 Halvard Penn (DR-2)" in refusal(dec.once, store.data, record, "containment", "a containment")


def test_a_record_not_held_is_404(store):
    assert dec.record_of(store.data["qms_ncrs"], " ncr-8101 ", "report", "QMS")["id"] == "NCR-8101"
    with pytest.raises(HTTPException) as caught:
        dec.record_of(store.data["qms_ncrs"], "NCR-0", "report", "QMS")
    assert caught.value.status_code == 404
    assert caught.value.detail == "No report with id NCR-0. The QMS holds no report with that id. Nothing was changed."


def test_the_answer_to_a_change_is_a_copy(app, store):
    saves = []
    store.save = lambda: saves.append(1)
    with dec.changing(app.state.ctx) as d:
        assert d is store.data and not saves
    assert saves == [1]
    with pytest.raises(HTTPException):
        with dec.changing(app.state.ctx):
            raise dec.refuse("No")
    assert saves == [1]
    held = {"id": "X-1", "rows": [1]}
    answer = dec.applied("x_id", "X-1", "record", held, "Done.", due="2026-12-14")
    held["rows"].append(2)
    assert answer == {"applied": True, "kind": "change", "x_id": "X-1", "record": {"id": "X-1", "rows": [1]},
                      "message": "Done.", "due": "2026-12-14"}


# ------------------------------------------------------------ the rules

@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_each_system_lists_its_own_decision_rules_and_its_page_gives_them(client, system):
    body = client.get(f"/{system}/decision-rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == [f"DR-{n}" for n in RULES_OF[system]]
    page = (ROOT / "scenarios" / f"{RULES_PAGE[system]}.md").read_text(encoding="utf-8")
    for r in body["items"]:
        assert system in r["systems"] and f"| {r['id']} | {r['text']} |" in page, r["id"]


def test_the_decision_rules_are_dr_1_to_dr_16(store):
    assert list(store.data["decision_rules"]) == [f"DR-{n}" for n in range(1, 17)]


# ------------------------------------------------------------ what every change does

def changes_of(client, system):
    """Every operation of a system that changes a record: its id, its path with ids nobody holds, its body's fields, its text."""
    doc = client.get(f"/{system}/openapi.json").json()
    for path, item in doc["paths"].items():
        for method, op in item.items():
            if op.get("x-effect") == "change":
                ref = op["requestBody"]["content"]["application/json"]["schema"]["$ref"].rsplit("/", 1)[1]
                filled = "/".join("NOPE-1" if part.startswith("{") else part for part in path.split("/"))
                yield op["operationId"], method, f"/{system}{filled}", doc["components"]["schemas"][ref]["properties"], op["description"]


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_every_change_names_its_person_and_refuses_what_is_not_a_body(client, store, system):
    before = copy.deepcopy(store.data)
    for name, method, path, fields, text in changes_of(client, system):
        people = [f for f in fields if f.endswith("_by")]
        assert len(people) == 1, f"{name}: one field ending _by names the person who makes the change"
        assert "409" in text and "404" in text, f"{name}: the description says what is refused, with 409 and 404"
        for odd in ("[]", '"x"', "null", "", "{", "{}", "7"):
            r = client.request(method, path, headers={**H, "Content-Type": "application/json"}, content=odd)
            assert r.status_code == 422, f"{name} with the body {odd}: {r.status_code}"
        for blank in BLANKS:
            r = client.request(method, path, headers=H, json={people[0]: blank})
            assert r.status_code == 422 and "a blank names nobody" in r.json()["detail"], f"{name}: {json.dumps(blank)}"
        if "draft_version" in fields:
            for odd in (0, True, 10 ** 30, "one"):
                r = client.request(method, path, headers=H, json={"draft_version": odd})
                assert r.status_code == 422 and "draft_version" in r.json()["detail"], f"{name}: {odd}"
    assert store.data == before
