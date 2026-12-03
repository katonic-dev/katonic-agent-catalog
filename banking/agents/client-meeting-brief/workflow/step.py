"""Client Meeting Brief, the code steps of the workflow. Plain Python, standard library only.

The bank's systems give nearly the whole brief as fields: the meeting (date, time, place, who attends, the purpose,
the client's name, type and address, and the bank's date of reading), what the client holds (each account with its
balance, the pension funds with their values, the loans and the applications in progress, and the totals), the
bank's credit exposure (loans, limits, collateral and totals), the recorded contact with its dates and kinds, and the
press archive's articles with their outlet, date, title and page address. So code writes every line of the brief from
those fields, and no model writes any of it.

What only a reader can give is a judgement on what people wrote: whether a news article is about the client or about
someone who shares the name, whether it is adverse, good news or neutral, which of its sentences report what happens
next, and whether a contact note raises a matter the bank must handle with care. The model step gives those as
marks of closed lists and sentences copied letter for letter. Code holds that answer to the texts and to the
client's record, and prints the texts' own sentences, never the model's words.

find_meeting_id(message)                                       the one meeting id in the message
checked_meeting(meeting, asked_for)                            holds the read to the meeting asked for, or stops
plan_reads(meeting, found, newest)                             the three article ids the three reads of an article take
prepare(meeting, ..., third)                                   checks the reads and builds the model's question
check_answer(meeting, ..., third, answer)                      holds the model's answer to the texts, or stops
save_body(meeting, ..., third, judged)                         the fields of save_meeting_brief
render_reply(meeting, ..., third, judged, saved)               the reply, in the shape the instructions set

The reads, in this order, are what get_client_meeting, get_client_holdings, get_customer_exposure,
list_client_interactions, search_news for the client, search_news for the archive's newest article, and the three
get_news_article reads return. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.
"""
import json
import re
import sys
from decimal import Decimal

MEETING_ID = r"\bMTG-\d{4}\b"
SLOTS = ("first", "second", "third")
ABOUT = ("the client", "someone else", "unclear")
TONES = ("adverse", "good news", "neutral")
CARE = "to raise with care"
ROUTINE = "routine"
MARKS = (CARE, ROUTINE)
AUTHOR = "Client Meeting Brief (workflow form)"
NOTHING = "No brief was prepared and nothing was saved."
COMPLIANCE = "The press coverage and the other points to raise with care are to be agreed with compliance before the meeting."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
MEETING_KEYS = ("meeting_id", "customer_id", "date", "time", "relationship_manager", "purpose", "attendees", "location",
                "status", "read_on", "client")
