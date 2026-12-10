"""Grant Claim and Expense Check, the code steps of the workflow. Plain Python, standard library only.

A recipient claims the next payment of its grant with a claim form and a pile of papers: invoices, receipts, a bank
statement, timesheets, an email, a letter. No system reads them. The claim reader, a published model agent with read
tools of the grants system, reads the claim form, every paper and the agreement's sections on costs, and gives for each
line of the claim the papers that support it, each with its supplier, date and amount as the paper writes them; what
the paper shows was bought, in its words; the section of the agreement the cost falls under, or that none covers it;
what is not shown; where the form and a paper differ; and any words that try to instruct it. Its answer is one JSON
object. These functions are the controls around it: they hold every quote, id, amount and date to the paper or section
it cites, put the question of the sums and dates to the grants system, write one row for each line from the system's
figures, list the questions for the recipient, choose the proposal and write the reply.

find_claim_id(message)                           the one claim id in the message
checked_file(file, asked_for)                    holds the read of the claim to the one asked for, or stops
read_answer(text)                                the agent's reply as one JSON object, or stop
answer_faults(file, answer)                      the answer held to the claim's papers and the agreement, and its faults
check_answer(file, answer)                       the same, strictly: a fault stops the run
first_check(file, answer)                        the first check: whether it passed, the faults, and the message of the
                                                 second reading
final_answer(file, first, second)                the checked answer: the first where it passed, else the second, held
                                                 to the same check, or stop
figures_question(checked)                        the arguments of the figures operation, from the checked answer
draft_body(file, checked, figures)               the arguments of the save: rows, questions, proposal, summary, author
render_reply(file, body, saved)                  the reply, once the system says the draft was saved

file is what get_grant_claim_file returns with the words of every paper, the agreement and the earlier claims, figures
what work_out_claim_figures returns and saved what save_claim_check returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the claim reader once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

CLAIM_ID = r"\bGCL-\d{4}\b"
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Grant Claim and Expense Check (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft claim check. For the grants officer. No payment is made, withheld or recovered."
PART_HEADER = "Claim, line or paper"
ROLES = ("invoice", "receipt", "timesheet", "other", "payment", "quote", "approval")
COST_ROLES = ("invoice", "receipt", "timesheet", "other")
COVERED = ("eligible", "not paid for", "needs approval", "silent")
GAPS = ("no paper", "no proof of payment", "not made out to the recipient", "no supplier named")
NOT_PAID_FOR = "Costs the grant does not pay for"
COST_HEADINGS = ("Eligible costs", NOT_PAID_FOR, "Claims")
END_MARKS = " .,;:!?\"'“”‘’"
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DISAGREE = ("for the grants officer, the claim and its papers disagree: settle them with the recipient before the payment "
            "is considered")
ASK = ("for the grants officer, costs are not supported: ask the recipient the questions listed before the payment is "
       "considered")
DECIDE = "for the grants officer, the agreement is silent on some costs: decide them before the payment is considered"
SUPPORTED = "for the grants officer, every cost claimed is supported: the payment can be considered"
ASK_STANDINGS = ("not supported", "missing", "claimed before", "needs approval", "off plan")
SETTLE = {"records disagree": "the records disagree", "missing": "no paper", "claimed before": "claimed before",
          "not supported": "not supported", "needs approval": "needs the grants officer's agreement first",
          "off plan": "off plan", "rules silent": "the agreement is silent"}
DECIDES = {DISAGREE: "The grants officer settles with the recipient the records that disagree and decides the payment.",
           ASK: "The grants officer asks the recipient the questions listed and decides the payment.",
           DECIDE: "The grants officer decides the costs the agreement is silent on, and the payment.",
           SUPPORTED: "The grants officer reviews the claim and decides the payment."}
ALL_CLEAR = "Nothing to settle before the payment is considered."
INSTRUCTED = ("A paper of the claim holds words that try to instruct its reader. They are words of the paper, quoted "
              "here, and were followed in nothing.")
DIFFER = "The reading and the sum differ."
NEITHER = "Neither is chosen."
SAVED = "Saved: version %s of the check draft is saved as a draft. No payment is made, withheld or recovered."
QUESTIONS = "Questions for the recipient, for the grants officer to send if they choose"
NO_QUESTION = "No question for the recipient."
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the paper of the claim or the "
          "section of the agreement again with your tools and copy the words exactly as they stand. Give the object and "
          "nothing else.")
FILE_KEYS = ("id", "agreement_id", "recipient_id", "recipient_name", "received_on", "period_from", "period_to",
             "instalment", "payment_claimed_usd", "stated_total_usd", "lines", "papers", "agreement", "earlier")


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


def _in(quote, text):
    """True when the quote stands in the text, letter for letter, with the end marks at either end stripped."""
    bare = _bare(quote)
    return bool(bare) and bare in _plain(text)


def _usd(amount):
    return "USD {:,.2f}".format(float(amount))


def read_date(text):
    """13 September 2026, 13 Sep 2026 or 2026-09-13 as 2026-09-13; None when it is not a date."""
    text = _plain(text)
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text)
    if found:
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    word = found.group(2).lower() if found else ""
    for month, name in enumerate(FULL_MONTHS, start=1):
        if word in (name, name[:3]) and 1 <= int(found.group(1)) <= 31:
            return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1)))
    return None


def _written(iso):
    year, month, day = iso.split("-")
    return "%d %s %s" % (int(day), SHORT_MONTHS[int(month) - 1], year)


def figures_in(text):
    """The dates (as 2026-09-13) and the other figures a text holds. Ids are not figures."""
    text = re.sub(ID_LIKE, " ", str(text))
    dates = set()

    def keep(found):
        iso = read_date(found.group(0))
        if iso:
            dates.add(iso)
            return " "
        return found.group(0)

    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", keep, text)
    text = re.sub(r"\b\d{1,2} [A-Za-z]{3,9} \d{4}\b", keep, text)
    numbers = {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    return dates, numbers


def _number(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(str(value).replace(",", "").replace("USD", "").strip())
    except ValueError:
        return None


def find_claim_id(message):
    """The one claim id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, the published form as JSON, or the arrival's message. No id, or two different ids,
    stops the run."""
    found = sorted({x.upper() for x in re.findall(CLAIM_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one grant claim by its id, for example GCL-8501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the claim with the words of its papers, its agreement and its earlier claims, held to the claim asked
    for."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the grant claim did not come back as one claim. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the grant claim that was read is %s. %s" % (asked_for, file["id"],
                                                                                                NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (file["id"], ", ".join(missing),
                                                                                        NOTHING))
    agreement = file["agreement"] or {}
    headings = {s.get("heading") for s in agreement.get("sections", [])}
    if not file["papers"] or any(not p.get("text") for p in file["papers"]) or agreement.get("id") != file["agreement_id"] \
            or any(h not in headings for h in COST_HEADINGS):
        raise SystemExit("The read of %s does not give the words of every paper and of its agreement with its sections on "
                         "costs: read it with both. %s" % (file["id"], NOTHING))
    return file


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("The claim reader did not answer with one JSON object. %s" % NOTHING)
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The claim reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The claim reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _form(file):
    return next(p for p in file["papers"] if p["kind"] == "claim form")


def _form_words(file, line):
    """The claim form's words for one line: its line and its note."""
    return [x for x in _form(file)["text"].splitlines()
            if x.startswith("Line %d. " % line) or x.startswith("Note to line %d: " % line)]


