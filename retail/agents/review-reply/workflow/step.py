"""Review Reply, the code steps of the workflow. Plain Python, standard library only.

The care system gives a public review with its site, what it is about, the rating, the display name the reviewer chose
and the reviewer's own words. The stores system gives each store's name. What no system says is what the words
describe: whether they describe a safety or legal matter, and whether the review is praise, criticism or both. That
reading is the model's, and it is all the model does. Code holds every quote to the review letter for letter, and
writes the reply from fixed sentences that follow the Brand Voice Guide: the thanks by display name, the one apology
with no excuse, the invitation to write to the care team, the closing line and the limit of 80 words.

find_review_id(message)                     the one review id the message names, or a stop
prepare(review, asked_for)                  checks the read and builds the question the model answers
check_answer(review, answer)                holds the model's answer to the review's words, or stops
save_body(review, stores, judged)           the arguments of save_review_reply
render_reply(review, stores, judged, saved) the reply, in the shape the agent's instructions set

review is what get_public_review returns, stores what list_sites returns for the stores, answer the model step's reply
and saved what save_review_reply returns. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run.
"""
import json
import re

REVIEW_ID = r"\bPR-\d{4}-\d{2}\b"
AUTHOR = "Review Reply (workflow form)"
NOTHING = "Nothing was drafted or saved."
NOT_MINE = r"\b(post|posts|posted|posting|publish\w*|voucher\w*|offer\w*|refund\w*|discount\w*|gift\w*|take\s+down|remove)\b"
CANNOT = ("Cannot post a reply, reply to a review marked for a person, or offer a reviewer anything. A person posts every "
          "reply, and a marked review goes to the Customer Relations Lead first.")
SAFETY = "describes a safety or legal matter"
NO_SAFETY = "no such matter"
SAFETY_MARKS = (SAFETY, NO_SAFETY)
PRAISE = "praise"
CRITICISM = "criticism"
BOTH = "praise and criticism"
KINDS = (PRAISE, CRITICISM, BOTH)
QUOTE_LIMIT = 300
WORD_LIMIT = 80               # V-2 of the Brand Voice Guide
CARE_ADDRESS = "care@rowanmere-market.example"   # V-9
CLOSING = "The Rowanmere Market team"           # V-13
TEXT_KEYS = ("text", "result", "output", "content", "response")
REVIEW_KEYS = ("review_id", "posted_on", "review_site", "about", "rating", "reviewer_display_name", "text", "status")
LAST_LINE = "Nothing was posted."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_review_id(message):
    """The one review id the message and the form name. A message that asks to post a reply, to offer a reviewer
    anything or to have a review taken down stops with the set sentences, and so do no id and two ids."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    found = sorted(set(re.findall(REVIEW_ID, text)))
    if len(found) != 1:
        raise SystemExit("The message must name one review by its id, for example PR-2611-01. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(review, asked_for=""):
    """The read of the review as a Python value, or a stop: it must be the review asked for, still unanswered, and hold
    every part the reply is written from."""
    review = _loaded(review)
    if not isinstance(review, dict) or not review.get("review_id"):
        raise SystemExit("The review was not read. %s" % NOTHING)
    if asked_for and review["review_id"] != asked_for:
        raise SystemExit("The message names %s and the review that was read is %s. %s" % (asked_for, review["review_id"], NOTHING))
    missing = [key for key in REVIEW_KEYS if not review.get(key)]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so no reply can be written from it. %s"
                         % (review["review_id"], ", ".join(missing), NOTHING))
    if review["status"] != "unanswered":
        raise SystemExit("The reply to %s is already published. %s" % (review["review_id"], NOTHING))
    return review


def prepare(review, asked_for=""):
    """Check the read, then build what the model is given: the review's id, the rating and the reviewer's own words.
    It is given nothing else."""
    review = checked_read(review, asked_for)
    return {"review_id": review["review_id"], "rating": review["rating"], "text": review["text"]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "safety" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("safety"), dict):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the object safety. %s" % NOTHING)
    return answer


def _bare(text):
    """A quote as it is compared: on one line, with an end mark copied with it taken off."""
    return _plain(text).rstrip(".!?;:, ")


def _sentence_of(text, quote):
    """The whole sentence, or the run of whole sentences, of the text that holds the quote."""
    text, quote = _plain(text), _bare(quote)
    start = text.find(quote)
    ends = [m.end() for m in re.finditer(r"[.!?](?=\s|$)", text)]
    begin = max([0] + [e for e in ends if e <= start])
    finish = min([e for e in ends if e >= start + len(quote)] or [len(text)])
    return text[begin:finish].strip()


def _quote_fault(where, says, held):
    says = _bare(says)
    if len(says) < 3 or len(says) > QUOTE_LIMIT:
        return "%s quotes fewer than 3 or more than %d characters" % (where, QUOTE_LIMIT)
    if says not in _plain(held):
        return "%s quotes words that the review does not hold word for word" % where
    return None


def check_answer(review, answer):
    """Hold the model's answer to the review's words: every mark is one of its list, the quotes the mark needs are
    given, and every quote is in the review letter for letter. Any fault stops the run."""
    review = checked_read(review)
    answer = parse_answer(answer)
    text, faults = review["text"], []
    if answer.get("review_id") != review["review_id"]:
        faults.append("it names review %s and the review read is %s" % (answer.get("review_id"), review["review_id"]))
    safety = answer["safety"]
    mark, says = safety.get("mark"), _plain(safety.get("says"))
    out = {"review_id": review["review_id"], "safety": mark, "safety_says": "", "kind": "", "praise_says": "", "criticism_says": ""}
    if mark not in SAFETY_MARKS:
        faults.append('safety has the mark "%s", which is not one of: %s' % (mark, ", ".join(SAFETY_MARKS)))
    elif mark == SAFETY:
        fault = _quote_fault("the safety mark", says, text)
        if fault:
            faults.append(fault)
        else:
            out["safety_says"] = _sentence_of(text, says)
    elif says:
        faults.append("the review is said to describe no safety or legal matter and still words are quoted")
    kind = answer.get("kind") if isinstance(answer.get("kind"), dict) else {}
    out["kind"] = kind.get("mark")
    praise, criticism = _plain(kind.get("praise_says")), _plain(kind.get("criticism_says"))
    if out["kind"] not in KINDS:
        faults.append('kind has the mark "%s", which is not one of: %s' % (out["kind"], ", ".join(KINDS)))
    else:
        if out["kind"] == PRAISE and criticism:
            faults.append("the review is said to be praise and still words of criticism are quoted")
        if out["kind"] == CRITICISM and praise:
            faults.append("the review is said to be criticism and still words of praise are quoted")
        if out["kind"] in (CRITICISM, BOTH) and not criticism:
            faults.append("the review is said to hold criticism and no words of it are quoted")
        for name, says_ in (("praise", praise), ("criticism", criticism)):
            if says_:
                fault = _quote_fault("the words of %s" % name, says_, text)
                if fault:
                    faults.append(fault)
                else:
                    out[name + "_says"] = _sentence_of(text, says_)
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return out


def _place(review, stores):
    """Where the review is about, by the store's name, or the online shop."""
    names = {s.get("site_id"): _plain(s.get("name")) for s in (_loaded(stores) or {}).get("items") or [] if isinstance(s, dict)}
    about = review["about"]
    return names.get(about, about) if about != "online shop" else "our online shop"


