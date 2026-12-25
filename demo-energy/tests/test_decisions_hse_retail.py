"""The changes of the HSE and the retail systems: a notice to the regulator saved and sent, an order placed with the depot, and
a booked delivery reduced. Each planted case of the pages, allowed and refused."""
import copy
from datetime import date, timedelta

import pytest

from conftest import H
from decision_tools import BLANKS, DATES, changed_sets, company, data_of, refused, save_as_the_rules_give
from energy_demo.seed_common import long_date

EVERY_DATE = DATES + ("2026-12-26", "2027-01-01", "2027-04-01", "2027-07-31", "2028-01-31", "2028-03-01", "2028-04-02", "2028-12-30")
NOTICE = "/hse/incidents/%s/regulator-notice"
POSITION = "/retail/stock-positions/%s"
LEAD, PLANNER = "PER-3008", "PER-3106"


def text_for(client, iid: str) -> str:
    i = client.get(f"/hse/incidents/{iid}", headers=H).json()
    return f"Notice of incident {iid}. On {long_date(i['occurred_at'])}, at {i['location']}: {i['report_entries'][0]['entry']}"


def save_notice(client, iid: str, text: str | None = None) -> int:
    r = client.post(NOTICE % iid + "/drafts", headers=H, json={"notice_text": text or text_for(client, iid), "drafted_by": "x"})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def send(version=1, by=LEAD, **more) -> dict:
    return {"draft_version": version, "sent_by": by, **more}


def is_five(client, iid: str) -> dict:
    case = client.get(f"/hse/incidents/{iid}/summary", headers=H).json()["added_by_the_company"]
    return next(m for m in case["rule_measures"] if m["rule"] == "IS-5")


def order(tank="T1", litres=27000, version=1, by=PLANNER) -> dict:
    return {"tank": tank, "litres": litres, "placed_by": by, "draft_version": version}


def change(litres=11000, version=1, by=PLANNER) -> dict:
    return {"litres": litres, "changed_by": by, "draft_version": version}


def case_of(client, pid: str) -> dict:
    return client.get(POSITION % pid + "/replenishment", headers=H).json()


def rows_of(client, pid: str) -> list:
    return case_of(client, pid)["added_by_the_company"]["rule_measures"]


def yes(client, path: str, body: dict) -> dict:
    r = client.post(path, headers=H, json=body)
    assert r.status_code == 200, r.text
    assert r.json()["applied"] is True and r.json()["kind"] == "change"
    return r.json()


# ------------------------------------------------------------ the rules

def test_each_system_serves_its_own_decision_rules(client):
    hse = client.get("/hse/authority-rules", headers=H).json()
    assert [r["id"] for r in hse["items"]] == ["AR-1", "AR-2", "AR-3", "AR-15"]
    assert [(a["person_id"], a["authority"]) for a in hse["authorities"]] == [(LEAD, "investigation lead")]
    retail = client.get("/retail/authority-rules", headers=H).json()
    assert [r["id"] for r in retail["items"]] == ["AR-1", "AR-2", "AR-3", "AR-16"]
    assert [(a["person_id"], a["authority"]) for a in retail["authorities"]] == [(PLANNER, "supply planner")]


# ------------------------------------------------------------ the notice as a draft

def test_a_notice_is_saved_as_a_draft_and_leaves_the_incident_as_it_was(client):
    before = copy.deepcopy(data_of(client)["hs_incidents"])
    empty = client.get(NOTICE % "IR-9104" + "/drafts", headers=H).json()
    assert empty["items"] == [] and "No regulator notice is saved for IR-9104." in empty["sentence"]
    assert changed_sets(client) == set(), "a read writes nothing"
    r = client.post(NOTICE % " ir-9104 " + "/drafts", headers=H, json={"notice_text": text_for(client, "IR-9104"), "drafted_by": " "})
    assert r.json()["kind"] == "draft" and r.json()["draft"]["version"] == 1 and r.json()["draft"]["drafted_by"] == "agent"
    assert save_notice(client, "IR-9104") == 2
    assert [v["version"] for v in client.get(NOTICE % "IR-9104" + "/drafts", headers=H).json()["items"]] == [1, 2]
    assert data_of(client)["hs_incidents"] == before and changed_sets(client) == {"hs_regulator_notices"}
    assert "drafts" not in str(client.get("/hse/incidents/IR-9104", headers=H).json())
    assert is_five(client, "IR-9104")["standing"] == "overdue"


