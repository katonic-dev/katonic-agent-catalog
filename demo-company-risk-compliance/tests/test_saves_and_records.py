"""The saves of every agent and the records of the systems, held to what the pages say of them. This file is written by
hand; the generator does not write it."""
from datetime import date, datetime
from pathlib import Path

import pytest
import yaml

from company_risk_compliance.seed import build_all
from conftest import H, TODAY

SPECS = {s["id"]: s for s in (yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(
    (Path(__file__).resolve().parents[1] / "tools" / "specs").glob("*.yaml")))}
BLANKS = (" ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "\u2800")
TODAY_D = date.fromisoformat(TODAY)
DAYS = [TODAY_D, date(2026, 12, 31), date(2027, 1, 1), date(2027, 5, 15), date(2028, 2, 29), date(2028, 5, 1)]


def drafts_path(spec):
    return "/%s%s" % (spec["system"], spec["drafts_path"] % spec["cases"][0]["id"])


def body_of(spec):
    row = {"what_the_records_show": "what the records show", "source": "-", "mark": spec["marks"][0]}
    return {"rows": [{"item": "ZZ-1 one", **row}, {"item": "ZZ-2 two", **row}], "proposal": spec["otherwise"],
            "drafted_by": "a tester"}


def read(client, path):
    got = client.get(path, headers=H)
    assert got.status_code == 200, got.text
    return got.json()


# ------------------------------------------------------------ the saves

@pytest.mark.parametrize("agent", SPECS)
def test_a_save_refuses_a_blank_author_item_text_or_source(client, agent):
    spec = SPECS[agent]
    path = drafts_path(spec)
    for blank in BLANKS:
        for field in ("drafted_by", "item", "what_the_records_show", "source"):
            body = body_of(spec)
            (body if field == "drafted_by" else body["rows"][1])[field] = blank
            got = client.post(path, json=body, headers=H)
            assert got.status_code == 422, (field, blank, got.text)
            assert field + ": " in got.json()["detail"] and "is blank" in got.json()["detail"]
            assert got.json()["detail"].endswith("Nothing was saved.")
    for field in ("item", "what_the_records_show", "source"):
        body = body_of(spec)
        body["rows"][1][field] = ""
        assert client.post(path, json=body, headers=H).status_code == 422, field
    assert read(client, path)["count"] == 0
    assert client.post(path, json=body_of(spec), headers=H).json()["draft"]["drafted_by"] == "a tester"


def test_a_save_with_no_author_or_no_source_is_stored_as_agent_and_a_hyphen(client):
    spec = SPECS["audit-sample-selection-proposal"]
    left_out = {k: v for k, v in body_of(spec).items() if k != "drafted_by"}
    del left_out["rows"][0]["source"]
    for body in (left_out, {**left_out, "drafted_by": ""}):
        draft = client.post(drafts_path(spec), json=body, headers=H).json()["draft"]
        assert draft["drafted_by"] == "agent" and draft["rows"][0]["source"] == "-"


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_refuses_two_rows_on_the_same_item(client, agent):
    spec = SPECS[agent]
    path = drafts_path(spec)
    for item in ("ZZ-1 one", "zz-1: said another way", "ZZ-1"):
        body = body_of(spec)
        body["rows"][1]["item"] = item
        got = client.post(path, json=body, headers=H)
        assert got.status_code == 422, (item, got.text)
        assert 'more than one row for "%s"' % item in got.json()["detail"]
        assert got.json()["detail"].endswith("Nothing was saved.")
    assert read(client, path)["count"] == 0


def test_items_with_no_id_are_the_same_only_when_their_whole_text_is(client):
    spec = SPECS["audit-sample-selection-proposal"]
    body = body_of(spec)
    body["rows"][0]["item"], body["rows"][1]["item"] = "small payments", "small suppliers"
    assert client.post(drafts_path(spec), json=body, headers=H).status_code == 200
    body["rows"][1]["item"] = "Small  payments."
    assert client.post(drafts_path(spec), json=body, headers=H).status_code == 422


# ------------------------------------------------------------ the records

def test_the_search_says_one_page_or_more_as_a_reader_does(client):
    def said(words):
        got = client.get("/compliance/compliance-policies/search", params={"q": words}, headers=H).json()
        return got["count"], got["sentence"]

    assert said("facilitation") == (1, "1 page matches.")
    count, sentence = said("gift")
    assert count > 1 and sentence == "%d pages match." % count
    assert said("zeppelin") == (0, "No compliance policy page matches those words.")


@pytest.mark.parametrize("day", DAYS)
def test_treasury_is_out_of_cycle_on_every_date(client, store, day):
    object.__setattr__(store.settings, "company_today", day)
    store.reset()
    for plan in ("RXIP-9701", "RXIP-9702", "RXIP-9704"):
        rows = read(client, "/audit/plan-drafts/%s/review" % plan)["added_by_the_company"]["measures"]
        assert next(m["standing"] for m in rows if m["item"] == "RXA-7") == "out of cycle", (day, plan)


def test_no_incident_has_lasted_longer_than_the_time_since_it_began():
    for day in DAYS:
        for case in build_all(day)["rk_notification_cases"].values():
            hours = case["facts"].get("duration_hours")
            if hours is None:
                continue
            until = datetime.fromisoformat(case["classified_at"] or day.isoformat() + "T23:59")
            began = datetime.fromisoformat(case["occurred_at"])
            assert (until.replace(tzinfo=None) - began.replace(tzinfo=None)).total_seconds() >= hours * 3600, case["id"]
            assert case["occurred_at"] <= case["aware_at"], case["id"]


def test_the_records_figures_of_a_committee_line_are_the_registers_own():
    data = build_all(TODAY_D)
    held = {i["title"].removesuffix(" in the month").lower(): (i["readings"][-1]["value"], i["threshold"])
            for i in data["rk_indicators"].values()}
    checked = 0
    for paper in data["rk_committee_papers"].values():
        for line in paper["lines"]:
            title = line["text"].split(" read ")[0].lower()
            if line["kind"] == "indicator" and title in held:
                checked += 1
                assert (line["records"]["reading"], line["records"]["threshold"]) == held[title], line["text"]
    assert checked >= 4


def test_an_issue_line_that_names_the_work_of_an_action_gives_its_due_date():
    data = build_all(TODAY_D)
    actions = {a["title"].lower(): a["due_on"] for a in data["ct_remediation_actions"].values()}
    same = {"guard check sheets": 1, "second source for galvanised coil": 1, "racking inspection": 0, "call-back step": 0,
            "leavers' accounts": 0}
    lines = [ln for p in data["rk_committee_papers"].values() for ln in p["lines"] if ln["kind"] == "issue"]
    for words, times in same.items():
        named = [ln for ln in lines if words in ln["text"].lower()]
        assert len(named) == times, words
        for line in named:
            assert line["records"]["due_on"] == next(due for title, due in actions.items() if words in title)


def test_the_repeat_rule_says_what_the_measure_counts(client):
    rule = next(r for r in read(client, "/audit/sampling/rules")["items"] if r["id"] == "RX-SS-5")
    assert "same payee and amount as an earlier item" in rule["words"]
    rows = read(client, "/audit/sampling-requests/RXSS-9605/review")["added_by_the_company"]["measures"]
    assert "1 item breaks it" in rows[1]["sentence"] and "T150 repeats T012" in rows[1]["sentence"]


def test_an_action_is_agreed_no_earlier_than_the_response_to_its_finding():
    for day in DAYS:
        data = build_all(day)
        for request in data["au_closure_requests"].values():
            response = data["au_findings"][request["finding_id"]]["response"]
            assert response and response["given_on"] <= request["agreed_on"], request["id"]
        for action in data["ct_remediation_actions"].values():
            finding = data["au_findings"].get(action["raised_from"])
            if finding:
                assert finding["response"] and finding["response"]["given_on"] <= action["due_on"], action["id"]


def test_a_plan_is_asked_for_an_issue_that_is_open(client):
    issues = {i["id"]: i for i in read(client, "/controls/issues")["items"]}
    closed = {i["title"] for i in issues.values() if i["status"] == "closed"}
    for ident in ["RXIR-950%d" % n for n in range(1, 6)]:
        request = read(client, "/controls/plan-requests/%s/question" % ident)
        assert request["title"] not in closed, ident
        if request["raised_as"] in issues:
            assert issues[request["raised_as"]]["status"] == "open", ident


def test_an_action_comes_from_a_record_of_its_own_matter_opened_before_it_was_due():
    data = build_all(TODAY_D)
    opened = {**{i["id"]: i["opened_on"] for i in data["ct_issues"].values()},
              **{t["id"]: t["tested_on"] for t in data["ct_test_results"].values()},
              **{r["id"]: r["added_on"] for r in data["rk_risks"].values()}}
    actions = data["ct_remediation_actions"]
    for action in actions.values():
        if action["raised_from"] in opened:
            assert opened[action["raised_from"]] < action["due_on"], action["id"]
    source = {a: data["rk_risks"][actions[a]["raised_from"]]["title"] for a in ("RXRA-2", "RXRA-3", "RXRA-4", "RXRA-6")}
    assert source == {"RXRA-2": "A misstatement in the monthly accounts", "RXRA-3": "A misstatement in the monthly accounts",
                      "RXRA-4": "Access kept by a leaver", "RXRA-6": "Injury at the presses"}


def test_one_number_of_people_holds_both_payroll_roles():
    data = build_all(TODAY_D)
    note = data["ct_plan_requests"]["RXIR-9504"]["notes"][0]["text"]
    passage = next(p["text"] for p in data["au_findings"]["RXF-7102"]["passages"] if p["label"] == "W3")
    assert note.startswith("Three people hold both") and passage.startswith("Three people hold both")


def test_no_prior_workpaper_is_later_than_the_last_audit_of_its_area():
    data = build_all(TODAY_D)
    last = {a["area_id"]: a["completed_on"] for a in data["au_prior_audits"].values()}
    for paper in data["au_prior_workpapers"].values():
        assert paper["audited_on"] <= last[paper["area_id"]], paper["id"]
