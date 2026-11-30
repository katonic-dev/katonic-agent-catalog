"""Citizen Case Triage, the code steps of the workflow. Plain Python, standard library only.

The authority's case system already does the whole of this job but the writing. One read of the request for triage
gives the request as received with its service definition, and what the system worked out: each attribute given or
not with its value, the required attributes the request lacks with a sentence, each routing rule that matches with
its team, service level, due date and reason, the rules set aside, the routing sentence, the due date with its
sentence, the day the clock counts from with its sentence, every other open request from the same resident or at the
same premises with its sentence and mark, the duplicates of open requests, and the resident's vulnerability flag with
the registry's reason. So code writes every row of the triage and every line of the summary from those fields and
sentences, and the workflow has no model step.

find_request_id(message)       the one service request id in the message
checked_read(case, asked_for)  holds the read to the request asked for, or stops
triage_rows(case)              the rows of the table, in the order the instructions set
proposal(case)                 the one proposal, the first of the instructions' list that holds
save_body(case)                the fields of save_request_triage: rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_request_triage returns and saved what save_request_triage returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bREQ-\d{4}\b"
AUTHOR = "Citizen Case Triage (workflow form)"
NOTHING = "Nothing was prepared or saved."
NO_RULE = "for the team leader, no rule matches"
TWO_RULES = "for the case officer, two rules match"
DUPLICATE = "for the case officer, a duplicate of an open request"
MISSING = "back to the resident for missing details"
ONE_ROUTE = "for the case officer, one route"
READ_KEYS = ("id", "service_code", "service_name", "address_id", "resident_id", "status", "added_by_the_authority")
WORKED_KEYS = ("stage", "received_written_out", "address", "attributes_measured", "required_attributes_missing",
               "attributes_sentence", "routing_rules_matched", "routing_sentence", "due_written_out", "due_sentence",
               "clock_sentence", "open_requests_same_resident_or_premises", "open_requests_sentence",
               "duplicates_of_open_requests", "vulnerability", "vulnerability_sentence", "resident")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _days(n):
    return "%s working day%s" % (n, "" if n == 1 else "s")


def find_request_id(message):
    """The one service request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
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
    missing = [k for k in READ_KEYS if k not in case]
    missing += [k for k in WORKED_KEYS if k not in (case.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the triage is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    return case


def _routes(case):
    return case["added_by_the_authority"]["routing_rules_matched"]


def _rule_words(rule):
    """One matching rule as the system gives it: id, team, service level, due date, and the system's reason."""
    return "%s, %s, %s, due %s: %s" % (rule["rule"], rule["agency_responsible"], _days(rule["service_level_working_days"]),
                                       rule["due_written_out"], rule["why"])


def proposal(case):
    """The first of the instructions' list that holds. A vulnerable resident changes nothing here."""
    worked = case["added_by_the_authority"]
    routes = _routes(case)
    if not routes:
        return NO_RULE
    if len(routes) > 1:
        return TWO_RULES
    if worked["duplicates_of_open_requests"]:
        return DUPLICATE
    if worked["required_attributes_missing"]:
        return MISSING
    return ONE_ROUTE


def _row(finding, shows, source, mark):
    return {"finding": _plain(finding), "what_the_record_shows": _plain(shows) or "-", "source": _plain(source) or "-", "mark": mark}


def triage_rows(case):
    """Every row of the table, from the system's fields and sentences, in the order of the instructions' steps."""
    worked = case["added_by_the_authority"]
    rows = []
    # 1. Required attributes: the system's sentence, then each attribute given with its value as the system writes it.
    given = ["%s %s" % (a["description"], a["value"]) for a in worked["attributes_measured"] if a.get("given")]
    rows.append(_row("Required attributes", "; ".join([worked["attributes_sentence"].rstrip(".")] + given),
                     case["id"], "missing" if worked["required_attributes_missing"] else "met"))
    # 2. Routing rule: the routing sentence, each rule that matches, then the sentence on the service level and due date.
    routes = _routes(case)
    shows = [worked["routing_sentence"]] + [_rule_words(r) for r in routes] + [worked["due_sentence"]]
    mark = "rules silent" if not routes else "disagree" if len(routes) > 1 else "met"
    rows.append(_row("Routing rule", " ".join(s if s.endswith(".") else s + "." for s in shows),
                     "; ".join(r["rule"] for r in routes) or case["id"], mark))
    # 3. Clock: the system's sentence on the day the clock counts from, with the due date or that it cannot be told.
    due = worked["due_written_out"]
    rows.append(_row("Clock", worked["clock_sentence"] + (" The due date cannot be told." if due == "cannot be told"
                                                          else " Due %s." % due), case["id"], "recorded"))
    # 4. Each other open request in the system's order, or one row that says there is none.
    others = worked["open_requests_same_resident_or_premises"]
    for o in others:
        rows.append(_row("Open request " + o["id"], o["sentence"], o["id"], "worth a look"))
    if not others:
        rows.append(_row("Open requests", worked["open_requests_sentence"], case["id"], "nothing found"))
    # 5. A resident with the registry's vulnerability flag, in a row of its own.
    flag = worked["vulnerability"]
    if flag:
        rows.append(_row("Vulnerable resident", worked["vulnerability_sentence"], flag["resident_id"], "recorded"))
    return rows


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    resident = worked["resident"] or {"id": case["resident_id"], "name": ""}
    address = worked["address"] or {"id": case["address_id"], "address": case.get("address", "")}
    lines = ["%s, %s (%s), from %s %s at %s, %s, received %s; %s, %s." % (
        case["id"], case["service_name"], case["service_code"], resident["id"], resident["name"], address["id"],
        address["address"], worked["received_written_out"], case["status"], worked["stage"])]
    routes = _routes(case)
    if not routes:
        found = worked["routing_sentence"] + " The service level and the due date cannot be told."
    elif len(routes) > 1:
        found = worked["routing_sentence"] + " " + "; ".join("%s, %s, due %s" % (r["rule"], r["agency_responsible"], r["due_written_out"])
                                                           for r in routes) + "; neither is chosen."
    else:
        r = routes[0]
        found = worked["routing_sentence"] + " %s, %s, due %s." % (r["rule"], r["agency_responsible"], r["due_written_out"])
    if worked["required_attributes_missing"]:
        found += " " + worked["attributes_sentence"]
    others = worked["open_requests_same_resident_or_premises"]
    if others:
        found += " Other open requests: " + "; ".join("%s, %s" % (o["id"], o["mark_worked_out"]) for o in others) + "."
    lines.append(found)
    if worked["vulnerability"]:
        lines.append(worked["vulnerability_sentence"])
    lines.append({NO_RULE: "The team leader decides who takes the request.",
                  TWO_RULES: "The case officer decides which team takes the request.",
                  DUPLICATE: "The case officer decides whether to join it to the open request at the same premises.",
                  MISSING: "The case officer decides whether to ask the resident for the missing details.",
                  ONE_ROUTE: "The case officer routes the request."}[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_request_triage, each given to the Tool step as its own argument."""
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
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "request_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved triage of %s, version %s, does not hold the triage that was built. No reply was written. "
                         "Read the triages on the request before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the triage is saved as a draft. The request is unchanged." % draft["version"],
        "", "Draft case triage. For the case officer. Not issued.", "",
        "| # | Finding | What the record shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["finding"], r["what_the_record_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names REQ-6101"    prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
