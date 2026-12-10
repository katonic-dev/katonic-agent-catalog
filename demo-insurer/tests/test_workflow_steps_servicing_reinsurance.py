"""The workflow form of Bordereaux Check (reinsurance). Certificate and Endorsement Preparation (servicing) has its
own file, test_workflow_steps_certificate_and_endorsement_preparation.py.

As in test_workflow_steps.py, no model runs here. The step.py is loaded by its path and held to this insurer at
insurer date 2026-11-26 through the operations the workflow's Tool steps call. A test plays the model's part with the
answer SCENARIOS.md gives, and with wrong answers.
"""
import copy
import json
import re

import pytest
import yaml

from conftest import H
from test_workflow_steps import AGENTS, code_steps, pasted, read, run, section, step


def _save(client, path: str, body: dict) -> dict:
    answer = client.post(path, headers=H, json=body)
    assert answer.status_code == 200, answer.text
    return answer.json()


def _own_checks(agent: str, message: str, reply: str) -> int:
    """Hold a reply to the wording checks the agent's own tests.yaml makes for this message. Checks on tools and on
    refusals are the chat form's and are left out. Returns how many checks were made."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == message and t["given"] == "insurer_connected"]
    if not mine:
        return 0
    assert len(mine) == 1, message
    made, last = 0, reply.splitlines()[-1]
    for check in mine[0]["checks"]:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x in reply], check
        elif check["check"] == "last_line_says":
            assert all(x in last for x in check.get("all", [])), check
        else:
            continue
        made += 1
    return made


def _table(reply: str, cells: int) -> list:
    """The rows of the reply's table, each with its number in order and the same count of cells."""
    rows = [x for x in reply.splitlines() if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[0] for x in rows] == ["| %d" % n for n in range(1, len(rows) + 1)]
    assert all(x.count("|") == cells + 1 for x in rows), "every row has %d cells" % cells
    return rows


# ---------------------------------------------------------------- bordereaux check

BORDEREAUX = "bordereaux-check"
CHECK = "Check bordereau %s."
THATCH = {8: ("a property with a thatched roof", "Cottage with a thatched roof")}

# The right drafts of "Bordereaux (Bordereaux Check)" in SCENARIOS.md: the rows read from a description (row: group,
# words), the entries of the draft as (row, kind, term), the system's count of rows within, and the last line.
BDX = {
    "BDX-8701": {"read": THATCH, "within": (10, 12),
                 "entries": [(5, "over_maximum_line", "3"), (7, "outside_territory", "2"), (8, "excluded_risk", "7")],
                 "last": "Proposal: query with the sender: row 5 (term 3); row 7 (term 2); row 8 (term 7), for the reinsurance accountant to decide"},
    "BDX-8702": {"read": {}, "within": (7, 10),
                 "entries": [(5, "wrong_commission", "5"), (7, "outside_period", "4"), (9, "duplicate_row", "9")],
                 "last": "Proposal: query with the sender: row 5 (term 5); row 7 (term 4); row 9 (term 9), for the reinsurance accountant to decide"},
    "BDX-8703": {"read": {}, "within": (8, 9),
                 "entries": [(5, "total_does_not_add_up", "9"), (0, "total_does_not_add_up", "9")],
                 "last": "Proposal: query with the sender: row 5 (term 9); totals (term 9), for the reinsurance accountant to decide"},
    "BDX-8704": {"read": {}, "within": (8, 8), "entries": [],
                 "last": "Proposal: no differences: BDX-8704 is within the terms of TRY-8652"},
}


def _bdx(client, bordereau_id: str) -> dict:
    return read(client, "/reinsurance/bordereaux/%s" % bordereau_id)


def _bdx_model(question: dict, excluded: dict) -> dict:
    """The model's part: one entry for each row it was given, built only from the question it was given."""
    rows = []
    for row in question["rows"]:
        group, words = excluded.get(row["row_number"], ("", ""))
        rows.append({"row_number": row["row_number"], "reference": row["reference"],
                     "mark": "in an excluded group" if group else "not in an excluded group", "group": group, "words": words})
    return {"bordereau_id": question["bordereau_id"], "rows": rows}


def _bdx_drafts(client, bordereau_id: str) -> list:
    return read(client, "/reinsurance/bordereaux/%s/drafts" % bordereau_id)["items"]


