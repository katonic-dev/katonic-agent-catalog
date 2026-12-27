"""Complaint Acknowledgement Preparation, the code steps of the workflow. Plain Python, standard library only.

The organisation's quality system does the dates and the consent. One read of a complaint gives the complaint as received
(who made it, how it came, the patient, whether consent is on file, its text) and what the system worked out: a heading
sentence, the names, the days written out, the topic list, the text cut into its sentences, and rows CH-1, CH-2 and CH-5
each with a standing and a sentence. What no field gives is what the words say: which sentences are the points the
complainant raises, under which topic, and whether any sentence tells of harm. That is the model step's one job. Code holds
its answer to the text: every sentence it names must be one of the complaint's sentences letter for letter, every topic one
of the list. Code then writes every row, every line of the Summary and the draft letter from fixed sentences.

find_complaint(message)          the one complaint id the message names, such as CMP-9401
checked_read(case, asked)        holds the read to the complaint asked for and to itself, or stops
question_text(case)              the question for the model: the id, the topic list and the sentences, as JSON text
check_answer(case, answer)       holds the model's answer to the complaint's own sentences and topics, or stops
save_body(case, judged)          the body of save_complaint_acknowledgement
render_reply(case, answer, saved) the reply, in the shape the agent's instructions set

case is what get_complaint_acknowledgement_check returns, answer what the model step returns and saved what
save_complaint_acknowledgement returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.
"""
import json
import re
import sys

COMPLAINT = r"(?i)\bCMP-\d+\b(?!-\d)"
AUTHOR = "Complaint Acknowledgement Preparation (workflow form)"
NOTHING = "Nothing was saved."
TEXT_KEYS = ("text", "result", "output", "content", "response")
SYSTEM_ROWS = ("CH-1 Acknowledgement", "CH-2 Consent", "CH-5 Full response")
SENT = "sent"
STANDINGS = {"CH-1 Acknowledgement": ("due", "late", "cannot tell"), "CH-2 Consent": ("not needed", "held", "missing"),
             "CH-5 Full response": ("due", "cannot tell")}
READ_KEYS = ("id", "received_on", "received_by", "complainant", "relationship_to_patient", "patient_id", "consent_on_file",
             "text", "added_by_the_organisation")
WORKED_KEYS = ("heading", "complainant_name", "patient_name", "received_written_out", "full_response_due", "topics",
               "sentences", "rows", "standing_by_item")
ROW_KEYS = ("item", "standing", "sentence", "source", "facts")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
SAFETY = "for the complaints manager, a safety concern to pass to the patient safety manager"
NOT_COVERED = "for the complaints manager, the procedure does not cover it"
LATE = "for the complaints manager, an acknowledgement already late"
CONSENT = "for the complaints manager, consent to ask for first"
READY = "for the complaints manager, an acknowledgement ready to check"
CLEAR_LINE = "Nothing in the procedure stands in the way of the acknowledgement, by the system's measure and the reading of the words."
NO_HARM = "The complaint tells of no harm and no risk of harm to a patient, by the reading of its words (CH-4)."
DECIDES = {"safety concern": "The patient safety manager decides, the same day, what is done about the safety concern.",
           "cannot tell": "The complaints manager decides what is done with a complaint the procedure does not cover.",
           "late": "The complaints manager decides how the late acknowledgement is sent.",
           "missing": "The complaints manager asks for the patient's consent before any detail of care is shared."}
