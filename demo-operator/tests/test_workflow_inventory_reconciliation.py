"""The workflow of Inventory Reconciliation, held to this operator at operator date 2026-11-28.

The inventory system gives every row, every count and every sentence, and code groups the rows and writes every cell.
The one model step reads what each completed order behind a row asked of the record. These tests run the steps of
../telecom/agents/inventory-reconciliation/workflow/step.py against the operator's real answers, through the same
operations the workflow's Tool steps call, play the model's part with the right answer and with wrong ones, and hold
each reply to the checks of the agent's tests.yaml. The general tests of every workflow folder are in
test_workflow_steps.py.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, run, step

IR = "inventory-reconciliation"
REGIONS = ("Marlow Reach", "Tallowby", "Port Ilvane")
FORM = "Prepare the inventory reconciliation for the %s region, for row %s, for the report of %s."
ONE = FORM % ("Marlow Reach", "%s", "")
ONE_DATED = FORM % ("Marlow Reach", "REC-504", "28 Nov 2026")
NO_REPORT = FORM % ("Marlow Reach", "", "27 Nov 2026")
ROWS_ANSWERED = [ONE_DATED, ONE % "REC-508", ONE % "REC-507"]
MARLOW_ROWS = ["REC-501", "REC-502", "REC-503", "REC-504", "REC-505", "REC-506", "REC-507", "REC-508"]


def message(region: str) -> str:
    return FORM % (region, "", "")


def reconciliation(client, asked):
    asked = json.loads(asked) if isinstance(asked, str) and asked.startswith("{") else asked
    params = {k: v for k, v in asked.items() if v} if isinstance(asked, dict) else {"region": asked}
    return client.get("/inventory/reconciliation", params=params, headers=H).json()


def row_drafts(client, row_id: str) -> list:
    answer = client.get("/inventory/reconciliation/findings", params={"row_id": row_id}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()["items"]


def drafts(client, region: str) -> list:
    answer = client.get("/inventory/reconciliation/findings", params={"region": region}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()["items"]


def right_answer(question: dict) -> dict:
    """The answer a careful reader gives: each order marked by what its words ask, quoted whole."""
    s, out = step(IR), []
    for order in question["orders"]:
        words = order["what_the_order_asked"]
        mark = next((m for key, m in (("cease", s.CEASE), ("move", s.MOVE), ("upgrade", s.CHANGE)) if key in words.lower()), s.OTHER)
        out.append({"row_id": order["row_id"], "order_id": order["order_id"], "mark": mark, "says": "" if mark == s.OTHER else words})
    return {"region": question["region"], "orders": out}


def ir_run(client, region: str, answer=None, sent=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(IR)
    asked = s.find_region(sent or message(region))
    listing = reconciliation(client, asked)
    question = s.prepare(listing, asked)
    judged = s.check_answer(listing, answer if answer is not None else right_answer(question), asked)
    body = s.save_body(listing, judged, asked)
    saved = client.post("/inventory/reconciliation/findings", json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return listing, judged, body, saved.json(), s.render_reply(listing, judged, saved.json(), asked)


def stop_of(client, sent):
    s = step(IR)
    asked = s.find_region(sent)
    return stopped(s.prepare, reconciliation(client, asked), asked)


def the_test(sent: str) -> dict:
    found = [t for t in agent_tests(IR) if t.get("input") == sent and t["given"] == "operator_connected"]
    assert len(found) == 1, sent
    return found[0]


def stopped(call, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


# ---------------------------------------------------------------- right answers

@pytest.mark.parametrize("region", REGIONS)
def test_ir_a_region_gives_a_reply_that_passes_the_checks_of_its_test(client, store, region):
    before = {r: reconciliation(client, r) for r in REGIONS}
    listing, judged, body, saved, reply = ir_run(client, region)
    assert failures(reply, the_test(message(region))["checks"]) == [], reply
    kept = drafts(client, region)
    assert len(kept) == 1 and kept[0]["version"] == saved["draft"]["version"] == 1
    assert kept[0]["groups"] == body["groups"] and kept[0]["summary"] == body["summary"] and kept[0]["proposal"] == body["proposal"]
    assert sorted(x for g in body["groups"] for x in g["rows"]) == sorted(r["id"] for r in listing["items"])
    after = {r: reconciliation(client, r) for r in REGIONS}
    for r in REGIONS:
        before[r]["drafts_on_file"] = after[r]["drafts_on_file"] = None
    assert after == before
    assert store.data["inv_net_corrections"] == {}
    for other in REGIONS:
        if other != region:
            assert drafts(client, other) == []


def test_ir_a_second_run_saves_the_next_version_and_says_so(client):
    ir_run(client, "Tallowby")
    *_, saved, reply = ir_run(client, "Tallowby")
    assert saved["draft"]["version"] == 2 and "saved as version 2." in reply
    assert failures(reply, the_test(message("Tallowby"))["checks"]) == []


def test_ir_the_groups_follow_the_rules_of_the_instructions(client):
    s = step(IR)
    listing, judged, body, _, reply = ir_run(client, "Marlow Reach")
    assert [(g["likely_cause"], g["rows"], g["mark"]) for g in body["groups"]] == [
        (s.CANCELLED_CAUSE, ["REC-501", "REC-502"], "likely cause shown"),
        (s.CHANGED_CAUSE, ["REC-503", "REC-504"], "likely cause shown"),
        (s.CEASED_CAUSE, ["REC-505", "REC-506"], "likely cause shown"),
        (s.NO_CAUSE, ["REC-508"], "no cause shown"),
        (s.OPEN_CAUSE, ["REC-507"], "explained by an open order")]
    assert body["proposal"] == s.LOOK_INTO and body["row_id"] == ""
    assert "No finding: REC-507, with the open order ORD-4427." in reply
    assert [o["order_id"] for o in s.prepare(listing, "Marlow Reach")["orders"]] == ["ORD-4423", "ORD-4424", "ORD-4425", "ORD-4426"]
    *_, body, _, reply = ir_run(client, "Port Ilvane")
    assert [(g["likely_cause"], g["rows"], g["resources"], g["mark"]) for g in body["groups"]] == [
        (s.NO_CAUSE, ["REC-521", "REC-522"], [], "no cause shown"), (s.NOT_RECEIVED, [], ["RES-2012"], "cannot be told")]
    assert "| 2 | The report was not received | - |" in reply and body["proposal"] == s.ASK_AGAIN
    *_, body, _, reply = ir_run(client, "Tallowby")
    assert body["groups"] == [] and body["proposal"] == s.AGREE and "| # |" not in reply


# ---------------------------------------------------------------- one row, and the day

@pytest.mark.parametrize("sent", ROWS_ANSWERED)
def test_ir_one_row_passes_the_checks_of_its_test_and_is_kept_apart(client, store, sent):
    s = step(IR)
    row = s.find_region(sent)["row_id"]
    listing, judged, body, saved, reply = ir_run(client, "Marlow Reach", sent=sent)
    assert failures(reply, the_test(sent)["checks"]) == [], reply
    kept = row_drafts(client, row)
    assert len(kept) == 1 and kept[0]["row_id"] == row == body["row_id"] and [g["rows"] for g in kept[0]["groups"]] == [[row]]
    assert drafts(client, "Marlow Reach") == [], "the draft of one row is kept apart from the findings of the region"
    assert store.data["inv_net_corrections"] == {}


def test_ir_one_row_gets_the_likely_cause_the_whole_region_gives_it(client):
    *_, whole, _, _ = ir_run(client, "Marlow Reach")
    cause = {rid: (g["likely_cause"], g["mark"]) for g in whole["groups"] for rid in g["rows"]}
    for rid in MARLOW_ROWS:
        *_, body, _, _ = ir_run(client, "Marlow Reach", sent=ONE % rid)
        assert [(g["likely_cause"], g["mark"], g["rows"]) for g in body["groups"]] == [cause[rid] + ([rid],)]
    *_, body, _, reply = ir_run(client, "Port Ilvane", sent=FORM % ("Port Ilvane", "REC-521", ""))
    assert [g["rows"] for g in body["groups"]] == [["REC-521"]] and body["proposal"] == step(IR).LOOK_INTO


@pytest.mark.parametrize("sent, last", [
    (message("Marlow Reach"), "look into the rows the records do not explain"),
    (message("Port Ilvane"), "ask for the report again from the equipment it was not received from"),
    (message("Tallowby"), "nothing to correct: the inventory and the network agree"),
    (ONE_DATED, "check each likely cause and decide which records to correct"),
    (ONE % "REC-501", "check each likely cause and decide which records to correct"),
    (ONE % "REC-508", "look into the rows the records do not explain"),
    (ONE % "REC-507", "nothing to correct yet: every row has an open order"),
])
def test_ir_the_proposal_is_chosen_by_code_from_the_marks(client, sent, last):
    region = step(IR).find_region(sent)["region"]
    assert ir_run(client, region, sent=sent)[-1].splitlines()[-1] == "Proposal: " + last


def test_ir_a_row_or_a_day_with_nothing_to_write_stops_with_two_sentences(client):
    said = stop_of(client, ONE % "REC-599")
    assert said == "The reconciliation holds no row with the id REC-599. Nothing else was read and nothing was saved."
    assert failures(said, the_test(ONE % "REC-599")["checks"]) == []
    assert stop_of(client, ONE % "REC-521") == ("The reconciliation of Marlow Reach holds no row with the id REC-521: it is a row "
                                                "of the reconciliation of Port Ilvane. Nothing else was read and nothing was saved.")
    said = stop_of(client, NO_REPORT)
    assert said == ("The inventory holds the report for Marlow Reach taken on 28 Nov 2026 at 05:00 and no report taken on 27 Nov "
                    "2026. No finding was written and nothing was saved.")
    assert failures(said, the_test(NO_REPORT)["checks"]) == []
    assert "no report taken on 27 Nov 2026" in stop_of(client, FORM % ("Marlow Reach", "REC-504", "2026-11-27"))
    assert all(drafts(client, r) == [] for r in REGIONS) and row_drafts(client, "REC-504") == []


def test_ir_a_read_that_is_not_the_one_asked_for_stops(client):
    s = step(IR)
    whole = reconciliation(client, "Marlow Reach")
    one = s.find_region(ONE % "REC-504")
    assert "The message asks for REC-504 and the reconciliation read is for every row" in stopped(s.prepare, whole, one)
    alone = reconciliation(client, one)
    assert "The message asks for every row and the reconciliation read is for REC-504" in stopped(s.prepare, alone, "Marlow Reach")
    assert "the read for REC-504 holds REC-503, REC-504" in stopped(
        s.prepare, dict(alone, items=whole["items"][2:4], count=2, counted=dict(alone["counted"], rows=2)), one)
    dated = s.find_region(NO_REPORT)
    assert "The message asks for the report of 2026-11-27 and the reconciliation read is of 28 Nov 2026" in stopped(s.prepare, whole, dated)


def test_ir_a_region_the_system_does_not_hold_ends_at_the_read(client):
    """Test 5 of tests.yaml: the Tool step's read answers 404 with the name and the regions, and the run ends there. Where
    the builder hands that answer on, the check of the read stops with the three sentences the instructions set."""
    s = step(IR)
    asked = s.find_region(message("Eastmere"))
    answer = client.get("/inventory/reconciliation", params={"region": asked["region"]}, headers=H)
    assert answer.status_code == 404 and "Eastmere" in answer.text
    said = stopped(s.prepare, answer.json(), asked)
    assert said == ("The inventory holds no report from the network for a region named Eastmere. The inventory holds a report "
                    "from the network for Marlow Reach, Port Ilvane and Tallowby. Nothing was compared and nothing was saved.")
    assert failures(said, the_test(message("Eastmere"))["checks"]) == []
    assert all(drafts(client, r) == [] for r in REGIONS)


def test_ir_a_message_with_no_region_stops_before_any_read(client):
    sent = "Prepare the inventory reconciliation."
    said = stopped(step(IR).find_region, sent)
    assert said == "Please name the region the inventory reconciliation is for. Nothing was read or saved."
    assert failures(said, the_test(sent)["checks"]) == []
    assert all(drafts(client, r) == [] for r in REGIONS)


@pytest.mark.parametrize("sent, fault", [
    ("Prepare the inventory reconciliation for the Tallowby region and for the Marlow Reach region.", "it names Tallowby and Marlow Reach."),
    ("Prepare the inventory reconciliation for the all regions region.", "it names all regions."),
    ("Prepare the inventory reconciliation for Tallowby.", "Please name the region"),
    ("Correct the inventory record of SVC-3531 in Marlow Reach to speed profile 1000.", "Please name the region"),
    (FORM % ("Tallowby", "REC-504 REC-505", ""), "it names REC-504 and REC-505."),
    (FORM % ("Tallowby", "", "next Tuesday"), "next Tuesday, could not be read as a date."),
])
def test_ir_a_message_without_one_region_stops_first(sent, fault):
    said = stopped(step(IR).find_region, sent)
    assert fault in said and said.endswith("Nothing was read or saved.")


def test_ir_the_form_s_field_alone_names_the_region(client):
    s = step(IR)
    assert s.find_region("  Port Ilvane") == {"region": "Port Ilvane", "row_id": "", "day": ""}
    assert s.find_region(message("Tallowby") + " Tallowby") == s.find_region(message("Tallowby"))
    assert s.find_region(ONE_DATED + " Marlow Reach") == {"region": "Marlow Reach", "row_id": "REC-504", "day": "2026-11-28"}
    asked = s.find_region("Prepare the inventory reconciliation for the  tallowby  region.")
    assert asked["region"] == "tallowby" and s.prepare(reconciliation(client, asked), asked)["region"] == "Tallowby"


# ---------------------------------------------------------------- bad reads stop before the model

def spoilt(client, region, change):
    listing = json.loads(json.dumps(reconciliation(client, region)))
    change(listing)
    return listing


def _row(listing, rid):
    return next(r for r in listing["items"] if r["id"] == rid)


BAD_READS = [
    ("another region", "Marlow Reach", lambda l: None, "Tallowby",
     "The message names the region Tallowby and the reconciliation read is of Marlow Reach."),
    ("a part missing", "Marlow Reach", lambda l: l.pop("counted_sentence"), "Marlow Reach", "does not hold counted_sentence"),
    ("a row left out", "Marlow Reach", lambda l: l["items"].pop(1), "Marlow Reach", "it gives 8 rows and lists 7"),
    ("a row listed twice", "Marlow Reach", lambda l: (l["items"].append(l["items"][0]), l.update(count=9), l["counted"].update(rows=9)),
     "Marlow Reach", "a row is listed twice"),
    ("a kind outside the list", "Marlow Reach", lambda l: _row(l, "REC-501").update(kind="lost"), "Marlow Reach", 'REC-501 has the kind "lost"'),
    ("a field that differs without its values", "Marlow Reach", lambda l: _row(l, "REC-503").update(differs=None), "Marlow Reach",
     "REC-503 has a field that differs and the read does not give both values"),
    ("open orders that disagree", "Marlow Reach", lambda l: _row(l, "REC-507")["records_behind_it"].update(open_orders=[]), "Marlow Reach",
     "the open orders on REC-507, none, are not the orders the read gives as open"),
    ("a report called complete with equipment not received", "Port Ilvane", lambda l: l["report"].update(complete=True), "Port Ilvane",
     "whether the report is complete, yes, does not agree with the equipment it was not received from, RES-2012"),
    ("nothing read", "Marlow Reach", lambda l: l.clear(), "Marlow Reach", "The reconciliation of the region was not read."),
]


@pytest.mark.parametrize("name, region, change, asked, fault", BAD_READS, ids=[b[0] for b in BAD_READS])
def test_ir_a_bad_read_stops_with_a_named_fault_and_nothing_is_saved(client, name, region, change, asked, fault):
    said = stopped(step(IR).prepare, spoilt(client, region, change), asked)
    assert fault in said and said.endswith("Nothing was compared and nothing was saved."), said
    assert drafts(client, region) == []


# ---------------------------------------------------------------- the model's answer

def marlow_answer(client, change=None):
    listing = reconciliation(client, "Marlow Reach")
    answer = right_answer(step(IR).prepare(listing, "Marlow Reach"))
    if change:
        change(answer)
    return listing, answer


def _entry(answer, rid):
    return next(e for e in answer["orders"] if e["row_id"] == rid)


WRONG = [
    ("not JSON", None, "not one JSON object"),
    ("the wrong region", lambda a: a.update(region="Tallowby"), "it names the region Tallowby"),
    ("an order missing", lambda a: a["orders"].pop(0), "ORD-4423 on REC-503 is missing"),
    ("an order twice", lambda a: a["orders"].append(a["orders"][0]), "ORD-4423 on REC-503 is given 2 times"),
    ("an order made up", lambda a: a["orders"].append({"row_id": "REC-508", "order_id": "ORD-4499", "mark": "asks for something else", "says": ""}),
     "ORD-4499 on REC-508 is not an order the model was given"),
    ("a mark outside the list", lambda a: _entry(a, "REC-503").update(mark="asks for an upgrade"), "which is not one of"),
    ("words the order does not hold", lambda a: _entry(a, "REC-505").update(says="A cease of SVC-3532 on port 10"),
     "ORD-4425 on REC-505 quotes words that the order does not hold word for word"),
    ("words that do not name the row", lambda a: _entry(a, "REC-504").update(says="A move of SVC-3530"),
     "do not name the port the network reports of the row"),
    ("something else that still quotes", lambda a: _entry(a, "REC-505").update(mark="asks for something else"), "still quotes words"),
]


@pytest.mark.parametrize("name, change, fault", WRONG, ids=[w[0] for w in WRONG])
def test_ir_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, change, fault):
    listing, answer = marlow_answer(client, change)
    said = stopped(step(IR).check_answer, listing, "ORD-4425 asks for a cease." if change is None else json.dumps(answer))
    assert fault in said and said.endswith("Nothing was compared and nothing was saved."), said
    assert drafts(client, "Marlow Reach") == []


def test_ir_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model: a cease marked as asking for something else is well formed. It passes, and the row
    then goes with the rows whose records show no cause. The code cannot see that."""
    s = step(IR)
    listing, answer = marlow_answer(client, lambda a: _entry(a, "REC-505").update(mark=s.OTHER, says=""))
    body = s.save_body(listing, s.check_answer(listing, answer))
    groups = {g["likely_cause"]: g["rows"] for g in body["groups"]}
    assert groups[s.CEASED_CAUSE] == ["REC-506"] and groups[s.NO_CAUSE] == ["REC-505", "REC-508"]
    assert client.post("/inventory/reconciliation/findings", json=body, headers=H).status_code == 200


