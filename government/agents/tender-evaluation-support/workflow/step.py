"""Tender Evaluation Support, the code steps of the workflow. Plain Python, standard library only.

Three model agents do the reading, one after the other. The bid reader reads every bid of the tender from its own papers
and gives, for each bid, the papers present and missing, the price as each paper states it, the validity, the time
received as stamped, the signature, the certificates, any variant it offers, and for each requirement and award criterion
the tender published the passage that answers it, or that none does. The rules checker is given the checked reading, pulls
the rules, the timetable, the marks and the system's figures, and writes for each rule TE-1 to TE-8 and each bid its finding,
its mark and what it rests on. The summary writer is given both and writes the summary for the evaluation committee chair,
lot by lot, in the bids' own words. No agent scores, ranks or names a winner: the evaluators score, the system works out the
sums, and the committee and the authority decide. Code holds every quote, figure and id of the three answers to what was
read before anything is saved.

find_tender_id(message)                          the one tender id in the message
checked_file(file, asked_for)                    holds the read of the tender as published to the one asked for, or stops
parse_answer(answer, what)                       a model agent's answer as a dict
reading_faults(file, answer)                     the bid reader's answer held to the papers, and its faults
first_reading_check(file, answer)                the first check of the reading, and the message of its second reading
final_reading(file, first, second)               the checked reading: the first where it passed, else the second's
checker_message(checked)                         the message the rules checker is handed
findings_faults(file, checked, answer, figures)  the rules checker's answer held to the papers and the figures, and its faults
first_findings_check(...)                        the first check of the findings, and the message of its second reading
final_findings(file, checked, first, second, figures)   the checked rows of the findings
writer_message(file, checked, rows)              the message the summary writer is handed
summary_faults(file, checked, rows, figures, answer)    the summary writer's answer held to the findings, and its faults
first_summary_check(...)                         the first check of the summary, and the message of its second reading
final_summary(...)                               the checked sentences of the summary
proposal(file, rows, checked)                    the one proposal, by the first rule that holds
save_body(...)                                   the arguments of save_evaluation_summary
render_reply(...)                                the reply

file is what get_tender_as_published returns with the words of every paper, checked what final_reading gives, figures
what work_out_tender_figures returns and saved what save_evaluation_summary returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then decides
on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

TENDER_ID = r"\bTND-\d{4}\b"
RECORD_ID = re.compile(r"^(?:TND-\d{4}|LOT-\d{4}-\d{1,2}|BID-\d{4}|BDP-\d{4}-\d|RQ-\d{4}-\d{1,2}|AC-\d{4}-\d{1,2}"
                       r"|STF-\d{3}|BUS-\d{4}|TE-[1-8]|ROW-\d{1,3})$")
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Tender Evaluation Support (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft evaluation summary. For the evaluation committee chair. Not issued."
NO_FLAG = "for the evaluation committee, the ranking as worked out, no flag"
FLAGS = "for the evaluation committee, flags to settle in moderation"
MISSING = "back to the evaluators, marks missing"
DISAGREE = "for the evaluation committee chair, the records disagree"
SILENT = "for the procurement manager, the rules do not cover it"
RULES = ("TE-1", "TE-2", "TE-3", "TE-4", "TE-5", "TE-6", "TE-7", "TE-8", "variant bid")
SUBJECTS = {"TE-1": "documents", "TE-2": "bid validity", "TE-3": "time of receipt", "TE-4": "weighted score and rank",
            "TE-5": "spread of marks", "TE-6": "abnormally low price", "TE-7": "identical prices",
            "TE-8": "price fixed by the buyer", "variant bid": ""}
MARKS = ("met", "not met", "flag", "worked out", "does not apply", "missing", "disagree", "rules silent")
OPEN = ("flag", "not met", "missing", "disagree", "rules silent")
PARTS = ("offers", "rules", "missing", "same words", "settle")
FORM = "form of tender"
SCHEDULE = "pricing schedule"
KINDS = (FORM, SCHEDULE, "method statement", "public liability insurance certificate", "tax clearance certificate")
DIFFER = "The reading and the sum differ."
RULE_FIGURES = "TE-2 90 days; TE-5 3; TE-6 20% 15%"
NOT_SAID = re.compile(r"\b(?:winners?|wins?|winning|best|preferred|prefer|recommends?|recommended|recommendation|"
                      r"should be awarded|award (?:it|the contract|the lot) to|strongest|weakest|better than|worse than|"
                      r"first choice|top[- ]ranked|ranks? (?:first|second|third|highest|lowest|top)|"
                      r"ranked (?:first|second|third|highest|lowest|top)|most advantageous)\b", re.I)
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")
FILE_KEYS = ("id", "title", "procedure", "text", "lots", "bids", "evaluation_committee")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _bare(text):
    return _plain(text).strip(END_MARKS)


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _in(quote, text):
    """True when the quote stands in the text, letter for letter, with the end marks at either end stripped."""
    bare = _bare(quote)
    held = _plain(text)
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == _bare(held)


def read_date(text):
    """1 March 2027, 1 Mar 2027 or 2027-03-01 as 2027-03-01; None when it is not a date."""
    text = _plain(text)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    word = found.group(2).lower() if found else ""
    for month, name in enumerate(FULL_MONTHS, start=1):
        if word in (name, name[:3]) and 1 <= int(found.group(1)) <= 31:
            return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1)))
    return None


def read_time(text):
    """20 November 2026 at 12:04, 20 Nov 2026 12:04 or 2026-11-20T12:04 as 2026-11-20T12:04; None when it is not one."""
    text = _plain(text).replace(",", " ")
    found = re.fullmatch(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}):(\d{2})(?::\d{2})?", text)
    if found:
        return "%sT%s:%s" % found.groups()
    found = re.fullmatch(r"(\d{1,2} [A-Za-z]+ \d{4})(?: at)? (\d{1,2}):(\d{2})", " ".join(text.split()))
    if found and read_date(found.group(1)) and int(found.group(2)) < 24 and int(found.group(3)) < 60:
        return "%sT%02d:%s" % (read_date(found.group(1)), int(found.group(2)), found.group(3))
    return None


def _written(iso):
    year, month, day = iso[:10].split("-")
    return "%d %s %s" % (int(day), SHORT_MONTHS[int(month) - 1], year)


def figures_in(text):
    """The dates (as 2027-03-01) and the other figures a text holds. Ids are not figures."""
    text = re.sub(ID_LIKE, " ", str(text))
    dates = set()

    def keep(found):
        iso = read_date(found.group(0))
        if iso:
            dates.add(iso)
            return " "
        return found.group(0)

    text = re.sub(r"\b\d{4}-\d{2}-\d{2}(?=\b|T)", keep, text)
    text = re.sub(r"\b\d{1,2} [A-Za-z]{3,9} \d{4}\b", keep, text)
    numbers = {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    return dates, numbers


def find_tender_id(message):
    """The one tender id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(TENDER_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one tender by its id, for example TND-9101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the tender as published with the words of every paper, held to the tender asked for."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the tender did not come back as one tender. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the tender that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the evaluation is written from. %s"
                         % (file["id"], ", ".join(missing), NOTHING))
    if not file["bids"] or any(not p.get("text") for b in file["bids"] for p in b["papers"]):
        raise SystemExit("The read of %s does not give the words of every paper: read it with the words. %s"
                         % (file["id"], NOTHING))
    return file