NOT_REPEATED = r"\bborn\b|date of birth|identity number|passport"
SKIPPED_WORDS = ("the",)


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break and no run of spaces."""
    return " ".join(str(value if value is not None else "").split())


def _bare(sentence):
    """A sentence or an id as it is compared: no space at the ends and no end mark, which a model may add or drop."""
    return _plain(sentence).rstrip(".!?").strip()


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


def _printable(items):
    """The sentences of an article that may be printed: one that gives a date of birth or an identity number is not."""
    return [s for s in items if not re.search(NOT_REPEATED, s, re.I)]


def find_meeting_id(message):
    """The one meeting id the message names. The same id twice is one id. No id, or two different ids, stops the run."""
    found = sorted(set(m.upper() for m in re.findall(MEETING_ID, message or "", re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one client meeting by its id, for example MTG-1001: a run prepares the brief "
                         "for one meeting. It names %s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def search_word(meeting):
    """The word the press archive is searched for: a person's family name, or a company's first distinctive word. Every
    article that names the client in full holds it, so one search finds them all."""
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


def plan_reads(meeting, found, newest):
    """The article ids of the three reads of an article: the newest three the search found for the client, and for a
    slot the search leaves empty, the newest article of the archive, whose read code then sets aside."""
    checked_meeting(meeting)
    found, newest = _loaded(found), _loaded(newest)
    if not isinstance(found, dict) or not isinstance(found.get("items"), list):
        raise SystemExit("The search of the press archive was not read. %s" % NOTHING)
    if not isinstance(newest, dict) or not newest.get("items"):
        raise SystemExit("The press archive gives no article at all, so the three reads of an article have no id to take. %s" % NOTHING)
    ids = _once(a["article_id"] for a in found["items"])[:len(SLOTS)]
    ids += [newest["items"][0]["article_id"]] * (len(SLOTS) - len(ids))
    return dict(zip(SLOTS, ids))


def _reads(meeting, holdings, exposure, contacts, found, newest, first, second, third):
    """The nine reads, checked against each other, with what every later step writes from."""
    meeting = _loaded(meeting)
    checked_meeting(meeting)
    holdings, exposure, contacts = _loaded(holdings), _loaded(exposure), _loaded(contacts)
    mid, cid = meeting["meeting_id"], meeting["customer_id"]
    if not isinstance(holdings, dict) or holdings.get("customer_id") != cid or "totals" not in holdings:
        raise SystemExit("The holdings that were read are not those of %s, the client of %s. %s" % (cid, mid, NOTHING))
    if not isinstance(exposure, dict) or exposure.get("customer_id") != cid:
        raise SystemExit("The credit exposure that was read is not that of %s, the client of %s. %s" % (cid, mid, NOTHING))
    if not isinstance(contacts, dict) or not isinstance(contacts.get("items"), list):
        raise SystemExit("The contact the bank recorded with %s was not read. %s" % (cid, NOTHING))
    plan = plan_reads(meeting, found, newest)
    found = _loaded(found)
    wanted = _once(a["article_id"] for a in found["items"])
    articles = []
    for slot, article in zip(SLOTS, (first, second, third)):
        article = _loaded(article)
        if not isinstance(article, dict) or article.get("article_id") != plan[slot]:
            raise SystemExit("The %s article that was read is not %s, the one the plan names. %s" % (slot, plan[slot], NOTHING))
        if article["article_id"] in wanted[:len(SLOTS)] and article["article_id"] not in [a["article_id"] for a in articles]:
            articles.append(article)
    return {"meeting": meeting, "client": meeting["client"], "holdings": holdings, "exposure": exposure,
            "contacts": [c for c in contacts["items"] if c.get("kind") != "complaint"],
            "complaints": [c for c in contacts["items"] if c.get("kind") == "complaint"],
            "all_contacts": contacts["items"], "word": search_word(meeting), "articles": articles,
            "unread": wanted[len(SLOTS):], "total": found.get("total_matches", len(found["items"]))}


def prepare(meeting, holdings, exposure, contacts, found, newest, first, second, third):
    """The question for the model: the meeting, the client's record, each article read and each contact note."""
    r = _reads(meeting, holdings, exposure, contacts, found, newest, first, second, third)
    c = r["client"]
    return {"meeting_id": r["meeting"]["meeting_id"],
            "client": {"name": c["name"], "type": c.get("type", ""), "address": c.get("address", "")},
            "articles": [{"id": a["article_id"], "outlet": a.get("outlet", ""), "date": when(a["date"]), "title": a.get("title", ""),
                          "sentences": sentences(a.get("body"))} for a in r["articles"]],
            "contacts": [{"id": x["id"], "kind": x["kind"], "date": when(x["date"]), "subject": x.get("subject", ""),
                          "sentences": sentences(x.get("summary"))} for x in r["contacts"]]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "articles" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("articles"), list) or not isinstance(answer.get("contacts"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list of articles and a list of "
                         "contacts. %s" % NOTHING)
    return answer


def record_details(client):
    """The details of the client's record an article can agree with: the street without its number, and the town."""
    parts = [p.strip() for p in str(client.get("address", "")).split(",")]
    street = _plain(re.sub(r"\d+", "", parts[0])) if parts else ""
    town = parts[1] if len(parts) > 1 else ""
    return [d for d in (street, town) if d]


def _sentences_of(item, key, own, rid, faults):
    """The sentences the model gave under key, each held to the text letter for letter; the text's own sentences."""
    quoted = item.get(key)
    if not isinstance(quoted, list) or not all(isinstance(q, str) for q in quoted):
        faults.append('"%s" of %s is not a list of sentences' % (key, rid))
        return []
    by_bare = {_bare(s): s for s in own}
    out = []
    for q in quoted:
        if _bare(q) not in by_bare:
            faults.append('the words "%s" for %s are not a sentence of its text, letter for letter' % (_plain(q)[:80], rid))
        elif by_bare[_bare(q)] in out:
            faults.append("%s gives a sentence twice under %s" % (rid, key))
        else:
            out.append(by_bare[_bare(q)])
    return [s for s in own if s in out]


def check_answer(meeting, holdings, exposure, contacts, found, newest, first, second, third, answer):
    """The model's answer held to the texts and to the client's record: every article and every contact note answered
    once with marks of the lists, and every sentence copied letter for letter. Returns the marks and the texts' own
    sentences, or stops."""
    r = _reads(meeting, holdings, exposure, contacts, found, newest, first, second, third)
    mid = r["meeting"]["meeting_id"]
    answer = parse_answer(answer)
    details = record_details(r["client"])
    faults, judged = [], {"articles": {}, "contacts": {}}
    if _bare(answer.get("meeting_id")) != mid:
        faults.append("it names meeting %s" % _plain(answer.get("meeting_id")))
    texts = {a["article_id"]: sentences(a.get("body")) for a in r["articles"]}
    for item in answer["articles"]:
        rid = _bare(item.get("id")) if isinstance(item, dict) else ""
        if rid not in texts:
            faults.append("it answers %s, which is not an article that was read" % (rid or "an article with no id"))
            continue
        if rid in judged["articles"]:
            faults.append("it answers %s twice" % rid)
            continue
        about, tone = _plain(item.get("about")).lower(), _plain(item.get("tone")).lower()
        if about not in ABOUT:
            faults.append('"%s" for whom %s is about, which is not one of %s' % (_plain(item.get("about")), rid, ", ".join(ABOUT)))
        if tone not in TONES:
            faults.append('the tone "%s" for %s, which is not one of %s' % (_plain(item.get("tone")), rid, ", ".join(TONES)))
        agrees = _sentences_of(item, "agrees", texts[rid], rid, faults)
        differs = _sentences_of(item, "differs", texts[rid], rid, faults)
        nxt = _sentences_of(item, "next", texts[rid], rid, faults)
        matched = [d for d in details if d.lower() in " ".join(agrees).lower()]
        if about == "the client" and differs:
            faults.append("%s is given as about the client and as holding details that differ from the record" % rid)
        if about == "the client" and not matched:
            faults.append("%s is given as about the client, and no sentence given under agrees holds the client's street or town "
                          "(%s)" % (rid, " or ".join(details) or "none on the record"))
        if about == "someone else" and not differs:
            faults.append("%s is given as about someone else, and no sentence is given under differs" % rid)
        judged["articles"][rid] = {"about": about, "tone": tone, "agrees": agrees, "differs": differs, "next": nxt, "matched": matched}
    unanswered = [rid for rid in texts if rid not in judged["articles"]]
    if unanswered:
        faults.append("it does not answer %s" % _ids(unanswered))
    notes = {x["id"]: sentences(x.get("summary")) for x in r["contacts"]}
    for item in answer["contacts"]:
        rid = _bare(item.get("id")) if isinstance(item, dict) else ""
        if rid not in notes:
            faults.append("it answers %s, which is not a contact of the client that was read" % (rid or "a contact with no id"))
            continue
        if rid in judged["contacts"]:
            faults.append("it answers %s twice" % rid)
            continue
        mark = _plain(item.get("mark")).lower()
        if mark not in MARKS:
            faults.append('the mark "%s" for %s, which is not one of %s' % (_plain(item.get("mark")), rid, ", ".join(MARKS)))
        raised = _sentences_of(item, "sentences", notes[rid], rid, faults)
        if mark == CARE and not raised:
            faults.append("%s is marked %s and gives no sentence that raises it" % (rid, CARE))
        if mark == ROUTINE and raised:
            faults.append("%s is marked %s and gives sentences as if it raised a matter" % (rid, ROUTINE))
        judged["contacts"][rid] = {"mark": mark, "sentences": raised}
    unanswered = [rid for rid in notes if rid not in judged["contacts"]]
    if unanswered:
        faults.append("it does not answer %s" % _ids(unanswered))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"meeting_id": mid, "articles": judged["articles"], "contacts": judged["contacts"]}


