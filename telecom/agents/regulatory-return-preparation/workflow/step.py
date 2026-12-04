"""Regulatory Return Preparation, the workflow's Code steps as one plain Python file.

The same functions are pasted into the four Code steps (code-step-N-*.py.txt). This file runs on a laptop and is held to the
simulated operator by demo-operator/tests/test_workflow_steps_regulatory_return_preparation.py. Standard library only.

Step 2 takes the return's id from the message. Step 5 checks the two reads (the return's format and every figure the
system worked out for it) and builds the question for the model: for each outage the return rests on, the outage's record
and the notes of its tickets. Step 7 checks the model's answer and builds the body of the save: every row is written from
the system's fields, and the model only says whether a note says an outage was planned work or a planned test. Step 9
writes the reply in the shape of ../instructions.md. The submission is a later Tool step, after the compliance officer
approves, and no Code step reaches it.
"""
import json
import re

RETURN_ID = r"\bRET-\d{4}\b"
NOTHING = "Nothing was saved."
AUTHOR = "Regulatory Return Preparation (workflow form)"
PLANNED, NOT_PLANNED = "a note says it was planned work or a planned test", "no note says it was planned"
NOTE_READINGS = (PLANNED, NOT_PLANNED)
QUOTE_LIMIT = 300
SUBMIT = "for the compliance officer to check and submit"
SETTLE = "for the compliance officer, with items to settle first"
NO_REPORT = "for the compliance officer, no report is due"
OPEN_MARKS = ("cannot be told", "not stated", "disagree", "for the officer", "format unclear")
HEADING = "Draft regulatory return. For the compliance officer. Not issued."
HEADER = "| # | Format item | Figure or text | Working and records | Mark |"
NOT_HELD_HEADING = "What the records do not hold"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_return_id(message):
    """The one return id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(RETURN_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one return by its id, for example RET-5501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_reads(fmt, data, asked_for=""):
    """The two reads as Python values, or a stop: both must be of the return asked for, and every item of the format must
    have its figure worked out, in the format's order."""
    fmt, data = _loaded(fmt), _loaded(data)
    if not isinstance(data, dict) or not data.get("id") or not isinstance(fmt, dict) or not fmt.get("id"):
        raise SystemExit("The return was not read. %s" % NOTHING)
    if asked_for and (data["id"] != asked_for or fmt["id"] != asked_for):
        raise SystemExit("The message names %s and the return that was read is %s. %s" % (asked_for, data["id"], NOTHING))
    missing = [k for k in ("kind", "title", "due_sentence", "items", "outages") if k not in data]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the return cannot be written from it. %s" % (data["id"], ", ".join(missing), NOTHING))
    order = [i["id"] for i in fmt.get("format", {}).get("items", [])]
    if not order or [i.get("item") for i in data["items"]] != order:
        raise SystemExit("The figures of %s are not one for each item of its format, in its order. %s" % (data["id"], NOTHING))
    if data["kind"] == "major outage report" and not isinstance(data.get("measure"), dict):
        raise SystemExit("The read of %s gives no measure of RF-11. %s" % (data["id"], NOTHING))
    return fmt, data


def prepare(fmt, data, asked_for=""):
    """Check the reads, then build what the model is given: each outage the return rests on, with its record as the
    assurance system holds it and the notes of its tickets. Nothing else: every row is written by code."""
    fmt, data = checked_reads(fmt, data, asked_for)
    outages = []
    for o in data["outages"]:
        rec = o["record"]
        outages.append({"outage_id": o["id"], "recorded_as": o["recorded_as"], "description": rec.get("description", ""),
                        "notes": [{"note_ref": "%s note %s" % (n["ticket_id"], n["note_id"].rsplit(" ", 1)[-1]), "author": n["author"],
                                   "time": n["date_written_out"], "text": n["text"]} for n in o["ticket_notes"]]})
    return {"return_id": data["id"], "outages": outages}