def parse_answer(answer, what="The answer"):
    """A model agent's answer as a dict: given as a dict, as JSON text (bare, in a code fence, or with words around it),
    or as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
        if not text.startswith("{") and "{" in text and "}" in text:
            text = text[text.index("{"):text.rindex("}") + 1]
        try:
            answer = json.loads(text)
        except ValueError:
            raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    if not isinstance(answer, dict):
        raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    return answer


def _number(value):
    try:
        return float(str(value).replace(",", "").replace("USD", "").strip())
    except ValueError:
        return None


def _texts(file):
    """The words a quote may come from, by id: the tender as published and every paper of its bids."""
    out = {file["id"]: file["text"]}
    for b in file["bids"]:
        out.update({p["paper_id"]: p["text"] for p in b["papers"]})
    return out


def shared_words(file):
    """The lines that the method statements of two or more tenderers on one lot give word for word, each with the lot,
    the bids and the papers. Headings and short lines are left out."""
    out = []
    for lot in file["lots"]:
        seen = {}
        for b in [x for x in file["bids"] if x["lot_id"] == lot["lot_id"]]:
            for p in [x for x in b["papers"] if x["kind"] == "method statement"]:
                for line in {_plain(x) for x in p["text"].splitlines() if len(_plain(x)) >= 60}:
                    seen.setdefault(line, []).append((b["bid_id"], b["tenderer_id"], p["paper_id"]))
        for line, where in seen.items():
            if len({w[1] for w in where}) > 1:
                out.append({"lot": lot["lot_id"], "bids": [w[0] for w in where], "papers": [w[2] for w in where],
                            "words": line})
    return out


def _lot(file, lot_id):
    return next(x for x in file["lots"] if x["lot_id"] == lot_id)


def _to_answer(lot):
    return [r["id"] for r in lot["requirements"]] + [c["id"] for c in lot["award_criteria"]]


# ---------------------------------------------------------------- the bid reader
def _part(item, bid, papers, name, faults, need=True):
    """One fact with its paper and quote: the paper is one of the bid's and the quote is in it."""
    if not isinstance(item, dict) or not _bare(item.get("quote")):
        if need:
            faults.append("%s gives no %s with its words" % (bid, name))
        return None
    pid = _bare(item.get("paper")).upper()
    if pid not in papers:
        faults.append("the %s of %s names %s, which is not a paper of the bid" % (name, bid, pid or "no paper"))
        return None
    if not _in(item.get("quote"), papers[pid]["text"]):
        faults.append("the quote given for the %s of %s is not in %s" % (name, bid, pid))
        return None
    return pid