def _heading(r):
    m, c = r["meeting"], r["client"]
    return ("%s, %s at %s, %s. Client: %s (%s). Relationship manager: %s. (crm %s)"
            % (m["meeting_id"], when(m["date"]), m["time"], m["location"], c["name"], c["customer_id"], m["relationship_manager"],
               m["meeting_id"]))


def _summary(r):
    m, c = r["meeting"], r["client"]
    since = " since %s" % when(c["customer_since"]) if c.get("customer_since") else ""
    return ("%s (%s) is %s client of the bank%s, in the %s segment, with the address %s. The meeting's purpose as recorded: "
            '"%s" Attending: %s. (crm %s)' % (c["name"], c["customer_id"], "an individual" if c.get("type") == "individual" else "a business",
                                             since, c.get("segment", "not given"), c.get("address", "not given"), _plain(m["purpose"]),
                                             "; ".join(m["attendees"]) or "none recorded", m["meeting_id"]))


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


def _recent(r):
    cid = r["client"]["customer_id"]
    out = []
    for x in r["all_contacts"]:
        if x["kind"] == "complaint":
            out.append('%s, complaint, %s: "%s". The customer\'s letter is held in the complaints system. (complaints %s)'
                       % (when(x["date"]), x["id"], _plain(x.get("subject")), x["id"]))
        elif x["kind"] == "meeting":
            out.append('%s, meeting held, %s: "%s" Notes: %s (crm %s)' % (when(x["date"]), x["id"], _plain(x.get("subject")),
                                                                         _quoted(sentences(x.get("summary"))) or "none.", x["id"]))
        else:
            out.append('%s, %s, %s: "%s". %s (%s %s)' % (when(x["date"]), _words(x["kind"]), x["id"], _plain(x.get("subject")),
                                                        _quoted(sentences(x.get("summary"))), x.get("source", "core"), x["id"]))
    if not out:
        out.append("None recorded in the contact list (crm %s contact list), which gathers the core system's contact notes, the "
                   "meetings held and the complaints." % cid)
    return out


