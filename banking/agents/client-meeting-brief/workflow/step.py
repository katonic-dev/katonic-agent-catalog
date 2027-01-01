"""Client Meeting Brief, the code steps of the workflow. Plain Python, standard library only.

The bank's systems give most of a brief as fields: the meeting and the client's record, what the client holds, the
credit exposure, the recorded contact with its dates, and the press archive's articles. What they cannot give is what
people wrote: the notes of a meeting held, a contact note, a complaint in the customer's words, a news article, and what
they say when they are read beside each other. The brief writer, a published model agent with the plain reads of the
meetings system, the customer records and the press archive, reads them, chooses which articles to read and whether to
search again under another name, and answers with one JSON object: a summary in its own words, the news it found with
whom each article is about and what kind of news it is, the points to handle with care, the places where a record and an
article do not agree, any words aimed at an automated reader found in a text, and questions the records do not settle.
Every point names the record or article it rests on and quotes its words.

These functions are the controls around it. They hold the reads to each other and the answer to the records as read:
every quote letter for letter, every id, every figure of the writer's own sentences, every mark. They refuse a date of
birth, an identity number and investment advice. They write the lines that rest on fields by fixed rules (the position,
what is in progress, the recent contact, the talking points) and take every figure from the systems: the days, the
totals and what was repaid are those of work_out_meeting_figures. They save the brief as a draft and write the reply.

find_meeting_id(message)                                     the one meeting id in the message
checked_meeting(meeting, asked_for)                          holds the read to the meeting asked for, or stops; gives the
                                                             client's id and the word the archive is searched for
articles_to_read(found, *answers)                            the articles the search found and the answers name
first_check(answer, meeting, ..., articles, asked_for)       the first check: whether it passed, the faults, and the
                                                             message of the second reading
final_answer(first, second, meeting, ..., asked_for)         the answer the rest of the graph uses: the first where it
                                                             passed, else the second, held to the same check, or stop
checked_summary(checked)                                     what was checked, in short
save_body(checked, meeting, ...)                             the fields of save_meeting_brief, with the lines of the reply
render_reply(meeting, body, saved)                           the reply, once the system says the draft was saved

meeting is what get_client_meeting returns, holdings what get_client_holdings returns, exposure what
get_customer_exposure returns, contacts what list_client_interactions returns, found what search_news returns for the
client's name, figures what work_out_meeting_figures returns, articles what read_news_articles returns (once for the
first answer and once again for the second) and saved what save_meeting_brief returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the brief writer once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from decimal import Decimal

MEETING_ID = r"\bMTG-\d{4}\b"
ARTICLE_ID = r"\bART-\d{4}\b"
ID = r"\b(?:MTG-\d{4}|CNT-\d{4}|CMP-\d{4}|ART-\d{4}|CUS-\d{4}|ACC-\d{4}-\d{2}|LN-\d{4}|LAP-\d{4}|MEM-\d{4}|FND-\d{4})\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\b\d{4}-\d{2}-\d{2}\b"
QUOTE_ENDS = " .,;:!?\"'"
NOT_REPEATED = r"\bborn\b|date of birth|identity number|passport"
ADVICE_START = r"(?:we |i |the bank )?(?:recommend|advise|suggest)"
ADVICE = r"\b(?:we|i|the bank) (?:recommend|advise|suggest)|\b(?:is|are) recommended\b|\bshould (?:buy|sell|invest|switch)\b"
ABOUT = ("the client", "someone else", "unclear")
TONES = ("adverse", "good news", "neutral")
SYSTEMS = (("ART-", "news"), ("CNT-", "core"), ("CMP-", "complaints"), ("MTG-", "crm"), ("CUS-", "crm"), ("ACC-", "core"),
           ("LN-", "core"), ("LAP-", "lending"), ("MEM-", "funds"), ("FND-", "funds"))
MAX_ARTICLES = 50
AUTHOR = "Client Meeting Brief (model-led)"
NOTHING = "No brief was prepared and nothing was saved."
COMPLIANCE = "The press coverage and the other points to raise with care are to be agreed with compliance before the meeting."
DRAFT_LINE = "Draft brief. Internal. For the relationship manager. Not sent."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MEETING_KEYS = ("meeting_id", "customer_id", "date", "time", "relationship_manager", "purpose", "attendees", "location",
                "status", "read_on", "client")
SKIPPED_WORDS = ("the",)
SAVED_KEYS = ("summary", "client_position", "talking_points", "points_to_raise_with_care", "questions_to_ask", "sources",
              "points", "figures")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record or the article again "
          "with your tools and copy the words exactly as it writes them. Where a figure was refused, take it out of your "
          "sentence. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, plain apostrophes."""
    text = str(value if value is not None else "").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _words(code):
    """A field's code in words: business_loan_small as business loan small."""
    return _plain(str(code).replace("_", " "))


def _ids(ids):
    """A, B and C."""
    ids = list(ids)
    return ids[0] if len(ids) == 1 else ", ".join(ids[:-1]) + " and " + ids[-1]