def _words(text):
    return len(text.split())


def reply_text(review, stores, judged):
    """The reply in the brand's voice, from fixed sentences. Empty for a review marked for a person. The reviewer's
    praise is quoted as a whole sentence when it holds no exclamation mark and the reply stays within the limit."""
    review = checked_read(review)
    if judged["safety"] == SAFETY:
        return ""
    name, place = _plain(review["reviewer_display_name"]), _place(review, stores)
    invite = ("Please write to %s with your order number, so that a member of the care team can look into it." % CARE_ADDRESS)
    for quoted in (judged["praise_says"], ""):
        if "!" in quoted:
            continue
        parts = ["Thank you, %s, for your review." % name]
        if judged["kind"] in (PRAISE, BOTH):
            parts.append('We are glad to read that: "%s"' % quoted if quoted else "We are glad to read your kind words.")
            if judged["kind"] == PRAISE:
                parts.append("We will pass your words to the team at %s." % place)
        if judged["kind"] == CRITICISM:
            parts += ["We are sorry for what you describe.", invite]
        elif judged["kind"] == BOTH:
            parts += ["We are sorry for the rest of what you describe.", invite]
        text = " ".join(parts) + "\n\n" + CLOSING
        if _words(text) <= WORD_LIMIT:
            return text
    raise SystemExit("The reply to %s would be longer than %d words. %s" % (review["review_id"], WORD_LIMIT, NOTHING))


def _reason(judged):
    return 'The review describes a safety or legal matter: "%s"' % judged["safety_says"]


def save_body(review, stores, judged):
    """The arguments of save_review_reply as one object: the review's id, which the tool puts in the path, then each
    field of the body."""
    review = checked_read(review)
    marked = judged["safety"] == SAFETY
    return {"review_id": review["review_id"], "action": "mark_for_a_person" if marked else "reply",
            "reply": reply_text(review, stores, judged), "reason": _reason(judged) if marked else "", "drafted_by": AUTHOR}


def render_reply(review, stores, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was
    saved."""
    review, saved = checked_read(review), _loaded(saved)
    body = save_body(review, stores, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The care system did not say that the draft for %s was saved. No reply was written." % review["review_id"])
    if judged["review_id"] != review["review_id"] or any(draft.get(k) != body[k] for k in ("action", "reply", "reason")) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft for %s, version %s, does not hold the draft that was built. No reply was written. "
                         "Read the drafts on the review before relying on any of them." % (review["review_id"], draft["version"]))
    marked = body["action"] == "mark_for_a_person"
    out = ["Review", "%s on %s, about %s, rating %s of 5, by %s." % (
        review["review_id"], review["review_site"], review["about"] if review["about"] == "online shop" else "%s, %s" % (
            review["about"], _place(review, stores)), review["rating"], review["reviewer_display_name"]), "", "Check",
           "Marked for a person: %s" % body["reason"][0].lower() + body["reason"][1:] if marked else "No safety or legal matter.",
           "", "Draft reply. Not posted."]
    if marked:
        out += ["No reply drafted.", "", "For a person to decide",
                "The review goes to the Customer Relations Lead first, who reads it and decides what is said."]
        what = "the mark for a person"
    else:
        out += ["", body["reply"], "", "Words: %d." % _words(body["reply"]), "", "For a person to decide",
                "The reply is ready for a person to post."]
        what = "the reply"
    out += ["", "Draft: version %s of %s is saved on review %s." % (draft["version"], what, review["review_id"]), LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names PR-2611-01"      prints the review id
    import sys
    print(find_review_id(" ".join(sys.argv[1:])))
