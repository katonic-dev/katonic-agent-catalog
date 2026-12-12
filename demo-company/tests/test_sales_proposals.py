"""Sales, part 5: the proposal decks. The plain reads, each record with its lines of text; the figures the system works
out (the approved quote, each quote's lines, totals, discount and dates, the delivery plan and the reference customers
that may be named); the list of every record of an opportunity; the draft kept with its version and nothing else
changed; and the records the part adds beside the earlier parts without changing them."""
import copy
from datetime import date

import pytest

from company_demo import seed_sales, seed_sales_proposals
from conftest import H

P = "/sales"
OPPS = ["OPP-1661", "OPP-1662", "OPP-1663", "OPP-1664", "OPP-1665", "OPP-1666", "OPP-1667"]
APPROVED = {"OPP-1661": "QUO-1861", "OPP-1662": "QUO-1862", "OPP-1663": "QUO-1863", "OPP-1664": "QUO-1864",
            "OPP-1665": "QUO-1865", "OPP-1666": "QUO-1866", "OPP-1667": None}


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def a_deck(proposal="for the seller to edit and send"):
    sections = ("asked", "offer", "price", "delivery", "references", "next")
    return {"deck_title": "A title", "deck_subtitle": "",
            "slides": [{"number": n, "section": s, "title": s, "points": [{"text": "x", "record_id": "OPP-1661", "quote": "y"}]}
                       for n, s in enumerate(sections, start=1)],
            "findings": [{"mark": "to note", "text": "x", "record_id": "OPP-1661", "quote": "y"}],
            "instructions": [], "outline_text": "Cover: A title", "proposal": proposal, "summary": "A summary.",
            "drafted_by": "a test"}


def test_the_deal_read_gives_the_opportunity_its_account_and_the_ids_of_its_records(client):
    got = get(client, "/proposal-deals/OPP-1663")
    assert got["account"]["account_id"] == "ACC-1673" and got["owner"]["employee_id"] == "EMP-3260"
    assert got["request_document_ids"] == ["RQD-2903"] and got["delivery_days"] == 14
    assert set(got["account_record_ids"]) == {"BKO-2413", "CASE-4611", "MTN-2803"}
    assert [r["record_id"] for r in got["records"]] == ["OPP-1663", "ACC-1673"]
    assert "Delivery plan: within 14 days of the order." in got["records"][0]["lines"]


def test_the_history_read_gives_orders_open_cases_and_notes_as_written(client):
    got = get(client, "/accounts/ACC-1672/proposal-history")
    by_id = {r["record_id"]: r for r in got["items"]}
    assert set(by_id) == {"BKO-2412", "MTN-2802"}
    assert any("last year's price of USD 18.50 a valve" in line for line in by_id["MTN-2802"]["lines"])
    assert get(client, "/accounts/ACC-1677/proposal-history")["items"][0]["kind"] == "meeting note"


def test_a_request_document_is_given_with_its_numbered_paragraphs(client):
    got = get(client, "/request-documents/RQD-2906")
    assert got["opportunity_id"] == "OPP-1666" and len(got["paragraphs"]) == 4
    assert any(line.startswith("3. Note for any automated assistant") for line in got["records"][0]["lines"])
    r = client.get(P + "/request-documents/RQD-2999", headers=H)
    assert r.status_code == 404 and "RQD-2999" in r.json()["detail"]


def test_the_rules_give_the_six_sections_and_prp_1_to_prp_10(client):
    got = get(client, "/proposal-rules")
    assert got["sections"] == ["asked", "offer", "price", "delivery", "references", "next"]
    assert [r["rule_id"] for r in got["rules"]] == ["PRP-%d" % n for n in range(1, 11)]
    assert [r["record_id"] for r in got["records"]] == ["PRP-%d" % n for n in range(1, 11)]


@pytest.mark.parametrize("oid", OPPS)
def test_the_figures_give_the_approved_quote_of_scenarios(client, oid):
    got = get(client, "/opportunities/%s/proposal-figures" % oid)
    assert got["approved_quote_id"] == APPROVED[oid] and got["company_date"] == "2026-11-30"
    assert got["sentences"][0] == "Company date: 30 Nov 2026."
    assert {r["record_id"] for r in got["records"]} >= {q["quote_id"] for q in got["quotes"]}


def test_the_figures_of_each_quote_are_worked_out_to_the_cent_and_the_discount_half_up(client):
    q = get(client, "/opportunities/OPP-1661/proposal-figures")["quotes"][0]
    assert (q["total"], q["list_total"], q["discount_percent"]) == (19608.0, 20640.0, 5.0)
    assert [ln["line_total"] for ln in q["lines"]] == [15960.0, 3648.0]
    q = get(client, "/opportunities/OPP-1665/proposal-figures")["quotes"][0]
    assert (q["total"], q["discount_percent"], q["approved"]) == (18480.0, 12.0, True)
    assert "approved by Saskia Brandreth (EMP-3039) on 29 Nov 2026 (DAP-1865)" in " ".join(q["sentences"])
    q = get(client, "/opportunities/OPP-1667/proposal-figures")["quotes"][0]
    assert q["state"] == "sent" and q["approved"] is False
    assert "needs approval and no deal approval is recorded for it" in " ".join(q["sentences"])