def test_a_notice_gives_the_id_the_day_and_the_place_and_no_id_the_record_does_not_hold(client):
    path, good = NOTICE % "IR-9104" + "/drafts", text_for(client, "IR-9104")

    def wrong(text, *said):
        assert refused(client, path, {"notice_text": text}, *said, status=422).endswith("Nothing was saved.")

    wrong(good.replace("IR-9104", "the incident"), "does not give the incident's id, IR-9104.")
    wrong(good.replace("25 Nov 2026", "26 Nov 2026"), "does not give the day it happened, 25 Nov 2026.")
    wrong(good.replace("25 Nov 2026", "125 Nov 2026"), "25 Nov 2026")
    wrong(good.replace("closed drain drum area", "drum"), "does not give the place as the record has it, closed drain drum area.")
    wrong(good + " See IR-9103 and PSR-2202.", "names IR-9103 and PSR-2202, which the record of IR-9104 does not hold.")
    client.post("/hse/incidents/IR-9104/summary/drafts", headers=H, json={
        "rows": [{"check": "x", "what_the_records_show": "See IR-9103.", "mark": "met"}],
        "proposal": "for the investigation lead, ready to review"})  # a saved draft is no part of the record
    wrong(good + " See ir-9103.", "names IR-9103,")
    wrong(good + " See IR\u20119103.", "names IR-9103,")
    wrong("Something happened.", "IR-9104", "25 Nov 2026", "closed drain drum area")
    for blank in BLANKS:
        refused(client, path, {"notice_text": blank}, "Nothing was done", status=422)
    assert client.get(path, headers=H).json()["items"] == []
    for day in ("25 November 2026", "2026-11-25", "2026-11-25T09:20"):
        save_notice(client, "IR-9104", good.replace("25 Nov 2026", day))
    save_notice(client, "IR-9104", good.replace("closed drain", "CLOSED\n drain")
                + " Named: STM-9141, ACT-9141, AST-2207, PER-3006. A mid-2026 follow-up at -5 degrees.")


# ------------------------------------------------------------ the notice sent

@pytest.mark.parametrize("day", EVERY_DATE)
def test_the_planted_incidents_on_every_date(day):
    with company(day) as c:
        last = long_date((date.fromisoformat(day) - timedelta(days=3)).isoformat())
        for iid, words in {"IR-9101": "The potential severity is medium", "IR-9102": "The potential severity is low",
                           "IR-9105": "\"cyber intrusion\" is not one the classification covers"}.items():
            first = ("The rules do not say whether IR-9105 is to be notified." if iid == "IR-9105" else
                     f"{iid} is not to be notified under the rules.")
            refused(c, NOTICE % iid, send(late_reason="x"), first + " The", words, "Rules IS-5 and AR-15. Nothing was sent.")
        refused(c, NOTICE % "IR-9103", send(late_reason="x"), "already notified of IR-9103", "Rules AR-2 and AR-15.")
        refused(c, NOTICE % "IR-9104", send(late_reason="x"), "no saved regulator notice with version 1", "Rule AR-3.")
        assert save_notice(c, "IR-9104") == 1
        refused(c, NOTICE % "IR-9104", send(), f"was {last}, 3 days before {long_date(day)}, and no reason is given",
                "Rules IS-5 and AR-15.")
        got = yes(c, NOTICE % "IR-9104", send(late_reason=" The duty lead was offshore. "))
        assert got["incident"]["regulator_notified_on"] == day and "3 days after the last day" in got["message"]
        notice = got["incident"]["regulator_notice"]
        assert (notice["by"], notice["on"], notice["days_late"]) == (LEAD, day, 3)
        assert notice["late_reason"] == "The duty lead was offshore." and "IR-9104" in notice["notice_text"]
        assert c.get("/hse/incidents/IR-9104", headers=H).json()["regulator_notice"] == notice
        row = is_five(c, "IR-9104")
        assert row["standing"] == "overdue"
        assert row["sentence"].endswith(f"no later than {last}; notified {long_date(day)}, 3 days after the last day.")
        refused(c, NOTICE % "IR-9104", send(late_reason="x"), "already recorded on IR-9104: sent by PER-3008 Sela Varga", "Rule AR-2.")
        assert changed_sets(c) == {"hs_incidents", "hs_regulator_notices"}