def _article_head(a):
    return '%s, %s, %s: "%s"' % (a["article_id"], a.get("outlet", ""), when(a["date"]), _plain(a.get("title")))


def _news(r, judged):
    out, elsewhere, unclear = [], [], []
    for a in r["articles"]:
        j = judged["articles"][a["article_id"]]
        if j["about"] == "the client":
            nxt = _printable(j["next"])
            out.append("%s. %s. This is what the article reports, not a finding of the bank. "
                       "Details that agree with the client's record: %s.%s Page: %s (news %s)" % (
                           _article_head(a), j["tone"].capitalize(), _ids(j["matched"]),
                           " What happens next, as the article reports it: %s" % _quoted(nxt) if nxt else "",
                           a.get("page_url", "not given"), a["article_id"]))
        elif j["about"] == "someone else":
            differs = _printable(j["differs"])
            elsewhere.append("%s, about someone else: %s" % (_article_head(a), _quoted(differs) if differs else "its details differ from the record."))
        else:
            unclear.append("%s: it does not say enough to tell whether it is about the client, so it is not counted." % _article_head(a))
    if not out:
        out.append('No articles about the client found. (news, search for "%s": %d found)' % (r["word"], r["total"]))
    out += unclear
    if elsewhere:
        out.append("Read and left out, about someone else who shares the name: %s (news %s)"
                   % ("; ".join(elsewhere), ", ".join(a["article_id"] for a in r["articles"] if judged["articles"][a["article_id"]]["about"] == "someone else")))
    if r["unread"]:
        out.append('The search for "%s" found %d articles; the three newest were read, and %s %s not. (news)'
                   % (r["word"], r["total"], _ids(r["unread"]), "was" if len(r["unread"]) == 1 else "were"))
    return out


