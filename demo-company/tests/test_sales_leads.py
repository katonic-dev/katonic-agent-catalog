"""Sales, group 1: the leads and accounts desk (sales/spec/01-leads-and-accounts.md). Every right answer of SCENARIOS.md:
the rows in order with their marks, the figures each turns on, the proposal, the saves, the set replies and the arrivals."""
import re
from pathlib import Path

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


QL = ["Kind of enquiry", "Country", "Company size", "Industry", "Consent", "Email domain", "Competitor list", "Existing records", "Score"]
CASES = {
    "/leads/LD-1401/check": (["met", "met", "met", "met", "met", "met", "nothing found", "nothing found", "sales-ready"],
                             ["20 employees, met, exactly 20, which is met", "80 points", "exactly 80, which is sales-ready"],
                             "for the sales development lead, ready for an account executive"),
    "/leads/LD-1402/check": (["met", "met", "met", "met", "not met", "met", "nothing found", "found", "sales-ready"],
                             ["No consent to be contacted is recorded on the trade show list TS-26-114", "ACC-1205", "ACC-1214",
                              "Dorian Halsey (EMP-3351)", "Perpetua Venn (EMP-3352)", "31 Mar 2027"],
                             "back to marketing, a requirement not met"),
    "/leads/LD-1403/check": (["met", "met", "met", "not met", "met", "met", "control point", "nothing found", "sales-ready"],
                             ["brackley-valves.example is on the competitor list", "names the records only"],
                             "for the sales development lead, a control point first"),
    "/leads/LD-1404/check": (["met", "met", "disagree", "met", "met", "met", "nothing found", "nothing found", "disagree"],
                             ["by CRX-5521 12 employees, not met", "by the form 80 points, sales-ready", "by CRX-5521 60 points, nurture",
                              "15 Feb 2027"], "for the sales development lead, the records disagree"),
    "/leads/LD-1405/check": (["rules silent", "met", "met", "not met", "met", "met", "nothing found", "nothing found", "nurture"],
                             ["request to resell", "hold nothing on this"], "for the sales development lead, the rules do not cover it"),
    "/leads/LD-1406/check": (["met", "met", "met", "met", "met", "met", "nothing found", "nothing found", "nurture"],
                             ["60 points", "to nurture"], "for the sales development lead, to nurture"),
    "/leads/LD-1411/routing": (["met", "met", "met", "nothing found", "met", "proposed"],
                               ["Dorian Halsey (EMP-3351) holds 24 open leads, room, the lead makes 25, exactly the limit of 25, which is within",
                                "Mila Overend (EMP-3041) holds 25 open leads, no room"], "for the sales operations manager, route to the owner proposed"),
    "/leads/LD-1412/routing": (["met", "met", "met", "nothing found", "no room", "nothing found"],
                               ["500 employees: key accounts, exactly 500, which is key accounts", "Jonah Kilbride (EMP-3040) holds 25"],
                               "for the sales operations manager, no owner has room"),
    "/leads/LD-1413/routing": (["met", "met", "met", "nothing found", "met", "control point"],
                               ["Rollo Fenwick (EMP-3353) qualified the lead on 28 Nov 2026 at 16:00", "names the records only"],
                               "for the sales operations manager, a control point first"),
    "/leads/LD-1414/routing": (["met", "met", "disagree", "nothing found", "met", "disagree"],
                               ["By the form Tallowby, north; by CRX-5540 Marlow Reach, south",
                                "By the form Dorian Halsey (EMP-3351); by CRX-5540 Rollo Fenwick (EMP-3353)"],
                               "for the sales operations manager, the records disagree"),
    "/leads/LD-1415/routing": (["rules silent", "met", "met", "nothing found", "met", "proposed"], ["services only"],
                               "for the sales operations manager, the rules do not cover it"),
    "/accounts/ACC-1201/check": ([("Candidate ACC-1211", "duplicate"), ("Survivor", "met"), ("Records to move", "met")],
                                 ["ACC-1211, created 26 Oct 2025, the older record, survives", "From ACC-1201: 2 contacts, 0 opportunities and 1 activity"],
                                 "for the sales operations manager, merge as proposed"),
    "/accounts/ACC-1202/check": ([("Candidates", "nothing found"), ("Survivor", "does not apply"), ("Records to move", "does not apply")],
                                 ["No other account shares"], "for the sales operations manager, no duplicate found"),
    "/accounts/ACC-1203/check": ([("Candidate ACC-1212", "possible duplicate"), ("Survivor", "does not apply"),
                                  ("Records to move", "does not apply")], ["the name only"],
                                 "for the sales operations manager, possible duplicates to look at"),
    "/accounts/ACC-1204/check": ([("Candidate ACC-1213", "duplicate"), ("Two owners, ACC-1213", "control point"), ("Survivor", "met"),
                                  ("Records to move", "met")],
                                 ["OPP-1531 open on ACC-1204, owner Dorian Halsey (EMP-3351)", "OPP-1532 open on ACC-1213, owner Jonah Kilbride (EMP-3040)"],
                                 "for the sales operations manager, a control point first"),
    "/accounts/ACC-1205/check": ([("Candidate ACC-1214", "disagree"), ("Survivor", "does not apply"), ("Records to move", "does not apply")],
                                 ["ACC-1205 gives MR-448812, ACC-1214 gives MR-448821"], "for the sales operations manager, the records disagree"),
    "/accounts/ACC-1206/check": ([("Candidate ACC-1215", "rules silent"), ("Survivor", "does not apply"), ("Records to move", "does not apply")],
                                 ["recorded as the parent of ACC-1206"], "for the sales operations manager, the rules do not cover it"),
    "/deal-registrations/DR-2201/check": (["met"] * 6, ["USD 250,000.00, within, exactly the limit"], "for the partner manager, ready to approve"),
    "/deal-registrations/DR-2202/check": (["met", "met", "met", "not met", "met", "met"],
                                          ["OPP-1531 is open", "DR-2211 by PRT-2101 was approved on 21 Oct 2026 and is in force to 19 Jan 2027"],
                                          "back to the partner, a requirement not met"),
    "/deal-registrations/DR-2203/check": (["met", "met", "met", "met", "met", "control point"],
                                          ["Barnaby Coote (EMP-3355), the partner manager who decides it"], "for the partner manager, a control point first"),
    "/deal-registrations/DR-2204/check": (["met", "disagree", "met", "met", "met", "met"],
                                          ["by the registration form USD 46,000.00, within", "by the partner portal USD 64,000.00, USD 14,000.00 over"],
                                          "for the partner manager, the records disagree"),
    "/deal-registrations/DR-2205/check": (["met", "met", "met", "met", "rules silent", "met"], ["PRD-1707 is a service"],
                                          "for the partner manager, the rules do not cover it"),
}
ROUTE = ["Kind of lead", "Segment", "Territory", "Existing account", "Capacity", "Owner proposed"]
PD = ["Partner agreement", "Tier limit", "Existing customer", "Account in play", "Products", "Entered by"]


