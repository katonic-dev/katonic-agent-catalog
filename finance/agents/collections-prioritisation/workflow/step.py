"""Collections Prioritisation, the code steps of the workflow. Plain Python, standard library only.

The company's receivables system already does the whole of this job but the writing. One read of a day's collections
list, for one entity or all three, gives the day read, the entity and the time receipts were last matched to invoices,
and under added_by_the_company one measure for each account in the order, each control point right after its account,
each account left out and each payment short within the tolerance, each with its standing and a sentence; the figures
of the letter for the account first in the order, or none; the rows further down to name; and the proposal the rules
give. So code writes every row of the list, every line of the summary and the whole letter from those fields and
sentences, and the workflow has no model step. A letter goes no further than a draft until the credit controller
approves it at the Approve step.

find_entity_and_day(message)   the entity and the day in the message, in any shape the platform sends them
checked_read(case, asked_for)  holds the read to the entity and day asked for and to the parts the list is written from
list_rows(case)                the rows of the table, in the system's order
letter_text(case)              the letter as it would go, or "" where the system gives no letter
save_body(case)                the fields of save_collections_list
render_reply(case, saved)      the reply, in the shape the agent's instructions set
send_body(case, saved)         the gate before the Approve step: the fields of send_dunning_letter, or a stop with the reply

case is what get_collections_list returns and saved what save_collections_list returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import datetime
import json
import re
import sys

AUTHOR = "Collections Prioritisation (workflow form)"
NOTHING = "Nothing was saved."
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
DAY_WRITTEN = r"\b(\d{1,2})\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
DAY_ISO = r"\b(\d{4})-(\d{2})-(\d{2})\b"
ENTITY = r"\bENT-\d+\b"
TODAY = "today"
ALL_ENTITIES = "all three entities"
MARKS = ("stage due", "no stage due", "excluded", "within tolerance", "control point", "disagree", "rules silent")
SPLIT = ("stage due", "no stage due")
SCORE = r"(score \d+ \([^)]*\));\s*"
LETTER_DRAFTED = "for the credit controller to approve, a letter is drafted"
NO_LETTER = "for the credit controller, no letter is due"
SILENT = "for the credit controller, the rules do not cover it"
DISAGREE = "for the credit controller, the records disagree"
POINT = "for the credit controller, a control point first"
READ_KEYS = ("id", "list_date", "list_date_written_out", "entity", "receipts_last_matched_at", "added_by_the_company")
WORKED_KEYS = ("rule_measures", "letter", "rows_further_down_to_name", "proposal_the_rules_give")
DECIDES = "The credit controller approves a letter before it is sent and decides on any write-off."
WHY_NONE = {"disagree": "the records of the account first in the order disagree",
            "rules silent": "the rules do not cover the account first in the order",
            "no stage due": "the account first in the order has no stage due"}


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. An MCP tool's output can come as
    {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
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


def _cell(value):
    """A table cell: one plain line, "-" where it is empty, and never starting with a dash otherwise."""
    text = _plain(value)
    return text if text and not text.startswith("-") else (text.lstrip("- ") or "-")


def _ended(text):
    """A sentence of the system with its full stop, so that two sentences of the summary do not run together."""
    text = _plain(text)
    return text if text.endswith(".") else text + "."


def money(amount):
    """1250.5 as USD 1,250.50, the way the system's sentences write money."""
    return "USD " + format(float(amount), ",.2f")


def _month_number(name):
    """The number of a month written in full or by its first three letters, or None."""
    name = name.lower().rstrip(".")
    for n, full in enumerate(MONTH_NAMES, start=1):
        if name == full or (len(name) >= 3 and full.startswith(name)):
            return n
    return None


def find_entity_and_day(message):
    """The entity and the day the message names, as {"entity_id": "ENT-2", "list_date": "2026-11-30"}. Both are read
    wherever they stand: the bare values, a sentence that holds them, "entity: Tarnwell Distribution (ENT-2)", "list_date
    30 Nov 2026" and the form as JSON text all give them. The entity is taken by its id; no id, or the words all three
    entities, is all three, written as an empty entity. A day is written as 30 Nov 2026, 30 November 2026 or 2026-11-30;
    the word today, or no day, is the company's day. Two entities, two days or a day that does not exist stop the run."""
    text = str(message or "")
    days, wrong = [], []
    for day, month, year in re.findall(DAY_WRITTEN, text):
        number = _month_number(month)
        if number is None:
            continue
        try:
            days.append(datetime.date(int(year), number, int(day)).isoformat())
        except ValueError:
            wrong.append("%s %s %s" % (day, month, year))
    for year, month, day in re.findall(DAY_ISO, text):
        try:
            days.append(datetime.date(int(year), int(month), int(day)).isoformat())
        except ValueError:
            wrong.append("%s-%s-%s" % (year, month, day))
    if re.search(r"\btoday\b", text, re.I):
        days.append(TODAY)
    days = sorted(set(days))
    entities = sorted(set(re.findall(ENTITY, text)))
    if wrong:
        raise SystemExit("The message names %s, which is not a date. %s" % (", ".join(wrong), NOTHING))
    if len(entities) > 1:
        raise SystemExit("The message must name one entity, or all three, and it names %s. %s" % (", ".join(entities), NOTHING))
    if len(days) > 1:
        raise SystemExit("The message must name one day, and it names %s. %s" % (", ".join(days), NOTHING))
    return {"entity_id": entities[0] if entities else "", "list_date": days[0] if days else TODAY}


