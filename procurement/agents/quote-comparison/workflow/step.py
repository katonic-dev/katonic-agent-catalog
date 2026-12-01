"""Quote Comparison, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The procurement system's read gives every row of the comparison: the quote or check, the
rule, the standing in the words of the marks and the system's sentence, the proposal its rules give and, where an award
is drafted, the figures of the award notice. The chat form's instructions tell the model to judge no row again, to quote
each sentence in full, to give the system's proposal and to write the notice from the system's figures in a fixed
pattern. So nothing is left for a model to judge. The code here does the rest:

find_rfq_id(message)            the one request id in the message
checked_rows(read, asked_for)   holds the system's rows to the request and its quotes, or stops
award_notice(read)              the award notice, from the system's figures, where an award is drafted
save_body(read, asked_for)      the body of save_quote_comparison
render_reply(read, saved)       the reply, in the shape the chat form's instructions set
award_body(read, saved)         the body of record_award for the step after the category manager's approval, or a stop

read is what get_quote_comparison returns and saved what save_quote_comparison returns. A function that cannot go on
stops with plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

RFQ_ID = r"\bRFQ-\d{4}\b"
AUTHOR = "Quote Comparison (workflow form)"
NOTHING = "Nothing was compared or saved."
MARKS = ("scored", "highest score", "recommended", "not compliant", "control point", "reached", "not reached", "disagree",
         "rules silent")
AWARD = "for the category manager to approve, an award is drafted"
ORDER = ((("rules silent",), "for the category manager, the rules do not cover it"),
         (("disagree",), "for the category manager, the records disagree"),
         (("control point",), "for the category manager, a control point first"),
         (("not reached",), "back to the buyer, too few compliant quotes"))
OTHERWISE = AWARD
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
LAST_ROW = "Required number"
HEADING = "Draft quote comparison. For the category manager. Not issued."
COLUMNS = "| # | Quote or check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
NOTICE_HEADING = "The award notice"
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


def usd(amount):
    return "USD {:,.2f}".format(amount)


def units(quantity, unit):
    """40 tonnes, 1 tonne, 6 boxes."""
    head, _, rest = str(unit).partition(" ")
    if quantity != 1 and not head.endswith("s"):
        head += "es" if head.endswith(("x", "ch", "sh")) else "s"
    return "{:,} {}".format(quantity, head) + (" " + rest if rest else "")


def find_rfq_id(message):
    """The one request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(RFQ_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one request for quotation by its id, for example RFQ-7701. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the request and the quotes that were read. Returns the rows: one for each quote in the
    order received, then the required number. A request still open stops with the system's sentence. Any fault stops
    the run before anything is saved. No score is worked out here and no row is judged again."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The request for quotation was not read. %s" % NOTHING)
    rid = read["id"]
    if asked_for and rid != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, rid, NOTHING))
    if read.get("closed") is False:
        raise SystemExit("%s %s" % (_plain(read.get("sentence")) or "%s has not closed." % rid, NOTHING))
    added = read.get("added_by_the_company")
    rows = added.get("rule_measures") if isinstance(added, dict) else None
    quotes = read.get("quotes") or []
    if not isinstance(rows, list) or not rows or not quotes:
        raise SystemExit("The system gave no rows or no quote for request %s. %s" % (rid, NOTHING))
    faults = []
    names = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if len(names) != len(quotes) + 1 or names[-1] != LAST_ROW or not all(
            isinstance(n, str) and n.endswith(", " + str(q.get("id"))) for n, q in zip(names, quotes)):
        faults.append("the rows are not one for each quote in the order received and then the required number")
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
    figures, best = added.get("award_notice_figures"), added.get("highest_weighted") or {}
    recommended = [n for n, r in zip(names, rows) if isinstance(r, dict) and r.get("standing") == "recommended"]
    if proposal == AWARD:
        if not isinstance(figures, dict) or figures.get("quote_id") != best.get("quote_id") or len(recommended) != 1 \
                or not str(recommended[0]).endswith(", " + str(figures.get("quote_id"))):
            faults.append("an award is proposed and the quote recommended, the highest score and the notice's figures do not name one quote")
    elif figures or recommended:
        faults.append("no award is proposed and a quote is recommended or the notice's figures are given")
    if faults:
        raise SystemExit("The system's comparison of request %s does not hang together: %s. %s" % (rid, "; ".join(faults), NOTHING))
    return rows


