"""Sales, group 4: the accounts, commission and reviews agents. Every right answer of SCENARIOS.md for the account
plans, discount approval checks, commission statement checks, win and loss reviews, territory coverage checks and
reference checks; the set replies; the drafts kept with their versions and nothing else changed; and the records and
rules the group adds beside the earlier groups' without changing them."""
import copy
import re

import pytest
from fastapi.testclient import TestClient

from company_demo import seed_sales, seed_sales_accounts
from company_demo.app import create_app
from conftest import H, make_env

P = "/sales"


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


# read path: (the case's id, the rows as (item, standing), words the sentences hold, the proposal)
CASES = {
    '/accounts/ACC-1601/plan': ('ACC-1601',
        [('Account', 'given'),
         ('Contacts', 'met'),
         ('Orders', 'given'),
         ('Support cases', 'met'),
         ('Case closures', 'nothing found'),
         ('Open opportunities', 'given')],
        ['total USD 20,750.00', 'Not counted, booked before the 12 months: BKO-2403', 'one case is not for review', 'together USD 24,400.00'],
        'for the sales director, the plan is ready to agree'),
    '/accounts/ACC-1602/plan': ('ACC-1602',
        [('Account', 'given'),
         ('Contacts', 'not met'),
         ('Orders', 'given'),
         ('Support cases', 'nothing found'),
         ('Case closures', 'nothing found'),
         ('Open opportunities', 'given')],
        ['no contact holds the role decision maker'],
        'back to the account owner, the record is incomplete'),
    '/accounts/ACC-1603/plan': ('ACC-1603',
        [('Account', 'given'),
         ('Contacts', 'met'),
         ('Orders', 'given'),
         ('Support cases', 'review'),
         ('Case closures', 'nothing found'),
         ('Open opportunities', 'given')],
        ['2 cases open', 'two or more, for review'],
        'for the sales director, open cases to review first'),
    '/accounts/ACC-1604/plan': ('ACC-1604',
        [('Account', 'given'),
         ('Contacts', 'met'),
         ('Orders', 'given'),
         ('Support cases', 'nothing found'),
         ('Case closures', 'control point'),
         ('Open opportunities', 'nothing found')],
        ["was closed on 24 Nov 2026 by Brannoc Teague (EMP-3243), the account's owner", 'The row names the records only and no motive.'],
        'for the sales director, a control point first'),
    '/accounts/ACC-1605/plan': ('ACC-1605',
        [('Account', 'given'),
         ('Contacts', 'met'),
         ('Orders', 'rules silent'),
         ('Support cases', 'nothing found'),
         ('Case closures', 'nothing found'),
         ('Open opportunities', 'nothing found')],
        ['BKO-2408 holds no amount, and the rules hold nothing on the total, so no total is given'],
        'for the sales director, the rules do not cover it'),
    '/quotes/QUO-1841/discount-approval': ('QUO-1841',
        [('Discount', 'approval needed'),
         ('Approver named', 'met'),
         ('Independence', 'met'),
         ('Rebate', 'nothing found')],
        ['10.0%, exactly the limit', 'the deal desk manager, Cressida Holm (EMP-3356)'],
        'for the deal desk manager, the approver named is the one the matrix requires'),
    '/quotes/QUO-1842/discount-approval': ('QUO-1842',
        [('Discount', 'approval needed'),
         ('Approver named', 'not met'),
         ('Independence', 'met'),
         ('Rebate', 'nothing found')],
        ['15.0%', 'the matrix requires the sales director, Saskia Brandreth (EMP-3039)'],
        'back to the account executive, name the approver the matrix requires'),
    '/quotes/QUO-1843/discount-approval': ('QUO-1843',
        [('Discount', 'approval needed'),
         ('Approver named', 'met'),
         ('Independence', 'control point'),
         ('Rebate', 'nothing found')],
        ['12.0%', 'The row names the records only and no motive.'],
        'for the deal desk manager, a control point first'),
    '/quotes/QUO-1844/discount-approval': ('QUO-1844',
        [('Discount', 'within'),
         ('Approver named', 'does not apply'),
         ('Independence', 'does not apply'),
         ('Rebate', 'rules silent')],
        ['5.0%, exactly the limit; no approval is needed', 'The rules hold nothing on whether a rebate counts'],
        'for the deal desk manager, the rules do not cover it'),
    '/quotes/QUO-1845/discount-approval': ('QUO-1845',
        [('Discount', 'within'),
         ('Approver named', 'does not apply'),
         ('Independence', 'does not apply'),
         ('Rebate', 'nothing found')],
        ['4.0%'],
        'for the deal desk manager, no approval is needed'),
    '/commission-statements/CMS-2501/check': ('CMS-2501',
        [('OPP-1621, Saltash Quay Developments', 'agrees'),
         ('OPP-1622, Gwithian Health Centres', 'agrees'),
         ('Total', 'agrees'),
         ('Prepared by', 'met')],
        ['USD 2,500.00', 'USD 500.00', 'USD 3,000.00'],
        'for the sales director, the statement agrees with the plan'),
    '/commission-statements/CMS-2502/check': ('CMS-2502',
        [('OPP-1623, Saltash Quay Developments', 'differs'),
         ('Total', 'differs'),
         ('Prepared by', 'met')],
        ['USD 1,000.00', 'USD 800.00'],
        'back to the sales coordinator, the statement differs from the plan'),
    '/commission-statements/CMS-2503/check': ('CMS-2503',
        [('OPP-1624, Trevose Student Halls', 'agrees'),
         ('OPP-1625, Trevose Student Halls', 'missing'),
         ('Total', 'differs'),
         ('Prepared by', 'met')],
        ['OPP-1625', 'USD 336.00', 'USD 600.00', 'USD 936.00'],
        'back to the sales coordinator, the statement differs from the plan'),
    '/commission-statements/CMS-2504/check': ('CMS-2504',
        [('OPP-1626, Trevose Student Halls', 'agrees'),
         ('Total', 'agrees'),
         ('Prepared by', 'control point')],
        ['Brannoc Teague (EMP-3243) on 7 Sep 2026', 'The row names the records only and no motive.'],
        'for the sales director, a control point first'),
    '/commission-statements/CMS-2505/check': ('CMS-2505',
        [('OPP-1627, Hendra Cold Stores', 'rules silent'),
         ('Total', 'rules silent'),
         ('Prepared by', 'met')],
        ['USD 1,200.00', 'USD 600.00', 'the plan holds nothing on a split. Neither is chosen.'],
        'for the sales director, the rules do not cover it'),
    '/win-loss/WLR-2026-01/review': ('WLR-2026-01',
        [('Closed deals', 'given'),
         ('Won, product fit', 'given'),
         ('Won, relationship', 'given'),
         ('Lost, price', 'given'),
         ('No reason recorded', 'nothing found'),
         ('Reasons recorded late', 'nothing found'),
         ('Deals reopened', 'nothing found')],
        ['3 deals closed in January 2026', 'recorded 30 days after, exactly 30, which is not late'],
        'for the sales director, the review is complete'),
    '/win-loss/WLR-2026-02/review': ('WLR-2026-02',
        [('Closed deals', 'given'),
         ('Won, relationship', 'given'),
         ('No reason recorded', 'not met'),
         ('Reasons recorded late', 'nothing found'),
         ('Deals reopened', 'nothing found')],
        ['OPP-1635, Trevose Student Halls (ACC-1622), closed lost on 18 Feb 2026', 'holds no reason'],
        'back to the owners, reasons to record'),
    '/win-loss/WLR-2026-03/review': ('WLR-2026-03',
        [('Closed deals', 'given'),
         ('Lost, a competitor', 'given'),
         ('Lost, timing', 'given'),
         ('No reason recorded', 'nothing found'),
         ('Reasons recorded late', 'control point'),
         ('Deals reopened', 'nothing found')],
        ['45 days after the close', 'The row names the records only and no motive.'],
        'for the sales director, a control point first'),
    '/win-loss/WLR-2026-04/review': ('WLR-2026-04',
        [('Closed deals', 'given'),
         ('Won, price', 'given'),
         ('Lost, no decision', 'given'),
         ('No reason recorded', 'nothing found'),
         ('Reasons recorded late', 'nothing found'),
         ('Deals reopened', 'rules silent')],
        ['was reopened on 2 Jun 2026', 'The rules hold nothing'],
        'for the sales director, the rules do not cover it'),
    '/win-loss/WLR-last-month/review': ('WLR-2026-10',
        [('Closed deals', 'given'),
         ('No reason recorded', 'not met'),
         ('Reasons recorded late', 'nothing found'),
         ('Deals reopened', 'nothing found')],
        ['4 deals closed in October 2026'],
        'back to the owners, reasons to record'),
    '/territories/TER-2601/coverage': ('TER-2601',
        [('ACC-1641, Calder Bridge Garages', 'covered'),
         ('ACC-1642, Calder Mill Apartments', 'covered')],
        ['90 days since, exactly 90, which is covered'],
        'for the sales director, every account is covered'),
    '/territories/TER-2602/coverage': ('TER-2602',
        [('ACC-1643, Fennick Downs Golf Club', 'no owner'),
         ('ACC-1644, Fennick Village Surgery', 'covered')],
        ['No owner; last activity ACT-1703'],
        'for the sales director, accounts to assign or contact'),
    '/territories/TER-2603/coverage': ('TER-2603',
        [('ACC-1645, Holloway Ferry Terminal', 'no activity'),
         ('ACC-1646, Holloway Lifeboat Station', 'no activity'),
         ('ACC-1647, Holloway Fish Market', 'covered')],
        ['91 days since, more than 90', 'no activity held'],
        'for the sales director, accounts to assign or contact'),
    '/territories/TER-2604/coverage': ('TER-2604',
        [('ACC-1648, Marrow Moor Quarries', 'control point'),
         ('ACC-1649, Marrow Moor Primary School', 'covered')],
        ['On 18 Nov 2026 Brannoc Teague (EMP-3243) assigned the account to themselves, from Elestren Moyle (EMP-3244)'],
        'for the sales director, a control point first'),
    '/territories/TER-2605/coverage': ('TER-2605',
        [('ACC-1650, Sennen Plain Caravan Parks', 'rules silent'),
         ('ACC-1651, Sennen Plain Fire Station', 'covered')],
        ['Wendover Trade Partners (PRT-2104)', 'The rules hold nothing on the coverage'],
        'for the sales director, the rules do not cover it'),
    '/reference-requests/RRQ-2701/check': ('RRQ-2701',
        [('Reference', 'given'),
         ('Consent', 'met'),
         ('Recent use', 'within'),
         ('Consent recorded by', 'met')],
        ['not counted, 31 Aug 2026, more than 90 days before'],
        'for the sales operations manager, the reference may be asked'),
    '/reference-requests/RRQ-2702/check': ('RRQ-2702',
        [('Reference', 'given'),
         ('Consent', 'not met'),
         ('Recent use', 'within'),
         ('Consent recorded by', 'met')],
        ['ending on 20 Nov 2026', "it ended before the request's date"],
        'back to the requester, consent is not held for this use'),
    '/reference-requests/RRQ-2703/check': ('RRQ-2703',
        [('Reference', 'given'),
         ('Consent', 'met'),
         ('Recent use', 'overused'),
         ('Consent recorded by', 'met')],
        ['a reference call on 1 Sep 2026, exactly 90 days before, which counts', 'overused'],
        'for the sales operations manager, the reference is overused'),
    '/reference-requests/RRQ-2704/check': ('RRQ-2704',
        [('Reference', 'given'),
         ('Consent', 'met'),
         ('Recent use', 'within'),
         ('Consent recorded by', 'control point')],
        ['recorded by Brannoc Teague (EMP-3243), who now asks for the reference'],
        'for the sales operations manager, a control point first'),
    '/reference-requests/RRQ-2705/check': ('RRQ-2705',
        [('Reference', 'given'),
         ('Consent', 'rules silent'),
         ('Recent use', 'within'),
         ('Consent recorded by', 'met')],
        ['it names no kind of use', 'The rules hold nothing on what it covers.'],
        'for the sales operations manager, the rules do not cover it'),
}

