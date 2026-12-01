"""Complaint Response Drafting, the code steps of the workflow form. Plain Python, standard library only.

The support system's read gives every row of the complaint check: the check, the rule, the standing in the words of the
marks and the system's sentence, the timeline, the final response due, the referral wording of KB-31 and the proposal
its rules give. What it does not give is the customer's account of each point in the company's words. One model step
writes one sentence for each point raised; code holds those sentences to the records and to what a final response may
say, writes the response round them (the complaint, the date received, the remedy asked, the referral wording word for
word and the sign-off), and lets only a response ready to approve go on to the Approve step:

find_complaint_id(message)              the one complaint id in the message
checked_rows(read, asked_for)           holds the system's rows to the complaint and to the order of CM-9, or stops
prepare(read, asked_for)                the question for the model: the points raised and the records behind each
check_answer(read, answer, asked)       holds the model's sentences to the read, or stops; gives the final response
save_body(read, answer, asked_for)      the body of save_complaint_response
render_reply(read, answer, saved)       the reply, in the shape the chat form's instructions set
approval_body(read, answer, saved)      the body of send_complaint_response for the step after the approval, or a stop

read is what get_complaint_response returns, answer what the model step returns and saved what save_complaint_response
returns. A function that cannot go on stops with plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

COMPLAINT_ID = r"\bCMP-\d{4}\b"
AUTHOR = "Complaint Response Drafting (workflow form)"
NOTHING = "Nothing was drafted or saved."
MARKS = ("met", "not met", "listed", "found", "nothing found", "within", "above the limit", "does not apply",
         "control point", "disagree", "rules silent")
READY = "for the complaints handler: response ready to approve"
OVERDUE = "for the complaints handler: overdue, response ready to approve"
ABOVE = "for the customer service lead: the remedy is above the handler's limit"
ORDER = ((("rules silent",), "for the complaints handler, the rules do not cover it"),
         (("disagree",), "for the complaints handler, the records disagree"),
         (("control point",), "for the complaints handler, a control point first"),
         (("above the limit",), ABOVE))
TO_APPROVE = (READY, OVERDUE, ABOVE)   # the three proposals a final response is approved under
LEAD = "EMP-3043"   # the customer service lead, who approves a remedy above the handler's limit (spec/00, the people who decide)
SETTLE = ("control point", "disagree", "rules silent")   # marks a person settles before the response is approved
HEADING = "Draft complaint response. For the complaints handler. Not sent."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
RESPONSE_HEADING = "Final response"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."
IDS = r"\b[A-Z]{2,4}-\d+\b"
SHORT_DATE = r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}\b"
TIME = r"\b\d{1,2}:\d{2}\b"
MONEY = r"(?:\b(?:USD|OSM|EUR|GBP)\s?\d|[$£€]\s?\d)"
NOT_IN_A_RESPONSE = (r"\b(?:fault\w*|blam\w*|negligen\w*|liab\w*|legal\w*|solicitor\w*|lawyer\w*|court\w*|tribunal\w*|"
                     r"compensat\w*|refund\w*|credit\w*|goodwill|reimburs\w*|disciplin\w*|dismiss\w*|rude\w*|careless\w*|"
                     r"lazy|incompeten\w*|dishonest\w*|lied|lying|liar|uphold\w*|upheld|reject\w*)\b")
SENTENCE_LIMIT = 300
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
SIGN_OFF = "Customer service, Tarnwell Group."
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. On a cluster an MCP tool's output
    comes as {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def long_date(iso):
    """A date the system stores (2026-11-24 or 2026-11-24T10:00) as the system's own sentences write it: 24 Nov 2026."""
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)


def money(amount):
    return "USD {:,.2f}".format(amount)


def find_complaint_id(message):
    """The one complaint id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(COMPLAINT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one complaint by its id, for example CMP-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the rules give for these rows: the first group in ORDER among the marks, then overdue where the final
    response due date has passed, and otherwise ready to approve."""
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    due = [r for r in rows if isinstance(r, dict) and r.get("item") == "Final response due"]
    return OVERDUE if due and due[0].get("standing") == "not met" else READY