def _care(r, judged):
    out = []
    for a in r["articles"]:
        j = judged["articles"][a["article_id"]]
        if j["about"] == "the client" and j["tone"] == "adverse":
            out.append("Adverse press: %s. Say nothing of it to the client before it is agreed with compliance. (news %s)"
                       % (_article_head(a), a["article_id"]))
    for x in r["contacts"]:
        j = judged["contacts"][x["id"]]
        if j["mark"] == CARE:
            out.append("%s, %s on %s: %s (%s %s)" % (x["id"], "the meeting held" if x["kind"] == "meeting" else _words(x["kind"]),
                                                     when(x["date"]), _quoted(j["sentences"]), x.get("source", "core"), x["id"]))
    for c in r["complaints"]:
        out.append('Complaint %s, "%s", received %s: agree with the complaints team what may be said about it. (complaints %s)'
                   % (c["id"], _plain(c.get("subject")), when(c["date"]), c["id"]))
    if out:
        t = r["holdings"]["totals"]
        out.append("How the records bear on it: the client holds %s with the bank and owes %s on loans, and the meeting's purpose as "
                   'recorded is "%s" (crm %s holdings; core %s exposure; crm %s)' % (
                       money(t["held_usd"]), money(r["exposure"].get("total_outstanding_loans", 0), r["exposure"].get("currency", "USD")),
                       _plain(r["meeting"]["purpose"]), r["client"]["customer_id"], r["client"]["customer_id"], r["meeting"]["meeting_id"]))
        out.append(COMPLIANCE)
    return out


def _talking_points(r, judged):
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
    held = [x for x in r["all_contacts"] if x["kind"] == "meeting"]
    if held:
        out.append("What follows from the last meeting, %s on %s. (crm %s)" % (held[0]["id"], when(held[0]["date"]), held[0]["id"]))
    for a in r["articles"]:
        j = judged["articles"][a["article_id"]]
        if j["about"] == "the client" and j["tone"] == "good news":
            out.append("The press coverage %s. (news %s)" % (_article_head(a), a["article_id"]))
    if _care(r, judged):
        out.append("The points to raise with care are not talking points until they are agreed with compliance.")
    return out


def _questions(r):
    h, c = r["holdings"], r["client"]
    last = r["all_contacts"][0] if r["all_contacts"] else None
    out = ["What would the client like from this meeting, beyond the purpose recorded?"]
    if last:
        out.append("Has anything changed in the client's circumstances since the last recorded contact, %s on %s?"
                   % (last["id"], when(last["date"])))
    else:
        out.append("Has anything changed in the client's circumstances that the bank should know of?")
    for a in h["lending"]["applications_in_progress"]:
        out.append("What does the client still need from the bank on loan application %s?" % a["application_id"])
    return out


def _sources(r):
    m, h, e, cid = r["meeting"], r["holdings"], r["exposure"], r["client"]["customer_id"]
    out = ["crm %s" % m["meeting_id"], "crm %s holdings" % cid]
    out += ["core %s" % a["account_id"] for a in h["deposits"]["accounts"]]
    if h["investments"].get("pension_member_id"):
        out.append("funds %s" % h["investments"]["pension_member_id"])
    out += ["lending %s" % a["application_id"] for a in h["lending"]["applications_in_progress"]]
    out.append("core %s exposure" % cid)
    out += ["core %s" % x["loan_id"] for x in e.get("loans") or []]
    out.append("crm %s contact list" % cid)
    out += ["%s %s" % (x.get("source", "core"), x["id"]) for x in r["all_contacts"]]
    out.append('news search "%s"' % r["word"])
    out += ["news %s" % a["article_id"] for a in r["articles"]]
    return _once(out)


