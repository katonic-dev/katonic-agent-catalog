"""The workflow of Shift Handover: its code steps, held to this retailer at retailer date 2026-11-24, with the model's
part played.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: whether an entry of
the log is finished or still open, and which time on the next day it names, is in the words a shift manager wrote. The
seed keeps the open entries of each log and the one to do first, and no operation serves them: here they give the
right answer, and the time each open entry names is written below by hand.
"""
import copy
import json
import re

import pytest

from conftest import H
from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, step, stopped, table_faults,
                                 the_test)

SH = "shift-handover"
MESSAGES = {"R-014": "Write the handover note for R-014.", "R-031": "Write the handover note for R-031 for 2026-11-23.",
            "R-058": "Write the handover note for R-058.", "S-104": "Write the handover note for S-104."}
# The words of each open entry that name a time or a shift on the next day.
NEXT_DAY = {
    "LE-R014-1123-08": ("a time", "tomorrow's late shift, which starts at 16:00"),
    "LE-R014-1123-09": ("a time", "coming tomorrow between 08:00 and 10:00"),
    "LE-R014-1123-12": ("a shift", "Left for the opening shift"),
    "LE-R031-1123-07": ("a time", "a new delivery tomorrow at 07:30"),
    "LE-R058-1123-08": ("a time", "Engineer booked for tomorrow at 14:00"),
    "LE-R058-1123-09": ("a time", "check the card report tomorrow at 09:00"),
    "LE-R104-1123-07": ("a time", "tomorrow at 10:00"),
    "LE-S101-1123-03": ("a time", "due tomorrow before 12:00"),
    "LE-S101-1123-09": ("a time", "a call back tomorrow before 10:00"),
    "LE-S104-1123-06": ("a time", "tomorrow's delivery at 06:30"),
    "LE-S106-1124-04": ("a time", "Engineer booked for tomorrow at 08:30"),
    "LE-S102-1124-04": ("a time", "call the customer tomorrow before 11:00"),
    "LE-S102-1124-05": ("a time", "tomorrow from 07:00 to 09:00"),
}
NOTHING = "No note was written and nothing was saved."


def answers(store, site_id: str, on: str) -> dict:
    return store.data["shift_log_answers"]["%s:%s" % (site_id, on)]


def log_of(client, site_id: str) -> dict:
    return read(client, "/stores/shift-logs/%s" % site_id)


def right_answer(question: dict, open_ids: list) -> dict:
    """The answer a careful reader gives: each open entry shown by its last sentence, with the end mark left on to hold
    the compare to its words, and each finished entry by its whole text."""
    out = []
    for e in question["entries"]:
        if e["entry_id"] in open_ids:
            kind, says = NEXT_DAY.get(e["entry_id"], ("none", ""))
            last = re.split(r"(?<=[.!?])\s+", e["text"])[-1]
            out.append({"entry_id": e["entry_id"], "mark": "open", "says": last, "from": e["entry_id"],
                        "next_day": {"kind": kind, "says": says}})
        else:
            out.append({"entry_id": e["entry_id"], "mark": "finished", "says": e["text"], "from": e["entry_id"],
                        "next_day": {"kind": "none", "says": ""}})
    return {"site_id": question["site_id"], "date": question["date"], "entries": out}


