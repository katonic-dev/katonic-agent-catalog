"""The ground every change made by a named person stands on: the decision rules, who holds each authority, the input types,
the saved draft a decision rests on, one decision for each record, and the words of a refusal."""
import copy
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError

from conftest import ALL_SYSTEMS, H, TODAY
from decision_tools import BLANKS, DATES, changed_sets, company, data_of, refused, save_as_the_rules_give
from energy_demo.common import make_subapp
from energy_demo.systems import decisions as dec
from energy_demo.systems.operations_permits import CHECK
from energy_demo.systems.shared import who

NOTHING = "Nothing was authorised."
ROOT = Path(__file__).resolve().parent.parent


def said(call, *args, **more) -> str:
    with pytest.raises(HTTPException) as e:
        call(*args, **more)
    assert e.value.status_code == 409 and e.value.detail.endswith(NOTHING)
    return e.value.detail


# ------------------------------------------------------------ the rules and the authorities

def test_the_rules_are_ar_one_to_sixteen_and_each_names_systems_of_the_company(store):
    rules = store.data["op_authority_rules"]
    assert list(rules) == [f"AR-{n}" for n in range(1, 17)]
    for r in list(rules.values()) + list(store.data["op_authorities"].values()):
        assert r["systems"] and set(r["systems"]) <= set(ALL_SYSTEMS), r["id"]


def test_the_shore_staff_are_not_people_of_the_installation_and_are_named_all_the_same(store):
    d = store.data
    assert len(d["op_people"]) == 11 and "PER-3102" not in d["op_people"]
    assert who(d, "PER-3102") == "PER-3102 Edric Vale" and who(d, "PER-3999") == "PER-3999"
    for a in d["op_authorities"].values():
        p = d["op_people"].get(a["person_id"])
        assert p is None or p["name"] == a["name"], a["id"]


def test_the_page_gives_every_rule_and_every_authority(store):
    page = (ROOT / "SCENARIOS.md").read_text(encoding="utf-8")
    for r in store.data["op_authority_rules"].values():
        assert f"| {r['id']} | {r['text']} |" in page, r["id"]
    for a in store.data["op_authorities"].values():
        assert f"| {a['id']} | {a['authority']} | {a['person_id']} {a['name']} |" in page, a["id"]


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_the_read_of_the_rules_gives_its_own_system_only(app, system):
    ctx = app.state.ctx
    sub = make_subapp(ctx, key=system, title="t", summary_line="t", description="t")
    dec.register_authority_rules(sub, ctx.store, system)
    before = copy.deepcopy(ctx.store.data)
    with TestClient(sub) as c:
        got = c.get("/authority-rules", headers=H).json()
        assert c.get("/authority-rules").status_code == 401
        doc = c.get("/openapi.json").json()
    assert doc["paths"]["/authority-rules"]["get"]["operationId"] == f"get_{system}_authority_rules"
    ids = [r["id"] for r in got["items"]]
    assert ids == [r["id"] for r in ctx.store.data["op_authority_rules"].values() if system in r["systems"]]
    assert ids[:3] == ["AR-1", "AR-2", "AR-3"] and len(ids) > 3
    assert got["authorities"] and all(a["person_id"] and a["name"] for a in got["authorities"])
    assert any(a["authority"] == "area authority" for a in got["authorities"]) == (system == "operations")
    assert ctx.store.data == before


# ------------------------------------------------------------ who may decide

def test_a_person_decides_under_an_authority_they_hold(store):
    d = store.data
    assert dec.holder_for(d, "PER-3009", "asset manager", NOTHING)["name"] == "Rhun Coyle"
    assert dec.holder_for(d, "PER-3102", ("joint venture accountant", "finance manager"), NOTHING)["authority"] == "finance manager"
    assert "holds no person with id PER-3999" in said(dec.holder_for, d, "PER-3999", "asset manager", NOTHING)
    text = said(dec.holder_for, d, "PER-3010", "asset manager", NOTHING)
    assert text == "PER-3010 Petra Lomax does not hold the authority of the asset manager. Rule AR-1. Nothing was authorised."


def test_an_area_authority_is_held_to_the_day(store):
    d = store.data
    ends = next(c["expires_on"] for c in d["op_people"]["PER-3002"]["competences"] if c["competence"] == "area authority")
    assert dec.holder_for(d, "PER-3002", dec.AREA_AUTHORITY, NOTHING, on=ends + "T07:00")["authority"] == "area authority"
    assert "holds no area authority competence" in said(dec.holder_for, d, "PER-3001", dec.AREA_AUTHORITY, NOTHING, on=TODAY)
    assert "holds no area authority competence" in said(dec.holder_for, d, "PER-3101", dec.AREA_AUTHORITY, NOTHING, on=TODAY)
    assert "competence expired on" in said(dec.holder_for, d, "PER-3002", dec.AREA_AUTHORITY, NOTHING, on="2099-01-01")


def test_a_limit_is_met_exactly_and_not_passed(store):
    d, either = store.data, ("joint venture accountant", "finance manager")
    assert dec.holder_for(d, "PER-3101", either, NOTHING, amount=150000.00)["limit_usd"] == 150000
    text = said(dec.holder_for, d, "PER-3101", either, NOTHING, amount=150000.01)
    assert "decides up to USD 150,000.00, and this is USD 150,000.01. Rules AR-1 and AR-13." in text
    assert dec.holder_for(d, "PER-3102", either, NOTHING, amount=10 ** 12)["limit_usd"] is None


