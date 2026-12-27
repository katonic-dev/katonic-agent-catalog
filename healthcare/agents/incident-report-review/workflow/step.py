"""Incident Report Review, the code steps of the workflow. Plain Python, standard library only.

The organisation's quality system already does the whole of this job but the writing. One read of an incident report's
review case gives the report as held and what the system worked out: the patient from the register with any flag, or
the words for a person who is not a patient, the place, the reporter and the reviewer, one row for each point of the
review in the order of the table with the rule, a standing in the words of the marks, a sentence and a source, the
timeline, the sentence where the two harm levels differ, the earlier incidents counted and not counted, the candour
clock, the serious incident clock, the sentence where the framework is silent, and the proposal the rules give. So code
writes every row of the review and every line of its Summary from those fields and sentences, and the workflow has no
model step: the reporter's words, the contributing factors, the mitigating actions and the reviewer's note are free
text people wrote, but the review gives each as recorded, inside the system's sentence, and judges none of them.

find_incident(message)          the one incident report id the message names, such as INC-9101
checked_read(case, asked)       holds the read to the report asked for and to the parts the review is written from, or stops
review_rows(case)               the rows of the table: one for each row the system gives, in its order
save_body(case)                 the body of save_incident_review: the report id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_incident_review_case returns and saved what save_incident_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

INCIDENT = r"(?i)\bINC-\d+\b(?!-\d)"
AUTHOR = "Incident Report Review (workflow form)"
NOTHING = "Nothing was saved."
POINTS = ("actuality", "harm by the reporter", "harm by the reviewer", "timeline", "contributing factors",
          "mitigating actions", "earlier incidents", "candour", "serious incident report")
RULES = {"actuality": ("IF-1",), "harm by the reporter": ("IF-2",), "harm by the reviewer": ("IF-2",),
         "timeline": ("IF-5",), "contributing factors": ("IF-6",), "mitigating actions": ("IF-6",),
         "earlier incidents": ("IF-7",), "candour": ("IF-3", "IF-4"), "serious incident report": ("IF-9",)}
MARKS = ("actual", "near miss", "recorded", "not yet", "disagree", "due", "overdue", "met", "does not apply", "counted",
         "not counted", "rules silent", "safeguarding flag")
CLOCKS = ("candour", "serious incident report")
RUNNING = ("due", "overdue")
SEVERE = ("severe", "death")
FLAG = "safeguarding flag"
FLAG_RULE = "IF-8"
SILENT = "for the patient safety manager, the framework is silent"
DISAGREE = "for the patient safety manager, the records disagree"
SERIOUS = "for the patient safety manager, a serious incident to report"
CANDOUR = "for the patient safety manager, a candour conversation due"
CLOSE = "for the patient safety manager, review and close"
NO_FACTOR = "no contributing factor recorded"
NO_ACTION = "no mitigating action recorded"
NOT_REVIEWED = "not yet reviewed"
BOTH_STAND = "both stand"
NEITHER = "neither is chosen"
NOTHING_OPEN = "No clock is due or overdue, and no row is in disagreement or rules silent, by the system's measure."
DECIDES = "The patient safety manager decides on the review."
READ_KEYS = ("id", "patient_id", "person", "location_id", "category", "actuality", "reporter_id", "harm_by_reporter",
             "harm_by_reviewer", "reviewed_at", "contributing_factors", "mitigating_actions", "candour_conversation",
             "board_report", "status", "added_by_the_organisation")
WORKED_KEYS = ("patient", "person", "place", "reporter", "reviewer", "review_rows", "timeline", "harm_differ_sentence",
               "earlier_incidents", "candour", "serious_incident", "framework_silent_sentence", "proposal_the_rules_give",
               "standing_by_row")
ROW_KEYS = ("item", "rule", "standing", "sentence", "source")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_incident(message):
    """The one incident report id the message names, wherever it stands: alone, in a sentence, after the form's field
    id (incident_id: INC-9101 or incident_id INC-9101), in the form as JSON ({"incident_id": "INC-9101"}), or with the
    field again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for incident_id in re.findall(INCIDENT, str(message or "")):
        incident_id = incident_id.upper()
        if incident_id not in found:
            found.append(incident_id)
    if not found:
        raise SystemExit("The message names no incident report. Give the report's id, for example INC-9101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one incident report, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _rows(case):
    return _worked(case)["review_rows"]


def _row(case, point):
    return [r for r in _rows(case) if r["item"] == point][0]


def _of_record(case):
    """The harm level of record, once the patient safety manager has set it. The report has no such field before that."""
    return case.get("harm_level_of_record") or {}


def _levels(case):
    """The harm levels the clocks follow: the level of record where it is set, or each level recorded, by the reporter and
    by the reviewer where there is one."""
    if _of_record(case):
        return [_of_record(case)["level"]]
    return [h["level"] for h in (case["harm_by_reporter"], case["harm_by_reviewer"]) if h and h.get("level")]


def _differ(case):
    """Whether the two recorded levels differ with no level of record set."""
    rep, rev = case["harm_by_reporter"] or {}, case["harm_by_reviewer"]
    return bool(rev) and not _of_record(case) and rep.get("level") != rev.get("level")


def _row_faults(case):
    """Each standing held to the facts of the report beside it."""
    faults, worked = [], _worked(case)
    rep, rev = case["harm_by_reporter"] or {}, case["harm_by_reviewer"]
    if _row(case, "actuality")["standing"] != case["actuality"]:
        faults.append("the actuality is %s and the report says %s" % (_row(case, "actuality")["standing"], case["actuality"]))
    differ = _differ(case)
    want = "disagree" if differ else "recorded"
    reporter, reviewer = _row(case, "harm by the reporter"), _row(case, "harm by the reviewer")
    if reporter["standing"] != want or not reporter["sentence"].startswith("%s, " % rep.get("level")):
        faults.append("the harm by the reporter is %s and the report records %s" % (reporter["standing"], rep.get("level")))
    if not rev and reviewer["standing"] != "not yet":
        faults.append("the reviewer has recorded no harm level and the row is %s" % reviewer["standing"])
    if rev and (reviewer["standing"] != want or not reviewer["sentence"].startswith("%s, " % rev.get("level"))):
        faults.append("the harm by the reviewer is %s and the report records %s" % (reviewer["standing"], rev.get("level")))
    if differ is not bool(worked["harm_differ_sentence"]):
        faults.append("the two harm levels %s and the read %s a sentence on them" % (
            "differ" if differ else "do not differ", "gives" if worked["harm_differ_sentence"] else "gives no"))
    elif differ and (NEITHER not in worked["harm_differ_sentence"]
                     or any(BOTH_STAND not in r["sentence"] for r in (reporter, reviewer))):
        faults.append("the two harm levels differ and the sentences do not say both stand and neither is chosen")
    timeline = _row(case, "timeline")
    if any(x.get("written_out") not in timeline["sentence"] for x in worked["timeline"]) or \
            (case["reviewed_at"] is None) is not (NOT_REVIEWED in timeline["sentence"]):
        faults.append("the timeline row does not give each time of the timeline")
    for point, held, none, key in (("contributing factors", case["contributing_factors"], NO_FACTOR, "text"),
                                   ("mitigating actions", case["mitigating_actions"], NO_ACTION, "text")):
        r = _row(case, point)
        if r["standing"] != "recorded" or (not held and r["sentence"] != none) or \
                any(str(x.get(key)) not in r["sentence"] for x in held):
            faults.append("the %s row does not give each one recorded, or the sentence that none is" % point)
    earlier, e = _row(case, "earlier incidents"), worked["earlier_incidents"]
    counted = [x for x in e.get("incidents", []) if x.get("standing") == "counted"]
    if (earlier["standing"] == "counted") is not (e.get("count", 0) > 0) or e.get("count") != len(counted) \
            or any(x.get("sentence") not in earlier["sentence"] for x in e.get("incidents", [])):
        faults.append("the earlier incidents are %s with %s counted" % (earlier["standing"], e.get("count")))
    silent = case["patient_id"] is None
    candour, serious = _row(case, "candour"), _row(case, "serious incident report")
    if silent is not bool(worked["framework_silent_sentence"]):
        faults.append("the person is %sa patient and the read %s the framework silent" % (
            "not " if silent else "", "calls" if worked["framework_silent_sentence"] else "does not call"))
    for r in (candour, serious):
        if (r["standing"] == "rules silent") is not silent:
            faults.append("the %s is %s for %s" % (r["item"], r["standing"], case["person"]))
        elif silent and r["sentence"] != worked["framework_silent_sentence"]:
            faults.append("the %s is rules silent without the system's sentence that the framework is silent" % r["item"])
    actual = case["actuality"] == "actual"
    if candour["standing"] in RUNNING + ("met",) and not actual:
        faults.append("the candour clock runs for a near miss")
    if candour["standing"] == "met" and not case["candour_conversation"]:
        faults.append("the candour clock is met with no conversation recorded")
    serious_incident = actual and not silent and any(x in SEVERE for x in _levels(case))
    if (serious["standing"] in RUNNING + ("met",)) is not serious_incident and serious["standing"] != "rules silent":
        faults.append("the serious incident report is %s and the levels recorded are %s" % (serious["standing"], _and(_levels(case))))
    if serious["standing"] == "met" and not case["board_report"]:
        faults.append("the serious incident report is met with no report recorded")
    if worked["candour"].get("standing") != candour["standing"] or worked["serious_incident"].get("standing") != serious["standing"]:
        faults.append("the clocks do not agree with their rows")
    return faults


def _flag_faults(case):
    """A flagged patient takes the last row, of their own; nobody else does."""
    faults, patient = [], _worked(case)["patient"] or {}
    flagged = [r for r in _rows(case) if r["standing"] == FLAG]
    extra = _rows(case)[len(POINTS):]
    if patient.get("flag_kind"):
        want = "%s %s" % (patient.get("id"), patient.get("flag_kind"))
        if len(extra) != 1 or extra != flagged or extra[0]["item"] != want or extra[0]["source"] != patient.get("id") \
                or extra[0]["rule"] != FLAG_RULE or str(patient.get("flag_reason")) not in extra[0]["sentence"]:
            faults.append("the register flags %s and the last row is not that patient's row of their own with the reason"
                          % patient.get("id"))
    elif extra or flagged:
        faults.append("the register flags nobody and the read gives a flag row")
    return faults


def checked_read(case, asked=""):
    """The read of the incident report's review case, held to the report asked for and to the parts the review is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the incident report did not come back as one incident review case. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the incident report that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["review_rows"] or not case["harm_by_reporter"]:
        raise SystemExit("The quality system gives no row or no harm level by the reporter for %s, so there is nothing to "
                         "review. %s" % (case["id"], NOTHING))
    faults = []
    for r in worked["review_rows"]:
        lacks = [k for k in ROW_KEYS if k not in r] if isinstance(r, dict) else list(ROW_KEYS)
        if lacks:
            faults.append("a row lacks %s" % ", ".join(lacks))
        elif r["standing"] not in MARKS:
            faults.append('the %s has the standing "%s", which is not one of: %s' % (r["item"], r["standing"], ", ".join(MARKS)))
        elif not _plain(r["item"]) or not _plain(r["sentence"]) or not _plain(r["source"]):
            faults.append("a row of %s has no point, sentence or source" % r["rule"])
    if not faults and tuple(r["item"] for r in worked["review_rows"][:len(POINTS)]) != POINTS:
        faults.append("the rows are %s and a review gives %s, then any flag" % (
            ", ".join(r["item"] for r in worked["review_rows"]), ", ".join(POINTS)))
    if not faults and any(r["rule"] not in RULES[r["item"]] for r in worked["review_rows"][:len(POINTS)]):
        faults.append("a row turns on a rule that is not its own")
    if not faults and worked["standing_by_row"] != {r["item"]: r["standing"] for r in worked["review_rows"]}:
        faults.append("the standing of each row is not the standing the read gives by row")
    if not faults:
        faults += _flag_faults(case) + _row_faults(case)
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks of the rows give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """Step 10 of the instructions: the first of the five that holds. The flag row changes nothing here."""
    marks = [r["standing"] for r in _rows(case)]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if _row(case, "serious incident report")["standing"] in RUNNING and not case["board_report"]:
        return SERIOUS
    if _row(case, "candour")["standing"] in RUNNING and not case["candour_conversation"]:
        return CANDOUR
    return CLOSE


def review_rows(case):
    """One row for each row the system gives, in its order. The Point is the system's item, what the records show is the
    system's sentence whole, the Rule and the Source are the system's, and the mark is its standing."""
    return [{"point": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]) or "-",
             "source": _plain(r["source"]) or "-", "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = _worked(case)
    p, place = worked["patient"], worked["place"]
    rep, rev = case["harm_by_reporter"], case["harm_by_reviewer"]
    who = "%s %s" % (p["id"], p["name"]) if p else worked["person"]
    lines = ["%s: %s; %s %s; %s; %s; reported by %s; status: %s." % (
        case["id"], who, place.get("id"), place.get("name"), case["category"], case["actuality"], worked["reporter"],
        case["status"])]
    record = _of_record(case)
    lines.append("Harm: %s by the reporter %s; %s%s." % (rep.get("level"), worked["reporter"], (
        "%s by the reviewer %s" % (rev.get("level"), worked["reviewer"]) if rev else "the reviewer's level not yet recorded"),
        "; the level of record is %s, set by %s %s" % (record["level"], record["by"], record["name"]) if record else ""))
    points = ["%s%s (%s), %s: %s" % (r["item"][:1].upper(), r["item"][1:], r["rule"], r["standing"], _plain(r["sentence"]))
              for r in _rows(case) if r["item"] in CLOCKS and r["standing"] in RUNNING]
    if worked["harm_differ_sentence"]:
        points.append(worked["harm_differ_sentence"])
    if worked["framework_silent_sentence"]:
        points.append("%s (%s), rules silent: %s" % (_and(CLOCKS), _and([_row(case, c)["rule"] for c in CLOCKS]),
                                                     worked["framework_silent_sentence"]))
    said = " ".join(points)
    lines.append(said[0].upper() + said[1:] if said else NOTHING_OPEN)
    flagged = [r for r in _rows(case) if r["standing"] == FLAG]
    if flagged:
        lines.append(flagged[0]["sentence"])
    first = []
    if worked["framework_silent_sentence"]:
        first.append("the patient safety manager decides whether the candour duty and the Board report apply, where the "
                     "framework is silent")
    if worked["harm_differ_sentence"]:
        first.append("the patient safety manager sets the harm level of record")
    serious, candour = _row(case, "serious incident report"), _row(case, "candour")
    if serious["standing"] in RUNNING and not case["board_report"]:
        first.append("the patient safety manager sends the serious incident report (%s)" % serious["rule"])
    if candour["standing"] in RUNNING and not case["candour_conversation"]:
        first.append("the patient safety manager decides on the candour conversation (%s)" % candour["rule"])
    lines.append(DECIDES + (" First: %s." % "; ".join(first) if first else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_incident_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"incident_id": case["id"], "rows": review_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The quality system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "incident_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get("incident_id", case["id"]) != case["id"]:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the report before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. The report is unchanged, no harm level was set and nothing "
        "was sent." % draft["version"],
        "", "Draft incident review. For the patient safety manager. Not issued.", "",
        "| # | Point | What the records show | Rule | Source | Mark |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["point"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "Review incident report INC-9101."   prints the report id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_incident(" ".join(sys.argv[1:])))
