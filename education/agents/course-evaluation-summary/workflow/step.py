"""Course Evaluation Summary, the code steps of the workflow. Plain Python, standard library only.

The university's records system already does nearly all of this job. One read of a course evaluation gives the
evaluation as held and what the system worked out: the facts the reply opens with, one measure for each rule CE-1 to
CE-5 of the evaluation policy with its title, a standing in the words of the marks, a sentence with every count, rate
and mean and a source, the comment themes ET-1 to ET-6, and the comments that may be summarised. So code writes the
row of each rule and every line of the Summary from those fields and sentences.

What only a reader can give is one thing: the theme of each comment, which is the students' own words. The model step
gives each comment that may be summarised one theme, the theme of its first sentence, and copies words from that
sentence letter for letter. Code holds the answer to the comments and writes the row of each theme.

find_evaluation(message)              the one evaluation id the message names, such as CEV-5801
checked_read(case, asked)             holds the read to the evaluation asked for and to the parts the reply is written from, or stops
prepare(case)                         builds the question the model answers: the themes and the comments to summarise
check_answer(case, answer)            holds the model's answer to the comments, or stops
table_rows(case, judged)              the row of each rule, in the system's order, then the row of each theme
save_body(case, judged)               the body of save_course_evaluation_summary: the id, rows, proposal, summary, author
render_reply(case, judged, saved)     the reply, in the shape the agent's instructions set

case is what get_course_evaluation_review returns, answer what the model step returns and saved what
save_course_evaluation_summary returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.
"""
import json
import re
import sys

ID_PATTERN = '(?i)\\bCEV-\\d+\\b'
AUTHOR = 'Course Evaluation Summary (workflow form)'
NOTHING = 'Nothing was saved.'
MARKS = ('reported', 'read with care', 'withheld', 'to the quality officer', 'rules silent', 'does not apply', 'raised', 'not raised')
RULES = ('CE-1', 'CE-2', 'CE-3', 'CE-4', 'CE-5')
ALLOWED = {'CE-1': ('reported', 'withheld'), 'CE-2': ('reported', 'read with care', 'withheld'), 'CE-3': ('reported', 'withheld'), 'CE-4': ('to the quality officer', 'does not apply', 'withheld'), 'CE-5': ('rules silent', 'does not apply')}
THEMES = ('ET-1', 'ET-2', 'ET-3', 'ET-4', 'ET-5', 'ET-6')
NO_THEME = 'none'
QUOTE_LIMIT = 200
OPEN_MARKS = ('read with care', 'withheld', 'to the quality officer', 'rules silent')
SETTLE = {'rules silent': 'where the policy holds nothing for the case', 'to the quality officer': 'the comments that name a person'}
PROPOSALS = (('rules silent', 'for the quality officer, the rules do not cover it'), ('to the quality officer', 'for the quality officer, a comment that names a person'), ('withheld', 'for the quality officer, too few responses to report'), ('read with care', 'for the module leader, results to read with care'))
OTHERWISE = 'for the module leader, the summary is ready to read'
WORKED_KEYS = ('day_of_the_review', 'facts', 'measures', 'standing_by_item', 'themes', 'comments_to_theme')
MEASURE_KEYS = ('item', 'title', 'standing', 'sentence', 'source')
TEXT_KEYS = ('text', 'result', 'output', 'content', 'response')
ALL_CLEAR = 'Every rule of the policy is reported or does not apply.'
DECIDES = 'The module leader decides what changes in the module and the quality officer decides what the policy does not settle. This summary publishes nothing and contacts no one.'
UNCHANGED = 'The evaluation is unchanged; nothing is published and no one is contacted.'
HEADING = 'Draft course evaluation summary. For the module leader and the quality officer. Not issued.'
COLUMNS = ('Rule or theme', 'What the evaluation shows')
WITHHELD_ROW = 'The comments are withheld under CE-1.'
NOT_RAISED_ROW = 'No comment raises it.'


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_evaluation(message):
    """The one evaluation id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (evaluation_id: CEV-5801 or evaluation_id CEV-5801), in the form as JSON ({"evaluation_id": "CEV-5801"}), or
    with the field again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(ID_PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no evaluation. Give the evaluation's id, for example CEV-5801. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one evaluation, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_university"]["measures"]


def _withheld(case):
    return case["added_by_the_university"]["standing_by_item"].get("CE-1") == "withheld"


def checked_read(case, asked=""):
    """The read of the case, held to the evaluation asked for and to the parts the reply is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_university"), dict):
        raise SystemExit("The read did not come back as one evaluation with its measures. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the evaluation that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_university"]
    missing = [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the reply is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    for m in _measures(case):
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["item"], m["standing"], ", ".join(MARKS)))
        elif m["item"] in ALLOWED and m["standing"] not in ALLOWED[m["item"]]:
            faults.append('%s has the standing "%s", which that rule does not give' % (m["item"], m["standing"]))
        elif not _plain(m["sentence"]) or not _plain(m["title"]):
            faults.append("%s has no sentence or no title" % m["item"])
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    items = [m["item"] for m in _measures(case)]
    if items != list(RULES):
        raise SystemExit("The read of %s does not agree with itself: the measures are %s and the rules are %s, each once, in "
                         "order. %s" % (case["id"], "; ".join(items) or "none", ", ".join(RULES), NOTHING))
    if worked["standing_by_item"] != {m["item"]: m["standing"] for m in _measures(case)}:
        raise SystemExit("The read of %s does not agree with itself: the standings by item are not the standings of the "
                         "measures. %s" % (case["id"], NOTHING))
    if [t.get("id") for t in worked["themes"]] != list(THEMES):
        raise SystemExit("The read of %s does not agree with itself: the themes are not %s, each once, in order. %s"
                         % (case["id"], ", ".join(THEMES), NOTHING))
    if _withheld(case) and worked["comments_to_theme"]:
        raise SystemExit("The read of %s does not agree with itself: CE-1 is withheld and it still gives comments to "
                         "summarise. %s" % (case["id"], NOTHING))
    return case


