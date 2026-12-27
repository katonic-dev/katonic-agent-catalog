"""Who decides: the rules AU-1 to AU-17, who holds each role, and the pieces every change made by a named person shares."""
from datetime import date
from types import SimpleNamespace
from typing import ClassVar, Literal

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import Field, ValidationError

from health_demo.common import make_subapp, reg
from health_demo.seed import build_all
from health_demo.systems.decisions import (SENT, ChangeModel, OptionalText, RealDate, StaffId, Text, WholeNumber, holder, once,
                                           refused, saved_draft, signed)
from conftest import H, TODAY

DATA = build_all(date.fromisoformat(TODAY))
BLANKS = ("", "   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
HOLDS = {"STF-9901": "authorisation officer", "STF-9902": "billing officer", "STF-9903": "revenue manager",
         "STF-9904": "billing team leader", "STF-9905": "patient safety manager",
         "STF-9906": "chair of the credentials committee", "STF-9907": "complaints manager", "STF-9908": "staffing manager"}


class Change(ChangeModel):
    decided_by: StaffId = Field(..., description="Who decides.")
    decision: Literal["appeal", "send a corrected claim"]
    reason: Text = Field(..., description="Why.")
    held_on: RealDate = TODAY
    draft_version: WholeNumber | None = None
    reason_late: OptionalText = ""


class Send(ChangeModel):
    NOTHING: ClassVar[str] = SENT
    sent_by: StaffId


GOOD = {"decided_by": "STF-9901", "decision": "appeal", "reason": "The letter is held."}


def refusal(call, *args, **kwargs) -> tuple:
    with pytest.raises(HTTPException) as caught:
        call(*args, **kwargs)
    return caught.value.status_code, caught.value.detail


def body_refusal(model, body) -> str:
    with pytest.raises(ValidationError) as caught:
        model.model_validate(body)
    assert len(caught.value.errors()) == 1
    return caught.value.errors()[0]["msg"]


# ------------------------------------------------------------------ the rules and the people
def test_the_rules_and_who_holds_each_role(client):
    r = client.get("/registry/decision-rules", headers=H)
    b = r.json()
    assert r.status_code == 200 and [x["id"] for x in b["items"]] == [f"AU-{n}" for n in range(1, 18)]
    assert b["sentence"] == "The rules on who decides are AU-1 to AU-17."
    assert [x["id"] for x in b["items"] if not x["decided_by"]] == ["AU-1", "AU-2", "AU-3"]
    roles = {x["role"]: x for x in b["roles"]}
    assert len(roles) == len(b["roles"]) == 12 and all(x["holders"] and x["decides_under"] for x in roles.values())
    for ident, role in HOLDS.items():
        assert [x["id"] for x in roles[role]["holders"]] == [ident]
    assert roles["billing officer"]["holders"][0]["limit_in_words"] == (
        "accepts an adjustment of up to USD 300.00 for a claim, that amount included")
    assert roles["patient safety manager"]["decides_under"] == ["AU-9", "AU-11"]
    assert [x["id"] for x in roles["referral coordinator"]["holders"]] == ["PRC-220"]
    assert [x["id"] for x in roles["safeguarding lead"]["holders"]] == ["PRC-228"]
    assert [x["id"] for x in roles["ward manager"]["holders"]] == [f"PRC-{n}" for n in range(213, 219)]
    first = roles["consultant"]["holders"][0]
    assert (first["id"], first["name"], first["specialty"]) == ("PRC-201", "Dr Ansel Varro", "orthopaedics")
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_the_eight_people_are_not_in_the_register_of_practitioners(client):
    assert {i: x["role"] for i, x in DATA["rg_authorities"].items()} == HOLDS
    assert not set(DATA["rg_practitioners"]) & set(HOLDS)
    assert not {x["role"] for x in DATA["rg_practitioners"].values()} & set(HOLDS.values())
    assert client.get("/registry/practitioners/STF-9901", headers=H).status_code == 404


def test_the_rules_and_the_people_are_the_same_on_every_day():
    for day in (date(2026, 12, 25), date(2028, 2, 29), date(2028, 12, 31)):
        data = build_all(day)
        assert all(data[name] == DATA[name] for name in ("rg_authorities", "rg_decision_rules"))


# ------------------------------------------------------------------ the person
def test_the_person_is_looked_up_by_id_and_holds_the_role_the_rule_names():
    assert holder(DATA, " stf-9901 ", "AU-4")["name"] == "Casper Winlow"
    assert holder(DATA, "PRC-220", "AU-7")["name"] == "Yusuf Brannock"
    assert holder(DATA, "PRC-201", "AU-10")["id"] == "PRC-201" and holder(DATA, "PRC-213", "AU-10")["id"] == "PRC-213"
    assert refusal(holder, DATA, "STF-9901", "AU-10") == (409, (
        "STF-9901 Casper Winlow is recorded as authorisation officer. Under AU-10 this decision belongs to the consultant or the "
        "ward manager (AU-1). Nothing was changed."))
    code, said = refusal(holder, DATA, "Casper Winlow", "AU-4", nothing=SENT)
    assert code == 404 and said.startswith("No member of staff with id CASPER WINLOW.") and said.endswith(" Nothing was sent.")
    assert refusal(holder, DATA, "PRC-245", "AU-8")[0] == 409  # a locum consultant is not a consultant of the register


def test_a_limit_holds_the_amount_itself_and_the_refusal_names_who_may_accept_more():
    for amount in (0, 180.0, 300.0, 180.1 + 119.9):
        assert holder(DATA, "STF-9902", "AU-5", amount=amount)["id"] == "STF-9902"
    assert refusal(holder, DATA, "STF-9902", "AU-5", amount=300.01) == (409, (
        "STF-9902 Amos Trevick accepts an adjustment of up to USD 300.00 for a claim, that amount included, and the amount here "
        "is USD 300.01 (AU-5). The revenue manager, STF-9903 Greta Paxford, may accept it. Nothing was changed."))
    assert holder(DATA, "STF-9903", "AU-5", amount=1e15)["id"] == "STF-9903"


# ------------------------------------------------------------------ once, the saved draft, the record
def test_a_decision_is_made_once():
    st = SimpleNamespace(settings=SimpleNamespace(health_today=date.fromisoformat(TODAY)))
    record = {"id": "CLM-8201", "empty": None}
    once(record, "denial_decision")
    once(record, "empty")
    record["denial_decision"] = signed(st, holder(DATA, "STF-9902", "AU-5"), "As agreed.", decision="appeal")
    assert record["denial_decision"] == {"by": "STF-9902", "name": "Amos Trevick", "role": "billing officer", "on": TODAY,
                                         "decision": "appeal", "note": "As agreed."}
    assert refusal(once, record, "denial_decision") == (409, (
        "A decision is already recorded on CLM-8201, by STF-9902 Amos Trevick on 30 Nov 2026. It is made once (AU-2). Nothing was "
        "changed."))
    # what the starting data holds: a conversation with who and when, and a bare date
    code, said = refusal(once, DATA["ql_incidents"]["INC-9115"], "candour_conversation", "A candour conversation")
    assert code == 409 and "already recorded on INC-9115, by PRC-218 on 5 Nov 2026." in said
    code, said = refusal(once, {"id": "CMP-9401", "sent": TODAY}, "sent", "An acknowledgement", nothing=SENT)
    assert said == "An acknowledgement is already recorded on CMP-9401 on 30 Nov 2026. It is made once (AU-2). Nothing was sent."


def test_a_change_rests_on_a_saved_version():
    record = {"id": "INC-9104", "reviews": [{"version": 1}, {"version": 2}]}
    assert saved_draft(record, "reviews")["version"] == 2 and saved_draft(record, "reviews", 1)["version"] == 1
    assert refusal(saved_draft, record, "reviews", 3, "incident review", SENT) == (
        409, "INC-9104 has no saved incident review with version 3. The latest is version 2. Nothing was sent.")
    assert refusal(saved_draft, {"id": "INC-9104"}, "reviews", kind="incident review") == (
        409, "No incident review is saved on INC-9104. Nothing was changed.")


def test_a_refusal_ends_by_saying_that_nothing_was_done():
    assert (refused("It is closed.").status_code, refused("It is closed.").detail) == (409, "It is closed. Nothing was changed.")
    assert refused("It is closed.", SENT).detail == "It is closed. Nothing was sent."


# ------------------------------------------------------------------ the body
def test_a_body_is_read_as_it_is_meant():
    b = Change.model_validate({**GOOD, "decided_by": "\u200b STF-9901\u00a0", "decision": "Send a corrected claim",
                               "held_on": "1 Nov 2026", "draft_version": 2, "reason_late": "\u3164", "note": " \t"})
    assert (b.decided_by, b.decision, b.held_on, b.draft_version) == ("STF-9901", "send a corrected claim", "2026-11-01", 2)
    assert b.reason_late == "" and b.note == "", "a text that shows nothing counts as left out"
    assert Change.model_validate({**GOOD, "held_on": "20261101"}).held_on == "2026-11-01"


@pytest.mark.parametrize("blank", BLANKS)
def test_a_blank_person_or_reason_is_refused(blank):
    assert body_refusal(Change, {**GOOD, "decided_by": blank}) == (
        "Value error, decided_by: the id of a member of staff is needed, for example STF-9901 or PRC-201. Nothing was changed.")
    assert body_refusal(Change, {**GOOD, "reason": blank}) == "Value error, reason: the text is blank. Nothing was changed."
    assert body_refusal(Send, {"sent_by": blank}).endswith(" Nothing was sent.")


def test_a_misshapen_body_is_refused_in_one_sentence_that_ends_the_same_way():
    odd = [{}, [], "text", None, 7, {**GOOD, "decided_by": 7}, {**GOOD, "decided_by": None}, {**GOOD, "decision": "write it off"},
           {**GOOD, "reason": ["x"]}, {**GOOD, "decided_by": "\ud800"}]
    odd += [{**GOOD, "held_on": x} for x in ("30 Feb 2027", "2026-11-31", "soon", "", "2026-11-30T10:00", "2026-11-30Z",
                                             "\u00b2 Nov 2026", "0", 20261101, None)]
    odd += [{**GOOD, "draft_version": x} for x in (0, -1, 1.5, True, "one")]
    for body in odd:
        said = body_refusal(Change, body)
        assert said.endswith(". Nothing was changed.") and said.count("Nothing was") == 1, (ascii(body), said)
    assert "decided_by: Field required; decision: Field required" in body_refusal(Change, {})


def test_a_change_sent_to_a_service_is_refused_in_the_same_words(app):
    sub = make_subapp(app.state.ctx, key="registry", title="Try", summary_line="Try.", description="Try.")

    @reg(sub, "post", "/things", "send_a_thing", "Send a thing (change)", "Send a thing.")
    def send_a_thing(body: Send):
        return {"applied": True, "kind": "change", "by": holder(DATA, body.sent_by, "AU-4", nothing=SENT)["id"]}

    with TestClient(sub) as c:
        def send(**kwargs):
            r = c.post("/things", headers=H, **kwargs)
            return r.status_code, r.json()

        assert send(json={"sent_by": "stf-9901", "note": "Ready."})[1]["by"] == "STF-9901"
        for body in ({}, [], "text", {"sent_by": None}, {"sent_by": 10 ** 400}, {"sent_by": "\u115f"}):
            code, b = send(json=body)
            assert code == 422 and b["applied"] is False, body
            assert b["detail"].startswith("The request is not valid. body: ") and b["detail"].endswith(" Nothing was sent."), b
        assert send(json={"sent_by": "STF-9999"})[0] == 404 and send(json={"sent_by": "STF-9902"})[0] == 409
        assert send(json={"sent_by": "STF-9901", "sender": "x"})[0] == 422 and send(content=b"{")[0] == 422
        schema = c.get("/openapi.json").json()["components"]["schemas"]["Send"]
        assert schema["required"] == ["sent_by"] and schema["properties"]["sent_by"]["minLength"] == 1


def test_the_document_of_a_body_keeps_its_descriptions():
    shape = Change.model_json_schema()["properties"]
    assert shape["decided_by"]["type"] == "string" and shape["decided_by"]["description"] == "Who decides."
    assert shape["reason"]["minLength"] == 1 and shape["note"]["type"] == "string"
    assert shape["held_on"]["type"] == "string" and shape["held_on"]["default"] == TODAY