@pytest.mark.parametrize("path", list(CASES))
def test_every_case_gives_the_rows_figures_and_proposal_of_scenarios(client, path):
    marks, words, proposal = CASES[path]
    rows, text, got = rows_of(client, path)
    if isinstance(marks[0], tuple):
        assert rows == marks
    else:
        names = QL if "/check" in path and "/leads/" in path else (ROUTE if "routing" in path else PD)
        assert rows == list(zip(names, marks))
    for w in words:
        assert w in text, w
    assert got == proposal


@pytest.mark.parametrize("path,ident", [("/leads/LD-1499/check", "LD-1499"), ("/leads/LD-1499/routing", "LD-1499"),
                                        ("/accounts/ACC-1299/check", "ACC-1299"), ("/deal-registrations/DR-2299/check", "DR-2299")])
def test_a_record_not_held_answers_404_with_its_id(client, path, ident):
    assert ident in get(client, path, 404)["detail"]


def test_a_lead_not_sales_ready_is_not_routed(client):
    r = client.get(P + "/leads/LD-1401/routing", headers=H)
    assert r.status_code == 409 and "Only a sales-ready lead is routed" in r.json()["detail"]


def test_a_save_is_a_draft_kept_with_its_version_and_the_read_counts_it(client):
    path = "/leads/LD-1401"
    a = get(client, path + "/check")
    body = {"rows": [{"check": m["item"], "what_the_records_show": m["sentence"], "rule": m["rule"], "mark": m["standing"]}
                     for m in a["added_by_the_company"]["rule_measures"]],
            "proposal": "Proposal: For the sales development lead, ready for an account executive.", "summary": "s"}
    r = client.post(P + path + "/checks", headers=H, json=body)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1
    assert get(client, path + "/check")["drafts_on_file"] == {"inbound_lead_checks": 1}
    assert get(client, path + "/checks")["items"][0]["proposal"] == "for the sales development lead, ready for an account executive"
    bad = client.post(P + path + "/checks", headers=H, json={**body, "proposal": "approve it"})
    assert bad.status_code == 422 and len(get(client, path + "/checks")["items"]) == 1