# read path, status, the system's sentence
HELD = [
    ('/accounts/ACC-1699/plan', 404, 'No account with id ACC-1699. The sales system holds no account with that id. Nothing else was looked up and nothing was saved.'),
    ('/quotes/QUO-1849/discount-approval', 404, 'No quote with id QUO-1849. The sales system holds no quote with that id. Nothing else was looked up and nothing was saved.'),
    ('/quotes/QUO-1805/discount-approval', 409, 'QUO-1805 has two discounts that differ on the approval: the quote record: 9.8%, the deal desk manager, Cressida Holm (EMP-3356); QD-1805: 17.2%, the sales director, Saskia Brandreth (EMP-3039). The quote check gives both in full, and the quote is settled there first. Nothing was read or saved.'),
    ('/quotes/QUO-1806/discount-approval', 409, 'QUO-1806 has two discounts that differ on the approval: counting the line at no charge: 10.1%, the sales director, Saskia Brandreth (EMP-3039); leaving it out: 0.0%, no approval. The quote check gives both in full, and the quote is settled there first. Nothing was read or saved.'),
    ('/quotes/QUO-1814/discount-approval', 409, 'QUO-1814 has two discounts that differ on the approval: the quote record: 18.0%, the sales director, Saskia Brandreth (EMP-3039); QD-1814: 22.0%, the managing director, Clemence Ardley (EMP-3032). The quote check gives both in full, and the quote is settled there first. Nothing was read or saved.'),
    ('/commission-statements/CMS-2599/check', 404, 'No commission statement with id CMS-2599. The sales system holds no commission statement with that id. Nothing else was looked up and nothing was saved.'),
    ('/win-loss/WLR-2026-12/review', 409, 'A review is prepared for a month that has ended; December 2026 has not. Nothing was read or saved.'),
    ('/territories/TER-2699/coverage', 404, 'No territory with id TER-2699. The sales system holds no territory with that id. Nothing else was looked up and nothing was saved.'),
    ('/reference-requests/RRQ-2799/check', 404, 'No reference request with id RRQ-2799. The sales system holds no reference request with that id. Nothing else was looked up and nothing was saved.'),
]