DECIDES_LAST = "The complaints manager checks and signs the acknowledgement and decides who investigates each point."
DECIDES_LAST_NO_REPLY = "The complaints manager decides who investigates each point."
NO_LETTER = "Draft letter: none, as the complaint gives no way to reply."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _count(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def _same(text):
    """A sentence as compared: one line, with the mark that ends it left off."""
    return _plain(text).rstrip(".!?")


def find_complaint(message):
    """The one complaint id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (complaint_id: CMP-9401 or complaint_id CMP-9401), in the form as JSON ({"complaint_id": "CMP-9401"}), or with the
    field again after it. An id given twice counts once. No id, or two different ones, stop the run."""
    found = []
    for cid in re.findall(COMPLAINT, str(message or "")):
        cid = cid.upper()
        if cid not in found:
            found.append(cid)
    if not found:
        raise SystemExit("The message names no complaint. Give its id, for example CMP-9401. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one complaint, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _rows(case):
    return _worked(case)["rows"]


def _standing(case, item):
    return _worked(case)["standing_by_item"][item]


def _is_late(case, facts):
    """Whether the acknowledgement is late: the system's own fact where the read gives it. Where it gives none, the day it
    is due stands before the day of the check, written as 30 Nov 2026, and none was sent."""
    if facts.get("late") is not None:
        return bool(facts["late"])
    day = str(_worked(case).get("day_of_the_check") or "").split()
    if len(day) != 3 or day[1] not in MONTHS:
        return (facts.get("working_days_late") or 0) > 0
    checked = "%s-%02d-%s" % (day[2], MONTHS.index(day[1]) + 1, day[0].zfill(2))
    return not facts.get("acknowledged_on") and str(facts.get("due_on") or checked) < checked


def _row_faults(case):
    """Each standing of CH-1, CH-2 and CH-5 is the one the complaint as received gives."""
    faults = []
    contact = case["complainant"] is not None
    on_behalf = bool(case["patient_id"]) and case["relationship_to_patient"] != "the patient"
    for r in _rows(case):
        allowed = STANDINGS[r["item"]]
        if r["standing"] not in allowed:
            faults.append('%s has the standing "%s", which is not one of: %s' % (r["item"], r["standing"], ", ".join(allowed)))
            continue
        if r["item"] == "CH-1 Acknowledgement":
            wanted = "cannot tell" if not contact else "late" if _is_late(case, r["facts"]) else "due"
        elif r["item"] == "CH-2 Consent":
            wanted = "not needed" if not on_behalf else "held" if case["consent_on_file"] else "missing"
        else:
            wanted = "due" if contact else "cannot tell"
        if r["standing"] != wanted:
            faults.append("%s is %s and the complaint gives %s" % (r["item"], r["standing"], wanted))
    return faults


def checked_read(case, asked=""):
    """The read of the complaint, held to the complaint asked for and to the parts the acknowledgement is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the complaint did not come back as one complaint read. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the complaint that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the acknowledgement is written from. %s"
                         % (case["id"], ", ".join(missing), NOTHING))
    if _sent_already(case):
        raise SystemExit("The acknowledgement of %s is already sent, so no other is prepared. %s %s"
                         % (case["id"], _sent_already(case), NOTHING))
    faults = []
    for row in worked["rows"]:
        lacks = [k for k in ROW_KEYS if k not in row] if isinstance(row, dict) else list(ROW_KEYS)
        if lacks:
            faults.append("a row lacks %s" % ", ".join(lacks))
        elif not _plain(row["sentence"]) or not _plain(row["source"]):
            faults.append("%s has no sentence or source" % row["item"])
    if not faults and [r["item"] for r in worked["rows"]] != list(SYSTEM_ROWS):
        faults.append("the rows are not %s" % _and(SYSTEM_ROWS))
    if not faults and worked["standing_by_item"] != {r["item"]: r["standing"] for r in worked["rows"]}:
        faults.append("the standing of each rule is not the standing of its row")
    if not faults:
        faults += _row_faults(case)
    if not worked["topics"] or not all(isinstance(t, str) and t for t in worked["topics"]):
        faults.append("the topic list is empty")
    if not worked["sentences"] or " ".join(_plain(s) for s in worked["sentences"]) != _plain(case["text"]):
        faults.append("the sentences are not the complaint's text whole")
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _sent_already(case):
    """The system's sentence on an acknowledgement that is already sent, or nothing."""
    rows = [r for r in _rows(case) if isinstance(r, dict)]
    return "".join(_plain(r.get("sentence")) for r in rows if r.get("item") == SYSTEM_ROWS[0] and r.get("standing") == SENT)


def question_text(case):
    """The question for the model, as JSON text: only what it reads, the id, the topic list and the sentences."""
    case = _loaded(case)
    worked = _worked(case)
    return json.dumps({"complaint_id": case["id"], "topics": worked["topics"], "sentences": worked["sentences"]})


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "points" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("points"), list) \
            or not isinstance(answer.get("harm_sentences"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named points and a list "
                         "named harm_sentences. %s" % NOTHING)
    return answer


def check_answer(case, answer):
    """The model's answer held to the complaint: its id, each sentence one of the complaint's sentences letter for letter
    (the mark that ends it may be left off), each topic one of the list, no sentence twice, at least one point. The
    points and the sentences that tell of harm come back in the order of the complaint, in the complaint's own words."""
    case, answer = _loaded(case), parse_answer(answer)
    worked = _worked(case)
    sentences = [_plain(s) for s in worked["sentences"]]
    index = {_same(s): n for n, s in enumerate(sentences)}
    faults = []
    if str(answer.get("complaint_id", "")).strip().upper() != case["id"]:
        faults.append('it names the complaint "%s"' % _plain(answer.get("complaint_id")))
    points = {}
    for p in answer["points"]:
        if not isinstance(p, dict) or not isinstance(p.get("sentence"), str) or not isinstance(p.get("topic"), str):
            faults.append("a point is not a sentence and a topic")
            continue
        n = index.get(_same(p["sentence"]))
        topic = _plain(p["topic"]).lower()
        if n is None:
            faults.append('"%s" is not a sentence of the complaint' % _plain(p["sentence"]))
        elif n in points:
            faults.append('"%s" is given twice as a point' % sentences[n])
        elif topic not in worked["topics"]:
            faults.append('"%s" is not a topic of the list' % _plain(p["topic"]))
        else:
            points[n] = topic
    harm = []
    for s in answer["harm_sentences"]:
        n = index.get(_same(s)) if isinstance(s, str) else None
        if n is None:
            faults.append('"%s" is given as telling of harm and is not a sentence of the complaint' % _plain(s))
        elif n in harm:
            faults.append('"%s" is given twice as telling of harm' % sentences[n])
        else:
            harm.append(n)
    if not faults and not points:
        faults.append("it gives no point, and every complaint has at least one (CH-3)")
    if faults:
        raise SystemExit("The model's answer on %s was not accepted: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return {"points": [{"sentence": sentences[n], "topic": points[n]} for n in sorted(points)],
            "harm_sentences": [sentences[n] for n in sorted(harm)]}


def _marks(case, judged):
    return [r["standing"] for r in _rows(case)] + (["safety concern"] if judged["harm_sentences"] else [])


def _proposal(case, judged):
    """The proposal of the instructions: the first of the five that holds."""
    marks = _marks(case, judged)
    if "safety concern" in marks:
        return SAFETY
    if "cannot tell" in marks:
        return NOT_COVERED
    if "late" in marks:
        return LATE
    if "missing" in marks:
        return CONSENT
    return READY


def _safety_sentence(judged):
    if not judged["harm_sentences"]:
        return NO_HARM
    return ("The complaint tells of harm or a risk of harm to a patient, in its own words: %s (CH-4)."
            % " ".join('"%s"' % s for s in judged["harm_sentences"]))


def review_rows(case, judged):
    """CH-1, CH-2 and CH-5 as the system gives them, CH-4 from the reading of the words, then one row for each point."""
    rows = [{"item": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "source": _plain(r["source"]) or "-",
             "mark": r["standing"]} for r in _rows(case)]
    rows.append({"item": "CH-4 Safety", "what_the_records_show": _safety_sentence(judged), "source": "the complaint, as read",
                 "mark": "safety concern" if judged["harm_sentences"] else "none stated"})
    rows += [{"item": "Point %d: %s" % (n, p["topic"]), "what_the_records_show": p["sentence"], "source": "the complaint",
              "mark": "to investigate"} for n, p in enumerate(judged["points"], start=1)]
    return rows


def _topics(judged):
    seen = []
    for p in judged["points"]:
        if p["topic"] not in seen:
            seen.append(p["topic"])
    return seen


def summary_lines(case, judged):
    """At most four lines; the Saved line follows once the system has said the draft was saved."""
    open_rows = ["%s, %s: %s" % (r["item"], r["standing"], r["sentence"]) for r in _rows(case)
                 if r["standing"] in ("late", "missing", "cannot tell")]
    if judged["harm_sentences"]:
        open_rows.insert(0, "CH-4 Safety, safety concern: %s" % _safety_sentence(judged))
    marks = _marks(case, judged)
    contact = _standing(case, "CH-1 Acknowledgement") != "cannot tell"
    decides = [DECIDES[m] for m in ("safety concern", "cannot tell", "late", "missing") if m in marks]
    decides.append(DECIDES_LAST if contact else DECIDES_LAST_NO_REPLY)
    lines = [_worked(case)["heading"], " ".join(open_rows) if open_rows else CLEAR_LINE,
             "%s to investigate, under %s." % (_count(len(judged["points"]), "point"), _and(_topics(judged))),
             " ".join(decides)]
    return [_plain(line) for line in lines]


def letter(case, judged):
    """The draft acknowledgement, fixed sentences over the system's names and days. Empty when there is no way to reply."""
    worked = _worked(case)
    if _standing(case, "CH-1 Acknowledgement") == "cannot tell":
        return ""
    out = ["Dear %s, thank you for your complaint, which reached us on %s." % (worked["complainant_name"],
                                                                              worked["received_written_out"])]
    if _standing(case, "CH-1 Acknowledgement") == "late":
        out.append("We are sorry that this acknowledgement reaches you later than it should.")
    out.append("We have recorded %s from it, about %s." % (_count(len(judged["points"]), "point"), _and(_topics(judged))))
    if _standing(case, "CH-2 Consent") == "missing":
        out.append("Before we can share any detail of the care of %s with you, we need the written consent of %s, and we "
                   "enclose a form for it." % (worked["patient_name"], worked["patient_name"]))
    out.append("We will look into each point and send you a full response by %s." % worked["full_response_due"])
    out.append("Complaints Office, Halverne Health.")
    return _plain(" ".join(out))


def save_body(case, judged):
    """The fields of save_complaint_acknowledgement, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"complaint_id": case["id"], "rows": review_rows(case, judged), "proposal": _proposal(case, judged),
            "summary": "\n".join(summary_lines(case, judged)), "acknowledgement": letter(case, judged),
            "drafted_by": AUTHOR}


def render_reply(case, answer, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, check_answer(case, answer))
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The quality system did not say that the acknowledgement of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "complaint_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get("complaint_id", case["id"]) != case["id"]:
        raise SystemExit("The saved acknowledgement of %s, version %s, does not hold the one that was built. No reply was "
                         "written. Read the acknowledgements saved on the complaint before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, check_answer(case, answer)) + [
        "Saved: version %s of the complaint acknowledgement is saved as a draft. Nothing was sent and the complaint is "
        "unchanged." % draft["version"],
        "", "Draft complaint acknowledgement. For the complaints manager. Not issued.", "",
        "| # | Rule or point | What the records show | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", "Draft letter, not sent: " + body["acknowledgement"] if body["acknowledgement"] else NO_LETTER]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py read.json                                          prints the question for the model
    # python step.py read.json answer.json                              prints the body of the save
    # python step.py "Prepare the acknowledgement of complaint CMP-9401."  prints the id
    if len(sys.argv) >= 2 and sys.argv[1].endswith(".json"):
        read = checked_read(json.load(open(sys.argv[1], encoding="utf-8")))
        if len(sys.argv) == 3:
            print(json.dumps(save_body(read, check_answer(read, open(sys.argv[2], encoding="utf-8").read())), indent=1))
        else:
            print(question_text(read))
    else:
        print(find_complaint(" ".join(sys.argv[1:])))