def reading_faults(file, answer):
    """The bid reader's answer held to the papers: the tender is the one read; every bid is answered once; its papers
    and the kinds missing are the ones the bid has; every quote is in its paper; every price is a figure its quote gives,
    one from the form of tender and one from the pricing schedule; the validity a date its quote gives; the time received
    a date and time its quote gives; one answer for each requirement and award criterion of the bid's lot, with its words
    or with none. Gives the checked reading, or None, and the list of faults, each a short sentence. It stops nothing:
    the caller decides."""
    file = _loaded(file)
    try:
        answer = parse_answer(answer, "The reading of the bids")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    faults, out, seen = [], [], set()
    held = {b["bid_id"]: b for b in file["bids"]}
    if _bare(answer.get("tender")).upper() != file["id"]:
        faults.append("the reading is for %s, not %s" % (_plain(answer.get("tender")) or "no tender", file["id"]))
    given = answer.get("bids") if isinstance(answer.get("bids"), list) else []
    if not isinstance(answer.get("bids"), list):
        faults.append("the reading must give the bids as a list")
    for item in given:
        item = item if isinstance(item, dict) else {}
        bid = _bare(item.get("bid")).upper()
        if bid not in held:
            faults.append("%s is not a bid of %s" % (bid or "a bid with no id", file["id"]))
            continue
        if bid in seen:
            faults.append("%s is answered twice" % bid)
            continue
        seen.add(bid)
        b = held[bid]
        papers = {p["paper_id"]: p for p in b["papers"]}
        listed = {_bare(x).upper() for x in item.get("papers") or []} if isinstance(item.get("papers"), list) else set()
        if listed != set(papers):
            faults.append("the papers given for %s are not the papers the bid holds" % bid)
        missing = sorted({_bare(x).lower() for x in item.get("missing") or []} if isinstance(item.get("missing"), list) else [])
        if missing != sorted(b.get("kinds_not_held") or []):
            faults.append("the papers missing given for %s are not the kinds the bid lacks" % bid)
        prices, by_paper = [], set()
        for x in item.get("prices") if isinstance(item.get("prices"), list) else []:
            pid = _part(x, bid, papers, "price", faults)
            if not pid:
                continue
            amount = _number(x.get("amount"))
            if amount is None or amount not in figures_in(x["quote"])[1]:
                faults.append("the price given from %s is not a figure its quote gives" % pid)
                continue
            if pid in by_paper:
                faults.append("%s gives two prices from %s; a variant goes under variant" % (bid, pid))
                continue
            by_paper.add(pid)
            prices.append({"paper": pid, "kind": papers[pid]["kind"], "amount": amount, "quote": _bare(x["quote"])})
        for kind in (FORM, SCHEDULE):
            if kind not in (b.get("kinds_not_held") or []) and kind not in [p["kind"] for p in prices]:
                faults.append("%s gives no price from its %s" % (bid, kind))
        validity = item.get("validity") if isinstance(item.get("validity"), dict) else {}
        until = None
        if _part(validity, bid, papers, "validity", faults):
            until = read_date(validity.get("until"))
            if until is None or until not in figures_in(validity["quote"])[0]:
                faults.append("the validity given for %s is not the date its quote gives" % bid)
        received = item.get("received") if isinstance(item.get("received"), dict) else {}
        when = None
        if _part(received, bid, papers, "time received", faults):
            when = read_time(received.get("at"))
            stamped = [read_time(m) for m in re.findall(r"\d{1,2} [A-Za-z]+ \d{4},? (?:at )?\d{1,2}:\d{2}", received["quote"])]
            if when is None or when not in stamped:
                faults.append("the time received given for %s is not the date and time its quote gives" % bid)
        signature = item.get("signature") if isinstance(item.get("signature"), dict) else {}
        signed = _part(signature, bid, papers, "signature", faults, need=FORM not in (b.get("kinds_not_held") or []))
        certificates = []
        for x in item.get("certificates") if isinstance(item.get("certificates"), list) else []:
            pid = _part(x, bid, papers, "certificate", faults)
            if pid and _bare(x.get("holder")).lower() not in _plain(x["quote"]).lower():
                faults.append("the holder given for %s is not in its quote" % pid)
            elif pid:
                certificates.append({"paper": pid, "holder": _bare(x["holder"]), "quote": _bare(x["quote"])})
        variant = None
        if isinstance(item.get("variant"), dict) and _bare(item["variant"].get("quote")):
            pid = _part(item["variant"], bid, papers, "variant", faults)
            variant = {"paper": pid, "quote": _bare(item["variant"]["quote"])} if pid else None
        lot = _lot(file, b["lot_id"])
        wanted, answers, done = _to_answer(lot), [], set()
        for x in item.get("answers") if isinstance(item.get("answers"), list) else []:
            x = x if isinstance(x, dict) else {}
            to = _bare(x.get("to")).upper()
            if to not in wanted:
                faults.append("%s answers %s, which is not a requirement or award criterion of %s" % (bid, to or "nothing", lot["lot_id"]))
                continue
            if to in done:
                faults.append("%s answers %s twice" % (bid, to))
                continue
            done.add(to)
            if not _bare(x.get("quote")):
                answers.append({"to": to, "paper": "", "quote": ""})
            elif _part(x, bid, papers, "answer to %s" % to, faults):
                answers.append({"to": to, "paper": _bare(x["paper"]).upper(), "quote": _bare(x["quote"])})
        faults += ["%s gives no answer for %s" % (bid, to) for to in wanted if to not in done]
        notes = []
        for x in item.get("notes") if isinstance(item.get("notes"), list) else []:
            pid = _part(x, bid, papers, "note", faults)
            if pid and not _plain(x.get("note")):
                faults.append("a note on %s says nothing" % pid)
            elif pid:
                notes.append({"paper": pid, "quote": _bare(x["quote"]), "note": _sentence(x["note"])})
        out.append({"bid": bid, "lot": b["lot_id"], "tenderer": "%s %s" % (b["tenderer_id"], b.get("tenderer_name") or ""),
                    "variant_of": b.get("variant_of"), "papers": sorted(papers), "missing": missing, "prices": prices,
                    "validity": {"paper": _bare(validity.get("paper")).upper(), "until": until,
                                 "quote": _bare(validity.get("quote"))},
                    "received": {"paper": _bare(received.get("paper")).upper(), "at": when, "quote": _bare(received.get("quote"))},
                    "signature": {"paper": signed or "", "quote": _bare(signature.get("quote")) if signed else ""},
                    "certificates": certificates, "variant": variant, "answers": sorted(answers, key=lambda a: wanted.index(a["to"])),
                    "unanswered": [a["to"] for a in answers if not a["quote"]], "notes": notes})
    faults += ["%s is not answered" % bid for bid in held if bid not in seen]
    if faults:
        return None, list(dict.fromkeys(faults))
    order = list(held)
    out.sort(key=lambda x: order.index(x["bid"]))
    ask = [{"bid_id": x["bid"], "prices": [{"paper_id": p["paper"], "amount_usd": p["amount"]} for p in x["prices"]],
            "valid_until": x["validity"]["until"], "received_at": x["received"]["at"]} for x in out]
    checked = {"tender_id": file["id"], "bids": out, "ask_bids": ask}
    checked["message"] = ("Check the bids of tender %s against the evaluation rules TE-1 to TE-8. The tender and the facts "
                          "read off its bids, each held to the papers' words, and the question for the system's figures "
                          "are in this JSON object:\n%s" % (file["id"], json.dumps(
                              {"tender": _tender_view(file), "bids": out, "figures question": {"bids": ask}},
                              ensure_ascii=False)))
    return checked, []