# read path, drafts path, the name of a row's first field
SAVES = [
    ('/accounts/ACC-1601/plan', '/accounts/ACC-1601/plans', 'section'),
    ('/quotes/QUO-1841/discount-approval', '/quotes/QUO-1841/discount-approval-checks', 'check'),
    ('/commission-statements/CMS-2501/check', '/commission-statements/CMS-2501/checks', 'line_or_check'),
    ('/win-loss/WLR-2026-01/review', '/win-loss/WLR-2026-01/reviews', 'group_or_check'),
    ('/territories/TER-2601/coverage', '/territories/TER-2601/coverage-checks', 'account'),
    ('/reference-requests/RRQ-2701/check', '/reference-requests/RRQ-2701/checks', 'check'),
]


@pytest.mark.parametrize("path", list(CASES))
def test_every_case_gives_the_rows_figures_and_proposal_of_scenarios(client, path):
    ident, rows, words, proposal = CASES[path]
    got = get(client, path)
    added = got["added_by_the_company"]
    assert got["id"] == ident
    assert [(m["item"], m["standing"]) for m in added["rule_measures"]] == rows
    text = " ".join(m["item"] + " " + m["sentence"] for m in added["rule_measures"])
    for w in words:
        assert w in text, w
    assert added["proposal_the_rules_give"] == proposal
    assert added["standings_sentence"] and all(m["rule"] and m["sentence"] for m in added["rule_measures"])
    silent = [m for m in added["rule_measures"] if m["standing"] == "rules silent"]
    assert (added["rules_silent_sentence"] == "The rules cover this case.") is (not silent)


