"""Sales, group 2: the deal desk (sales/spec/02-deals-and-quotes.md). Every right answer of SCENARIOS.md, the saves, the
one change record_deal_approval with each of its refusals, and the arrivals."""
import pytest

from company_demo import events
from conftest import H

P = "/sales"


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def rows_of(client, path):
    a = get(client, path)["added_by_the_company"]
    return [(m["item"], m["standing"]) for m in a["rule_measures"]], " ".join(m["sentence"] for m in a["rule_measures"]), \
        a["proposal_the_rules_give"]


RC = ["Stage fields", "Close date", "Amount", "Stage history", "Next step", "Owner", "Close date moves"]
DA = ["Quote", "Discount", "Margin", "Payment terms", "Terms added", "Approver", "Independence"]
OF = ["Lines", "Customer name", "Signatory", "Signed date", "Payment terms", "Deal approval", "Countersignature", "Clauses added"]
QC_TAIL = ["Discount", "Margin", "Validity", "Payment terms", "Approver"]
CASES = {
    "/opportunities/OPP-1501/record": (RC, ["met"] * 6 + ["nothing found"], ["30 Nov 2026, today, which is not past", "USD 4,655.00"],
                                       "for the sales operations manager, the record is complete"),
    "/opportunities/OPP-1502/record": (RC, ["not met", "not met", "not met", "met", "does not apply", "met", "nothing found"],
                                       ["missing: product lines", "25 Nov 2026 has passed", "USD 12,000.00 with no product line"],
                                       "back to the owner, fields to complete"),
    "/opportunities/OPP-1503/record": (RC, ["met", "met", "met", "met", "does not apply", "met", "control point"],
                                       ["Moved later 3 times in the 90 days", "on 20 Nov 2026 from 22 Dec 2026 to 20 Jan 2027"],
                                       "for the sales operations manager, a control point first"),
    "/opportunities/OPP-1504/record": (RC, ["met", "met", "disagree", "met", "met", "met", "nothing found"],
                                       ["By the product lines USD 48,600.00", "by QUO-1821, sent on 24 Nov 2026, USD 46,200.00"],
                                       "for the sales operations manager, the records disagree"),
    "/opportunities/OPP-1505/record": (RC, ["rules silent", "met", "met", "met", "does not apply", "met", "nothing found"],
                                       ["\"on hold\", which the stage table does not hold"],
                                       "for the sales operations manager, the rules do not cover it"),
    "/quotes/QUO-1801/check": (["Line 1, press-fit elbow 22 mm, box of 50", "Line 2, press-fit tee 22 mm, box of 50"] + QC_TAIL,
                               ["met", "met", "within", "met", "met", "met", "does not apply"],
                               ["USD 245.00 on a list of USD 4,900.00, 5.0%, exactly 5.0%, which needs no approval", "margin 37.2%",
                                "30 days, exactly 30, which is met"], "for the deal desk manager, the quote follows the rules"),
    "/quotes/QUO-1802/check": (["Line 1, press-fit tee 22 mm, box of 50", "Line 2, legacy valve 15 mm"] + QC_TAIL,
                               ["not met", "not met", "within", "met", "met", "met", "does not apply"],
                               ["the price book gives USD 78.00 from 15 Nov 2026", "discontinued from 31 Oct 2026"],
                               "back to the account executive for corrections"),
    "/quotes/QUO-1803/check": (["Line 1, isolation valve 22 mm", "Line 2, heavy wall bracket, box of 20"] + QC_TAIL,
                               ["met", "met", "approval needed", "met", "met", "met", "met"],
                               ["USD 960.00 on a list of USD 6,820.00, 14.1%, the sales director", "margin 32.3%"],
                               "for the deal desk manager, discount approval needed"),
    "/quotes/QUO-1804/check": (["Line 1, press-fit elbow 22 mm, box of 50"] + QC_TAIL,
                               ["met", "approval needed", "met", "met", "met", "control point"],
                               ["8.0%, the deal desk manager", "Cressida Holm (EMP-3356), prepared the quote"],
                               "for the deal desk manager, a control point first"),
    "/quotes/QUO-1805/check": (["Line 1, isolation valve 22 mm"] + QC_TAIL,
                               ["disagree", "disagree", "disagree", "met", "met", "disagree"],
                               ["9.8%, the deal desk manager", "17.2%, the sales director", "margin 33.5%, met", "margin 27.5%, below 30.0%, not met"],
                               "for the deal desk manager, the records disagree"),
    "/quotes/QUO-1806/check": (["Line 1, installation, a day of a two-person crew", "Line 2, isolation valve 22 mm"] + QC_TAIL,
                               ["met", "rules silent", "rules silent", "rules silent", "met", "met", "rules silent"],
                               ["10.1%", "0.0%", "margin 29.7%", "margin 36.5%"], "for the deal desk manager, the rules do not cover it"),
    "/opportunities/OPP-1511/approval": (DA, ["met", "approval needed", "met", "met", "nothing found", "met", "met"],
                                         ["USD 6,720.00 on a list of USD 33,600.00, 20.0%, exactly the limit", "Margin 31.3%"],
                                         "for the approver to decide, a pack is drafted"),
    "/opportunities/OPP-1512/approval": (DA, ["not met"] + ["does not apply"] * 6, ["QUO-1812, is still a draft"],
                                         "back to the account executive, the quote is not ready"),
    "/opportunities/OPP-1513/approval": (DA, ["met", "approval needed", "met", "met", "nothing found", "met", "control point"],
                                         ["Cressida Holm (EMP-3356) is named to approve and prepared the quote"],
                                         "for the approver, a control point first"),
    "/opportunities/OPP-1514/approval": (DA, ["met", "disagree", "disagree", "met", "nothing found", "disagree", "met"],
                                         ["18.0%, the sales director", "22.0%, the managing director, Clemence Ardley (EMP-3032)",
                                          "margin 32.9%", "margin 29.5%"], "for the approver, the records disagree"),
    "/opportunities/OPP-1515/approval": (DA, ["met", "within", "met", "met", "rules silent", "does not apply", "met"],
                                         ["most favoured customer price clause"], "for the approver, the rules do not cover it"),
    "/order-forms/ORF-1901/check": (OF, ["met"] * 5 + ["does not apply", "met", "nothing found"],
                                    ["the valid-until date itself, which is in time", "4.0%, needing no approval"],
                                    "for the deal desk manager, ready to book"),
    "/order-forms/ORF-1902/check": (OF, ["met", "not met", "not met", "met", "met", "does not apply", "met", "nothing found"],
                                    ["\"Pickering Vale Construction\"", "Pickering Vale Contractors (CUS-615)", "Philippa Orme (CON-1353)"],
                                    "back to the account executive for corrections"),
    "/order-forms/ORF-1903/check": (OF, ["met", "met", "met", "met", "met", "met", "control point", "nothing found"],
                                    ["DAP-1833 approved by Saskia Brandreth (EMP-3039)", "Rollo Fenwick (EMP-3353), the owner of OPP-1543"],
                                    "for the deal desk manager, a control point first"),
    "/order-forms/ORF-1904/check": (OF, ["disagree", "met", "met", "met", "met", "does not apply", "met", "nothing found"],
                                    ["the e-signature record ES-7718 gives USD 46,200.00"], "for the deal desk manager, the records disagree"),
    "/order-forms/ORF-1905/check": (OF, ["met", "met", "met", "met", "met", "does not apply", "met", "rules silent"],
                                    ["delivery to site in two drops at no charge"], "for the deal desk manager, the rules do not cover it"),
}


