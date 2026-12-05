"""Maintenance Job Debrief Draft, the code steps of the workflow. Plain Python, standard library only.

The company's CMMS does the whole of this job but the picking. The first read gives a finished job's asset, title
and the technician's notes line by line, and two items, each with its closed list: the failure code, from the failure code
list, and the follow-up work, from the lines of the notes. A model picks one choice from each list, with the words of the
notes it rests on. The second read measures each pick against its list and the notes (MD-1, MD-2), sets the parts issued
against the parts planned (MD-3) and the labour booked against the estimate (MD-4), and gives each row with the rule, a
standing in the words of the marks, a sentence and a source with its facts, the headline, who decides, and the proposal
the rules give. So code writes every row.

find_job(message)               the one finished maintenance job the message names, such as MJD-8701
checked_question(question, asked)holds the read of the question to the finished maintenance job asked for and to its closed lists
question_text(question)         the question as the model step is given it: JSON text, and nothing else
answer_of(reply, question)      the model's answer as JSON text for the second read, or a stop
checked_read(case, asked)       holds the read to the finished maintenance job asked for and to the parts the check is written from, or stops
check_rows(case)                the rows of the table: one for each row the system gives, in its order
save_body(case)                 the body of save_debrief_draft: the id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

question is what get_debrief_question returns, case what get_job_debrief_check returns with the answer, and saved what save_debrief_draft returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

IDS = r"(?i)\bMJD-\d+\b(?!-\d)"
AUTHOR = "Maintenance Job Debrief Draft (workflow form)"
NOTHING = "Nothing was saved."
ID_FIELD = "job_id"
MARKS = ("supported", "check the words", "not a choice", "no code", "follow-up noted", "none noted", "as planned", "differs", "within estimate", "over estimate", "cannot tell")
EXCEPTIONS = ("check the words", "not a choice", "no code", "follow-up noted", "differs", "over estimate", "cannot tell")
PROPOSALS = ("for the maintenance planner, a pick is missing or not on its list: write the completion record by hand", "for the maintenance planner, check the words a pick rests on, then the completion record", "for the maintenance planner, no failure code fits the notes: code the work order by hand", "for the maintenance planner, follow-up work noted: confirm the completion record and raise the follow-up", "for the maintenance planner, confirm the completion record or send it back")
PROPOSAL_MARKS = (("not a choice",), ("check the words",), ("no code",), ("follow-up noted",), ())
RULES = ("MD-1", "MD-2", "MD-3", "MD-4", "MD-5")
HEADING = "Draft job debrief. For the maintenance planner. Nothing written to the job's history."
SAVED = "of the job debrief is saved as a draft. No failure code is written to the job's history and no work order is raised."
NOTHING_OPEN = "No row is check the words, not a choice, no code, follow-up noted, differs, over estimate or cannot tell, by the system's measure."
READ_KEYS = ("id", "asset_id", "title", "status", "finished_on", "notes", "parts_planned", "parts_issued", "labour_estimate_hours", "labour_booked", "added_by_the_company")
WORKED_KEYS = ("headline", "check_rows", "standing_by_row", "proposal_the_rules_give", "decides")
ROW_KEYS = ("item", "rule", "standing", "sentence", "source", "facts")

def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_job(message):
    """The one finished maintenance job id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (job_id: MJD-8701 or job_id MJD-8701), in the form as JSON ({"job_id": "MJD-8701"}), or with the field
    again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(IDS, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no finished maintenance job. Give its id, for example MJD-8701. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one finished maintenance job, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def checked_question(question, asked=""):
    """The read of the question, held to the finished maintenance job asked for and to the closed lists the model picks from: each item
    with what is asked and its choices, each item once."""
    question = _loaded(question)
    if not isinstance(question, dict) or not question.get("id") or not isinstance(question.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one finished maintenance job with its question. %s" % NOTHING)
    if asked and question["id"] != asked:
        raise SystemExit("The message names %s and the finished maintenance job that was read is %s. %s" % (asked, question["id"], NOTHING))
    asks = question["added_by_the_company"].get("question")
    items = asks.get("items") if isinstance(asks, dict) else None
    if not isinstance(items, list) or not items:
        raise SystemExit("The read of %s gives no question to pick from. %s" % (question["id"], NOTHING))
    for item in items:
        choices = item.get("choices") if isinstance(item, dict) else None
        if not isinstance(choices, list) or not choices or not item.get("item") or not item.get("ask") or \
                not all(isinstance(c, dict) and c.get("choice") and c.get("means") for c in choices):
            raise SystemExit("The read of %s gives an item without what is asked or without its choices. %s"
                             % (question["id"], NOTHING))
    names = [item["item"] for item in items]
    if len(names) != len(set(names)):
        raise SystemExit("The question of %s asks for one item twice. %s" % (question["id"], NOTHING))
    return question


def question_text(question):
    """The question as the model step is given it: the JSON text of the question the system wrote, and nothing else."""
    return json.dumps(_loaded(question)["added_by_the_company"]["question"], ensure_ascii=False)


def answer_of(reply, question):
    """The model's answer as JSON text for the second read: one pick for each item, each with its choice and the words
    it rests on. The reply may come as JSON text, in a code fence, or as a value with the text under "text". A reply that
    is not one JSON object with a list of picks, an item picked twice, or an item the question does not ask for stops the
    run. A choice on its list is written as the list writes it. Whether a choice is on its list and its words stand in
    the record is measured again by the system, in the second read."""
    items = _loaded(question)["added_by_the_company"]["question"]["items"]
    asked = [item["item"] for item in items]
    lists = {item["item"]: [c["choice"] for c in item["choices"]] for item in items}
    if isinstance(reply, dict) and isinstance(reply.get("text"), str) and "picks" not in reply:
        reply = reply["text"]
    if isinstance(reply, str):
        text = reply.strip()
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
        try:
            reply = json.loads(fenced.group(1) if fenced else text)
        except ValueError:
            raise SystemExit("The model's answer is not one JSON object. %s" % NOTHING)
    picks = reply.get("picks") if isinstance(reply, dict) else None
    if not isinstance(picks, list) or not all(isinstance(p, dict) for p in picks):
        raise SystemExit("The model's answer holds no list of picks. %s" % NOTHING)
    out = []
    for p in picks:
        item, choice = _plain(p.get("item")).lower(), _plain(p.get("choice"))
        listed = [c for c in lists.get(item, []) if c.lower() == choice.lower()]
        out.append({"item": item, "choice": listed[0] if listed else choice, "quote": _plain(p.get("quote"))})
    names = [p["item"] for p in out]
    twice = sorted(set(i for i in names if names.count(i) > 1))
    if twice:
        raise SystemExit("The model's answer picks for %s more than once. %s" % (_and(twice), NOTHING))
    other = [i for i in names if i not in asked]
    if other:
        raise SystemExit("The model's answer picks for %s, which the question does not ask for. %s"
                         % (_and([i or "an item without a name" for i in other]), NOTHING))
    return json.dumps({"picks": out}, ensure_ascii=False)

def _worked(case):
    return case["added_by_the_company"]


def _rows(case):
    return _worked(case)["check_rows"]


def _row_faults(case):
    """Each standing held to the facts beside it: a pick off its list is not a choice, none is no code or none noted, a
    pick whose words are not where it says is check the words, and otherwise supported or follow-up noted; a part
    issued in the quantity planned is as planned, and otherwise differs; labour up to a quarter over the estimate is
    within estimate, more is over estimate, and with no hours booked it cannot be told."""
    faults = []
    for r in _rows(case):
        f, point, standing = r["facts"], r["item"], r["standing"]
        if point in ("failure code", "follow-up work"):
            if not f.get("on_list"):
                want = "not a choice"
            elif f.get("choice") == "none":
                want = "no code" if point == "failure code" else "none noted"
            elif not f.get("words_found"):
                want = "check the words"
            else:
                want = "supported" if point == "failure code" else "follow-up noted"
        elif point == "parts" or point.startswith("part "):
            want = "as planned" if f.get("planned") == f.get("issued") else "differs"
        elif point == "labour":
            if f.get("booked_hours") is None:
                want = "cannot tell"
            else:
                over = round(f["booked_hours"] * 4, 6) > round(f["estimate_hours"] * 5, 6)
                want = "over estimate" if over else "within estimate"
        else:
            faults.append("the row %s is not one a job debrief gives" % point)
            continue
        if standing != want:
            faults.append("the %s is %s and its facts give %s" % (point, standing, want))
    if not faults and [r["item"] for r in _rows(case)][:2] != ["failure code", "follow-up work"]:
        faults.append("the first two rows are not the failure code and the follow-up work")
    return faults


def _proposal(case):
    """The first of the proposals of the instructions that holds: the first whose marks a row has, else the last."""
    marks = [r["standing"] for r in _rows(case)]
    for proposal, wanted in zip(PROPOSALS, PROPOSAL_MARKS):
        if not wanted or set(wanted) & set(marks):
            return proposal
    return PROPOSALS[-1]


def checked_read(case, asked=""):
    """The read of the finished maintenance job with its check worked out, held to the finished maintenance job asked for and to the parts the check is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_company"), dict):
        raise SystemExit("The read of the finished maintenance job did not come back as one finished maintenance job with its check. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the finished maintenance job that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["check_rows"]:
        raise SystemExit("The CMMS gives no row for %s, so there is nothing to check. %s" % (case["id"], NOTHING))
    faults = []
    for r in worked["check_rows"]:
        lacks = [k for k in ROW_KEYS if k not in r] if isinstance(r, dict) else list(ROW_KEYS)
        if lacks:
            faults.append("a row lacks %s" % ", ".join(lacks))
        elif r["standing"] not in MARKS:
            faults.append('the row %s has the standing "%s", which is not one of: %s' % (r["item"], r["standing"], ", ".join(MARKS)))
        elif not _plain(r["item"]) or not _plain(r["sentence"]) or not _plain(r["source"]):
            faults.append("a row of %s has no point, sentence or source" % r["rule"])
        elif r["rule"] not in RULES:
            faults.append("the row %s turns on %s, which is not one of the rules %s" % (r["item"], r["rule"], ", ".join(RULES)))
    if not faults and len({r["item"] for r in worked["check_rows"]}) != len(worked["check_rows"]):
        faults.append("two rows have the same point")
    if not faults and worked["standing_by_row"] != {r["item"]: r["standing"] for r in worked["check_rows"]}:
        faults.append("the standing of each row is not the standing the read gives by row")
    if not faults:
        faults += _row_faults(case)
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks of the rows give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def check_rows(case):
    """One row for each row the system gives, in its order. The Point is the system's item, what the records show is the
    system's sentence whole, the Rule and the Source are the system's, and the mark is its standing."""
    return [{"point": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]) or "-",
             "source": _plain(r["source"]) or "-", "mark": r["standing"]} for r in _rows(case)]


def summary_lines(case):
    """Three lines; the Saved line is the fourth and is written once the system has said the draft was saved. The first
    is the system's headline, the second names each row to look at by its point, its rule and its mark, and the third is
    the system's sentence on who decides."""
    worked = _worked(case)
    looks = ["%s (%s): %s" % (r["item"], r["rule"], r["standing"]) for r in _rows(case) if r["standing"] in EXCEPTIONS]
    return [_plain(worked["headline"]), "To look at: %s." % "; ".join(looks) if looks else NOTHING_OPEN,
            _plain(worked["decides"])]


def save_body(case):
    """The fields of save_debrief_draft, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {ID_FIELD: case["id"], "rows": check_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The CMMS did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", ID_FIELD)}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR \
            or draft.get(ID_FIELD, case["id"]) != case["id"]:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the job debriefs saved on it before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "",
        "| # | Point | What the records show | Rule | Source | Mark |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["point"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json            prints the body of the save
    # python step.py "Draft the debrief of finished maintenance job MJD-8701."   prints the id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_job(" ".join(sys.argv[1:])))