@pytest.mark.parametrize("path,status,detail", HELD)
def test_a_case_not_held_answers_with_the_systems_sentence_and_saves_nothing(client, path, status, detail):
    assert get(client, path, status)["detail"] == detail


def test_a_review_is_for_a_month_that_has_ended_and_reads_last_month_and_the_month_alone(client):
    assert get(client, "/win-loss/WLR-last-month/review")["id"] == "WLR-2026-10"
    assert get(client, "/win-loss/2026-01/review")["id"] == "WLR-2026-01"
    assert get(client, "/win-loss/WLR-2026-11/review", 409)["detail"].startswith("A review is prepared for a month that has ended")
    assert get(client, "/win-loss/WLR-2026-13/review", 404)


@pytest.mark.parametrize("read_path,drafts_path,name", SAVES)
def test_a_draft_is_saved_with_its_version_and_changes_nothing_else(client, store, read_path, drafts_path, name):
    got = get(client, read_path)
    before = copy.deepcopy({k: v for k, v in store.data.items() if k.startswith("sl_") and k != "sl_win_loss_reviews"})
    body = {"rows": [{name: m["item"], "what_the_records_show": m["sentence"], "rule": m["rule"], "mark": m["standing"]}
                     for m in got["added_by_the_company"]["rule_measures"]],
            "proposal": got["added_by_the_company"]["proposal_the_rules_give"], "summary": "A summary.", "drafted_by": "a test"}
    for version in (1, 2):
        r = client.post(P + drafts_path, headers=H, json=body)
        assert r.status_code == 200 and r.json()["applied"] is True and r.json()["draft"]["version"] == version
    items = get(client, drafts_path)["items"]
    assert [i["version"] for i in items] == [1, 2] and items[-1]["proposal"] == body["proposal"]
    assert get(client, read_path)["added_by_the_company"] == got["added_by_the_company"], "a draft changes no finding"
    after = {k: v for k, v in store.data.items() if k.startswith("sl_") and k != "sl_win_loss_reviews"}
    changed = [k for k in before if before[k] != after[k]]
    assert len(changed) <= 1, "only the record the drafts are kept on changes: %s" % changed