def _tender_view(file):
    return {"id": file["id"], "title": file["title"], "procedure": file["procedure"],
            "lots": [{"lot": x["lot_id"], "title": x["title"], "fixed price": x.get("fixed_price_usd"),
                      "requirements": [{"id": r["id"], "title": r["title"], "text": r["text"]} for r in x["requirements"]],
                      "criteria": [{"id": c["id"], "name": c["name"], "weight": c["weight"]} for c in x["award_criteria"]]}
                     for x in file["lots"]]}


def check_reading(file, answer, again=False):
    """The bid reader's answer held to the papers, strictly. Any fault stops the run before anything is saved."""
    file = _loaded(file)
    checked, faults = reading_faults(file, answer)
    if faults:
        raise SystemExit("The reading of the bids of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def checker_message(checked):
    """The message the rules checker is handed: the tender and the facts that were held."""
    checked = _loaded(checked)
    if not isinstance(checked, dict) or not checked.get("message"):
        raise SystemExit("The facts of the bids were not handed on. %s" % NOTHING)
    return checked["message"]


# ---------------------------------------------------------------- the rules checker
def _lot_figures(figures, lot_id):
    return next((x for x in figures.get("lots") or [] if x["lot_id"] == lot_id), {})


def _bid_figures(figures, lot_id, bid):
    return next((x for x in _lot_figures(figures, lot_id).get("bids") or [] if x["bid_id"] == bid), {})


def expected_rows(file, checked, figures):
    """The rows the findings must give, in order: for each lot, for each bid TE-1 to TE-3, and TE-4, TE-5 and, on a
    priced lot, TE-6 for each bid the system worked out; a variant bid row for each variant; then TE-7 on a priced lot or
    TE-8 on a lot whose price the buyer fixed. Each is (rule, subject, lot)."""
    out = []
    read = {x["bid"]: x for x in checked["bids"]}
    for lot in file["lots"]:
        fixed = lot.get("fixed_price_usd") is not None
        for b in [x for x in file["bids"] if x["lot_id"] == lot["lot_id"]]:
            out += [(r, b["bid_id"], lot["lot_id"]) for r in ("TE-1", "TE-2", "TE-3")]
            if _bid_figures(figures, lot["lot_id"], b["bid_id"]).get("worked_out"):
                out += [(r, b["bid_id"], lot["lot_id"]) for r in ("TE-4", "TE-5") + (() if fixed else ("TE-6",))]
            if b.get("variant_of") or read[b["bid_id"]].get("variant"):
                out.append(("variant bid", b["bid_id"], lot["lot_id"]))
        out.append(("TE-8" if fixed else "TE-7", lot["lot_id"], lot["lot_id"]))
    return out


def system_mark(rule, subject, lot_id, figures):
    """What the system's figures say of a rule that turns on a sum, a date or a time, or None where they settle nothing."""
    lot = _lot_figures(figures, lot_id)
    me = _bid_figures(figures, lot_id, subject)
    if rule == "TE-2" and me.get("validity_at_least_asked") is not None:
        return "met" if me["validity_at_least_asked"] else "not met"
    if rule == "TE-3" and me.get("received_after_the_end") is not None:
        return "flag" if me["received_after_the_end"] else "met"
    if rule == "TE-4":
        return "disagree" if me.get("two_prices") else "missing" if me.get("marks_missing") else "worked out"
    if rule == "TE-5":
        return "flag" if any(s["more_than_3"] for s in me.get("spreads") or []) else "met"
    if rule == "TE-6":
        low = [m for s in lot.get("scenarios") or [] for m in s["price_measures"] if m["bid_id"] == subject
               and (m["more_than_20_percent_below_the_mean"] or m.get("more_than_15_percent_below_the_second_lowest"))]
        return "flag" if low else "met"
    if rule == "TE-7":
        return "flag" if any(s["identical_prices"] for s in lot.get("scenarios") or []) else "met"
    if rule == "TE-8":
        return "does not apply"
    if rule == "variant bid":
        allowed = figures.get("variant_bids_allowed")
        return "rules silent" if allowed is None else "not met" if allowed is False else None
    return None


def worked_cell(rule, subject, lot_id, figures):
    """The figure the system worked out for a TE-4 row, as the system gives it; "-" for every other row."""
    if rule != "TE-4":
        return "-"
    out = []
    for s in _lot_figures(figures, lot_id).get("scenarios") or []:
        mine = next((r for r in s["ranking"] if r["bid_id"] == subject), None)
        if mine is None:
            continue
        text = ("%.2f, rank %d" % (mine["weighted_score"], mine["rank"]) if s["ranking_can_be_told"]
                else "%.2f" % mine["weighted_score"])
        out.append("%s %s" % (text, s["account"]) if s["account"] else text)
    return "; ".join(out) or "-"


def _held_ids(file, checked, figures):
    ids = {file["id"], *(r for r in RULES if r.startswith("TE-"))}
    for lot in file["lots"]:
        ids |= {lot["lot_id"], *_to_answer(lot)}
        ids |= {e["staff_id"] for e in _lot_figures(figures, lot["lot_id"]).get("evaluators") or []}
    for b in file["bids"]:
        ids |= {b["bid_id"], b["tenderer_id"], *(p["paper_id"] for p in b["papers"])}
    ids |= {x["staff_id"] for x in file.get("evaluation_committee") or []}
    return {x for x in ids if x}


def _rule_of(value):
    text = _bare(value).lower().replace("_", " ")
    found = re.match(r"te-?\s?([1-8])\b", text)
    if found:
        return "TE-%s" % found.group(1)
    return "variant bid" if "variant" in text else text


def findings_faults(file, checked, answer, figures):
    """The rules checker's answer held to the papers and the figures: the tender is the one read; every row the rules
    ask for is answered once and no other; every mark is on the list; every source is an id the system holds for this
    tender; every quote is in its paper; every figure and date of a finding is in its quotes, the reading of its bid or
    the system's figures for its lot; no finding names a winner. A mark the system's figures contradict is not a fault:
    the row is marked disagree and says that the reading and the sum differ. Gives the rows in order, or None, and the
    list of faults. Figures for another tender stop the run: a second reading cannot mend them."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    if not isinstance(figures, dict) or figures.get("tender_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    try:
        answer = parse_answer(answer, "The findings")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    faults, rows = [], {}
    texts, held = _texts(file), _held_ids(file, checked, figures)
    read = {x["bid"]: x for x in checked["bids"]}
    wanted = expected_rows(file, checked, figures)
    keys = {(r, s): lot for r, s, lot in wanted}
    if _bare(answer.get("tender")).upper() != file["id"]:
        faults.append("the findings are for %s, not %s" % (_plain(answer.get("tender")) or "no tender", file["id"]))
    given = answer.get("findings") if isinstance(answer.get("findings"), list) else []
    if not isinstance(answer.get("findings"), list):
        faults.append("the findings must be given as a list")
    for item in given:
        item = item if isinstance(item, dict) else {}
        rule = _rule_of(item.get("rule"))
        subject = _bare(item.get("bid") or item.get("lot")).upper()
        if rule in ("TE-7", "TE-8"):
            subject = _bare(item.get("lot")).upper() or subject
        if (rule, subject) not in keys:
            faults.append("%s for %s is not a row the rules ask for" % (rule or "a row with no rule", subject or "nothing"))
            continue
        if (rule, subject) in rows:
            faults.append("%s for %s is answered twice" % (rule, subject))
            continue
        lot_id = keys[(rule, subject)]
        here = []
        mark = _bare(item.get("mark")).lower().replace("_", " ")
        finding = _plain(item.get("finding"))
        if mark not in MARKS:
            here.append("the mark of %s for %s is %s, which is not one of %s" % (rule, subject, _plain(item.get("mark")) or "empty", ", ".join(MARKS)))
        if not finding:
            here.append("%s for %s has no finding" % (rule, subject))
        if NOT_SAID.search(finding):
            here.append("the finding of %s for %s names a winner, ranks or recommends: %s" % (rule, subject, NOT_SAID.search(finding).group(0)))
        sources = [_bare(s).upper() for s in item.get("sources") or [] if _bare(s)] if isinstance(item.get("sources"), list) else []
        if not sources:
            here.append("%s for %s names no source" % (rule, subject))
        for s in sources:
            if not RECORD_ID.match(s):
                here.append("%s for %s names %s, which is not a well formed id" % (rule, subject, s))
            elif s not in held:
                here.append("%s for %s names %s, which the system does not hold for this tender" % (rule, subject, s))
        quotes = []
        for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            src = _bare(q.get("source") or q.get("paper")).upper()
            if src not in texts:
                here.append("%s for %s quotes %s, which is not the tender or a paper of its bids" % (rule, subject, src or "nothing"))
            elif not _in(q.get("words"), texts[src]):
                here.append("a quote of %s for %s is not in %s" % (rule, subject, src))
            else:
                quotes.append({"source": src, "words": _bare(q["words"])})
        if rule == "TE-1" and mark == "met" and subject in read and read[subject]["missing"]:
            here.append("TE-1 for %s is marked met, and the reading gives papers missing" % subject)
        if rule == "variant bid" and mark in MARKS and system_mark(rule, subject, lot_id, figures) not in (None, mark):
            here.append("the variant bid row of %s is marked %s, and the tender %s variants, so it is %s" % (
                subject, mark, "says nothing of" if figures.get("variant_bids_allowed") is None else "does not allow",
                system_mark(rule, subject, lot_id, figures)))
        if not here:
            known = [q["words"] for q in quotes] + [json.dumps(_lot_figures(figures, lot_id)), RULE_FIGURES,
                                                     figures.get("end_written_out", ""), figures.get("end_of_the_tender_period", ""),
                                                     json.dumps(read.get(subject) or [x for x in checked["bids"] if x["lot"] == lot_id])]
            dates, numbers = figures_in(" ".join(known))
            said_dates, said_numbers = figures_in(finding)
            stray = sorted(_written(x) for x in said_dates - dates) + sorted("%g" % x for x in said_numbers - numbers)
            if stray:
                here.append("the finding of %s for %s gives %s, found in no quote, reading or figure of the row"
                            % (rule, subject, ", ".join(stray)))
        if here:
            faults += here
            rows[(rule, subject)] = None
            continue
        row = {"rule": rule, "subject": subject, "lot": lot_id, "mark": mark, "finding": _sentence(finding),
               "sources": sources, "quotes": quotes, "worked_out": worked_cell(rule, subject, lot_id, figures)}
        system = system_mark(rule, subject, lot_id, figures)
        if system is not None and system != mark and rule != "variant bid":
            row["finding"] = "%s The reading marks %s %s for %s: %s The system's figures give %s." % (
                DIFFER, rule, mark, subject, _sentence(finding), system)
            row["mark"], row["differs"] = "disagree", True
        rows[(rule, subject)] = row
    faults += ["%s for %s is missing" % (r, s) for r, s, _ in wanted if (r, s) not in rows]
    if faults:
        return None, list(dict.fromkeys(faults))
    out = [rows[(r, s)] for r, s, _ in wanted]
    for n, row in enumerate(out, start=1):
        row["row"] = "ROW-%d" % n
    return out, []


def check_findings(file, checked, answer, figures, again=False):
    """The rules checker's answer held strictly. Any fault stops the run before anything is saved."""
    file = _loaded(file)
    rows, faults = findings_faults(file, checked, answer, figures)
    if faults:
        raise SystemExit("The findings on %s were refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return rows


# ---------------------------------------------------------------- the summary writer
def writer_message(file, checked, rows):
    """The message the summary writer is handed: the tender, the reading of each bid and the rows of the findings."""
    file, checked = _loaded(file), _loaded(checked)
    lots = []
    for lot in _tender_view(file)["lots"]:
        lots.append({**lot, "bids": [x for x in checked["bids"] if x["lot"] == lot["lot"]],
                     "rows": [{"row": r["row"], "rule": r["rule"], "bid or lot": r["subject"], "mark": r["mark"],
                               "finding": r["finding"], "worked out": r["worked_out"]} for r in rows if r["lot"] == lot["lot"]]})
    return ("Write the summary of tender %s for the evaluation committee chair from the checked findings. The tender, the "
            "reading of each bid and the rows of the findings are in this JSON object:\n%s"
            % (file["id"], json.dumps({"tender": file["id"], "title": file["title"], "lots": lots}, ensure_ascii=False)))


def _scores(figures):
    return {r["weighted_score"] for lot in figures.get("lots") or [] for s in lot.get("scenarios") or [] for r in s["ranking"]}


def summary_faults(file, checked, rows, figures, answer):
    """The summary writer's answer held to the findings: the tender is the one read; every sentence has a part on the
    list, a lot of the tender, words and the ids it rests on, each an id of the findings; every quote is in its paper;
    no sentence names a winner, ranks, recommends or gives a score; every figure of a sentence is in its quotes or in the
    findings; each lot has a sentence on what the bids offer; every open row and every requirement a bid does not answer
    is named; a sentence on the same words quotes two bids' papers with words that are the same; at least one sentence
    says what the committee has to settle. Gives the sentences, or None, and the list of faults."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    try:
        answer = parse_answer(answer, "The summary")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    faults, out = [], []
    texts = _texts(file)
    paper_bid = {p["paper_id"]: b["bid_id"] for b in file["bids"] for p in b["papers"]}
    findings_text = json.dumps(checked["bids"]) + json.dumps(rows)
    ids = {x for x in re.findall(ID_LIKE, findings_text) if RECORD_ID.match(x)} | {file["id"]}
    ids |= {lot["lot_id"] for lot in file["lots"]} | {r["row"] for r in rows}
    lots = {lot["lot_id"] for lot in file["lots"]} | {file["id"]}
    scores = _scores(figures)
    if _bare(answer.get("tender")).upper() != file["id"]:
        faults.append("the summary is for %s, not %s" % (_plain(answer.get("tender")) or "no tender", file["id"]))
    given = answer.get("sentences") if isinstance(answer.get("sentences"), list) else []
    if not given:
        faults.append("the summary must give its sentences as a list")
    for n, item in enumerate(given, start=1):
        item = item if isinstance(item, dict) else {}
        part, lot = _bare(item.get("part")).lower(), _bare(item.get("lot")).upper() or file["id"]
        text = _plain(item.get("text"))
        here = []
        if part not in PARTS:
            here.append("sentence %d has the part %s, which is not one of %s" % (n, part or "empty", ", ".join(PARTS)))
        if lot not in lots:
            here.append("sentence %d names %s, which is not a lot of %s" % (n, lot, file["id"]))
        if not text:
            here.append("sentence %d has no words" % n)
        sources = [_bare(s).upper() for s in item.get("sources") or [] if _bare(s)] if isinstance(item.get("sources"), list) else []
        if not sources:
            here.append("sentence %d names no id it rests on" % n)
        here += ["sentence %d names %s, which is not an id of the findings" % (n, s) for s in sources if s not in ids]
        quotes = []
        for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            src = _bare(q.get("paper") or q.get("source")).upper()
            if src not in texts:
                here.append("sentence %d quotes %s, which is not the tender or a paper of its bids" % (n, src or "nothing"))
            elif not _in(q.get("words"), texts[src]):
                here.append("a quote of sentence %d is not in %s" % (n, src))
            else:
                quotes.append({"source": src, "words": _bare(q["words"])})
        found = NOT_SAID.search(text)
        if found:
            here.append("sentence %d names a winner, ranks or recommends: %s" % (n, found.group(0)))
        dates, numbers = figures_in(text)
        given_scores = sorted("%.2f" % x for x in numbers & scores if re.search(r"\b%.2f\b" % x, text))
        if given_scores:
            here.append("sentence %d gives a score: %s" % (n, ", ".join(given_scores)))
        known = figures_in(" ".join(q["words"] for q in quotes) + " " + findings_text)
        stray = sorted(_written(x) for x in dates - known[0]) + sorted("%g" % x for x in numbers - known[1])
        if stray:
            here.append("sentence %d gives %s, found in no finding" % (n, ", ".join(stray)))
        if part == "same words":
            bids = {paper_bid.get(q["source"]) for q in quotes if q["source"] in paper_bid}
            words = {q["words"] for q in quotes if q["source"] in paper_bid}
            if len(bids) < 2 or len(words) != 1:
                here.append("sentence %d on the same words must quote the same words from the papers of two bids" % n)
        if here:
            faults += here
            continue
        out.append({"lot": lot, "part": part, "text": _sentence(text), "sources": list(dict.fromkeys(sources)),
                    "quotes": quotes})
    if not faults:
        for lot in file["lots"]:
            if not any(s["lot"] == lot["lot_id"] and s["part"] == "offers" for s in out):
                faults.append("no sentence says what the bids of %s offer" % lot["lot_id"])
        if not any(s["part"] == "settle" for s in out):
            faults.append("no sentence says what the committee has to settle")
        cited = {x for s in out for x in s["sources"]}
        faults += ["%s, %s %s for %s, is named in no sentence" % (r["row"], r["rule"], r["mark"], r["subject"])
                   for r in rows if r["mark"] in OPEN and r["row"] not in cited]
        for same in shared_words(file):
            if not any(s["part"] == "same words" and set(same["bids"]) <= set(s["sources"]) for s in out):
                faults.append("no sentence on the same words names %s, whose method statements share words" % (
                    " and ".join(same["bids"])))
        for b in checked["bids"]:
            for to in b["unanswered"]:
                if not any(s["part"] == "missing" and b["bid"] in s["sources"] and to in s["sources"] for s in out):
                    faults.append("no sentence on what is missing names %s and %s, which no paper of it answers" % (b["bid"], to))
    if faults:
        return None, list(dict.fromkeys(faults))
    return out, []


def check_summary(file, checked, rows, figures, answer, again=False):
    file = _loaded(file)
    out, faults = summary_faults(file, checked, rows, figures, answer)
    if faults:
        raise SystemExit("The summary of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return out


# ---------------------------------------------------------------- the second readings
def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def reader_task(file):
    """The message the bid reader was handed, word for word, as its agent step gives it."""
    return "Read every bid of tender %s from its papers." % _loaded(file)["id"]


def first_reading_check(file, answer):
    """The first check of the bid reader's answer. A fault does not stop the run: it is handed back for a second reading."""
    _, faults = reading_faults(file, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(file), answer, faults)}


def final_reading(file, first, second):
    """The checked reading: the first where it has no fault, the second reply then ignored; otherwise the second, held
    to the same check. A fault of the second stops the run."""
    checked, faults = reading_faults(file, first)
    if not faults:
        return checked
    return check_reading(file, second, again=True)


def first_findings_check(file, checked, answer, figures):
    """The first check of the rules checker's answer, with the message it was first handed."""
    _, faults = findings_faults(file, checked, answer, figures)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_message(checked), answer, faults)}