@pytest.mark.parametrize("path", list(CASES))
def test_every_case_gives_the_rows_figures_and_proposal_of_scenarios(client, path):
    names, marks, words, proposal = CASES[path]
    rows, text, got = rows_of(client, path)
    assert rows == list(zip(names, marks))
    for w in words:
        assert w in text, w
    assert got == proposal


@pytest.mark.parametrize("path,ident", [("/opportunities/OPP-1599/record", "OPP-1599"), ("/quotes/QUO-1899/check", "QUO-1899"),
                                        ("/opportunities/OPP-1599/approval", "OPP-1599"), ("/order-forms/ORF-1999/check", "ORF-1999")])
def test_a_record_not_held_answers_404_with_its_id(client, path, ident):
    assert ident in get(client, path, 404)["detail"]


def save_pack(client, opp, pack="The approval pack text."):
    a = get(client, f"/opportunities/{opp}/approval")["added_by_the_company"]
    body = {"rows": [{"check": m["item"], "what_the_records_show": m["sentence"], "rule": m["rule"], "mark": m["standing"]}
                     for m in a["rule_measures"]], "proposal": a["proposal_the_rules_give"], "summary": "s",
            "pack": pack if a["proposal_the_rules_give"] == "for the approver to decide, a pack is drafted" else ""}
    r = client.post(P + f"/opportunities/{opp}/approval-packs", headers=H, json=body)
    assert r.status_code == 200, r.text
    return r.json()


def test_the_pack_figures_are_given_only_where_a_pack_is_drafted(client):
    pack = get(client, "/opportunities/OPP-1511/approval")["added_by_the_company"]["pack"]
    assert pack["quote_id"] == "QUO-1811" and pack["total"] == 26880.0 and pack["list_total"] == 33600.0
    assert pack["discount_percent"] == 20.0 and pack["margin_percent"] == 31.3 and pack["approver_id"] == "EMP-3039"
    for opp in ("OPP-1512", "OPP-1513", "OPP-1514", "OPP-1515"):
        assert get(client, f"/opportunities/{opp}/approval")["added_by_the_company"]["pack"] is None