@pytest.mark.parametrize("day", EVERY_DATE)
def test_a_release_that_arrives_is_notified_in_time(day):
    with company(day) as c:
        first, second, third = (c.post("/admin/simulate/release-reported", headers=H).json()["item_id"] for _ in range(3))
        assert (first, second, third) == ("IR-9180", "IR-9181", "IR-9182")
        ahead = long_date((date.fromisoformat(day) + timedelta(days=2)).isoformat())
        for iid, words, done in ((first, ahead + ";", long_date(day) + "."), (second, long_date(day) + ", the day of the check;",
                                                                             long_date(day) + ", the last day.")):
            row = is_five(c, iid)
            assert row["standing"] == "missing" and words in row["sentence"]
            got = yes(c, NOTICE % iid, send(save_notice(c, iid), late_reason="not needed"))
            assert got["incident"]["regulator_notice"]["days_late"] == 0 and "in time" in got["message"]
            assert got["incident"]["regulator_notice"]["late_reason"] is None
            assert is_five(c, iid)["standing"] == "met" and is_five(c, iid)["sentence"].endswith("notified " + done)
            case = c.get(f"/hse/incidents/{iid}/summary", headers=H).json()["added_by_the_company"]
            assert case["proposal_the_rules_give"] == "for the investigation lead, ready to review"
        assert is_five(c, third)["standing"] == "missing"


def test_the_two_arrivals_of_incidents_never_take_the_same_id(client):
    client.post("/admin/simulate/release-reported", headers=H)
    ids = [client.post("/admin/simulate/incident-reported", headers=H).json()["item_id"] for _ in range(12)]
    ids += [client.post("/admin/simulate/release-reported", headers=H).json()["item_id"] for _ in range(3)]
    assert len(set(ids)) == 15 and "IR-9180" not in ids


def test_who_may_send_a_notice_and_odd_input(client):
    path = NOTICE % "IR-9104"
    version = save_notice(client, "IR-9104")
    refused(client, path, send(version, "PER-3999", late_reason="x"), "no person with id PER-3999", "Rule AR-1. Nothing was sent.")
    for other in ("PER-3002", PLANNER):
        refused(client, path, send(version, other, late_reason="x"), "does not hold the authority of the investigation lead", "AR-1")
    for blank in BLANKS:
        refused(client, path, send(version, blank, late_reason="x"), "Nothing was done", status=422)
        refused(client, path, send(version, late_reason=blank), "no reason is given")
    refused(client, path, send(10 ** 30, late_reason="x"), "Versions saved: 1.", "AR-3")
    for body in ([], None, "x", {}, {"draft_version": 1}, send(0), send(True), send(1.5), send(None), send(1, by=None),
                 send(1, late_reason=5), send(1, extra=1)):
        refused(client, path, body, status=422)
    for body in ([], {}, {"notice_text": 5}, {"notice_text": None}, {"notice_text": "x", "extra": 1}):
        refused(client, path + "/drafts", body, status=422)
    for raw, where in (('{"notice_text": "a\\ud800"}', "/drafts"), ('{"notice_text": "a", "drafted_by": "a\\ud800"}', "/drafts"),
                       ('{"draft_version": 1, "sent_by": "PER-3008", "late_reason": "a\\ud800"}', ""), ("{", "")):
        r = client.post(path + where, headers={**H, "Content-Type": "application/json"}, content=raw)
        assert r.status_code == 422, r.text
    refused(client, NOTICE % "IR-9199", send(), "IR-9199", "nothing was saved.", status=404)
    refused(client, NOTICE % "IR-9199" + "/drafts", {"notice_text": "x"}, "IR-9199", status=404)
    assert client.get(NOTICE % "IR-9199" + "/drafts", headers=H).status_code == 404
    refused(client, NOTICE % "IR-9103", send(), "already notified")
    yes(client, NOTICE % " ir-9104 ", send(version, " per-3008 ", late_reason="Sent late."))