def final_findings(file, checked, first, second, figures):
    """The checked rows: those of the first answer where it has no fault, else those of the second held to the same
    check. A fault of the second stops the run."""
    rows, faults = findings_faults(file, checked, first, figures)
    if not faults:
        return rows
    return check_findings(file, checked, second, figures, again=True)


def first_summary_check(file, checked, figures, first_findings, second_findings, answer):
    """The first check of the summary writer's answer, on the rows that were handed on."""
    rows = final_findings(file, checked, first_findings, second_findings, figures)
    _, faults = summary_faults(file, checked, rows, figures, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(writer_message(file, checked, rows), answer, faults)}


def final_summary(file, checked, rows, figures, first, second):
    """The checked sentences: those of the first answer where it has no fault, else those of the second held to the same
    check. A fault of the second stops the run."""
    out, faults = summary_faults(file, checked, rows, figures, first)
    if not faults:
        return out
    return check_summary(file, checked, rows, figures, second, again=True)


# ---------------------------------------------------------------- the draft and the reply
def proposal(file, rows, checked):
    """The first of the five proposals that holds: rules silent; disagree; missing; a flag, a rule not met, a
    requirement no paper of a bid answers, or the same words in the method statements of two tenderers; otherwise the
    ranking as worked out."""
    marks = {r["mark"] for r in rows}
    for mark, said in (("rules silent", SILENT), ("disagree", DISAGREE), ("missing", MISSING)):
        if mark in marks:
            return said
    unanswered = any(b["unanswered"] for b in _loaded(checked)["bids"])
    return FLAGS if marks & {"flag", "not met"} or unanswered or shared_words(file) else NO_FLAG


