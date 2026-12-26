"""Credentialing and Privileges Check, the code steps of the workflow. Plain Python, standard library only.

The organisation's quality system already does the whole of this job but the writing. One read of a credentialing
file's check gives the file as held and what the system worked out: the practitioner and any supervisor from the
register, their grants in the privileges register with whether each is held today, the end of the 90-day window, the
first day the logbook counts, one measure for each requirement in order (the first giving the privileges asked and the
request) with the rule, a standing in the words of the marks, a sentence and a source, the items within 90 days and the
proposal the rules give. So code writes every row of the check and every line of its Summary from those fields and
sentences, and the workflow has no model step: every sentence is the system's, not free text a person wrote that must
be judged.

find_file(message)              the one credentialing file id the message names, such as CRD-9301
checked_read(case, asked)       holds the read to the file asked for and to the parts the check is written from, or stops
check_rows(case)                the rows of the table: one for each measure the system gives, in its order
save_body(case)                 the body of save_credentialing_check: the file id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_credentialing_check returns and saved what save_credentialing_check returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

FILE = r"(?i)\bCRD-\d+\b(?!-\d)"
ISO_DAY = r"^(\d{4})-(\d{2})-(\d{2})$"
AUTHOR = "Credentialing and Privileges Check (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("met", "not met", "missing", "within 90 days", "recorded", "not a privilege", "does not apply", "disagree", "rules silent")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
SILENT = "for the medical staffing officer, the rules are silent"
DISAGREE = "for the medical staffing officer, the records disagree"
NOT_MET = "for the credentials committee, a requirement not met"
SEND = "back to the practitioner, documents to send"
MET_ALL = "for the credentials committee, every requirement met"
TO_THE_COMMITTEE = ("CP-1", "CP-5", "CP-7")
TO_THE_PRACTITIONER = ("CP-2", "CP-3", "CP-8")
SHORT = ("not met", "missing")
TRAINING_ROWS = 3
FIRST_ITEM = "the privileges asked"
CASES = "case numbers for "
NOT_COUNTED = "The mark does not count against the request."
NOT_A_PRIVILEGE = "no privilege was asked or granted for it"
NEITHER = "neither is chosen"
READ_KEYS = ("id", "practitioner_id", "request", "privileges_asked", "received_on", "state", "qualifications",
             "added_by_the_organisation")
WORKED_KEYS = ("day_of_the_check", "window_of_90_days_ends", "practitioner", "supervisor", "grants_in_the_privileges_register",
               "supervisor_grants", "requirement_measures", "within_90_days", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence", "source")
DECIDES = "The credentials committee decides privileges and the medical staffing officer prepares the file."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _day(iso):
    """A day the system gives as 2026-11-21, written as the system's sentences write a day: 21 Nov 2026. Nothing is
    counted; the figures are only written in another order."""
    found = re.match(ISO_DAY, str(iso or ""))
    if not found or not 1 <= int(found.group(2)) <= 12:
        raise SystemExit("The read gives the day %s, which is not a day. %s" % (iso, NOTHING))
    return "%d %s %s" % (int(found.group(3)), MONTHS[int(found.group(2)) - 1], found.group(1))


def find_file(message):
    """The one credentialing file id the message names, wherever it stands: alone, in a sentence, after the form's
    field id (file_id: CRD-9301 or file_id CRD-9301), in the form as JSON ({"file_id": "CRD-9301"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for file_id in re.findall(FILE, str(message or "")):
        file_id = file_id.upper()
        if file_id not in found:
            found.append(file_id)
    if not found:
        raise SystemExit("The message names no credentialing file. Give the file's id, for example CRD-9301. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one credentialing file, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _measures(case):
    return _worked(case)["requirement_measures"]


def _first_request(case):
    return case["request"] != "renewal"


def _expected_rules(case):
    """The rule of each measure, in the order the system gives them: the privileges asked, the registration, the
    indemnity, the three training certificates, the case numbers for each privilege asked, the qualifications, the
    supervised period and the references."""
    held = max(1, len(case["qualifications"]))
    return ["-", "CP-1", "CP-2"] + ["CP-3"] * TRAINING_ROWS + ["CP-5"] * len(case["privileges_asked"]) + ["CP-6"] * held \
        + ["CP-7", "CP-8"]


def _measure_faults(case):
    """Each standing held to the facts the system gives beside it."""
    faults, worked = [], _worked(case)
    measures = _measures(case)
    first = measures[0]
    if first["item"] != FIRST_ITEM or first["standing"] != "recorded":
        faults.append("the first measure is not the privileges asked, marked recorded")
    elif not _plain(first["sentence"]).lower().startswith(_plain(case["request"]).lower() + " of "):
        faults.append("the first measure does not give the request, %s" % case["request"])
    else:
        grants = worked["grants_in_the_privileges_register"]
        for code in case["privileges_asked"]:
            g = [x for x in grants if x.get("procedure_code") == code]
            said = ("(%s), granted to %s in the privileges register" % (code, g[0]["last_day_written_out"]) if g
                    else "(%s), not granted in the privileges register" % code)
            if said not in _plain(first["sentence"]):
                faults.append("the first measure does not give what the privileges register shows for %s" % code)
    if [m for m in measures[1:] if m["standing"] == "recorded"]:
        faults.append("a measure other than the first is marked recorded")
    cases = [m for m in measures if m["rule"] == "CP-5"]
    for code, m in zip(case["privileges_asked"], cases):
        facts = m.get("facts") or {}
        if facts.get("procedure_code") != code or not str(m["item"]).startswith(CASES) or not str(m["item"]).endswith("(%s)" % code):
            faults.append("the case numbers are not given for %s in the order asked" % code)
        elif m["standing"] in ("met", "not met") and ((m["standing"] == "met") is not (facts.get("difference", -1) >= 0)
                                                      or "%s cases" % facts.get("cases_in_window") not in m["sentence"]):
            faults.append("the case numbers for %s are %s with a difference of %s" % (code, m["standing"], facts.get("difference")))
    for m in measures:
        facts = m.get("facts") or {}
        if m["rule"] in ("CP-1", "CP-2", "CP-3") and "in_date" in facts:
            want = "not met" if facts["in_date"] is not True else ("within 90 days" if facts.get("within_90_days") is True else "met")
            if m["standing"] != want:
                faults.append("the %s is %s and its facts make it %s" % (m["item"], m["standing"], want))
        if m["standing"] == "disagree" and (m["rule"] != "CP-1" or NEITHER not in m["sentence"]):
            faults.append("the %s is disagree without both records standing and neither chosen" % m["item"])
    within = [m for m in measures if m["standing"] == "within 90 days"]
    if [m["item"] for m in within] != [x.get("item") for x in worked["within_90_days"]]:
        faults.append("the items within 90 days are %s and the measures marked within 90 days are %s" % (
            _and([str(x.get("item")) for x in worked["within_90_days"]]) if worked["within_90_days"] else "none",
            _and([m["item"] for m in within]) if within else "none"))
    else:
        for m, x in zip(within, worked["within_90_days"]):
            if x.get("expires_on_written_out") not in m["sentence"] or NOT_COUNTED not in _plain(m["sentence"]):
                faults.append("the %s is within 90 days and its sentence does not give the expiry and that the mark does not "
                              "count against the request" % m["item"])
    quals = [m for m in measures if m["rule"] == "CP-6"]
    if case["qualifications"]:
        names = [q.get("name") for q in case["qualifications"]]
        if [m["item"] for m in quals] != names or any(m["standing"] != "not a privilege" or NOT_A_PRIVILEGE not in m["sentence"]
                                                     for m in quals):
            faults.append("each qualification held is not recorded as not a privilege")
    elif [m["standing"] for m in quals] != ["does not apply"]:
        faults.append("no qualification is held and the qualifications are not marked does not apply")
    for m in measures:
        if m["rule"] in ("CP-7", "CP-8") and (m["standing"] == "does not apply") is _first_request(case):
            faults.append("the %s is %s for a %s" % (m["item"], m["standing"], case["request"]))
    supervised = [m for m in measures if m["rule"] == "CP-7"]
    if supervised and supervised[0]["standing"] == "met":
        sup = worked["supervisor"] or {}
        held = [g.get("procedure_code") for g in worked["supervisor_grants"] if g.get("held_today") is True]
        if not sup.get("id") or sup["id"] not in supervised[0]["sentence"] or any(c not in held for c in case["privileges_asked"]):
            faults.append("the supervised period is met and the supervisor does not hold each privilege asked today")
    return faults


def checked_read(case, asked=""):
    """The read of the file's check, held to the file asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the credentialing file did not come back as one credentialing check. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the credentialing file that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if case.get("decision"):
        raise SystemExit("%s %s" % (_plain(worked.get("decision_sentence") or "%s is decided." % case["id"]), NOTHING))
    if not worked["requirement_measures"] or not case["privileges_asked"] or not worked["practitioner"]:
        raise SystemExit("The quality system gives no measure, no privilege asked or no practitioner for %s, so there is "
                         "nothing to check. %s" % (case["id"], NOTHING))
    faults = []
    for m in worked["requirement_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["standing"] not in MARKS:
            faults.append('the %s has the standing "%s", which is not one of: %s' % (m["item"], m["standing"], ", ".join(MARKS)))
        elif not _plain(m["item"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("a measure of %s has no item, sentence or source" % m["rule"])
    if not faults and [m["rule"] for m in worked["requirement_measures"]] != _expected_rules(case):
        faults.append("the measures are of the rules %s and a file of this request gives %s" % (
            ", ".join(m["rule"] for m in worked["requirement_measures"]), ", ".join(_expected_rules(case))))
    if not faults:
        faults += _measure_faults(case)
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks of the rows give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """Step 9 of the instructions: the first of the five that holds. A row marked within 90 days changes nothing here."""
    measures = _measures(case)
    marks = [m["standing"] for m in measures]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if any(m["rule"] in TO_THE_COMMITTEE and m["standing"] in SHORT for m in measures):
        return NOT_MET
    if any(m["rule"] in TO_THE_PRACTITIONER and m["standing"] in SHORT for m in measures):
        return SEND
    return MET_ALL


def check_rows(case):
    """One row for each measure the system gives, in its order. The Requirement is the system's item, what the file
    shows is the system's sentence whole, the Rule and the Source are the system's, and the mark is its standing."""
    return [{"requirement": _plain(m["item"]), "what_the_file_shows": _plain(m["sentence"]), "rule": _plain(m["rule"]) or "-",
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]


def _privileges_said(case):
    """The privileges asked by name and procedure code, as the system names them in the rows of the case numbers."""
    cases = [m for m in _measures(case) if m["rule"] == "CP-5"]
    return _and([_plain(m["item"])[len(CASES):] for m in cases])


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = _worked(case)
    p = worked["practitioner"]
    lines = ["%s: %s %s, %s, %s; %s of %s; received %s; state: %s." % (
        case["id"], p["id"], p["name"], p.get("role"), p.get("specialty"), case["request"], _privileges_said(case),
        _day(case["received_on"]), case["state"])]
    points = ["%s, %s, %s: %s" % (m["rule"], m["item"], m["standing"], _plain(m["sentence"]))
              for m in _measures(case) if m["standing"] in ("not met", "missing", "disagree", "rules silent")]
    lines.append(" ".join(points) if points else "Every requirement is met, by the system's measure.")
    if worked["within_90_days"]:
        lines.append("Within 90 days, to %s: %s. %s" % (worked["window_of_90_days_ends"], "; ".join(
            "%s, expiring %s" % (x["item"], x["expires_on_written_out"]) for x in worked["within_90_days"]), NOT_COUNTED))
    first = []
    for m in _measures(case):
        if m["standing"] == "rules silent":
            first.append("the medical staffing officer decides how the file goes on where the rules are silent on the %s (%s)"
                         % (m["item"], m["rule"]))
        elif m["standing"] == "disagree":
            first.append("the medical staffing officer settles the two records of the %s (%s)" % (m["item"], m["rule"]))
        elif m["rule"] in TO_THE_PRACTITIONER and m["standing"] in SHORT:
            first.append("the medical staffing officer asks the practitioner for the documents to send for the %s (%s)"
                         % (m["item"], m["rule"]))
    lines.append(DECIDES + (" First: %s." % "; ".join(first) if first else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_credentialing_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"file_id": case["id"], "rows": check_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The quality system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "file_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get("file_id", case["id"]) != case["id"]:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks saved on the file before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the check is saved as a draft. The file is unchanged and nothing was granted or refused." % draft["version"],
        "", "Draft credentialing check. For the medical staffing officer. Not issued.", "",
        "| # | Requirement | What the file shows | Rule | Source | Mark |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["requirement"], r["what_the_file_shows"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py check.json                           prints the body of the save
    # python step.py "Check credentialing file CRD-9301."   prints the file id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_file(" ".join(sys.argv[1:])))
