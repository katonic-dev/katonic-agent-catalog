"""The saves of every agent and the records of the systems, held to what the pages say of them. This file is written by
hand; the generator does not write it."""
import json
import re
from datetime import date, datetime
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_risk_compliance.app import create_app
from company_risk_compliance.seed import build_all
from conftest import H, SYSTEMS, TODAY, make_env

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


SENT = {**H, "Content-Type": "application/json"}  # for a body the test writes out itself
HALVES = ("x\ud800", "\udfff", "\ude00\ud83d", "a \udbff b")


def saves_of(client, system):
    """Every operation of a system that saves a draft, by name, from its OpenAPI document."""
    paths = client.get("/%s/openapi.json" % system, headers=H).json()
    return paths, {op["operationId"]: op for item in paths["paths"].values() for op in item.values()
                   if isinstance(op, dict) and op.get("x-effect") == "draft"}


def test_every_operation_that_saves_a_draft_is_the_save_of_an_agent(client):
    named = [name for system in SYSTEMS for name in saves_of(client, system)[1]]
    assert sorted(named) == sorted(s["save_op"] for s in SPECS.values()) and len(named) == 35


def text_fields(client, spec):
    """Every field of the body of a save that takes a text, as (the field, whether it is a field of a row)."""
    doc, saves = saves_of(client, spec["system"])
    forms = doc["components"]["schemas"]
    body = forms[saves[spec["save_op"]]["requestBody"]["content"]["application/json"]["schema"]["$ref"].split("/")[-1]]
    row = forms[body["properties"]["rows"]["items"]["$ref"].split("/")[-1]]
    found = [(name, held is row) for held in (body, row) for name, form in held["properties"].items() if name != "rows"]
    assert all(form["type"] == "string" for held in (body, row) for name, form in held["properties"].items()
               if name != "rows")
    assert sorted(name for name, _ in found) == ["drafted_by", "item", "mark", "proposal", "source", "summary",
                                                 "what_the_records_show"]
    return found


def review_of(client, spec):
    """The review of the first case of a spec, with the picks the spec gives where a model answers it."""
    case = spec["cases"][0]
    asked = {"answer": json.dumps({"picks": case["picks"]})} if "picks" in case else {}
    got = client.get("/%s%s" % (spec["system"], spec["read_path"] % case["id"]), params=asked, headers=H)
    assert got.status_code == 200, got.text
    return got.json()


def with_text(spec, name, in_row, text):
    body = {**body_of(spec), "summary": "a summary"}
    (body["rows"][1] if in_row else body)[name] = text
    return body


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_refuses_half_of_a_character_pair_in_every_text(client, agent):
    spec = SPECS[agent]
    path = drafts_path(spec)
    assert client.post(path, json=body_of(spec), headers=H).status_code == 200
    before, record = client.get(path, headers=H).json(), review_of(client, spec)
    quiet = TestClient(client.app, raise_server_exceptions=False)
    for name, in_row in text_fields(client, spec):
        for half in HALVES:
            got = quiet.post(path, content=json.dumps(with_text(spec, name, in_row, half)), headers=SENT)
            assert got.status_code == 422, (name, ascii(half), got.text)
            said = got.json()["detail"]
            assert ("body.rows.1.%s: " if in_row else "body.%s: ") % name in said, said
            assert "half of a character pair" in said and said.endswith("Nothing was saved."), said
            after = quiet.get(path, headers=H)
            assert after.status_code == 200 and after.json() == before, (name, ascii(half))
    assert review_of(client, spec) == record


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_over_mcp_refuses_half_of_a_character_pair_in_every_text(client, agent):
    spec = SPECS[agent]
    quiet = TestClient(client.app, raise_server_exceptions=False)
    for name, in_row in text_fields(client, spec):
        call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": spec["save_op"], "arguments": {
            spec["id_field"]: spec["cases"][0]["id"], **with_text(spec, name, in_row, HALVES[0])}}}
        got = quiet.post("/%s/mcp" % spec["system"], content=json.dumps(call), headers=SENT)
        assert got.status_code == 200, (name, got.text)
        said = got.json()["result"]
        assert said["isError"] and said["content"][0]["text"].startswith("HTTP 422"), (name, said)
        assert "half of a character pair" in said["content"][0]["text"]
        assert said["content"][0]["text"].endswith("Nothing was saved.")
    assert client.get(drafts_path(spec), headers=H).json()["count"] == 0


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_keeps_every_text_that_can_be_written(client, agent):
    spec = SPECS[agent]
    path = drafts_path(spec)
    for text in ("\U0001f600", "a \U0001d11e b \U0010ffff", "\ufffd \ud7ff\ue000\uffff",
                 "caf\u00e9 \u6f22\u5b57 " * 5000):
        body = {**body_of(spec), "summary": text, "drafted_by": text}
        body["rows"][1].update(item=text, what_the_records_show=text, source=text)
        for escaped in (True, False):  # the character as a full pair of escapes, and as itself
            got = client.post(path, content=json.dumps(body, ensure_ascii=escaped).encode("utf-8"), headers=SENT)
            assert got.status_code == 200, (ascii(text[:20]), got.text[:300])
            draft = client.get(path, headers=H).json()["items"][-1]
            assert {k: draft[k] for k in body} == body