# ------------------------------------------------------------ an order

@pytest.mark.parametrize("day", EVERY_DATE)
def test_the_planted_orders_on_every_date(day):
    with company(day) as c:
        path = POSITION % "TSP-8502"
        refused(c, path + "/orders", order(), "no saved replenishment proposal with version 1", "Rule AR-3. Nothing was ordered.")
        version = save_as_the_rules_give(c, path + "/replenishment")
        refused(c, path + "/orders", order("T2", 1000), "no order for tank T2 of TSP-8502: covered by booking", "BKD-8611",
                "Rules FRP-3 and AR-16.")
        for litres in (26000, 26999, 27001, 28000):
            refused(c, path + "/orders", order(litres=litres), "propose 27,000 litres", f"{litres:,} litres", "Rules FRP-2 and AR-16.")
        got = yes(c, path + "/orders", order(version=version))
        due = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
        assert got["stock_position"]["booked_deliveries"][-1] == {
            "delivery": "BKD-8670", "tank": "T1", "litres": 27000, "due_on": due,
            "order": {"decision": "placed", "by": PLANNER, "on": day, "draft_version": 1}}
        assert "BKD-8670" in got["message"] and long_date(due) in got["message"] and "PER-3106 Cato Merrin" in got["message"]
        row = rows_of(c, "TSP-8502")[0]
        assert row["standing"] == "covered by booking" and "takes the tank to 38,000 litres" in row["sentence"]
        assert case_of(c, "TSP-8502")["added_by_the_company"]["proposal_the_rules_give"] == "for the supply planner, no order needed"
        refused(c, path + "/orders", order(), "no order for tank T1 of TSP-8502: covered by booking", "BKD-8670", "FRP-3")
        for tank in ("T1", "T2"):
            refused(c, POSITION % "TSP-8501" + "/orders", order(tank), "no order needed", "6 days of cover", "Rules FRP-1 and AR-16.")
        refused(c, POSITION % "TSP-8503" + "/orders", order(), "booking over capacity", "FRP-3")
        refused(c, POSITION % "TSP-8504" + "/orders", order("T3"), "rules silent", "Only 4 days of sales", "Rules FRP-4 and AR-16.")
        assert changed_sets(c) == {"rt_stock_positions"}


def test_an_order_rests_on_a_proposal_that_agrees_with_the_rules(client):
    path = POSITION % "TSP-8502"
    client.post(path + "/replenishment/drafts", headers=H, json={
        "rows": [{"check": "tank T1", "what_the_records_show": "x", "mark": "no order needed"}],
        "proposal": "for the supply planner, no order needed"})
    refused(client, path + "/orders", order(), "Version 1 of the replenishment proposal on TSP-8502 proposes", "Rule AR-3.")
    refused(client, path + "/orders", order(version=2), "Versions saved: 1.", "Rule AR-3.")
    yes(client, path + "/orders", order(" t1 ", version=save_as_the_rules_give(client, path + "/replenishment")))


def test_a_reset_of_the_system_takes_the_order_back(client):
    path = POSITION % "TSP-8502"
    before = copy.deepcopy(data_of(client))
    save_as_the_rules_give(client, path + "/replenishment")
    yes(client, path + "/orders", order())
    client.post("/admin/reset/retail", headers=H)
    assert data_of(client) == before
    save_as_the_rules_give(client, path + "/replenishment")
    assert "BKD-8670" in yes(client, path + "/orders", order())["message"]


