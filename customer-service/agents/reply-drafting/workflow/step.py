"""Reply Drafting, the code steps of the workflow form. Plain Python, standard library only.

The support system's read gives every row of the reply check: the check, the rule, the standing in the words of the
marks and the system's sentence, and the proposal its rules give. What it does not give is the reply itself. One model
step writes the words of the reply to the customer's latest message from what was read; code holds those words to the
records and to what a reply may say, puts the greeting and the sign-off round them, and writes the rest:

find_ticket_id(message)              the one ticket id in the message
checked_rows(read, asked_for)        holds the system's rows to the ticket and to the order of RD-9, or stops
prepare(read, asked_for)             the question for the model: the latest message, what the records show, what to cite
check_answer(read, answer, asked)    holds the model's words to the read, or stops; gives the whole reply
save_body(read, answer, asked_for)   the body of save_reply_draft
render_reply(read, answer, saved)    the reply, in the shape the chat form's instructions set

read is what get_reply_context returns, answer what the model step returns and saved what save_reply_draft returns. A
function that cannot go on stops with plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

TICKET_ID = r"\bTKT-\d{4}\b"
AUTHOR = "Reply Drafting (workflow form)"
NOTHING = "Nothing was drafted or saved."
MARKS = ("within", "passed", "met", "found", "current", "not current", "pending", "open", "nothing found",
         "does not apply", "control point", "disagree", "rules silent")
RULES = ("RD-1", "RD-6", "RD-2", "RD-7", "RD-3", "RD-4", "RD-5", "RD-8")   # the order of RD-9
ITEMS = {"RD-1": r"Reply due", "RD-6": r"Writer", "RD-2": r"Order(?: ORD-\d+)?", "RD-7": r"Delivery records",
         "RD-3": r"KB-\d+|Articles", "RD-4": r"Refund or credit|RFD-\d+", "RD-5": r"Open promise", "RD-8": r"What is asked"}
NEEDED = ("RD-1", "RD-6", "RD-2", "RD-3", "RD-4")
ORDER = ((("rules silent",), "for the adviser, the rules do not cover it"),
         (("disagree",), "for the adviser, the records disagree"),
         (("control point",), "for the adviser, a control point first"),
         (("pending", "open"), "for the adviser: a decision is needed before the reply"))
OTHERWISE = "for the adviser: reply ready to check and send"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft reply. For the adviser. Not sent."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
REPLY_HEADING = "Reply"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."
WRITER = re.compile(r"^(CNT-\d+) (.+?)(?:, an authorised contact| is not an authorised contact)")
IDS = r"\b[A-Z]{2,4}-\d+\b"
SHORT_DATE = r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}\b"
TIME = r"\b\d{1,2}:\d{2}\b"
MONEY = r"(?:\b(?:USD|OSM|EUR|GBP)\s?\d|[$£€]\s?\d)"
NO_PROMISE = (r"\b(?:we (?:will|shall|can|are going to) (?:now )?(?:refund|credit|compensate|pay|replace|reimburse)\w*|"
              r"will be (?:refunded|credited|paid|compensated|replaced|reimbursed)|(?:refund|credit|replacement) (?:is|has been|was) "
              r"approved|we accept|we agree to|guarantee\w*|compensation (?:of|will|is))\b")
REPLY_LIMIT = 700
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


def find_ticket_id(message):
    """The one ticket id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(TICKET_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one ticket by its id, for example TKT-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def order_faults(rows):
    """What is wrong with the rows' names and order, as a list: each row's rule is one of RULES, in that order, its item
    is the one that rule gives, no item is there twice, and the rules every ticket with a latest message has are there."""
    rules = [r.get("rule") if isinstance(r, dict) else None for r in rows]
    items = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if any(rule not in RULES for rule in rules) or [RULES.index(x) for x in rules] != sorted(RULES.index(x) for x in rules) \
            or any(n not in rules for n in NEEDED) or len(set(items)) != len(items) \
            or not all(re.fullmatch(ITEMS[rule], str(item)) for rule, item in zip(rules, items)):
        return ["the rows are not the reply due, the writer, the order, the delivery records, each article, each refund or "
                "credit, each open promise and what is asked, each once and in that order"]
    return []


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the ticket that was read. Returns the rows in the system's order. Any fault stops the run
    before the model is asked. No figure is worked out here and no row is judged again: the code only checks that the
    read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The ticket was not read. %s" % NOTHING)
    tid, added = read["id"], read["added_by_the_company"]
    if asked_for and tid != asked_for:
        raise SystemExit("The message names %s and the ticket that was read is %s. %s" % (asked_for, tid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for ticket %s. %s" % (tid, NOTHING))
    faults = order_faults(rows)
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
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    proposal = added.get("proposal_the_rules_give")
    if proposal != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (proposal, proposal_of(marks)))
    current = [r.get("item") for r in rows if isinstance(r, dict) and r.get("rule") == "RD-3" and r.get("standing") == "current"]
    if current != list(added.get("articles_current") or []):
        faults.append("the articles marked current are not the articles the system says may be cited")
    if not isinstance(added.get("latest_message"), dict) or not _plain(added["latest_message"].get("text")):
        faults.append("the system gave no latest message from the customer")
    if faults:
        raise SystemExit("The system's reply check of ticket %s does not hang together: %s. %s" % (tid, "; ".join(faults), NOTHING))
    return rows


def marked(rows, *marks):
    return [r for r in rows if r["standing"] in marks]


def writer_of(rows):
    """The writer of the latest message, from the system's row: the contact's id and name, and whether authorised."""
    row = next(r for r in rows if r["rule"] == "RD-6")
    found = WRITER.match(_plain(row["sentence"]))
    return (found.group(1), found.group(2)) if found else ("", ""), row["standing"] != "control point"


def may_name(read, rows):
    """The ids the reply may name: the ticket and each current article, and, only where the writer is an authorised
    contact, the order, the delivery note and each refund or credit record the rows name."""
    allowed = {read["id"]} | {r["item"] for r in rows if r["rule"] == "RD-3" and r["standing"] == "current"}
    if writer_of(rows)[1]:
        for r in rows:
            if r["rule"] in ("RD-2", "RD-7", "RD-4"):
                allowed |= set(re.findall(IDS, r["item"] + " " + r["sentence"]))
    return allowed


def prepare(read, asked_for=""):
    """The question for the model, as one object: the customer's latest message, the writer, what the records show, the
    articles to cite and not to cite, and what the reply must do and may not give, each from the system's rows."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    (_, name), authorised = writer_of(rows)
    must, may_not = ["Answer the customer's latest message from what the records show, and from nothing else.",
                     "Cite each article to cite by its id, and no other article."], []
    for r in marked(rows, "open"):
        must.append("Speak to this open promise: %s" % _plain(r["sentence"]))
    if not authorised:
        may_not.append("Any account detail: the writer is not an authorised contact of the customer. Name no order, invoice, "
                       "delivery note, amount or balance, and say that account details go only to an authorised contact.")
    for r in marked(rows, "pending"):
        may_not.append("An amount of money, or that a refund or credit is approved: %s" % _plain(r["sentence"]))
    for r in marked(rows, "disagree"):
        may_not.append("Which delivery record is right, or the quantities they give: %s Say only that the records are being "
                       "checked." % _plain(r["sentence"]))
    for r in marked(rows, "rules silent"):
        may_not.append("Any answer on what is asked, yes or no: %s Say only that the request is passed on to a colleague who "
                       "will reply." % _plain(r["sentence"]))
    shown = [r for r in rows if r["rule"] not in ("RD-1", "RD-6", "RD-3") and (authorised or r["rule"] not in ("RD-2", "RD-7", "RD-4"))]
    return {
        "ticket_id": read["id"],
        "subject": _plain(read.get("subject")),
        "the_customers_latest_message": _plain(read["added_by_the_company"]["latest_message"]["text"]),
        "writer": name,
        "what_the_records_show": ["%s: %s" % (_plain(r["item"]), _plain(r["sentence"])) for r in shown],
        "articles_to_cite": [{"id": r["item"], "title": _plain(r["sentence"]).split(";")[0]} for r in rows
                             if r["rule"] == "RD-3" and r["standing"] == "current"],
        "articles_not_to_cite": [r["item"] for r in rows if r["rule"] == "RD-3" and r["standing"] == "not current"],
        "the_reply_must": must,
        "the_reply_may_not_give": may_not,
    }


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "reply" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or "reply" not in answer:
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a field named reply. %s" % NOTHING)
    return answer


def reply_faults(read, rows, raw):
    """What is wrong with the model's words, as a list. Code cannot tell whether the reply is true or kind. It checks the
    shape, that every id, date, time and figure is one the read gives, and what a reply may not say."""
    text = _plain(raw)
    if not text:
        return ["the reply is empty"]
    known = " ".join([_plain(r["sentence"]) for r in rows] + [_plain(read["added_by_the_company"]["latest_message"]["text"])])
    faults = []
    if "\n" in str(raw).strip() or len(text) > REPLY_LIMIT:
        faults.append("the reply is not one paragraph of at most %d characters" % REPLY_LIMIT)
    if text.lower().startswith(("dear", "hello", "hi ")) or "regards" in text.lower():
        faults.append("the reply holds a greeting or a sign-off, and code writes those")
    if re.search(r"[_\[\]{}]", text) or re.search(r"\d{4}-\d{2}-\d{2}", text):
        faults.append("the reply holds an underscore, a bracket or a date as the system stores it")
    current = [r["item"] for r in rows if r["rule"] == "RD-3" and r["standing"] == "current"]
    stale = [r["item"] for r in rows if r["rule"] == "RD-3" and r["standing"] != "current"]
    named = set(re.findall(IDS, text))
    if named & set(stale):
        faults.append("the reply cites an article that is not current (%s)" % ", ".join(sorted(named & set(stale))))
    if named - may_name(read, rows) - set(stale):
        faults.append("the reply names an id it may not name (%s)" % ", ".join(sorted(named - may_name(read, rows) - set(stale))))
    if [a for a in current if a not in named]:
        faults.append("the reply does not cite %s" % ", ".join(a for a in current if a not in named))
    if re.search(MONEY, text):
        faults.append("the reply gives an amount of money")
    rest = re.sub(IDS, " ", text)
    for found in re.findall(SHORT_DATE, rest) + re.findall(TIME, rest):
        if found not in known:
            faults.append("the reply gives a date or a time the records do not give (%s)" % found)
    rest = re.sub(SHORT_DATE + "|" + TIME, " ", rest)
    figures = sorted(set(re.findall(r"\d+(?:[.,]\d+)*", rest)) - set(re.findall(r"\d+(?:[.,]\d+)*", re.sub(IDS, " ", known))))
    if figures:
        faults.append("the reply gives a figure the records do not give (%s)" % ", ".join(figures))
    said = sorted({m.lower() for m in re.findall(NO_PROMISE, text, re.I)})
    if said:
        faults.append("the reply promises what only a person decides (%s)" % ", ".join(said))
    if marked(rows, "pending") and re.search(r"\bapproved\b", text, re.I):
        faults.append("the reply speaks of an approval while a refund or credit is pending")
    for r in marked(rows, "disagree"):
        for n in sorted(set(re.findall(r"(\d+) (?:delivered|received)", r["sentence"]))):
            if re.search(r"\b%s\b" % n, rest):
                faults.append("the reply gives a quantity the records disagree on (%s)" % n)
    return faults


def check_answer(read, answer, asked_for=""):
    """Hold the model's answer to the ticket that was read. Returns the whole reply: the greeting, the model's words and
    the sign-off. Any fault stops the run before anything is saved."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    answer = parse_answer(answer)
    faults = []
    if answer.get("ticket_id") != read["id"]:
        faults.append("it names ticket %s and the ticket read is %s" % (answer.get("ticket_id"), read["id"]))
    faults += reply_faults(read, rows, answer.get("reply"))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    (_, name), _ = writer_of(rows)
    return "Dear %s, %s Kind regards, Tarnwell Group customer service (ticket %s)." % (name or "customer", _plain(answer["reply"]), read["id"])


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the ticket, the rows by mark, the control points, who sends."""
    added = read["added_by_the_company"]
    out = ["Ticket %s, %s; customer %s; priority %s; owner %s."
           % (read["id"], _plain(read.get("subject")), read.get("customer_id"), read.get("priority"), read.get("owner_id")),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The adviser who owns the ticket edits and sends the reply from the service desk's own tool%s."
               % ((", after settling first: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, answer, asked_for=""):
    """The body of save_reply_draft: one row for each row the system gives, with its check, sentence, rule and mark as
    given, the system's proposal, the summary and the reply."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    reply = check_answer(read, answer, asked_for)
    return {"rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "reply": reply, "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    tid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("rows", "proposal", "reply")] != [body[k] for k in ("rows", "proposal", "reply")]:
            raise SystemExit("The saved draft for ticket %s, version %s, does not hold the rows, the proposal and the reply that "
                             "were checked. No reply was written. Read the reply drafts saved on the ticket before relying on "
                             "any of them." % (tid, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The support system did not say that the reply for ticket %s was saved. No reply was written." % tid)


def render_reply(read, answer, saved):
    """The reply in the chat form's shape. Every row is the system's; the reply under its heading is the one saved."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read, answer)
    rows = checked_rows(read)
    draft = saved_draft(read, saved, body)
    line = WAITS if draft is None else ("Saved: version %s of the reply is saved as a draft, with the reply. Nothing was "
                                        "sent." % draft["version"])
    out = ["Summary"] + summary_lines(read, rows) + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", REPLY_HEADING, "", body["reply"], "", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                         prints the question for the model
    # python step.py read.json answer.json             prints the body of the save
    # python step.py "a message that names TKT-4121"   prints the ticket id
    if len(sys.argv) >= 2 and sys.argv[1].endswith(".json"):
        read = json.load(open(sys.argv[1], encoding="utf-8"))
        if len(sys.argv) == 3:
            print(json.dumps(save_body(read, json.load(open(sys.argv[2], encoding="utf-8"))), indent=1))
        else:
            print(json.dumps(prepare(read), indent=1))
    else:
        print(find_ticket_id(" ".join(sys.argv[1:])))