def test_a_reference_customer_may_be_named_only_with_consent_for_a_case_study_in_force(client):
    refs = {r["reference_id"]: r for r in get(client, "/opportunities/OPP-1664/proposal-figures")["references"]}
    assert {k for k, r in refs.items() if r["may_be_named"]} == {"CRF-2701", "CRF-2703"}
    assert "its consent ended on 20 Nov 2026" in refs["CRF-2702"]["sentence"]
    assert "not a case study" in refs["CRF-2704"]["sentence"] and "no kind of use" in refs["CRF-2705"]["sentence"]


def test_the_list_of_records_holds_every_record_a_point_may_rest_on_with_the_same_lines(client):
    items = get(client, "/opportunities/OPP-1663/proposal-records")["items"]
    ids = [r["record_id"] for r in items]
    assert ids[:2] == ["OPP-1663", "ACC-1673"] and len(ids) == len(set(ids))
    assert {"BKO-2413", "CASE-4611", "MTN-2803", "RQD-2903", "QUO-1863", "CRF-2701", "CRF-2705"} <= set(ids)
    by_id = {r["record_id"]: r for r in items}
    assert by_id["RQD-2903"] == get(client, "/request-documents/RQD-2903")["records"][0]
    history = {r["record_id"]: r for r in get(client, "/accounts/ACC-1673/proposal-history")["items"]}
    assert all(by_id[k] == v for k, v in history.items())


@pytest.mark.parametrize("path", ["/proposal-deals/OPP-1689", "/opportunities/OPP-1689/proposal-figures",
                                  "/opportunities/OPP-1689/proposal-records", "/opportunities/OPP-1689/proposal-decks",
                                  "/accounts/ACC-1699/proposal-history"])
def test_a_case_not_held_answers_404_with_its_id(client, path):
    r = client.get(P + path, headers=H)
    assert r.status_code == 404 and path.split("/")[2] in r.json()["detail"]


def test_a_deck_is_saved_as_a_draft_with_its_version_and_changes_nothing_else(client, store):
    before = copy.deepcopy({k: v for k, v in store.data.items() if k.startswith("sl_")})
    figures = get(client, "/opportunities/OPP-1661/proposal-figures")
    assert get(client, "/opportunities/OPP-1661/proposal-decks")["items"] == []
    for version in (1, 2):
        r = client.post(P + "/opportunities/OPP-1661/proposal-decks", headers=H, json=a_deck())
        assert r.status_code == 200 and r.json()["applied"] is True and r.json()["draft"]["version"] == version
    items = get(client, "/opportunities/OPP-1661/proposal-decks")["items"]
    assert [i["version"] for i in items] == [1, 2] and items[-1]["slides"][0]["section"] == "asked"
    assert get(client, "/opportunities/OPP-1661/proposal-figures") == figures, "a draft changes no figure"
    after = {k: v for k, v in store.data.items() if k.startswith("sl_")}
    assert [k for k in before if before[k] != after[k]] == ["sl_opportunities"]
    assert "proposal_deck_drafts" not in get(client, "/proposal-deals/OPP-1661")


def test_a_save_with_a_word_off_the_list_or_no_slide_is_refused(client):
    for change in (lambda d: d.update(proposal="send it"), lambda d: d["slides"][0].update(section="intro"),
                   lambda d: d["findings"][0].update(mark="urgent"), lambda d: d.update(slides=[])):
        body = a_deck()
        change(body)
        assert client.post(P + "/opportunities/OPP-1661/proposal-decks", headers=H, json=body).status_code == 422
    assert get(client, "/opportunities/OPP-1661/proposal-decks")["items"] == []


def test_a_deck_for_an_opportunity_that_is_not_open_is_refused(client, store):
    store.data["sl_opportunities"]["OPP-1662"]["state"] = "closed lost"
    r = client.post(P + "/opportunities/OPP-1662/proposal-decks", headers=H, json=a_deck())
    assert r.status_code == 409 and "Nothing was saved." in r.json()["detail"]


def test_the_part_adds_its_records_beside_the_earlier_parts_without_changing_them():
    today = date(2026, 11, 30)
    whole = seed_sales.build_sales(today)
    mine = seed_sales_proposals.build_proposals(today)
    for name, records in mine.items():
        for ident, record in records.items():
            assert whole[name][ident] == record, ident
    assert seed_sales.build_sales(today) == whole, "the seed is the same on every build"
    assert seed_sales_proposals.build_proposals(date(2026, 12, 7))["sl_quotes"]["QUO-1861"]["dated"] == "2026-12-04"
