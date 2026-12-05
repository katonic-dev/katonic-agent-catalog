"""Licensed Premises Complaint Review, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system holds a premises licence for the sale of alcohol and recorded music: the premises, the
hours, the numbered conditions with the words the licensing team files a complaint under each by, and the residents'
complaints about the premises, each with the day it was received and the text the resident sent, or none where no text
is held. What it cannot do is read the complaints: which complaint bears on which condition. That is the one model step.
Code holds the model's answer to the licence (every complaint with text answered, a condition on the licence or none, a
quote in the complaint's text that holds a word the condition is filed under, a complaint set apart that holds no such
word, and a complaint that holds the words of two conditions given under both), prints each whole sentence, and writes
every row, the proposal and every line of the summary.

find_licence_id(message)                 the one licence id in the message
checked_read(case, asked_for)            holds the read to the licence asked for, or stops
question(case)                           the question for the model: the conditions and the complaints with text, as JSON
parse_answer(answer)                     the model's answer as a dict
check_answer(case, answer)               holds the answer to the licence, or stops; gives each reading with its sentence
review_rows(case, checked)               the rows of the table: the licence, each condition, set apart, each with no text
proposal(case, checked)                  the one proposal, by the first rule of the instructions that holds
save_body(case, checked)                 the arguments of save_complaint_review
render_reply(case, checked, saved)       the reply, in the shape the agent's instructions set

case is what get_premises_complaints returns, answer what the model step gives and saved what save_complaint_review
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

LICENCE_ID = r"\bPLN-\d{4}\b"
AUTHOR = "Licensed Premises Complaint Review (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft complaint review. For the licensing officer. No breach is found and the licence is unchanged."
NO_TEXT = "for the licensing officer, complaints have no text held: get them before the file is read"
BESIDE = ("for the licensing officer, complaints bear on the licence's conditions: read each beside its condition before "
          "any step is decided")
SET_APART = ("for the licensing officer, no complaint bears on a condition of the licence: the complaints are set apart")
END_MARKS = " .,;:!?\"'“”‘’"
READ_KEYS = ("id", "premises_name", "hours", "conditions", "complaints", "added_by_the_authority")
WORKED_KEYS = ("case_line", "for_whom", "sentence")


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


def find_licence_id(message):
    """The one licence id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(LICENCE_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one premises licence by its id, for example PLN-5901. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the licence, held to the licence asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the premises licence did not come back as one licence. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the licence that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s"
                         % (case["id"], ", ".join(missing), NOTHING))
    if not case["conditions"]:
        raise SystemExit("The read of %s gives no condition of the licence. %s" % (case["id"], NOTHING))
    return case


def _held(case):
    """The complaints whose text is held, in the order of the read."""
    return [c for c in case["complaints"] if c.get("text")]


def question(case):
    """What the model is given: the licence's id, each condition by number and text, and each complaint with text by id
    and text. Not the words each condition is filed under: code holds the answer to those."""
    case = _loaded(case)
    return {"licence_id": case["id"], "premises": _plain(case["premises_name"]),
            "conditions": [{"number": c["number"], "text": _plain(c["text"])} for c in case["conditions"]],
            "complaints": [{"id": c["id"], "text": _plain(c["text"])} for c in _held(case)]}


