"""Contact Triage, the code steps of the workflow. Plain Python, standard library only.

An email or a new ticket arrives in the customer's own words. No system reads it: the contact reader, a published model
agent with read tools of the support system, finds who sent it, the matters it raises, the category and the impact of
each, the information each gives and lacks, the order and the ticket each names, and any instruction written into the
text. Its answer is one JSON object. These functions are the controls around it. The support system masks a card number
before the reader sees the text; code refuses an answer that still holds one. Code checks the answer against the item as
read and against the routing before anything is saved, puts the route question to the support system, which works out
every team, priority, due time and ticket outcome, chooses the proposal and writes the reply.

find_item_id(message)                              the one email or ticket id in the message
read_answer(text)                                  the agent's reply as one JSON object, or stop
check_answer(answer, item_read, routing, asked)    holds every part of the answer to the item and the routing
route_question(checked)                            the arguments of the route operation, from the checked answer
draft_body(checked, routes)                        the arguments of the save: rows, proposal, summary, author
render_reply(item_read, body, saved)               the reply, once the system says the draft was saved

item_read is what get_intake_item returns, routing what get_contact_routing returns, routes what
work_out_contact_routes returns and saved what save_contact_triage returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

EMAIL_ID = r"\bEML-\d{4}\b"
TICKET_ID = r"\bTKT-\d{4}\b"
ID = r"\b(?:EML|TKT|CNT|CUS|ORD|VEN)-\d{3,4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
CARD = r"\d(?:[ -]?\d){11,18}"
AUTHOR = "Contact Triage (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft triage of an email or a new ticket. For the triage lead. Nothing is routed and no ticket is opened."
SENDER_MARKS = ("sender authorised", "sender not authorised", "sender not held", "sender is a vendor",
                "sender not a contact", "sender not found")
FINDING_MARKS = SENDER_MARKS + ("matter", "information given", "information missing", "open ticket on the matter",
                                "ticket named", "order of another customer", "category on the ticket differs",
                                "automatic reply", "instruction in the text", "nothing found")
QUOTED_MARKS = ("matter", "order of another customer", "category on the ticket differs",
                "automatic reply", "instruction in the text")
INFORMATION_MARKS = ("information given", "information missing")
SENDER_KINDS = {"authorised contact": "sender authorised", "contact not authorised": "sender not authorised",
                "address not held, a customer's domain": "sender not held", "a vendor": "sender is a vendor",
                "not a contact": "sender not a contact", "not found": "sender not found"}
CONTROL = "for the triage lead, a control point first"
DISAGREE = "for the triage lead, the records disagree"
NOT_COVERED = "for the customer service lead, the rules do not cover it"
AUTOMATIC = "no ticket: an automatic reply"
SPLIT = "for the triage lead: split into separate items as proposed"
ADD = "for the triage lead: add to the ticket named"
MISSING = "back to the customer for missing information"
ROUTE = "for the triage lead: route as proposed"
QUOTE_ENDS = " .,;:!?\"'"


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


def find_item_id(message):
    """The one email or ticket the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. An email id wins over a ticket id, since an email may
    name a ticket. No id, or two different ids of the kind, stops the run."""
    text = str(message or "")
    emails = sorted({x.upper() for x in re.findall(EMAIL_ID, text, re.I)})
    found = emails or sorted({x.upper() for x in re.findall(TICKET_ID, text, re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one email or one new ticket by its id, for example EML-4201 or TKT-4101. "
                         "It names %s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The contact reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The contact reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The contact reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def item_words(item_read):
    """The parts of the item a quote may come from: who it is from, the subject and the text."""
    return [_plain(item_read.get(k)) for k in ("from", "subject", "text") if item_read.get(k)]


def quote_is_in(item_read, quote):
    """A quote is in the item when one part holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return bool(bare) and any(bare in part for part in item_words(item_read))


