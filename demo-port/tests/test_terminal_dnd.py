"""The terminal, part 4: demurrage and detention disputes (DD-1 to DD-9) and the one change, the reply sent. Every right
answer of scenarios/terminal-dnd.md proved against the service, the limits that must not fire, the refusals, the draft and
the change for a named person."""
import copy
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from port_demo.app import create_app
from port_demo.seed_common import long_date
from port_demo.seed_terminal import build_terminal
from port_demo.seed_terminal_dnd import build_dnd, stay_back
from conftest import H, make_env


def get(client, path, status=200):
    r = client.get(f"/terminal{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/terminal{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def review(client, cid):
    return get(client, f"/dispute-cases/{cid}/review")["added_by_the_operator"]


def items(client, cid):
    return {m["item"]: m for m in review(client, cid)["rule_measures"]}


def line(reading, container, charge):
    return next(x for x in reading["lines"] if x["container"] == container and x["charge"] == charge)


def test_the_charge_rules_and_a_contract(client):
    r = get(client, "/charge-rules")
    assert [x["id"] for x in r["items"]] == [f"DD-{n}" for n in range(1, 10)] and len(r["terminal_closures"]) == 1
    c = get(client, "/contracts/PTY-1118")
    assert c["public_holidays"] is None and c["added_by_the_operator"]["public_holidays_in_words"] == "the contract says nothing"
    assert "PTY-1199" in get(client, "/contracts/PTY-1199", 404)["detail"]


def test_dnd_5301_the_hold_days_and_the_closure_inside_it(client):
    a = review(client, "DND-5301")
    assert a["proposal_the_rules_give"] == "for the commercial manager to approve, the charge is lower than invoiced"
    r = a["readings"][0]
    x = line(r, "ILVU 410201 1", "demurrage")
    assert (x["days_counted"], len(x["days_not_counted"]), x["free_days"], x["chargeable_days"], x["amount"]) == (18, 10, 5, 3, 240.0)
    assert x["days_counted_written_out"] == "11 Nov 2026 to 28 Nov 2026"
    assert x["free_days_written_out"] == "11 Nov 2026, 22 Nov 2026 to 25 Nov 2026"
    assert x["days_taken_out_once_for_two_reasons"] == ["13 Nov 2026"]
    assert r["difference_from_the_invoice"] == 1630.0 and r["difference_from_the_claim"] == 0.0
    i = items(client, "DND-5301")
    assert i["ILVU 410201 1 demurrage"]["standing"] == "differs from the invoice"
    hold = i["ILVU 410201 1 terminal hold"]
    assert hold["standing"] == "not counted" and "12 Nov 2026 at 09:00" in hold["sentence"] and "21 Nov 2026 at 11:00" in hold["sentence"]
    assert "15:40, no finding" in hold["sentence"]
    assert "taken out once" in i["terminal closure TCL-11"]["sentence"]
    assert i["the customer's claim"]["standing"] == "claim matches" and i["the invoice"]["standing"] == "differs from the invoice"


def test_dnd_5302_as_invoiced_and_charter_day_not_counted(client):
    a = review(client, "DND-5302")
    assert a["proposal_the_rules_give"] == "for the commercial manager to approve, the charge stands as invoiced"
    r = a["readings"][0]
    for box in ("ILVU 410212 0", "ILVU 410223 8"):
        x = line(r, box, "demurrage")
        assert (x["days_counted"], x["free_days"], x["chargeable_days"], x["amount"]) == (12, 4, 7, 350.0)
        assert x["days_not_counted"][0]["day_written_out"] == "16 Nov 2026" and x["free_days_written_out"] == "17 Nov 2026 to 20 Nov 2026"
        assert [(b["days"], b["price"]) for b in x["charge_by_band"]] == [(5, 40), (2, 75)]
        assert x["days_at_the_end_of_the_week_counted"][:2] == ["21 Nov 2026", "22 Nov 2026"]
    assert r["total"] == 700.0 and r["difference_from_the_invoice"] == 0.0 and r["difference_from_the_claim"] == 300.0
    i = items(client, "DND-5302")
    assert i["the customer's claim"]["standing"] == "claim does not match" and "21 Nov 2026 and 22 Nov 2026" in i["the customer's claim"]["sentence"]
    assert "free time starts the day after, 16 Nov 2026" in i["ILVU 410212 0 demurrage"]["sentence"]


def test_dnd_5303_the_two_gate_records_disagree(client):
    a = review(client, "DND-5303")
    assert a["proposal_the_rules_give"] == "for the commercial manager, the records disagree" and a["gate_records_differ"] is True
    by = {r["reading"]: r for r in a["readings"]}
    t, c = by["by the gate transaction record"], by["by the gate camera record"]
    dt, et = line(t, "ILVU 410234 6", "demurrage"), line(t, "ILVU 410234 6", "detention")
    assert (dt["days_counted"], dt["chargeable_days"], dt["amount"], et["days_counted"], et["chargeable_days"], et["amount"]) == (
        6, 3, 240.0, 5, 2, 100.0)
    dc, ec = line(c, "ILVU 410234 6", "demurrage"), line(c, "ILVU 410234 6", "detention")
    assert (dc["days_counted"], dc["chargeable_days"], dc["amount"], ec["days_counted"], ec["chargeable_days"], ec["amount"]) == (
        7, 4, 320.0, 4, 1, 50.0)
    assert t["total"] == 340.0 and c["total"] == 370.0
    assert all(m["standing"] == "disagree" for m in a["rule_measures"])
    assert "the figure by the gate transaction record" in items(client, "DND-5303")["the customer's claim"]["sentence"]


def test_dnd_5304_the_contract_is_silent_on_public_holidays(client):
    a = review(client, "DND-5304")
    assert a["proposal_the_rules_give"] == "for the commercial manager, the rules do not cover it"
    by = {r["reading"]: r for r in a["readings"]}
    yes, no = by["with the public holidays counted"], by["with the public holidays not counted"]
    x, y = line(yes, "ILVU 410245 4", "demurrage"), line(no, "ILVU 410245 4", "demurrage")
    assert (x["days_counted"], x["days_counted"] - len(x["days_not_counted"]), x["chargeable_days"], x["amount"]) == (11, 10, 5, 200.0)
    assert (y["days_counted"] - len(y["days_not_counted"]), y["chargeable_days"], y["amount"]) == (9, 4, 160.0)
    i = items(client, "DND-5304")
    assert i["public holidays"]["standing"] == "rules silent" and "16 Nov 2026 (Charter Day)" in i["public holidays"]["sentence"]
    assert i["terminal closure TCL-11"]["standing"] == "not counted"


def test_the_answered_disputes_stand_as_invoiced(client):
    for cid in ("DND-5310", "DND-5311", "DND-5312"):
        case = get(client, f"/dispute-cases/{cid}")
        assert case["status"] == "answered" and case["replies_sent"][0]["sent_by"] == "Talia Vossberg"
        assert review(client, cid)["readings"][0]["difference_from_the_invoice"] == 0.0
    assert [x["id"] for x in get(client, "/dispute-cases?state=open")["items"]] == ["DND-5301", "DND-5302", "DND-5303", "DND-5304"]
    assert get(client, "/dispute-cases?container=ILVU4102346")["items"][0]["id"] == "DND-5303"
    for path in ("/dispute-cases/DND-5399", "/dispute-cases/DND-5399/review"):
        assert "DND-5399" in get(client, path, 404)["detail"]


def test_the_reply_is_a_draft_and_only_a_named_person_sends_it(client, store):
    nothing = post(client, "/dispute-cases/DND-5301/reply", {"sent_by": "Talia Vossberg"}, 409)
    assert nothing["detail"] == "No draft reply is saved for this case. Nothing was sent." and nothing["applied"] is False
    before = copy.deepcopy(store.data["tm_dispute_cases"]["DND-5301"])
    body = {"rows": [{"item": "ILVU 410201 1 demurrage", "what_the_records_show": "3 chargeable days, USD 240.00", "rule": "DD-1",
                      "mark": "Differs from the invoice"}],
            "reply_text": "Our figures give 3 chargeable days and USD 240.00 against the USD 1,870.00 invoiced.",
            "proposal": "for the commercial manager to approve, the charge is lower than invoiced"}
    saved = post(client, "/dispute-cases/DND-5301/reviews", body)
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert {k: v for k, v in store.data["tm_dispute_cases"]["DND-5301"].items() if k != "review_drafts"} == before
    assert get(client, "/dispute-cases/DND-5301")["drafts_on_file"] == {"dispute_reviews": 1}
    post(client, "/dispute-cases/DND-5301/reviews", {**body, "reply_text": ""}, 422)
    post(client, "/dispute-cases/DND-5301/reviews", {**body, "proposal": "waive the charge"}, 422)
    post(client, "/dispute-cases/DND-5301/reply", {"sent_by": "  "}, 422)
    post(client, "/dispute-cases/DND-5301/reply", {"sent_by": "Talia Vossberg", "draft_version": 2}, 409)
    sent = post(client, "/dispute-cases/DND-5301/reply", {"sent_by": "Talia Vossberg", "approval_note": "Approved."})
    assert sent["kind"] == "change" and sent["reply"]["sent_by"] == "Talia Vossberg" and sent["reply"]["draft_version"] == 1
    assert sent["reply"]["text"] == body["reply_text"]
    case = get(client, "/dispute-cases/DND-5301")
    assert case["status"] == "answered" and case["invoice"] == before["invoice"]
    assert post(client, "/dispute-cases/DND-5301/reply", {"sent_by": "Talia Vossberg"}, 409)["detail"].startswith("Version 1")


BODY = {"rows": [{"item": "ILVU 410201 1 demurrage", "what_the_records_show": "3 chargeable days", "rule": "DD-1",
                  "mark": "differs from the invoice"}],
        "reply_text": "Our figures give 3 chargeable days.",
        "proposal": "for the commercial manager to approve, the charge is lower than invoiced"}
NOTHING_TO_SEE = ("   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")


@pytest.mark.parametrize("today", ["2026-12-04", "2026-12-26", "2027-02-15", "2027-07-01", "2027-10-20", "2027-12-08"])
def test_the_invoices_stand_as_billed_on_another_date(today):
    """A public holiday falls in the days on some dates and not on others: the invoice is billed right on each."""
    with TestClient(create_app(make_env(PORT_TODAY=today))) as c:
        for cid in ("DND-5302", "DND-5310", "DND-5311", "DND-5312"):
            a = review(c, cid)
            assert a["readings"][0]["difference_from_the_invoice"] == 0.0, cid
            assert a["proposal_the_rules_give"] == "for the commercial manager to approve, the charge stands as invoiced", cid
        case = get(c, "/dispute-cases/DND-5311")
        assert f"{case['invoice']['lines'][0]['chargeable_days']} chargeable days" in case["replies_sent"][0]["text"]
        for cid in ("DND-5301", "DND-5302", "DND-5303", "DND-5304", "DND-5310", "DND-5311", "DND-5312"):
            assert all(r["total"] <= get(c, f"/dispute-cases/{cid}")["invoice"]["total"] for r in review(c, cid)["readings"]), cid


def test_the_day_the_customer_of_dnd_5304_names_is_one_of_the_days_counted():
    day = date(2026, 11, 30)
    while day <= date(2028, 12, 31):
        words = next(x for x in build_dnd(day)["tm_dispute_cases"].values() if x["id"] == "DND-5304")["claim"]["words"]
        back = stay_back(day)
        named = [n for n in range(back + 7, back + 17)
                 if words.startswith(long_date((day - timedelta(days=n)).isoformat()) + " was ")]
        assert len(named) == 1 and " Day and should not count." in words, (day, words)
        day += timedelta(days=1)
    words = lambda d: build_dnd(d)["tm_dispute_cases"]["DND-5304"]["claim"]["words"]  # noqa: E731
    assert words(date(2026, 11, 30)).startswith("16 Nov 2026 was Charter Day and should not count.")
    assert words(date(2027, 1, 4)).startswith("12 Oct 2026 was Lantern Day and should not count.")
    assert words(date(2027, 2, 15)).startswith("16 Nov 2026 was Charter Day and should not count.")
    assert words(date(2027, 7, 1)).startswith("22 Jun 2027 was Harbour Day and should not count.")


def test_dnd_5304_is_the_silent_case_on_every_date(app, store):
    """The contract says nothing about public holidays and one falls in the days: the figures of the page, both ways, with one
    closure not counted, on every date. The other disputes keep their answers beside it."""
    words = {"DND-5301": "for the commercial manager to approve, the charge is lower than invoiced",
             "DND-5302": "for the commercial manager to approve, the charge stands as invoiced",
             "DND-5303": "for the commercial manager, the records disagree",
             "DND-5304": "for the commercial manager, the rules do not cover it",
             "DND-5310": "for the commercial manager to approve, the charge stands as invoiced",
             "DND-5311": "for the commercial manager to approve, the charge stands as invoiced",
             "DND-5312": "for the commercial manager to approve, the charge stands as invoiced"}
    terminal = next(r.app for r in app.routes if getattr(r, "name", "") == "terminal")
    review_of = next(r.endpoint for r in terminal.routes if getattr(r, "path", "") == "/dispute-cases/{case_id}/review")
    keep = ("tm_dispute_cases", "tm_containers", "tm_contracts", "tm_closures", "tm_vessel_calls")
    day = date(2026, 11, 30)
    while day <= date(2028, 12, 31):
        part = build_terminal(day)
        store.data.update({k: part[k] for k in keep})
        for cid, proposal in words.items():
            x = review_of(cid)
            a = x["added_by_the_operator"]
            assert a["proposal_the_rules_give"] == proposal, (day, cid)
            if cid != "DND-5304":
                continue
            assert [(r["lines"][0]["days_counted"], r["lines"][0]["days_left"], r["lines"][0]["chargeable_days"], r["total"])
                    for r in a["readings"]] == [(11, 10, 5, 200.0), (11, 9, 4, 160.0)], day
            rows = [m["item"] for m in a["rule_measures"]]
            assert sum(i.startswith("terminal closure ") for i in rows) == 1 and "public holidays" in rows, day
            assert "the figure with the public holidays not counted" in a["rule_measures"][-1]["sentence"], day
            events = a["containers"][0]["events"]
            call = part["tm_vessel_calls"][events[0]["call_id"]]
            assert call["estimated_arrival"] < events[0]["at"] < call["estimated_departure"], day
            assert max(e["at"] for e in events)[:10] < x["invoice"]["issued_on"] < x["claim"]["received_at"][:10] <= day.isoformat()
        day += timedelta(days=1)


def test_a_stay_further_back_has_a_call_and_a_closure_of_its_own():
    page, later = build_terminal(date(2026, 11, 30)), build_terminal(date(2027, 2, 15))
    assert list(page["tm_closures"]) == ["TCL-11"] and "VC-5148" not in page["tm_vessel_calls"]
    assert list(later["tm_closures"]) == ["TCL-10", "TCL-11"] and later["tm_vessel_calls"]["VC-5148"]["status"] == "departed"
    assert later["tm_containers"]["ILVU 410245 4"]["call_id"] == "VC-5148"


def test_a_figure_above_the_invoice_goes_to_the_commercial_manager(client, store):
    """No case held bills less than its days give. One that does is not told that the charge stands as invoiced."""
    for cid, lower in (("DND-5302", 600.0), ("DND-5310", 159.99), ("DND-5312", 0.0)):
        store.data["tm_dispute_cases"][cid]["invoice"]["total"] = lower
        a, i = review(client, cid), items(client, cid)
        assert a["proposal_the_rules_give"] == "for the commercial manager, the rules do not cover it", cid
        assert i["the invoice"]["standing"] == "differs from the invoice"
        row = i["a figure above the invoice"]
        assert (row["rule"], row["standing"]) == ("DD-9", "rules silent") and row["sentence"] == a["rules_silent_sentence"]
    assert "by USD 65.00. The charge rules say nothing about an invoice that asks less" in row["sentence"]
    assert "a figure above the invoice" not in items(client, "DND-5311") and "a figure above the invoice" not in items(client, "DND-5301")
    store.data["tm_dispute_cases"]["DND-5303"]["invoice"]["total"] = 100.0  # the records disagree: that comes first
    assert review(client, "DND-5303")["proposal_the_rules_give"] == "for the commercial manager, the records disagree"


def test_a_reply_needs_a_name_and_a_text_that_can_be_seen(client):
    for blank in NOTHING_TO_SEE:
        post(client, "/dispute-cases/DND-5301/reviews", {**BODY, "reply_text": blank}, 422)
    assert get(client, "/dispute-cases/DND-5301/reviews")["count"] == 0
    post(client, "/dispute-cases/DND-5301/reviews", BODY)
    for blank in NOTHING_TO_SEE:
        refused = post(client, "/dispute-cases/DND-5301/reply", {"sent_by": blank}, 422)
        assert "a name is needed" in refused["detail"] and refused["applied"] is False
    assert get(client, "/dispute-cases/DND-5301")["status"] == "open"


def test_a_case_already_answered_is_not_answered_again(client):
    post(client, "/dispute-cases/DND-5301/reviews", BODY)
    post(client, "/dispute-cases/DND-5301/reply", {"sent_by": "Talia Vossberg"})
    post(client, "/dispute-cases/DND-5301/reviews", BODY)
    again = post(client, "/dispute-cases/DND-5301/reply", {"sent_by": "Talia Vossberg", "draft_version": 2}, 409)
    assert again["detail"] == "DND-5301 is already answered: Talia Vossberg sent the reply on 30 Nov 2026. Nothing was sent."
    post(client, "/dispute-cases/DND-5310/reviews", BODY)
    old = post(client, "/dispute-cases/DND-5310/reply", {"sent_by": "Talia Vossberg"}, 409)
    assert old["detail"] == "DND-5310 is already answered: Talia Vossberg sent the reply on 21 Oct 2026. Nothing was sent."
    assert all(len(get(client, f"/dispute-cases/{cid}")["replies_sent"]) == 1 for cid in ("DND-5301", "DND-5310"))


def test_a_contract_is_read_by_the_party_id_and_not_by_an_id_of_another_kind(client):
    for other in ("VEH-1112", "XYZ-1112", "1112"):
        assert other in get(client, f"/contracts/{other}", 404)["detail"]
    assert get(client, "/contracts/PTY-1112")["id"] == "CTR-1112"