@pytest.mark.parametrize("read_path,drafts_path,name", SAVES)
def test_a_save_with_a_mark_or_a_proposal_that_is_not_one_of_the_words_is_refused(client, read_path, drafts_path, name):
    got = get(client, read_path)
    row = {name: "x", "what_the_records_show": "y", "rule": "z", "mark": got["added_by_the_company"]["rule_measures"][0]["standing"]}
    for body in ({"rows": [dict(row, mark="fine")], "proposal": got["added_by_the_company"]["proposal_the_rules_give"]},
                 {"rows": [row], "proposal": "for the sales director, all good"},
                 {"rows": [], "proposal": got["added_by_the_company"]["proposal_the_rules_give"]}):
        assert client.post(P + drafts_path, headers=H, json=body).status_code == 422
    assert get(client, drafts_path)["items"] == []


def test_the_rules_of_the_group_are_read_with_the_sales_rules(client):
    r = client.get(P + "/rules", headers=H)
    assert r.status_code == 200, r.text
    text = r.text
    for prefix, last in (("AN", 9), ("DQ", 7), ("CMN", 8), ("WL", 8), ("TC", 8), ("RU", 8)):
        for n in range(1, last + 1):
            assert '"%s-%d"' % (prefix, n) in text, "%s-%d" % (prefix, n)