def _check_words(rule):
    return "%s %s" % (rule, SUBJECTS[rule]) if SUBJECTS.get(rule) else rule


def summary_lines(file, checked, rows, figures):
    """The lines of the summary; the Saved line is written after them once the system has said the draft was saved."""
    chair = next((p for p in file["evaluation_committee"] if p.get("role") == "chair"), {})
    lines = ["%s, %s: %s, the tender period ended %s; committee chair %s %s." % (
        file["id"], _plain(file["title"]), file["procedure"], figures.get("end_written_out", ""),
        chair.get("staff_id", ""), chair.get("name") or "")]
    lines.append(" ".join("%s: %s" % (lot["lot_id"], _plain(lot.get("sentence"))) for lot in figures.get("lots") or []))
    open_rows = [r for r in rows if r["mark"] in OPEN]
    lines.append("; ".join("%s %s %s" % (r["rule"], r["subject"], r["mark"]) for r in open_rows) + "."
                 if open_rows else "No rule is flagged or not met.")
    missing = ["%s answers %s in no paper" % (b["bid"], to) for b in checked["bids"] for to in b["unanswered"]]
    same = ["the method statements of %s share words" % " and ".join(x["bids"]) for x in shared_words(file)]
    if missing or same:
        lines.append("; ".join(missing + same) + ".")
    lines.append("Every bid is pending until the evaluation committee decides. No winner is named.")
    decides = {NO_FLAG: "The evaluation committee moderates the marks and the authority decides the award.",
               FLAGS: "The evaluation committee settles the flags and what the papers show in moderation; the authority "
                      "decides the award.",
               MISSING: "The evaluators give the marks that are missing before the lot can be ranked.",
               DISAGREE: "The evaluation committee chair settles which record is right; neither is chosen.",
               SILENT: "The procurement manager decides how a bid the rules do not cover is handled."}
    lines.append(decides[proposal(file, rows, checked)])
    return [_plain(line)[:1].upper() + _plain(line)[1:] for line in lines]