def check_answer(fmt, data, answer, asked_for=""):
    """The model's answer, held to what was read. Any fault stops the run before the save, with one sentence for each."""
    fmt, data = checked_reads(fmt, data, asked_for)
    question = prepare(fmt, data, asked_for)
    try:
        judged = _loaded(answer)
    except ValueError:
        raise SystemExit("The model's answer is not JSON. %s" % NOTHING)
    if not isinstance(judged, dict) or judged.get("return_id") != data["id"] or not isinstance(judged.get("outages"), list):
        raise SystemExit("The model's answer is not about %s, or holds no list of outages. %s" % (data["id"], NOTHING))
    asked = {o["outage_id"]: o for o in question["outages"]}
    faults, seen, out = [], [], {}
    for g in judged["outages"]:
        oid = g.get("outage_id") if isinstance(g, dict) else None
        if oid not in asked:
            faults.append("%s was not asked about" % oid)
            continue
        if oid in seen:
            faults.append("%s is answered twice" % oid)
            continue
        seen.append(oid)
        notes = {n["note_ref"]: n for n in asked[oid]["notes"]}
        reading, ref, says = g.get("notes_say"), g.get("note_ref") or "", " ".join(str(g.get("says") or "").split())
        if reading not in NOTE_READINGS:
            faults.append("%s has the reading %r, which is not one of the list" % (oid, reading))
            continue
        if reading == PLANNED:
            if ref not in notes:
                faults.append("%s is said to have a note on planned work, and %r is not one of its notes" % (oid, ref))
                continue
            if not says or len(says) > QUOTE_LIMIT or says not in " ".join(notes[ref]["text"].split()):
                faults.append("the words given for %s are not the words of %s, letter for letter, of at most %d characters"
                              % (oid, ref, QUOTE_LIMIT))
                continue
        elif ref or says:
            faults.append("%s is said to have no note on planned work and still quotes one" % oid)
            continue
        out[oid] = {"notes_say": reading, "note_ref": ref, "says": says,
                    "note": notes.get(ref)}
    missing = [oid for oid in asked if oid not in seen]
    if missing:
        faults.append("not answered: %s" % ", ".join(missing))
    if faults:
        raise SystemExit("The model's answer is refused: %s. %s" % ("; ".join(faults), NOTHING))
    return {"return_id": data["id"], "outages": out}


def _planned(data, judged):
    """The outages recorded as unplanned whose notes the model read as saying planned work or a planned test."""
    rec = {o["id"]: o for o in data["outages"]}
    return [oid for oid, j in judged["outages"].items() if j["notes_say"] == PLANNED and rec[oid]["recorded_as"] == "unplanned"]


def _record_and_note(data, judged, oid):
    """The outage's record and the note, each right after the id of its record, in the system's words and the note's own."""
    o = next(x for x in data["outages"] if x["id"] == oid)
    j = judged["outages"][oid]
    first = o["sentence"].split(". ", 1)[0].rstrip(".") + "."
    return "%s %s, %s, by the %s, reads \"%s\"" % (first, j["note_ref"], j["note"]["time"], j["note"]["author"], j["says"])


def return_rows(fmt, data, judged, asked_for=""):
    """Every row of the draft: one for each item of the format in its order, and one for each record a person must look at.
    For an outage that is not major, the one row for RF-11."""
    fmt, data = checked_reads(fmt, data, asked_for)
    asks = {i["id"]: i["asks"] for i in fmt["format"]["items"]}
    planned = _planned(data, judged)
    rows = []
    m = data.get("measure")
    if m and not m["major"]:
        rf = data["items"][0]
        return [{"item": "RF-11", "label": "RF-11 " + asks["RF-11"], "figure": "not major", "working": _plain(rf["sentence"]),
                 "mark": "not major"}]
    for it in data["items"]:
        iid, sentence = it["item"], _plain(it["sentence"])
        row = {"item": iid, "label": "%s %s" % (iid, asks[iid]), "figure": "-", "working": sentence, "mark": "filled"}
        if it["standing"] == "worked out":
            row["figure"] = _plain(it["figure_written"])
            beside = [w["sentence"] for w in it.get("without", [])]
            if beside:
                row["figure"] += "; " + "; ".join("without the %s tickets of %s: %s" % (w["tickets_left_out"], w["outage_id"], w["figure_written"])
                                                  for w in it["without"])
                row["working"] = _plain(sentence + " " + " ".join(beside))
        elif it["standing"] == "two records disagree":
            row["figure"] = "; ".join("%s: %s" % (s["system"], s["figure_written"]) for s in it.get("sources", []))
            row["mark"] = "disagree"
        elif it["standing"] == "cannot be told":
            row["mark"] = "format unclear" if it.get("cannot_be_told_because") == "the format does not define the term" else "cannot be told"
        elif it["standing"] == "not recorded":
            row["mark"] = "not stated"
        elif it["standing"] == "a rule":
            if iid == "RF-9":
                if planned:
                    row["mark"] = "for the officer"
                    row["working"] = _plain(sentence + " See the row on %s." % ", ".join(planned))
                else:
                    row["figure"] = "No ticket is left out"
            elif iid == "RF-17":
                if m and data["outage_id"] in planned:
                    row["mark"] = "disagree"
                    row["working"] = _plain(_record_and_note(data, judged, data["outage_id"]) + " RF-17 leaves planned work and planned "
                                            "tests out of the report. The compliance officer decides whether a report is owed.")
                else:
                    row["figure"] = "Recorded as %s" % next(o["recorded_as"] for o in data["outages"] if o["id"] == data["outage_id"])
        rows.append(row)
    if not m:
        by = {i["item"]: i for i in data["items"]}
        for oid in planned:
            with_ = "; ".join("%s %s" % (k, by[k]["figure_written"]) for k in ("RF-2", "RF-3", "RF-4"))
            without = "; ".join("%s %s" % (k, next(w["figure_written"] for w in by[k]["without"] if w["outage_id"] == oid))
                                for k in ("RF-2", "RF-3", "RF-4"))
            o = next(x for x in data["outages"] if x["id"] == oid)
            rows.append({"item": oid, "label": "%s, a record to look at" % oid,
                         "figure": _plain("With its %s tickets: %s. Without them: %s" % (o["tickets_linked_in_the_quarter"], with_, without)),
                         "working": _plain(_record_and_note(data, judged, oid) + " RF-9 leaves planned work and planned tests out of RF-2 "
                                           "to RF-4. The compliance officer chooses which figures go in. No ticket was left out here."),
                         "mark": "for the officer"})
    return rows