def _first(case):
    """The row of the account first in the order, or None where nothing is overdue."""
    measures = case["added_by_the_company"]["rule_measures"]
    return measures[0] if measures and measures[0]["standing"] != "control point" else None


def proposal(case):
    """The first proposal that holds, in the order the instructions set: the first account's row rules silent or
    disagree, then any control point, then a letter drafted."""
    worked = case["added_by_the_company"]
    first = _first(case)
    if first and first["standing"] == "rules silent":
        return SILENT
    if first and first["standing"] == "disagree":
        return DISAGREE
    if any(m["standing"] == "control point" for m in worked["rule_measures"]):
        return POINT
    return LETTER_DRAFTED if worked["letter"] else NO_LETTER


def checked_read(case, asked_for=None):
    """The read of the collections list, held to the entity and the day asked for and to the parts the list is written
    from. A day ahead stops the run with the system's own sentence."""
    case = _loaded(case)
    asked = _loaded(asked_for) if asked_for else {}
    if isinstance(case, dict) and case.get("worked_out") is False and case.get("sentence"):
        raise SystemExit("%s %s" % (_plain(case["sentence"]), NOTHING))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the collections list did not come back as one day's list. %s" % NOTHING)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the list is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    named = asked.get("entity_id") or ""
    if (named and "(%s)" % named not in case["entity"]) or (not named and case["entity"] != ALL_ENTITIES):
        raise SystemExit("The message names %s and the list that was read is for %s. %s" % (named or ALL_ENTITIES, case["entity"], NOTHING))
    if asked.get("list_date") not in (None, "", TODAY) and case["list_date"] != asked["list_date"]:
        raise SystemExit("The message names the list of %s and the list that was read is of %s. %s"
                         % (asked["list_date"], case["list_date"], NOTHING))
    worked = case["added_by_the_company"]
    for m in worked["rule_measures"]:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("item")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words and a sentence. %s"
                             % (case["id"], m.get("item"), NOTHING))
    letter, first = worked["letter"], _first(case)
    if letter and (not first or first["standing"] != "stage due" or (first.get("facts") or {}).get("customer_id") != letter.get("customer_id")):
        raise SystemExit("The read of %s gives a letter to %s, and the account first in the order is not that customer's "
                         "with a stage due. %s" % (case["id"], letter.get("customer_id"), NOTHING))
    items = [m["item"] for m in worked["rule_measures"]]
    if any(name not in items for name in worked["rows_further_down_to_name"]):
        raise SystemExit("The read of %s names a row further down that the list does not hold. %s" % (case["id"], NOTHING))
    if worked["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], worked["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def list_rows(case):
    """One row for each measure, in the system's order. For a row marked stage due or no stage due, the part of the
    system's sentence after the score stands in the Stage due cell; for any other row the whole sentence and "-"."""
    rows = []
    for m in case["added_by_the_company"]["rule_measures"]:
        overdue, stage = m["sentence"], ""
        found = re.search(SCORE, m["sentence"]) if m["standing"] in SPLIT else None
        if found:
            overdue, stage = m["sentence"][:found.end(1)], m["sentence"][found.end():]
        rows.append({"account": _cell(m["item"]), "overdue_ageing_and_score": _cell(overdue), "stage_due": _cell(stage),
                     "mark": m["standing"]})
    return rows


def letter_text(case):
    """The letter as the customer would receive it, from the figures the system gives for it, or "" where it gives none.
    It threatens nothing, promises nothing, names no rule, score or member of staff and speaks of no other account."""
    letter = case["added_by_the_company"]["letter"]
    if not letter:
        return ""
    stage = letter["stage"]
    out = [letter["from"], letter["date_written_out"], "", "To %s (%s)" % (letter["customer"], letter["customer_id"]), "",
           stage[:1].upper() + stage[1:], ""]
    earlier = letter.get("earlier_letters") or []
    if earlier:
        named = ["our %s (%s) of %s" % (x["stage"], x["id"], x["sent_on_written_out"]) for x in earlier]
        said = named[0] if len(named) == 1 else ", ".join(named[:-1]) + " and " + named[-1]
        out += [said[:1].upper() + said[1:] + " asked you to pay the invoices below. They are still unpaid.", ""]
    else:
        out += ["The invoices below are past their due date and unpaid.", ""]
    out += ["%s, due %s: %s" % (i["id"], i["due_date_written_out"], money(i["balance"])) for i in letter["invoices"]] + [""]
    out.append("Amount overdue: %s" % money(letter["overdue"]))
    out.append("Fee for this %s: %s" % (stage, money(letter["fee"])) if letter.get("fee") else "There is no fee for this %s." % stage)
    out.append("Total now due: %s" % money(letter["total_now_due"]))
    out += ["", "Please pay %s by %s to the account on your invoices, quoting the invoice numbers." % (money(letter["total_now_due"]), letter["pay_by_written_out"]),
            "", "If you have already paid, please send us the payment reference so that we can match your payment. If you "
            "dispute an invoice, please tell us which one and why.", "", letter["signed"]]
    return "\n".join(out)


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    first = _first(case)
    stamp = case["receipts_last_matched_at"]
    lines = ["The collections list of %s for %s; receipts last matched to invoices at %s." % (
        case["list_date_written_out"], case["entity"], stamp[11:16] if len(stamp) >= 16 else stamp)]
    if first:
        shown = "First in the order: %s, %s: %s" % (first["item"], first["standing"], _ended(first["sentence"]))
        further = [m for m in measures if m["item"] in worked["rows_further_down_to_name"] and m is not first]
        if further:
            shown += " Further down: " + "; ".join("%s, %s" % (m["item"], m["standing"]) for m in further) + "."
        lines.append(shown)
    else:
        lines.append("Nothing is overdue.")
    points = [m for m in measures if m["standing"] == "control point"]
    if points:
        lines.append("Control point: " + " ".join("%s: %s" % (m["item"], _ended(m["sentence"])) for m in points))
    if worked["letter"]:
        why = "The letter is drafted for %s (%s), the account first in the order." % (worked["letter"]["customer"], worked["letter"]["customer_id"])
    else:
        why = "No letter is drafted: %s." % (WHY_NONE.get(first["standing"], "no stage is due for the account first in the order")
                                             if first else "nothing is overdue")
    lines.append(why + " " + DECIDES)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_collections_list, each given to the Tool step as its own argument: the day as the system read
    it and the entity's id, or an empty entity for all three."""
    case = _loaded(case)
    entity = re.findall(ENTITY, case["entity"])
    return {"list_date": case["list_date"], "entity_id": entity[0] if entity else "", "rows": list_rows(case),
            "letter": letter_text(case), "proposal": proposal(case), "summary": "\n".join(summary_lines(case)),
            "drafted_by": AUTHOR}


def _saved_draft(case, saved, body):
    """The draft the system says it saved, held to the list that was built, or a stop."""
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The receivables system did not say that the list %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("list_date", "entity_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved list %s, version %s, does not hold the list that was built. No reply was written. Read "
                         "the lists saved for the day before relying on any of them." % (case["id"], draft["version"]))
    return draft


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the list that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = _saved_draft(case, saved, body)
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the collections list is saved as a draft%s. Nothing was sent." % (draft["version"], ", with the letter" if body["letter"] else ""),
        "", "Draft collections list. For the credit controller. Not issued.", "",
        "| # | Account | Overdue, ageing and score | Stage due | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["account"], r["overdue_ageing_and_score"], r["stage_due"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    if body["letter"]:
        out += ["", "The letter", ""] + body["letter"].split("\n")
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


def send_body(case, saved):
    """The gate before the Approve step. Only a list saved as built that holds a letter goes on to the credit
    controller's approval; any other run stops here, and its stop text is the reply itself. The fields are those of
    send_dunning_letter but the name of the person who approves, which the Approve step gives."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = _saved_draft(case, saved, body)
    if not body["letter"]:
        raise SystemExit(render_reply(case, saved))
    return {"list_date": body["list_date"], "entity_id": body["entity_id"], "draft_version": draft["version"]}


if __name__ == "__main__":
    # python step.py case.json                                               prints the body of the save
    # python step.py "a message that names ENT-2 and 30 Nov 2026"            prints the entity and the day
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(json.dumps(find_entity_and_day(" ".join(sys.argv[1:]))))
