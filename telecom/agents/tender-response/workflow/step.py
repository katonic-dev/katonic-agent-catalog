"""Tender Response, the code steps of the workflow. Plain Python, standard library only.

The operator's business system already does most of this job. One read gives the tender with its numbered questions,
and one search, given the tender's id, gives under each question's number every approved answer and certificate whose
search words match, each whole and each with the system's note of whether it is in date on the operator date. So code
writes every row and every answer from those fields: an answer is the approved source's own words, and a certificate's
answer is built from its own record. No model writes any of it.

What only a reader can give is whether a source the search returned is about the question. The match is by words alone,
so a source can share a word with a question and be about something else. The model step answers that one thing for
each question, by choosing from a closed list and naming sources the search gave for that question. Code holds every
answer to the question it was asked and to the search, and decides by the dates whether a source may be used.

find_tender_id(message)                    the one tender id in the message
prepare(tender, found, asked_for)          checks the reads and builds the question the model answers
check_answer(tender, found, answer)        holds the model's answer to what was read, or stops
save_body(tender, found, judged)           the body of save_tender_response
render_reply(tender, found, judged, saved) the reply, in the shape the agent's instructions set

tender is what get_tender returns, found what search_approved_answers returns for the tender, and saved what
save_tender_response returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.
"""
import json
import re
from datetime import date

TENDER_ID = r"\bTND-\d{4}\b"
ANSWERS, CLOSE, NOTHING_ANSWERS, DISAGREE = ("answers the question", "close, not the same", "nothing answers it",
                                             "two sources answer it and disagree")
JUDGEMENTS = (ANSWERS, CLOSE, NOTHING_ANSWERS, DISAGREE)
SOURCES_NEEDED = {ANSWERS: 1, CLOSE: 1, NOTHING_ANSWERS: 0, DISAGREE: 2}
RENEW_ONE = "ask the %s to renew %s before question %s is answered, it expired on %s"
RENEW_MANY = "ask the owners of %s to renew them before questions %s are answered, each has expired"
SETTLE_PAIR = "settle which of %s holds before question %s is answered, the two approved answers disagree"
SETTLE_PAIRS = "settle which source holds for questions %s before they are answered, two approved answers disagree on each"
DECIDE_UNANSWERED = "decide what is done with %s before %s closes on %s, %s not answered from an approved source"
CHECK_RENEWED = "check whether %s %s renewed before %s %s out, the operator date is %s expiry day"
READ_EACH = "read each answer of %s and decide on it before the tender closes on %s"
ANSWERED_MARKS = ("answered", "answered, source on its expiry day")
AUTHOR = "Tender Response (workflow form)"
NOTHING = "Nothing was drafted or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
SOURCE_KEYS = ("id", "kind", "subject", "text", "expires_on", "in_date_on_the_operator_date")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(text):
    text = _plain(text)
    return text[:-1] if text.endswith(".") else text


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def when(iso):
    """2026-12-11 as 11 Dec 2026."""
    if not iso:
        return ""
    day = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_tender_id(message):
    """The one tender id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(TENDER_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one tender by its id, for example TND-4701. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_reads(tender, found, asked_for=""):
    """The two reads as Python values, or a stop: the tender must be the one asked for, and the search must be for that
    tender and give one entry for each of its questions, each match whole with the system's note on its date."""
    tender, found = _loaded(tender), _loaded(found)
    if not isinstance(tender, dict) or not tender.get("id"):
        raise SystemExit("The tender was not read. %s" % NOTHING)
    if asked_for and tender["id"] != asked_for:
        raise SystemExit("The message names %s and the tender that was read is %s. %s" % (asked_for, tender["id"], NOTHING))
    questions = tender.get("questions") or []
    if not questions or not all(isinstance(q, dict) and q.get("number") and q.get("text") for q in questions):
        raise SystemExit("The read of %s holds no numbered questions. %s" % (tender["id"], NOTHING))
    if not isinstance(found, dict) or found.get("tender_id") != tender["id"]:
        raise SystemExit("The search of the approved answers was not made for %s. %s" % (tender["id"], NOTHING))
    per = {q.get("question"): q for q in found.get("questions") or []}
    if sorted(per) != sorted(q["number"] for q in questions):
        raise SystemExit("The search of the approved answers does not give one entry for each question of %s. %s" % (tender["id"], NOTHING))
    for q in per.values():
        for m in q.get("matches") or []:
            if not all(k in m for k in SOURCE_KEYS) or "in_date" not in (m.get("in_date_on_the_operator_date") or {}):
                raise SystemExit("A match of question %s lacks what the response is written from. %s" % (q["question"], NOTHING))
    return tender, per


