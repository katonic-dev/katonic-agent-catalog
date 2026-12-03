"""Public Consultation Summary, the code steps of the workflow. Plain Python, standard library only.

The authority's council system holds a consultation's themes and its responses, and says which responses count (received
on or before the closing day) and which came late. What it cannot do is read what people wrote: which of the themes each
response raises. That is the one model step. Code holds the model's answer to the responses (every counted response
answered once, every theme one of the list, every quote in that response), prints the whole sentence that holds a quote,
counts each theme, and writes every row, the proposal and every line of the summary.

find_consultation_id(message)            the one consultation id in the message
checked_read(case, asked_for)            holds the read to the consultation asked for, or stops
question(case)                           the question for the model: the themes and the counted responses, as JSON text
parse_answer(answer)                     the model's answer as a dict
check_answer(case, answer)               holds the answer to the responses, or stops; gives each response's themes
summary_rows(case, checked)              the rows of the table: each theme with its count, then no theme, then late
proposal(case, checked)                  the one proposal, by the first rule of the instructions that holds
save_body(case, checked)                 the arguments of save_consultation_summary
render_reply(case, checked, saved)       the reply, in the shape the agent's instructions set

case is what get_consultation_for_summary returns, answer what the model step gives and saved what
save_consultation_summary returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.
"""
import json
import re
import sys

CONSULTATION_ID = r"\bCST-\d{4}\b"
AUTHOR = "Public Consultation Summary (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft consultation summary. For the engagement lead. Not published."
READY = "for the engagement lead, the summary is ready to report"
LATE = "for the engagement lead, late responses are left out of the counts"
NO_THEME = "for the engagement lead, responses fit no theme on the list"
OPEN = "for the engagement lead, the consultation is still open: the counts are not final"
END_MARKS = " .,;:!?\"'“”‘’"
READ_KEYS = ("id", "title", "question", "run_by", "themes", "added_by_the_authority")
WORKED_KEYS = ("is_open", "state_sentence", "counted_responses", "late_responses", "late_sentence")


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


def find_consultation_id(message):
    """The one consultation id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(CONSULTATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one consultation by its id, for example CST-4401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the consultation for its summary, held to the consultation asked for and to the parts the summary is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the consultation did not come back as one consultation. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the consultation that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the summary is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not case["themes"]:
        raise SystemExit("The consultation %s has no themes to count responses under. %s" % (case["id"], NOTHING))
    return case


def question(case):
    """What the model is given: the consultation's id, its question, its themes and the responses that count."""
    case = _loaded(case)
    return {"consultation_id": case["id"], "question": _plain(case["question"]),
            "themes": [{"id": t["id"], "theme": t["theme"]} for t in case["themes"]],
            "responses": [{"id": r["id"], "text": _plain(r["text"])} for r in case["added_by_the_authority"]["counted_responses"]]}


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
            raise SystemExit("The reading of the responses is not one JSON object, so nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("The reading of the responses is not one JSON object, so nothing was saved.")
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


def check_answer(case, answer):
    """The model's answer held to the responses: the consultation is the one read, every counted response is answered
    once and no other, every theme is one of the list and named once for a response, and every quote is in that response.
    Gives, for each counted response in order, its themes with the whole sentence that holds each quote. Any fault stops
    the run before the save."""
    case, answer = _loaded(case), parse_answer(answer)
    worked = case["added_by_the_authority"]
    counted = {r["id"]: r for r in worked["counted_responses"]}
    themes = [t["id"] for t in case["themes"]]
    faults, seen = [], {}
    if _bare(answer.get("consultation_id")) != case["id"]:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("consultation_id")) or "no consultation", case["id"]))
    given = answer.get("responses")
    if not isinstance(given, list):
        faults.append("the answer must give the responses as a list")
        given = []
    for item in given:
        rid = _bare(item.get("response_id") if isinstance(item, dict) else "").upper()
        if rid not in counted:
            faults.append("%s is not a response that counts" % (rid or "a response with no id"))
            continue
        if rid in seen:
            faults.append("%s is answered twice" % rid)
            continue
        named, kept = set(), []
        for t in item.get("themes") if isinstance(item.get("themes"), list) else [None]:
            tid = _bare(t.get("theme") if isinstance(t, dict) else "").upper()
            if tid not in themes:
                faults.append("%s gives %s, which is not a theme of the list" % (rid, tid or "a theme with no id"))
                continue
            if tid in named:
                faults.append("%s gives %s twice" % (rid, tid))
                continue
            held = whole_sentence(counted[rid]["text"], t.get("quote") or "")
            if not held:
                faults.append("the quote for %s in %s is not in that response" % (tid, rid))
                continue
            named.add(tid)
            kept.append({"theme": tid, "sentence": held})
        seen[rid] = sorted(kept, key=lambda k: themes.index(k["theme"]))
    faults += ["%s is not answered" % rid for rid in counted if rid not in seen and not faults]
    if faults:
        raise SystemExit("The reading of the responses to %s was refused, so nothing was saved: %s."
                         % (case["id"], "; ".join(faults)))
    return {"responses": [{"response_id": rid, "themes": seen[rid]} for rid in counted]}


