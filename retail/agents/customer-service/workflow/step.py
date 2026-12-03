"""Customer Service, the code steps of the workflow. Plain Python, standard library only.

The care system gives the ticket with the customer's own words, and the twelve help articles, each with its number,
title and whole text. It does not say which article answers a ticket: that is a reading of the customer's words, and
it is all the model does. The model names the words of the ticket that say what the customer asks and, for each
article that states the answer, the words of the article that state it. Code holds every quote to its text letter for
letter, and writes the reply from fixed sentences and the whole text of each article cited.

find_ticket_id(message)                   the one ticket id the message names, or a stop
prepare(ticket, articles, asked_for)      checks the reads and builds the question the model answers
check_answer(ticket, articles, answer)    holds the model's answer to what was read, or stops
save_body(ticket, articles, judged)       the arguments of save_ticket_reply
render_reply(ticket, articles, judged, saved)   the reply, in the shape the agent's instructions set

ticket is what get_customer_ticket returns, articles what search_help_articles returns with no question (all twelve),
answer the model step's reply and saved what save_ticket_reply returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

TICKET_ID = r"\bCT-\d{4}-\d{3}\b"
AUTHOR = "Customer Service (workflow form)"
NOTHING = "No reply was drafted and nothing was saved."
NOT_MINE = r"\b(send|sends|sent|sending|refund\w*|credit\w*|promis\w*|cancel\w*|replac\w*|compensat\w*|tell)\b"
CANNOT = ("Cannot send a reply, promise a refund or promise a customer anything. A member of the care team sends every "
          "reply and decides anything beyond what the help article states.")
ANSWERED = "answered"
NO_ARTICLE = "no article answers"
MARKS = (ANSWERED, NO_ARTICLE)
MOST_ARTICLES = 2
QUOTE_LIMIT = 300
TEXT_KEYS = ("text", "result", "output", "content", "response")
SIGN_OFF = "Rowanmere Market customer care"
NO_ANSWER = "No help article answers this question."
LAST_LINE = "Nothing was sent to the customer."
TICKET_KEYS = ("ticket_id", "received_on", "channel", "customer_name", "subject", "message", "status")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_ticket_id(message):
    """The one ticket id the message and the form name. A message that asks to send a reply or to promise anything
    stops with the set sentences, and so do no id and two different ids."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    found = sorted(set(re.findall(TICKET_ID, text)))
    if len(found) != 1:
        raise SystemExit("The message must name one ticket by its id, for example CT-2611-004. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(ticket, asked_for=""):
    """The read of the ticket as a Python value, or a stop: it must be the ticket asked for and hold every part the
    reply is written from."""
    ticket = _loaded(ticket)
    if not isinstance(ticket, dict) or not ticket.get("ticket_id"):
        raise SystemExit("The ticket was not read. %s" % NOTHING)
    if asked_for and ticket["ticket_id"] != asked_for:
        raise SystemExit("The message names %s and the ticket that was read is %s. %s" % (asked_for, ticket["ticket_id"], NOTHING))
    missing = [key for key in TICKET_KEYS if not ticket.get(key)]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so no reply can be written from it. %s"
                         % (ticket["ticket_id"], ", ".join(missing), NOTHING))
    return ticket


def checked_articles(articles):
    """The read of the help articles as a dict by article id, or a stop: every article has its id, title and text."""
    articles = _loaded(articles)
    items = articles.get("items") if isinstance(articles, dict) else None
    if not isinstance(items, list) or not items:
        raise SystemExit("The help articles were not read. %s" % NOTHING)
    out = {}
    for a in items:
        if not isinstance(a, dict) or not a.get("article_id") or not a.get("title") or not a.get("body"):
            raise SystemExit("A help article of the read has no id, title or text. %s" % NOTHING)
        if a["article_id"] in out:
            raise SystemExit("The help article %s is read twice. %s" % (a["article_id"], NOTHING))
        out[a["article_id"]] = a
    if articles.get("count") is not None and int(articles["count"]) != len(items):
        raise SystemExit("Only %d of %s help articles were read. %s" % (len(items), articles["count"], NOTHING))
    return out