def not_held(rows):
    return ["%s: %s" % (r["item"], r["working"]) for r in rows if r["mark"] in ("cannot be told", "not stated", "format unclear")]


def proposal(rows):
    if [r["mark"] for r in rows] == ["not major"]:
        return NO_REPORT
    return SETTLE if any(r["mark"] in OPEN_MARKS for r in rows) else SUBMIT


def summary_lines(fmt, data, judged, asked_for=""):
    fmt, data = checked_reads(fmt, data, asked_for)
    rows = return_rows(fmt, data, judged, asked_for)
    m = data.get("measure")
    due = "" if m and not m["major"] else " " + _plain(data["due_sentence"])
    lines = ["%s: %s.%s" % (data["id"], data["title"], due)]
    planned = _planned(data, judged)
    for oid in planned:
        j = judged["outages"][oid]
        rule = ("RF-17 leaves planned work and planned tests out of the report, and the compliance officer decides whether a report "
                "is owed." if data.get("measure") else
                "RF-9 leaves planned work and planned tests out of RF-2 to RF-4: the figures with and without its tickets are given, "
                "and the compliance officer chooses.")
        lines.insert(1, "First: %s is recorded as unplanned, and %s reads \"%s\" %s" % (oid, j["note_ref"], j["says"], rule))
    if m and not m["major"]:
        lines.append("Not major by the system's measure: %s No report is filled." % _plain(m["sentence"]).split(": ", 1)[-1])
    else:
        filled = [r["item"] for r in rows if r["mark"] == "filled"]
        open_ = ["%s (%s)" % (r["item"], r["mark"]) for r in rows if r["mark"] != "filled"]
        head = ("%s is major by the system's measure: %s lines for %s minutes. " % (data["outage_id"], format(m["lines"], ","), m["minutes"])
                if m else "")
        lines.append(head + "Filled from the records: %s." % (", ".join(filled) or "none")
                     + (" To settle or look at: %s." % ", ".join(open_) if open_ else " Every item is filled."))
    lines.append("The compliance officer checks and submits the return. Nothing was submitted, estimated or left out.")
    return lines


def save_body(fmt, data, judged, asked_for=""):
    """The body of save_regulatory_return."""
    fmt, data = checked_reads(fmt, data, asked_for)
    rows = return_rows(fmt, data, judged, asked_for)
    body = {"rows": [{"item": r["item"], "figure_or_text": r["figure"] or "-", "working_and_records": r["working"] or "-", "mark": r["mark"]}
                     for r in rows],
            "not_held": not_held(rows), "proposal": proposal(rows), "summary": "\n".join(summary_lines(fmt, data, judged, asked_for)),
            "drafted_by": AUTHOR}
    if any("_" in str(v) for r in body["rows"] for v in r.values()) or "_" in body["summary"]:
        raise SystemExit("A row or the summary of %s holds a word with an underscore, which the draft never shows. %s" % (data["id"], NOTHING))
    return body


def render_reply(fmt, data, judged, saved, asked_for=""):
    """The reply in the shape the instructions set, written only when the system says the draft that was checked is saved."""
    fmt, data = checked_reads(fmt, data, asked_for)
    saved = _loaded(saved)
    body = save_body(fmt, data, judged, asked_for)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The compliance system did not say that the draft of %s was saved. No reply was written." % data["id"])
    if (draft.get("return_id") != data["id"] or draft.get("rows") != body["rows"] or draft.get("not_held") != body["not_held"]
            or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved draft of %s, version %s, does not hold the draft that was checked. No reply was written. Read the "
                         "drafts saved on the return before relying on any of them." % (data["id"], draft["version"]))
    rows = return_rows(fmt, data, judged, asked_for)
    out = ["Summary"] + summary_lines(fmt, data, judged, asked_for) + [
        "Saved: the draft return was saved as version %s." % draft["version"], "", HEADING, "", HEADER, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["label"]), r["figure"] or "-", r["working"] or "-", r["mark"])
            for n, r in enumerate(rows, start=1)]
    out += ["", NOT_HELD_HEADING, ""]
    if body["not_held"]:
        out += ["- " + x for x in body["not_held"]]
    elif body["proposal"] == NO_REPORT:
        out.append("Nothing is listed: no report is due.")
    else:
        out.append("Nothing: the records hold every item.")
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])