def test_the_lists_find_by_any_word_and_say_when_nothing_matches(client):
    assert {x["id"] for x in get(client, "/leads?state=sales-ready")["items"]} >= {"LD-1411", "LD-1415"}
    assert len(get(client, "/leads?owner_id=EMP-3351&state=with owner")["items"]) == 24
    assert "holds no account" in get(client, "/accounts?words=zeppelin")["sentence"]
    assert [x["id"] for x in get(client, "/deal-registrations?partner_id=PRT-2104")["items"]] == ["DR-2202", "DR-2203"]
    assert len(get(client, "/rules?prefix=QL")["items"]) == 9


@pytest.mark.parametrize("kind,first,second", [("inbound-lead", "for the sales development lead, ready for an account executive",
                                                "for the sales development lead, to nurture"),
                                               ("lead-qualified", "for the sales operations manager, route to the owner proposed",
                                                "for the sales operations manager, no owner has room"),
                                               ("account-created", "for the sales operations manager, no duplicate found",
                                                "for the sales operations manager, merge as proposed"),
                                               ("deal-registration", "for the partner manager, ready to approve",
                                                "back to the partner, a requirement not met")])
def test_the_arrivals_add_one_record_each_from_two_templates(client, store, kind, first, second):
    paths = {"inbound-lead": "/leads/%s/check", "lead-qualified": "/leads/%s/routing", "account-created": "/accounts/%s/check",
             "deal-registration": "/deal-registrations/%s/check"}
    got = []
    for _ in range(2):
        out = events.simulate(store, kind)
        assert out["item_id"] in out["message"]
        got.append(get(client, paths[kind] % out["item_id"])["added_by_the_company"]["proposal_the_rules_give"])
    assert got == [first, second]
    for case in ("/leads/LD-1411/routing", "/accounts/ACC-1201/check"):
        assert rows_of(client, case)[2] == CASES[case][2], "an arrival changes no case"


def test_the_scenarios_page_names_every_operation_of_the_sales_system(client):
    page = (Path(__file__).resolve().parent.parent / "scenarios" / "sales-leads.md").read_text(encoding="utf-8")
    ops = {o["operationId"] for i in client.get("/sales/openapi.json").json()["paths"].values() for o in i.values()}
    line = next(x for x in page.splitlines() if x.startswith("Operations ("))
    assert set(re.findall(r"`(\w+)`", line)) == ops and line.startswith(f"Operations ({len(ops)}):")