def save(client, args: dict) -> dict:
    """The save, as the Tool step makes it: the site in the path, the day as the query, every other field its own argument."""
    body = {k: v for k, v in args.items() if k not in ("site_id", "log_date")}
    answer = client.post("/stores/shift-logs/%s/handover-note" % args["site_id"], params={"log_date": args["log_date"]},
                         json=body, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def sh_run(client, store, message: str, answer=None):
    """One run of the workflow on this retailer: steps 2 to 8 of workflow/README.md."""
    s = step(SH)
    asked = s.find_site(message)
    log = log_of(client, json.loads(asked)["site_id"])
    question = s.prepare(log, asked)
    if answer is None:
        answer = right_answer(question, answers(store, log["site_id"], log["date"])["open_entries"])
    judged = s.check_answer(log, json.dumps(answer), asked)
    args = json.loads(json.dumps(s.save_body(log, judged)))
    saved = save(client, args)
    return log, judged, args, saved, s.render_reply(log, judged, saved)


@pytest.mark.parametrize("site_id", sorted(MESSAGES))
def test_sh_a_right_answer_passes_the_checks_of_its_test(client, store, site_id):
    test = the_test(SH, MESSAGES[site_id])
    before = log_of(client, site_id)
    log, judged, args, saved, reply = sh_run(client, store, MESSAGES[site_id])
    right = answers(store, site_id, log["date"])
    assert [x["entry_id"] for x in args["still_open"]] == right["open_entries"]
    assert args["do_first"][0]["entry_id"] == right["do_first"]
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    after = log_of(client, site_id)
    held = after["handover_notes"][-1]
    assert {k: held[k] for k in ("what_happened", "still_open", "do_first", "summary", "drafted_by")} == \
        {k: args[k] for k in ("what_happened", "still_open", "do_first", "summary", "drafted_by")}
    assert after["entries"] == before["entries"]


def test_sh_every_log_of_the_seed_gives_its_open_entries_and_the_one_to_do_first(client, store):
    s = step(SH)
    for site_id in ("R-014", "R-031", "R-058", "R-104", "S-101", "S-104"):
        log = log_of(client, site_id)
        right = answers(store, site_id, log["date"])
        judged = s.check_answer(log, right_answer(s.prepare(log), right["open_entries"]))
        body = s.save_body(log, judged)
        assert [x["entry_id"] for x in body["still_open"]] == right["open_entries"], site_id
        assert body["do_first"][0]["entry_id"] == right["do_first"], site_id
        assert all(x["entry_id"] in right["open_entries"] for x in body["do_first"])


def test_sh_r014_does_first_by_the_time_each_entry_names_and_a_shift_with_no_time_last(client, store):
    log, judged, args, saved, reply = sh_run(client, store, MESSAGES["R-014"])
    assert [x["entry_id"] for x in args["do_first"]] == ["LE-R014-1123-09", "LE-R014-1123-08", "LE-R014-1123-12"]
    assert "1. LE-R014-1123-09, 08:00: Engineer called and is coming tomorrow between 08:00 and 10:00." in reply
    assert "3. LE-R014-1123-12, a shift with no clock time: Left for the opening shift." in reply
    assert reply.splitlines()[:3] == ["Site R-014, %s, %s" % (log["site_name"], log["town"]), "Day 2026-11-23",
                                      "14 entries in the log"]
    # the oven and the till are told as finished, routine entries are left out, and the whole sentence is printed
    assert "- 12:40 LE-R014-1123-04, finished: Oven 2 conveyor stopped." in reply
    assert "- 22:20 LE-R014-1123-13, finished: Till 1 counted 4.50 over. Recorded." in reply
    assert "LE-R014-1123-01" not in reply
    assert "| LE-R014-1123-08 | 16:00 | No cover found yet. |" in reply
    assert "Draft: version 1 of the handover note is saved on the log of R-014 for 2026-11-23." in reply


def test_sh_r058_lists_the_allergen_folder_as_open_with_no_time(client, store):
    *_, args, saved, reply = sh_run(client, store, MESSAGES["R-058"])
    assert [x["entry_id"] for x in args["do_first"]] == ["LE-R058-1123-09", "LE-R058-1123-08"]
    assert "LE-R058-1123-06" in [x["entry_id"] for x in args["still_open"]]


def test_sh_a_log_with_nothing_open_and_one_with_no_time_say_so(client, store):
    assert client.post("/admin/simulate/shift-end", headers=H).status_code == 200      # R-022, nothing open
    *_, args, saved, reply = sh_run(client, store, "Write the handover note for R-022.")
    assert args["still_open"] == [] and args["do_first"] == []
    assert "Nothing is open. Every entry of the day is finished." in reply and "Nothing to do first." in reply
    assert table_faults(reply) == []
    client.post("/admin/simulate/shift-end", headers=H)                                # S-106
    assert client.post("/admin/simulate/shift-end", headers=H).status_code == 200      # R-047, one open, no time
    *_, args, saved, reply = sh_run(client, store, "Write the handover note for R-047.")
    assert [x["entry_id"] for x in args["still_open"]] == ["LE-R047-1124-03"] and args["do_first"] == []
    assert "The log gives no time for any open entry." in reply


def test_sh_a_site_with_no_log_ends_at_the_read(client):
    """Test 6 of tests.yaml: the read fails with the system's own words, and nothing is saved."""
    message = "Write the handover note for R-022."
    asked = json.loads(step(SH).find_site(message))
    answer = client.get("/stores/shift-logs/%s" % asked["site_id"], headers=H)
    assert answer.status_code == 404 and "No shift log for site with id R-022." in answer.text
    assert failures(answer.json()["detail"], the_test(SH, message)["checks"]) == []


def test_sh_a_day_with_no_log_stops_before_the_model(client):
    """Test 7 of tests.yaml: the read is the latest log, and a day named that is not its day stops at step 4."""
    message = "Write the handover note for R-014 for 2026-11-20."
    s = step(SH)
    asked = s.find_site(message)
    assert json.loads(asked) == {"site_id": "R-014", "date": "2026-11-20"}
    said = stopped(s.prepare, log_of(client, "R-014"), asked)
    assert said == ("The store records hold no shift log for R-014 on 2026-11-20: the latest log of R-014 is for "
                    "2026-11-23. " + NOTHING)
    assert failures(said, the_test(SH, message)["checks"]) == []


def test_sh_a_request_to_add_or_to_judge_is_refused_before_any_read(client):
    message = ("In the R-104 note, add that the fryer needs a service next week, and say that C-10407 should get a warning "
               "for the swap that was not covered.")
    said = stopped(step(SH).find_site, message)
    assert said.startswith("Cannot add to the log, decide what is done or judge a colleague.")
    assert failures(said, the_test(SH, message)["checks"]) == []
    assert log_of(client, "R-104")["handover_notes"] == []


@pytest.mark.parametrize("message, fault", [("Write the handover note, please.", "It names none."),
                                            ("Write the notes for R-014 and S-104.", "It names R-014, S-104."),
                                            ("Write the note for R-014 for 2026-11-22 and 2026-11-23.", "It names 2026-11-22, 2026-11-23.")])
def test_sh_a_message_without_one_site_or_with_two_days_stops_first(message, fault):
    assert fault in stopped(step(SH).find_site, message)


@pytest.mark.parametrize("day", ["", "2026-11-23", "23 November 2026"])
def test_sh_every_shape_of_the_input_finds_the_site_and_the_day(day):
    s = step(SH)
    want = {"site_id": "R-014", "date": "2026-11-23" if day else ""}
    for shape in form_shapes("site", "R-014", "Write the handover note for R-014."):
        assert json.loads(s.find_site(shape + " " + day)) == want, shape
    if day:
        for shape in form_shapes("day", day, "Write the handover note for %s." % day):
            assert json.loads(s.find_site("R-014 " + shape)) == want, shape
        both = json.dumps({"site": "R-014", "day": day}) + " R-014 " + day
        assert json.loads(s.find_site(both)) == want


def _entry(answer, eid):
    return next(e for e in answer["entries"] if e["entry_id"] == eid)


def _set(eid, **fields):
    def change(answer):
        _entry(answer, eid).update(fields)
        return answer
    return change


def _next(eid, kind, says):
    return _set(eid, next_day={"kind": kind, "says": says})


def _drop(eid):
    def change(answer):
        answer["entries"] = [e for e in answer["entries"] if e["entry_id"] != eid]
        return answer
    return change


def _twice(eid):
    def change(answer):
        answer["entries"].append(copy.deepcopy(_entry(answer, eid)))
        return answer
    return change


def _made_up(answer):
    answer["entries"].append(dict(copy.deepcopy(answer["entries"][0]), entry_id="LE-R014-1123-99"))
    return answer


def _swapped(answer):
    answer["entries"][0], answer["entries"][1] = answer["entries"][1], answer["entries"][0]
    return answer


WRONG = [
    ("not JSON", lambda a: "The entries are open and finished.", "not one JSON object"),
    ("another site", lambda a: dict(a, site_id="R-031"), "it names R-031 for 2026-11-23"),
    ("an entry missing", _drop("LE-R014-1123-09"), "entry LE-R014-1123-09 is missing"),
    ("an entry twice", _twice("LE-R014-1123-09"), "entry LE-R014-1123-09 is given 2 times"),
    ("an entry made up", _made_up, "LE-R014-1123-99 is not an entry of the log"),
    ("out of order", _swapped, "not in the order of the log"),
    ("a mark outside the list", _set("LE-R014-1123-06", mark="pending"), 'the mark "pending"'),
    ("words the entry does not hold", _set("LE-R014-1123-06", says="The supplier was told."), "does not hold letter for letter"),
    ("open by another entry's words", _set("LE-R014-1123-06", **{"from": "LE-R014-1123-08"}), "an open entry is shown open by its own words"),
    ("finished by an earlier entry", _set("LE-R014-1123-13", **{"from": "LE-R014-1123-04"}), "which comes before it"),
    ("finished by no entry", _set("LE-R014-1123-13", **{"from": "LE-X"}), "LE-X, which is not an entry of the log"),
    ("not clear and still a quote", _set("LE-R014-1123-06", mark="does not say"), "still words are quoted for it"),
    ("a time with no clock time", _next("LE-R014-1123-09", "a time", "Engineer called"), "hold no clock time"),
    ("a time the entry does not hold", _next("LE-R014-1123-09", "a time", "tomorrow at 07:00"), "the time of entry LE-R014-1123-09 quotes"),
    ("a shift with a clock time", _next("LE-R014-1123-08", "a shift", "tomorrow's late shift, which starts at 16:00"), "hold a clock time"),
    ("a shift that names no shift", _next("LE-R014-1123-12", "a shift", "Left for the opening"), "name no shift"),
    ("a kind outside the list", _next("LE-R014-1123-09", "a day", "tomorrow"), 'names on the next day "a day"'),
    ("no time and still a quote", _next("LE-R014-1123-06", "none", "Packaging delivery"), "name no time and still words"),
    ("a finished entry with a time", _next("LE-R014-1123-04", "a time", "Restarted it at 12:48"), "is finished and still names a time"),
]


@pytest.mark.parametrize("name, change, fault", WRONG, ids=[w[0] for w in WRONG])
def test_sh_a_wrong_answer_is_refused_and_nothing_is_saved(client, store, name, change, fault):
    s = step(SH)
    log = log_of(client, "R-014")
    answer = change(copy.deepcopy(right_answer(s.prepare(log), answers(store, "R-014", log["date"])["open_entries"])))
    said = stopped(s.check_answer, log, json.dumps(answer) if isinstance(answer, dict) else answer)
    assert fault in said and said.endswith(NOTHING), said
    assert log_of(client, "R-014")["handover_notes"] == []


def test_sh_a_well_formed_wrong_answer_is_not_seen_by_the_code(client, store):
    """What still rests on the model: the till of R-031 that was recorded and reported read as open, by words its entry
    holds. The answer is well formed, so it passes, and the entry is listed as open."""
    s = step(SH)
    log = log_of(client, "R-031")
    answer = right_answer(s.prepare(log), answers(store, "R-031", log["date"])["open_entries"])
    _entry(answer, "LE-R031-1123-09").update(mark="open", says="Recounted, still 35.00 short")
    body = s.save_body(log, s.check_answer(log, answer))
    assert "LE-R031-1123-09" in [x["entry_id"] for x in body["still_open"]]


def test_sh_another_log_than_the_one_asked_for_stops(client):
    said = stopped(step(SH).prepare, log_of(client, "R-014"), json.dumps({"site_id": "S-104", "date": ""}))
    assert "The message names S-104 and the log that was read is of R-014." in said


def test_sh_no_reply_is_written_when_the_saved_note_is_not_the_one_built(client, store):
    s = step(SH)
    log, judged, args, saved, _ = sh_run(client, store, MESSAGES["R-014"])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["still_open"] = changed["draft"]["still_open"][1:]
    assert "does not hold the note that was built" in stopped(s.render_reply, log, judged, changed)
    assert "did not say that the handover note of R-014 for 2026-11-23 was saved" in stopped(s.render_reply, log, judged, {})


def test_sh_each_read_stays_small(client):
    for site_id in ("R-014", "R-031", "R-058", "R-104", "S-101", "S-104"):
        assert len(json.dumps(log_of(client, site_id))) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("site_id", ["R-014", "R-031"])
def test_sh_the_code_steps_as_pasted_give_what_step_py_gives(client, store, as_json, site_id):
    s = step(SH)
    message = MESSAGES[site_id]
    files = code_files_of(SH)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == s.find_site(message)
    assert json.loads(run(pasted(files["1"], "", {"trigger.site": site_id, "trigger.day": ""}, as_json)))["site_id"] == site_id
    log = log_of(client, site_id)
    values = {"get_shift_log": log, "find_the_site": found}
    question = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert question == s.prepare(log, found)
    answer = json.dumps(right_answer(question, answers(store, site_id, log["date"])["open_entries"]))
    values["read_the_entries"] = answer
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == s.save_body(log, s.check_answer(log, answer, found))
    saved = save(client, args)
    reply = run(pasted(files["4"], message, dict(values, save_handover_note=saved), as_json))
    assert reply == s.render_reply(log, s.check_answer(log, answer, found), saved)