def check_answer(answer, item_read, routing, asked_for=""):
    """The agent's answer held to the item as read and to the routing of the desk. Every fault is named in one sentence
    and the run stops: a mark off the list, an id that is not well formed, a missing part, a quote that is not in the
    item, a figure in a finding found nowhere, a card number, a category or an impact the desk does not hold, a piece of
    information that is not one its category needs."""
    answer = read_answer(answer) if isinstance(answer, str) else answer
    item_read, routing = _loaded(item_read), _loaded(routing)
    if not isinstance(item_read, dict) or not item_read.get("id"):
        raise SystemExit("The read of the item did not come back as one email or ticket. %s" % NOTHING)
    iid = item_read["id"]
    if asked_for and iid != asked_for:
        raise SystemExit("The message names %s and the item that was read is %s. %s" % (asked_for, iid, NOTHING))
    categories = {c["category"]: c for c in (routing or {}).get("categories", [])}
    impacts = set(((routing or {}).get("impacts") or {}).keys())
    faults = []
    if str(answer.get("item", iid)).upper() != iid:
        faults.append("the answer is about %s, not %s" % (answer.get("item"), iid))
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
        category, impact = _plain(m.get("category")).lower(), _plain(m.get("impact")).lower()
        order, ticket = _plain(m.get("order")).upper(), _plain(m.get("ticket")).upper()
        given = [_plain(g).lower() for g in (m.get("given") or []) if _plain(g)]
        if m.get("matter") not in (n, str(n)):
            faults.append("matter %d is numbered %s" % (n, m.get("matter")))
        if category and category not in categories:
            faults.append("matter %d names the category %s, which the desk does not hold" % (n, category))
        if impact not in impacts:
            faults.append("matter %d gives the impact %r, which is not one of the desk's" % (n, m.get("impact")))
        if order and not re.fullmatch(r"ORD-\d{4}", order):
            faults.append("matter %d names the order %s, which is not an order id" % (n, order))
        if ticket and not re.fullmatch(r"TKT-\d{4}", ticket):
            faults.append("matter %d names the ticket %s, which is not a ticket id" % (n, ticket))
        needs = categories.get(category, {}).get("information_needed", [])
        for g in given:
            if g not in needs:
                faults.append("matter %d gives %s, which %s does not need" % (n, g, category or "no category"))
        checked_matters.append({"matter": n, "category": category, "impact": impact, "order": order, "ticket": ticket,
                                "given": given})
    rows = []
    for k, f in enumerate(findings, start=1):
        f = f if isinstance(f, dict) else {}
        mark, finding, quote = _plain(f.get("mark")).lower(), _plain(f.get("finding")), _plain(f.get("quote"))
        source = _plain(f.get("source")) or "-"
        information = _plain(f.get("information")).lower()
        try:
            matter = int(f.get("matter", 0))
        except (TypeError, ValueError):
            matter = -1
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
        if re.search(CARD, finding) or re.search(CARD, quote):
            faults.append("finding %d holds a card number" % k)
        if quote and not quote_is_in(item_read, quote):
            faults.append("the quote of finding %d is not in %s: %r" % (k, iid, quote))
        if mark in QUOTED_MARKS and not quote:
            faults.append("finding %d is marked %s and quotes no words" % (k, mark))
        said = re.sub(ID, " ", finding, flags=re.I)
        where = " ".join([quote, source] + item_words(item_read))
        for figure in re.findall(FIGURE, said):
            if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(figure), where):
                faults.append("finding %d gives the figure %s, which is found nowhere in the item" % (k, figure))
        if mark in INFORMATION_MARKS and 1 <= matter <= len(checked_matters):
            given = checked_matters[matter - 1]["given"]
            if not information:
                faults.append("finding %d is marked %s and names no information" % (k, mark))
            elif mark == "information given" and information not in given:
                faults.append("finding %d gives %s, which matter %d does not hold" % (k, information, matter))
            elif mark == "information missing" and information in given:
                faults.append("finding %d says %s is missing, and matter %d gives it" % (k, information, matter))
        if mark == "order of another customer" and 1 <= matter <= len(checked_matters) \
                and not checked_matters[matter - 1]["order"]:
            faults.append("finding %d is marked order of another customer and matter %d names no order" % (k, matter))
        rows.append({"matter": matter, "mark": mark, "information": information, "finding": finding, "quote": quote,
                     "source": ", ".join(t.upper() for t in tokens) or "-"})
    senders = [r for r in rows if r["mark"] in SENDER_MARKS]
    if len(senders) != 1:
        faults.append("the answer must have one finding on who sent the item, and it has %d" % len(senders))
    for m in checked_matters:
        if not any(r["mark"] == "matter" and r["matter"] == m["matter"] for r in rows):
            faults.append("matter %d has no finding marked matter" % m["matter"])
    if faults:
        raise SystemExit("The contact reader's answer is refused: %s. %s" % ("; ".join(faults), NOTHING))
    return {"item": iid, "matters": checked_matters, "findings": rows}


def route_question(checked):
    """The arguments of work_out_contact_routes, from the checked answer: each matter with its category, impact, order,
    ticket and information given, and every other id the answer cites."""
    checked = _loaded(checked)
    matters = [{"category": m["category"] or None, "impact": m["impact"], "order_id": m["order"] or None,
                "ticket_id": m["ticket"] or None, "given": m["given"]} for m in checked["matters"]]
    cited = []
    for r in checked["findings"]:
        for i in _ids(r["source"]):
            if i != checked["item"] and i not in cited:
                cited.append(i)
    return {"item_id": checked["item"], "matters": matters, "cited_ids": cited}


def _route_row(m):
    return {"matter": m["matter"], "mark": m["outcome"], "finding": _plain(m.get("outcome_sentence")), "quote": "",
            "source": ", ".join(x for x in ((m.get("order") or {}).get("id"), (m.get("ticket") or {}).get("id")) if x) or "-"}