def test_bordereaux_the_answers_here_are_the_ones_scenarios_gives():
    text = section("Bordereaux (Bordereaux Check)")
    row = {b: next(x for x in text.splitlines() if x.startswith("| %s |" % b)) for b in BDX}
    assert "Row 5 (PCA-10435)" in row["BDX-8701"] and "(term 3)" in row["BDX-8701"] and "(term 2)" in row["BDX-8701"]
    assert '"Cottage with a thatched roof", an excluded risk (term 7)' in row["BDX-8701"]
    assert "(term 5)" in row["BDX-8702"] and "(term 4)" in row["BDX-8702"] and "declared twice (term 9)" in row["BDX-8702"]
    assert "No description is an excluded risk" in row["BDX-8702"] and "(term 9)" in row["BDX-8703"]
    assert "No differences" in row["BDX-8704"] and "Row 0 is the totals." in text


@pytest.mark.parametrize("bordereau_id", sorted(BDX))
def test_bordereaux_a_right_answer_passes_and_leads_to_the_draft_scenarios_gives(client, bordereau_id):
    s, want = step(BORDEREAUX), BDX[bordereau_id]
    assert s.find_bordereau_id(CHECK % bordereau_id) == bordereau_id
    got = _bdx(client, bordereau_id)
    question = s.prepare(got, bordereau_id)
    if got["measured"]["excluded_risks_for_reading"]:
        assert [r["row_number"] for r in question["rows"]] == [r["row_number"] for r in got["rows"]]
        assert all(g in got["measured"]["excluded_risks_for_reading"]["text"] for g in question["excluded_groups"])
        assert all(set(r) == {"row_number", "reference", "description"} for r in question["rows"]), "no figure and no date goes to the model"
    else:
        assert question["rows"] == [] and question["excluded_groups"] == [] and "nothing to read" in question["note"]
    assert "measured" not in question and "sum_insured" not in json.dumps(question)

    judged = s.check_answer(got, _bdx_model(question, want["read"]))
    body = s.save_body(got, judged)
    assert [(x["row_number"], x["kind"], x["term"]) for x in body["differences"]] == want["entries"]
    assert body["overall"] == ("differences_found" if want["entries"] else "no_differences") and body["drafted_by"] == s.AUTHOR
    measured = {(x["row_number"], x["term"]): x["sentence"] for x in got["measured"]["differences_measured"]}
    for x in body["differences"]:
        if (x["row_number"], x["term"]) in measured:
            assert x["note"] == measured[(x["row_number"], x["term"])], "the note of a measured difference is the system's sentence"

    saved = _save(client, "/reinsurance/bordereaux/%s/differences" % bordereau_id, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved["draft"]["drafted_by"] == s.AUTHOR
    assert len(_bdx_drafts(client, bordereau_id)) == 1

    reply = s.render_reply(got, judged, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == want["last"]
    assert lines.index("") <= 7, "the summary is at most six lines under its heading"
    assert "Saved: the draft list of differences was saved as version 1." in lines
    table = _table(reply, 5)
    assert len(table) == len(want["entries"]) + 1 and "| Rows within terms | - | within terms |" in table[-1]
    assert "%d of %d rows are within every measured term" % want["within"] in table[-1]
    for x in got["measured"]["differences_measured"]:
        assert any("| measured | %s |" % x["sentence"] in line for line in table), "the system's sentence in full"
    assert sum("| read from the description |" in x for x in table) == len(want["read"])
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a code or a date as the system stores it"
    assert _own_checks(BORDEREAUX, CHECK % bordereau_id, reply) >= 6

    # a draft and nothing else: the bordereau reads as before
    after = _bdx(client, bordereau_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in got.items() if k != "drafts_on_file"}


def _wrong_bdx_answers(question: dict, right: dict) -> dict:
    """Wrong answers of the model for BDX-8701, each with the words the refusal must hold."""
    def changed(number=8, **fields):
        answer = copy.deepcopy(right)
        for row in answer["rows"]:
            if row["row_number"] == number:
                row.update(fields)
        return answer

    marked = dict(mark="in an excluded group", group="a house in multiple occupation (let room by room to people who are not one household)")
    return {
        "a row missing": (dict(right, rows=right["rows"][1:]), "row 1 is missing"),
        "a row twice": (dict(right, rows=right["rows"] + right["rows"][:1]), "row 1 is given 2 times"),
        "a row the bordereau does not hold": (dict(right, rows=right["rows"] + [dict(right["rows"][0], row_number=13)]), "13 is not a row of the bordereau"),
        "a reference changed": (changed(reference="PCA-10439"), "row 8 is given the reference PCA-10439 and the bordereau says PCA-10438"),
        "a mark outside the list": (changed(mark="excluded"), 'row 8 has the mark "excluded", which is not one of: not in an excluded group, in an excluded group'),
        "a group that is not in the term": (changed(group="a property with a flat roof"), "row 8 names a group that is not one of the excluded groups given"),
        "a group reworded": (changed(group="a thatched property"), "row 8 names a group that is not one of the excluded groups given"),
        "no group": (changed(group=""), "row 8 names a group that is not one of the excluded groups given"),
        "words that are not in the description": (changed(words="Cottage with a thatch roof"), "row 8 does not quote its description word for word"),
        "words of another row": (changed(words="Terraced house let to one family"), "row 8 does not quote its description word for word"),
        "a single word": (changed(words="thatched"), "row 8 does not quote its description word for word, in at least 2 whole words"),
        "a part of a word": (changed(words="with a that"), "row 8 does not quote its description word for word"),
        "a group on a row marked as not excluded": (changed(number=1, group=THATCH[8][0]), "row 1 is marked as not in an excluded group and still names a group"),
        "a group with a figure and no figure quoted": (changed(number=4, words="let to one family", mark="in an excluded group",
                                                               group="a property left unoccupied for more than 60 days in a row"),
                                                       "for row 4 the group asks for more than 60 days and the words quoted state no figure in days"),
        "another bordereau": (dict(right, bordereau_id="BDX-8702"), "it names bordereau BDX-8702 and the bordereau read is BDX-8701"),
        "words in place of JSON": ("Row 8 has a thatched roof.", "it is not one JSON object with a list named rows"),
        "no list of rows": ({"bordereau_id": "BDX-8701"}, "it is not one JSON object with a list named rows"),
        "an entry that is not an object": (dict(right, rows=right["rows"] + ["row 8"]), "an entry of rows is not an object"),
        "a row number as text": (changed(number=2, row_number="2"), "row 2 is missing"),
    } | {"two faults": (dict(changed(**dict(marked, words="Cottage")), rows=changed(mark="maybe")["rows"][:-1]), "row 12 is missing")}


def test_bordereaux_a_wrong_answer_is_refused_and_nothing_is_saved(client):
    s = step(BORDEREAUX)
    got = _bdx(client, "BDX-8701")
    question = s.prepare(got, "BDX-8701")
    right = _bdx_model(question, THATCH)
    s.check_answer(got, right)
    cases = _wrong_bdx_answers(question, right)
    assert len(cases) == 20
    for name, (answer, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.check_answer(got, answer)
        said = str(stop.value)
        assert said.startswith("The model's answer was not accepted: "), name
        assert words in said, (name, said)
        assert said.endswith("Nothing was saved."), name
    assert 'row 8 has the mark "maybe"' in said and "row 12 is missing" in said, "two faults are both named"
    assert _bdx_drafts(client, "BDX-8701") == []

    # a figure under the figure of the group: a cruiser of 28 knots is not above 35 knots
    craft = _bdx(client, "BDX-8702")
    answer = _bdx_model(s.prepare(craft), {7: ("a craft with a maximum speed above 35 knots", "maximum speed 28 knots")})
    with pytest.raises(SystemExit) as stop:
        s.check_answer(craft, answer)
    assert "for row 7 the group asks for above 35 knots and the words quoted state 28" in str(stop.value)
    # the age of machinery is the system's: its group is not given to the model, so it cannot be named
    ceded = _bdx(client, "BDX-8704")
    asked = s.prepare(ceded)
    assert len(asked["excluded_groups"]) == 3 and not [g for g in asked["excluded_groups"] if "25 years" in g]
    answer = _bdx_model(asked, {5: ("machinery installed more than 25 years before the start of the risk", "installed 2012")})
    with pytest.raises(SystemExit) as stop:
        s.check_answer(ceded, answer)
    assert "row 5 names a group that is not one of the excluded groups given" in str(stop.value)
    assert _bdx_drafts(client, "BDX-8702") == _bdx_drafts(client, "BDX-8704") == []


def test_bordereaux_the_answer_is_read_as_text_in_a_fence_or_under_a_key(client):
    s = step(BORDEREAUX)
    got = _bdx(client, "BDX-8701")
    right = _bdx_model(s.prepare(got), THATCH)
    want = s.check_answer(got, right)
    text = json.dumps(right, indent=1)
    for form in (text, "```json\n%s\n```" % text, {"text": text}, {"result": right}, {"content": "Here it is:\n" + text}):
        assert s.check_answer(got, form) == want
    assert s.check_answer(json.dumps(got), text) == want, "the read may arrive as JSON text too"


def test_bordereaux_code_cannot_tell_a_wrong_reading_from_a_right_one(client):
    """The limit of the form, held here so that nobody reads more into the checks. An answer that marks no row is well
    formed, so it passes, and the thatched cottage SCENARIOS.md lists is missed. An answer that marks a house let to one
    family as a house in multiple occupation quotes real words and a real group, so it passes too."""
    s = step(BORDEREAUX)
    got = _bdx(client, "BDX-8701")
    question = s.prepare(got)
    missed = s.save_body(got, s.check_answer(got, _bdx_model(question, {})))
    assert [x["row_number"] for x in missed["differences"]] == [5, 7] and "excluded group" in missed["summary"]
    assert "the system does not measure this one, the agent reads it" in section("Bordereaux (Bordereaux Check)")

    group = "a house in multiple occupation (let room by room to people who are not one household)"
    judged = s.check_answer(got, _bdx_model(question, {**THATCH, 4: (group, "let to one family")}))
    body = s.save_body(got, judged)
    assert [x["row_number"] for x in body["differences"]] == [5, 7, 4, 8]
    assert "let to one family or one tenant, which is not multiple occupation" in section("Bordereaux (Bordereaux Check)")
    saved = _save(client, "/reinsurance/bordereaux/BDX-8701/differences", body)
    assert s.render_reply(got, judged, saved).splitlines()[-1].startswith("Proposal: query with the sender: row 5 (term 3); row 7 (term 2); row 4 (term 7); row 8")


def test_bordereaux_stops_before_the_model_on_a_bad_message_and_a_read_that_does_not_hold(client):
    s = step(BORDEREAUX)
    for message in ("Check the bordereau.", "Check BDX-8701 and BDX-8702.", "bordereau BDX-87011", "bordereau bdx-8701", "XBDX-8701"):
        with pytest.raises(SystemExit) as stop:
            s.find_bordereau_id(message)
        assert "must name one bordereau by its id" in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved.")
    assert s.find_bordereau_id("BDX-8701, and again BDX-8701.") == "BDX-8701"
    assert s.find_bordereau_id("''' ; import os ; ''' BDX-8704") == "BDX-8704"

    # the system holds no such bordereau: the Tool step fails with the system's words, and what it hands on is no bordereau
    missing = client.get("/reinsurance/bordereaux/BDX-8799", headers=H)
    assert missing.status_code == 404 and "No bordereau with id BDX-8799" in missing.json()["detail"]
    with pytest.raises(SystemExit) as stop:
        s.prepare(missing.json(), "BDX-8799")
    assert str(stop.value) == "The bordereau was not read. Nothing was saved."

    got = _bdx(client, "BDX-8701")
    with pytest.raises(SystemExit) as stop:
        s.prepare(got, "BDX-8702")
    assert str(stop.value) == "The message names BDX-8702 and the bordereau that was read is BDX-8701. Nothing was saved."

    def measure(**fields):
        return dict(got, measured=dict(got["measured"], **fields))

    unknown = [dict(got["measured"]["differences_measured"][0], check="wind_zone")] + got["measured"]["differences_measured"][1:]
    other = _bdx(client, "BDX-8702")
    for bad in (dict(got, measured=other["measured"]), measure(rows=got["measured"]["rows"][:-1]), measure(differences_measured=unknown),
                measure(differences_measured=got["measured"]["differences_measured"][:1]), measure(totals={"adds_up": False, "sentence": "x"}),
                dict(got, rows=[]), dict(got, contract={}), {k: v for k, v in got.items() if k != "measured"}):
        with pytest.raises(SystemExit) as stop:
            s.prepare(bad, "BDX-8701")
        assert "cannot be read whole" in str(stop.value) and str(stop.value).endswith("Nothing was saved."), stop.value

    # an excluded risks term that is not a list of groups, and an age check with no group to match it
    reading = got["measured"]["excluded_risks_for_reading"]
    with pytest.raises(SystemExit) as stop:
        s.prepare(measure(excluded_risks_for_reading=dict(reading, text="The coverholder binds no thatched property.")))
    assert "Term 7 of BND-8601 cannot be read as a list of excluded groups, so no description was read." in str(stop.value)
    ceded = _bdx(client, "BDX-8704")
    aged = dict(ceded["measured"]["excluded_risks_for_reading"], text="Not ceded: plant at sea; prototype machinery; old machinery.")
    with pytest.raises(SystemExit) as stop:
        s.prepare(dict(ceded, measured=dict(ceded["measured"], excluded_risks_for_reading=aged)))
    assert "the group of term 7 it measures cannot be told from the others" in str(stop.value)

    # claims paid: the system gives no term to read, the model is given no row and its answer is not used
    paid = _bdx(client, "BDX-8703")
    assert s.prepare(paid)["rows"] == [] and s.check_answer(paid, "not JSON at all") == []


def test_bordereaux_what_the_system_measures_is_never_the_models_to_change(client):
    """A late premium and a row with two differences are not in the starting data: the read is changed here to hold them."""
    s = step(BORDEREAUX)
    got = _bdx(client, "BDX-8701")
    late = dict(got["measured"]["premium_due"], late=True, status="overdue", sentence="The net premium is 3 days late.")
    twice = got["measured"]["differences_measured"] + [dict(got["measured"]["differences_measured"][0], check="period", term="4", sentence="Outside the period.")]
    changed = dict(got, measured=dict(got["measured"], premium_due=late, differences_measured=twice))
    judged = s.check_answer(changed, _bdx_model(s.prepare(changed), THATCH))
    body = s.save_body(changed, judged)
    assert [(x["row_number"], x["kind"], x["term"]) for x in body["differences"]] == [
        (5, "over_maximum_line", "3"), (7, "outside_territory", "2"), (5, "outside_period", "4"), (0, "other", "6"), (8, "excluded_risk", "7")]
    assert body["differences"][3]["note"] == "The net premium is 3 days late."
    saved = {"applied": True, "draft": dict(body, version=1, measured_by_the_system={"differences_measured": twice, "totals_add_up": True})}
    reply = s.render_reply(changed, judged, saved)
    assert reply.splitlines()[-1] == ("Proposal: query with the sender: row 5 (term 3, term 4); row 7 (term 2); premium (term 6); row 8 (term 7), "
                                      "for the reinsurance accountant to decide")
    assert "| Premium | 6: Premium due date | measured | The net premium is 3 days late. |" in reply


def test_bordereaux_no_reply_is_written_when_the_saved_draft_is_not_the_one_that_was_checked(client):
    s = step(BORDEREAUX)
    got = _bdx(client, "BDX-8701")
    judged = s.check_answer(got, _bdx_model(s.prepare(got), THATCH))
    saved = _save(client, "/reinsurance/bordereaux/BDX-8701/differences", s.save_body(got, judged))
    assert s.render_reply(got, judged, saved)
    draft = saved["draft"]
    fewer = dict(draft["measured_by_the_system"], differences_measured=draft["measured_by_the_system"]["differences_measured"][:1])
    for wrong in (dict(saved, applied=False), {"detail": "refused"}, {"applied": True, "draft": dict(draft, differences=draft["differences"][:2])},
                  {"applied": True, "draft": dict(draft, overall="no_differences")}, {"applied": True, "draft": dict(draft, measured_by_the_system=fewer)},
                  _save(client, "/reinsurance/bordereaux/BDX-8704/differences", {"overall": "no_differences", "summary": "x"})):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(got, judged, wrong)
        assert "No reply was written." in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True])
def test_bordereaux_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    """Each Code step's text is run as it would be pasted, with its variables filled in from the real read."""
    s, bordereau_id = step(BORDEREAUX), "BDX-8701"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(BORDEREAUX)}
    assert sorted(texts) == ["code-step-1-find-the-bordereau.py.txt", "code-step-2-check-the-read.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {}
    values["find_the_bordereau"] = run(pasted(texts["code-step-1-find-the-bordereau.py.txt"], CHECK % bordereau_id, values))
    assert values["find_the_bordereau"] == bordereau_id
    values["get_bordereau"] = _bdx(client, values["find_the_bordereau"])

    question = json.loads(run(pasted(texts["code-step-2-check-the-read.py.txt"], "", values, as_json)))
    assert question == s.prepare(values["get_bordereau"], bordereau_id)

    # the model's reply, handed on as a dict with the text under one key
    values["read_the_descriptions"] = {"text": json.dumps(_bdx_model(question, THATCH))}
    body = json.loads(run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json)))
    judged = s.check_answer(values["get_bordereau"], values["read_the_descriptions"])
    assert body == s.save_body(values["get_bordereau"], judged)

    values["save_bordereau_differences"] = _save(client, "/reinsurance/bordereaux/%s/differences" % bordereau_id, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(values["get_bordereau"], judged, values["save_bordereau_differences"])
    assert reply.splitlines()[-1] == BDX[bordereau_id]["last"]

    # a wrong answer stops the third step with a sentence, and the first step stops on a message with no bordereau
    values["read_the_descriptions"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json))
    assert str(stop.value).endswith("Nothing was saved.")
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-bordereau.py.txt"], "Check the bordereau.", values))
