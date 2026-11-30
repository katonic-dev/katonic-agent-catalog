"""Collections Prioritisation, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The receivables system's read of a day's collections list gives every row: the account,
the rule, the standing in the words of the marks and the system's sentence, in the order its rules give; the figures of
the dunning letter for the account first in the order, or none; the rows further down to name; and the proposal its
rules give. The agent's instructions tell the model to judge no row again, to quote each sentence in full, to give the
system's proposal, and to write the letter from the system's figures only, in a set structure. So nothing is left for a
model to judge, and code does the whole job:

find_list(message, entity, list_date)  the entity's id (empty for all three) and the day the message or the form names
checked_rows(read, asked_for)          holds the system's rows to the order of the collections rules, or stops
letter_text(read)                      the dunning letter, from the system's letter figures only, or an empty text
save_body(read, asked_for)             the body of save_collections_list
render_reply(read, saved)              the reply, in the shape the agent's instructions set
send_body(read, saved)                 the body of send_dunning_letter, for the step after the credit controller's
                                       approval; any run without a saved letter stops here with the reply

read is what get_collections_list returns and saved what save_collections_list returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ENTITY_ID = r"\bENT-\d+\b"
DAY = r"^(?:|today|-|\d{1,2} [A-Z][a-z]{2} \d{4}|\d{4}-\d{2}-\d{2})$"
AUTHOR = "Collections Prioritisation (workflow)"
NOTHING = "Nothing was saved."
CREDIT_CONTROLLER = "Halla Prothero"   # the register's credit controller, EMP-3012 (POS-2012), who approves and sends a letter
MARKS = ("stage due", "no stage due", "excluded", "within tolerance", "control point", "disagree", "rules silent")
ACCOUNT_MARKS = ("stage due", "no stage due", "disagree", "rules silent")
LETTER = "for the credit controller to approve, a letter is drafted"
NO_LETTER = "for the credit controller, no letter is due"
CONTROL = "for the credit controller, a control point first"
FIRST = (("rules silent", "for the credit controller, the rules do not cover it"),
         ("disagree", "for the credit controller, the records disagree"))
WHY_NO_LETTER = {"rules silent": "is marked rules silent", "disagree": "is marked disagree", "no stage due": "has no stage due",
                 "stage due": "has no letter figures from the system"}
HEADING = "Draft collections list. For the credit controller. Not issued."
COLUMNS = "| # | Account | Overdue, ageing and score | Stage due | Mark |"
RULE_LINE = "|---|---|---|---|---|"
LETTER_HEADING = "The letter"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def usd(amount):
    return "USD {:,.2f}".format(amount)


def find_list(message, entity="", list_date=""):
    """The entity's id the message or the form names, empty for all three entities, and the day as written: the form's day
    field, or the words after the last "for" of the message. Nothing in the place of the day, or today, leaves the day to
    the system. Two entities, an entity named without its id, or a day that is not a day stops the run."""
    text = "%s %s" % (message or "", entity or "")
    found = sorted(set(re.findall(ENTITY_ID, text)))
    if len(found) > 1 or (not found and "tarnwell" in text.lower()):
        raise SystemExit("The message must name one entity by its id in brackets, for example Tarnwell Distribution (ENT-2), "
                         "or all three entities. It names %s. %s" % (", ".join(found) if found else "an entity with no id", NOTHING))
    day = _plain(list_date)
    if not day:
        last = re.split(r"\bfor\b", message or "")[-1] if re.search(r"\bfor\b", message or "") else ""
        day = "" if (re.search(ENTITY_ID, last) or "entit" in last.lower()) else _plain(last).rstrip(".").strip()
    if not re.match(DAY, day):
        raise SystemExit('The message must name the day as today or as day, short month and year, for example 30 Nov 2026. '
                         'It names "%s". %s' % (day, NOTHING))
    return {"list_date": day, "entity_id": found[0] if found else ""}


def _customer(row):
    """The customer's id at the end of a row's item: Corrin Building Supplies, CUS-602, or Credit note SI-9123, CUS-616."""
    found = re.search(r", (CUS-\d+)$", str(row.get("item")))
    return found.group(1) if found else None


def proposal_of(rows, letter):
    """The proposal the rules give: by the first account's mark, then any control point, then a letter drafted."""
    first = rows[0]["standing"] if rows and rows[0]["standing"] in ACCOUNT_MARKS else None
    for mark, proposal in FIRST:
        if first == mark:
            return proposal
    if any(r["standing"] == "control point" for r in rows):
        return CONTROL
    return LETTER if letter else NO_LETTER


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the order the collections rules give. Returns the rows. A day ahead stops with the
    system's sentence. Any fault stops the run before anything is saved. No figure is worked out here and no row is
    judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if isinstance(read, dict) and read.get("worked_out") is False:
        raise SystemExit("%s %s" % (_plain(read.get("sentence")) or "No list is worked out for that day.", NOTHING))
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The collections list was not read. %s" % NOTHING)
    lid, added = read.get("list_date_written_out") or read["id"], read["added_by_the_company"]
    asked = _loaded(asked_for) if asked_for else {}
    if isinstance(asked, dict) and "entity_id" in asked and asked["entity_id"] != _entity_id(read):
        raise SystemExit("The message names %s and the list that was read is for %s. %s"
                         % (asked["entity_id"] or "all three entities", read.get("entity"), NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list):
        raise SystemExit("The system gave no rows for the list of %s. %s" % (lid, NOTHING))
    faults = []
    for row in rows:
        if not isinstance(row, dict):
            faults.append("a row is not a record")
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if not _customer(row):
            faults.append("the row %s names no customer" % name)
    if faults:
        raise SystemExit("The system's list of %s does not hang together: %s. %s" % (lid, "; ".join(faults), NOTHING))
    # the order: each account by score, amount and customer, a control point right after its account, then the accounts
    # left out by customer, then the payments within the tolerance by customer
    groups = {"account": 0, "excluded": 1, "within tolerance": 2}
    keys, last_group, last_account, seen = [], -1, None, set()
    for row in rows:
        mark, cid, facts = row["standing"], _customer(row), row.get("facts") or {}
        if mark == "control point":
            if last_group != 0 or cid != last_account:
                faults.append("the control point row %s does not stand right after its account" % _plain(row["item"]))
            continue
        group = groups["account" if mark in ACCOUNT_MARKS else mark]
        if group == 0:
            key = (-(facts.get("score") or 0), -(facts.get("order_amount") or 0), cid)
        else:
            key = (cid,)
        if group != last_group:
            keys = []
        if group < last_group or (keys and key <= keys[-1]) or (group, cid) in seen:
            faults.append("the row %s is not in the order the rules give, or stands twice" % _plain(row["item"]))
        keys.append(key)
        seen.add((group, cid))
        last_group, last_account = group, cid
    letter = added.get("letter")
    first = rows[0] if rows and rows[0]["standing"] in ACCOUNT_MARKS else None
    if letter and (not first or first["standing"] != "stage due" or not isinstance(letter, dict) or letter.get("customer_id") != _customer(first)):
        faults.append("the letter's figures are not for the account first in the order with a stage due")
    if first and first["standing"] == "stage due" and not letter:
        faults.append("the account first in the order has a stage due and the system gives no letter")
    down = [r["item"] for r in rows[1:] if r["standing"] in ("disagree", "rules silent")]
    if added.get("rows_further_down_to_name") != down:
        faults.append("the rows further down to name are not the rows marked disagree or rules silent after the first")
    if not faults and added.get("proposal_the_rules_give") != proposal_of(rows, letter):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows, letter)))
    if faults:
        raise SystemExit("The system's list of %s does not hang together: %s. %s" % (lid, "; ".join(faults), NOTHING))
    return rows