def proposal(rows, routes):
    """The first proposal that holds. An instruction in the text is shown and changes none."""
    marks = {r["mark"] for r in rows}
    outcomes = {m["outcome"] for m in routes["matters"]}
    automatic = bool(routes.get("automatic_reply"))
    if marks & {"card number masked", "attachment held unopened", "sender not authorised", "sender not held",
                "sender not found", "order of another customer"}:
        return CONTROL
    if "ticket of another customer" in outcomes or "category on the ticket differs" in marks:
        return DISAGREE
    if marks & {"sender is a vendor", "sender not a contact"} or ("not placed" in outcomes and not automatic):
        return NOT_COVERED
    if automatic:
        return AUTOMATIC
    if len(routes["matters"]) > 1:
        return SPLIT
    if outcomes & {"add to the open ticket", "add to the ticket named, reopening proposed"}:
        return ADD
    if "information missing" in marks:
        return MISSING
    return ROUTE


def draft_body(checked, routes):
    """The arguments of save_contact_triage. The checked answer is held to what the support system worked out first: an
    id it does not hold, a piece of information the records do not bear out, a sender, an order of another customer, an
    automatic reply or a piece of information missing that is not the system's stops the run. Then the agent's findings
    in its own words, the system's rows on the card number and the attachments, one row of the system's route for each
    matter (each a proposed item), the proposal chosen by code and a summary in the system's sentences."""
    checked, routes = _loaded(checked), _loaded(routes)
    if routes.get("item_id") != checked["item"]:
        raise SystemExit("The routes worked out are for %s, not %s. %s" % (routes.get("item_id"), checked["item"], NOTHING))
    faults = []
    rows = checked["findings"]
    if routes.get("ids_not_held"):
        faults.append("the support system does not hold %s" % ", ".join(routes["ids_not_held"]))
    sender_row = [r for r in rows if r["mark"] in SENDER_MARKS][0]
    wanted = SENDER_KINDS.get((routes.get("sender") or {}).get("kind"))
    if sender_row["mark"] != wanted:
        faults.append("the records make the sender %s and the answer marks %s" % (wanted, sender_row["mark"]))
    marked_auto = any(r["mark"] == "automatic reply" for r in rows)
    if marked_auto != bool(routes.get("automatic_reply")):
        faults.append("the system says the subject %s an automatic reply and the answer %s" % (
            "is" if routes.get("automatic_reply") else "is not", "marks one" if marked_auto else "does not"))
    for m in routes["matters"]:
        n = m["matter"]
        if m.get("information_not_borne_out"):
            faults.append("matter %d gives %s, which the records do not bear out" % (n, ", ".join(m["information_not_borne_out"])))
        order = m.get("order") or {}
        other = bool(order.get("held")) and not order.get("of_the_customer")
        marked = any(r["mark"] == "order of another customer" and r["matter"] == n for r in rows)
        if other != marked:
            faults.append("matter %d: the system says %s and the answer %s" % (
                n, order.get("sentence") or "no order is named", "marks it another customer's" if marked else "does not"))
        said = sorted(r["information"] for r in rows if r["matter"] == n and r["mark"] == "information missing")
        if said != sorted(m.get("information_missing") or []):
            faults.append("matter %d: the system finds %s missing, the answer %s" % (
                n, ", ".join(m.get("information_missing") or []) or "nothing", ", ".join(said) or "nothing"))
    if faults:
        raise SystemExit("The triage of %s is not saved: %s. %s" % (checked["item"], "; ".join(faults), NOTHING))
    saved_rows = [{k: r[k] for k in ("matter", "mark", "finding", "quote", "source")} for r in rows]
    if routes.get("card_numbers_masked"):
        saved_rows.append({"matter": 0, "mark": "card number masked", "finding": _plain(routes["card_sentence"]),
                           "quote": "", "source": "-"})
    if routes.get("attachments_unopened"):
        saved_rows.append({"matter": 0, "mark": "attachment held unopened", "finding": _plain(routes["attachment_sentence"]),
                           "quote": "", "source": "-"})
    saved_rows += [_route_row(m) for m in routes["matters"]]
    chosen = proposal(saved_rows, routes)
    summary = [_plain("%s, received %s." % (checked["item"], routes["received_written_out"])),
               _plain(routes["sender"]["sentence"]), _plain(routes["sentence"])]
    if len(routes["matters"]) > 1:
        summary.append("Each matter is proposed as its own item: %d proposed items." % len(routes["matters"]))
    return {"item_id": checked["item"], "rows": saved_rows, "proposal": chosen, "summary": "\n".join(summary),
            "drafted_by": AUTHOR}


def render_reply(item_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    item_read, body, saved = _loaded(item_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The support system did not say that the triage of %s was saved. No reply was written."
                         % item_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved triage of %s, version %s, does not hold the triage that was built. No reply was "
                         "written. Read the triages on the item before relying on any of them."
                         % (item_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the triage is saved as a draft on %s. No ticket is opened, assigned or changed and no "
        "email is answered." % (draft["version"], item_read["id"]),
        "", HEADING, "", "| # | Matter | Finding | The customer's words | Source | Mark |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        matter = "Whole item" if r["matter"] == 0 else "Matter %d" % r["matter"]
        words = '"%s"' % _plain(r["quote"]) if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, matter, _cell(r["finding"]), words, _cell(r["source"]),
                                                         r["mark"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names EML-4201"        prints the item id
    print(find_item_id(" ".join(sys.argv[1:])))
