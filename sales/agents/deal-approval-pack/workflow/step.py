"""Deal Approval Pack, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The sales system's read gives every row of the deal approval: the check, the rule, the
standing in the words of the marks and the system's sentence, the proposal its rules give and, where a pack is drafted,
the figures of the pack. The chat form's instructions tell the model to judge no row again, to quote each sentence in
full, to give the system's proposal and to write the pack from the system's figures in a fixed pattern. So nothing is
left for a model to judge. The code here does the rest:

find_opportunity_id(message)   the one opportunity id in the message
checked_rows(read, asked_for)  holds the system's rows to the opportunity and to the rules' order, or stops
approval_pack(read)            the approval pack, from the system's figures, where a pack is drafted
save_body(read, asked_for)     the body of save_deal_approval_pack
render_reply(read, saved)      the reply, in the shape the chat form's instructions set
approval_body(read, saved)     the body of record_deal_approval for the step after the approver's approval, or a stop

read is what get_deal_approval returns and saved what save_deal_approval_pack returns. A function that cannot go on
stops with plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

OPPORTUNITY_ID = r"\bOPP-\d{4}\b"
AUTHOR = "Deal Approval Pack (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("met", "not met", "within", "approval needed", "nothing found", "does not apply", "control point", "disagree",
         "rules silent")
CHECKS = ("Quote", "Discount", "Margin", "Payment terms", "Terms added", "Approver", "Independence")   # the rows, in order
PACK = "for the approver to decide, a pack is drafted"
ORDER = ((("rules silent",), "for the approver, the rules do not cover it"),
         (("disagree",), "for the approver, the records disagree"),
         (("control point",), "for the approver, a control point first"),
         (("not met",), "back to the account executive, the quote is not ready"))
OTHERWISE = PACK
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft deal approval. For the approver. Not issued."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
PACK_HEADING = "The approval pack"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."
NAMED = re.compile(r"^(.*\S)\s*\((EMP-\d+)\)$")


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


def find_opportunity_id(message):
    """The one opportunity id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(OPPORTUNITY_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one opportunity by its id, for example OPP-1511. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the opportunity that was read. Returns the rows, one for each check in CHECKS, in that
    order. Any fault stops the run before anything is saved. No figure is worked out here and no row is judged again: the
    code only checks that the read hangs together, and that a pack's figures are given only where the proposal is the
    pack, for the quote the rows are about and with the approver named."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The opportunity was not read. %s" % NOTHING)
    oid, added = read["id"], read["added_by_the_company"]
    if asked_for and oid != asked_for:
        raise SystemExit("The message names %s and the opportunity that was read is %s. %s" % (asked_for, oid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for opportunity %s. %s" % (oid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != list(CHECKS):
        faults.append("the rows are not %s, in that order" % ", ".join(CHECKS))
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
    pack = added.get("pack")
    if proposal == PACK:
        if not isinstance(pack, dict) or pack.get("opportunity_id") != oid or not pack.get("quote_id") \
                or pack.get("quote_id") != added.get("quote_id") or not isinstance(pack.get("approvers"), list):
            faults.append("a pack is proposed and the pack's figures are not given for this opportunity and its quote")
    elif pack:
        faults.append("no pack is proposed and the pack's figures are given")
    if faults:
        raise SystemExit("The system's deal approval of opportunity %s does not hang together: %s. %s" % (oid, "; ".join(faults), NOTHING))
    return rows


def approval_pack(read):
    """The approval pack, from the system's figures in a fixed pattern, or an empty text where no pack is drafted."""
    f = read["added_by_the_company"].get("pack")
    if not f:
        return ""
    who = "; ".join(_plain(x) for x in f["approvers"]) or "no approver; the matrix names none"
    return ("Deal approval pack for %s, %s. Account: %s. Owner: %s. Quote: %s of %s, payment terms %s. List total %s; total %s; "
            "discount %s, %.1f%%; margin %.1f%%. To approve: %s. Nothing is approved until the approver approves; the approval "
            "is then recorded in the approver's name."
            % (f["opportunity_id"], _plain(f["opportunity"]), _plain(f["account"]), _plain(f["owner"]), f["quote_id"],
               f["quote_dated"], _plain(f["payment_terms"]), usd(f["list_total"]), usd(f["total"]), usd(f["discount_amount"]),
               f["discount_percent"], f["margin_percent"], who))


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the opportunity, the rows by mark, the control points, the pack or
    who decides."""
    added = read["added_by_the_company"]
    out = ["Opportunity %s, %s; account %s; owner %s; stage %s; %s."
           % (read["id"], _plain(read.get("name")), read.get("account_id"), read.get("owner_id"), _plain(read.get("stage")),
              ("the quote the pack is for " + added["quote_id"]) if added.get("quote_id") else "no quote sent"),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    f = added.get("pack")
    if f:
        out.append("An approval pack for %s is drafted, for %s to approve; the approval is recorded only after the approver "
                   "approves." % (f["quote_id"], "; ".join(_plain(x) for x in f["approvers"]) or "no approver"))
    else:
        settle = [r["item"] for r in rows if r["standing"] in SETTLE]
        out.append("No approval pack is drafted%s." % ((", to settle first: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_deal_approval_pack: one row for each row the system gives, with its check, sentence, rule and mark
    as given, the system's proposal, the pack where one is drafted, and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"], "pack": approval_pack(read),
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    oid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("rows", "proposal", "pack")] != [body[k] for k in ("rows", "proposal", "pack")]:
            raise SystemExit("The saved draft for opportunity %s, version %s, does not hold the rows, the proposal and the pack that "
                             "were checked. No reply was written. Read the deal approval packs saved on the opportunity before "
                             "relying on any of them." % (oid, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The sales system did not say that the deal approval of opportunity %s was saved. No reply was written." % oid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the opportunity."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    draft = saved_draft(read, saved, body)
    line = WAITS if draft is None else "Saved: version %s of the deal approval is saved as a draft%s. Nothing was approved or recorded." % (
        draft["version"], ", with the approval pack" if body["pack"] else "")
    out = ["Summary"] + summary_lines(read, rows) + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    if body["pack"]:
        out += ["", PACK_HEADING, "", body["pack"]]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


def approval_body(read, saved):
    """The body of record_deal_approval, for the step after the approver's approval. Only a saved draft that holds a pack
    with an approver named goes on to the Approve step. Any other run stops here, and its stop text is the reply itself, so
    the caller reads the same reply either way. The name given is the first approver the pack names, the one the discount
    matrix names, the one person the system records the approval for."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    draft = saved_draft(read, saved, body)
    pack = read["added_by_the_company"].get("pack") or {}
    first = NAMED.match(_plain((pack.get("approvers") or [""])[0]))
    if draft is None or body["proposal"] != PACK or not first or first.group(2) != pack.get("approver_id"):
        raise SystemExit(render_reply(read, saved))
    return {"approved_by": first.group(1), "draft_version": draft["version"]}


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names OPP-1511"   prints the opportunity id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_opportunity_id(" ".join(sys.argv[1:])))