# ------------------------------------------------------------ the saved draft and the check read again

def test_a_decision_rests_on_a_saved_draft_that_still_agrees_with_the_rules(client, store):
    d = store.data
    p = d["op_permits"]["PTW-4101"]
    text = said(dec.saved_draft, p, CHECK, 3, NOTHING)
    assert text.startswith("PTW-4101 has no saved permit review with version 3. No permit review is saved on it.")
    assert save_as_the_rules_give(client, "/operations/permits/PTW-4101/review") == 1
    assert "Versions saved: 1." in said(dec.saved_draft, p, CHECK, 3, NOTHING)
    draft = dec.saved_draft(p, CHECK, 1, NOTHING)
    measures = dec.still_true(d, CHECK, p, draft, TODAY, NOTHING)
    dec.refuse_open_rows("PTW-4101", measures, ("met",), NOTHING)
    p["task_risk_assessment"] = None
    text = said(dec.still_true, d, CHECK, p, draft, TODAY, NOTHING)
    assert "ready for review" in text and "items missing before review" in text and "Rule AR-3." in text
    text = said(dec.refuse_open_rows, "PTW-4101", CHECK.build(d, p, TODAY)["rule_measures"], ("met",), NOTHING, also="AR-4")
    assert "Task risk assessment, missing: No task risk assessment is attached. Rules CW-5 and AR-4." in text


def test_a_record_is_decided_once(store):
    d = store.data
    record = {"id": "PTW-1", "permit_review_drafts": [{"version": 1}]}
    dec.once(d, record, "authorisation", NOTHING)
    record["authorisation"] = dec.signed("authorised", "PER-3002", TODAY, draft_version=1)
    assert record["authorisation"] == {"decision": "authorised", "by": "PER-3002", "on": TODAY, "draft_version": 1}
    assert "authorised by PER-3002 Ines Callard on 30 Nov 2026. Rule AR-2." in said(dec.once, d, record, "authorisation", NOTHING)
    answer = dec.applied("permit_id", "PTW-1", "permit", record, "Done.")
    assert answer["applied"] is True and answer["kind"] == "change" and "permit_review_drafts" not in answer["permit"]
    answer["permit"]["authorisation"]["by"] = "x"
    assert record["authorisation"]["by"] == "PER-3002", "the answer is a copy"


def test_an_id_not_held_is_named(store):
    with pytest.raises(HTTPException) as e:
        dec.held_or_404(store.data, "op_permits", " ptw-4199 ", "permit to work", "operations system")
    assert e.value.status_code == 404 and "PTW-4199" in e.value.detail and e.value.detail.endswith("nothing was saved.")
    assert dec.held_or_404(store.data, "op_permits", " ptw-4101 ", "permit to work", "operations system")["id"] == "PTW-4101"


# ------------------------------------------------------------ what a body holds

class Body(BaseModel):
    by: dec.PersonId = "PER-3002"
    reason: dec.Text = "x"
    note: dec.OptionalText = None
    day: dec.Day = TODAY
    version: dec.Whole = 1


@pytest.mark.parametrize("blank", BLANKS, ids=ascii)
def test_a_blank_name_or_reason_is_refused_and_a_blank_note_is_none(blank):
    for field in ("by", "reason"):
        with pytest.raises(ValidationError, match="Nothing was done"):
            Body(**{field: blank})
    assert Body(note=blank).note is None


def test_a_body_is_read_forgivingly_and_odd_input_is_refused():
    b = Body(by=" per-3002\u00a0", reason=" because ", note=" a note ", day=" 2028-02-29 ", version=2)
    assert (b.by, b.reason, b.note, b.day, b.version) == ("PER-3002", "because", "a note", "2028-02-29", 2)
    for field, values in {"by": [None, 3, [], "\ud800a"], "reason": [None, {}, "a\udfff"], "note": [5, "a\ud800"],
                          "day": ["2027-02-29", "20271201", "2027-W10-1", "2027-12-01T00:00Z", "2027-12-01T00:00", "", None, 5],
                          "version": [True, 1.5, "x", None, float("inf")]}.items():
        for value in values:
            with pytest.raises(ValidationError):
                Body(**{field: value})


# ------------------------------------------------------------ the tools of the tests

def test_the_tools_of_the_tests_hold_a_refusal_to_changing_nothing(client):
    refused(client, "/operations/permits/PTW-4199/review/drafts", {"rows": [], "proposal": "x"}, status=422)
    assert changed_sets(client) == set()
    save_as_the_rules_give(client, "/operations/permits/PTW-4101/review")
    assert changed_sets(client) == {"op_permits"}


def test_the_authorities_are_the_same_on_every_date():
    held = []
    for day in DATES:
        with company(day) as c:
            held.append({k: copy.deepcopy(data_of(c)[k]) for k in ("op_authority_rules", "op_authorities")})
            assert dec.holder_for(data_of(c), "PER-3002", dec.AREA_AUTHORITY, NOTHING, on=day)["name"] == "Ines Callard"
    assert all(h == held[0] for h in held)