def prepare(tender, found, asked_for=""):
    """The question for the model: each question with the sources the search gave it, by id, subject and text. Whether a
    source is in date is not put to the model: code decides that from the system's note."""
    tender, per = checked_reads(tender, found, asked_for)
    return {"tender_id": tender["id"],
            "questions": [{"number": q["number"], "question": q["text"],
                           "sources": [{"id": m["id"], "kind": m["kind"], "subject": m["subject"], "text": m["text"]}
                                       for m in per[q["number"]]["matches"]]} for q in tender["questions"]]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "questions" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("questions"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list questions. %s" % NOTHING)
    return answer


def check_answer(tender, found, answer):
    """The model's answer, held to the question: one judgement for each question, from the list, naming only sources the
    search gave that question, as many as the judgement needs. A question the search gave nothing can only be one that
    nothing answers. Any fault stops the run before the save."""
    tender, per = checked_reads(tender, found)
    answer = parse_answer(answer)
    faults = []
    if answer.get("tender_id") != tender["id"]:
        faults.append("it names tender %s and the tender read is %s" % (answer.get("tender_id"), tender["id"]))
    given = {}
    for entry in answer["questions"]:
        if not isinstance(entry, dict):
            faults.append("an entry is not an object")
            continue
        n = entry.get("number")
        if n not in per:
            faults.append("it judges question %s, which %s does not hold" % (n, tender["id"]))
            continue
        if n in given:
            faults.append("question %s is judged more than once" % n)
            continue
        judgement, ids = entry.get("judgement"), entry.get("source_ids") or []
        if judgement not in JUDGEMENTS:
            faults.append('question %s has the judgement "%s", which is not one of: %s' % (n, judgement, "; ".join(JUDGEMENTS)))
            continue
        offered = [m["id"] for m in per[n]["matches"]]
        if not isinstance(ids, list) or any(x not in offered for x in ids):
            faults.append("question %s names %s, which the search did not give for it" % (n, _listed([x for x in ids if x not in offered])
                                                                                            if isinstance(ids, list) else ids))
            continue
        if len(set(ids)) != SOURCES_NEEDED[judgement]:
            faults.append("question %s is judged %s and names %d source(s); that judgement names %d" % (
                n, judgement, len(set(ids)), SOURCES_NEEDED[judgement]))
            continue
        if not offered and judgement != NOTHING_ANSWERS:
            faults.append("question %s has no match from the search and is not judged %s" % (n, NOTHING_ANSWERS))
            continue
        given[n] = {"number": n, "judgement": judgement, "source_ids": sorted(set(ids), key=ids.index)}
    missing = [q["number"] for q in tender["questions"] if q["number"] not in given and q["number"] in per]
    if missing and not faults:
        faults.append("question %s is not judged" % _listed(missing))
    elif missing:
        faults.append("questions not judged: %s" % _listed(missing))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"tender_id": tender["id"], "questions": [given[q["number"]] for q in tender["questions"]]}


def _match(per, n, sid):
    return next(m for m in per[n]["matches"] if m["id"] == sid)


def answer_text(source):
    """The answer drafted from one source: an approved answer's own words, or a certificate's own record."""
    if source["kind"] == "certificate":
        return _plain("%s It is in date until %s." % (_plain(source["text"]), when(source["expires_on"])))
    return _plain(source["text"])


def _in_date_cell(m):
    note = m["in_date_on_the_operator_date"]
    cell = _plain(note.get("sentence"))
    if note.get("expires_on_the_operator_date"):
        cell += ", %s" % when(m["expires_on"])
    return cell


def response_rows(tender, found, judged):
    """Every row of the response, in the tender's order: the question, the source, the system's note on its date, the
    mark, the answer's text (empty where nothing is written) and the source ids the save records."""
    tender, per = checked_reads(tender, found)
    rows = []
    for q, j in zip(tender["questions"], judged["questions"]):
        n = q["number"]
        matches = per[n]["matches"]
        ids = j["source_ids"]
        text, note = "", ""
        if j["judgement"] == ANSWERS:
            m = _match(per, n, ids[0])
            state = m["in_date_on_the_operator_date"]
            if not state["in_date"]:
                mark = "source expired"
                source = "%s (%s), expired: for its owner, the %s, to renew; no answer is written" % (m["id"], m["subject"], m.get("owner_role", "owner"))
            else:
                mark = "answered, source on its expiry day" if state.get("expires_on_the_operator_date") else "answered"
                source = "%s (%s)" % (m["id"], m["subject"])
                text = answer_text(m)
            in_date = _in_date_cell(m)
        elif j["judgement"] == CLOSE:
            m = _match(per, n, ids[0])
            mark = "close, not the same"
            source = "%s (%s): close to the question and not about it; no answer is written" % (m["id"], m["subject"])
            in_date = _in_date_cell(m)
        elif j["judgement"] == DISAGREE:
            ms = [_match(per, n, sid) for sid in ids]
            mark = "disagree"
            source = "; ".join('%s, approved on %s: "%s"' % (m["id"], when(m.get("approved_on")), _bare(m["text"])) for m in ms)
            source += "; neither is chosen and no answer is written"
            in_date = "; ".join("%s: %s" % (m["id"], _in_date_cell(m)) for m in ms)
        else:
            mark = "no source"
            only = ["%s (%s)" % (m["id"], m["subject"]) for m in matches]
            source = ("no source; matched on a word only: %s" % "; ".join(only)) if only else "no source"
            in_date = "-"
        note = source
        rows.append({"question": n, "text": _plain(q["text"]), "source": _plain(source), "in_date": _plain(in_date), "mark": mark,
                     "source_ids": list(ids), "answer_text": text, "note": _plain(note)})
    return rows


def _questions(rows):
    return ("question " if len(rows) == 1 else "questions ") + _listed([r["question"] for r in rows])


def proposal(tender, found, rows):
    """The next step of the bid manager, the first of five that fits, from the rows and the reads alone. None approves an
    answer, submits the response, writes an answer or names a customer. Every id, question and date is the read's."""
    tender, per = checked_reads(tender, found)

    def marked(*marks):
        return [r for r in rows if r["mark"] in marks]

    def ids_where(rs, test):
        out = []
        for r in rs:
            for sid in r["source_ids"]:
                if test(_match(per, r["question"], sid)["in_date_on_the_operator_date"]) and sid not in out:
                    out.append(sid)
        return out
    expired = marked("source expired")
    if expired:
        gone = ids_where(expired, lambda note: not note["in_date"])
        if len(expired) == 1 and len(gone) == 1:
            m = _match(per, expired[0]["question"], gone[0])
            return RENEW_ONE % (m.get("owner_role") or "owner", gone[0], expired[0]["question"], when(m["expires_on"]))
        return RENEW_MANY % (_listed(gone), _listed([r["question"] for r in expired]))
    disagree = marked("disagree")
    if len(disagree) == 1:
        return SETTLE_PAIR % (_listed(disagree[0]["source_ids"]), disagree[0]["question"])
    if disagree:
        return SETTLE_PAIRS % _listed([r["question"] for r in disagree])
    unanswered = marked(CLOSE, "no source")
    if unanswered:
        return DECIDE_UNANSWERED % (_questions(unanswered), tender["id"], when(tender["closes_on"]),
                                    "it is" if len(unanswered) == 1 else "they are")
    on_day = marked("answered, source on its expiry day")
    if on_day:
        ids = ids_where(on_day, lambda note: note.get("expires_on_the_operator_date"))
        return CHECK_RENEWED % (_listed(ids), "is" if len(ids) == 1 else "are", _questions(on_day),
                                "goes" if len(on_day) == 1 else "go", "its" if len(ids) == 1 else "their")
    return READ_EACH % (tender["id"], when(tender["closes_on"]))


def summary_lines(tender, found, judged):
    """The summary, before the line that says what was saved. At most four lines."""
    tender, _ = checked_reads(tender, found)
    rows = response_rows(tender, found, judged)
    days = (tender.get("added_by_the_operator") or {}).get("days_to_the_closing_date")
    lines = ["%s from %s, closing on %s%s: %d question%s; bid manager %s." % (
        tender["id"], tender["buyer"], when(tender["closes_on"]), "" if days is None else ", %s days after the operator date" % days,
        len(rows), "" if len(rows) == 1 else "s", tender.get("bid_manager", "not named"))]
    answered = [r for r in rows if r["mark"] in ANSWERED_MARKS]
    others = [r for r in rows if r["mark"] not in ANSWERED_MARKS]
    if answered:
        lines.append("Answered from an approved source: question%s %s, each with its source%s." % (
            "" if len(answered) == 1 else "s", _listed([r["question"] for r in answered]),
            "".join("; question %s rests on %s, whose expiry day is the operator date" % (r["question"], _listed(r["source_ids"]))
                    for r in answered if r["mark"] == "answered, source on its expiry day")))
    else:
        lines.append("No question is answered from an approved source.")
    if others:
        lines.append("No answer written: %s." % "; ".join(
            "question %s, %s%s" % (r["question"], r["mark"], (" (%s)" % _listed(r["source_ids"])) if r["source_ids"] else "")
            for r in others))
        lines.append("The bid manager approves every answer and decides what is done with the questions that have no usable source; "
                     "nothing is written from general knowledge and nothing is submitted.")
    else:
        lines.append("The bid manager approves every answer; nothing is submitted.")
    return lines


def save_body(tender, found, judged):
    """The body of save_tender_response: one row for each question, the proposal, the summary and the author."""
    tender, _ = checked_reads(tender, found)
    rows = response_rows(tender, found, judged)
    body = {"rows": [{"question": r["question"], "mark": r["mark"], "source_ids": r["source_ids"], "answer_text": r["answer_text"],
                      "note": r["note"]} for r in rows],
            "proposal": proposal(tender, found, rows), "summary": "\n".join(summary_lines(tender, found, judged)), "drafted_by": AUTHOR}
    if any("_" in str(r[k]) for r in rows for k in ("text", "source", "in_date", "answer_text")) or "_" in body["summary"]:
        raise SystemExit("A row or the summary of %s holds a word with an underscore, which the response never shows. %s"
                         % (tender["id"], NOTHING))
    return body


def render_reply(tender, found, judged, saved):
    """The reply in the shape the instructions set. Every row and every answer is written here."""
    tender, _ = checked_reads(tender, found)
    saved = _loaded(saved)
    body = save_body(tender, found, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The business system did not say that the response to %s was saved. No reply was written." % tender["id"])
    stored = [{k: r.get(k) for k in ("question", "mark", "source_ids", "answer_text", "note")} for r in draft.get("rows") or []]
    if (draft.get("tender_id") != tender["id"] or stored != body["rows"] or draft.get("proposal") != body["proposal"]
            or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved response to %s, version %s, does not hold the response that was checked. No reply was written. "
                         "Read the drafts saved on the tender before relying on any of them." % (tender["id"], draft["version"]))
    rows = response_rows(tender, found, judged)
    out = ["Summary"] + summary_lines(tender, found, judged) + [
        "Saved: the response was saved as version %s. Nothing was submitted." % draft["version"],
        "", "Draft tender response. For the bid manager. Not issued.", "",
        "| # | Question | Source | Source in date | Mark |", "|---|---|---|---|---|"]
    out += ["| %s | %s | %s | %s | %s |" % (r["question"], r["text"], r["source"], r["in_date"] or "-", r["mark"]) for r in rows]
    answered = [r for r in rows if r["answer_text"]]
    if answered:
        out += ["", "Answers"]
        for r in answered:
            out += ["", "Answer %s" % r["question"], r["answer_text"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])