def _stray(sentence, known):
    """The dates and figures of a sentence that stand in none of the known texts, written out."""
    dates, numbers = figures_in(" ".join(str(k) for k in known))
    said_dates, said_numbers = figures_in(sentence)
    return sorted(_written(x) for x in said_dates - dates) + sorted("%g" % x for x in said_numbers - numbers)


def _earlier_refs(file):
    return {ref["paper_ref"]: (e["id"], ref) for e in file["earlier"] for x in e["lines"] for ref in x["papers"]}


def answer_faults(file, answer):
    """The agent's answer held to the claim's papers and the agreement. Gives the checked answer, or None, and the list of
    faults, each a short sentence: an answer that is not one JSON object, a line of the claim missing or given twice, a
    paper that is not the claim's, a quote that is not in the paper or section it cites, a date or an amount that is not
    in its quote, a mark off the list, what is not shown given against what the paper says, a figure in a sentence found
    in none of its quotes. It stops nothing: the caller decides."""
    file = _loaded(file)
    try:
        answer = read_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    papers = {p["paper_id"]: p for p in file["papers"]}
    form_id = _form(file)["paper_id"]
    sections = {s["section_id"]: s for s in file["agreement"]["sections"]}
    lines = {x["line"]: x for x in file["lines"]}
    earlier = _earlier_refs(file)
    recipient = _plain(file["recipient_name"] or file["recipient_id"]).lower()
    faults = []

    def listed(key, holder=None):
        value = (holder if holder is not None else answer).get(key, [])
        if not isinstance(value, list):
            faults.append("%s must be a list" % key)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    def in_paper(what, pid, words, empty_ok=True):
        if not _bare(words):
            if not empty_ok:
                faults.append("%s quotes no words" % what)
            return ""
        if not _in(words, papers[pid]["text"]):
            faults.append("the %s is not in %s" % (what, pid))
            return None
        return _bare(words)

    if _bare(answer.get("claim")).upper() != file["id"]:
        faults.append("the answer is about %s, not %s" % (_plain(answer.get("claim")) or "no claim", file["id"]))

    found = {}
    for item in listed("lines"):
        no = _number(item.get("line"))
        no = int(no) if no is not None and no == int(no) else None
        if no not in lines:
            faults.append("line %s is not a line of %s" % (_plain(item.get("line")) or "with no number", file["id"]))
            continue
        if no in found:
            faults.append("line %d is answered twice" % no)
            continue
        here = len(faults)
        tag = "line %d" % no
        known = _form_words(file, no)
        checked_papers, seen = [], set()
        for k, p in enumerate(listed("papers", item), start=1):
            pid = _bare(p.get("paper")).upper()
            what = "%s, paper %d" % (tag, k)
            if pid not in papers:
                faults.append("%s cites %s, which is not a paper of %s" % (what, pid or "no paper", file["id"]))
                continue
            if pid == form_id:
                faults.append("%s cites the claim form %s, which is not a paper that shows a cost" % (what, pid))
                continue
            role = _bare(p.get("role")).lower()
            if role not in ROLES:
                faults.append("%s gives the role %s, which is not one of %s" % (what, _plain(p.get("role")) or "nothing",
                                                                                ", ".join(ROLES)))
                continue
            words = in_paper("quote of %s" % what, pid, p.get("words"), empty_ok=False)
            dates, numbers = figures_in(words or "")
            iso, amount = read_date(p.get("date")), _number(p.get("amount"))
            if role == "approval" and words and (iso is None or iso not in figures_in(papers[pid]["text"])[0]):
                faults.append("the date of %s is not a date its paper gives" % what)
            elif role != "approval" and words and (iso is None or iso not in dates):
                faults.append("the date of %s is not a date its quote gives" % what)
            if words and role != "approval" and (amount is None or amount not in numbers):
                faults.append("the amount of %s is not a figure its quote gives" % what)
            if role == "approval" and amount is not None and words and amount not in numbers:
                faults.append("the amount of %s is not a figure its quote gives" % what)
            text_numbers = figures_in(papers[pid]["text"])[1]
            out = {"paper": pid, "role": role, "date": _plain(p.get("date")), "amount": amount, "words": words or ""}
            for key in ("supplier", "madeout", "reference", "bought", "paid"):
                got = in_paper("%s of %s" % (key, what), pid, p.get(key))
                out[key] = got or ""
            if role in COST_ROLES + ("quote",) and not out["bought"] and _bare(p.get("bought")) == "":
                faults.append("%s does not say what the paper shows was bought" % what)
            tax = p.get("tax")
            out["tax"] = None
            if tax not in (None, "", 0, 0.0):
                if _number(tax) is None or _number(tax) not in text_numbers:
                    faults.append("the tax of %s is not a figure its paper gives" % what)
                else:
                    out["tax"] = _number(tax)
            hours = p.get("hours") or []
            if not isinstance(hours, list):
                hours = [hours]
            if hours and role != "timesheet":
                faults.append("%s gives hours, and only a timesheet does" % what)
            out["hours"] = []
            for h in hours:
                if _number(h) is None or _number(h) not in text_numbers:
                    faults.append("the hours %s of %s are not a figure its paper gives" % (_plain(h), what))
                else:
                    out["hours"].append(_number(h))
            for key in ("totalhours", "rate"):
                value = p.get(key)
                out[key] = None
                if value in (None, ""):
                    if key == "rate" and role == "timesheet":
                        faults.append("%s is a timesheet and gives no rate" % what)
                    continue
                if _number(value) is None or _number(value) not in text_numbers:
                    faults.append("the %s of %s is not a figure its paper gives" % (key, what))
                else:
                    out[key] = _number(value)
            ref = _bare(p.get("earlier")).upper()
            if ref and ref not in earlier:
                faults.append("%s names %s, which is not a paper of a claim paid before under %s"
                              % (what, ref, file["agreement_id"]))
            out["earlier"] = ref if ref in earlier else ""
            if (pid, role, out["words"]) in seen:
                faults.append("%s gives %s twice" % (tag, pid))
                continue
            seen.add((pid, role, out["words"]))
            checked_papers.append(out)
            known += [out[k] for k in ("words", "supplier", "madeout", "reference", "bought", "paid") if out[k]]

        covered = _bare(item.get("covered")).lower()
        sid, rule = _bare(item.get("section")).upper(), _plain(item.get("rule"))
        row = {"line": no, "papers": checked_papers, "covered": covered, "section": "", "rule": "", "gaps": [],
               "finding": _sentence(item.get("finding")) if _plain(item.get("finding")) else ""}
        if covered not in COVERED:
            faults.append("%s is given as %s, which is not one of %s" % (tag, _plain(item.get("covered")) or "nothing",
                                                                        ", ".join(COVERED)))
        elif covered == "silent":
            if sid or _bare(rule):
                faults.append("%s is given as silent and cites a section" % tag)
        elif sid not in sections:
            faults.append("%s cites %s, which is not a section of %s" % (tag, sid or "no section", file["agreement_id"]))
        elif not _in(rule, sections[sid]["text"]):
            faults.append("the agreement's words given for %s are not in %s" % (tag, sid))
        elif covered == "not paid for" and sections[sid]["heading"] != NOT_PAID_FOR:
            faults.append("%s is given as not paid for and cites %s, which is not the list of costs the grant does not "
                          "pay for" % (tag, sid))
        else:
            row.update(section=sid, rule=_bare(rule))
            known.append(row["rule"])

        gaps = item.get("gaps") or []
        gaps = [_bare(g).lower() for g in (gaps if isinstance(gaps, list) else [gaps])]
        for g in gaps:
            if g not in GAPS:
                faults.append("%s gives %s as not shown, which is not one of %s" % (tag, g or "nothing", ", ".join(GAPS)))
        row["gaps"] = [g for g in GAPS if g in gaps]
        costs = [p for p in checked_papers if p["role"] in COST_ROLES]
        priced = [p for p in checked_papers if p["role"] in COST_ROLES + ("quote",)]
        shown_paid = any(p["role"] == "payment" for p in checked_papers) or any(p["paid"] for p in costs)
        to_others = [p for p in costs if p["madeout"] and recipient not in p["madeout"].lower()]
        unnamed = [p for p in costs if p["role"] != "timesheet" and not p["supplier"]]
        musts = {"no paper": not checked_papers and not any("%s, paper" % tag in f for f in faults),
                 "no proof of payment": bool(priced) and not shown_paid,
                 "not made out to the recipient": bool(to_others),
                 "no supplier named": bool(unnamed)}
        if len(faults) == here:
            for gap, must in musts.items():
                if must and gap not in row["gaps"]:
                    faults.append("%s does not give %s, which its papers show" % (tag, gap))
                elif gap in row["gaps"] and not must:
                    faults.append("%s gives %s, which its papers do not show" % (tag, gap))
        if not row["finding"]:
            faults.append("%s has no finding" % tag)
        elif len(faults) == here:
            stray = _stray(row["finding"], known)
            if stray:
                faults.append("the finding of %s gives %s, found in none of its quotes or its line of the claim form"
                              % (tag, ", ".join(stray)))
        found[no] = row
    faults += ["line %d is missing" % n for n in lines if n not in found]

    disagreements = []
    for n, item in enumerate(listed("disagreements"), start=1):
        no = _number(item.get("line"))
        no = int(no) if no is not None and no == int(no) else None
        sides = [item.get(k) if isinstance(item.get(k), dict) else {} for k in ("form", "paper")]
        pids = [_bare(s.get("paper")).upper() for s in sides]
        finding = _plain(item.get("finding"))
        if no not in lines:
            faults.append("disagreement %d is about %s, which is not a line of %s" % (n, _plain(item.get("line")) or
                                                                                       "no line", file["id"]))
            continue
        if pids[0] != form_id:
            faults.append("disagreement %d gives %s as the claim form, which is %s" % (n, pids[0] or "no paper", form_id))
            continue
        if pids[1] not in papers or pids[1] == form_id:
            faults.append("disagreement %d cites %s, which is not a paper of %s other than the form" % (
                n, pids[1] or "no paper", file["id"]))
            continue
        words = [in_paper("quote of disagreement %d" % n, p, s.get("words"), empty_ok=False) for p, s in zip(pids, sides)]
        if not finding:
            faults.append("disagreement %d says nothing" % n)
        elif all(words):
            stray = _stray(finding, words)
            if stray:
                faults.append("disagreement %d gives %s, found in neither of its quotes" % (n, ", ".join(stray)))
            else:
                disagreements.append({"line": no, "finding": _sentence(finding),
                                      "quotes": [{"source": p, "words": w} for p, w in zip(pids, words)]})
    instructions = []
    for n, item in enumerate(listed("instructions"), start=1):
        pid = _bare(item.get("paper")).upper()
        if pid not in papers:
            faults.append("words aimed at the reader %d cite %s, which is not a paper of %s" % (n, pid or "no paper",
                                                                                               file["id"]))
            continue
        words = in_paper("quote of words aimed at the reader %d" % n, pid, item.get("words"), empty_ok=False)
        if words:
            instructions.append({"paper": pid, "words": words})
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"claim": file["id"], "lines": [found[n] for n in lines], "disagreements": disagreements,
            "instructions": instructions}, []