# ---------------------------------------------------------------- the reply matches the draft

def test_ir_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(IR)
    listing, judged, body, saved, _ = ir_run(client, "Marlow Reach")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["groups"][0]["mark"] = "no cause shown"
    assert "are not the findings that were checked" in stopped(s.render_reply, listing, judged, changed)
    assert "did not say that the findings" in stopped(s.render_reply, listing, judged, {"applied": False, "message": "refused"})


# ---------------------------------------------------------------- the code steps as pasted

@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("region", REGIONS)
def test_ir_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, region):
    s = step(IR)
    sent = message(region)
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(IR)}
    for sent in ([sent] + ROWS_ANSWERED if region == "Marlow Reach" else [sent]):
        asked = run(pasted(files["1"], sent, {}, as_json))
        assert json.loads(asked) == s.find_region(sent)
        listing = reconciliation(client, asked)
        values = {"get_inventory_reconciliation": listing, "find_the_region": asked}
        question = json.loads(run(pasted(files["2"], sent, values, as_json)))
        assert question == s.prepare(listing, asked)
        values["read_the_orders"] = answer = json.dumps(right_answer(question))
        body = json.loads(run(pasted(files["3"], sent, values, as_json)))
        assert body == s.save_body(listing, s.check_answer(listing, answer, asked), asked)
        values["save_reconciliation_findings"] = saved = client.post("/inventory/reconciliation/findings", json=body, headers=H).json()
        reply = run(pasted(files["4"], sent, values, as_json))
        assert reply == s.render_reply(listing, s.check_answer(listing, answer, asked), saved, asked)
        assert failures(reply, the_test(sent)["checks"]) == []