def award_notice(read):
    """The award notice to the supplier, from the system's figures in a fixed pattern, or an empty text where no award is drafted."""
    f = read["added_by_the_company"].get("award_notice_figures")
    if not f:
        return ""
    bought = "; ".join("%s at %s a %s" % (units(x["quantity"], x["unit"]), usd(x["unit_price"]), x["unit"]) for x in f["lines"])
    terms = ["delivery within %s of the order" % units(f["lead_time_days"], "day")] if f.get("lead_time_days") else []
    terms += [_plain(x) for x in f.get("mandatory_requirements") or []]
    company = f["from"].split(", ")[0]
    return ("%s. %s. To %s (%s). Award of request for quotation %s: %s. Thank you for your quote %s, received on %s. "
            "We award this request to you at %s, for %s%s, as your quote states. Our buyer will send you the purchase order, "
            "which sets the terms of supply. Please do not deliver before you receive it. Category manager, %s."
            % (f["from"], f["dated_written_out"], f["vendor"], f["vendor_id"], read["id"], _plain(read.get("title")), f["quote_id"],
               f["received_on_written_out"], usd(f["total"]), bought, (", with " + " and ".join(terms)) if terms else "", company))


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the request, the rows by mark, the control points, the award or who decides."""
    added = read["added_by_the_company"]
    criteria = ", ".join("%s %s" % (c.get("criterion"), c.get("weight")) for c in read.get("criteria") or [])
    out = ["Request for quotation %s, %s, for %s; category manager %s; buyer %s; closed %s; %s compliant quotes needed; criteria %s."
           % (read["id"], _plain(read.get("title")), read.get("entity_id"), read.get("category_manager"), read.get("buyer"),
              added["closes_written_out"], added.get("compliant_quotes_needed"), criteria),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    f = added.get("award_notice_figures")
    if f:
        out.append("An award to %s (%s), %s, %s, is drafted with the award notice; the category manager approves an award before it "
                   "is recorded." % (f["vendor"], f["vendor_id"], f["quote_id"], usd(f["total"])))
    else:
        settle = [r["item"] for r in rows if r["standing"] in SETTLE]
        out.append("No award is drafted. The category manager named on the request decides%s."
                   % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_quote_comparison: one row for each row the system gives, with its quote or check, sentence, rule
    and mark as given, the system's proposal, the quote and notice where an award is drafted, and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    figures = read["added_by_the_company"].get("award_notice_figures")
    return {"rows": [{"quote_or_check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "award_quote_id": figures["quote_id"] if figures else "", "award_notice": award_notice(read),
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    rid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("rows", "proposal", "award_quote_id", "award_notice")] != \
                [body[k] for k in ("rows", "proposal", "award_quote_id", "award_notice")]:
            raise SystemExit("The saved draft for request %s, version %s, does not hold the rows, the proposal and the notice that were "
                             "checked. No reply was written. Read the comparisons saved on the request before relying on any of them."
                             % (rid, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The procurement system did not say that the comparison of request %s was saved. No reply was written." % rid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the request."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    draft = saved_draft(read, saved, body)
    line = WAITS if draft is None else "Saved: version %s of the quote comparison is saved as a draft%s. Nothing was awarded or sent." % (
        draft["version"], ", with the award notice" if body["award_notice"] else "")
    out = ["Summary"] + summary_lines(read, rows) + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    if body["award_notice"]:
        out += ["", NOTICE_HEADING, "", body["award_notice"]]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


def award_body(read, saved):
    """The body of record_award, for the step after the category manager's approval. Only a saved draft that holds an
    award goes on to the Approve step. Any other run stops here, and its stop text is the reply itself, so the caller
    reads the same reply either way. The name given is the category manager named on the request, the one person the
    system records an award for."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    draft = saved_draft(read, saved, body)
    if draft is None or body["proposal"] != AWARD:
        raise SystemExit(render_reply(read, saved))
    name = re.sub(r"\s*\([A-Z]+-\d+\)$", "", _plain(read.get("category_manager")))
    return {"awarded_by": name or read.get("category_manager_id"), "draft_version": draft["version"]}


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names RFQ-7701"   prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_rfq_id(" ".join(sys.argv[1:])))