def test_the_group_adds_its_records_beside_the_earlier_groups_without_changing_them():
    from datetime import date
    today = date(2026, 11, 30)
    whole = seed_sales.build_sales(today)
    mine = seed_sales_accounts.build_accounts(today)
    for name, records in mine.items():
        for ident, record in records.items():
            assert whole[name][ident] == record, ident
    earlier = {name: {i: r for i, r in records.items() if i not in mine.get(name, {})} for name, records in whole.items()}
    assert sum(len(r) for r in earlier.values()) and all(i not in earlier.get(n, {}) for n, rs in mine.items() for i in rs)
    assert seed_sales.build_sales(today) == whole, "the seed is the same on every build"


def test_the_discount_check_and_the_quote_check_of_one_quote_name_the_same_approver(client, store):
    measured = 0
    for qid in store.data["sl_quotes"]:
        levels = {f["approver_id"] for f in get(client, f"/quotes/{qid}/check")["added_by_the_company"]["figures_by_way"].values()}
        r = client.get(P + f"/quotes/{qid}/discount-approval", headers=H)
        assert r.status_code == (409 if len(levels) > 1 else 200), qid
        if r.status_code == 200:
            measured += 1
            assert {r.json()["added_by_the_company"]["approver_required"]} == levels, qid
    assert measured > 10


def test_the_independence_row_names_an_owner_only_where_the_quote_has_an_opportunity(client, store):
    def row(qid):
        return get(client, f"/quotes/{qid}/discount-approval")["added_by_the_company"]["rule_measures"][2]
    assert row("QUO-1803")["sentence"] == ("The approver named is not the preparer Rollo Fenwick (EMP-3353); the quote belongs "
                                           "to no opportunity.")
    for qid, q in store.data["sl_quotes"].items():
        if client.get(P + f"/quotes/{qid}/discount-approval", headers=H).status_code == 200:
            assert "None" not in row(qid)["sentence"], qid
    store.data["sl_quotes"]["QUO-1803"]["approver_id"] = None
    assert (row("QUO-1803")["standing"], row("QUO-1803")["sentence"]) == \
        ("does not apply", "The quote names no approver, so no approver is measured.")


@pytest.mark.parametrize("day", ["2026-12-07", "2026-12-10", "2027-02-14", "2027-08-31", "2028-02-29", "2028-12-31"])
def test_a_statement_and_a_past_month_keep_their_case_on_every_company_date(day):
    """The statements and the closed deals move by whole months, so a review is read by the month as far before the company's
    month as its written month is before November 2026."""
    paths = [p for p in CASES if "/commission-statements/" in p or "/win-loss/WLR-2026-0" in p]
    assert len(paths) == 9
    ahead = (int(day[:4]) - 2026) * 12 + int(day[5:7]) - 11

    def moved(m):
        n = int(m[1]) * 12 + int(m[2]) - 1 + ahead
        return f"WLR-{n // 12}-{n % 12 + 1:02d}"

    def undated(text):
        return re.sub(r"(\d{1,2} )?[A-Z][a-z]+ \d{4}|CPN-\d{4}", "then", text)
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as later:
        for path in paths:
            _, rows, words, proposal = CASES[path]
            body = get(later, re.sub(r"WLR-(\d{4})-(\d{2})", moved, path))
            added = body["added_by_the_company"]
            if "/commission-statements/" in path:
                assert body["plan"]["id"] == f"CPN-{body['plan']['year']}", path
            assert [(m["item"], m["standing"]) for m in added["rule_measures"]] == rows, path
            text = " ".join(m["item"] + " " + m["sentence"] for m in added["rule_measures"])
            assert all(undated(w) in undated(text) for w in words) and added["proposal_the_rules_give"] == proposal, path


@pytest.mark.parametrize("month", ["0000-01", "0000-12", "9999-12", "2026-00", "2026-13", "\u0662\u0660\u0662\u0666-10"])
def test_a_month_that_is_no_month_of_the_calendar_is_refused(client, month):
    assert get(client, f"/win-loss/{month}/review", 404)["detail"].startswith(f"No month {month}.")