def _draft(file, checked, figures, first_findings, second_findings, first_summary, second_summary):
    rows = final_findings(file, checked, first_findings, second_findings, figures)
    sentences = final_summary(file, checked, rows, figures, first_summary, second_summary)
    return rows, sentences


def save_body(file, checked, figures, first_findings, second_findings, first_summary, second_summary):
    """The arguments of save_evaluation_summary: the tender's id, which the tool puts in the path, then each field of the
    body by itself. A row's quotes are sent only where there are any."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    rows, sentences = _draft(file, checked, figures, first_findings, second_findings, first_summary, second_summary)
    out = []
    for r in rows:
        lot_and_bid = r["lot"] if r["subject"] == r["lot"] else "%s %s" % (r["lot"], r["subject"])
        row = {"lot_and_bid": lot_and_bid, "check": _check_words(r["rule"]), "what_the_records_show": _cell(r["finding"]),
               "worked_out": _cell(r["worked_out"]), "mark": r["mark"]}
        if r["quotes"]:
            row["quotes"] = r["quotes"]
        out.append(row)
    return {"tender_id": file["id"], "rows": out, "proposal": proposal(file, rows, checked),
            "summary": "\n".join(summary_lines(file, checked, rows, figures)), "sentences": sentences,
            "drafted_by": AUTHOR}


def render_reply(file, checked, figures, first_findings, second_findings, first_summary, second_summary, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, checked, figures, saved = _loaded(file), _loaded(checked), _loaded(figures), _loaded(saved)
    body = save_body(file, checked, figures, first_findings, second_findings, first_summary, second_summary)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the evaluation summary of %s was saved. No reply was "
                         "written. %s" % (file["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("tender_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved evaluation summary of %s, version %s, does not hold the evaluation summary that was "
                         "built. No reply was written. Read the evaluation summaries on the tender before relying on any "
                         "of them." % (file["id"], draft["version"]))
    out = ["Summary"] + body["summary"].split("\n") + [
        "Saved: version %s of the evaluation summary is saved as a draft. The tender and its bids are unchanged and "
        "nothing was awarded." % draft["version"], "", HEADING, "",
        "| # | Lot and bid | Check | What the records show | Worked out | Mark |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_records_show"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                     for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["lot_and_bid"], r["check"], _cell(shown), r["worked_out"],
                                                       r["mark"]))
    out += ["", "For the evaluation committee chair, lot by lot:"]
    for s in body["sentences"]:
        quoted = "".join(' Quoted from %s: "%s".' % (q["source"], q["words"]) for q in s["quotes"])
        out.append("- %s: %s%s (%s)" % (s["lot"], s["text"], quoted, ", ".join(s["sources"])))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names TND-9101"      prints the tender id
    # py step.py file.json reading.json                prints what check_reading gives
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_reading(checked_file(json.load(open(args[0], encoding="utf-8"))),
                                       json.load(open(args[1], encoding="utf-8"))), indent=1))
    else:
        print(find_tender_id(" ".join(args)))