def parse_answer(answer):
    """The model's answer as a dict: given as a dict, as JSON text (with or without a code fence), or as a dict that
    holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
        try:
            answer = json.loads(text)
        except ValueError:
            raise SystemExit("The reading of the complaints is not one JSON object, so nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("The reading of the complaints is not one JSON object, so nothing was saved.")
    return answer


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _sentences(text):
    """The text as its sentences, each with where it starts and ends in the text as one line."""
    text, out, start = _plain(text), [], 0
    for found in re.finditer(r"[.!?](?=\s|$)", text):
        out.append((start, found.end(), text[start:found.end()].strip()))
        start = found.end() + 1
    if start < len(text):
        out.append((start, len(text), text[start:].strip()))
    return out


def whole_sentence(text, quote):
    """The whole sentence of the text that holds the quote, or the sentences it runs across; None when the quote is not in
    the text. A quote is compared with the end marks at either end stripped."""
    text, bare = _plain(text), _bare(quote)
    at = text.find(bare) if bare else -1
    if at < 0:
        return None
    return " ".join(s for start, end, s in _sentences(text) if start < at + len(bare) and end > at)


def _holds_a_word(text, words):
    return any(re.search(r"\b%s\b" % re.escape(w), text, re.I) for w in words)


def check_answer(case, answer):
    """The model's answer held to the licence: the licence is the one read; every reading names a complaint whose text is
    held, and a condition on the licence or none; a quote under a condition is in the complaint's text and holds a word
    the condition is filed under; a complaint and a condition are given together once; none is not given beside a
    condition; every complaint with text is answered; a complaint set apart holds no word of any condition; and a
    complaint that holds the words of a condition is given under it. Gives each reading with its whole sentence, in the
    order of the complaints and the conditions. Any fault stops the run before the save."""
    case, answer = _loaded(case), parse_answer(answer)
    held = {c["id"]: c for c in _held(case)}
    no_text = {c["id"] for c in case["complaints"] if not c.get("text")}
    conditions = {c["number"]: c for c in case["conditions"]}
    faults, kept, seen, touched = [], [], set(), set()
    if _bare(answer.get("licence_id")) != case["id"]:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("licence_id")) or "no licence", case["id"]))
    given = answer.get("readings")
    if not isinstance(given, list):
        faults.append("the answer must give the readings as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        cid = _bare(item.get("complaint")).upper()
        said = _bare(item.get("condition")).lower()
        if cid in no_text:
            faults.append("%s has no text held, so nothing can be read from it" % cid)
            continue
        if cid not in held:
            faults.append("%s is not a complaint about %s" % (cid or "a complaint with no id", case["id"]))
            continue
        touched.add(cid)
        if said == "none" or item.get("condition") is None:
            number = None
        else:
            try:
                number = int(said)
            except ValueError:
                number = -1
            if number not in conditions:
                faults.append("condition %s is not on %s" % (_plain(item.get("condition")) or "with no number", case["id"]))
                continue
        if (cid, number) in seen:
            faults.append("%s is given %s twice" % (cid, "as set apart" if number is None else "under condition %d" % number))
            continue
        text = held[cid]["text"]
        if number is None:
            seen.add((cid, None))
            kept.append({"complaint": cid, "condition": None, "sentence": _plain(text)})
            continue
        sentence = whole_sentence(text, item.get("quote"))
        if not sentence:
            faults.append("the quote given for %s under condition %d is not in its text" % (cid, number))
            continue
        if not _holds_a_word(_bare(item.get("quote")), conditions[number]["words"]):
            faults.append("the quote given for %s under condition %d holds no word the condition is filed under"
                          % (cid, number))
            continue
        seen.add((cid, number))
        kept.append({"complaint": cid, "condition": number, "sentence": sentence})
    for cid, c in held.items():
        under = {k["condition"] for k in kept if k["complaint"] == cid}
        if cid not in touched:
            faults.append("%s has text held and is not answered" % cid)
            continue
        if None in under and len(under) > 1:
            faults.append("%s is set apart and given under a condition" % cid)
            continue
        for n, cond in sorted(conditions.items()):
            if _holds_a_word(c["text"], cond["words"]) and n not in under:
                faults.append("%s holds words condition %d is filed under and is not given under it" % (cid, n))
    if faults:
        raise SystemExit("The reading of the complaints about %s was refused, so nothing was saved: %s."
                         % (case["id"], "; ".join(faults)))
    order = {c["id"]: i for i, c in enumerate(case["complaints"])}
    kept.sort(key=lambda k: (order[k["complaint"]], k["condition"] or 0))
    return {"readings": kept}


def _complaint(case, cid):
    return next(c for c in case["complaints"] if c["id"] == cid)


def _received(case, cid):
    return "%s, received %s" % (cid, _complaint(case, cid)["received_on_words"])


def review_rows(case, checked):
    """Every row of the table: the licence, each condition in order, the complaints set apart (where any are), then each
    complaint with no text held."""
    worked = case["added_by_the_authority"]
    readings = checked["readings"]
    rows = [{"part": "The licence", "what_the_records_show": _cell("%s Hours: %s. %s" % (
        _sentence(worked["case_line"]), _plain(case["hours"]), _sentence(worked["sentence"]))), "source": case["id"],
        "standing": "on file"}]
    for cond in case["conditions"]:
        beside = [r for r in readings if r["condition"] == cond["number"]]
        if beside:
            text = '"%s" Beside it: %s' % (_plain(cond["text"]), " ".join(
                '%s: "%s"' % (_received(case, r["complaint"]), r["sentence"]) for r in beside))
            source, standing = "; ".join(r["complaint"] for r in beside), "complaints beside it"
        else:
            text = '"%s" No complaint bears on this condition.' % _plain(cond["text"])
            source, standing = case["id"], "none beside it"
        rows.append({"part": "Condition %d" % cond["number"], "what_the_records_show": _cell(text), "source": source,
                     "standing": standing})
    apart = [r for r in readings if r["condition"] is None]
    if apart:
        rows.append({"part": "Set apart", "what_the_records_show": _cell("Bears on no condition of the licence: " + " ".join(
            '%s: "%s"' % (_received(case, r["complaint"]), r["sentence"]) for r in apart)),
            "source": "; ".join(r["complaint"] for r in apart), "standing": "set apart"})
    for c in case["complaints"]:
        if not c.get("text"):
            rows.append({"part": c["id"], "what_the_records_show": _cell(
                "Received %s. No text of the complaint is held." % c["received_on_words"]), "source": c["id"],
                "standing": "no text"})
    return rows


def proposal(case, checked):
    """The first of the instructions' three proposals that holds."""
    standings = {r["standing"] for r in review_rows(case, checked)}
    if "no text" in standings:
        return NO_TEXT
    if "complaints beside it" in standings:
        return BESIDE
    return SET_APART