def summary_rows(case, checked):
    """Every row of the table: each theme in the list's order with the count of counted responses that raise it, their
    ids and the whole sentence of the first of them; then the responses on no theme with the first sentence of the first;
    then the responses that came late, which are not counted."""
    worked = case["added_by_the_authority"]
    rows = []
    for t in case["themes"]:
        hits = [(r["response_id"], next(x["sentence"] for x in r["themes"] if x["theme"] == t["id"]))
                for r in checked["responses"] if any(x["theme"] == t["id"] for x in r["themes"])]
        rows.append({"theme": _plain("%s %s" % (t["id"], t["theme"])), "count": len(hits),
                     "responses": ", ".join(h[0] for h in hits) or "-",
                     "example": _cell('%s: "%s"' % hits[0]) if hits else "-"})
    texts = {r["id"]: r["text"] for r in worked["counted_responses"]}
    none = [r["response_id"] for r in checked["responses"] if not r["themes"]]
    if none:
        rows.append({"theme": "On no theme", "count": len(none), "responses": ", ".join(none),
                     "example": _cell('%s: "%s"' % (none[0], _sentences(texts[none[0]])[0][2]))})
    late = [r["id"] for r in worked["late_responses"]]
    if late:
        rows.append({"theme": "Received after the close, not counted", "count": len(late), "responses": ", ".join(late),
                     "example": "-"})
    return rows


def proposal(case, checked):
    """The first of the instructions' four proposals that holds."""
    worked = case["added_by_the_authority"]
    if worked["is_open"]:
        return OPEN
    if any(not r["themes"] for r in checked["responses"]):
        return NO_THEME
    if worked["late_responses"]:
        return LATE
    return READY


def summary_lines(case, checked):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    rows = summary_rows(case, checked)
    counts = "; ".join("%s %d" % (r["theme"].split()[0], r["count"]) for r in rows[:len(case["themes"])])
    none = [r for r in rows if r["theme"] == "On no theme"]
    lines = ["%s: %s, run by %s. Question: %s" % (case["id"], _plain(case["title"]).rstrip("."), case["run_by"],
                                                 _plain(case["question"])),
             _sentence(worked["state_sentence"]),
             "Counts: %s.%s" % (counts, " On no theme: %d." % none[0]["count"] if none else "")]
    if worked["late_responses"]:
        lines.append(_sentence(worked["late_sentence"]))
    decides = {READY: "The engagement lead decides how the result is reported.",
               LATE: "The engagement lead decides whether the late responses are reported apart.",
               NO_THEME: "The engagement lead decides whether the theme list needs a new theme.",
               OPEN: "The engagement lead reports the result once the consultation has closed."}
    lines.append(decides[proposal(case, checked)])
    return [_plain(line) for line in lines]


def save_body(case, checked):
    """The arguments of save_consultation_summary: the consultation's id, which the tool puts in the path, then each field
    of the body by itself."""
    case = _loaded(case)
    return {"consultation_id": case["id"], "rows": summary_rows(case, checked), "proposal": proposal(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "drafted_by": AUTHOR}


def render_reply(case, checked, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The council system did not say that the summary of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("consultation_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved summary of %s, version %s, does not hold the summary that was built. No reply was "
                         "written. Read the summaries on the consultation before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, checked) + [
        "Saved: version %s of the summary is saved as a draft. The consultation is unchanged and nothing was published."
        % draft["version"], "", HEADING, "", "| # | Theme | Count | Responses | Example |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %d | %s | %s |" % (n, r["theme"], r["count"], r["responses"], r["example"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json answer.json                  prints the arguments of the save
    # py step.py "a message that names CST-4401"        prints the consultation id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        case = checked_read(json.load(open(sys.argv[1], encoding="utf-8")))
        answer = json.load(open(sys.argv[2], encoding="utf-8"))
        print(json.dumps(save_body(case, check_answer(case, answer)), indent=1))
    else:
        print(find_consultation_id(" ".join(sys.argv[1:])))
