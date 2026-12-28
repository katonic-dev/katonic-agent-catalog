"""Citizen Case Triage, the code steps of the workflow. Plain Python, standard library only.

A resident's message arrives in their own words. No system reads it: the triage reader, a published model agent with
read tools of the case system, finds who sent it, the matters it raises, the details each gives and lacks, any sign of
danger or of a vulnerable resident, and any open request it repeats or follows. Its answer is one JSON object. These
functions are the controls around it: they check the answer against the message as read before anything is saved, put
the route question to the case system, which works out every rule, team and due date, choose the proposal, and write the
reply.

find_message_id(message)                              the one inbound message id in the message
read_answer(text)                                     the agent's reply as one JSON object, or stop
checked_message(message_read, asked)                  holds the read of the message to the one asked for, or stops
answer_faults(answer, message_read, services)         the answer held to the message and the services, and its faults
check_answer(answer, message_read, services, asked)   holds every part of the answer to the message and the services
first_check(answer, message_read, services, asked)    the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, message_read, services, asked)
                                                      the answer the rest of the graph uses: the first where it passed,
                                                      else the second, held to the same check, or stop
route_question(checked)                               the arguments of the route operation, from the checked answer
draft_body(checked, routes)                           the arguments of the save: rows, proposal, summary, author
render_reply(message_read, body, saved)               the reply, once the system says the draft was saved

message_read is what get_inbound_message returns, services what list_services returns, routes what
work_out_message_routes returns and saved what save_message_triage returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the triage reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

MESSAGE_ID = r"\bMSG-\d{4}\b"
ID = r"\b(?:MSG|RES|PRM|REQ|BUS)-\d{4}\b|\bRR-\d\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Citizen Case Triage (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft triage of an inbound message. For the case officer. Not routed."
SENDER_MARKS = ("sender found", "sender not told apart", "sender not found")
FINDING_MARKS = SENDER_MARKS + ("matter", "detail given", "detail missing", "sign of danger", "vulnerable, in the words",
                                "vulnerable, registry flag", "duplicate of an open request",
                                "follow-up of an open request", "for another body", "instruction in the message",
                                "nothing found")
QUOTED_MARKS = ("matter", "detail given", "sign of danger", "vulnerable, in the words", "for another body",
                "instruction in the message", "duplicate of an open request", "follow-up of an open request")
DANGER = "for the duty officer now, a sign of danger"
ANOTHER_BODY = "for the team leader, a matter for another body"
NO_RULE = "for the team leader, no rule matches"
TWO_RULES = "for the case officer, two rules match"
DUPLICATE = "for the case officer, a duplicate of an open request"
FOLLOW_UP = "for the case officer, a follow-up of an open request"
MISSING = "back to the resident for missing details"
ONE_ROUTE = "for the case officer, one route"
QUOTE_ENDS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _ids(text):
    return [x.upper() for x in re.findall(ID, str(text or ""), re.I)]


def find_message_id(message):
    """The one inbound message id the message names, by one pattern from anywhere in it: a typed sentence, the bare id,
    the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(MESSAGE_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one inbound message by its id, for example MSG-7101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The triage reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The triage reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The triage reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def message_words(message_read):
    """The parts of the message a quote may come from: the sender as written, the subject and the text."""
    sender = message_read.get("sender_as_written") or {}
    parts = [sender.get("name"), sender.get("address"), sender.get("phone"), sender.get("email"),
             message_read.get("subject"), message_read.get("text")]
    return [_plain(x) for x in parts if x]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_is_in(message_read, quote):
    """A quote is in the message when one part holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = list(message_words(message_read))
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def checked_message(message_read, asked_for=""):
    """The read of the message, held to the message asked for. A read that is not one message, or is another message,
    stops the run: a second reading cannot mend it."""
    message_read = _loaded(message_read)
    if not isinstance(message_read, dict) or not message_read.get("id"):
        raise SystemExit("The read of the inbound message did not come back as one message. %s" % NOTHING)
    if asked_for and message_read["id"] != asked_for:
        raise SystemExit("The message names %s and the message that was read is %s. %s" % (asked_for, message_read["id"],
                                                                                         NOTHING))
    return message_read


def answer_faults(answer, message_read, services):
    """The agent's answer held to the message as read and to the services the case system holds. Gives the checked
    answer and the list of faults, each a short sentence: an answer that is not one JSON object, a mark off the list,
    an id that is not well formed, a missing part, a quote that is not in the message, a figure in a finding found
    nowhere, a service the system does not hold. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    message_read, services = _loaded(message_read), _loaded(services)
    mid = message_read["id"]
    codes = {s["service_code"]: s for s in (services or {}).get("items", [])}
    faults = []
    if str(answer.get("message", mid)).upper() != mid:
        faults.append("the answer is about %s, not %s" % (answer.get("message"), mid))
    matters, findings = answer.get("matters"), answer.get("findings")
    if not isinstance(matters, list) or not matters:
        faults.append("the answer names no matter")
        matters = []
    if not isinstance(findings, list) or not findings:
        faults.append("the answer has no finding")
        findings = []
    checked_matters = []
    for n, m in enumerate(matters, start=1):
        m = m if isinstance(m, dict) else {}
        service = _plain(m.get("service")).upper()
        premises = _plain(m.get("premises")).upper()
        details = m.get("details") if isinstance(m.get("details"), dict) else {}
        if m.get("matter") not in (n, str(n)):
            faults.append("matter %d is numbered %s" % (n, m.get("matter")))
        if service and service not in codes:
            faults.append("matter %d names the service %s, which the case system does not hold" % (n, service))
        if premises and not re.fullmatch(r"PRM-\d{4}", premises):
            faults.append("matter %d names the premises %s, which is not a premises id" % (n, premises))
        allowed = {a["code"] for a in codes.get(service, {}).get("attributes", [])}
        for code in details:
            if code not in allowed:
                faults.append("matter %d gives the detail %s, which is not a detail of %s" % (n, code, service or "no service"))
        checked_matters.append({"matter": n, "service": service, "premises": premises, "details": details})
    rows = []
    for k, f in enumerate(findings, start=1):
        f = f if isinstance(f, dict) else {}
        mark, finding, quote = _plain(f.get("mark")).lower(), _plain(f.get("finding")), _plain(f.get("quote"))
        source = _plain(f.get("source")) or "-"
        try:
            matter = int(f.get("matter", 0))
        except (TypeError, ValueError):
            matter = -1
        detail = _plain(f.get("detail"))
        if mark not in FINDING_MARKS:
            faults.append("finding %d has the mark %r, which is not on the list" % (k, f.get("mark")))
        if not finding:
            faults.append("finding %d says nothing" % k)
        if not 0 <= matter <= len(checked_matters):
            faults.append("finding %d is about matter %s, which the answer does not name" % (k, f.get("matter")))
        tokens = [t for t in re.split(r"[,;\s]+", source) if t and t != "-"]
        for token in tokens:
            if not re.fullmatch(ID, token.upper()):
                faults.append("finding %d cites %s, which is not a well formed id" % (k, token))
        if quote and not quote_is_in(message_read, quote):
            faults.append("the quote of finding %d is not in %s: %r" % (k, mid, quote))
        if mark in QUOTED_MARKS and not quote:
            faults.append("finding %d is marked %s and quotes no words" % (k, mark))
        said = re.sub(ID, " ", finding, flags=re.I)
        where = " ".join([quote, source] + message_words(message_read))
        for figure in re.findall(FIGURE, said):
            if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(figure), where):
                faults.append("finding %d gives the figure %s, which is found nowhere in the message" % (k, figure))
        if mark in ("detail given", "detail missing") and 1 <= matter <= len(checked_matters):
            details = checked_matters[matter - 1]["details"]
            if not detail:
                faults.append("finding %d is marked %s and names no detail" % (k, mark))
            elif mark == "detail given" and detail not in details:
                faults.append("finding %d gives the detail %s, which matter %d does not hold" % (k, detail, matter))
            elif mark == "detail missing" and detail in details:
                faults.append("finding %d says %s is missing, and matter %d gives it" % (k, detail, matter))
        rows.append({"matter": matter, "mark": mark, "detail": detail, "finding": finding, "quote": quote,
                     "source": ", ".join(t.upper() for t in tokens) or "-"})
    senders = [r for r in rows if r["mark"] in SENDER_MARKS]
    if len(senders) != 1:
        faults.append("the answer must have one finding on who sent the message, and it has %d" % len(senders))
    else:
        people = [i for i in _ids(senders[0]["source"]) if i.startswith("RES-")]
        wanted = {"sender found": len(people) == 1, "sender not told apart": len(people) >= 2,
                  "sender not found": not people}
        if not wanted[senders[0]["mark"]]:
            faults.append("the finding marked %s cites %d resident(s)" % (senders[0]["mark"], len(people)))
    for m in checked_matters:
        if not any(r["mark"] == "matter" and r["matter"] == m["matter"] for r in rows):
            faults.append("matter %d has no finding marked matter" % m["matter"])
    return {"message": mid, "matters": checked_matters, "findings": rows}, faults