def test_record_deal_approval_records_only_the_approver_and_only_once(client):
    url = P + "/opportunities/%s/approval/record"
    r = client.post(url % "OPP-1512", headers=H, json={"approved_by": "Saskia Brandreth"})
    assert r.status_code == 409 and r.json()["detail"] == "No deal approval pack is saved for OPP-1512. Nothing was recorded."
    save_pack(client, "OPP-1513")
    r = client.post(url % "OPP-1513", headers=H, json={"approved_by": "Cressida Holm"})
    assert r.status_code == 409 and r.json()["detail"] == "The latest draft for OPP-1513 holds no approval pack. Nothing was recorded."
    save_pack(client, "OPP-1511")
    r = client.post(url % "OPP-1511", headers=H, json={"approved_by": "Cressida Holm"})
    assert r.status_code == 409 and r.json()["detail"] == "The sales director approves OPP-1511. Nothing was recorded."
    r = client.post(url % "OPP-1511", headers=H, json={})
    assert r.status_code == 409
    r = client.post(url % "OPP-1511", headers=H, json={"approved_by": "Saskia Brandreth", "draft_version": 1})
    assert r.status_code == 200, r.text
    rec = r.json()["approval"]
    assert rec["id"] == "DAP-1811" and rec["quote_id"] == "QUO-1811" and rec["approved_by"] == "EMP-3039"
    assert rec["approved_on"] == "2026-11-30" and rec["discount_percent"] == 20.0
    r = client.post(url % "OPP-1511", headers=H, json={"approved_by": "EMP-3039"})
    assert r.status_code == 409 and r.json()["detail"] == "QUO-1811 was approved on 30 Nov 2026. Nothing was recorded."


def test_the_change_is_named_a_change_and_the_saves_drafts(client):
    doc = client.get("/sales/openapi.json").json()
    summaries = {op["operationId"]: op["summary"] for item in doc["paths"].values() for op in item.values()}
    assert summaries["record_deal_approval"].endswith("(change)")
    assert all(summaries[o].endswith("(draft)") for o in summaries if o.startswith("save_"))


def test_the_lists_read_the_deals(client):
    assert {x["id"] for x in get(client, "/opportunities?owner_id=EMP-3352&state=open")["items"]} == \
        {"OPP-1501", "OPP-1504", "OPP-1512", "OPP-1515", "OPP-1544"}
    assert [x["id"] for x in get(client, "/quotes?state=draft")["items"]] == ["QUO-1812"]
    assert get(client, "/order-forms")["count"] == 5 and get(client, "/products")["count"] == 9


@pytest.mark.parametrize("kind,path,first,second", [
    ("opportunity-updated", "/opportunities/%s/record", "for the sales operations manager, the record is complete",
     "back to the owner, fields to complete"),
    ("quote-submitted", "/quotes/%s/check", "for the deal desk manager, the quote follows the rules",
     "for the deal desk manager, discount approval needed"),
    ("approval-requested", "/opportunities/%s/approval", "for the approver to decide, a pack is drafted",
     "for the approver to decide, a pack is drafted"),
    ("order-form-received", "/order-forms/%s/check", "for the deal desk manager, ready to book",
     "back to the account executive for corrections")])
def test_the_arrivals_add_one_record_each_from_two_templates(client, store, kind, path, first, second):
    got = []
    for _ in range(2):
        out = events.simulate(store, kind)
        got.append(get(client, path % out["item_id"])["added_by_the_company"]["proposal_the_rules_give"])
    assert got == [first, second]
    assert rows_of(client, "/owners/EMP-3040/stalled-deals")[2] == "for the sales director, nothing stalled"


@pytest.mark.parametrize("blank", ["", "   ", " \u200b\u3164", "\u115f", "-"])
def test_a_pack_that_shows_nothing_is_not_approved(client, store, blank):
    save_pack(client, "OPP-1511", pack=blank)
    r = client.post(P + "/opportunities/OPP-1511/approval/record", headers=H, json={"approved_by": "EMP-3039"})
    assert r.status_code == 409 and r.json()["detail"] == "The latest draft for OPP-1511 holds no approval pack. Nothing was recorded."
    assert "DAP-1811" not in store.data["sl_deal_approvals"]


def test_an_approved_quote_is_named_as_approved_and_takes_no_other_pack(client):
    path = "/opportunities/OPP-1543/approval"
    a = get(client, path)["added_by_the_company"]
    quote = a["rule_measures"][0]
    assert quote["standing"] == "met"
    held = next(x for x in client.app.state.ctx.store.data["sl_deal_approvals"].values() if x["id"] == "DAP-1833")
    assert "; it was approved by Saskia Brandreth (EMP-3039) on " in quote["sentence"] and quote["sentence"].endswith(" (DAP-1833).")
    body = {"rows": [{"check": m["item"], "what_the_records_show": m["sentence"], "rule": m["rule"], "mark": m["standing"]}
                     for m in a["rule_measures"]], "proposal": a["proposal_the_rules_give"], "pack": "The pack."}
    r = client.post(P + path + "-packs", headers=H, json=body)
    assert r.status_code == 409 and r.json()["detail"].startswith("QUO-1833 was approved on ")
    assert r.json()["detail"].endswith(" Nothing was saved.") and held["quote_id"] == "QUO-1833"
    assert get(client, path + "-packs")["items"] == []
    save_pack(client, "OPP-1511")
    client.post(P + "/opportunities/OPP-1511/approval/record", headers=H, json={"approved_by": "EMP-3039"})
    assert "approved by Saskia Brandreth (EMP-3039) on 30 Nov 2026 (DAP-1811)" in rows_of(client, "/opportunities/OPP-1511/approval")[1]
