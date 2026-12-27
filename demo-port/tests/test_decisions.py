"""What every change made by a member of staff shares: the staff, the decision rules DA-1 to DA-14, the five reads and each
helper of systems/decisions.py with its refusals."""
from datetime import date

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from port_demo.seed import build_all
from port_demo.seed_authority import APPROVAL_LIMITS, CREDIT_LIMITS, STAFF
from port_demo.seed_registry import named
from port_demo.systems import decisions as dc
from port_demo.systems.terminal_dnd import SendReply
from port_demo.systems.terminal_shared import DraftModel
from conftest import H, TODAY

NOTHING = "Nothing was released."
NOTHING_TO_SEE = ("", "   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
D = build_all(date.fromisoformat(TODAY))
OFFICER, MANAGER = D["rg_staff"]["STF-905"], D["rg_staff"]["STF-906"]


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def refusal(status, call, *args):
    with pytest.raises(HTTPException) as e:
        call(*args)
    assert e.value.status_code == status and e.value.detail.endswith(f" {NOTHING}"), e.value.detail
    return e.value.detail


# ------------------------------------------------------------------ the staff and the rules
def test_the_register_holds_seventeen_members_of_staff_one_for_each_role(client):
    staff = get(client, "/registry/staff")["items"]
    assert [p["id"] for p in staff] == [f"STF-{n}" for n in range(901, 918)]
    assert len({p["role"] for p in staff}) == len({p["name"] for p in staff}) == 17
    assert get(client, "/registry/staff/stf-901")["name"] == "Talia Vossberg"
    assert get(client, "/registry/staff/STF-902")["role"] == "free zone compliance officer"
    assert [p["id"] for p in get(client, "/registry/staff?system=customs")["items"]] == ["STF-902", "STF-910"]
    assert [p["id"] for p in get(client, "/registry/staff?role=Harbour")["items"]] == ["STF-903", "STF-904"]
    none = get(client, "/registry/staff?role=warehouse")
    assert none["count"] == 0 and "holds no member of staff" in none["sentence"]
    assert "STF-999" in get(client, "/registry/staff/STF-999", 404)["detail"]
    assert named(D, "STF-917") == "Joss Merriden (STF-917)"


def test_no_member_of_staff_shares_a_name_with_a_driver():
    assert not {p[1] for p in STAFF} & {x["name"] for x in D["rg_drivers"].values()}


@pytest.mark.parametrize("system, own, staff", [("terminal", [4, 5, 6, 10, 11, 14], 8), ("customs", [9], 2),
                                                ("freight", [7, 8, 12, 13], 7)])
def test_each_system_gives_its_decision_rules_and_its_staff(client, system, own, staff):
    body = get(client, f"/{system}/decision-rules")
    assert [r["id"] for r in body["items"]] == [f"DA-{n}" for n in [1, 2, 3, *own]]
    assert len(body["staff"]) == staff and {p["system"] for p in body["staff"]} == {system}
    text = " ".join(r["text"] for r in body["items"])
    if system == "freight":
        assert "up to USD 1,000.00, exactly that included" in text
    if system == "terminal":
        assert "up to USD 500.00, exactly that included" in text


def test_every_role_with_a_limit_is_held():
    roles = {p["role"] for p in D["rg_staff"].values()}
    assert set(APPROVAL_LIMITS) | set(CREDIT_LIMITS) <= roles


# ------------------------------------------------------------------ the body
class Body(dc.DecisionModel):
    decided_by: str = dc.staff_field("release desk officer")
    received_on: dc.Day = "2026-11-30"
    draft_version: int | None = dc.version_field()
    grounds: str = ""
    note: str = dc.note_field()


def test_a_body_needs_a_name_and_reads_a_blank_text_as_none_given():
    for blank in NOTHING_TO_SEE:
        with pytest.raises(ValidationError):
            Body(decided_by=blank)
        assert Body(decided_by="STF-905", grounds=blank).grounds == ""
    assert Body(decided_by=" STF-905 ").decided_by == "STF-905" and Body(decided_by="STF-905").draft_version is None
    for version in (0, -1, "one"):
        with pytest.raises(ValidationError):
            Body(decided_by="STF-905", draft_version=version)


def models(base):
    return {m for sub in base.__subclasses__() for m in ({sub} | models(sub))}


def test_no_body_takes_a_text_that_cannot_be_written_as_utf_8():
    """Half an emoji: stored, it would make every read of the record fail."""
    bodies = {m for base in (dc.DecisionModel, DraftModel, SendReply) for m in {base} | models(base)}
    tried = 0
    for model in bodies:
        for name, field in model.model_fields.items():
            if field.annotation is str:
                for text in ("\ud83d", "\ud83d broken", "whole \udc00"):
                    with pytest.raises(ValidationError) as said:
                        model(**{name: text})
                    assert [e for e in said.value.errors() if e["loc"] == (name,) and e["type"] != "missing"], (model, name, text)
                    tried += 1
    assert len(bodies) > 25 and tried > 150
    assert Body(decided_by="STF-905", note="whole \U0001f600").note == "whole \U0001f600"


def test_a_date_is_a_day_the_calendar_has():
    assert Body(decided_by="STF-905", received_on=" 2028-02-29 ").received_on == "2028-02-29"
    for wrong in ("2026-11-31", "2027-02-29", "30 Nov 2026", "20261130", "2026-W48-1", "2026-11-30T10:00", "2026-11-30Z", "", "0000-01-01"):
        with pytest.raises(ValidationError):
            Body(decided_by="STF-905", received_on=wrong)


# ------------------------------------------------------------------ the person
def test_the_person_is_held_and_has_the_role():
    assert dc.holder(D, " stf-905 ", "release desk officer", NOTHING) is OFFICER
    assert dc.holder(D, "STF-906", ("release desk officer", "terminal duty manager"), NOTHING) is MANAGER
    wrong = refusal(409, dc.holder, D, "STF-907", ("release desk officer", "terminal duty manager"), NOTHING)
    assert wrong == ("Piers Womack (STF-907) is the terminal cashier. This belongs to the release desk officer or the terminal "
                     "duty manager (DA-1). Nothing was released.")
    for other in ("STF-999", "Idris Fallowell", "DRV-601"):
        assert other.upper() in refusal(404, dc.holder, D, other, "release desk officer", NOTHING)


@pytest.mark.parametrize("limits, limit, small, large, rule", [
    (APPROVAL_LIMITS, 1000.0, "freight payables officer", "freight finance manager", "DA-8"),
    (CREDIT_LIMITS, 500.0, "commercial officer", "commercial manager", "DA-14")])
def test_exactly_the_limit_is_within_it_and_a_cent_more_is_not(limits, limit, small, large, rule):
    dc.within_authority({"role": small}, limit, limits, rule, NOTHING)
    said = refusal(409, dc.within_authority, {"role": small}, limit + 0.01, limits, rule, NOTHING)
    assert f"{limit + 0.01:,.2f}" in said and f"the {large} ({rule})" in said
    dc.within_authority({"role": large}, 1_000_000, limits, rule, NOTHING)


# ------------------------------------------------------------------ the record and the draft
def test_an_entry_says_who_did_what_and_when_and_stops_a_second():
    entry = dc.signed(OFFICER, "decided", TODAY, decision="release", draft_version=2, grounds="", reasons=None)
    assert {k: v for k, v in entry.items() if k != "decided_at"} == {
        "decision": "release", "draft_version": 2, "decided_by": "STF-905", "decided_by_name": "Idris Fallowell",
        "role": "release desk officer", "decided_on": TODAY}
    assert entry["decided_at"]
    dc.once("RRQ-5401", None, "decided", NOTHING)
    assert refusal(409, dc.once, "RRQ-5401", entry, "decided", NOTHING) == (
        "RRQ-5401 is already decided (release), by Idris Fallowell on 30 Nov 2026 (DA-2). Nothing was released.")


def test_a_decision_rests_on_a_draft_the_rules_have_not_moved_past():
    drafts = [{"version": 1, "proposal": "blocked"}, {"version": 2, "proposal": "clear"}]

    def draft(held, version, now):
        return dc.standing_draft("RRQ-5402", held, version, now, "container release check", NOTHING)

    assert draft(drafts, None, "clear")["version"] == 2 and draft(drafts, 2, "clear")["version"] == 2
    assert draft(drafts, 1, "blocked")["version"] == 1
    assert refusal(409, draft, [], None, "clear").startswith("No container release check is saved on RRQ-5402")
    assert "no saved container release check with version 3" in refusal(409, draft, drafts, 3, "clear")
    past = refusal(409, draft, drafts, 1, "clear")
    assert "proposes: blocked. The rules give: clear. Save a new container release check first (DA-3)." in past


def test_a_text_the_case_makes_necessary_is_refused_when_blank():
    assert dc.needed(" the line's letter ", "Grounds are needed.", NOTHING) == "the line's letter"
    for blank in (None, *NOTHING_TO_SEE):
        assert refusal(422, dc.needed, blank, "Grounds are needed.", NOTHING) == "Grounds are needed. Nothing was released."
