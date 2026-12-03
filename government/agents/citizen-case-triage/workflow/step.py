"""Citizen Case Triage, the code steps of the workflow. Plain Python, standard library only.

The authority's case system already does the whole of this job but the writing. One read of a service request for
triage gives each attribute measured with the required ones missing, every routing rule that matches with its team,
service level and due date, the rules set aside, the day the clock counts from, the other open requests from the same
resident or at the same premises with the system's mark for each, and the resident's vulnerability flag, each with the
system's own sentence. So code writes every row of the triage and every line of the summary from those fields and
sentences, and the workflow has no model step.

find_request_id(message)         the one service request id in the message
checked_read(case, asked_for)    holds the read to the request asked for, or stops
triage_rows(case)                the rows of the table, in the order the instructions set
proposal(case)                   the one proposal, by the first rule of the instructions that holds
save_body(case)                  the arguments of save_request_triage: the id, rows, proposal, summary, author
render_reply(case, saved)        the reply, in the shape the agent's instructions set

case is what get_request_triage returns and saved what save_request_triage returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bREQ-\d{4}\b"
AUTHOR = "Citizen Case Triage (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft case triage. For the case officer. Not issued."
ONE_ROUTE = "for the case officer, one route"
TWO_RULES = "for the case officer, two rules match"
NO_RULE = "for the team leader, no rule matches"
DUPLICATE = "for the case officer, a duplicate of an open request"
MISSING = "back to the resident for missing details"
READ_KEYS = ("id", "service_code", "service_name", "status", "address_id", "resident_id", "added_by_the_authority")
WORKED_KEYS = ("stage", "received_written_out", "address", "attributes_measured", "required_attributes_missing",
               "attributes_sentence", "routing_rules_matched", "routing_sentence", "due_date", "due_sentence",
               "clock_sentence", "open_requests_same_resident_or_premises", "open_requests_sentence",
               "duplicates_of_open_requests", "vulnerability", "vulnerability_sentence", "resident")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def find_request_id(message):
    """The one service request id the message names, by one pattern from anywhere in it: a typed sentence, the bare
    id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REQUEST_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one service request by its id, for example REQ-6101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the request for triage, held to the request asked for and to the parts the triage is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the service request did not come back as one request. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the triage is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    return case


def _row(finding, shows, source, mark):
    return {"finding": _plain(finding), "what_the_record_shows": _cell(shows), "source": _cell(source), "mark": mark}


def triage_rows(case):
    """Every row of the table, from the system's fields and sentences, in the order of the instructions."""
    worked = case["added_by_the_authority"]
    rows = []
    # 1. Required attributes.
    given = ["%s %s" % (a["description"], _plain(a["value"])) for a in worked["attributes_measured"] if a.get("given")]
    shows = "; ".join([_plain(worked["attributes_sentence"]).rstrip(".")] + given) + "."
    rows.append(_row("Required attributes", shows, case["id"], "missing" if worked["required_attributes_missing"] else "met"))
    # 2. Routing rule.
    rules = worked["routing_rules_matched"]
    parts = [_sentence(worked["routing_sentence"])]
    parts += ["The reason for %s: %s" % (r["rule"], _sentence(r.get("why", ""))) for r in rules]
    parts.append(_sentence(worked["due_sentence"]))
    mark = "rules silent" if not rules else "disagree" if len(rules) > 1 else "met"
    rows.append(_row("Routing rule", " ".join(parts), ", ".join(r["rule"] for r in rules) or case["id"], mark))
    # 3. Clock.
    due = ("Due %s." % worked["due_written_out"]) if worked["due_date"] else "The due date cannot be told."
    rows.append(_row("Clock", "%s %s" % (_sentence(worked["clock_sentence"]), due), case["id"], "recorded"))
    # 4. Other open requests.
    others = worked["open_requests_same_resident_or_premises"]
    for other in others:
        rows.append(_row("Open request %s" % other["id"], other["sentence"], other["id"], "worth a look"))
    if not others:
        rows.append(_row("Open requests", worked["open_requests_sentence"], case["id"], "nothing found"))
    # 5. A resident with the registry's vulnerability flag.
    if worked["vulnerability"]:
        rows.append(_row("Vulnerable resident", worked["vulnerability_sentence"], worked["vulnerability"]["resident_id"], "recorded"))
    return rows


def proposal(case):
    """The first of the instructions' five proposals that holds. A vulnerable resident changes none."""
    worked = case["added_by_the_authority"]
    rules = worked["routing_rules_matched"]
    if not rules:
        return NO_RULE
    if len(rules) > 1:
        return TWO_RULES
    if worked["duplicates_of_open_requests"]:
        return DUPLICATE
    if worked["required_attributes_missing"]:
        return MISSING
    return ONE_ROUTE


def summary_lines(case):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    resident, address = worked["resident"], worked["address"]
    lines = ["%s, %s (%s), from %s %s at %s, %s, received %s; %s and %s." % (
        case["id"], case["service_name"], case["service_code"], resident["id"], resident["name"], address["id"],
        address["address"], worked["received_written_out"], case["status"], worked["stage"])]
    rules = worked["routing_rules_matched"]
    shows = [_sentence(worked["routing_sentence"])]
    if len(rules) == 1:
        shows.append(_sentence(worked["due_sentence"]))
    elif len(rules) > 1:
        shows.append(_sentence("; ".join("%s, %s, due %s" % (r["rule"], r["agency_responsible"], r["due_written_out"]) for r in rules))
                     + " Neither is chosen.")
    else:
        shows.append(_sentence(worked["due_sentence"]))
    if worked["required_attributes_missing"]:
        shows.append(_sentence(worked["attributes_sentence"]))
    others = worked["open_requests_same_resident_or_premises"]
    if others:
        shows.append("Open from the same resident or at the same premises: %s." % "; ".join(
            "%s, %s" % (o["id"], o["mark_worked_out"]) for o in others))
    lines.append(" ".join(shows))
    if worked["vulnerability"]:
        lines.append(_sentence(worked["vulnerability_sentence"]))
    decides = {ONE_ROUTE: "The case officer routes the request.",
               TWO_RULES: "The case officer decides which of the two rules takes the request.",
               NO_RULE: "The team leader decides who takes the request.",
               DUPLICATE: "The case officer routes the request and decides whether it is the same matter as %s." % ", ".join(
                   worked["duplicates_of_open_requests"]),
               MISSING: "The case officer asks the resident for the details missing."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_request_triage: the request's id, which the tool puts in the path, then each field of the
    body by itself."""
    case = _loaded(case)
    return {"request_id": case["id"], "rows": triage_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the triage of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("request_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved triage of %s, version %s, does not hold the triage that was built. No reply was written. "
                         "Read the triages on the request before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the triage is saved as a draft. The request is unchanged." % draft["version"],
        "", HEADING, "", "| # | Finding | What the record shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["finding"], r["what_the_record_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names REQ-6101"        prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
