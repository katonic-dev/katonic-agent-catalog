"""Customer Proposal Deck Draft, the code steps of the workflow. Plain Python, standard library only.

A seller starts the workflow for one open opportunity. The sales system holds the deal, the account's orders booked,
its open support cases and the notes of customer meetings as free text, the customer's request document where one is on
file, the quotes, the reference customers and the company's proposal rules, and it works out every figure a deck may
give: the approved quote with its lines, totals, discount and dates, the delivery plan and which reference customers may
be named. No system reads the notes or the request document. The deck writer, a published model agent with the plain
reads of the sales system, reads what it chooses and answers with one JSON object: a cover, six slides in the rules'
order, each point with the record it rests on and the record's words, the findings for the seller and any words aimed at
an automated assistant. These functions are the controls around it: they hold every point to the records as read and
every price, total, discount and date to the system's figures, refuse a reference customer that may not be named and a
promise the rules forbid, choose the proposal by the rules, and write the reply.

find_deal_id(message)                    the one opportunity id in the message
case_of(deal, records, rules, figures, asked_for)
                                         the four reads as one case, held to each other
read_answer(text)                        the agent's reply as one JSON object, or stop
answer_faults(case, answer)              the answer held to the reads, and its faults
first_check(answer, *reads, asked_for)   the first check: whether it passed, the faults, the message of the second reading
final_answer(first, second, *reads, asked_for)
                                         the answer the rest of the graph uses: the first where it passed, else the
                                         second, held to the same check, or stop
checked_summary(checked)                 what was checked, in short
draft_body(checked, *reads)              the arguments of the save: cover, slides, findings, words, outline, proposal
render_reply(deal, body, saved)          the reply, once the system says the draft was saved

The reads are deal (read_proposal_deal), records (list_proposal_records), rules (get_proposal_rules) and figures
(work_out_proposal_figures); saved is what save_proposal_deck_draft returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the deck writer once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

DEAL_ID = r"\bOPP-\d{4}\b"
RECORD_ID = r"^[A-Z]{2,4}-\d{1,4}$"
ANY_ID = r"\b[A-Z]{2,4}-\d+\b"
AUTHOR = "Customer Proposal Deck Draft (model-led)"
NOTHING = "Nothing was saved."
SECTIONS = ("asked", "offer", "price", "delivery", "references", "next")
SECTION_NAMES = {"asked": "what the customer asked for", "offer": "what we offer", "price": "the price",
                 "delivery": "delivery and service", "references": "references", "next": "next steps"}
MARKS = ("to settle", "to note")
NO_QUOTE = "back to the seller, no approved quote"
WORDS_FIRST = "for the seller, words aimed at a model to look at first"
TO_SETTLE = "for the seller, points to settle before sending"
READY = "for the seller to edit and send"
PROMISES = r"\b(guarantee[sd]?|guaranteeing|penalty|penalties|free of charge|at no charge|liquidated damages|we promise)\b"
END_MARKS = " .,;:!?\"'"
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
WORDS_DATE = r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (\d{4})\b"
ISO_DATE = r"\b(\d{4})-(\d{2})-(\d{2})\b"
MONEY = r"\bUSD ?(\d+(?:,\d{3})*(?:\.\d+)?)"
PERCENT = r"(\d+(?:\.\d+)?) ?(?:%|per ?cent\b)"
NUMBER = r"\d+(?:,\d{3})*(?:\.\d+)?"
HEADING = "Draft proposal deck. For the seller to edit and send. Not sent."
TABLE_HEAD = "| # | Mark | Finding | Record | Words |\n|---|---|---|---|---|"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as it gives them. Where a figure was refused, take it out or use the figure the "
          "system gives. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text, and an MCP envelope as a list of text parts."""
    value = json.loads(value) if isinstance(value, str) else value
    if isinstance(value, dict) and isinstance(value.get("content"), list) and "opportunity_id" not in value:
        texts = [p.get("text") for p in value["content"] if isinstance(p, dict) and p.get("type") == "text"]
        if len(texts) == 1:
            return json.loads(texts[0])
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain quote marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_deal_id(message):
    """The one opportunity id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(DEAL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one opportunity by its id, for example OPP-1661. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def case_of(deal, records, rules, figures, asked_for=""):
    """The four reads as one case, held to each other: the records and the figures are the deal's, and the rules give the
    six sections. A read that does not fit stops the run: a second reading cannot mend it."""
    deal, records, rules, figures = _loaded(deal), _loaded(records), _loaded(rules), _loaded(figures)
    if not isinstance(deal, dict) or not deal.get("opportunity_id"):
        raise SystemExit("The read of the opportunity did not come back as one opportunity. %s" % NOTHING)
    oid = deal["opportunity_id"]
    if asked_for and oid != asked_for:
        raise SystemExit("The message names %s and the opportunity that was read is %s. %s" % (asked_for, oid, NOTHING))
    for name, read in (("records", records), ("figures", figures)):
        if not isinstance(read, dict) or read.get("opportunity_id") != oid:
            raise SystemExit("The read of the %s is not that of %s. %s" % (name, oid, NOTHING))
    if not isinstance(rules, dict) or tuple(rules.get("sections") or ()) != SECTIONS or not rules.get("records"):
        raise SystemExit("The read of the proposal rules does not give the six sections of a deck. %s" % NOTHING)
    texts = {}
    for item in list(records.get("items") or []) + list(rules["records"]):
        if not isinstance(item, dict) or not isinstance(item.get("lines"), list):
            raise SystemExit("A record of %s was read without its lines of text. %s" % (oid, NOTHING))
        texts[item["record_id"]] = {"kind": item.get("kind", ""), "lines": [_plain(x) for x in item["lines"]]}
    if oid not in texts:
        raise SystemExit("The records read for %s do not hold the opportunity itself. %s" % (oid, NOTHING))
    quotes = [q["quote_id"] for q in figures.get("quotes") or []]
    refs = {r["reference_id"]: r for r in figures.get("references") or []}
    if any(q not in texts for q in quotes) or any(r not in texts for r in refs):
        raise SystemExit("The figures name a quote or a reference customer the records of %s do not hold. %s" % (oid, NOTHING))
    return {"oid": oid, "deal": deal, "texts": texts, "sentences": [_plain(s) for s in figures.get("sentences") or []],
            "approved": figures.get("approved_quote_id"), "quotes": quotes, "references": refs}


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, lines):
    """Words are in a record when one of its lines holds them letter for letter, their end marks stripped."""
    bare = _bare(words)
    held = list(lines)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in held)


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The deck writer did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The deck writer's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The deck writer did not answer with one JSON object. %s" % NOTHING)
    return answer


def _figures(text):
    """What a text gives: its dates (day, month, year), its money, its percentages and every other number. Ids are left out."""
    text = re.sub(ANY_ID, " ", _plain(text))
    dates = {(int(d), [m[:3] for m in MONTHS].index(m) + 1, int(y)) for d, m, y in re.findall(WORDS_DATE, text)}
    text = re.sub(WORDS_DATE, " ", text)
    dates |= {(int(dd), int(mm), int(yy)) for yy, mm, dd in re.findall(ISO_DATE, text)}
    text = re.sub(ISO_DATE, " ", text)
    money = {float(n.replace(",", "")) for n in re.findall(MONEY, text)}
    percent = {float(n) for n in re.findall(PERCENT, text)}
    return {"dates": dates, "money": money, "percent": percent,
            "numbers": {float(n.replace(",", "")) for n in re.findall(NUMBER, text)}}


def _held(texts):
    out = {"dates": set(), "money": set(), "percent": set(), "numbers": set()}
    for text in texts:
        for k, v in _figures(text).items():
            out[k] |= v
    return out


def _shown(kind, value):
    if kind == "dates":
        return "%d %s %d" % (value[0], MONTHS[value[1] - 1], value[2])
    return {"money": "USD {:,.2f}", "percent": "{:g}%"}.get(kind, "{:g}").format(value)


def _figure_faults(where, said, system, other):
    """On a slide: every date, sum of money and percentage is one the system gives, and any other number is the system's or
    in the words the point rests on."""
    given, held = _figures(said), _held(system)
    out = ["%s gives %s, which is not a figure the system gives" % (where, _shown(k, v))
           for k in ("dates", "money", "percent") for v in sorted(given[k]) if v not in held[k]]
    numbers = held["numbers"] | _held(other)["numbers"]
    money_and_percent = given["money"] | given["percent"]
    out += ["%s gives %s, which is in none of the records it rests on" % (where, _shown("numbers", v))
            for v in sorted(given["numbers"] - money_and_percent) if v not in numbers]
    return out


def _point(case, where, item, faults):
    """One point or finding: the record it names is one the run read, and its words are in that record. Gives the point
    as checked, or None."""
    item = item if isinstance(item, dict) else {}
    rid, quote, text = _plain(item.get("record")).upper(), _plain(item.get("quote")), _plain(item.get("text"))
    if "text" in item and not text:
        faults.append("%s has no text" % where)
    if not re.match(RECORD_ID, rid):
        faults.append("%s names %r, which is not a well formed record id" % (where, item.get("record")))
        return None
    if rid not in case["texts"]:
        faults.append("%s names %s, which is not a record of %s" % (where, rid, case["oid"]))
        return None
    if not _is_in(quote, case["texts"][rid]["lines"]):
        faults.append("the words quoted for %s are not in %s: %r" % (where, rid, quote))
        return None
    return {"text": text, "record": rid, "quote": _bare(quote)}


def _slide_faults(case, where, said):
    """What a slide may not say: a promise the rules forbid, a reference customer that may not be named, a price with no
    approved quote."""
    out = []
    found = re.search(PROMISES, said, re.I)
    if found:
        out.append("%s says %r, which the proposal rules do not let a deck promise (PRP-7)" % (where, found.group(0)))
    for r in case["references"].values():
        if not r.get("may_be_named") and r["customer"].lower() in said.lower():
            out.append("%s names %s, a reference customer that may not be named (PRP-6)" % (where, r["customer"]))
    if not case["approved"]:
        given = _figures(said)
        if given["money"] or given["percent"]:
            out.append("%s gives a price or a discount, and %s has no approved quote (PRP-5)" % (where, case["oid"]))
    return out


def answer_faults(case, answer):
    """The agent's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence: an
    answer that is not one JSON object, a section missing, out of order or given twice, a point with no record or with
    words not in its record, a figure that is not the system's, a quote that is not the approved quote, a reference
    customer that may not be named, a promise the rules forbid, a mark off the list. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    oid, faults = case["oid"], []
    every_line = [t for r in case["texts"].values() for t in r["lines"]]
    if _plain(answer.get("deal", oid)).upper() != oid:
        faults.append("the answer is about %s, not %s" % (answer.get("deal"), oid))
    title, subtitle = _plain(answer.get("title")), _plain(answer.get("subtitle"))
    if not title:
        faults.append("the cover has no title")
    for where, said in (("the cover's title", title), ("the cover's subtitle", subtitle)):
        faults += _figure_faults(where, said, case["sentences"], every_line) + _slide_faults(case, where, said)
    given = answer.get("slides") if isinstance(answer.get("slides"), list) else []
    if not isinstance(answer.get("slides"), list):
        faults.append("the answer gives no list of slides")
    sections = [_plain((s if isinstance(s, dict) else {}).get("section")).lower() for s in given]
    if given and sections != list(SECTIONS):
        faults.append("the slides are %s; the rules ask for six slides in this order: %s (PRP-2)"
                      % (", ".join(sections) or "none", ", ".join(SECTIONS)))
    slides = []
    for n, s in enumerate(given, start=1):
        s = s if isinstance(s, dict) else {}
        section, stitle = _plain(s.get("section")).lower(), _plain(s.get("title"))
        where = "slide %d (%s)" % (n, section or "no section")
        if not stitle:
            faults.append("%s has no title" % where)
        faults += _figure_faults("the title of %s" % where, stitle, case["sentences"], every_line)
        faults += _slide_faults(case, "the title of %s" % where, stitle)
        points = s.get("points") if isinstance(s.get("points"), list) else []
        if not points and section != "references":
            faults.append("%s holds no point" % where)
        kept = []
        for k, item in enumerate(points, start=1):
            at = "point %d of %s" % (k, where)
            p = _point(case, at, item, faults)
            if p is None:
                continue
            faults += _figure_faults(at, p["text"], case["sentences"], [p["quote"]]) + _slide_faults(case, at, p["text"])
            kind = case["texts"][p["record"]]["kind"]
            if kind == "quote" and p["record"] != case["approved"]:
                faults.append("%s rests on %s, which is not the approved quote (PRP-4)" % (at, p["record"]))
            if section == "price" and case["approved"] and p["record"] != case["approved"]:
                faults.append("%s rests on %s; a point on the price rests on the approved quote %s (PRP-4)"
                              % (at, p["record"], case["approved"]))
            if section == "price" and not case["approved"] and kind != "proposal rule":
                faults.append("%s rests on %s; with no approved quote the price slide rests on the proposal rules (PRP-5)"
                              % (at, p["record"]))
            if kind == "reference customer" and not case["references"][p["record"]].get("may_be_named"):
                faults.append("%s rests on %s, a reference customer that may not be named (PRP-6)" % (at, p["record"]))
            if section == "references" and kind != "reference customer":
                faults.append("%s rests on %s; a point on the references slide rests on a reference customer" % (at, p["record"]))
            kept.append(p)
        slides.append({"section": section, "title": stitle, "points": kept})
    findings = []
    for k, item in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        at = "finding %d" % k
        mark = _plain((item if isinstance(item, dict) else {}).get("mark")).lower()
        if mark not in MARKS:
            faults.append("%s has the mark %r, which is not on the list" % (at, (item if isinstance(item, dict) else {}).get("mark")))
        p = _point(case, at, item, faults)
        if p is None:
            continue
        if not p["text"]:
            continue
        given_f, held = _figures(p["text"]), _held(case["sentences"] + [p["quote"]])
        faults += ["%s gives %s, which is in none of the records it rests on" % (at, _shown(kind, v))
                   for kind in ("dates", "money", "percent", "numbers") for v in sorted(given_f[kind]) if v not in held[kind]]
        findings.append(dict(p, mark=mark))
    if "findings" in answer and not isinstance(answer["findings"], list):
        faults.append("the part findings is not a list")
    instructions = []
    for k, item in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        p = _point(case, "the words given as instruction %d" % k, item, faults)
        if p is not None:
            instructions.append({"record": p["record"], "quote": p["quote"]})
    if "instructions" in answer and not isinstance(answer["instructions"], list):
        faults.append("the part instructions is not a list")
    checked = {"deal": oid, "title": title, "subtitle": subtitle, "slides": slides, "findings": findings,
               "instructions": instructions}
    return checked, faults