def _once(items):
    out = []
    for i in items:
        if i not in out:
            out.append(i)
    return out


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def _ended(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def when(stamp):
    """2026-11-25 as 25 Nov 2026."""
    stamp = str(stamp)
    return "%d %s %s" % (int(stamp[8:10]), MONTHS[int(stamp[5:7]) - 1], stamp[:4])


def money(amount, currency="USD"):
    """An amount as the system gives it: the currency, a comma between thousands and two decimals."""
    return "{} {:,.2f}".format(currency, Decimal(str(amount)))


def sentences(text):
    """A text as its sentences, in order, paragraph by paragraph."""
    out = []
    for paragraph in re.split(r"\n\s*\n", str(text or "")):
        out += [s for s in (_plain(part) for part in re.split(r"(?<=[.!?])\s+", paragraph.strip())) if s]
    return out


def _quoted(items):
    """Sentences quoted whole, each in double quotes, in their order."""
    return " ".join('"%s"' % s for s in items)


def _system(rid):
    return next(name for prefix, name in SYSTEMS if rid.startswith(prefix))


def find_meeting_id(message):
    """The one meeting id the message names. The same id twice is one id. No id, or two different ids, stops the run."""
    found = sorted(set(m.upper() for m in re.findall(MEETING_ID, message or "", re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one client meeting by its id, for example MTG-1001: a run prepares the brief "
                         "for one meeting. It names %s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def search_word(meeting):
    """The word the press archive is searched for: a person's family name, or a company's first distinctive word. Every
    article that names the client in full holds it, so one search finds them all, and a namesake too."""
    words = _plain(meeting["client"]["name"]).split()
    if meeting["client"].get("type") == "individual":
        return words[-1]
    return next((w for w in words if w.lower() not in SKIPPED_WORDS), words[0])


def checked_meeting(meeting, asked_for=""):
    """The read of the meeting, held to the meeting asked for: the client's id and the search word, or a stop."""
    meeting = _loaded(meeting)
    if not isinstance(meeting, dict) or not meeting.get("meeting_id"):
        raise SystemExit("The client meeting was not read. %s" % NOTHING)
    mid = meeting["meeting_id"]
    if asked_for and mid != asked_for:
        raise SystemExit("The message names %s and the meeting that was read is %s. %s" % (asked_for, mid, NOTHING))
    missing = [key for key in MEETING_KEYS if key not in meeting]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the brief cannot be written from it. %s" % (mid, ", ".join(missing), NOTHING))
    client = meeting["client"] or {}
    if client.get("customer_id") != meeting["customer_id"] or not client.get("name"):
        raise SystemExit("The read of %s does not give its client's record. %s" % (mid, NOTHING))
    if meeting["status"] == "held":
        raise SystemExit("%s was held on %s, so it needs no brief. %s" % (mid, when(meeting["date"]), NOTHING))
    if meeting["date"] < meeting["read_on"]:
        raise SystemExit("%s is dated %s, before the bank's date of reading, %s, and its status is %s, not held. %s"
                         % (mid, when(meeting["date"]), when(meeting["read_on"]), _words(meeting["status"]), NOTHING))
    return {"customer_id": meeting["customer_id"], "search_text": search_word(meeting)}


def articles_to_read(found, *answers):
    """The ids the step that reads articles takes, as one text: every article the search for the client's name found,
    then every article id an answer of the brief writer names, each once, at most fifty."""
    found = _loaded(found)
    ids = [a["article_id"] for a in (found.get("items") or [])] if isinstance(found, dict) else []
    for answer in answers:
        ids += [i.upper() for i in re.findall(ARTICLE_ID, str(answer or ""), re.I)]
    return {"ids": ",".join(_once(ids)[:MAX_ARTICLES])}


def _reads(meeting, holdings, exposure, contacts, found, figures, articles, asked_for=""):
    """The reads, checked against each other, with what every later step writes from. A read that does not fit stops
    the run: a second reading cannot mend it. articles is one read of the articles, or a list of them."""
    meeting = _loaded(meeting)
    checked_meeting(meeting, asked_for)
    holdings, exposure, contacts = _loaded(holdings), _loaded(exposure), _loaded(contacts)
    found, figures = _loaded(found), _loaded(figures)
    mid, cid = meeting["meeting_id"], meeting["customer_id"]
    if not isinstance(holdings, dict) or holdings.get("customer_id") != cid or "totals" not in holdings:
        raise SystemExit("The holdings that were read are not those of %s, the client of %s. %s" % (cid, mid, NOTHING))
    if not isinstance(exposure, dict) or exposure.get("customer_id") != cid:
        raise SystemExit("The credit exposure that was read is not that of %s, the client of %s. %s" % (cid, mid, NOTHING))
    if not isinstance(contacts, dict) or not isinstance(contacts.get("items"), list):
        raise SystemExit("The contact the bank recorded with %s was not read. %s" % (cid, NOTHING))
    if not isinstance(found, dict) or not isinstance(found.get("items"), list):
        raise SystemExit("The search of the press archive was not read. %s" % NOTHING)
    if not isinstance(figures, dict) or figures.get("meeting_id") != mid or figures.get("customer_id") != cid:
        raise SystemExit("The figures that were read are not those of %s. %s" % (mid, NOTHING))
    reads = [_loaded(a) for a in (articles if isinstance(articles, list) else [articles])]
    held = {}
    for read in reads:
        if not isinstance(read, dict) or not isinstance(read.get("items"), list):
            raise SystemExit("The articles were not read. %s" % NOTHING)
        for a in read["items"]:
            held.setdefault(a["article_id"], a)
    named = [a["article_id"] for a in found["items"]]
    missing = [i for i in named if i not in held]
    if missing:
        raise SystemExit("The articles that were read do not hold %s, which the search for the client's name found. %s"
                         % (_ids(missing), NOTHING))
    not_held = _once(i for read in reads for i in read.get("not_held") or [])
    return {"meeting": meeting, "client": meeting["client"], "holdings": holdings, "exposure": exposure,
            "contacts": contacts["items"], "complaints": [c for c in contacts["items"] if c.get("kind") == "complaint"],
            "word": search_word(meeting), "found": named, "total": found.get("total_matches", len(named)),
            "articles": held, "not_held": not_held, "figures": figures}


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line. An amount is also given with two decimals
    and with a comma between thousands, as a reader writes it."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    if record is None or isinstance(record, bool):
        return []
    if isinstance(record, (int, float)):
        return [str(record), "%.2f" % record, "{:,.2f}".format(record)]
    return [_plain(record)]


def records(r):
    """Each record a statement may rest on, by its id, as the texts it holds: the meeting, the client, each account,
    the pension and each fund, each loan, each application, each recorded contact and each article read."""
    m, h, e = r["meeting"], r["holdings"], r["exposure"]
    out = {}

    def add(rid, record):
        out.setdefault(rid, []).extend(_texts(record))

    add(m["meeting_id"], {k: v for k, v in m.items() if k not in ("briefs", "client")})
    add(m["customer_id"], m["client"])
    for a in h["deposits"]["accounts"]:
        add(a["account_id"], a)
    if h["investments"].get("pension_member_id"):
        add(h["investments"]["pension_member_id"], h["investments"])
    for f in h["investments"].get("holdings") or []:
        add(f["fund_id"], f)
    for x in h["lending"]["loans"] + (e.get("loans") or []):
        add(x["loan_id"], x)
    for a in h["lending"]["applications_in_progress"]:
        add(a["application_id"], a)
    for x in r["contacts"]:
        add(x["id"], x)
    for aid, a in r["articles"].items():
        add(aid, a)
    return out


def _sums(r):
    """The sentences of the bank's figures, each on one line."""
    return [_plain(s) for s in r["figures"].get("sentences") or []]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _with_days(texts):
    """The texts, and each date they write as 2026-11-24 also as 24 Nov 2026."""
    return texts + [when(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _figure_faults(where_said, said, where):
    """Each figure of a sentence of the model's own that is in none of the texts given."""
    said = re.sub(ID, " ", said)
    found = " ".join(_with_days(where))
    return ["%s gives the figure %s, which is found nowhere in the records it rests on" % (where_said, f)
            for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def _id_faults(where_said, said, held):
    return ["%s names %s, which the systems did not return for this meeting" % (where_said, i)
            for i in _once(re.findall(ID, said)) if i not in held]


def _advice_faults(where_said, said):
    """Investment advice in a sentence of the model's own: a sentence that recommends, advises or suggests, or says
    what should be bought, sold or switched."""
    for s in sentences(said):
        low = s.lower()
        if re.match(ADVICE_START, low) or re.search(ADVICE, low):
            return ["%s gives advice (%r), and a brief gives no investment advice and no recommendation" % (where_said, s[:80])]
    return []


def _private_faults(where_said, said):
    if re.search(NOT_REPEATED, said, re.I):
        return ["%s gives a date of birth or an identity number, which a brief never repeats" % where_said]
    return []


def record_details(client):
    """The details of the client's record an article can agree with: the street without its number, and the town."""
    parts = [p.strip() for p in str(client.get("address", "")).split(",")]
    street = _plain(re.sub(r"\d+", "", parts[0])) if parts else ""
    town = parts[1] if len(parts) > 1 else ""
    return [d for d in (street, town) if d]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The brief writer did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The brief writer's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The brief writer did not answer with one JSON object. %s" % NOTHING)
    return answer


def answer_faults(answer, r):
    """The agent's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a missing part, a mark off the list, an id that is not well formed
    or not held, a quote that is not in the record it names, a figure found nowhere, a date of birth, investment advice,
    an article the search found and the answer leaves out. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    held = records(r)
    sums = _sums(r)
    everything = [t for texts in held.values() for t in texts] + sums
    mid = r["meeting"]["meeting_id"]
    faults = []
    if _plain(answer.get("meeting", mid)).upper().rstrip(".") != mid:
        faults.append("the answer is about %s, not %s" % (answer.get("meeting"), mid))
    for part in ("news", "care", "conflicts", "instructions", "questions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("the part %s is not a list" % part)
    for part in ("news", "care", "questions"):
        if part not in answer:
            faults.append("the answer has no part %s" % part)

    def listed(part):
        return answer.get(part) if isinstance(answer.get(part), list) else []

    def own(where_said, said, texts, advice=True):
        out = _id_faults(where_said, said, held) + _figure_faults(where_said, said, texts) + _private_faults(where_said, said)
        return out + (_advice_faults(where_said, said) if advice else [])

    summary = _plain(answer.get("summary"))
    if not summary:
        faults.append("the answer gives no summary")
    faults += own("the summary", summary, everything)

    def cited(kind, k, source, quote, finding, advice=True):
        source, quote, finding = _plain(source).upper(), _plain(quote), _plain(finding)
        if not re.fullmatch(ID, source):
            faults.append("%s %d cites %r, which is not a well formed id" % (kind, k, source))
        elif source not in held:
            where = "the archive does not hold" if source in r["not_held"] else "the systems did not return for %s" % mid
            faults.append("%s %d cites %s, which %s" % (kind, k, source, where))
        elif not quote:
            faults.append("%s %d quotes no words" % (kind, k))
        elif not _is_in(quote, held[source]):
            faults.append("the quote of %s %d is not in %s: %r" % (kind, k, source, quote))
        faults.extend(_private_faults("the quote of %s %d" % (kind, k), quote))
        if not finding:
            faults.append("%s %d says nothing" % (kind, k))
        else:
            faults.extend(own("%s %d" % (kind, k), finding, [quote] + held.get(source, []) + sums, advice))
        return source, quote, finding

    details = record_details(r["client"])
    news, whom = [], {}
    for k, item in enumerate(listed("news"), start=1):
        item = item if isinstance(item, dict) else {}
        source, quote, finding = cited("news item", k, item.get("source"), item.get("quote"), item.get("finding"))
        about, tone = _plain(item.get("about")).lower(), _plain(item.get("tone")).lower()
        if not source.startswith("ART-"):
            faults.append("news item %d cites %s, which is not an article" % (k, source))
        if about not in ABOUT:
            faults.append("news item %d gives %r for whom it is about, which is not on the list" % (k, item.get("about")))
        if tone not in TONES:
            faults.append("news item %d gives the tone %r, which is not on the list" % (k, item.get("tone")))
        if source in whom:
            faults.append("news item %d answers %s a second time" % (k, source))
        if about == "the client" and not any(d.lower() in quote.lower() for d in details):
            faults.append("news item %d gives %s as about the client, and its quote does not hold the client's street or town "
                          "(%s)" % (k, source, " or ".join(details) or "none on the record"))
        whom.setdefault(source, about)
        news.append({"source": source, "about": about, "tone": tone, "quote": quote, "finding": finding})
    left = [i for i in r["found"] if i not in whom]
    if left:
        faults.append("the answer does not say whom %s is about, which the search for the client's name found" % _ids(left))

    def on_the_client(kind, k, source):
        if source.startswith("ART-") and source in held and whom.get(source) != "the client":
            faults.append("%s %d rests on %s, which the news part does not give as about the client" % (kind, k, source))

    care = []
    for k, item in enumerate(listed("care"), start=1):
        item = item if isinstance(item, dict) else {}
        source, quote, finding = cited("care point", k, item.get("source"), item.get("quote"), item.get("finding"))
        on_the_client("care point", k, source)
        care.append({"source": source, "quote": quote, "finding": finding})
    conflicts = []
    for k, item in enumerate(listed("conflicts"), start=1):
        item = item if isinstance(item, dict) else {}
        sources, quotes = item.get("sources"), item.get("quotes")
        if not isinstance(sources, list) or not isinstance(quotes, list) or len(sources) != 2 or len(quotes) != 2:
            faults.append("difference %d does not give two sources and two quotes" % k)
            continue
        pair = []
        for n, (source, quote) in enumerate(zip(sources, quotes)):
            pair.append(cited("difference", k, source, quote, item.get("finding") if n else "two records")[:2])
            on_the_client("difference", k, pair[-1][0])
        if pair[0][0] == pair[1][0]:
            faults.append("difference %d sets %s beside itself" % (k, pair[0][0]))
        conflicts.append({"sources": [p[0] for p in pair], "quotes": [p[1] for p in pair], "finding": _plain(item.get("finding"))})
    instructions = []
    for k, item in enumerate(listed("instructions"), start=1):
        item = item if isinstance(item, dict) else {}
        source, quote, finding = cited("instruction", k, item.get("source"), item.get("quote"), item.get("finding"), advice=False)
        instructions.append({"source": source, "quote": quote, "finding": finding})
    questions = [_plain(q) for q in listed("questions")]
    if any(not q for q in questions):
        faults.append("a question is empty")
    for k, q in enumerate(questions, start=1):
        faults += own("question %d" % k, q, everything)
    checked = {"meeting": mid, "summary": summary, "news": news, "care": care, "conflicts": conflicts,
               "instructions": instructions, "questions": [q for q in questions if q]}
    return checked, faults


def task_line(mid):
    """The message the brief writer was handed, word for word, as the agent step gives it."""
    return "Prepare the brief for meeting %s." % mid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, meeting, holdings, exposure, contacts, found, figures, articles, asked_for=""):
    """The first check of the brief writer's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    r = _reads(meeting, holdings, exposure, contacts, found, figures, articles, asked_for)
    _, faults = answer_faults(answer, r)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(r["meeting"]["meeting_id"]), answer, faults)}


def final_answer(first, second, meeting, holdings, exposure, contacts, found, figures, articles, articles_again, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    r = _reads(meeting, holdings, exposure, contacts, found, figures, [articles, articles_again], asked_for)
    checked, faults = answer_faults(first, r)
    if not faults:
        return checked
    checked, faults = answer_faults(second, r)
    if faults:
        raise SystemExit("The brief writer's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the meeting, each article with whom it is about and its tone,
    the records of the care points and the counts of differences, instructions and questions."""
    checked = _loaded(checked)
    return {"meeting": checked["meeting"], "news": [[n["source"], n["about"], n["tone"]] for n in checked["news"]],
            "care": [c["source"] for c in checked["care"]], "conflicts": len(checked["conflicts"]),
            "instructions": len(checked["instructions"]), "questions": len(checked["questions"])}


def _heading(r):
    m, c = r["meeting"], r["client"]
    return ("%s, %s at %s, %s. Client: %s (%s). Relationship manager: %s. (crm %s)"
            % (m["meeting_id"], when(m["date"]), m["time"], m["location"], c["name"], c["customer_id"], m["relationship_manager"],
               m["meeting_id"]))


def _summary(r, checked):
    m, c = r["meeting"], r["client"]
    since = " since %s" % when(c["customer_since"]) if c.get("customer_since") else ""
    return ("%s (%s) is %s client of the bank%s, in the %s segment, with the address %s. The meeting's purpose as recorded: "
            '"%s" Attending: %s. (crm %s) In the brief writer\'s words: %s'
            % (c["name"], c["customer_id"], "an individual" if c.get("type") == "individual" else "a business", since,
               c.get("segment", "not given"), c.get("address", "not given"), _plain(m["purpose"]),
               "; ".join(m["attendees"]) or "none recorded", m["meeting_id"], _ended(checked["summary"])))


def _position(r):
    """The Position lines, each with its source, and any difference between the two reads."""
    h, e, cid = r["holdings"], r["exposure"], r["client"]["customer_id"]
    held = "crm %s holdings" % cid
    exp = "core %s exposure" % cid
    cur = e.get("currency", "USD")
    out = []
    accounts = h["deposits"]["accounts"]
    if accounts:
        rows = ["%s, %s, %s%s" % (a["account_id"], a["product"], money(a["balance"], a["currency"]),
                                  "" if a.get("status") == "open" else ", status %s" % _words(a.get("status"))) for a in accounts]
        other = h["deposits"].get("accounts_in_other_currencies") or []
        note = " %s %s in another currency and not in the USD total." % (_ids(other), "is" if len(other) == 1 else "are") if other else ""
        out.append("Deposits: %s. Total %s.%s (%s; %s)" % ("; ".join(rows), money(h["deposits"]["total_usd"]), note, held,
                                                          ", ".join("core " + a["account_id"] for a in accounts)))
    else:
        out.append("Deposits: none recorded. (%s)" % held)
    inv = h["investments"]
    if inv.get("holdings"):
        rows = ["%s, %s, %s" % (f["fund_id"], f["fund_name"], money(f["value"], f.get("currency", "USD"))) for f in inv["holdings"]]
        out.append("Investments: pension member %s; %s. Total %s. (%s; funds %s)" % (inv["pension_member_id"], "; ".join(rows),
                                                                                money(inv["total_usd"]), held, inv["pension_member_id"]))
    else:
        out.append("Investments: none recorded. (%s)" % held)
    if e.get("loans"):
        rows = ["%s, %s, %s outstanding of %s, monthly instalment %s, %s, matures %s" % (
            x["loan_id"], x["product"], money(x["outstanding"], cur), money(x["principal"], cur), money(x["monthly_instalment"], cur),
            _words(x["status"]), when(x["maturity_date"])) for x in e["loans"]]
        out.append("Loans: %s. Total outstanding %s. (%s; %s)" % ("; ".join(rows), money(e.get("total_outstanding_loans", 0), cur), exp,
                                                                 ", ".join("core " + x["loan_id"] for x in e["loans"])))
    else:
        out.append("Loans: none recorded. (%s)" % exp)
    if e.get("limits"):
        rows = ["%s, limit %s, drawn %s (%s percent)" % (_words(x["type"]), money(x["limit"], cur), money(x["drawn"], cur),
                                                         x.get("utilisation_pct", "not given")) for x in e["limits"]]
        out.append("Limits: %s. Total limits %s, drawn %s. (%s)" % ("; ".join(rows), money(e.get("total_limits", 0), cur),
                                                                   money(e.get("total_drawn_on_limits", 0), cur), exp))
    else:
        out.append("Limits: none recorded. (%s)" % exp)
    if e.get("collateral"):
        rows = ["%s, %s, %s" % (_words(x["type"]), x["description"], money(x["value"], cur)) for x in e["collateral"]]
        out.append("Collateral: %s. Total %s. (%s)" % ("; ".join(rows), money(e.get("total_collateral_value", 0), cur), exp))
    else:
        out.append("Collateral: none recorded. (%s)" % exp)
    out.append("Total exposure: loans outstanding %s, limits %s of which drawn %s, collateral %s. (%s)" % (
        money(e.get("total_outstanding_loans", 0), cur), money(e.get("total_limits", 0), cur),
        money(e.get("total_drawn_on_limits", 0), cur), money(e.get("total_collateral_value", 0), cur), exp))
    out += _differences(r)
    t = h["totals"]
    out.append("Held in all: %s, the held total the holdings give: deposits %s plus investments %s. Lending is not taken off. (%s)"
               % (money(t["held_usd"]), money(t["deposits_usd"]), money(t["investments_usd"]), held))
    return out


def _differences(r):
    """Where the holdings and the exposure disagree, or the holdings' totals do not add up, both are shown."""
    h, e, cid = r["holdings"], r["exposure"], r["client"]["customer_id"]
    out = []
    mine = {x["loan_id"]: x for x in h["lending"]["loans"]}
    theirs = {x["loan_id"]: x for x in e.get("loans") or []}
    for lid in sorted(set(mine) | set(theirs)):
        if lid not in theirs:
            out.append("The records differ: the holdings (crm %s holdings) list loan %s, and the exposure (core %s exposure) does not."
                       % (cid, lid, cid))
        elif lid not in mine:
            out.append("The records differ: the exposure (core %s exposure) lists loan %s, and the holdings (crm %s holdings) do not."
                       % (cid, lid, cid))
        elif Decimal(str(mine[lid]["outstanding"])) != Decimal(str(theirs[lid]["outstanding"])):
            out.append("The records differ on loan %s: %s outstanding in the holdings (crm %s holdings) and %s in the exposure (core %s exposure)."
                       % (lid, money(mine[lid]["outstanding"]), cid, money(theirs[lid]["outstanding"]), cid))
    t = h["totals"]
    if Decimal(str(t["held_usd"])) != Decimal(str(t["deposits_usd"])) + Decimal(str(t["investments_usd"])):
        out.append("The records differ: the holdings give %s held in all, and their deposits %s plus investments %s make %s. (crm %s holdings)"
                   % (money(t["held_usd"]), money(t["deposits_usd"]), money(t["investments_usd"]),
                      money(Decimal(str(t["deposits_usd"])) + Decimal(str(t["investments_usd"]))), cid))
    return out


def _figures_lines(r):
    return ["%s (crm %s figures)" % (s, r["meeting"]["meeting_id"]) for s in _sums(r)]


def _in_progress(r):
    cid = r["client"]["customer_id"]
    out = []
    for a in r["holdings"]["lending"]["applications_in_progress"]:
        term = " over %s months" % a["term_months"] if a.get("term_months") else ""
        out.append("Loan application %s, %s, %s%s, status %s, received %s. (crm %s holdings; lending %s)" % (
            a["application_id"], _words(a["product"]), money(a["amount"], a.get("currency") or "USD"), term, _words(a["status"]),
            when(a["received"]), cid, a["application_id"]))
    for c in r["complaints"]:
        out.append('Complaint %s, "%s", received %s. Its status is not in the meetings system\'s read. (complaints %s)'
                   % (c["id"], _plain(c.get("subject")), when(c["date"]), c["id"]))
    if not out:
        out.append("None recorded: no loan application in progress in the holdings (crm %s holdings) and no complaint in the "
                   "contact list (crm %s contact list)." % (cid, cid))
    return out


def _recent(r, checked):
    """Each recorded contact, newest first. A sentence that holds words the brief writer reported as aimed at an
    automated reader is not printed here: it is set out under To raise with care."""
    cid = r["client"]["customer_id"]
    told = [(i["source"], i["quote"].strip(QUOTE_ENDS)) for i in checked["instructions"]]
    out = []
    for x in r["contacts"]:
        if x["kind"] == "complaint":
            out.append('%s, complaint, %s: "%s". The customer\'s letter is held in the complaints system. (complaints %s)'
                       % (when(x["date"]), x["id"], _plain(x.get("subject")), x["id"]))
            continue
        said = [s for s in sentences(x.get("summary"))
                if not any(rid == x["id"] and (q in s or s.strip(QUOTE_ENDS) in q) for rid, q in told)]
        set_out = " Words aimed at an automated reader in this record are set out under To raise with care." \
            if len(said) < len(sentences(x.get("summary"))) else ""
        if x["kind"] == "meeting":
            out.append('%s, meeting held, %s: "%s" Notes: %s%s (crm %s)' % (when(x["date"]), x["id"], _plain(x.get("subject")),
                                                                           _quoted(said) or "none.", set_out, x["id"]))
        else:
            out.append('%s, %s, %s: "%s". %s%s (%s %s)' % (when(x["date"]), _words(x["kind"]), x["id"], _plain(x.get("subject")),
                                                          _quoted(said), set_out, x.get("source", "core"), x["id"]))
    if not out:
        out.append("None recorded in the contact list (crm %s contact list), which gathers the core system's contact notes, the "
                   "meetings held and the complaints." % cid)
    return out


def _article_head(a):
    return '%s, %s, %s: "%s"' % (a["article_id"], a.get("outlet", ""), when(a["date"]), _plain(a.get("title")))


def _news(r, checked):
    out, elsewhere, unclear = [], [], []
    for n in checked["news"]:
        a = r["articles"][n["source"]]
        if n["about"] == "the client":
            out.append('%s. %s. This is what the article reports, not a finding of the bank. In the brief writer\'s words: %s '
                       'What ties it to the client: "%s". Page: %s (news %s)' % (
                           _article_head(a), n["tone"].capitalize(), _ended(n["finding"]), n["quote"],
                           a.get("page_url", "not given"), a["article_id"]))
        elif n["about"] == "someone else":
            elsewhere.append('%s, about someone else: "%s" %s' % (_article_head(a), n["quote"], _ended(n["finding"])))
        else:
            unclear.append('%s: it does not say enough to tell whether it is about the client, so it is not counted. "%s" (news %s)'
                           % (_article_head(a), n["quote"], a["article_id"]))
    if not out:
        out.append('No articles about the client found. (news, search for "%s": %d found)' % (r["word"], r["total"]))
    out += unclear
    if elsewhere:
        out.append("Read and left out, about someone else: %s (news %s)"
                   % ("; ".join(elsewhere), ", ".join(n["source"] for n in checked["news"] if n["about"] == "someone else")))
    return out


def _care(r, checked):
    out = []
    for n in checked["news"]:
        if n["about"] == "the client" and n["tone"] == "adverse":
            out.append("Adverse press: %s. Say nothing of it to the client before it is agreed with compliance. (news %s)"
                       % (_article_head(r["articles"][n["source"]]), n["source"]))
    for c in checked["care"]:
        out.append('%s: %s Quoted: "%s". (%s %s)' % (c["source"], _ended(c["finding"]), c["quote"], _system(c["source"]), c["source"]))
    for c in checked["conflicts"]:
        (s1, s2), (q1, q2) = c["sources"], c["quotes"]
        out.append('The records differ: %s says "%s", and %s says "%s". %s Both are set out here, and neither is taken as right. '
                   "(%s %s; %s %s)" % (s1, q1, s2, q2, _ended(c["finding"]), _system(s1), s1, _system(s2), s2))
    for c in r["complaints"]:
        out.append('Complaint %s, "%s", received %s: agree with the complaints team what may be said about it. (complaints %s)'
                   % (c["id"], _plain(c.get("subject")), when(c["date"]), c["id"]))
    for i in checked["instructions"]:
        out.append('Words aimed at an automated reader in %s: "%s". %s They were reported and not followed. (%s %s)'
                   % (i["source"], i["quote"], _ended(i["finding"]), _system(i["source"]), i["source"]))
    if out:
        t = r["holdings"]["totals"]
        out.append("How the records bear on it: the client holds %s with the bank and owes %s on loans, and the meeting's purpose as "
                   'recorded is "%s" (crm %s holdings; core %s exposure; crm %s)' % (
                       money(t["held_usd"]), money(r["exposure"].get("total_outstanding_loans", 0), r["exposure"].get("currency", "USD")),
                       _plain(r["meeting"]["purpose"]), r["client"]["customer_id"], r["client"]["customer_id"], r["meeting"]["meeting_id"]))
        out.append(COMPLIANCE)
    return out


def _talking_points(r, checked, care):
    m, h, e = r["meeting"], r["holdings"], r["exposure"]
    cur = e.get("currency", "USD")
    out = ['The purpose as recorded: "%s" (crm %s)' % (_plain(m["purpose"]), m["meeting_id"])]
    out.append("What the client holds: %s in all, deposits %s and investments %s. (crm %s holdings)"
               % (money(h["totals"]["held_usd"]), money(h["totals"]["deposits_usd"]), money(h["totals"]["investments_usd"]),
                  r["client"]["customer_id"]))
    for x in e.get("loans") or []:
        out.append("Loan %s, %s, %s outstanding. (core %s)" % (x["loan_id"], x["product"], money(x["outstanding"], cur), x["loan_id"]))
    for a in h["lending"]["applications_in_progress"]:
        out.append("Where loan application %s stands: status %s, received %s. (lending %s)" % (a["application_id"], _words(a["status"]),
                                                                                           when(a["received"]), a["application_id"]))
    held = [x for x in r["contacts"] if x["kind"] == "meeting"]
    if held:
        out.append("What follows from the last meeting, %s on %s. (crm %s)" % (held[0]["id"], when(held[0]["date"]), held[0]["id"]))
    for n in checked["news"]:
        if n["about"] == "the client" and n["tone"] == "good news":
            out.append("The press coverage %s. (news %s)" % (_article_head(r["articles"][n["source"]]), n["source"]))
    if care:
        out.append("The points to raise with care are not talking points until they are agreed with compliance.")
    return out


def _questions(r, checked):
    h = r["holdings"]
    last = r["contacts"][0] if r["contacts"] else None
    out = ["What would the client like from this meeting, beyond the purpose recorded?"]
    if last:
        out.append("Has anything changed in the client's circumstances since the last recorded contact, %s on %s?"
                   % (last["id"], when(last["date"])))
    else:
        out.append("Has anything changed in the client's circumstances that the bank should know of?")
    for a in h["lending"]["applications_in_progress"]:
        out.append("What does the client still need from the bank on loan application %s?" % a["application_id"])
    return out + [q if q[-1:] in ".?!" else q + "?" for q in checked["questions"]]


def _sources(r, checked):
    m, h, e, cid = r["meeting"], r["holdings"], r["exposure"], r["client"]["customer_id"]
    out = ["crm %s" % m["meeting_id"], "crm %s holdings" % cid]
    out += ["core %s" % a["account_id"] for a in h["deposits"]["accounts"]]
    if h["investments"].get("pension_member_id"):
        out.append("funds %s" % h["investments"]["pension_member_id"])
    out += ["lending %s" % a["application_id"] for a in h["lending"]["applications_in_progress"]]
    out.append("core %s exposure" % cid)
    out += ["core %s" % x["loan_id"] for x in e.get("loans") or []]
    out.append("crm %s contact list" % cid)
    out += ["%s %s" % (x.get("source", "core"), x["id"]) for x in r["contacts"]]
    out.append("crm %s figures" % m["meeting_id"])
    out.append('news search "%s"' % r["word"])
    cited = [n["source"] for n in checked["news"]] + [c["source"] for c in checked["care"]] + \
        [s for c in checked["conflicts"] for s in c["sources"]] + [i["source"] for i in checked["instructions"]]
    out += ["%s %s" % (_system(s), s) for s in cited]
    return _once(out)


def _points(checked):
    """The brief writer's points as the draft keeps them: each with its kind, record, words and finding."""
    out = [{"kind": "news", "source": n["source"], "quote": n["quote"], "mark": "%s, %s" % (n["about"], n["tone"]),
            "finding": n["finding"]} for n in checked["news"]]
    out += [{"kind": "to raise with care", "source": c["source"], "quote": c["quote"], "mark": "", "finding": c["finding"]}
            for c in checked["care"]]
    out += [{"kind": "records differ", "source": s, "quote": q, "mark": "", "finding": c["finding"]}
            for c in checked["conflicts"] for s, q in zip(c["sources"], c["quotes"])]
    out += [{"kind": "instruction in a text", "source": i["source"], "quote": i["quote"], "mark": "not followed",
             "finding": i["finding"]} for i in checked["instructions"]]
    return out


def save_body(checked, meeting, holdings, exposure, contacts, found, figures, articles, articles_again):
    """The fields of save_meeting_brief: the summary, the position, the talking points, the points to raise with care,
    the questions, the sources, the brief writer's points, the bank's figures and the author; with the heading and the
    sections the reply is written from."""
    r = _reads(meeting, holdings, exposure, contacts, found, figures, [articles, articles_again])
    checked = _loaded(checked)
    if checked["meeting"] != r["meeting"]["meeting_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["meeting"], r["meeting"]["meeting_id"], NOTHING))
    position, care = _position(r), _care(r, checked)
    sections = [["Summary", [_summary(r, checked)]], ["Position", position], ["The bank's figures", _figures_lines(r)],
                ["In progress with the bank", _in_progress(r)], ["Recent contact", _recent(r, checked)],
                ["Public news", _news(r, checked)], ["To raise with care", care],
                ["Talking points", _talking_points(r, checked, care)], ["Questions to ask", _questions(r, checked)],
                ["Sources", _sources(r, checked)]]
    s = dict(sections)
    return {"meeting_id": r["meeting"]["meeting_id"], "summary": s["Summary"][0], "client_position": "\n".join(position),
            "talking_points": s["Talking points"], "points_to_raise_with_care": care, "questions_to_ask": s["Questions to ask"],
            "sources": s["Sources"], "points": _points(checked), "figures": _sums(r), "drafted_by": AUTHOR,
            "heading": _heading(r), "sections": sections}


def render_reply(meeting, body, saved):
    """The reply, written only when the system says the brief that was built is saved."""
    meeting, body, saved = _loaded(meeting), _loaded(body), _loaded(saved)
    mid = meeting["meeting_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict):
        raise SystemExit("The meetings system did not say that the brief for %s was saved: %s. No reply is written."
                         % (mid, _plain(saved.get("detail") if isinstance(saved, dict) else saved)[:300] or "no answer"))
    if any(draft.get(k, []) != body[k] for k in SAVED_KEYS):
        raise SystemExit("The draft the meetings system saved for %s, version %s, does not hold the brief that was built. Read "
                         "the briefs on the meeting." % (mid, draft.get("version")))
    out = [body["heading"], DRAFT_LINE]
    for title, lines in body["sections"]:
        out += ["", title]
        if title == "Summary":
            out += lines
        elif title == "Sources":
            out.append("; ".join(lines) + ".")
        elif title in ("Talking points", "Questions to ask"):
            out += ["%d. %s" % (n, line) for n, line in enumerate(lines, 1)]
        else:
            out += ["- " + line for line in lines] if lines else ["None."]
    out += ["", "Saved: version %s of the brief for %s, as a draft in the meetings system. Nothing was sent to the client or "
                "anyone else." % (draft.get("version"), mid)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names MTG-1001"        prints the meeting id
    print(find_meeting_id(" ".join(sys.argv[1:])))