def summary_lines(case, checked):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    readings = checked["readings"]
    beside = len({r["complaint"] for r in readings if r["condition"] is not None})
    apart = len({r["complaint"] for r in readings if r["condition"] is None})
    missing = sum(1 for c in case["complaints"] if not c.get("text"))
    n = len(case["complaints"])
    found = ("Read: %d complaint%s, %d bearing on a condition, %d set apart, %d with no text held."
             % (n, "" if n == 1 else "s", beside, apart, missing))
    decides = {NO_TEXT: "The licensing officer gets the text of each complaint taken with none before the file is read.",
               BESIDE: "The licensing officer reads each complaint beside its condition and decides whether any step "
                       "is taken.",
               SET_APART: "The licensing officer decides whether the complaints set apart go to another team."}
    lines = [_sentence(worked["case_line"]), _sentence(worked["sentence"]), found, decides[proposal(case, checked)]]
    return [_plain(line) for line in lines]


def save_body(case, checked):
    """The arguments of save_complaint_review: the licence's id, which the tool puts in the path, then each field of the
    body by itself."""
    case = _loaded(case)
    return {"licence_id": case["id"], "rows": review_rows(case, checked), "proposal": proposal(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "drafted_by": AUTHOR}


def render_reply(case, checked, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the complaint review of %s was saved. No reply was "
                         "written. %s" % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("licence_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved complaint review of %s, version %s, does not hold the review that was built. No reply "
                         "was written. Read the drafts on the licence before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, checked) + [
        "Saved: version %s of the review is saved as a draft. No breach is found, and the licence is unchanged."
        % draft["version"], "", HEADING, "",
        "| # | Part | What the records show | Source | Standing |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], r["source"], r["standing"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json answer.json                  prints the arguments of the save
    # py step.py "a message that names PLN-5901"        prints the licence's id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        case = checked_read(json.load(open(sys.argv[1], encoding="utf-8")))
        answer = json.load(open(sys.argv[2], encoding="utf-8"))
        print(json.dumps(save_body(case, check_answer(case, answer)), indent=1))
    else:
        print(find_licence_id(" ".join(sys.argv[1:])))
