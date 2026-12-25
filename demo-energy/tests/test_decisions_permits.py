"""The changes an area authority makes in the operations system: a permit to work authorised, an isolation point verified, a
permit closed or withdrawn, and an override removed or renewed. Each case of the pages, allowed and refused, and what the
checks read afterwards."""
import copy
from datetime import date, timedelta

import pytest

from conftest import H, TODAY
from decision_tools import BLANKS, DATES, changed_sets, company, data_of, refused, save_as_the_rules_give

MORE_DATES = DATES + ("2026-12-31", "2027-01-01", "2027-04-01", "2027-07-31", "2027-12-31", "2028-01-01", "2028-04-02",
                      "2028-10-29")
READY = "for the area authority, ready for review"
MISSING = "for the area authority, items missing before review"
IN_ORDER = "for the area authority, every override in order"
AREA = "PER-3002"


def ahead(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def permit(pid: str, step: str = "") -> str:
    return f"/operations/permits/{pid}{step}"


def worked(client, path: str) -> dict:
    r = client.get(path, headers=H)
    assert r.status_code == 200, r.text
    return r.json()["added_by_the_company"]


def review(client, pid: str) -> dict:
    return worked(client, permit(pid, "/review"))


def register(client, rid: str) -> dict:
    return worked(client, f"/operations/override-registers/{rid}/review")


def handover(client, sid: str) -> dict:
    return worked(client, f"/operations/shift-logs/{sid}/handover")


def standings(case: dict) -> list:
    return [(m["rule"], m["standing"]) for m in case["rule_measures"]]


def done(client, path: str, body: dict) -> dict:
    r = client.post(path, headers=H, json=body)
    assert r.status_code == 200, r.text
    assert r.json()["applied"] is True and r.json()["kind"] == "change"
    return r.json()


def reviewed(client, pid: str) -> int:
    return save_as_the_rules_give(client, permit(pid, "/review"))


def authorisation(version: int = 1, by: str = AREA, **more) -> dict:
    return {"authorised_by": by, "draft_version": version, **more}


def withdraw(client, pid: str) -> dict:
    return done(client, permit(pid, "/closure"), {"outcome": "withdrawn", "closed_by": AREA, "reason": "The job is put off."})


def verify(client, pid: str, point: str = "IP-3") -> dict:
    return done(client, permit(pid, f"/isolations/{point}/verification"), {"verified_by": AREA, "time": "14:30"})


def decision(oid: str) -> str:
    return f"/operations/overrides/{oid}/decision"


def renewal(day: str, n: int = 7, by: str = AREA, **more) -> dict:
    return {"decision": "renewed", "decided_by": by, "expires_on": ahead(day, n), "risk_assessment": "TRA-4299",
            "compensating_measures": ["an operator stands at the panel"], **more}


def removal(by: str = AREA, **more) -> dict:
    return {"decision": "removed", "decided_by": by, "restored_note": "Back in service and function tested.", **more}


def without(body: dict, *names) -> dict:
    return {k: v for k, v in body.items() if k not in names}


# ------------------------------------------------------------ the rules read

def test_the_decision_rules_of_operations_are_served(client):
    got = client.get("/operations/authority-rules", headers=H).json()
    assert [r["id"] for r in got["items"]] == [f"AR-{n}" for n in range(1, 10)]
    assert [a["person_id"] for a in got["authorities"] if a["authority"] == "area authority"] == [AREA]
    assert changed_sets(client) == set()


# ------------------------------------------------------------ 1. a permit is authorised

@pytest.mark.parametrize("day", MORE_DATES)
def test_the_planted_permits_stand_on_every_date(day):
    with company(day) as c:
        for pid in ("PTW-4101", "PTW-4102", "PTW-4103", "PTW-4104", "PTW-4105", "PTW-4106"):
            assert reviewed(c, pid) == 1
        refused(c, permit("PTW-4101", "/authorisation"), authorisation(by="PER-3001"),
                "PER-3001 Aled Morrow holds no area authority competence. Rule AR-1. Nothing was authorised.")
        refused(c, permit("PTW-4102", "/authorisation"), authorisation(), "IP-3 not verified on ISC-4302", "Rule CW-1.")
        refused(c, permit("PTW-4103", "/authorisation"), authorisation(), "hydrogen sulphide 7 ppm is not below 5 ppm",
                "gas tester competence expired on", "Rules CW-2 and CW-3.")
        refused(c, permit("PTW-4104", "/authorisation"), authorisation(), "PTW-4110, cold work (live)", "Rule CW-4.")
        refused(c, permit("PTW-4105", "/authorisation"), authorisation(), "No task risk assessment is attached", "14 hours",
                "PER-3002 Ines Callard is the permit's performing authority", "Rules CW-5, CW-6 and AR-4.")
        refused(c, permit("PTW-4106", "/authorisation"), authorisation(), "silent on the gas test (CW-2)", "no grounds",
                "Rule AR-4.")
        refused(c, permit("PTW-4110", "/authorisation"), authorisation(),
                "PTW-4110 is live: only a requested permit is authorised. Rule AR-2.")

        got = done(c, permit("PTW-4101", "/authorisation"), authorisation())
        assert got["permit"]["status"] == "live" and "PTW-4101 is authorised by PER-3002 Ines Callard" in got["message"]
        assert got["permit"]["authorisation"] == {"decision": "authorised", "by": AREA, "on": day, "draft_version": 1,
                                                  "grounds": None}
        done(c, permit("PTW-4106", "/authorisation"), authorisation(grounds="The diving contractor tests the bell gas."))
        held = c.get(permit("PTW-4106"), headers=H).json()
        assert held["status"] == "live" and held["authorisation"]["grounds"] == "The diving contractor tests the bell gas."
        refused(c, permit("PTW-4101", "/authorisation"), authorisation(), "already recorded on PTW-4101: authorised by PER-3002",
                "Rule AR-2.")
        assert changed_sets(c) == {"op_permits"}


@pytest.mark.parametrize("day", MORE_DATES)
def test_a_permit_is_authorised_once_its_isolation_is_verified_and_reviewed_again(day):
    with company(day) as c:
        reviewed(c, "PTW-4102")
        path = permit("PTW-4102", "/isolations/IP-3/verification")
        refused(c, path, {"verified_by": "PER-3005", "time": "14:30"}, "PER-3005 Kaito Fenn is the performing authority of PTW-4102",
                "Rule AR-5. Nothing was verified.")
        refused(c, permit("PTW-4102", "/isolations/IP-1/verification"), {"verified_by": AREA, "time": "14:30"},
                "IP-1 on PTW-4102 is already verified by PER-3002 Ines Callard on", "Rule AR-2.")
        got = verify(c, "PTW-4102")
        assert got["permit"]["isolations"][2]["verified_at"] == day + "T14:30"
        assert "Every isolation point of the permit is verified." in got["message"]
        assert review(c, "PTW-4102")["proposal_the_rules_give"] == READY
        refused(c, path, {"verified_by": AREA, "time": "14:30"}, "already verified", "Rule AR-2.")
        refused(c, permit("PTW-4102", "/authorisation"), authorisation(1), MISSING, READY, "Rule AR-3.")
        assert reviewed(c, "PTW-4102") == 2
        done(c, permit("PTW-4102", "/authorisation"), authorisation(2))
        refused(c, path, {"verified_by": AREA, "time": "14:30"}, "PTW-4102 is live", "Rule CW-1.")
        assert changed_sets(c) == {"op_permits"}


@pytest.mark.parametrize("day", MORE_DATES)
def test_a_withdrawn_permit_no_longer_conflicts(day):
    with company(day) as c:
        reviewed(c, "PTW-4104")
        refused(c, permit("PTW-4110", "/closure"), {"outcome": "completed", "closed_by": AREA, "handed_back_by": "PER-3003"},
                "PTW-4110 starts on", "Rule AR-6. Nothing was closed or withdrawn.")
        assert withdraw(c, "PTW-4110")["permit"]["status"] == "withdrawn"
        assert review(c, "PTW-4104")["proposal_the_rules_give"] == READY
        refused(c, permit("PTW-4104", "/authorisation"), authorisation(1), "conflicting work to resolve", "Rule AR-3.")
        done(c, permit("PTW-4104", "/authorisation"), authorisation(reviewed(c, "PTW-4104")))


def test_a_draft_that_agrees_does_not_carry_a_row_past_the_rules(client, store):
    """The proposal is the same and the rows are read again: PTW-4103 stays refused with one of its two rows put right."""
    reviewed(client, "PTW-4103")
    store.data["op_permits"]["PTW-4103"]["gas_tests"][0]["h2s_ppm"] = 4
    detail = refused(client, permit("PTW-4103", "/authorisation"), authorisation(), "Rule CW-3.")
    assert "sulphide" not in detail


def test_the_limits_of_the_rules_are_met_exactly_and_not_passed(client, store):
    p = store.data["op_permits"]["PTW-4101"]
    reviewed(client, "PTW-4101")
    ends, tested = p["end_at"], p["gas_tests"][0]["taken_at"]
    p["end_at"] = ends[:-2] + "01"  # 12 hours and one minute
    refused(client, permit("PTW-4101", "/authorisation"), authorisation(), "Rule AR-3.")
    p["end_at"], p["gas_tests"][0]["taken_at"] = ends, tested[:10] + "T04:59"  # 2 hours and one minute before
    refused(client, permit("PTW-4101", "/authorisation"), authorisation(), "Rule AR-3.")
    p["gas_tests"][0]["taken_at"] = tested
    area = next(c for c in store.data["op_people"][AREA]["competences"] if c["competence"] == "area authority")
    area["expires_on"] = ahead(p["start_at"][:10], -1)
    refused(client, permit("PTW-4101", "/authorisation"), authorisation(), "area authority competence expired on", "Rule AR-1.")
    area["expires_on"] = p["start_at"][:10]
    done(client, permit("PTW-4101", "/authorisation"), authorisation())


def test_the_performing_authority_never_authorises_even_with_every_row_met(client, store):
    store.data["op_permits"]["PTW-4101"]["performing_authority"] = AREA
    reviewed(client, "PTW-4101")
    refused(client, permit("PTW-4101", "/authorisation"), authorisation(grounds="It is a small job."), "Rule AR-4.")


def test_the_permits_that_arrive_are_decided_as_their_templates(client):
    ready, waiting = (client.post("/admin/simulate/permit-requested", headers=H).json()["item_id"] for _ in range(2))
    assert (ready, waiting) == ("PTW-4170", "PTW-4171")
    for pid in (ready, waiting):
        reviewed(client, pid)
    done(client, permit(ready, "/authorisation"), authorisation())
    refused(client, permit(waiting, "/authorisation"), authorisation(), "IP-3 not verified", "Rule CW-1.")
    refused(client, permit(waiting, "/isolations/IP-3/verification"), {"verified_by": "PER-3005", "time": "08:00"}, "Rule AR-5.")
    verify(client, waiting)
    done(client, permit(waiting, "/authorisation"), authorisation(reviewed(client, waiting)))


# ------------------------------------------------------------ 3. a permit is closed or withdrawn

@pytest.mark.parametrize("day", MORE_DATES)
def test_a_live_permit_past_its_end_is_closed_and_the_log_keeps_its_standing(day):
    with company(day) as c:
        before = handover(c, "SHL-1302")
        body = {"outcome": "completed", "closed_by": AREA, "handed_back_by": "PER-3001"}
        path = permit("PTW-4122", "/closure")
        refused(c, path, {**body, "handed_back_by": "PER-3003"}, "is PER-3001 Aled Morrow, and PER-3003 Tomas Reddle hands it back",
                "Rule AR-6.")
        for nobody in ({}, {"handed_back_by": None}, {"handed_back_by": chr(0xA0)}):
            refused(c, path, {**without(body, "handed_back_by"), **nobody}, "nobody hands it back", "Rule AR-6.")
        refused(c, path, {"outcome": "withdrawn", "closed_by": AREA, "reason": "Not needed."}, "whose start day has come",
                "Rule AR-6.")
        refused(c, path, {**body, "closed_by": "PER-3001"}, "holds no area authority competence", "Rule AR-1.")
        got = done(c, path, {**body, "handed_back_by": " per-3001 "})
        assert got["permit"]["status"] == "closed"
        assert got["permit"]["closure"] == {"decision": "completed", "by": AREA, "on": day, "handed_back_by": "PER-3001"}
        after = handover(c, "SHL-1302")
        assert standings(after) == standings(before) and after["proposal_the_rules_give"] == before["proposal_the_rules_give"]
        said = after["rule_measures"][0]["sentence"]
        assert "it is still live" in before["rule_measures"][0]["sentence"] and "it was still live then" in said
        assert "closed as completed, handed back by PER-3001 Aled Morrow, by PER-3002 Ines Callard on" in said
        for again in (body, {"outcome": "withdrawn", "closed_by": AREA, "reason": "Not needed."}):
            refused(c, path, again, "already recorded on PTW-4122: completed by PER-3002", "Rule AR-2.")
        refused(c, permit("PTW-4122", "/authorisation"), authorisation(), "PTW-4122 is closed", "Rule AR-2.")
        assert changed_sets(c) == {"op_permits"}


def test_a_permit_that_starts_on_the_company_date_has_started(client):
    path = permit("PTW-4121", "/closure")
    refused(client, path, {"outcome": "withdrawn", "closed_by": AREA, "reason": "Not needed."}, "closed as completed, not withdrawn")
    done(client, path, {"outcome": "completed", "closed_by": AREA, "handed_back_by": "PER-3003"})
    case = handover(client, "SHL-1301")
    assert "Live to 1 Dec 2026 at 12:00. It was closed as completed" in case["rule_measures"][0]["sentence"]
    assert case["proposal_the_rules_give"] == "for the incoming supervisor, everything carried over in order"


def test_a_requested_permit_is_withdrawn_with_a_reason_and_then_takes_no_other_step(client):
    path = permit("PTW-4102", "/closure")
    refused(client, path, {"outcome": "completed", "closed_by": AREA, "handed_back_by": "PER-3005"},
            "PTW-4102 is requested: only a live permit is closed as completed", "Rule AR-6.")
    for blank in ({}, *({"reason": b} for b in BLANKS)):
        refused(client, path, {"outcome": "withdrawn", "closed_by": AREA, **blank}, "No reason is given", "Rule AR-6.")
    withdraw(client, "PTW-4102")
    refused(client, path, {"outcome": "withdrawn", "closed_by": AREA, "reason": "Again."}, "withdrawn by PER-3002", "Rule AR-2.")
    refused(client, permit("PTW-4102", "/isolations/IP-3/verification"), {"verified_by": AREA, "time": "10:00"},
            "PTW-4102 is withdrawn", "Rule CW-1.")
    reviewed(client, "PTW-4102")
    refused(client, permit("PTW-4102", "/authorisation"), authorisation(), "PTW-4102 is withdrawn", "Rule AR-2.")
    assert withdraw(client, "PTW-4101")["permit"]["closure"]["reason"] == "The job is put off."


def test_the_live_permits_that_do_not_keep_the_rules_are_as_the_page_says(client):
    assert ("CW-3", "expired") in standings(review(client, "PTW-4110"))
    got = standings(review(client, "PTW-4121"))
    assert ("CW-5", "missing") in got and ("CW-6", "not met") in got
    assert "29.5 hours" in review(client, "PTW-4121")["rule_measures"][-1]["sentence"]


# ------------------------------------------------------------ 4. an override is removed or renewed

@pytest.mark.parametrize("day", MORE_DATES)
def test_the_planted_overrides_stand_on_every_date(day):
    with company(day) as c:
        logs = {s: handover(c, s) for s in ("SHL-1301", "SHL-1302", "SHL-1303", "SHL-1304")}
        # the wellbay: an overdue bypass is removed, and an override applied without the competence is renewed
        refused(c, decision("SOV-1221"), renewal(day), "3 days before the company date", "it is removed, not renewed",
                "Rules SBR-4 and AR-7. Nothing was removed or renewed.")
        got = done(c, decision("SOV-1221"), removal())
        assert got["override"]["removal"]["by"] == AREA
        refused(c, decision("SOV-1222"), renewal(day, by="PER-3005"), "PER-3005 Kaito Fenn holds no area authority", "Rule AR-1.")
        done(c, decision("SOV-1222"), renewal(day))
        assert register(c, "SOR-1202")["proposal_the_rules_give"] == IN_ORDER
        assert "; 1 override or inhibit in force on" in register(c, "SOR-1202")["headline"]
        # the production deck: exactly 7 days, and one more
        refused(c, decision("SOV-1212"), renewal(day, 8), "is 8 days from the company date", "more than 7 days", "Rule AR-7.")
        assert done(c, decision("SOV-1212"), renewal(day, 7))["override"]["renewal"]["expires_on"] == ahead(day, 7)
        assert register(c, "SOR-1201")["proposal_the_rules_give"] == IN_ORDER
        # the utilities deck: a measure and a risk assessment that were not there
        for oid, lack, rule in (("SOV-1231", "compensating_measures", "SBR-3"), ("SOV-1232", "risk_assessment", "SBR-2")):
            refused(c, decision(oid), without(renewal(day), lack), f"The renewal of {oid} gives no", rule)
            done(c, decision(oid), renewal(day))
        assert register(c, "SOR-1203")["proposal_the_rules_give"] == IN_ORDER
        # the process module: a system the rules do not cover
        refused(c, decision("SOV-1242"), renewal(day), "on a process alarm, which the override rules do not cover",
                "Rules SBR-5 and AR-7.")
        done(c, decision("SOV-1242"), removal())
        assert register(c, "SOR-1204")["proposal_the_rules_give"] == IN_ORDER
        # every log reads as it stood, and says what was done since
        for sid, before in logs.items():
            after = handover(c, sid)
            assert standings(after) == standings(before) and after["proposal_the_rules_give"] == before["proposal_the_rules_give"]
        row = {s: next(m["sentence"] for m in handover(c, s)["rule_measures"] if m["rule"] == "SHR-2") for s in logs}
        assert "was still in force then. It was removed by PER-3002 Ines Callard on" in row["SHL-1303"]
        assert "removed or renewed in that shift. It was renewed to" in row["SHL-1302"]
        assert "It was removed by PER-3002" in row["SHL-1304"] and "It was" not in row["SHL-1301"]
        assert changed_sets(c) == {"op_override_registers"}


def test_an_override_is_decided_once_and_a_renewed_one_can_still_be_removed(client):
    path = decision("SOV-1211")
    done(client, path, renewal(TODAY, 3))
    refused(client, path, renewal(TODAY, 5), "already recorded on SOV-1211: renewed by PER-3002", "Rule AR-2.")
    row = register(client, "SOR-1201")["rule_measures"][0]
    assert "renewed on 30 Nov 2026 by PER-3002 Ines Callard, an area authority in date; risk assessment TRA-4299" in row["sentence"]
    assert "in date to 3 Dec 2026" in row["sentence"]
    done(client, path, removal())
    for again in (removal(), renewal(TODAY)):
        refused(client, path, again, "already recorded on SOV-1211: removed by PER-3002", "Rule AR-2.")
    held = client.get("/operations/override-registers/SOR-1201/review", headers=H).json()
    assert [o["id"] for o in held["overrides"]] == ["SOV-1212"] and [o["id"] for o in held["removed_overrides"]] == ["SOV-1211"]


def test_a_register_with_nothing_in_force_is_in_order_and_can_be_reviewed(client):
    for oid in ("SOV-1211", "SOV-1212"):
        done(client, decision(oid), removal())
    case = register(client, "SOR-1201")
    assert [m["sentence"] for m in case["rule_measures"]] == ["No override, inhibit or bypass is in force on 30 Nov 2026."]
    assert case["proposal_the_rules_give"] == IN_ORDER
    save_as_the_rules_give(client, "/operations/override-registers/SOR-1201/review")


def test_a_renewal_ends_after_the_present_expiry_and_no_more_than_seven_days_on(client):
    refused(client, decision("SOV-1211"), renewal(TODAY, -1), "ends before the company date", "Rule AR-7.")
    refused(client, decision("SOV-1211"), {"decision": "renewed", "decided_by": AREA},
            "no expiry date, no risk assessment and no compensating measure", "Rules SBR-4, SBR-2, SBR-3 and AR-7.")
    refused(client, decision("SOV-1211"), renewal(TODAY, compensating_measures=[]), "Rules SBR-3 and AR-7.")
    for n, day in ((0, "30 Nov 2026"), (1, "1 Dec 2026"), (2, "2 Dec 2026")):  # it is in force to 2 Dec 2026
        refused(client, decision("SOV-1211"), renewal(TODAY, n), f"to {day} does not run past 2 Dec 2026, the expiry date it has",
                "Rule AR-7. Nothing was removed or renewed.")
    done(client, decision("SOV-1211"), renewal(TODAY, 3))
    assert "in date to 3 Dec 2026" in register(client, "SOR-1201")["rule_measures"][0]["sentence"]


@pytest.mark.parametrize("day", MORE_DATES)
def test_an_override_is_not_renewed_to_the_expiry_date_it_has_or_before(day):
    with company(day) as c:
        for oid, left in (("SOV-1212", 0), ("SOV-1222", 5), ("SOV-1231", 4), ("SOV-1232", 3), ("SOV-1241", 1)):
            refused(c, decision(oid), renewal(day, left), "does not run past", "Rule AR-7.")
            done(c, decision(oid), renewal(day, left + 1))


def test_a_removal_says_how_the_system_was_restored(client):
    for blank in (None, *BLANKS):
        refused(client, decision("SOV-1221"), removal(restored_note=blank), "No restored note", "Rule AR-7.")


# ------------------------------------------------------------ what every one of them refuses

def calls():
    return [(permit("PTW-4101", "/authorisation"), "authorised_by", authorisation()),
            (permit("PTW-4102", "/isolations/IP-3/verification"), "verified_by", {"verified_by": AREA, "time": "14:30"}),
            (permit("PTW-4110", "/closure"), "closed_by", {"outcome": "withdrawn", "closed_by": AREA, "reason": "Put off."}),
            (decision("SOV-1212"), "decided_by", renewal(TODAY)), (decision("SOV-1221"), "decided_by", removal())]


@pytest.mark.parametrize("path, name, body", calls(), ids=lambda v: v if isinstance(v, str) else "")
def test_the_person_is_one_the_company_holds_with_the_authority(client, path, name, body):
    reviewed(client, "PTW-4101")
    for blank in BLANKS:
        refused(client, path, {**body, name: blank}, status=422)
    refused(client, path, {**body, name: "PER-3999"}, "holds no person with id PER-3999", "Rule AR-1.")
    for other in ("PER-3009", "PER-3010", "PER-3102"):
        refused(client, path, {**body, name: other}, "holds no area authority competence", "Rule AR-1.")
    done(client, path, {**body, name: " per-3002 "})


@pytest.mark.parametrize("path, name, body", calls(), ids=lambda v: v if isinstance(v, str) else "")
def test_odd_input_is_refused_and_changes_nothing(client, path, name, body):
    for odd in (None, [], "x", 5, [body], {}, without(body, name), {**body, name: None}, {**body, name: 3002},
                {**body, name: ["PER-3002"]}, {**body, "approved": True}):
        refused(client, path, odd, status=422)


def test_a_field_not_of_its_kind_is_refused(client):
    reviewed(client, "PTW-4101")
    for version in (0, -1, True, 1.5, "one", None):
        refused(client, permit("PTW-4101", "/authorisation"), authorisation(version), status=422)
    for version in (2, 10 ** 30):
        refused(client, permit("PTW-4101", "/authorisation"), authorisation(version), "no saved permit review with version",
                "Versions saved: 1.", "Rule AR-3.")
    refused(client, permit("PTW-4102", "/authorisation"), authorisation(), "No permit review is saved on it.", "Rule AR-3.")
    for time in ("24:00", "14:60", "2:30", "14:30Z", "14:30:00", TODAY + "T14:30", "", " ", None, 1430, "\u0661\u0664:\u0663\u0660"):
        refused(client, permit("PTW-4102", "/isolations/IP-3/verification"), {"verified_by": AREA, "time": time}, status=422)
    refused(client, permit("PTW-4110", "/closure"), {"outcome": "suspended", "closed_by": AREA, "reason": "x"}, status=422)
    refused(client, decision("SOV-1212"), {**removal(), "decision": "extended"}, status=422)
    for day in ("2027-02-29", "2026-12-07T00:00Z", "7 Dec 2026", "", 20261207):
        refused(client, decision("SOV-1212"), renewal(TODAY, expires_on=day), status=422)
    refused(client, decision("SOV-1212"), renewal(TODAY, expires_on="9999-12-31"), "Rule AR-7.")
    for measures in ("one", [""], [" ", "x"], [None], {"a": 1}):
        refused(client, decision("SOV-1212"), renewal(TODAY, compensating_measures=measures), status=422)


def test_an_id_not_held_is_named(client):
    refused(client, permit("PTW-4199", "/authorisation"), authorisation(), "PTW-4199", "nothing was saved", status=404)
    refused(client, permit("PTW-4199", "/closure"), {"outcome": "withdrawn", "closed_by": AREA, "reason": "x"}, "PTW-4199", status=404)
    body = {"verified_by": AREA, "time": "14:30"}
    refused(client, permit("PTW-4199", "/isolations/IP-1/verification"), body, "PTW-4199", status=404)
    refused(client, permit("PTW-4102", "/isolations/IP-9/verification"), body, "PTW-4102 lists no isolation point IP-9",
            "It lists IP-1, IP-2 and IP-3.", status=404)
    refused(client, permit("PTW-4105", "/isolations/IP-1/verification"), body, "It lists no isolation point.", status=404)
    refused(client, decision("SOV-1299"), removal(), "No override with id SOV-1299", "nothing was saved", status=404)


def test_the_reads_change_nothing_after_the_changes(client):
    withdraw(client, "PTW-4110")
    done(client, decision("SOV-1221"), removal())
    before = copy.deepcopy(data_of(client))
    for path in (permit("PTW-4110"), permit("PTW-4110", "/review"), "/operations/override-registers/SOR-1202/review",
                 "/operations/shift-logs/SHL-1303/handover", "/operations/authority-rules"):
        assert client.get(path, headers=H).status_code == 200
    assert data_of(client) == before


def test_a_reset_puts_the_records_back(client):
    before = copy.deepcopy(data_of(client))
    withdraw(client, "PTW-4110")
    done(client, decision("SOV-1221"), removal())
    done(client, decision("SOV-1212"), renewal(TODAY))
    assert client.post("/admin/reset/operations", headers=H).status_code == 200
    assert data_of(client) == before and changed_sets(client) == set()
