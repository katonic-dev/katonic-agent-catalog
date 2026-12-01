"""Customer Context, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The support system's read gives every row of the context: the record, the rule, the
standing in the words of the marks and the system's sentence with every count, time due, date and contact, and then the
proposal its rules give. The chat form's instructions tell the model to judge no row again, to quote each sentence in full
and to give the system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_customer(message)         the one customer id in the message, and the one contact on the line if it names one
checked_rows(read, asked_for)  holds the system's rows to the customer that was read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_customer_context
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_customer_context returns and saved what save_customer_context returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CUSTOMER_ID = r"\bCUS-\d{3}\b"
CONTACT_ID = r"\bCNT-\d{4}\b"
AUTHOR = "Customer Context (workflow form)"
NOTHING = "Nothing was gathered or saved."
KINDS = ((r"Contacts, 90 days", "C", ("CX-1",)), (r"TKT-\d{4}", "T", ("CX-2",)), (r"ORD-\d{4}", "O", ("CX-3",)),
         (r"Promised update, TKT-\d{4}", "U", ("CX-4",)), (r"Complaint", "K", ("CX-5",)), (r"CMP-\d{4}", "M", ("CX-5",)),
         (r"Contact on the line", "L", ("CX-6", "CX-8")), (r"Preferred contact", "P", ("CX-7",)))
SHAPE = r"CT*O*U*(K|M+)L?P"   # the rules' order (CX-9): contacts, tickets, orders, promised updates, complaint, contact, preferred
MARKS = ("listed", "within", "passed", "on time", "late", "due", "overdue", "open", "met", "nothing found", "control point",
         "disagree", "rules silent")
ORDER = ((("rules silent",), "for the adviser, the rules do not cover it"),
         (("disagree",), "for the adviser, the records disagree"),
         (("control point",), "for the adviser, a control point first"),
         (("passed", "overdue"), "for the adviser: overdue promises and passed targets first"))
OTHERWISE = "for the adviser: context ready"
FIRST = ("passed", "overdue", "late", "due", "open", "control point", "disagree", "rules silent")   # rows the adviser reads first
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
CONTROL_WORDS = ("names the records only",)
DISAGREE_WORDS = ("Neither is chosen",)
HEADING = "Draft customer context. For the adviser. Not shared."
COLUMNS = "| # | Record | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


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


def find_customer(message):
    """The one customer id the message names, and the contact on the line where it names one, as
    {"customer_id": ..., "contact": ...}; the contact is empty where none is named. No customer id, two different
    customer ids or two different contacts stop the run."""
    customers = sorted(set(re.findall(CUSTOMER_ID, message or "")))
    contacts = sorted(set(re.findall(CONTACT_ID, message or "")))
    if len(customers) != 1:
        raise SystemExit("The message must name one customer by its id, for example CUS-000. It names %s. %s"
                         % (", ".join(customers) if customers else "none", NOTHING))
    if len(contacts) > 1:
        raise SystemExit("The message must name at most one contact on the line, for example CNT-0000. It names %s. %s"
                         % (", ".join(contacts), NOTHING))
    return {"customer_id": customers[0], "contact": contacts[0] if contacts else ""}


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def kind_of(item):
    """The letter of a row's kind, by the record it names, and the rules a row of that kind is measured by."""
    for pattern, letter, rules in KINDS:
        if re.fullmatch(pattern, str(item or "")):
            return letter, rules
    return "?", ()


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the customer that was read, and to the contact asked for. Returns the rows in the rules'
    order. Any fault stops the run before anything is saved. No figure is worked out here and no row is judged again: the
    code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not isinstance(read.get("customer"), dict) or not read["customer"].get("id") \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The customer was not read. %s" % NOTHING)
    cid, added = read["customer"]["id"], read["added_by_the_company"]
    asked = _loaded(asked_for) if asked_for else {}
    if asked and asked.get("customer_id") != cid:
        raise SystemExit("The message names %s and the customer that was read is %s. %s" % (asked.get("customer_id"), cid, NOTHING))
    if asked and (asked.get("contact") or None) != (read.get("contact_named") or None):
        raise SystemExit("The message names the contact %s and the read was made for %s. %s"
                         % (asked.get("contact") or "none", read.get("contact_named") or "none", NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (cid, NOTHING))
    faults = []
    letters = "".join(kind_of(r.get("item") if isinstance(r, dict) else None)[0] for r in rows)
    if not re.fullmatch(SHAPE, letters) or ("L" in letters) != bool(read.get("contact_named")):
        faults.append("the rows are not one for each record in the rules' order")
    tickets = {r.get("item") for r in rows if isinstance(r, dict) and kind_of(r.get("item"))[0] == "T"}
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        letter, rules = kind_of(row.get("item"))
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        elif rules and row.get("rule") not in rules:
            faults.append("the row %s is measured by %s, which is not its rule" % (name, row.get("rule")))
        if letter == "U" and name.split(", ")[-1] not in tickets:
            faults.append("the row %s names a ticket that has no row of its own" % name)
        if row.get("standing") == "control point" and not any(w in str(row.get("sentence")) for w in CONTROL_WORDS):
            faults.append("the control point row %s does not say that it names the records only" % name)
        if row.get("standing") == "disagree" and not any(w in str(row.get("sentence")) for w in DISAGREE_WORDS):
            faults.append("the row %s marked disagree does not say that neither record is chosen" % name)
    counts = added.get("contacts_in_90_days") or {}
    first = rows[0] if isinstance(rows[0], dict) else {}
    if not counts or any("%s %s" % (k, v) not in str(first.get("sentence")) for k, v in counts.items()):
        faults.append("the row of contacts does not give the count of each channel the read gives")
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's context of customer %s does not hang together: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return rows


def first_line(rows):
    """The line the adviser reads first: each row to act on, with its mark, in the rules' order; empty where none is."""
    first = ["%s %s" % (_plain(r["item"]), r["standing"]) for r in rows if r["standing"] in FIRST]
    return ("First for the adviser: %s." % "; ".join(first)) if first else ""


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, what to read first, the control
    points, who decides."""
    added, customer, profile = read["added_by_the_company"], read["customer"], read.get("service_profile") or {}
    out = ["Customer context of %s %s (%s), %s; authorised contacts %s; preferred contact %s, as %s names."
           % (customer["id"], customer.get("name"), profile.get("tier") or "no tier held",
              ("contact on the line " + read["contact_named"]) if read.get("contact_named") else "no contact on the line named",
              ", ".join(profile.get("authorised_contacts") or []) or "none held", profile.get("preferred_contact_id"),
              profile.get("id")),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    if first_line(rows):
        out.append(first_line(rows))
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The adviser decides what to say%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def save_body(read, asked_for=""):
    """The body of save_customer_context: one row for each row the system gives, with its record, sentence, rule and
    mark as given, the system's proposal, the summary, the contact on the line and the line the adviser reads first."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"record": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR,
            "contact_id": read.get("contact_named") or "", "context": first_line(rows)}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    cid = read["customer"]["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or saved.get("id") != "CTX-" + cid \
                or draft.get("customer_id") != cid:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the contexts saved for the customer before relying on any of them."
                             % (cid, draft["version"]))
        return ("Saved: version %s of the customer context is saved as a draft. Nothing was shared and nothing was changed."
                % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The support system did not say that the context of customer %s was saved. No reply was written." % cid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the customer."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                                          prints the body of the save
    # python step.py "Gather the context for CUS-000, contact CNT-0000."   prints the customer and the contact
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(json.dumps(find_customer(" ".join(sys.argv[1:]))))