def prepare(case, asked=""):
    """Check the read, then build what the model is given: the evaluation's id, the themes with their ids, titles and
    words, and the comments to summarise with their ids and the students' words. It is given nothing else: no count,
    no score and no comment that names a person."""
    case = checked_read(case, asked)
    worked = case["added_by_the_university"]
    return {"evaluation_id": case["id"],
            "themes": [{"id": t["id"], "title": t["title"], "words": t.get("words", "")} for t in worked["themes"]],
            "comments": [{"id": c["id"], "text": c["text"]} for c in worked["comments_to_theme"]]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "comments" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("comments"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list of comments. %s" % NOTHING)
    return answer


def first_sentence(text):
    """The comment's first sentence: up to the first full stop, question mark or exclamation mark that ends a word."""
    text = _plain(text)
    found = re.match(r".*?[.!?](?=\s|$)", text)
    return found.group(0) if found else text


def check_answer(case, answer):
    """Hold the model's answer to the comments that were given: the evaluation is the one read, every comment is given
    once and no other, each theme is one of the list or none, and the words are in the comment's first sentence, letter
    for letter. Any fault stops the run. Gives {comment id: (theme, words)}."""
    case = checked_read(case)
    answer = parse_answer(answer)
    given = {c["id"]: c["text"] for c in case["added_by_the_university"]["comments_to_theme"]}
    faults, judged = [], {}
    if answer.get("evaluation_id") != case["id"]:
        faults.append("it names evaluation %s and the evaluation read is %s" % (answer.get("evaluation_id"), case["id"]))
    for item in answer["comments"]:
        cid = item.get("comment_id") if isinstance(item, dict) else None
        theme, words = (item.get("theme"), _plain(item.get("words")).strip('"')) if isinstance(item, dict) else (None, "")
        if cid not in given:
            faults.append("it gives %s, which is not a comment to summarise" % cid)
        elif cid in judged:
            faults.append("it gives %s twice" % cid)
        elif theme not in THEMES + (NO_THEME,):
            faults.append('it gives %s the theme "%s", which is not one of: %s' % (cid, theme, ", ".join(THEMES + (NO_THEME,))))
        elif len(words) < 3 or len(words) > QUOTE_LIMIT:
            faults.append("it quotes fewer than 3 or more than %d characters for %s" % (QUOTE_LIMIT, cid))
        elif words not in first_sentence(given[cid]):
            faults.append("it quotes words for %s that its first sentence does not hold letter for letter" % cid)
        else:
            judged[cid] = (theme, words)
    left = [cid for cid in given if cid not in judged and not any(f for f in faults if cid in f)]
    if left:
        faults.append("it gives no theme for %s" % _and(left))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {cid: judged[cid] for cid in given}


def proposal(case):
    """The proposal: the first of the instructions' list whose mark a row of a rule holds, else the last."""
    standings = [m["standing"] for m in _measures(case)]
    for mark, words in PROPOSALS:
        if mark in standings:
            return words
    return OTHERWISE


def _theme_row(item, cids, judged):
    if not cids:
        return {"item": item, "what_the_records_show": NOT_RAISED_ROW, "source": "-", "mark": "not raised"}
    said = '; '.join('%s "%s"' % (cid, judged[cid][1]) for cid in cids)
    return {"item": item, "what_the_records_show": _plain(said), "source": ", ".join(cids), "mark": "raised"}


def table_rows(case, judged):
    """One row for each rule, in the system's order, with the system's sentence whole, its source and its standing.
    Then one row for each theme ET-1 to ET-6, with the comments the model gave it, and a last row for comments that fit
    no theme where there are any."""
    rows = [{"item": _plain("%s %s" % (m["item"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]
    for t in case["added_by_the_university"]["themes"]:
        item = _plain("%s %s" % (t["id"], t["title"]))
        if _withheld(case):
            rows.append({"item": item, "what_the_records_show": WITHHELD_ROW, "source": "-", "mark": "withheld"})
        else:
            rows.append(_theme_row(item, [c for c, (th, _) in judged.items() if th == t["id"]], judged))
    none = [c for c, (th, _) in judged.items() if th == NO_THEME]
    if none:
        rows.append(_theme_row("No theme fits", none, judged))
    return rows


def summary_lines(case, judged):
    """At most five lines; the Saved line is written once the system has said the draft was saved."""
    worked = case["added_by_the_university"]
    lines = ["%s: %s." % (case["id"], "; ".join("%s %s" % (f["label"], f["value"]) for f in worked["facts"]))]
    said = ["%s %s: %s" % (m["item"], m["standing"], _plain(m["sentence"])) for m in _measures(case)
            if m["standing"] in OPEN_MARKS]
    lines.append(" ".join(said) if said else ALL_CLEAR)
    if _withheld(case):
        lines.append(WITHHELD_ROW)
    else:
        raised = ["%s %s" % (t["id"], t["title"]) for t in worked["themes"] if any(th == t["id"] for th, _ in judged.values())]
        lines.append("Themes the comments raise: %s." % "; ".join(raised) if raised else "No comment to summarise raises a theme.")
    settle = ["%s, %s" % (m["item"], SETTLE[m["standing"]]) for m in _measures(case) if m["standing"] in SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case, judged):
    """The fields of save_course_evaluation_summary, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"evaluation_id": case["id"], "rows": table_rows(case, judged), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case, judged)), "drafted_by": AUTHOR}


def render_reply(case, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The records system did not say that the evaluation summary of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved evaluation summary of %s, version %s, does not hold the evaluation summary that was built. "
                         "No reply was written. Read the drafts saved on the evaluation before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, judged) + [
        "Saved: version %s of the evaluation summary is saved as a draft. %s" % (draft["version"], UNCHANGED),
        "", HEADING, "",
        "| # | %s | %s | Source | Mark |" % COLUMNS,
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json answer.json          prints the body of the save
    # python step.py "Summarise course evaluation CEV-5801."   prints the evaluation id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        case = json.load(open(sys.argv[1], encoding="utf-8"))
        answer = open(sys.argv[2], encoding="utf-8").read()
        print(json.dumps(save_body(case, check_answer(case, answer)), indent=1))
    else:
        print(find_evaluation(" ".join(sys.argv[1:])))