def expected_items(read):
    """The rows CM-9 orders, for this complaint: one row for each point raised, and the row About only where the complaint
    is about a vendor's staff."""
    points = ["Point %d" % n for n in range(1, len(read.get("points") or []) + 1)]
    about = ["About"] if read.get("about_vendor_id") else []
    return ["Acknowledgement", "Final response due", "Timeline"] + points + ["Remedy", "Handler"] + about + ["Referral"]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the complaint that was read. Returns the rows in the system's order. Any fault stops the
    run before the model is asked. No figure is worked out here and no row is judged again: the code only checks that the
    read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The complaint was not read. %s" % NOTHING)
    cid, added = read["id"], read["added_by_the_company"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the complaint that was read is %s. %s" % (asked_for, cid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for complaint %s. %s" % (cid, NOTHING))
    faults = []
    if [r.get("item") if isinstance(r, dict) else None for r in rows] != expected_items(read) or not read.get("points"):
        faults.append("the rows are not the acknowledgement, the final response due, the timeline, each point raised, the "
                      "remedy, the handler, any subcontractor and the referral, each once and in that order")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if row.get("standing") == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
    proposal = added.get("proposal_the_rules_give")
    if proposal != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (proposal, proposal_of(rows)))
    if "Meridia Trade Disputes Service" not in str(added.get("referral_wording")):
        faults.append("the system gave no referral wording")
    if not read.get("ticket_id") or not read.get("handler_id") or not read.get("received_at"):
        faults.append("the complaint names no ticket, no handler or no time of receipt")
    if faults:
        raise SystemExit("The system's complaint check of %s does not hang together: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return rows


def records_of(rows, held=True):
    """The records the point rows name, held or not held by the support system, as the system's sentences give them."""
    text = " ".join(_plain(r["sentence"]) for r in rows if str(r["item"]).startswith("Point "))
    return sorted(set(re.findall(r"\b([A-Z]{2,4}-\d+) held\b" if held else r"\b([A-Z]{2,4}-\d+) not held\b", text)))


def staff_names(rows):
    """The names of staff in the rows (the handler, and any person a row names by an employee id)."""
    text = " ".join(_plain(r["sentence"]) for r in rows)
    return sorted(set(re.findall(r"\bEMP-\d+ ([A-Z][a-z]+(?: [A-Z][a-z]+)+)", text)))


def prepare(read, asked_for=""):
    """The question for the model, as one object: each point raised with the records behind it, held or not, and what the
    sentences may and may not say."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    points = []
    for n, p in enumerate(read["points"], start=1):
        row = next(r for r in rows if r["item"] == "Point %d" % n)
        points.append({"number": n, "the_point_as_raised": _plain(p.get("point")),
                       "records_held": [x for x in p.get("records") or [] if re.search(r"\b%s held\b" % re.escape(x), row["sentence"])],
                       "records_not_held": [x for x in p.get("records") or [] if re.search(r"\b%s not held\b" % re.escape(x), row["sentence"])]})
    about = [r for r in rows if r["item"] == "About"]
    return {
        "complaint_id": read["id"],
        "ticket_id": read["ticket_id"],
        "points_raised": points,
        "about": _plain(about[0]["sentence"]) if about else "The complaint is about the company and its staff.",
        "each_sentence_must": ["Be one sentence, to the customer, that sets out the point as the records show it, in plain "
                               "words.", "Name a record only if it is held, and name no record that is not held."],
        "each_sentence_may_not_give": ["A remedy, a refund, a credit or any money: code writes the remedy.",
                                       "Blame, a fault, a motive, or a judgement of any person, member of staff or driver.",
                                       "The name of a member of staff, a date or a figure the points do not give, or "
                                       "anything on the law or a dispute service: code writes the referral."],
    }


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "points" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("points"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named points. %s" % NOTHING)
    return answer


def sentence_faults(read, rows, n, raw):
    """What is wrong with the model's sentence for point n, as a list. Code cannot tell whether the sentence is true or
    fair. It checks the shape, that every id, date and figure is one the read gives, and what a final response may not say."""
    text = _plain(raw)
    name = "the sentence for point %d" % n
    if not text:
        return ["%s is empty" % name]
    known = " ".join([_plain(p.get("point")) for p in read["points"]] + [_plain(r["sentence"]) for r in rows])
    faults = []
    if "\n" in str(raw).strip() or len(text) > SENTENCE_LIMIT:
        faults.append("%s is not one line of at most %d characters" % (name, SENTENCE_LIMIT))
    if re.search(r"[_\[\]{}]", text) or re.search(r"\d{4}-\d{2}-\d{2}", text):
        faults.append("%s holds an underscore, a bracket or a date as the system stores it" % name)
    named = set(re.findall(IDS, text))
    allowed = {read["id"], read["ticket_id"]} | set(records_of(rows))
    if named - allowed:
        faults.append("%s names an id it may not name (%s)" % (name, ", ".join(sorted(named - allowed))))
    if re.search(MONEY, text):
        faults.append("%s gives an amount of money" % name)
    rest = re.sub(IDS, " ", text)
    for found in re.findall(SHORT_DATE, rest) + re.findall(TIME, rest):
        if found not in known:
            faults.append("%s gives a date or a time the records do not give (%s)" % (name, found))
    rest = re.sub(SHORT_DATE + "|" + TIME, " ", rest)
    figures = sorted(set(re.findall(r"\d+(?:[.,]\d+)*", rest)) - set(re.findall(r"\d+(?:[.,]\d+)*", re.sub(IDS, " ", known))))
    if figures:
        faults.append("%s gives a figure the records do not give (%s)" % (name, ", ".join(figures)))
    said = sorted({m.lower() for m in re.findall(NOT_IN_A_RESPONSE, text, re.I)})
    if said:
        faults.append("%s holds words a final response may not hold (%s)" % (name, ", ".join(said)))
    if [x for x in staff_names(rows) if x.lower() in text.lower()]:
        faults.append("%s names a member of staff" % name)
    return faults


def check_answer(read, answer, asked_for=""):
    """Hold the model's answer to the complaint that was read. Returns the final response: the complaint and the date
    received, one sentence for each point, the remedy asked, the referral wording of KB-31 word for word, and the
    sign-off. Any fault stops the run before anything is saved."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    answer = parse_answer(answer)
    sentences = answer["points"]
    faults = []
    if answer.get("complaint_id") != read["id"]:
        faults.append("it names complaint %s and the complaint read is %s" % (answer.get("complaint_id"), read["id"]))
    if len(sentences) != len(read["points"]):
        faults.append("it gives %d sentences for %d points raised" % (len(sentences), len(read["points"])))
    for n, sentence in enumerate(sentences, start=1):
        faults += sentence_faults(read, rows, n, sentence)
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    remedy = read.get("remedy") or {}
    if remedy.get("kind") == "goodwill credit":
        offer = " A goodwill credit of %s, as you asked, is offered with this response." % money(remedy["amount"])
    elif remedy.get("kind") not in (None, "none"):
        offer = " Your request for a %s is checked under our refund rules, and we will write to you about it separately." % _plain(remedy["kind"])
    else:
        offer = ""
    points = " ".join(_plain(s).rstrip(".") + "." for s in sentences)
    return ("Final response to your complaint %s, received on %s. %s%s %s %s"
            % (read["id"], long_date(read["received_at"]), points, offer,
               _plain(read["added_by_the_company"]["referral_wording"]), SIGN_OFF))


def approver_of(read, proposal):
    """Who approves the final response: the customer service lead where the remedy is above the handler's limit, and
    otherwise the complaints handler named on the complaint."""
    return LEAD if proposal == ABOVE else read["handler_id"]


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the complaint, the rows by mark, the control points, who approves."""
    added = read["added_by_the_company"]
    proposal = added["proposal_the_rules_give"]
    out = ["Complaint %s on %s; customer %s; received %s; handler %s."
           % (read["id"], read["ticket_id"], read.get("customer_id"), long_date(read["received_at"]), read["handler_id"]),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    if proposal in TO_APPROVE:
        out.append("The final response is drafted for %s to approve; it is recorded as sent only after approval, in the "
                   "approver's name." % approver_of(read, proposal))
    else:
        out.append("The final response is drafted and is not for approval until settled: %s."
                   % "; ".join(r["item"] for r in rows if r["standing"] in SETTLE))
    return out


def save_body(read, answer, asked_for=""):
    """The body of save_complaint_response: one row for each row the system gives, with its check, sentence, rule and
    mark as given, the system's proposal, the summary and the final response."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    response = check_answer(read, answer, asked_for)
    return {"rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "response": response, "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    cid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("rows", "proposal", "response")] != [body[k] for k in ("rows", "proposal", "response")]:
            raise SystemExit("The saved draft for complaint %s, version %s, does not hold the rows, the proposal and the final "
                             "response that were checked. No reply was written. Read the complaint responses saved on the "
                             "complaint before relying on any of them." % (cid, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The support system did not say that the response to complaint %s was saved. No reply was written." % cid)


def render_reply(read, answer, saved):
    """The reply in the chat form's shape. Every row is the system's; the final response under its heading is the one
    saved."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read, answer)
    rows = checked_rows(read)
    draft = saved_draft(read, saved, body)
    line = WAITS if draft is None else ("Saved: version %s of the complaint response is saved as a draft, with the final "
                                        "response. Nothing was sent." % draft["version"])
    out = ["Summary"] + summary_lines(read, rows) + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", RESPONSE_HEADING, "", body["response"], "", "Proposal: " + body["proposal"]]
    return "\n".join(out)


def approval_body(read, answer, saved):
    """The body of send_complaint_response, for the step after the approval. Only a saved draft whose proposal is one of
    the three ready to approve goes on to the Approve step. Any other run stops here, and its stop text is the reply
    itself, so the caller reads the same reply either way. The approver is the complaints handler named on the
    complaint, or the customer service lead where the remedy is above the handler's limit: the one person the system
    records the response as sent for."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read, answer)
    draft = saved_draft(read, saved, body)
    if draft is None or body["proposal"] not in TO_APPROVE or not body["response"]:
        raise SystemExit(render_reply(read, answer, saved))
    return {"sent_by": approver_of(read, body["proposal"]), "version": draft["version"]}


if __name__ == "__main__":
    # python step.py read.json                         prints the question for the model
    # python step.py read.json answer.json             prints the body of the save
    # python step.py "a message that names CMP-4701"   prints the complaint id
    if len(sys.argv) >= 2 and sys.argv[1].endswith(".json"):
        read = json.load(open(sys.argv[1], encoding="utf-8"))
        if len(sys.argv) == 3:
            print(json.dumps(save_body(read, json.load(open(sys.argv[2], encoding="utf-8"))), indent=1))
        else:
            print(json.dumps(prepare(read), indent=1))
    else:
        print(find_complaint_id(" ".join(sys.argv[1:])))