def _entity_id(read):
    """The entity's id of the list that was read, or an empty text for all three entities."""
    found = re.search(r"\((ENT-\d+)\)$", str(read.get("entity")))
    return found.group(1) if found else ""


def cells(row):
    """The two middle cells of a row. For a row marked stage due or no stage due, the part of the system's sentence after
    the score stands in the Stage due cell; for every other row the whole sentence, and a hyphen."""
    sentence = _plain(row["sentence"])
    score = sentence.find("; score ")
    cut = sentence.find("; ", score + 2) if score >= 0 else -1
    if row["standing"] in ("stage due", "no stage due") and cut > 0:
        return sentence[:cut], sentence[cut + 2:]
    return sentence, "-"


def letter_text(read):
    """The dunning letter as the customer would receive it, from the system's letter figures only, or an empty text where
    the system gives none. It names no rule, no score and no member of staff, and no other account."""
    f = read["added_by_the_company"].get("letter")
    if not f:
        return ""
    earlier = ["our %s (%s) of %s" % (x["stage"], x["id"], x["sent_on_written_out"]) for x in f.get("earlier_letters") or []]
    fee = ("The fee for this stage is %s." % usd(f["fee"])) if f.get("fee") else "There is no fee for this stage."
    out = ["%s. %s." % (f["from"], f["date_written_out"]),
           "To %s (%s)." % (f["customer"], f["customer_id"]),
           f["stage"][0].upper() + f["stage"][1:] + "."]
    if earlier:
        named = (", ".join(earlier[:-1]) + " and " + earlier[-1]) if len(earlier) > 1 else earlier[0]
        out.append("%s%s asked you to pay the invoices below, which are still unpaid." % (named[0].upper(), named[1:]))
    out += ["Invoice %s, due %s, balance %s." % (x["id"], x["due_date_written_out"], usd(x["balance"])) for x in f["invoices"]]
    out += ["The amount overdue is %s. %s Total now due: %s." % (usd(f["overdue"]), fee, usd(f["total_now_due"])),
            "Please pay by %s to the account shown on our invoices, quoting the invoice numbers." % f["pay_by_written_out"],
            "If you have already paid, please send us the payment reference so that we can match the payment. If you dispute "
            "an invoice, please tell us which one and why.",
            f["signed"]]
    return "\n".join(out)


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the list, what the records show, the control points, the letter."""
    added = read["added_by_the_company"]
    entity = read.get("entity") or "all three entities"
    at = str(read.get("receipts_last_matched_at") or "").partition("T")[2]
    out = ["Collections list of %s for %s; receipts last matched to invoices at %s on %s."
           % (read["list_date_written_out"], entity, at or "a time not given", read["list_date_written_out"])]
    first = rows[0] if rows and rows[0]["standing"] in ACCOUNT_MARKS else None
    if first:
        stage = cells(first)[1]
        if stage.startswith(first["standing"] + ": "):
            stage = stage[len(first["standing"]) + 2:]
        shown = "First in the order: %s, %s%s." % (first["item"], first["standing"], (", " + stage.rstrip(".")) if stage != "-" else "")
        down = added.get("rows_further_down_to_name") or []
        marks = {r["item"]: r["standing"] for r in rows}
        if down:
            shown += " Further down: %s." % "; ".join("%s, %s" % (d, marks.get(d)) for d in down)
        out.append(shown)
    else:
        out.append("No account is overdue and due a step on this day.")
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the record that holds it, and no person is accused." % "; ".join(control))
    if added.get("letter"):
        say = "The letter is drafted for %s, first in the order." % first["item"]
    elif first:
        say = "No letter is drafted: the account first in the order, %s, %s." % (first["item"], WHY_NO_LETTER[first["standing"]])
    else:
        say = "No letter is drafted: nothing is overdue."
    out.append(say + " The credit controller approves a letter before it is sent and decides on any write-off.")
    return out


def save_body(read, asked_for=""):
    """The body of save_collections_list: the day and the entity the system read, one row for each row the system gives
    with its two cells and mark, the letter or an empty text, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"list_date": read["list_date_written_out"], "entity_id": _entity_id(read),
            "rows": [{"account": _plain(r["item"]), "overdue_ageing_and_score": cells(r)[0], "stage_due": cells(r)[1],
                      "mark": r["standing"]} for r in rows],
            "letter": letter_text(read), "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("rows", "letter", "proposal")] != [body[k] for k in ("rows", "letter", "proposal")]:
            raise SystemExit("The saved draft for the list of %s, version %s, does not hold the rows, the letter and the proposal that "
                             "were checked. No reply was written. Read the lists saved for the day before relying on any of them."
                             % (read["list_date_written_out"], draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The receivables system did not say that the list of %s was saved. No reply was written." % read["list_date_written_out"])


def render_reply(read, saved):
    """The reply in the shape the agent's instructions set. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    draft = saved_draft(read, saved, body)
    line = WAITS if draft is None else "Saved: version %s of the collections list is saved as a draft%s. Nothing was sent." % (
        draft["version"], ", with the letter" if body["letter"] else "")
    out = ["Summary"] + body["summary"].split("\n") + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["account"], r["overdue_ageing_and_score"], r["stage_due"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    if body["letter"]:
        out += ["", LETTER_HEADING] + body["letter"].split("\n")
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


def send_body(read, saved):
    """The body of send_dunning_letter, for the step after the credit controller's approval. Only a saved draft that holds
    a letter goes on to the Approve step. Any other run stops here, and its stop text is the reply itself, so the caller
    reads the same reply either way. The name given is the register's credit controller, who approves and sends a letter."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    draft = saved_draft(read, saved, body)
    if draft is None or not body["letter"]:
        raise SystemExit(render_reply(read, saved))
    return {"list_date": body["list_date"], "entity_id": body["entity_id"], "sent_by": CREDIT_CONTROLLER,
            "draft_version": draft["version"]}


if __name__ == "__main__":
    # python step.py read.json                                                      prints the body of the save
    # python step.py "Prepare the collections list for all three entities for today."   prints what is read
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(json.dumps(find_list(" ".join(sys.argv[1:]))))
