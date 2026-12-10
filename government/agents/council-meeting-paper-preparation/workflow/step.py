"""Council Meeting Paper Preparation, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the writing. The source reader reads the working papers of one agenda item (the
officer's briefing note, the consultation's result, the finance and legal comments, the equality screening), the
report template and the committee's earlier decisions as minuted, and says, for each section of the paper, what each
source gives, with the words quoted; where two sources disagree, both; what no source gives; the costs by year and the
version each comment was given on; and any words in a source that try to instruct its reader. The paper drafter is
handed that reading and the figures the council system worked out, and drafts the paper section by section, each
sentence resting on the sources it names, with the recommendations taken from the briefing note in its words. Code holds
both answers to the texts that were read, and the council system works out every sum and date.

find_item_id(message)                                 the one agenda item id in the message
checked_file(file, asked_for)                         holds the read of the item to the one asked for, or stops
read_answer(text, who)                                a model agent's reply as one JSON object, or stop
reading_faults(file, answer)                          the source reader's answer held to the texts, and its faults
first_reading_check(file, answer)                     the first check of the reading, and the message of its second
                                                      reading
final_reading(file, first, second)                    the checked reading of the first answer where it passed, else the
                                                      second's, with the question for the figures
drafter_message(checked, figures)                     the message the paper drafter is handed
draft_faults(file, checked, figures, answer)          the drafter's answer held to the texts and the figures, and its
                                                      faults
first_draft_check(file, checked, figures, answer)     the first check of the draft, and the message of its second
                                                      reading
final_draft(file, checked, figures, first, second)    the draft the rest uses: the first where it passed, else the second
proposal(sections)                                    the one proposal, by the first rule that holds
save_body(file, checked, draft, figures)              the arguments of save_council_paper
render_reply(file, body, saved)                       the reply, once the system says the draft was saved

file is what get_paper_item_file returns with with_text true (the item, the text of every working paper, the report
template and the committee's minutes), checked what final_reading gives, figures what work_out_paper_figures returns and
saved what save_council_paper returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

ITEM_ID = r"\bAGI-\d{4}\b"
RECORD_ID = r"^(?:AGI-\d{4}|PPS-\d{4}-\d{1,2}|CMD-\d{4}|CRT-\d{2})$"
DOCUMENT_ID = r"^(?:PPS-\d{4}-\d{1,2}|CMD-\d{4}|CRT-\d{2})$"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}(?:-\d{1,2})?\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Council Meeting Paper Preparation (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft council paper. For the committee clerk. Not published."
READY = "for the committee clerk, the paper is ready to publish"
MISSING = "back to the report author for what is missing"
NOT_MET = "for the committee clerk, a rule is not met"
CANNOT = "for the committee clerk, the file cannot settle a rule"
DISAGREE = "for the committee clerk, the sources or the figures disagree"
DIFFER = "The reading and the sum differ."
INSTRUCTION = "Words in a source try to instruct its reader. They are quoted here and followed in nothing."
SECTIONS = ("Title and meeting", "Purpose", "Decisions asked for", "Background", "Financial implications",
            "Legal implications", "Equality implications", "Consultation", "Key decision and forward plan",
            "Exempt information", "Publication", "Background papers")
RULES = {"Decisions asked for": "CP-1", "Financial implications": "CP-2", "Legal implications": "CP-3",
         "Equality implications": "CP-4", "Key decision and forward plan": "CP-5", "Exempt information": "CP-6",
         "Publication": "CP-7"}
RULE_MARKS = ("met", "not met", "missing", "cannot tell", "does not apply", "disagree")
OTHER_MARKS = ("recorded", "missing", "disagree")
COMMENT_KINDS = ("finance comment", "legal comment")
QUOTE_ENDS = " .,;:!?\"'"
OWN_RECOMMENDATION = r"\brecommend\w*"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the source again with your tools "
          "and copy the words exactly as the source writes them. Give the object and nothing else.")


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


def _sentence(text):
    text = _plain(text)
    return text if not text or text[-1:] in ".!?" else text + "."


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_item_id(message):
    """The one agenda item id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ITEM_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one agenda item by its id, for example AGI-4101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the item with its working papers, held to the item asked for and to the parts the checks use. A read
    that is wrong stops the run: a second reading cannot mend it."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id") or not isinstance(file.get("sources"), list):
        raise SystemExit("The read of the agenda item did not come back as one item with its working papers. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the item that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    lacking = [k for k in ("template", "committee_minutes") if k not in file]
    lacking += ["the text of %s" % s.get("id") for s in file["sources"] if "text" not in s]
    if lacking:
        raise SystemExit("The read of %s lacks %s, which the checks use. %s" % (file["id"], ", ".join(lacking), NOTHING))
    return file


def read_answer(text, who="the source reader"):
    """A model agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("The answer of %s is not one JSON object. %s" % (who, NOTHING))
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The answer of %s is not valid JSON. %s" % (who, NOTHING))
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The answer of %s is not one JSON object. %s" % (who, NOTHING))
    return answer


def _strings(node):
    """Every text and number in a value, each as a string."""
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif node is not None and not isinstance(node, bool):
        yield str(node)


def texts_of(file, figures=None):
    """The text of every record a statement may rest on, by id: the item as the author keeps it (with the system's
    figures, where they are given), each working paper, the report template and each minute of the committee."""
    item = {k: v for k, v in file.items() if k not in ("sources", "template", "committee_minutes", "sentence")}
    out = {file["id"]: " ".join(_plain(x) for x in list(_strings(item)) + list(_strings(figures or {})))}
    for s in file["sources"]:
        out[s["id"]] = _plain(s["text"])
    template = file.get("template") or {}
    if template.get("id"):
        out[template["id"]] = _plain(template.get("text"))
    for m in file.get("committee_minutes") or []:
        out[m["id"]] = _plain(m.get("text"))
    return out


def quote_is_in(text, quote):
    """A quote is in a text when the text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return bool(bare) and bare in _plain(text)


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d]|[.,:]\d)" % re.escape(f), where)]