def prepare(ticket, articles, asked_for=""):
    """Check the reads, then build what the model is given: the ticket's subject and the customer's own words, and every
    help article with its number, title and text. It is given nothing else: no name, no email and no order."""
    ticket, by_id = checked_read(ticket, asked_for), checked_articles(articles)
    return {"ticket_id": ticket["ticket_id"], "subject": ticket["subject"], "message": ticket["message"],
            "articles": [{"article_id": a["article_id"], "title": a["title"], "text": a["body"]} for a in by_id.values()]}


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
    if not isinstance(answer, dict) or not isinstance(answer.get("articles"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list articles. %s" % NOTHING)
    return answer


def _bare(text):
    """A quote as it is compared: on one line, with an end mark copied with it taken off."""
    return _plain(text).rstrip(".!?;:, ")


def _sentence_of(text, quote):
    """The whole sentence, or the run of whole sentences, of the text that holds the quote, so that what is printed
    does not vary with the span the model chose."""
    text, quote = _plain(text), _bare(quote)
    start = text.find(quote)
    ends = [m.end() for m in re.finditer(r"[.!?](?=\s|$)", text)]
    begin = max([0] + [e for e in ends if e <= start])
    finish = min([e for e in ends if e >= start + len(quote)] or [len(text)])
    return text[begin:finish].strip()


def _quote_fault(where, says, held, holder):
    """None when the words are a quote of the text held, letter for letter, else the fault in a few words."""
    says = _bare(says)
    if len(says) < 3 or len(says) > QUOTE_LIMIT:
        return "%s quotes fewer than 3 or more than %d characters" % (where, QUOTE_LIMIT)
    if says not in _plain(held):
        return "%s quotes words that %s does not hold word for word" % (where, holder)
    return None


def check_answer(ticket, articles, answer):
    """Hold the model's answer to what was read: the mark is one of its list, the words of the question are the
    customer's, every article is one that was read, given once, with words it holds letter for letter, and an answer
    that no article answers names none. Any fault stops the run."""
    ticket, by_id = checked_read(ticket), checked_articles(articles)
    answer = parse_answer(answer)
    faults = []
    if answer.get("ticket_id") != ticket["ticket_id"]:
        faults.append("it names ticket %s and the ticket read is %s" % (answer.get("ticket_id"), ticket["ticket_id"]))
    asks = _plain(answer.get("asks"))
    fault = _quote_fault("the question", asks, ticket["message"], "the customer's message")
    if fault:
        faults.append(fault)
    mark = answer.get("answer")
    if mark not in MARKS:
        faults.append('the answer has the mark "%s", which is not one of: %s' % (mark, ", ".join(MARKS)))
    cited, seen = [], []
    for row in answer["articles"]:
        if not isinstance(row, dict):
            faults.append("an entry of articles is not an object")
            continue
        aid, says = row.get("article_id"), _plain(row.get("says"))
        if aid not in by_id:
            faults.append("%s is not a help article that was read" % aid)
            continue
        if aid in seen:
            faults.append("%s is given twice" % aid)
            continue
        seen.append(aid)
        fault = _quote_fault("the article %s" % aid, says, by_id[aid]["body"], "its text")
        if fault:
            faults.append(fault)
        else:
            cited.append({"article_id": aid, "says": _sentence_of(by_id[aid]["body"], says)})
    if mark == ANSWERED and not seen:
        faults.append("it says an article answers the question and names none")
    if mark == NO_ARTICLE and seen:
        faults.append("it says no article answers the question and still names %s" % ", ".join(seen))
    if len(seen) > MOST_ARTICLES:
        faults.append("it names %d articles, and a reply rests on %d at most" % (len(seen), MOST_ARTICLES))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"ticket_id": ticket["ticket_id"], "answer": mark, "asks": _sentence_of(ticket["message"], asks),
            "articles": cited if mark == ANSWERED else []}


def reply_text(ticket, articles, judged):
    """The reply to the customer, from fixed sentences and the whole text of each article cited. It promises nothing
    the articles do not state."""
    ticket, by_id = checked_read(ticket), checked_articles(articles)
    out = ["Dear %s," % _plain(ticket["customer_name"]), ""]
    if judged["answer"] == ANSWERED:
        out.append("Thank you for your message. %s" % " ".join(_plain(by_id[a["article_id"]]["body"]) for a in judged["articles"]))
        out += ["", "This is from our help %s %s." % ("article" if len(judged["articles"]) == 1 else "articles", " and ".join(
            '"%s"' % _plain(by_id[a["article_id"]]["title"]) for a in judged["articles"]))]
    else:
        out.append("Thank you for your message. Our help articles do not answer your question, so we have passed it to a "
                   "colleague, who will write back to you.")
    return "\n".join(out + ["", SIGN_OFF])


def save_body(ticket, articles, judged):
    """The arguments of save_ticket_reply as one object: the ticket's id, which the tool puts in the path, then each
    field of the body."""
    ticket = checked_read(ticket)
    answered = judged["answer"] == ANSWERED
    return {"ticket_id": ticket["ticket_id"], "answer_status": "answered_from_articles" if answered else "no_article_answers",
            "reply": reply_text(ticket, articles, judged), "articles_cited": [a["article_id"] for a in judged["articles"]],
            "proposed_next_step": "send_reply" if answered else "pass_to_a_colleague", "drafted_by": AUTHOR}


def render_reply(ticket, articles, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was
    saved."""
    ticket, by_id, saved = checked_read(ticket), checked_articles(articles), _loaded(saved)
    body = save_body(ticket, articles, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The care system did not say that the reply to %s was saved. No reply was written." % ticket["ticket_id"])
    kept = ("answer_status", "reply", "articles_cited", "proposed_next_step")
    if judged["ticket_id"] != ticket["ticket_id"] or any(draft.get(k) != body[k] for k in kept) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved reply to %s, version %s, does not hold the reply that was built. No reply was written. "
                         "Read the reply drafts on the ticket before relying on any of them." % (ticket["ticket_id"], draft["version"]))
    out = ["Ticket", "%s, received %s by %s. Subject: %s." % (ticket["ticket_id"], ticket["received_on"], ticket["channel"],
                                                             _plain(ticket["subject"]).rstrip(".")),
           'The customer asks: "%s"' % judged["asks"], "", "What answers it"]
    if judged["answer"] == ANSWERED:
        out += ['%s %s: "%s"' % (a["article_id"], _plain(by_id[a["article_id"]]["title"]), a["says"]) for a in judged["articles"]]
        decide = "The reply is ready for a member of the care team to send."
    else:
        out.append(NO_ANSWER)
        decide = ("The ticket goes to a colleague, because no help article answers it. The colleague answers the "
                  "customer's question.")
    out += ["", "Draft reply. Not sent.", "", body["reply"], "", "For a person to decide", decide, "",
            "Draft: version %s of the reply is saved on ticket %s." % (draft["version"], ticket["ticket_id"]), LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py ticket.json articles.json answer.json      prints the body of the save
    # python step.py "a message that names CT-2611-004"         prints the ticket id
    import sys
    if len(sys.argv) == 4:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]
        print(json.dumps(save_body(read[0], read[1], check_answer(*read)), indent=1))
    else:
        print(find_ticket_id(" ".join(sys.argv[1:])))