def test_a_state_file_that_holds_half_of_a_character_pair_is_read(tmp_path):
    env = make_env(DATA_DIR=str(tmp_path))
    first = TestClient(create_app(env))
    for spec in SPECS.values():
        body = {**with_text(spec, "source", True, "x HALF"), "summary": "HALF y", "drafted_by": "z HALF"}
        assert first.post(drafts_path(spec), json=body, headers=H).status_code == 200
    held, = tmp_path.glob("*.json")
    held.write_text(held.read_text(encoding="utf-8").replace("HALF", "\\ud800"), encoding="utf-8")
    client = TestClient(create_app(env), raise_server_exceptions=False)
    for agent, spec in SPECS.items():
        got = client.get(drafts_path(spec), headers=H)
        assert got.status_code == 200, (agent, got.text)
        draft, = got.json()["items"]
        texts = (draft["rows"][1]["source"], draft["summary"], draft["drafted_by"])
        assert texts == ("x \ufffd", "\ufffd y", "z \ufffd")
        assert review_of(client, spec)["drafts_on_file"]
        assert client.post(drafts_path(spec), json=body_of(spec), headers=H).json()["draft"]["version"] == 2
        assert [d["version"] for d in client.get(drafts_path(spec), headers=H).json()["items"]] == [1, 2]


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
        answered = {r["id"]: data["au_findings"][r["finding_id"]]["response"] for r in data["au_closure_requests"].values()}
        # RXFC-9507 asks to close a finding with no response on file, which RX-AU-51 refuses
        assert {i for i, response in answered.items() if not response} <= {"RXFC-9507"}
        for request in data["au_closure_requests"].values():
            response = answered[request["id"]]
            assert not response or response["given_on"] <= request["agreed_on"], request["id"]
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
    source = {a: data["rk_risks"][actions[a]["raised_from"]]["title"] for a in ("RXRA-1", "RXRA-2", "RXRA-3", "RXRA-4",
                                                                                       "RXRA-5", "RXRA-6")}
    assert source == {"RXRA-1": "Payment to a fraudulent supplier bank account", "RXRA-5": "Loss of the finance system",
                      "RXRA-2": "A misstatement in the monthly accounts", "RXRA-3": "A misstatement in the monthly accounts",
                      "RXRA-4": "Access kept by a leaver", "RXRA-6": "Injury at the presses"}


def test_no_plan_is_asked_for_a_finding_whose_action_is_agreed():
    for day in DAYS:
        data = build_all(day)
        agreed = {r["finding_id"] for r in data["au_closure_requests"].values()}
        agreed |= {f["id"] for f in data["au_findings"].values() if f["response"]}
        taken = {data["au_findings"][f]["title"] for f in agreed}
        for request in data["ct_plan_requests"].values():
            assert request["raised_as"] not in agreed and request["title"] not in taken, (day, request["id"])


def words_of(text):
    """The words of a text that carry its meaning, each cut to its first five letters, so that key, keyed and keying, and
    record and recorded, count as one word."""
    text = re.sub(r"'s?\b", "", text.lower()).replace("keying", "key").replace("keyed", "key").replace("keys", "key")
    small = set("a an the of to on in is are be been by for from and or not no with at it its that this was were will had "
                "has have did do they their them who which each any".split())
    return {w[:5].rstrip("s") for w in re.findall(r"[a-z0-9]+", text) if w not in small}


def alike(one, other):
    """The share of the shorter text's words that the other text holds too. A text of under three words is like none."""
    a, b = words_of(one), words_of(other)
    return len(a & b) / min(len(a), len(b)) if min(len(a), len(b)) >= 3 else 0


