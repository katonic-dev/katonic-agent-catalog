"""Discharge Readiness Review, the code steps of the workflow. Plain Python, standard library only.

The organisation's inpatient system already does the whole of this job but the writing. One read of an admission's
discharge readiness gives the encounter as recorded and what the system worked out: the patient with any flag, the
ward, the consultant responsible, the admission written out, the length of stay, the sentence on the expected date of
discharge, each delay record with its source and sentence, the delay sentence, the register's flag with its sentence,
and one measure for each criterion DC-1 to DC-9 with its title, a standing in the words of the marks, a sentence and a
source. So code writes every row of the review and every line of its Summary from those fields and sentences, and the
workflow has no model step: a nursing note or a provider's record that a person wrote is already set in the system's
sentence and measured by the system, and nothing in the run must judge it.

find_encounter(message)         the one admission (encounter) id the message names, such as ENC-7101
checked_read(case, asked)       holds the read to the admission asked for and to the parts the review is written from, or stops
review_rows(case)               the rows of the table: DC-1 to DC-9, then a delay row and a flag row where they apply
save_body(case)                 the body of save_discharge_readiness: the encounter id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_discharge_readiness returns and saved what save_discharge_readiness returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ENCOUNTER = r"(?i)\bENC-\d+\b(?!-\d)"
AUTHOR = "Discharge Readiness Review (workflow form)"
NOTHING = "Nothing was saved."
CRITERIA = ("DC-1", "DC-2", "DC-3", "DC-4", "DC-5", "DC-6", "DC-7", "DC-8", "DC-9")
STANDINGS = ("met", "not met", "not needed", "disagree", "rules silent")
OPEN = ("not met", "disagree", "rules silent")
SILENT = "for the ward manager, the rules do not cover it"
DISAGREE = "for the ward manager, the records disagree"
STILL_OPEN = "for the ward manager, criteria still open"
MET_ALL = "for the consultant, every criterion met"
DELAY = "delay on record"
FLAG = "flag on record"
DELAY_OPENS = "Delay on record: "
NO_REASON = "No record gives a reason for the stay since, and none is named."
ON_THE_DAY = "The start is on the expected date of discharge, which meets the rule."
NEITHER = "neither is chosen"
READ_KEYS = ("id", "patient_id", "ward_id", "bed_id", "reason_for_admission", "consultant_responsible_id",
             "expected_discharge_on", "destination", "destination_in_words", "transport", "delay_records",
             "added_by_the_organisation")
WORKED_KEYS = ("patient", "ward", "consultant_responsible", "admitted_written_out", "length_of_stay_days",
               "days_to_expected_discharge", "expected_discharge_sentence", "delay_records", "delay_sentence", "flag",
               "criterion_measures", "standing_by_criterion")
MEASURE_KEYS = ("criterion", "title", "standing", "sentence", "source")
DECIDES = "The consultant decides discharge."
SETTLES = "The consultant decides discharge and the ward manager settles what is open."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_encounter(message):
    """The one admission id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (encounter_id: ENC-7101 or encounter_id ENC-7101), in the form as JSON ({"encounter_id": "ENC-7101"}), or with the
    field again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for encounter_id in re.findall(ENCOUNTER, str(message or "")):
        encounter_id = encounter_id.upper()
        if encounter_id not in found:
            found.append(encounter_id)
    if not found:
        raise SystemExit("The message names no admission. Give the admission's id, for example ENC-7101. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one admission, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _measures(case):
    return _worked(case)["criterion_measures"]


def _measure(case, criterion):
    return [m for m in _measures(case) if m["criterion"] == criterion][0]


def _measure_faults(case):
    """Each standing held to the record beside it, where the read gives the record."""
    faults, worked = [], _worked(case)
    edd = case["expected_discharge_on"]
    dc1 = _measure(case, "DC-1")
    by = (dc1.get("facts") or {}).get("by")
    if dc1["standing"] == "met" and by != case["consultant_responsible_id"]:
        faults.append("DC-1 is met by an entry of %s, who is not the consultant responsible" % by)
    if dc1["standing"] == "not met" and by and by == case["consultant_responsible_id"]:
        faults.append("DC-1 is not met with an entry by the consultant responsible")
    for m in _measures(case):
        if m["standing"] == "disagree" and NEITHER not in m["sentence"]:
            faults.append("%s is disagree without both records standing and neither chosen" % m["criterion"])
        if m["standing"] == "rules silent" and m["criterion"] != "DC-4":
            faults.append("%s is rules silent, and only the destination under DC-4 can be" % m["criterion"])
    dc4 = _measure(case, "DC-4")
    if (dc4["standing"] == "rules silent") is not (case["destination"] is None):
        faults.append("DC-4 is %s for the destination %s" % (dc4["standing"], case["destination"] or case["destination_in_words"]))
    start = (dc4.get("facts") or {}).get("starts_on")
    if start and (dc4["standing"] == "met") is not (start <= edd):
        faults.append("DC-4 is %s with a start on %s and the expected date of discharge on %s" % (dc4["standing"], start, edd))
    if start and start == edd and ON_THE_DAY not in dc4["sentence"]:
        faults.append("DC-4 starts on the expected date of discharge and its sentence does not say that meets the rule")
    transport = case["transport"] or {}
    dc3 = _measure(case, "DC-3")
    if transport.get("kind") == "booked" and (dc3["standing"] == "met") is not (str(transport.get("at"))[:10] <= edd):
        faults.append("DC-3 is %s with transport booked for %s and the expected date of discharge on %s" % (
            dc3["standing"], transport.get("at"), edd))
    flag = worked["flag"]
    dc6 = _measure(case, "DC-6")
    if (dc6["standing"] == "not needed") is not (not flag or flag.get("kind") != "safeguarding"):
        faults.append("DC-6 is %s and the register's flag is %s" % (dc6["standing"], (flag or {}).get("kind") or "none"))
    if flag and (flag.get("patient_id") != case["patient_id"] or not _plain(flag.get("sentence"))
                 or not _plain(flag.get("reason")) or flag.get("reason") not in flag.get("sentence")):
        faults.append("the flag is not the register's flag of %s with its reason in its sentence" % case["patient_id"])
    delays = worked["delay_records"]
    if len(delays) != len(case["delay_records"]):
        faults.append("the read gives %d delay records and the encounter holds %d" % (len(delays), len(case["delay_records"])))
    elif delays:
        if not worked["delay_sentence"].startswith(DELAY_OPENS) or any(
                not _plain(x.get("source")) or not _plain(x.get("sentence")) or x["sentence"] not in worked["delay_sentence"]
                for x in delays):
            faults.append("the delay sentence does not give each delay record with its source")
    elif worked["delay_sentence"].startswith(DELAY_OPENS):
        faults.append("the delay sentence names a delay and no record gives one")
    elif worked["days_to_expected_discharge"] < 0 and NO_REASON not in worked["delay_sentence"]:
        faults.append("the expected date of discharge has passed and the delay sentence does not say no record gives a reason")
    return faults


def checked_read(case, asked=""):
    """The read of the admission's discharge readiness, held to the admission asked for and to the parts the review is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the admission did not come back as one discharge readiness read. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the admission that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["criterion_measures"] or not (worked["patient"] or {}).get("id"):
        raise SystemExit("The inpatient system gives no measure or no patient for %s, so there is nothing to review. %s"
                         % (case["id"], NOTHING))
    faults = []
    for m in worked["criterion_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["criterion"], m["standing"], ", ".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("the measure of %s has no title, sentence or source" % m["criterion"])
    if not faults and tuple(m["criterion"] for m in worked["criterion_measures"]) != CRITERIA:
        faults.append("the measures are of %s and a review gives %s" % (
            ", ".join(m["criterion"] for m in worked["criterion_measures"]), ", ".join(CRITERIA)))
    if not faults and worked["standing_by_criterion"] != {m["criterion"]: m["standing"] for m in worked["criterion_measures"]}:
        faults.append("the standing of each criterion is not the standing of its measure")
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """Step 8 of the instructions: the first of the four that holds. A delay row or a flag row changes nothing here."""
    marks = [m["standing"] for m in _measures(case)]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if "not met" in marks:
        return STILL_OPEN
    return MET_ALL


def review_rows(case):
    """One row for each criterion, DC-1 to DC-9: the criterion's id and title, the system's sentence whole, its source
    and its standing. Then one delay row where a record gives a reason, and one row of its own for a flagged patient."""
    worked = _worked(case)
    rows = [{"criterion": _plain("%s %s" % (m["criterion"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]
    if worked["delay_records"]:
        sources = []
        for x in worked["delay_records"]:
            if _plain(x["source"]) not in sources:
                sources.append(_plain(x["source"]))
        rows.append({"criterion": "Delay", "what_the_records_show": _plain(worked["delay_sentence"]),
                     "source": "; ".join(sources), "mark": DELAY})
    flag = worked["flag"]
    if flag:
        rows.append({"criterion": _plain("%s %s flag" % (flag["patient_id"], flag.get("name") or worked["patient"].get("name"))),
                     "what_the_records_show": _plain(flag["sentence"]), "source": flag["patient_id"], "mark": FLAG})
    return rows


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = _worked(case)
    p, ward = worked["patient"], worked["ward"]
    destination = case["destination"] or case["destination_in_words"]
    lines = ["%s: %s %s; %s %s, %s; consultant responsible %s; admitted %s, reason for admission: %s; destination: %s." % (
        case["id"], p["id"], p.get("name"), ward.get("id"), ward.get("name"), case["bed_id"], worked["consultant_responsible"],
        worked["admitted_written_out"], case["reason_for_admission"], destination)]
    stay = "Length of stay: %s days." % worked["length_of_stay_days"]
    if worked["delay_sentence"].startswith(worked["expected_discharge_sentence"]):
        lines.append("%s %s" % (stay, worked["delay_sentence"]))
    else:
        lines.append("%s %s %s" % (stay, worked["expected_discharge_sentence"], worked["delay_sentence"]))
    points = ["%s %s, %s: %s" % (m["criterion"], m["title"], m["standing"], _plain(m["sentence"]))
              for m in _measures(case) if m["standing"] in OPEN]
    lines.append(" ".join(points) if points else "Every criterion is met or not needed, by the system's measure.")
    if worked["flag"]:
        lines.append(worked["flag"]["sentence"])
    first = []
    for m in _measures(case):
        if m["standing"] == "rules silent":
            first.append("the ward manager decides how %s %s is dealt with where the rules are silent" % (m["criterion"], m["title"]))
        elif m["standing"] == "disagree":
            first.append("the ward manager settles the two records of %s %s" % (m["criterion"], m["title"]))
    settles = SETTLES if _proposal(case) != MET_ALL else DECIDES
    lines.append(settles + (" First: %s." % "; ".join(first) if first else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_discharge_readiness, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"encounter_id": case["id"], "rows": review_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The inpatient system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "encounter_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get("encounter_id", case["id"]) != case["id"]:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the admission before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. The admission is unchanged." % draft["version"],
        "", "Draft discharge readiness review. For the ward manager. Not issued.", "",
        "| # | Criterion | What the records show | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["criterion"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py readiness.json                                  prints the body of the save
    # python step.py "Review discharge readiness for admission ENC-7101."   prints the admission id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_encounter(" ".join(sys.argv[1:])))