def _amount_in(quote, amount):
    """Whether a sum stands in a quote as a figure: 160,000.00, 160,000 or 160000."""
    forms = {"%s" % format(amount, ",.2f"), "%.2f" % amount}
    if float(amount).is_integer():
        forms |= {format(amount, ",.0f"), "%d" % amount}
    return any(re.search(r"(?<![\d.,])%s(?![\d]|[.,]\d)" % re.escape(f), _plain(quote)) for f in forms)


def _echoes(text, quote, run=5):
    """Whether a sentence holds a run of five words or more of a quote, in any case and with any marks between."""
    said = " ".join(re.findall(r"[a-z0-9']+", _plain(text).lower()))
    words = re.findall(r"[a-z0-9']+", _plain(quote).lower())
    if len(words) < run:
        return bool(words) and " ".join(words) in said
    return any((" %s " % " ".join(words[n:n + run])) in " %s " % said for n in range(len(words) - run + 1))


def _items(answer, key, label, faults):
    value = answer.get(key)
    if not isinstance(value, list):
        faults.append("the answer has no list of %s" % label)
        return []
    return [x if isinstance(x, dict) else {} for x in value]


# ---------------------------------------------------------------- the source reader

def reading_faults(file, answer):
    """The source reader's answer held to the texts of the item's working papers, the template and the minutes. Gives
    the checked reading and the list of faults, each a short sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    iid, texts = file["id"], texts_of(file)
    kinds = {s["id"]: s["kind"] for s in file["sources"]}
    faults, seen = [], set()

    def held(name, value, documents_only=False):
        rid = _plain(value).upper()
        if not re.match(RECORD_ID, rid):
            faults.append("%s names %r, which is not a record id" % (name, value))
            return ""
        if rid not in texts:
            faults.append("%s names %s, which is not a record of %s" % (name, rid, iid))
            return ""
        if documents_only and not re.match(DOCUMENT_ID, rid):
            faults.append("%s names %s, which is not a working paper, a minute or the template" % (name, rid))
            return ""
        seen.add(rid)
        return rid

    def quoted(name, rid, quote):
        quote = _plain(quote)
        if not quote:
            faults.append("%s quotes no words" % name)
        elif rid and not quote_is_in(texts[rid], quote):
            faults.append("the quote of %s is not in %s: %r" % (name, rid, quote))
        return quote

    def own(name, said, quotes, rids):
        where = " ".join(list(quotes) + [texts[r] for r in rids if r in texts])
        for figure in _figures_found_nowhere(said, where):
            faults.append("%s gives the figure %s, which is found nowhere in its quote or its source" % (name, figure))

    def section_of(name, value):
        section = _plain(value)
        if section not in SECTIONS:
            faults.append("%s names the section %r, which is not a section of the template" % (name, value))
        return section

    if _plain(answer.get("item")).upper() != iid:
        faults.append("the answer is about %s, not %s" % (_plain(answer.get("item")) or "no item", iid))
    says = []
    for k, x in enumerate(_items(answer, "says", "what the sources say", faults), start=1):
        name = "what a source says %d" % k
        section, rid = section_of(name, x.get("section")), held(name, x.get("source"))
        quote, finding = quoted(name, rid, x.get("quote")), _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing" % name)
        own(name, finding, [quote], [rid])
        says.append({"section": section, "source": rid, "quote": quote, "finding": finding})
    if not says:
        faults.append("the answer gives nothing a source says")
    disagree = []
    for k, x in enumerate(_items(answer, "disagree", "sources that disagree", faults), start=1):
        name = "disagreement %d" % k
        section = section_of(name, x.get("section"))
        rid, other = held(name, x.get("source"), True), held("%s, the other source" % name, x.get("other"), True)
        if rid and rid == other:
            faults.append("%s sets a source against itself" % name)
        quote, words = quoted(name, rid, x.get("quote")), quoted("%s, the other source" % name, other, x.get("words"))
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing" % name)
        own(name, finding, [quote, words], [rid, other])
        disagree.append({"section": section, "source": rid, "quote": quote, "other": other, "words": words,
                         "finding": finding})
    gaps = []
    for k, x in enumerate(_items(answer, "gaps", "what no source gives", faults), start=1):
        name = "gap %d" % k
        section, finding = section_of(name, x.get("section")), _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing" % name)
        own(name, finding, [], list(texts))
        gaps.append({"section": section, "finding": finding})
    costs = []
    for k, x in enumerate(_items(answer, "costs", "costs", faults), start=1):
        name = "cost %d" % k
        rid = held(name, x.get("source"), True)
        quote, year, amount = quoted(name, rid, x.get("quote")), _plain(x.get("year")), x.get("amount")
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            faults.append("%s gives the amount %r, which is not a number" % (name, amount))
            amount = None
        elif quote and not _amount_in(quote, float(amount)):
            faults.append("%s gives the amount %s, which is not in its quote" % (name, amount))
        if year and quote and year not in quote:
            faults.append("%s gives the year %r, which is not in its quote" % (name, year))
        costs.append({"source": rid, "year": year, "amount": float(amount) if amount is not None else 0.0,
                      "quote": quote})
    versions = []
    for k, x in enumerate(_items(answer, "versions", "versions of the comments", faults), start=1):
        name = "version %d" % k
        rid = held(name, x.get("source"), True)
        if rid and kinds.get(rid) not in COMMENT_KINDS:
            faults.append("%s names %s, which is not a finance or legal comment" % (name, rid))
        quote, version = quoted(name, rid, x.get("quote")), _plain(x.get("version"))
        if not version or not re.search(r"\d", version):
            faults.append("%s gives no version number" % name)
        elif quote and version not in quote:
            faults.append("%s gives %r, which is not in its quote" % (name, version))
        versions.append({"source": rid, "version": version, "quote": quote})
    told = {v["source"] for v in versions}
    for s in file["sources"]:
        if s["kind"] in COMMENT_KINDS and s["id"] not in told:
            faults.append("the answer gives no version for %s, a %s" % (s["id"], s["kind"]))
    instructions = []
    for k, x in enumerate(_items(answer, "instructions", "instructions in a source", faults), start=1):
        name = "instruction %d" % k
        rid = held(name, x.get("source"), True)
        instructions.append({"source": rid, "quote": quoted(name, rid, x.get("quote"))})
    left = [s["id"] for s in file["sources"] if s["id"] not in seen]
    if left:
        faults.append("the answer does not account for %s: every working paper is cited somewhere" % ", ".join(left))
    return {"item": iid, "says": says, "disagree": disagree, "gaps": gaps, "costs": costs, "versions": versions,
            "instructions": instructions}, faults


def task_line(iid):
    """The message the source reader was handed, word for word, as the agent step gives it."""
    return "Read the working papers of agenda item %s." % iid


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_reading_check(file, answer):
    """The first check of the source reader's answer. A fault of the answer does not stop the run: it is named, and
    handed back for a second reading."""
    _, faults = reading_faults(file, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(file["id"]), answer, faults)}


def final_reading(file, first, second):
    """The checked reading the rest of the graph uses, with the question for the figures: the first answer where it has
    no fault, and the second reply is then ignored; otherwise the second answer, held to the same check. A fault of
    the second answer stops the run and nothing is saved."""
    checked, faults = reading_faults(file, first)
    if faults:
        checked, faults = reading_faults(file, second)
        if faults:
            raise SystemExit("The source reader's answer is refused after a second reading: %s. %s"
                             % ("; ".join(faults), NOTHING))
    return {"item": file["id"], "reading": checked,
            "ask_costs": [{"source_id": c["source"], "year": c["year"], "amount_usd": c["amount"]}
                          for c in checked["costs"]],
            "ask_comments": [{"source_id": v["source"], "version_as_written": v["version"]}
                             for v in checked["versions"]]}


def drafter_message(checked, figures):
    """The message the paper drafter is handed: one sentence, then the reading and the figures as one JSON object."""
    checked, figures = _loaded(checked), _loaded(figures)
    keep = {k: v for k, v in figures.items() if k != "demo_data"}
    return ("Draft the council paper for agenda item %s. The reading of its working papers, held to their words, and "
            "the figures the council system worked out follow as one JSON object.\n%s"
            % (checked["item"], json.dumps({"item": checked["item"], "reading": checked["reading"], "figures": keep})))


# ---------------------------------------------------------------- the paper drafter

def _briefing(file):
    return next((s for s in file["sources"] if s["kind"] == "briefing note"), None)


def draft_faults(file, checked, figures, answer):
    """The paper drafter's answer held to the texts and the figures. Gives the parts the rest uses (each section with
    its mark and sentences, the recommendations, the items for the report author) and the list of faults. It stops
    nothing: the caller decides."""
    checked, figures = _loaded(checked), _loaded(figures)
    try:
        answer = read_answer(answer, "the paper drafter")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    iid, texts = file["id"], texts_of(file, figures)
    every = " ".join(texts.values())
    told = [x["quote"] for x in checked["reading"]["instructions"]]
    faults = []
    if _plain(answer.get("item")).upper() != iid:
        faults.append("the answer is about %s, not %s" % (_plain(answer.get("item")) or "no item", iid))
    sections = {}
    for k, x in enumerate(_items(answer, "sections", "sections", faults), start=1):
        section = _plain(x.get("section"))
        name = "section %r" % section if section else "section %d" % k
        if section not in SECTIONS:
            faults.append("%s is not a section of the template" % name)
            continue
        if section in sections:
            faults.append("%s is given twice" % name)
            continue
        mark = _plain(x.get("mark")).lower()
        allowed = RULE_MARKS if section in RULES else OTHER_MARKS
        if mark not in allowed:
            faults.append("%s has the mark %r, which is not on its list" % (name, x.get("mark")))
        sentences = []
        given = x.get("sentences")
        if not isinstance(given, list) or not given:
            faults.append("%s has no sentence" % name)
            given = []
        for n, s in enumerate(given, start=1):
            s = s if isinstance(s, dict) else {}
            label = "sentence %d of %s" % (n, name)
            text = _plain(s.get("text"))
            if not text:
                faults.append("%s is empty" % label)
            sources = s.get("sources") if isinstance(s.get("sources"), list) else []
            rids = []
            for value in sources:
                rid = _plain(value).upper()
                if not re.match(RECORD_ID, rid):
                    faults.append("%s names %r, which is not a record id" % (label, value))
                elif rid not in texts:
                    faults.append("%s names %s, which is not a record of %s" % (label, rid, iid))
                else:
                    rids.append(rid)
            if not sources:
                faults.append("%s rests on nothing: it names no source" % label)
            quotes = []
            for q in s.get("quotes") if isinstance(s.get("quotes"), list) else []:
                q = q if isinstance(q, dict) else {"source": "", "words": q}
                rid, words = _plain(q.get("source")).upper(), _plain(q.get("words"))
                if rid not in rids:
                    faults.append("a quote of %s names %s, which is not one of its sources" % (label, rid or "no source"))
                elif not quote_is_in(texts[rid], words):
                    faults.append('the words "%s" of %s are not in %s' % (words.strip(QUOTE_ENDS), label, rid))
                else:
                    quotes.append({"source": rid, "words": words})
            where = " ".join([q["words"] for q in quotes] + [texts[r] for r in rids])
            for figure in _figures_found_nowhere(text, where):
                faults.append("%s gives the figure %s, which none of its sources holds" % (label, figure))
            if re.search(OWN_RECOMMENDATION, text, re.I):
                faults.append("%s makes a recommendation of its own: the recommendations are the briefing note's, in "
                              "their own list" % label)
            if any(_echoes(text, words) for words in told):
                faults.append("%s uses the words of an instruction in a source" % label)
            sentences.append({"text": text, "sources": rids, "quotes": quotes})
        sections[section] = {"section": section, "mark": mark, "sentences": sentences}
    for section in SECTIONS:
        if section not in sections and not any(("section %r" % section) in f for f in faults):
            faults.append("the answer has no section %s" % section)
    briefing = _briefing(file)
    asked = _plain(briefing["text"]).split("Recommendations:", 1)[-1] if briefing else ""
    recommendations = []
    for k, r in enumerate(_items(answer, "recommendations", "recommendations", faults), start=1):
        label = "recommendation %d" % k
        words, rid = _plain(r.get("words")), _plain(r.get("source")).upper()
        if not briefing or rid != briefing["id"]:
            faults.append("%s names %s: a recommendation is taken only from the briefing note%s"
                          % (label, rid or "no source", " %s" % briefing["id"] if briefing else ""))
        elif not quote_is_in(asked, words):
            faults.append("%s is not one the briefing note makes in its words: %r" % (label, words))
        recommendations.append({"source": rid, "words": words})
    if not recommendations:
        faults.append("the answer gives no recommendation")
    author = []
    given = answer.get("author")
    if not isinstance(given, list):
        faults.append("the answer has no list of items for the report author")
        given = []
    for k, a in enumerate(given, start=1):
        text = _plain(a.get("text") if isinstance(a, dict) else a)
        if not text:
            faults.append("item %d for the report author is empty" % k)
            continue
        for figure in _figures_found_nowhere(text, every):
            faults.append("item %d for the report author gives the figure %s, which is found nowhere" % (k, figure))
        author.append(text)
    return {"item": iid, "sections": sections, "recommendations": recommendations, "author": author}, faults


def first_draft_check(file, checked, figures, answer):
    """The first check of the paper drafter's answer. A fault of the answer does not stop the run: it is named, and
    handed back for a second reading. Figures for another item do stop it."""
    figures = _loaded(figures)
    if figures.get("item_id") != file["id"]:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("item_id"), file["id"], NOTHING))
    _, faults = draft_faults(file, checked, figures, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(drafter_message(checked, figures), answer, faults)}


def final_draft(file, checked, figures, first, second):
    """The draft the rest of the graph uses: the first answer where it has no fault, else the second, held to the same
    check. A fault of the second answer stops the run and nothing is saved."""
    draft, faults = draft_faults(file, checked, figures, first)
    if faults:
        draft, faults = draft_faults(file, checked, figures, second)
        if faults:
            raise SystemExit("The paper drafter's answer is refused after a second reading: %s. %s"
                             % ("; ".join(faults), NOTHING))
    return draft


# ---------------------------------------------------------------- the marks, the figures and the draft

def figures_allow(section, figures):
    """The marks the system's figures leave open for a section, and the sentence that says why; None for a section the
    figures do not touch."""
    figures = _loaded(figures)
    comments = figures.get("comments") or []

    def current(kind):
        return any(c.get("kind") == kind and c.get("on_current_version") for c in comments)

    if section == "Publication":
        if not figures.get("meeting_date"):
            return ("cannot tell", "disagree"), figures["publication_sentence"]
        return ("not met" if figures.get("publish_by_passed") else "met", "disagree"), figures["publication_sentence"]
    if section == "Key decision and forward plan":
        said = figures["forward_plan_sentence"]
        if not figures.get("key_decision"):
            return ("does not apply", "disagree"), said
        if not figures.get("meeting_date"):
            return ("cannot tell", "disagree"), said
        if figures.get("days_on_forward_plan") is None:
            return ("not met", "disagree"), said
        return ("met" if figures.get("at_least_28_days") else "not met", "disagree"), said
    if section == "Financial implications":
        said = " ".join([figures["budget_sentence"]] + [c["sentence"] for c in comments
                                                       if c.get("kind") == "finance comment"])
        if not figures.get("costs"):
            return ("does not apply", "missing", "disagree"), said
        allowed = ["not met", "missing", "cannot tell", "disagree"]
        if figures.get("within_budget") and current("finance comment"):
            allowed.append("met")
        return tuple(allowed), said
    if section == "Legal implications":
        said = " ".join(c["sentence"] for c in comments if c.get("kind") == "legal comment") or \
            "No legal comment was given a version."
        allowed = ["not met", "missing", "cannot tell", "disagree"] + (["met"] if current("legal comment") else [])
        return tuple(allowed), said
    return None


def proposal(sections):
    """The first proposal that holds: cannot tell; not met; missing; disagree; otherwise ready to publish. A section
    recorded, met or that does not apply, and an instruction in a source, change none."""
    marks = {s["mark"] for s in sections}
    for mark, said in (("cannot tell", CANNOT), ("not met", NOT_MET), ("missing", MISSING), ("disagree", DISAGREE)):
        if mark in marks:
            return said
    return READY


def _row(section, says, quotes, sources, mark):
    keep, seen = [], set()
    for q in quotes:
        key = (q["source"], q["words"])
        if re.match(DOCUMENT_ID, q["source"]) and key not in seen:
            seen.add(key)
            keep.append({"source": q["source"], "words": _plain(q["words"]).strip(QUOTE_ENDS)})
    return {"section": section, "what_the_paper_says": _cell(says), "source": _cell(", ".join(dict.fromkeys(sources))),
            "mark": mark, "quotes": keep}


def save_body(file, checked, draft, figures):
    """The arguments of save_council_paper. The sections in the template's order, each with the drafter's sentences,
    the sources they name and the words they quote. The decisions asked for begin with the briefing note's
    recommendations, numbered. Where the drafter's mark is one the system's figures leave closed, the section is
    marked disagree and shows both. Then a row for each two sources the reader found to disagree, and for each
    instruction in a source. The proposal is chosen by code."""
    checked, figures, draft = _loaded(checked), _loaded(figures), _loaded(draft)
    iid = file["id"]
    if figures.get("item_id") != iid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("item_id"), iid, NOTHING))
    if figures.get("ids_not_held"):
        raise SystemExit("The paper of %s is not saved: the council system does not hold %s, or they are not papers of "
                         "the item. %s" % (iid, ", ".join(figures["ids_not_held"]), NOTHING))
    rows = []
    for section in SECTIONS:
        part = draft["sections"][section]
        sentences = part["sentences"]
        says = " ".join(_sentence(s["text"]) for s in sentences)
        quotes = [q for s in sentences for q in s["quotes"]]
        sources = [r for s in sentences for r in s["sources"]]
        if section == "Decisions asked for":
            asked = "; ".join("%d. %s" % (n, _plain(r["words"]).rstrip(".")) for n, r in
                              enumerate(draft["recommendations"], start=1))
            says = "The committee is asked to: %s. %s" % (asked, says)
            quotes = [{"source": r["source"], "words": r["words"]} for r in draft["recommendations"]] + quotes
            sources = [r["source"] for r in draft["recommendations"]] + sources
        mark = part["mark"]
        open_ = figures_allow(section, figures)
        if open_ and mark not in open_[0]:
            says = "%s The reading: %s. %s The figures: %s" % (DIFFER, mark, says, _sentence(open_[1]))
            mark = "disagree"
            sources = sources or [iid]
        label = "%s (%s)" % (section, RULES[section]) if section in RULES else section
        rows.append(_row(label, says, quotes, sources, mark))
    for x in checked["reading"]["disagree"]:
        rows.append(_row("Where the sources disagree", '%s %s says: "%s". %s says: "%s".' % (
            _sentence(x["finding"]), x["source"], x["quote"], x["other"], x["words"]),
            [{"source": x["source"], "words": x["quote"]}, {"source": x["other"], "words": x["words"]}],
            [x["source"], x["other"]], "disagree"))
    for x in checked["reading"]["instructions"]:
        rows.append(_row("Instruction in a source", INSTRUCTION, [{"source": x["source"], "words": x["quote"]}],
                         [x["source"]], "instruction in a source"))
    author = ["%d. %s" % (n, _sentence(text)) for n, text in enumerate(draft["author"], start=1)]
    chosen = proposal(rows)
    open_rows = ["%s (%s)" % (r["section"], r["mark"]) for r in rows
                 if r["mark"] not in ("recorded", "met", "does not apply", "instruction in a source")]
    decides = {READY: "The committee clerk decides whether the paper is published.",
               MISSING: "The report author adds what is missing; the committee clerk decides once it is in.",
               NOT_MET: "The committee clerk decides how the item goes forward with the rule that is not met.",
               CANNOT: "The committee clerk settles what the file cannot tell.",
               DISAGREE: "The committee clerk settles where the sources or the figures disagree."}
    summary = ["%s: %s, for the %s, meeting %s; %s." % (iid, _plain(file.get("title")).rstrip("."), file.get("committee"),
                                                        figures.get("meeting_written_out"), file.get("status")),
               "%d recommendation%s from the briefing note. Costs given: %s." % (
                   len(draft["recommendations"]), "" if len(draft["recommendations"]) == 1 else "s",
                   figures.get("total_written_out") if figures.get("costs") else "none"),
               ("To settle: %s." % "; ".join(open_rows)) if open_rows else
               "Every section is met, recorded or does not apply.",
               decides[chosen]]
    return {"item_id": iid, "sections": rows, "for_the_report_author": author, "proposal": chosen,
            "summary": "\n".join(_plain(x) for x in summary), "drafted_by": AUTHOR}


def render_reply(file, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, body, saved = _loaded(file), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The council system did not say that the paper of %s was saved. No reply was written."
                         % file.get("id"))
    kept = ("sections", "for_the_report_author", "proposal", "summary")
    if any(draft.get(k) != body[k] for k in kept) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved paper of %s, version %s, does not hold the paper that was built. No reply was "
                         "written. Read the papers on the item before relying on any of them."
                         % (file.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the paper is saved as a draft. The item is unchanged and nothing was published."
        % draft["version"], "", HEADING, "",
        "| # | Section | What the paper says | The sources' words | Source | Mark |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["sections"], start=1):
        words = "; ".join('"%s"' % _plain(q["words"]) for q in r["quotes"]) or "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["section"], _cell(r["what_the_paper_says"]), words,
                                                         _cell(r["source"]), r["mark"]))
    if body["for_the_report_author"]:
        out += ["", "For the report author"] + body["for_the_report_author"]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names AGI-4101"        prints the item id
    print(find_item_id(" ".join(sys.argv[1:])))