SAME = 0.8


def agreed_matters(data):
    """Each finding whose action is agreed or evidenced: the texts that say what it is of, and the steps agreed for it."""
    out = {}
    for finding in data["au_findings"].values():
        closing = [r for r in data["au_closure_requests"].values() if r["finding_id"] == finding["id"]]
        if finding["response"] or closing:
            steps = [p["words"] for r in closing for p in r["parts"]]
            steps += finding["response"]["text"].removeprefix("Agreed. ").split(", ") if finding["response"] else []
            out[finding["id"]] = [finding["title"], *(p["text"] for p in finding["passages"])], steps
    return out


def same_matter(texts, others):
    return [(a, b) for a in texts for b in others if alike(a, b) >= SAME]


def test_no_plan_is_asked_for_a_matter_whose_action_is_agreed_under_another_id():
    for day in DAYS:
        data = build_all(day)
        matters = agreed_matters(data)
        assert len(matters) >= 4
        # the measure sees one matter under two ids: the tracker issue RXJ-2 is the matter of the finding RXF-7101
        assert same_matter([data["ct_issues"]["RXJ-2"]["title"]], matters["RXF-7101"][0])
        for request in data["ct_plan_requests"].values():
            issue = data["ct_issues"].get(request["raised_as"])
            texts = [request["title"], *(n["text"] for n in request["notes"])] + ([issue["title"]] if issue else [])
            for ident, (held, steps) in matters.items():
                assert not same_matter(texts, held + steps), (day, request["id"], ident)
            for action in data["ct_remediation_actions"].values():
                assert not same_matter(texts, [action["title"]]), (day, request["id"], action["id"])


def test_a_past_plan_that_held_is_of_no_matter_the_records_raise_again():
    for day in DAYS:
        data = build_all(day)
        for plan in data["ct_past_plans"].values():
            if plan["outcome"] != "stayed closed":
                continue
            for ident, (held, _) in agreed_matters(data).items():
                assert not same_matter([plan["finding"]], held), (day, plan["id"], ident)
            for closing in data["au_closure_requests"].values():  # the plan is not the agreed action, part for part
                assert not all(same_matter([plan["action"]], [p["words"]]) for p in closing["parts"]), (
                    day, plan["id"], closing["id"])
            for raised in [*data["ct_plan_requests"].values(), *data["ct_issues"].values()]:
                assert alike(plan["finding"], raised["title"]) < 0.6, (day, plan["id"], raised["id"])


def test_no_step_a_plan_case_proposes_is_agreed_for_a_finding():
    proposed = {c["id"]: pick["quote"] for c in SPECS["issue-remediation-plan-draft"]["cases"] for pick in c["picks"]
                if pick["item"] == "action" and pick["quote"]}
    assert len(proposed) >= 4
    for day in DAYS:
        for ident, (_, steps) in agreed_matters(build_all(day)).items():
            for case, step in proposed.items():
                assert not same_matter([step], steps), (day, case, ident)


def test_no_open_action_is_shown_as_done_by_a_closure_request():
    for day in DAYS:
        data = build_all(day)
        done = {}
        for request in data["au_closure_requests"].values():
            for part in request["parts"]:
                if any(part["label"] in e["parts"] and e["dated"] >= request["agreed_on"] for e in request["evidence"]):
                    done[part["words"].lower()] = request["id"]
        assert len(done) >= 6
        closing = {r["finding_id"] for r in data["au_closure_requests"].values()}
        for action in data["ct_remediation_actions"].values():
            if action["status"] == "open":
                assert action["title"].lower() not in done, (day, action["id"], done.get(action["title"].lower()))
                assert action["raised_from"] not in closing, (day, action["id"])


def test_an_action_raised_from_a_test_comes_from_one_that_found_something():
    for day in DAYS:
        data = build_all(day)
        for action in data["ct_remediation_actions"].values():
            result = data["ct_test_results"].get(action["raised_from"])
            assert result is None or result["result"].startswith("exceptions found"), (day, action["id"])


def test_no_prior_workpaper_is_later_than_the_last_audit_of_its_area():
    data = build_all(TODAY_D)
    last = {a["area_id"]: a["completed_on"] for a in data["au_prior_audits"].values()}
    for paper in data["au_prior_workpapers"].values():
        assert paper["audited_on"] <= last[paper["area_id"]], paper["id"]