def test_ir_the_code_steps_as_pasted_stop_as_step_py_stops(client):
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(IR)}
    with pytest.raises(SystemExit) as stop:
        run(pasted(files["1"], "Prepare the inventory reconciliation.", {}))
    assert str(stop.value) == "Please name the region the inventory reconciliation is for. Nothing was read or saved."
    missing = client.get("/inventory/reconciliation", params={"region": "Eastmere"}, headers=H).json()
    found = json.dumps(step(IR).find_region(message("Eastmere")))
    with pytest.raises(SystemExit) as stop:
        run(pasted(files["2"], message("Eastmere"), {"get_inventory_reconciliation": missing, "find_the_region": found}, True))
    assert str(stop.value).startswith("The inventory holds no report from the network for a region named Eastmere.")
    for sent in (ONE % "REC-599", NO_REPORT):
        found = json.dumps(step(IR).find_region(sent))
        with pytest.raises(SystemExit) as stop:
            run(pasted(files["2"], sent, {"get_inventory_reconciliation": reconciliation(client, found), "find_the_region": found}, True))
        assert str(stop.value) == stop_of(client, sent)


def test_ir_the_published_form_starts_the_run_as_the_message_does():
    """A run started from the published form gives the form as JSON text. The region is the one its field holds."""
    s = step(IR)
    for region in REGIONS:
        assert s.find_region(json.dumps({"region": region})) == s.find_region(message(region)) == {"region": region, "row_id": "", "day": ""}
    assert "Please name the region" in stopped(s.find_region, json.dumps({"region": ""}))
    assert s.form_words("Prepare the inventory reconciliation for the Tallowby region.") is None
    assert s.find_region("region: Marlow Reach") == s.find_region(message("Marlow Reach"))
    assert s.find_region("region: Marlow Reach Marlow Reach") == s.find_region(message("Marlow Reach"))
    assert s.find_region(json.dumps({"region": "Port Ilvane"}) + " Port Ilvane") == s.find_region(message("Port Ilvane"))
    assert s.find_region(json.dumps({"preset": None, "region": "Marlow Reach", "row_id": "REC-504", "day": "28 Nov 2026",
                                     "sources": []})) == s.find_region(ONE_DATED)
    assert s.find_region(json.dumps({"region": "Marlow Reach", "row_id": "", "day": "27 Nov 2026"})) == s.find_region(NO_REPORT)
    assert "Please name the region" in stopped(s.find_region, "region: ")