def check_answer(answer, message_read, services, asked_for="", again=False):
    """The agent's answer held to the message as read and to the services, strictly. Every fault is named in one
    sentence and the run stops. again says that the answer is the one of the second reading."""
    message_read = checked_message(message_read, asked_for)
    checked, faults = answer_faults(answer, message_read, services)
    if faults:
        raise SystemExit("The triage reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(mid):
    """The message the triage reader was handed, word for word, as the agent step gives it."""
    return "Triage inbound message %s." % mid


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def first_check(answer, message_read, services, asked_for=""):
    """The first check of the triage reader's answer. It runs the whole check and stops only where the read of the
    message is wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    message_read = checked_message(message_read, asked_for)
    _, faults = answer_faults(answer, message_read, services)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(message_read["id"]), answer, faults)}


def final_answer(first, second, message_read, services, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    message_read = checked_message(message_read, asked_for)
    checked, faults = answer_faults(first, message_read, services)
    if not faults:
        return checked
    return check_answer(second, message_read, services, asked_for, again=True)


def route_question(checked):
    """The arguments of work_out_message_routes, from the checked answer: the sender, each matter with its service,
    premises, details and the open request it repeats or follows, and every other id the answer cites."""
    checked = _loaded(checked)
    rows = checked["findings"]
    sender = [r for r in rows if r["mark"] in SENDER_MARKS][0]
    people = [i for i in _ids(sender["source"]) if i.startswith("RES-")]
    matters = []
    for m in checked["matters"]:
        related = [i for r in rows if r["matter"] == m["matter"] and r["mark"] in ("duplicate of an open request",
                                                                                     "follow-up of an open request")
                   for i in _ids(r["source"]) if i.startswith("REQ-")]
        matters.append({"service_code": m["service"] or None, "premises_id": m["premises"] or None,
                        "details": m["details"], "related_request_id": related[0] if related else None})
    cited = []
    for r in rows:
        for i in _ids(r["source"]):
            if not i.startswith("MSG-") and i not in cited:
                cited.append(i)
    return {"message_id": checked["message"],
            "resident_id": people[0] if sender["mark"] == "sender found" else None,
            "sender_candidates": people if sender["mark"] == "sender not told apart" else [],
            "matters": matters, "cited_ids": cited}


def _route_row(m):
    rules = [r["rule"] for r in m.get("routes") or []]
    finding = " ".join(_plain(x) for x in (m.get("routing_sentence"), m.get("due_sentence")) if x)
    return {"matter": m["matter"], "mark": m["outcome"], "finding": finding, "quote": "",
            "source": ", ".join(rules) or "-"}


def proposal(rows, routes):
    """The first proposal that holds. A vulnerable resident is always shown and changes none."""
    marks = {r["mark"] for r in rows}
    outcomes = {m["outcome"] for m in routes["matters"]}
    if "sign of danger" in marks:
        return DANGER
    if "for another body" in marks:
        return ANOTHER_BODY
    if "no rule matches" in outcomes:
        return NO_RULE
    if "two rules match" in outcomes:
        return TWO_RULES
    if "duplicate of an open request" in marks:
        return DUPLICATE
    if "follow-up of an open request" in marks:
        return FOLLOW_UP
    if "detail missing" in marks or "sender not told apart" in marks or "route cannot be told" in outcomes:
        return MISSING
    return ONE_ROUTE


def draft_body(checked, routes):
    """The arguments of save_message_triage. The checked answer is held to what the case system worked out first: an id
    it does not hold, a value off a service's list, a request named that is not open, a count of missing details or a
    registry flag that is not the system's stops the run. Then the agent's findings in its own words, one row of the
    system's route for each matter, the proposal chosen by code and a summary in the system's sentences."""
    checked, routes = _loaded(checked), _loaded(routes)
    if routes.get("message_id") != checked["message"]:
        raise SystemExit("The routes worked out are for %s, not %s. %s" % (routes.get("message_id"), checked["message"],
                                                                            NOTHING))
    faults = []
    if routes.get("ids_not_held"):
        faults.append("the case system does not hold %s" % ", ".join(routes["ids_not_held"]))
    rows = checked["findings"]
    for m in routes["matters"]:
        n = m["matter"]
        if m.get("values_not_on_the_list"):
            faults.append("matter %d gives values not on the service's list: %s" % (n, "; ".join(m["values_not_on_the_list"])))
        if m.get("details_not_of_the_service"):
            faults.append("matter %d gives details not of the service: %s" % (n, "; ".join(m["details_not_of_the_service"])))
        related = m.get("related_request")
        if related and not related.get("open"):
            faults.append("matter %d names %s, which is %s and not open" % (n, related["id"], related.get("status")))
        said = [r for r in rows if r["matter"] == n and r["mark"] == "detail missing"]
        if len(said) != len(m.get("required_details_missing") or []):
            faults.append("matter %d: the system finds %s missing, the answer %d" % (
                n, ", ".join(m.get("required_details_missing") or []) or "nothing", len(said)))
    flagged = {p["resident_id"] for p in routes.get("sender") or [] if p.get("vulnerability_flag")}
    marked = {i for r in rows if r["mark"] == "vulnerable, registry flag" for i in _ids(r["source"]) if i.startswith("RES-")}
    if flagged != marked:
        faults.append("the registry flags %s and the answer marks %s" % (", ".join(sorted(flagged)) or "no one",
                                                                          ", ".join(sorted(marked)) or "no one"))
    if faults:
        raise SystemExit("The triage of %s is not saved: %s. %s" % (checked["message"], "; ".join(faults), NOTHING))
    saved_rows = [{k: r[k] for k in ("matter", "mark", "finding", "quote", "source")} for r in rows]
    saved_rows += [_route_row(m) for m in routes["matters"]]
    chosen = proposal(saved_rows, routes)
    summary = [_plain("%s: %s" % (checked["message"], routes["clock_sentence"]))]
    summary += [_plain(p["sentence"]) for p in routes.get("sender") or []]
    summary.append(_plain(routes["sentence"]))
    return {"message_id": checked["message"], "rows": saved_rows, "proposal": chosen, "summary": "\n".join(summary),
            "drafted_by": AUTHOR}


def render_reply(message_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    message_read, body, saved = _loaded(message_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the triage of %s was saved. No reply was written."
                         % message_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved triage of %s, version %s, does not hold the triage that was built. No reply was "
                         "written. Read the triages on the message before relying on any of them."
                         % (message_read.get("id"), draft["version"]))
    out =["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the triage is saved as a draft on %s. The message is unchanged and nothing is routed."
        % (draft["version"], message_read["id"]),
        "", HEADING, "", "| # | Matter | Finding | The resident's words | Source | Mark |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        matter = "Whole message" if r["matter"] == 0 else "Matter %d" % r["matter"]
        words = '"%s"' % _plain(r["quote"]) if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, matter, _cell(r["finding"]), words, _cell(r["source"]),
                                                         r["mark"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names MSG-7101"        prints the message id
    print(find_message_id(" ".join(sys.argv[1:])))
