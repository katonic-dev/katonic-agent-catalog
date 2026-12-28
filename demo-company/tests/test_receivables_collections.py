"""Receivables, Collections Prioritisation: every right answer of the collections section of
scenarios/receivables-collections.md proved against the service, the rules that must not fire, the draft and the send."""
import copy

from conftest import H


def get(client, path, status=200):
    r = client.get(f"/receivables{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/receivables{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def col(client, q=""):
    a = get(client, f"/collections?{q}")["added_by_the_company"]
    return a, [(m["item"].split(", ")[-1], m["standing"]) for m in a["rule_measures"]], {m["item"]: m for m in a["rule_measures"]}


def test_ent_2_on_30_nov_a_final_notice_to_cus_602(client):
    a, order, r = col(client, "entity_id=ENT-2")
    assert a["proposal_the_rules_give"] == "for the credit controller to approve, a letter is drafted"
    assert order == [("CUS-602", "stage due"), ("CUS-620", "no stage due"), ("CUS-615", "no stage due"),
                     ("CUS-606", "excluded"), ("CUS-609", "excluded")]
    f = r["Corrin Building Supplies, CUS-602"]["facts"]
    assert f["amount_counted"] == 36500.0 and f["score"] == 50
    assert f["score_parts"] == {"ageing_points": 30, "amount_points": 10, "history_points": 10, "promise_points": 0}
    assert f["stage_due"] == "final notice" and f["fee"] == 50.0 and f["pay_by"] == "2026-12-07"
    assert f["buckets"] == {"61 to 90 days": 22000.0, "1 to 30 days": 14500.0}
    assert "20 days after DUN-9202 of 10 Nov 2026" in r["Corrin Building Supplies, CUS-602"]["sentence"]
    f620 = r["Upholland Agricultural Supplies, CUS-620"]
    assert f620["facts"]["score"] == 40 and "no further letter" in f620["sentence"]
    f615 = r["Pickering Vale Contractors, CUS-615"]
    assert f615["facts"]["score"] == 20 and f615["facts"]["promises_broken"] == ["SI-9119"]
    assert "DUN-9203 of 17 Nov 2026 is 13 days old; second reminder from 1 Dec 2026" in f615["sentence"]  # must not fire
    assert "disputed since 10 Nov 2026" in r["Gorsemoor Heating Services, CUS-606"]["sentence"]
    assert "RCT-9402" in r["Jessop and Wray Builders, CUS-609"]["sentence"] and "40 days past due, is not chased" in r[
        "Jessop and Wray Builders, CUS-609"]["sentence"]  # must not fire
    letter = a["letter"]
    assert letter["customer_id"] == "CUS-602" and letter["stage"] == "final notice"
    assert [x["id"] for x in letter["earlier_letters"]] == ["DUN-9201", "DUN-9202"]
    assert [x["sent_on_written_out"] for x in letter["earlier_letters"]] == ["21 Oct 2026", "10 Nov 2026"]
    assert [(x["id"], x["due_date_written_out"], x["balance"]) for x in letter["invoices"]] == [
        ("SI-9103", "26 Sep 2026", 22000.0), ("SI-9104", "12 Nov 2026", 14500.0)]
    assert (letter["overdue"], letter["fee"], letter["total_now_due"], letter["pay_by_written_out"]) == (
        36500.0, 50.0, 36550.0, "7 Dec 2026")
    assert letter["from"] == "Tarnwell Distribution, Ferry Row"


def test_all_three_entities_the_clock_run(client):
    a, order, r = col(client)
    assert a["proposal_the_rules_give"] == "for the credit controller, a control point first"
    assert order == [("CUS-602", "stage due"), ("CUS-617", "rules silent"), ("CUS-620", "no stage due"),
                     ("CUS-610", "disagree"), ("CUS-616", "stage due"), ("CUS-616", "control point"),
                     ("CUS-612", "stage due"), ("CUS-618", "no stage due"), ("CUS-603", "stage due"),
                     ("CUS-615", "no stage due"), ("CUS-606", "excluded"), ("CUS-607", "excluded"), ("CUS-609", "excluded"),
                     ("CUS-611", "within tolerance")]
    assert a["rows_further_down_to_name"] == ["Redwick Marine, CUS-617", "Kilnmoor Water Company, CUS-610"]
    assert a["letter"]["customer_id"] == "CUS-602" and a["letter"]["total_now_due"] == 36550.0


def test_ent_3_the_printed_terms_disagree_and_a_credit_note_no_one_approved(client):
    a, order, r = col(client, "entity_id=ENT-3")
    assert a["proposal_the_rules_give"] == "for the credit controller, the records disagree" and a["letter"] is None
    assert order == [("CUS-610", "disagree"), ("CUS-616", "stage due"), ("CUS-616", "control point"),
                     ("CUS-612", "stage due"), ("CUS-603", "stage due"), ("CUS-607", "excluded")]
    k = r["Kilnmoor Water Company, CUS-610"]
    assert k["facts"]["by_the_register"]["oldest_days"] == 7 and k["facts"]["by_the_printed_terms"]["oldest_days"] == 22
    assert k["facts"]["by_the_register"]["score"] == 30 and k["facts"]["by_the_printed_terms"]["score"] == 30
    assert "due 23 Nov 2026" in k["sentence"] and "first reminder from 8 Dec 2026" in k["sentence"]
    assert "due 8 Nov 2026" in k["sentence"]
    q = r["Quenby Industrial Estates, CUS-616"]
    assert q["facts"]["amount_counted"] == 18900.0 and "USD 12,600.00 with SI-9123 counted" in q["sentence"]
    assert q["facts"]["stage_due"] == "second reminder" and q["facts"]["fee"] == 25.0
    cn = r["Credit note SI-9123, CUS-616"]
    assert "USD 6,300.00 against SI-9122, raised on 24 Nov 2026 by Lorcan Whitby (EMP-3056), no approval recorded" in cn["sentence"]
    assert r["Millbeck Retail Parks, CUS-612"]["facts"]["stage_due"] == "first reminder"
    d = r["Dellow Construction, CUS-603"]
    assert d["facts"]["score"] == 20 and d["facts"]["stage_due"] == "second reminder" and "SI-9107, 60 days" in d["sentence"]
    assert "promise to pay by 3 Dec 2026, recorded on 26 Nov 2026" in r["Hollybank Care Estates, CUS-607"]["sentence"]


def test_ent_1_a_part_dispute_and_a_payment_five_short(client):
    a, order, r = col(client, "entity_id=ENT-1")
    assert a["proposal_the_rules_give"] == "for the credit controller, the rules do not cover it" and a["letter"] is None
    assert order == [("CUS-617", "rules silent"), ("CUS-618", "no stage due"), ("CUS-611", "within tolerance")]
    m = r["Redwick Marine, CUS-617"]
    assert m["facts"]["amount_counted"] == 24000.0 and m["facts"]["amount_with_the_part_left_out"] == 14500.0
    assert m["facts"]["score"] == 40 and "31 days after DUN-9208 of 30 Oct 2026" in m["sentence"]
    s = r["Stavely Rail Depots, CUS-618"]
    assert "SI-9125, 14 days" in s["sentence"] and "first reminder from 1 Dec 2026" in s["sentence"]  # must not fire
    w = r["Lowther Fire Systems, CUS-611"]
    assert w["facts"]["shortfall"] == 5.0 and "RCT-9403 on 12 Nov 2026" in w["sentence"]  # must not fire


def test_ent_2_on_23_nov_as_the_records_stood(client):
    a, order, r = col(client, "entity_id=ENT-2&list_date=23 Nov 2026")
    assert a["proposal_the_rules_give"] == "for the credit controller, no letter is due" and a["letter"] is None
    assert order == [("CUS-602", "no stage due"), ("CUS-620", "no stage due"), ("CUS-609", "stage due"),
                     ("CUS-615", "no stage due"), ("CUS-606", "excluded")]
    c602 = r["Corrin Building Supplies, CUS-602"]
    assert c602["facts"]["score"] == 40 and "SI-9103, 58 days" in c602["sentence"] and "SI-9104, 11 days" in c602["sentence"]
    assert "final notice from 24 Nov 2026" in c602["sentence"]  # must not fire
    assert "SI-9120, 93 days" in r["Upholland Agricultural Supplies, CUS-620"]["sentence"]
    assert r["Jessop and Wray Builders, CUS-609"]["facts"]["score"] == 30
    assert "6 days old" in r["Pickering Vale Contractors, CUS-615"]["sentence"]


def test_a_day_ahead_and_an_entity_not_held(client):
    ahead = get(client, "/collections?list_date=7 Dec 2026")
    assert ahead["sentence"] == "A collections list is worked out for today or an earlier day. 7 Dec 2026 is ahead."
    assert "ENT-4" in get(client, "/collections?entity_id=ENT-4", 404)["detail"]
    assert get(client, "/collections?list_date=today&entity_id=ENT-2")["list_date"] == "2026-11-30"


def test_a_list_is_a_draft_and_the_send_is_a_change_for_the_credit_controller(client, store):
    before = copy.deepcopy(store.data["ar_dunning"])
    body = {"list_date": "30 Nov 2026", "entity_id": "ENT-2",
            "rows": [{"account": "Corrin Building Supplies, CUS-602", "overdue_ageing_and_score": "USD 36,500.00",
                      "stage_due": "final notice", "mark": "Stage due"}],
            "proposal": "for the credit controller, a control point first"}
    send = {"list_date": "30 Nov 2026", "entity_id": "ENT-2", "sent_by": "Halla Prothero"}
    no_letter = post(client, "/collections/drafts", body)
    assert no_letter["draft"]["version"] == 1 and store.data["ar_dunning"] == before
    assert post(client, "/collections/send-letter", send, 409)["detail"] == (
        "No draft letter is saved for the list of 30 Nov 2026. Nothing was sent.")
    post(client, "/collections/drafts", {**body, "letter": "Tarnwell Distribution, Ferry Row. 30 Nov 2026. To Corrin "
                                                             "Building Supplies (CUS-602). Final notice."})
    assert get(client, "/collections?entity_id=ENT-2")["drafts_on_file"] == {"collections_lists": 2}
    assert get(client, "/collections/drafts?entity_id=ENT-2")["count"] == 2
    post(client, "/collections/send-letter", {**send, "sent_by": " "}, 422)
    out = post(client, "/collections/send-letter", send)
    rec = out["letter"]
    assert out["kind"] == "change" and rec["id"] == "DUN-9240" and rec["stage"] == "final notice"
    assert rec["customer_id"] == "CUS-602" and rec["state"] == "unresolved" and rec["sent_by"] == "Halla Prothero"
    assert rec["invoice_ids"] == ["SI-9103", "SI-9104"] and rec["total_now_due"] == 36550.0
    assert "already sent today, as DUN-9240" in post(client, "/collections/send-letter", send, 409)["detail"]
    post(client, "/collections/drafts", {**body, "list_date": "23 Nov 2026", "letter": "x"})
    assert "not today's" in post(client, "/collections/send-letter", {**send, "list_date": "23 Nov 2026"}, 409)["detail"]
    post(client, "/collections/drafts", {**body, "proposal": "send it now"}, 422)
    assert get(client, "/dunning-letters?sent_on=today")["items"][0]["id"] == "DUN-9240"
    client.post("/admin/reset/receivables", headers=H)
    assert "DUN-9240" not in store.data["ar_dunning"]


def test_the_letters_as_held(client):
    assert get(client, "/dunning-letters?customer_id=CUS-620")["count"] == 3
    assert get(client, "/dunning-letters?state=cancelled")["items"][0]["id"] == "DUN-9214"
    assert get(client, "/dunning-letters?stage=final notice")["items"][0]["id"] == "DUN-9204"


ROWS = [{"account": "Corrin Building Supplies, CUS-602", "overdue_ageing_and_score": "USD 36,500.00", "mark": "stage due"}]
DRAFTED = "for the credit controller to approve, a letter is drafted"


def test_a_name_and_a_letter_that_show_nothing_are_no_name_and_no_letter(client, store):
    before = copy.deepcopy(store.data["ar_dunning"])
    point = {"rows": ROWS, "proposal": "for the credit controller, a control point first"}
    for blank in ("\u200b", "\u3164", "\u115f \u00a0", "-", "\u2013", "\ufe0f"):
        assert "with a letter" not in post(client, "/collections/drafts", {**point, "letter": blank})["message"]
        assert "No draft letter is saved" in post(client, "/collections/send-letter", {"sent_by": "Halla Prothero"}, 409)["detail"]
    post(client, "/collections/drafts", {**point, "letter": "To CUS-602. Final notice."})
    for blank in ("", " ", "\u200b", "\u3164", "\u115f", "-", ".", "\u034f", "\u180b", "\ufe0f", "\u17b4", "\U000e0100"):
        post(client, "/collections/send-letter", {"sent_by": blank}, 422)
    assert store.data["ar_dunning"] == before


def test_the_letter_and_the_proposal_agree(client, store):
    said = post(client, "/collections/drafts", {"rows": ROWS, "letter": "To CUS-602.",
                                                "proposal": "for the credit controller, no letter is due"}, 422)["detail"]
    assert "the proposal says that no letter is due" in said and said.endswith("Nothing was saved.")
    for letter in ("", "\u200b", "-", "\u2014"):
        post(client, "/collections/drafts", {"rows": ROWS, "letter": letter, "proposal": DRAFTED}, 422)
    assert store.data.get("ar_list_drafts", {}) == {}
    saved = post(client, "/collections/drafts", {"rows": ROWS, "letter": "-", "proposal": "for the credit controller, no letter is due"})
    assert "with a letter" not in saved["message"]


def test_a_letter_that_does_not_name_the_customer_is_not_sent(client, store):
    before = copy.deepcopy(store.data["ar_dunning"])
    post(client, "/collections/drafts", {"rows": ROWS, "letter": "To Upholland (CUS-620).", "proposal": DRAFTED})
    assert post(client, "/collections/send-letter", {"sent_by": "Halla Prothero"}, 409)["detail"] == (
        "The letter of list version 1 does not name CUS-602, the account first in the order. Nothing was sent.")
    assert store.data["ar_dunning"] == before


def test_a_list_between_the_two_due_dates_of_the_printed_terms(client):
    for day in ("2026-11-21", "2026-11-23"):
        m = col(client, f"entity_id=ENT-3&list_date={day}")[2]["Kilnmoor Water Company, CUS-610"]
        assert "SI-9121, USD 27,300.00, dated 9 Oct 2026; by the register's net 45, due 23 Nov 2026, not yet past due, " in m["sentence"]
        assert "USD 0.00" not in m["sentence"] and "0 days past due" not in m["sentence"].replace("30 days", "")
    assert "either way" not in m["sentence"] and "15 days past due" in m["sentence"] and "1 to 30 days" in m["sentence"]


def test_a_date_with_a_year_past_the_calendar_is_refused_in_the_save_and_the_send(client):
    for text in ("1 Dec 99999999999999999999", "2026-11-30xyz"):
        for said in (post(client, "/collections/drafts", {"list_date": text, "rows": ROWS, "letter": "To CUS-602.", "proposal": DRAFTED}, 422),
                     post(client, "/collections/send-letter", {"list_date": text, "sent_by": "Halla Prothero"}, 422)):
            assert "cannot be read as a date" in said["detail"]
