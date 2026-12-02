"""Clinical Audit Sample Check, the code steps of the workflow. Plain Python, standard library only.

The organisation's quality system already does the whole of this job but the writing. One read of an audit sample's
check gives the sample as held and what the system worked out: the place by name, the days written out, the patients
with any flag, one result for each sampled record and standard with its sentence, for each standard the records by
result and the percentage against its target (or the percentage by each record, or the sentence that it cannot be
told), the rows of the table in order, a row of its own for each flagged patient, and the proposal the rules give. So
code writes every row of the check and every line of its Summary from those fields and sentences, and the workflow has
no model step: every sentence is the system's, not free text a person wrote that must be judged.

find_sample(message)            the one audit sample id the message names, such as AUD-9201
checked_read(case, asked)       holds the read to the sample asked for and to the parts the check is written from, or stops
check_rows(case)                the rows of the table: the system's rows in order, then a row for each flagged patient
save_body(case)                 the body of save_audit_check: the sample id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_audit_sample_check returns and saved what save_audit_check returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

SAMPLE = r"(?i)\bAUD-\d+\b(?!-\d)"
RECORD = r"^AUD-\d+-\d+ \(PAT-\d+\)$"
PERCENT = r"(\d+(?:\.\d+)?)% against (\d+)%"
BY_EACH = r"so the percentage is given by each: (.+?), against (\d+%)\."
AUTHOR = "Clinical Audit Sample Check (workflow form)"
NOTHING = "Nothing was saved."
RESULTS = ("compliant", "not compliant", "missing", "unclear", "not applicable", "disagree", "rules silent")
STANDINGS = ("target met", "target not met", "disagree", "rules silent", "not applicable")
FLAG_MARK = "recorded"
SILENT = "for the clinical audit lead, the standards are silent"
DISAGREE = "for the clinical audit lead, the records disagree"
NOT_FINAL = "back to the ward, a document not final"
BELOW = "for the clinical audit lead, a standard below target"
ON_TARGET = "for the clinical audit lead, every standard on or above target"
READ_KEYS = ("id", "audit", "standards", "location_id", "drawn_on", "ready_on", "state", "records", "added_by_the_organisation")
WORKED_KEYS = ("place", "drawn_on_written_out", "ready_on_written_out", "patients", "results", "standards", "table_rows",
               "flags", "proposal_the_rules_give")
RESULT_KEYS = ("record", "patient_id", "written", "standard", "result", "sentence")
FLAG_KEYS = ("item", "standing", "sentence", "source", "facts")
MAY_CHANGE = "may change"
CANNOT_BE_TOLD = "cannot be told"
DECIDES = "The clinical audit lead decides what the results mean."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_sample(message):
    """The one audit sample id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (sample_id: AUD-9201 or sample_id AUD-9201), in the form as JSON ({"sample_id": "AUD-9201"}), or with the field
    again after it. A sampled record's id (AUD-9201-3) is not a sample's id. An id given twice counts once. No id, or
    two different ones, stop the run before any read."""
    found = []
    for sample in re.findall(SAMPLE, str(message or "")):
        sample = sample.upper()
        if sample not in found:
            found.append(sample)
    if not found:
        raise SystemExit("The message names no audit sample. Give the sample's id, for example AUD-9201. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one audit sample, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _results_of(case, standard, result=None):
    return [x for x in _worked(case)["results"] if x["standard"] == standard and (result is None or x["result"] == result)]


def _flagged(case):
    """The patients the register flags, each once, in the order of the sampled records."""
    out, seen = [], []
    for p in _worked(case)["patients"]:
        if isinstance(p, dict) and p.get("flag_kind") and p["id"] not in seen:
            seen.append(p["id"])
            out.append(p)
    return out


def _expected_rows(case):
    """The rows of the table as the system's results and standards give them: per standard one row for each result
    that occurs, its records and the results' sentences in order, then the row of the standard's percentage."""
    rows = []
    for s in _worked(case)["standards"]:
        for result, records in s["records_by_result"].items():
            rows.append({"standard": s["standard"], "records": "; ".join(records), "mark": result,
                         "what_the_records_show": " ".join(x["sentence"] for x in _results_of(case, s["standard"], result))})
        rows.append({"standard": s["standard"], "records": "-", "mark": s["standing"], "what_the_records_show": s["sentence"]})
    return rows


def _standard_faults(case, s):
    sid, faults = s["standard"], []
    present = [r for r in RESULTS if _results_of(case, sid, r)]
    if sorted(s["records_by_result"]) != sorted(present):
        faults.append("%s groups the results %s and the results are %s" % (sid, ", ".join(s["records_by_result"]), ", ".join(present)))
    for result, records in s["records_by_result"].items():
        if records != [x["written"] for x in _results_of(case, sid, result)]:
            faults.append("%s lists the records %s as %s and the results do not" % (sid, "; ".join(records), result))
    standing, sentence = s["standing"], _plain(s["sentence"])
    if standing not in STANDINGS:
        faults.append('%s has the standing "%s", which is not one of: %s' % (sid, standing, ", ".join(STANDINGS)))
    elif standing in ("target met", "target not met"):
        found = re.search(PERCENT, sentence)
        if not found or s.get("percentage") is None or float(found.group(1)) != float(s["percentage"]) \
                or int(found.group(2)) != int(s["target_percent"]):
            faults.append("%s's sentence does not give its percentage against its target" % sid)
        elif (standing == "target met") is not (s.get("target_met") is True) \
                or (standing == "target met") is not (float(s["percentage"]) >= float(s["target_percent"])):
            faults.append("%s is %s with %s%% against %s%%" % (sid, standing, s["percentage"], s["target_percent"]))
        if _results_of(case, sid, "unclear") and MAY_CHANGE not in sentence:
            faults.append("%s holds an unclear result and its sentence does not say the percentage may change" % sid)
    elif standing == "disagree":
        if not _results_of(case, sid, "disagree") or not s.get("percentage_by_record") or not re.search(BY_EACH, sentence):
            faults.append("%s is disagree and does not give a percentage by each record" % sid)
        elif any(_plain(a.get("by")) not in sentence for a in s["percentage_by_record"]):
            faults.append("%s's sentence does not name each record it gives a percentage by" % sid)
    elif standing == "rules silent" and (not _results_of(case, sid, "rules silent") or CANNOT_BE_TOLD not in sentence):
        faults.append("%s is rules silent and its sentence does not say the percentage cannot be told" % sid)
    return faults


def checked_read(case, asked=""):
    """The read of the sample's check, held to the sample asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the audit sample did not come back as one audit sample check. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the audit sample that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["results"] or not worked["table_rows"]:
        raise SystemExit("The quality system gives no result for %s, so there is nothing to check. %s" % (case["id"], NOTHING))
    faults = []
    for x in worked["results"]:
        lacks = [k for k in RESULT_KEYS if k not in x] if isinstance(x, dict) else list(RESULT_KEYS)
        if lacks:
            faults.append("a result lacks %s" % ", ".join(lacks))
        elif x["result"] not in RESULTS:
            faults.append('%s on %s has the result "%s", which is not one of: %s' % (x["record"], x["standard"], x["result"],
                                                                                   ", ".join(RESULTS)))
        elif not re.match(RECORD, str(x["written"])) or x["written"] != "%s (%s)" % (x["record"], x["patient_id"]):
            faults.append("%s is not written in full with its patient" % x["record"])
        elif x["standard"] not in case["standards"] or not _plain(x["sentence"]).startswith(x["written"] + ":"):
            faults.append("the result of %s on %s does not belong to the sample's standards or sentence" % (x["record"], x["standard"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    if [s.get("standard") for s in worked["standards"]] != list(case["standards"]):
        faults.append("the standards worked out are not the sample's standards %s" % ", ".join(case["standards"]))
    else:
        for s in worked["standards"]:
            faults += _standard_faults(case, s)
    keys = ("standard", "records", "mark", "what_the_records_show")
    if not faults and [{k: r.get(k) for k in keys} for r in worked["table_rows"]] != _expected_rows(case):
        faults.append("the rows of the table are not the results and percentages of each standard, in order")
    flagged = _flagged(case)
    flags = worked["flags"]
    if [f.get("item") if isinstance(f, dict) else None for f in flags] != ["%s %s" % (p["id"], p["flag_kind"]) for p in flagged]:
        faults.append("the flag rows are %s and the register flags %s" % (
            "; ".join(str(f.get("item") if isinstance(f, dict) else f) for f in flags) or "none",
            "; ".join("%s %s" % (p["id"], p["flag_kind"]) for p in flagged) or "none"))
    else:
        for f, p in zip(flags, flagged):
            lacks = [k for k in FLAG_KEYS if k not in f]
            if lacks or f["standing"] != FLAG_MARK or f["source"] != p["id"] or _plain(p.get("flag_reason")) not in _plain(f["sentence"]):
                faults.append("the flag row of %s is not the register's flag with its reason" % p["id"])
            elif not _record_of(case, p["id"]):
                faults.append("%s is flagged and has no sampled record" % p["id"])
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks of the rows give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """Step 8 of the instructions: the first of the five that holds. A flag row changes nothing here."""
    marks = [r["mark"] for r in _worked(case)["table_rows"]]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if "unclear" in marks:
        return NOT_FINAL
    if "target not met" in marks:
        return BELOW
    return ON_TARGET


def _record_of(case, patient_id):
    """The first sampled record of a patient, written in full with the patient."""
    for x in _worked(case)["results"]:
        if x["patient_id"] == patient_id:
            return x["written"]
    return None


def _named_by_disagree(case, standard):
    """The records the system names where two records disagree on a standard: the pharmacy system, and so on."""
    names = []
    for x in _results_of(case, standard, "disagree"):
        for by in (x.get("facts") or {}).get("results_by_record") or []:
            if by.get("recorded_in") and _plain(by["recorded_in"]) not in names:
                names.append(_plain(by["recorded_in"]))
    return names


def _row(standard, records, shows, source, mark):
    return {"standard": _plain(standard), "records": _plain(records) or "-", "what_the_records_show": _plain(shows),
            "source": _plain(source) or "-", "mark": mark}


def check_rows(case):
    """The system's rows of the table in its order, then one row of its own for each flagged patient. What the records
    show is the system's sentence whole, the mark is the system's, and the Source is the sample (and, where two records
    disagree, each record the system names)."""
    rows = []
    for r in _worked(case)["table_rows"]:
        source = [case["id"]] + (_named_by_disagree(case, r["standard"]) if r["mark"] == "disagree" else [])
        rows.append(_row(r["standard"], r["records"], r["what_the_records_show"], "; ".join(source), r["mark"]))
    for f, p in zip(_worked(case)["flags"], _flagged(case)):
        rows.append(_row(f["item"], _record_of(case, p["id"]), f["sentence"], f["source"], FLAG_MARK))
    return rows


def _percent_said(s):
    """A standard's percentage against its target, in the words of the system's own sentence."""
    sid, sentence = s["standard"], _plain(s["sentence"])
    if s["standing"] in ("target met", "target not met"):
        return "%s %s, %s" % (sid, re.search(PERCENT, sentence).group(0), s["standing"])
    if s["standing"] == "disagree":
        found = re.search(BY_EACH, sentence)
        return "%s by each record: %s, against %s" % (sid, found.group(1), found.group(2))
    if s["standing"] == "rules silent":
        return "%s's percentage cannot be told" % sid
    return "%s no percentage can be told, every record not applicable" % sid


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = _worked(case)
    ready = "marked ready %s" % worked["ready_on_written_out"] if case["ready_on"] else "not marked ready"
    lines = ["%s: %s, %s %s, drawn %s, %s; state: %s." % (case["id"], case["audit"], worked["place"]["id"], worked["place"]["name"],
                                                 worked["drawn_on_written_out"], ready, case["state"])]
    said = "; ".join(_percent_said(s) for s in worked["standards"]) + "."
    open_points = []
    for x in worked["results"]:
        if x["result"] == "unclear":
            open_points.append("%s unclear for %s, the only document not final, so the percentage may change" % (x["standard"], x["written"]))
        elif x["result"] == "disagree":
            open_points.append("%s disagree for %s, both records shown and neither chosen" % (x["standard"], x["written"]))
        elif x["result"] == "rules silent":
            open_points.append("%s rules silent for %s" % (x["standard"], x["written"]))
    lines.append(said + (" " + "; ".join(open_points) + "." if open_points else ""))
    flagged = _flagged(case)
    if flagged:
        lines.append("Flagged patient%s: %s. The flag changes no result and no proposal." % (
            "s" if len(flagged) > 1 else "",
            "; ".join("%s %s, %s: %s" % (p["id"], p["name"], p["flag_kind"], p["flag_reason"]) for p in flagged)))
    first = []
    for x in worked["results"]:
        if x["result"] == "unclear":
            first.append("the ward finishes the document that is not final for %s on %s" % (x["written"], x["standard"]))
        elif x["result"] == "disagree":
            first.append("the clinical audit lead settles the two records of %s on %s" % (x["written"], x["standard"]))
        elif x["result"] == "rules silent":
            first.append("the clinical audit lead decides %s for %s, where the standards are silent" % (x["standard"], x["written"]))
    lines.append(DECIDES + (" First: %s." % "; ".join(first) if first else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_audit_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"sample_id": case["id"], "rows": check_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The quality system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "sample_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get("sample_id", case["id"]) != case["id"]:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks saved on the sample before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the check is saved as a draft. The sample is unchanged and nothing was passed or failed." % draft["version"],
        "", "Draft audit check. For the clinical audit lead. Not issued.", "",
        "| # | Standard | Records | What the records show | Source | Mark |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["standard"], r["records"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py check.json                     prints the body of the save
    # python step.py "Check audit sample AUD-9201."   prints the sample id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_sample(" ".join(sys.argv[1:])))