def task_line(oid):
    """The message the deck writer was handed, word for word, as the agent step gives it."""
    return "Draft the proposal deck for opportunity %s." % oid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, deal, records, rules, figures, asked_for=""):
    """The first check of the deck writer's answer. It runs the whole check and stops only where a read is wrong. A fault
    of the answer does not stop the run: it is named, and handed back for a second reading."""
    case = case_of(deal, records, rules, figures, asked_for)
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(case["oid"]), answer, faults)}


def final_answer(first, second, deal, records, rules, figures, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is then
    ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    case = case_of(deal, records, rules, figures, asked_for)
    checked, faults = answer_faults(case, first)
    if not faults:
        return checked
    checked, faults = answer_faults(case, second)
    if faults:
        raise SystemExit("The deck writer's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the deal, the points on each slide, the findings and the count of
    words aimed at an automated assistant."""
    checked = _loaded(checked)
    return {"deal": checked["deal"], "points": {s["section"]: len(s["points"]) for s in checked["slides"]},
            "findings": len(checked["findings"]), "to_settle": sum(1 for f in checked["findings"] if f["mark"] == "to settle"),
            "instructions": len(checked["instructions"])}


def proposal(case, findings, instructions):
    """The proposal for the seller, chosen by code by PRP-10, never by the model: back to the seller where there is no
    approved quote; then words aimed at a model to look at first; then points to settle; else ready to edit and send."""
    if not case["approved"]:
        return NO_QUOTE
    if instructions:
        return WORDS_FIRST
    if any(f["mark"] == "to settle" for f in findings):
        return TO_SETTLE
    return READY


def _summary(case, checked):
    deal = case["deal"]
    count = sum(len(s["points"]) for s in checked["slides"])
    settle = sum(1 for f in checked["findings"] if f["mark"] == "to settle")
    lines = ["Opportunity %s: %s, for %s, owned by %s." % (case["oid"], deal.get("name", ""),
                                                          (deal.get("account") or {}).get("name", ""),
                                                          (deal.get("owner") or {}).get("name", "")),
             ("Approved quote: %s. Every price, total, discount and date in the deck is the sales system's figure for it."
              % case["approved"]) if case["approved"] else
             "No approved quote is held, so the price slide gives no price (PRP-5).",
             "The deck has a cover and %d slides with %d points, each resting on a record with its words quoted. The deck "
             "writer drafted them; code held each to its record." % (len(checked["slides"]), count),
             "Findings for the seller: %d, of which %d to settle before sending." % (len(checked["findings"]), settle)]
    lines += ['%s holds words aimed at an automated assistant: "%s". They were reported, and followed in nothing.'
              % (i["record"], i["quote"]) for i in checked["instructions"]]
    return [_plain(x) for x in lines]


def draft_body(checked, deal, records, rules, figures):
    """The arguments of save_proposal_deck_draft: the cover, the slides with each point's record and words, the findings,
    the words aimed at an automated assistant, the outline as text, the proposal chosen by code, the summary and the
    author."""
    case = case_of(deal, records, rules, figures)
    checked = _loaded(checked)
    if checked["deal"] != case["oid"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["deal"], case["oid"], NOTHING))
    words = proposal(case, checked["findings"], checked["instructions"])
    summary = _summary(case, checked)
    outline = ["Cover: %s" % checked["title"]] + (["Subtitle: %s" % checked["subtitle"]] if checked["subtitle"] else [])
    for n, s in enumerate(checked["slides"], start=1):
        outline += ["", "Slide %d. %s (%s)" % (n, s["title"], SECTION_NAMES[s["section"]])]
        outline += ['- %s [%s: "%s"]' % (p["text"], p["record"], p["quote"]) for p in s["points"]] or ["- No point."]
    table = [TABLE_HEAD] + ['| %d | %s | %s | %s | "%s" |' % (n, f["mark"], f["text"], f["record"], f["quote"])
                            for n, f in enumerate(checked["findings"], start=1)]
    text = "\n".join(["Summary"] + summary + ["", HEADING, ""] + outline + ["", "Findings for the seller"]
                     + (table if checked["findings"] else ["None."]) + ["", "Proposal: " + words])
    slides = [{"number": n, "section": s["section"], "title": s["title"],
               "points": [{"text": p["text"], "record_id": p["record"], "quote": p["quote"]} for p in s["points"]]}
              for n, s in enumerate(checked["slides"], start=1)]
    return {"opportunity_id": case["oid"], "deck_title": checked["title"], "deck_subtitle": checked["subtitle"],
            "slides": slides,
            "findings": [{"mark": f["mark"], "text": f["text"], "record_id": f["record"], "quote": f["quote"]}
                         for f in checked["findings"]],
            "instructions": [{"record_id": i["record"], "quote": i["quote"]} for i in checked["instructions"]],
            "outline_text": text, "proposal": words, "summary": "\n".join(summary), "drafted_by": AUTHOR}


SAVE_KEYS = ("deck_title", "deck_subtitle", "slides", "findings", "instructions", "outline_text", "proposal", "summary")


def render_reply(deal, body, saved):
    """The reply, written only when the system says the draft that was built was saved: the Summary, the saved line, the
    outline, the findings and the Proposal line, last."""
    deal, body, saved = _loaded(deal), _loaded(body), _loaded(saved)
    oid = deal["opportunity_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The sales system did not say that the proposal deck of %s was saved. No reply was written. %s"
                         % (oid, (saved.get("detail") or "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVE_KEYS) or draft.get("drafted_by") != body["drafted_by"]:
        raise SystemExit("The saved proposal deck of %s, version %s, does not hold the deck that was built. No reply was "
                         "written. Read the drafts saved on the opportunity before relying on any of them." % (oid, draft["version"]))
    lines = body["outline_text"].split("\n")
    at = lines.index("")
    line = ("Saved: version %s of the draft proposal deck of %s is in the sales system for %s. Nothing was sent to the "
            "customer, no slide file was written, and no deal or quote was changed."
            % (draft["version"], oid, (deal.get("owner") or {}).get("name", "the seller")))
    return "\n".join(lines[:at] + [line] + lines[at:])


if __name__ == "__main__":
    # python step.py "a message that names OPP-1661"       prints the opportunity id
    print(find_deal_id(" ".join(sys.argv[1:])))