# ------------------------------------------------------------ a booking reduced

@pytest.mark.parametrize("day", EVERY_DATE)
def test_the_planted_bookings_on_every_date(day):
    with company(day) as c:
        path = POSITION % "TSP-8503" + "/booked-deliveries/BKD-8621/change"
        refused(c, path, change(), "no saved replenishment proposal", "Rule AR-3. Nothing was changed.")
        version = save_as_the_rules_give(c, POSITION % "TSP-8503" + "/replenishment")
        refused(c, path, change(12000), "would hold 29,500 litres, over the fill limit of 28,500 litres", "Rules FRP-3 and AR-16.")
        for litres in (10999, 11001, 500):
            refused(c, path, change(litres), "in whole 1,000 litres", "Rules FRP-2 and AR-16.")
        for litres in (14000, 15000, 10 ** 30 * 1000):
            refused(c, path, change(litres), "still overfills")
        got = yes(c, path, change(11000, version))
        booking = got["stock_position"]["booked_deliveries"][0]
        assert booking["litres"] == 11000 and booking["change"] == {
            "decision": "reduced", "by": PLANNER, "on": day, "draft_version": 1, "litres_booked": 14000}
        assert "from 14,000 to 11,000 litres" in got["message"]
        row = rows_of(c, "TSP-8503")[0]
        assert row["standing"] == "covered by booking" and "takes the tank to 28,500 litres" in row["sentence"]
        refused(c, path, change(10000), "BKD-8621 fits its tank as booked", "Rules FRP-3 and AR-16.")
        refused(c, POSITION % "TSP-8502" + "/booked-deliveries/BKD-8611/change", change(1000), "BKD-8611 fits its tank as booked")
        assert changed_sets(c) == {"rt_stock_positions"}


def test_who_may_order_and_change_and_odd_input(client):
    orders = POSITION % "TSP-8502" + "/orders"
    booking = POSITION % "TSP-8503" + "/booked-deliveries/BKD-8621/change"
    save_as_the_rules_give(client, POSITION % "TSP-8502" + "/replenishment")
    save_as_the_rules_give(client, POSITION % "TSP-8503" + "/replenishment")
    for path, body, nothing in ((orders, order, "Nothing was ordered."), (booking, change, "Nothing was changed.")):
        refused(client, path, body(by="PER-3999"), "no person with id PER-3999", "Rule AR-1. " + nothing)
        for other in (LEAD, "PER-3103"):
            refused(client, path, body(by=other), "does not hold the authority of the supply planner", "Rule AR-1. " + nothing)
        for blank in BLANKS:
            refused(client, path, body(by=blank), "Nothing was done", status=422)
        for odd in ([], None, "x", {}, body(litres=0), body(litres=-1000), body(litres=True), body(litres=11000.5), body(litres=None),
                    body(version=0), body(version=True), body(by=None), {**body(), "extra": 1}):
            refused(client, path, odd, status=422)
        refused(client, path, body(version=10 ** 30), "Versions saved: 1.", "Rule AR-3.")
    refused(client, orders, order(litres=10 ** 30), "27,000 litres")
    for blank in BLANKS:
        refused(client, orders, order(blank), "Nothing was done", status=422)
    refused(client, orders, order("T9"), "TSP-8502 holds no tank T9: its tanks are T1 and T2. Nothing was ordered.", status=404)
    refused(client, POSITION % "TSP-8599" + "/orders", order(), "TSP-8599", status=404)
    refused(client, POSITION % "TSP-8599" + "/booked-deliveries/BKD-8621/change", change(), "TSP-8599", status=404)
    refused(client, POSITION % "TSP-8502" + "/booked-deliveries/BKD-8621/change", change(),
            "TSP-8502 holds no booked delivery BKD-8621: it holds BKD-8611. Nothing was changed.", status=404)
    refused(client, POSITION % "TSP-8501" + "/booked-deliveries/BKD-8621/change", change(), "BKD-8621", status=404)