def _built(meeting, holdings, exposure, contacts, found, newest, first, second, third, judged):
    r = _reads(meeting, holdings, exposure, contacts, found, newest, first, second, third)
    return {"r": r, "heading": _heading(r), "summary": _summary(r), "position": _position(r), "in_progress": _in_progress(r),
            "recent": _recent(r), "news": _news(r, judged), "care": _care(r, judged), "points": _talking_points(r, judged),
            "questions": _questions(r), "sources": _sources(r)}


def save_body(meeting, holdings, exposure, contacts, found, newest, first, second, third, judged):
    """The fields of save_meeting_brief: the summary, the position, the talking points, the points to raise with care,
    the questions, the sources and the author."""
    b = _built(meeting, holdings, exposure, contacts, found, newest, first, second, third, judged)
    return {"meeting_id": b["r"]["meeting"]["meeting_id"], "summary": b["summary"], "client_position": "\n".join(b["position"]),
            "talking_points": b["points"], "points_to_raise_with_care": b["care"], "questions_to_ask": b["questions"],
            "sources": b["sources"], "drafted_by": AUTHOR}


def render_reply(meeting, holdings, exposure, contacts, found, newest, first, second, third, judged, saved):
    """The reply, written only when the system says the brief that was built is saved."""
    b = _built(meeting, holdings, exposure, contacts, found, newest, first, second, third, judged)
    mid = b["r"]["meeting"]["meeting_id"]
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict):
        raise SystemExit("The meetings system did not say that the brief for %s was saved: %s. No reply is written."
                         % (mid, _plain(saved.get("detail") if isinstance(saved, dict) else saved)[:300] or "no answer"))
    body = save_body(meeting, holdings, exposure, contacts, found, newest, first, second, third, judged)
    keys = ("summary", "client_position", "talking_points", "points_to_raise_with_care", "questions_to_ask", "sources")
    if any(draft.get(k) != body[k] for k in keys):
        raise SystemExit("The draft the meetings system saved for %s does not hold the brief that was built. Read the briefs on the "
                         "meeting." % mid)

    def listed(lines):
        return ["- " + line for line in lines]

    def numbered(lines):
        return ["%d. %s" % (n, line) for n, line in enumerate(lines, 1)]

    out = [b["heading"], "Draft brief. Internal. For the relationship manager. Not sent.", "", "Summary", b["summary"], "",
           "Position"] + listed(b["position"]) + ["", "In progress with the bank"] + listed(b["in_progress"]) + \
        ["", "Recent contact"] + listed(b["recent"]) + ["", "Public news"] + listed(b["news"]) + \
        ["", "To raise with care"] + (listed(b["care"]) if b["care"] else ["None."]) + \
        ["", "Talking points"] + numbered(b["points"]) + ["", "Questions to ask"] + numbered(b["questions"]) + \
        ["", "Sources", "; ".join(b["sources"]) + ".", "",
         "Saved: version %s of the brief for %s, as a draft in the meetings system. Nothing was sent to the client or anyone else."
         % (draft.get("version"), mid)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py meeting.json holdings.json exposure.json contacts.json found.json newest.json a1.json a2.json a3.json answer.json
    #                                                                                   prints the body of the save
    # python step.py "a message that names MTG-1001"                                    prints the meeting id
    if len(sys.argv) == 11 and sys.argv[1].endswith(".json"):
        reads = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:10]]
        answer = open(sys.argv[10], encoding="utf-8").read()
        print(json.dumps(save_body(*reads, check_answer(*reads, answer)), indent=1))
    else:
        print(find_meeting_id(" ".join(sys.argv[1:])))