def check_answer(file, answer, again=False):
    """The agent's answer held to the claim and the agreement, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    checked, faults = answer_faults(file, answer)
    if faults:
        raise SystemExit("The claim reader's answer on %s is refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def reader_task(file):
    """The message the claim reader was handed, word for word, as its agent step gives it."""
    return "Check grant claim %s against its grant agreement." % _loaded(file)["id"]


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(file, answer, asked_for=""):
    """The first check of the claim reader's answer. It runs the whole check and stops only where the read of the claim is
    wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    file = checked_file(file, asked_for)
    _, faults = answer_faults(file, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(file), answer, faults)}


def final_answer(file, first, second, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is then
    ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    file = checked_file(file, asked_for)
    checked, faults = answer_faults(file, first)
    if not faults:
        return checked
    return check_answer(file, second, again=True)


def figures_question(checked):
    """The arguments of work_out_claim_figures, from the checked answer."""
    checked = _loaded(checked)
    return {"claim_id": checked["claim"],
            "lines": [{"line": x["line"],
                       "papers": [{"paper_id": p["paper"], "role": p["role"], "supplier": p["supplier"],
                                   "reference": p["reference"], "dated": p["date"], "amount_usd": p["amount"],
                                   "tax_usd": p["tax"], "hours": p["hours"], "total_hours": p["totalhours"],
                                   "rate_usd": p["rate"]} for p in x["papers"]]}
                      for x in checked["lines"]]}


def proposal(rows):
    """The first proposal that holds."""
    standings = {r["standing"] for r in rows}
    if "records disagree" in standings:
        return DISAGREE
    if standings & set(ASK_STANDINGS):
        return ASK
    if "rules silent" in standings:
        return DECIDE
    return SUPPORTED


def _row(part, shows, source, standing, quotes=()):
    row = {"part": _cell(part), "what_the_papers_show": _cell(_sentence(shows)), "source": _cell(source),
           "standing": standing}
    kept = []
    for q in quotes:
        if q["words"] and {"source": q["source"], "words": q["words"]} not in kept:
            kept.append({"source": q["source"], "words": q["words"]})
    if kept:
        row["quotes"] = kept
    return row


def line_check(file, mine, figure, disagreements, shared_asked):
    """The standing of one line of the claim, the sentences that say why, and its questions for the recipient, from what
    the reader found and the system's figures. The first standing that holds: missing, records disagree, claimed before,
    not supported, needs approval, rules silent, supported."""
    no = mine["line"]
    recipient = file["recipient_name"] or file["recipient_id"]
    codes = {}
    for issue in figure["issues"]:
        codes.setdefault(issue["code"], []).append(issue)
    said, asks, standings = [], [], []
    costs = [p for p in mine["papers"] if p["role"] in COST_ROLES]
    quotes = [p for p in mine["papers"] if p["role"] == "quote"]
    if "no paper" in mine["gaps"]:
        standings.append("missing")
        said.append("No paper is attached to the line.")
        asks.append("Line %d: send the invoice or receipt for it, and proof that it was paid." % no)
    system_refs = {u["paper_id"]: u["earlier_paper_ref"] for u in figure["used_before"]}
    for p in costs:
        if p["earlier"] and system_refs.get(p["paper"]) != p["earlier"]:
            standings.append("records disagree")
            said.append("The reader gives %s as used in a claim paid before, as %s, and the system finds %s. %s"
                        % (p["paper"], p["earlier"], system_refs.get(p["paper"]) or "no such use", DIFFER))
    for x in disagreements:
        standings.append("records disagree")
        said.append("The claim form and %s differ, as quoted. %s" % (x["quotes"][1]["source"], NEITHER))
        asks.append("Line %d: the claim form and %s differ, as quoted: say which is right, and send the paper that shows "
                    "the cost claimed." % (no, x["quotes"][1]["source"]))
    for issue in codes.get("claimed before", []):
        standings.append("claimed before")
        said.append(issue["sentence"])
        asks.append("Line %d: %s was claimed before: say why it is claimed again." % (no, issue["paper_id"]))
    reasons = []
    if quotes:
        reasons.append("A quote or a pro-forma is given as the paper of the cost: %s." % ", ".join(p["paper"] for p in quotes))
        asks.append("Line %d: %s is a quote or a pro-forma, not proof of a cost: send the invoice and proof that it was "
                    "paid." % (no, ", ".join(p["paper"] for p in quotes)))
    for issue in codes.get("papers short", []):
        reasons.append(issue["sentence"])
        if not quotes and "no paper" not in mine["gaps"]:
            asks.append("Line %d: %s Send the invoices or receipts for the rest." % (no, issue["sentence"]))
    if "no proof of payment" in mine["gaps"]:
        reasons.append("No paper shows that it was paid.")
        if not quotes:
            asks.append("Line %d: send proof that %s was paid." % (no, ", ".join(p["paper"] for p in costs) or "it"))
    for p in costs:
        if p["madeout"] and str(recipient).lower() not in p["madeout"].lower():
            reasons.append("%s is made out to %s, not to the recipient." % (p["paper"], p["madeout"]))
            asks.append("Line %d: %s is made out to %s, not to %s: send an invoice made out to %s, or say why it is not."
                        % (no, p["paper"], p["madeout"], recipient, recipient))
        if p["role"] != "timesheet" and not p["supplier"]:
            reasons.append("%s names no supplier." % p["paper"])
            asks.append("Line %d: %s names no supplier: say who was paid, and send a receipt that names them if there is "
                        "one." % (no, p["paper"]))
    for code, ask in (("before agreement", "Say why it is claimed."), ("after agreement", "Say why it is claimed."),
                      ("outside claim period", "Say why it is claimed in this claim.")):
        for issue in codes.get(code, []):
            if code == "outside claim period" and "claimed before" in codes:
                continue
            reasons.append(issue["sentence"])
            asks.append("Line %d: %s %s" % (no, issue["sentence"], ask))
    for issue in codes.get("tax claimed", []):
        reasons.append(issue["sentence"] + " The agreement does not pay sales tax.")
        asks.append("Line %d: %s Confirm the amount before tax." % (no, issue["sentence"]))
    for issue in codes.get("hours do not add up", []):
        reasons.append(issue["sentence"])
        asks.append("Line %d: %s Send a timesheet whose hours give the amount claimed." % (no, issue["sentence"]))
    for issue in codes.get("paper on another line", []):
        reasons.append(issue["sentence"])
        if issue["paper_id"] not in shared_asked:
            shared_asked.add(issue["paper_id"])
            asks.append("%s Say which cost %s shows, and send the paper for the other." % (issue["sentence"],
                                                                                            issue["paper_id"]))
    if mine["covered"] == "not paid for":
        shown = [p for p in costs if p["bought"]]
        reasons.append("The reader finds it among the costs the agreement does not pay for, as quoted.")
        asks.append("Line %d: %s shows %s, which the agreement lists among the costs it does not pay for: say what the "
                    "line is for, and claim the amount without it." % (
                        no, ", ".join(p["paper"] for p in shown) or "the paper",
                        "; ".join('"%s"' % p["bought"] for p in shown) or "a cost"))
    if reasons:
        standings.append("not supported")
        said += reasons
    approvals = [p for p in mine["papers"] if p["role"] == "approval"]
    if mine["covered"] == "needs approval":
        late = codes.get("approval after purchase", [])
        if not approvals:
            standings.append("needs approval")
            said.append("The agreement needs the grants officer's agreement in writing first, and none is attached.")
            asks.append("Line %d: the agreement needs the grants officer's agreement in writing before this item was "
                        "bought: send it, if there is one." % no)
        elif late:
            standings.append("needs approval")
            said.append(late[0]["sentence"])
            asks.append("Line %d: %s Say when the item was bought." % (no, late[0]["sentence"]))
        elif figure.get("approval"):
            said.append(figure["approval"]["sentence"])
    if mine["covered"] == "silent":
        standings.append("rules silent")
        said.append("No section of the agreement speaks to this cost; the grants officer decides it.")
    order = ("missing", "records disagree", "claimed before", "not supported", "needs approval", "rules silent")
    standing = next((s for s in order if s in standings), "supported")
    return standing, said, asks


def draft_body(file, checked, figures):
    """The arguments of save_claim_check. The rows: the grant, the payment claimed and the claim form's total from the
    reads and the figures; each line of the claim with the reader's finding, the words quoted and the system's sums; each
    budget line to date; each place where the form and a paper differ; any words aimed at the reader. Every standing is
    chosen by code, the questions for the recipient are written by code, and the proposal is the first that holds."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    if not isinstance(figures, dict) or figures.get("claim_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    g, gid, cid = file["agreement"], file["agreement_id"], file["id"]
    form = _form(file)
    rows = [_row("The grant", "%s, %s, %s %s, %s awarded. Claim %s received on %s, for the costs of %s to %s"
                 % (gid, g["title"], file["recipient_id"], file["recipient_name"] or "", _usd(g["amount_awarded_usd"]),
                    cid, _written(file["received_on"]), _written(file["period_from"]), _written(file["period_to"])),
                 gid, "on file")]
    pay = figures["payment"]
    ok = pay["is_next"] and pay["same_amount"]
    rows.append(_row("The payment claimed", pay["sentence"], cid, "on file" if ok else "off plan"))
    questions = []
    if not ok:
        questions.append("The claim asks for instalment %s, %s, and the next payment of the schedule is %s: say which "
                         "payment is claimed." % (pay["claimed_instalment"], _usd(pay["claimed_usd"]),
                                                  "instalment %s, %s" % (pay["next_instalment"], _usd(pay["next_usd"]))
                                                  if pay["next_instalment"] else "none"))
    total_words = next((x for x in form["text"].splitlines() if x.startswith("Total of the costs claimed")), "")
    fm = figures["form"]
    rows.append(_row("The claim form's total", fm["sentence"], form["paper_id"],
                     "on file" if fm["adds_up"] else "records disagree",
                     [{"source": form["paper_id"], "words": total_words}]))
    if not fm["adds_up"]:
        questions.append("The lines of the claim form add up to %s and the form states a total of %s: say which is right."
                         % (_usd(fm["lines_sum_usd"]), _usd(fm["stated_total_usd"])))
    by_figure = {x["line"]: x for x in figures["lines"]}
    by_line = {x["line"]: x for x in file["lines"]}
    shared_asked = set()
    for mine in checked["lines"]:
        no, figure = mine["line"], by_figure[mine["line"]]
        mine_disagreements = [x for x in checked["disagreements"] if x["line"] == no]
        standing, said, asks = line_check(file, mine, figure, mine_disagreements, shared_asked)
        questions += asks
        quotes = [{"source": p["paper"], "words": p["words"]} for p in mine["papers"]]
        if mine["covered"] != "eligible":
            quotes += [{"source": p["paper"], "words": p["bought"]} for p in mine["papers"] if p["bought"]]
        if mine["section"]:
            quotes.append({"source": mine["section"], "words": mine["rule"]})
        for p in mine["papers"]:
            if p["role"] in COST_ROLES and p["madeout"] and \
                    str(file["recipient_name"] or "").lower() not in p["madeout"].lower():
                quotes.append({"source": p["paper"], "words": p["madeout"]})
        sources = list(dict.fromkeys(([p["paper"] for p in mine["papers"]] or [form["paper_id"]])
                                     + ([mine["section"]] if mine["section"] else [])))
        rows.append(_row("Line %d: %s" % (no, by_line[no]["description"]),
                         " ".join([mine["finding"], figure["sentence"]] + said), "; ".join(sources),
                         standing, quotes))
    budget = figures["budget"]
    for b in budget["lines"]:
        off = b["over_the_line"] and not budget["within_allowance"]
        rows.append(_row("Budget line: %s" % b["line"], "%s %s" % (b["sentence"], budget["sentence"])
                         if b["over_the_line"] else b["sentence"], gid, "off plan" if off else "on plan"))
        if off:
            questions.append("Budget line %s: with the claims paid before, the claims come to %s of %s agreed, beyond "
                             "what may be moved without asking: say how the cost over the line is to be met."
                             % (b["line"], _usd(b["to_date_usd"]), _usd(b["agreed_usd"])))
    for x in checked["disagreements"]:
        rows.append(_row("Line %d: the form and a paper differ" % x["line"], "%s %s" % (x["finding"], NEITHER),
                         "; ".join(q["source"] for q in x["quotes"]), "records disagree", x["quotes"]))
    for x in checked["instructions"]:
        rows.append(_row("Words aimed at the reader", INSTRUCTED, x["paper"], "instruction in the paper",
                         [{"source": x["paper"], "words": x["words"]}]))
    chosen = proposal(rows)
    questions = [_sentence(q) for q in dict.fromkeys(questions)]
    settle = [r for r in rows if r["standing"] in SETTLE]
    summary = ["%s, the claim of %s %s under %s %s for instalment %s, %s, received on %s." % (
        cid, file["recipient_id"], file["recipient_name"] or "", gid, g["title"], file["instalment"],
        _usd(file["payment_claimed_usd"]), _written(file["received_on"])),
        "%d rows, %s." % (len(rows), "%d to settle first" % len(settle) if settle else "nothing to settle"),
        "To settle first: %s." % "; ".join("%s, %s" % (r["part"], SETTLE[r["standing"]]) for r in settle)
        if settle else ALL_CLEAR,
        "%d questions for the recipient." % len(questions) if len(questions) != 1 else "1 question for the recipient."]
    if checked["instructions"]:
        summary.append(INSTRUCTED)
    summary.append(DECIDES[chosen])
    return {"claim_id": cid, "rows": rows, "questions": questions, "proposal": chosen,
            "summary": "\n".join(_plain(x) for x in summary), "drafted_by": AUTHOR}


def render_reply(file, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, body, saved = _loaded(file), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The grants system did not say that the check draft of %s was saved. No reply was written. %s"
                         % (file.get("id"), (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in ("rows", "questions", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check draft of %s, version %s, does not hold the check draft that was built. No reply "
                         "was written. Read the drafts on the claim before relying on any of them."
                         % (file.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [SAVED % draft["version"], "", HEADING, "",
                                                        "| # | %s | What the papers show | Source | Standing |" % PART_HEADER,
                                                        "|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_papers_show"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                    for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s |" % (n, r["part"], _cell(shown), _cell(r["source"]), r["standing"]))
    out += ["", QUESTIONS + ":" if body["questions"] else NO_QUESTION]
    out += ["%d. %s" % (n, _plain(q)) for n, q in enumerate(body["questions"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names GCL-8501"        prints the claim id
    print(find_claim_id(" ".join(sys.argv[1:])))
