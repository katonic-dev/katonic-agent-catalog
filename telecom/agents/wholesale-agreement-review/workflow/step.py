"""Wholesale Agreement Review, the fixed steps as plain Python: the logic of the four Code steps of workflow/README.md.

Standard library only. Each Code step of the workflow holds the functions it needs from this file, unchanged, and a test next to
the simulated operator (demo-operator/tests/test_workflow_steps_wholesale_agreement_review.py) holds each code-step text to this
file and plays the model's part with right and wrong answers.

The wholesale system compares no wording. It gives the agreement whole, with the figures its record carries and the schedules a
clause refers to that are not on file, the checklist with the clause of the standard terms that covers each point, and the
standard terms. What is left to a model is the reading: which part of the agreement addresses each point, its words, and whether
it says the same in substance as the standard. Code holds that answer to the records: every reference and every quote, a
schedule not on file, a point no text addresses, and two figures of the same name that differ.
"""
import json
import re

AGREEMENT_ID = r"\bAGR-\d{4}\b"
NOTHING = "Nothing was reviewed or saved."
AUTHOR = "Wholesale Agreement Review (workflow form)"
QUOTE_LIMIT = 300
SAME, DIFFERS, MISSING, DISAGREE, NOT_ON_FILE, NEITHER = ("same in substance", "differs", "missing", "disagree", "not on file",
                                                          "neither text addresses it")
MARKS = (SAME, DIFFERS, MISSING, DISAGREE, NOT_ON_FILE, NEITHER)
ASK_FOR_SCHEDULE = "ask the partner for %s before %s %s decided, %s not on file with %s"
SETTLE_ONE_PART = "settle which of %s holds for %s first, the two say different things"
SETTLE_PARTS = "settle which part holds for %s first, two parts of %s say different things on each"
READ_AND_DECIDE = "read %s beside %s and decide %s with the legal team"
DECIDE_AGREEMENT = "decide on %s with the legal team, every point of the checklist is the same in substance as %s"
HEADING = "Draft agreement review. For the wholesale manager and the legal team. Not issued."
DECIDES = ("The wholesale manager and the legal team decide every point. No clause was accepted or rejected, and no wording is "
           "proposed.")
COUNT_WORDS = {9: "nine"}
TEXT_KEYS = ("text", "result", "output", "content", "response")
AGREEMENT_KEYS = ("id", "partner_name", "kind", "status", "clauses", "schedules_on_file", "schedules_not_on_file",
                  "standard_terms_for_its_kind", "sentence")


# ---------------------------------------------------------------- step 1: the one agreement id in the message

def find_agreement_id(message):
    """The one agreement id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(AGREEMENT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one agreement by its id, for example AGR-5301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


# ---------------------------------------------------------------- helpers

def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def _items(value):
    value = _loaded(value)
    return value.get("items") if isinstance(value, dict) and "items" in value else value


# ---------------------------------------------------------------- step 2: check the reads and build the question

def checked_reads(agreement, checklist, terms, asked_for=""):
    """The three reads as Python values, or a stop: the agreement must be the one asked for and hold every part the review is
    written from, the checklist a list of points each given once with the clause of the standard that covers it, and the
    standard terms must hold the standard of the agreement's kind. Returns the agreement, the points and that standard."""
    agreement, points, standards = _loaded(agreement), _items(checklist), _items(terms)
    if not isinstance(agreement, dict) or not agreement.get("id"):
        raise SystemExit("The agreement was not read. %s" % NOTHING)
    if asked_for and agreement["id"] != asked_for:
        raise SystemExit("The message names %s and the agreement that was read is %s. %s" % (asked_for, agreement["id"], NOTHING))
    missing = [key for key in AGREEMENT_KEYS if key not in agreement]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the review cannot be written from it. %s"
                         % (agreement["id"], ", ".join(missing), NOTHING))
    if not isinstance(points, list) or not points or not all(isinstance(p, dict) and p.get("id") and p.get("point")
                                                                  and isinstance(p.get("standard_clause"), int) for p in points):
        raise SystemExit("The review checklist was not read, or a point names no clause of the standard terms. %s" % NOTHING)
    ids = [p["id"] for p in points]
    if len(ids) != len(set(ids)):
        raise SystemExit("The review checklist gives a point more than once. %s" % NOTHING)
    wanted = agreement["standard_terms_for_its_kind"]
    standard = next((s for s in standards or [] if isinstance(s, dict) and s.get("id") == wanted), None)
    if standard is None or not isinstance(standard.get("clauses"), list):
        raise SystemExit("The standard terms that were read do not hold %s, the standard of %s. %s" % (wanted, agreement["id"], NOTHING))
    return agreement, points, standard


def agreement_parts(agreement):
    """Every part of the agreement a row may rest on, in order: each clause, then each paragraph of each schedule on file.
    A clause that refers to a schedule that is not on file names it."""
    absent = {s["schedule"]: s for s in agreement["schedules_not_on_file"]}
    out = []
    for c in agreement["clauses"]:
        out.append({"ref": c["ref"], "title": c["title"], "text": _plain(c["text"]), "figures": c.get("figures") or [],
                    "not_on_file": [absent[name] for name in c.get("refers_to_schedules") or [] if name in absent]})
    for s in agreement["schedules_on_file"]:
        for p in s["paragraphs"]:
            out.append({"ref": p["ref"], "title": s["title"], "text": _plain(p["text"]), "figures": p.get("figures") or [],
                        "not_on_file": []})
    return out


def standard_clause(standard, point):
    """The clause of the standard that covers a point, or None where the standard has no such clause."""
    return next((c for c in standard["clauses"] if c["number"] == point["standard_clause"]), None)


def prepare(agreement, checklist, terms, asked_for=""):
    """Check the reads, then build what the model is given: the points with the standard's clause on each, and every part of
    the agreement with the schedule it refers to that is not on file. Nothing else: every cell is written by code."""
    agreement, points, standard = checked_reads(agreement, checklist, terms, asked_for)
    out_points = []
    for p in points:
        c = standard_clause(standard, p)
        out_points.append({"point": p["id"], "point_in_words": p["point"], "text": p["text"],
                           "standard_clause": ({"ref": "%s %s" % (standard["id"], c["ref"]), "title": c["title"], "text": _plain(c["text"])}
                                               if c else None)})
    parts = [{"ref": x["ref"], "title": x["title"], "text": x["text"],
              "refers_to_a_schedule_not_on_file": x["not_on_file"][0]["schedule"] if x["not_on_file"] else None}
             for x in agreement_parts(agreement)]
    return {"agreement_id": agreement["id"], "kind": agreement["kind"], "standard_terms": standard["id"], "points": out_points,
            "agreement_parts": parts}


# ---------------------------------------------------------------- step 3: check the model's answer and build the save

def _answer_object(answer):
    """The model's answer as a dict. A reply that wraps the JSON in a code fence or in an envelope is read as well."""
    if isinstance(answer, dict):
        for key in TEXT_KEYS:
            if isinstance(answer.get(key), str) and "points" not in answer:
                return _answer_object(answer[key])
        return answer
    text = str(answer or "").strip()
    if text.startswith("```"):
        text = text.strip("`").strip()
        if text.lower().startswith("json"):
            text = text[4:].strip()
    try:
        value = json.loads(text)
    except ValueError:
        value = None
    if not isinstance(value, dict):
        raise SystemExit("The model's answer is not one JSON object. %s" % NOTHING)
    return value


def _figure_values(part):
    return {f.get("figure"): (f.get("value"), f.get("unit")) for f in part.get("figures") or [] if f.get("figure")}


def check_answer(agreement, checklist, terms, answer):
    """Hold the model's answer to what was read. Any fault stops the run before anything is saved. Returns, for each point in
    the checklist's order, the parts of the agreement it rests on with their quoted words, and its mark."""
    agreement, points, standard = checked_reads(agreement, checklist, terms)
    value = _answer_object(answer)
    faults = []
    if value.get("agreement_id") != agreement["id"]:
        faults.append("the answer names agreement %s and the agreement read is %s" % (value.get("agreement_id"), agreement["id"]))
    given = value.get("points")
    if not isinstance(given, list):
        raise SystemExit("The model's answer is refused: it gives no list of points. %s" % NOTHING)
    parts = {x["ref"]: x for x in agreement_parts(agreement)}
    known = {p["id"]: p for p in points}
    seen = [g.get("point") for g in given if isinstance(g, dict)]
    for pid in seen:
        if pid not in known:
            faults.append("%s is not a point of the checklist" % pid)
    for pid in known:
        if seen.count(pid) == 0:
            faults.append("%s is missing" % pid)
        elif seen.count(pid) > 1:
            faults.append("%s is given %d times" % (pid, seen.count(pid)))
    judged = {}
    for g in given:
        if not isinstance(g, dict) or g.get("point") not in known or seen.count(g.get("point")) != 1:
            continue
        pid, mark, cited = g["point"], g.get("mark"), g.get("parts")
        if mark not in MARKS:
            faults.append('%s has the mark "%s", which is not one of: %s' % (pid, mark, "; ".join(MARKS)))
            continue
        if not isinstance(cited, list):
            faults.append("%s gives no list of parts" % pid)
            continue
        refs, held = [], []
        for c in cited:
            ref = c.get("ref") if isinstance(c, dict) else None
            says = c.get("says") if isinstance(c, dict) else None
            says = says if isinstance(says, str) else ""
            if ref not in parts:
                faults.append("%s cites %s, which is not a part of %s" % (pid, ref, agreement["id"]))
            elif ref in refs:
                faults.append("%s cites %s twice" % (pid, ref))
            elif not says.strip():
                faults.append("%s cites %s and quotes no words of it" % (pid, ref))
            elif len(says) > QUOTE_LIMIT:
                faults.append("%s quotes more than %d characters of %s" % (pid, QUOTE_LIMIT, ref))
            elif _plain(says) not in parts[ref]["text"]:
                faults.append("%s quotes words that %s does not hold word for word" % (pid, ref))
            else:
                refs.append(ref)
                held.append((ref, _plain(says)))
        if len(held) != len(cited):
            continue
        std = standard_clause(standard, known[pid])
        absent = [s for ref in refs for s in parts[ref]["not_on_file"]]
        if not refs:
            want = MISSING if std else NEITHER
            if mark != want:
                faults.append('%s cites no part of %s and is marked "%s": with no part, the mark is "%s"' % (pid, agreement["id"], mark, want))
        elif mark in (MISSING, NEITHER):
            faults.append('%s cites %s and is marked "%s", a mark for a point no part of the agreement addresses' % (pid, _listed(refs), mark))
        elif absent and mark != NOT_ON_FILE:
            faults.append('%s cites %s, which refers to %s, not on file, and is marked "%s": the mark is "not on file"'
                          % (pid, _listed(refs), absent[0]["schedule"], mark))
        elif mark == NOT_ON_FILE and not absent:
            faults.append('%s is marked "not on file" and no part it cites refers to a schedule that is not on file' % pid)
        elif not std and mark != DIFFERS and not absent:
            faults.append('%s cites %s, %s has no clause on it, and the mark is "%s": a point only the agreement addresses differs'
                          % (pid, _listed(refs), standard["id"], mark))
        else:
            values = {}
            clash = []
            for ref in refs:
                for name, figure in _figure_values(parts[ref]).items():
                    if name in values and values[name] != figure:
                        clash.append(name)
                    values.setdefault(name, figure)
            if clash and mark != DISAGREE:
                faults.append('%s cites parts that give two figures for %s, and is marked "%s": the mark is "disagree"'
                              % (pid, clash[0], mark))
            elif mark == DISAGREE and len(refs) < 2:
                faults.append('%s is marked "disagree" and cites one part only: two parts that disagree are both cited' % pid)
            elif mark == SAME and std:
                against = _figure_values(std)
                off = [name for name, figure in values.items() if name in against and against[name] != figure]
                if off:
                    faults.append('%s is marked "same in substance", and the figure %s of %s is not the figure of %s %s'
                                  % (pid, off[0], _listed(refs), standard["id"], std["ref"]))
        judged[pid] = {"parts": held, "mark": mark}
    if faults:
        raise SystemExit("The model's answer is refused: %s. %s" % ("; ".join(faults), NOTHING))
    return {"agreement_id": agreement["id"], "points": [{"point": p["id"], **judged[p["id"]]} for p in points]}


def _figure_words(part):
    words = [f.get("in_words") for f in part.get("figures") or [] if f.get("in_words")]
    return (", " + ", ".join(words)) if words else ""


def agreement_cell(agreement, row):
    """What the agreement says on a point: each part it rests on with its title, the figures its record carries and the words
    quoted, then the sentence on a schedule that is not on file, or the sentence that no part addresses the point."""
    parts = {x["ref"]: x for x in agreement_parts(agreement)}
    if not row["parts"]:
        return "No part of %s addresses it." % agreement["id"]
    cells = ['%s %s (%s)%s: "%s"' % (agreement["id"], ref, parts[ref]["title"], _figure_words(parts[ref]), says) for ref, says in row["parts"]]
    text = "; ".join(cells)
    if row["mark"] == NOT_ON_FILE:
        seen = []
        for ref, _ in row["parts"]:
            for s in parts[ref]["not_on_file"]:
                if s["sentence"] not in seen:
                    seen.append(s["sentence"])
        text += " " + " ".join(seen) + " Nothing is guessed about what it holds."
    elif row["mark"] == DISAGREE:
        text += " Both are given and neither is chosen."
    return _plain(text)


def standard_cell(standard, point):
    c = standard_clause(standard, point)
    if c is None:
        return "%s has no clause on it." % standard["id"]
    return _plain('%s %s (%s)%s: "%s"' % (standard["id"], c["ref"], c["title"], _figure_words(c), c["text"]))


def proposal_of(agreement, standard, judged):
    """The next step for the wholesale manager, the first of five that fits, from the checked marks and the agreement's own
    record. Each names a step and leaves every point to the wholesale manager and the legal team. Every id is the read's."""
    rows = judged["points"]
    absent = [row for row in rows if row["mark"] == NOT_ON_FILE]
    if absent:
        refs = {ref for row in absent for ref, _ in row["parts"]}
        names = [s["schedule"] for s in agreement["schedules_not_on_file"] if refs & set(s["referred_to_by"])]
        one, many = len(names) == 1, len(absent) > 1
        return ASK_FOR_SCHEDULE % (_listed(names), _listed([r["point"] for r in absent]), "are" if many else "is",
                                   "it is" if one else "they are", agreement["id"])
    disagree = [row for row in rows if row["mark"] == DISAGREE]
    if len(disagree) == 1:
        return SETTLE_ONE_PART % (_listed([ref for ref, _ in disagree[0]["parts"]]), disagree[0]["point"])
    if disagree:
        return SETTLE_PARTS % (_listed([r["point"] for r in disagree]), agreement["id"])
    off = [row["point"] for row in rows if row["mark"] != SAME]
    if off:
        return READ_AND_DECIDE % (_listed(off), standard["id"], "it" if len(off) == 1 else "each")
    return DECIDE_AGREEMENT % (agreement["id"], standard["id"])


def summary_lines(agreement, points, standard, judged):
    names = {p["id"]: p["point"] for p in points}
    lines = [_plain("%s It is set against %s, %s, on the %s points of the review checklist."
                    % (agreement["sentence"], standard["id"], standard["title"], COUNT_WORDS.get(len(points), len(points))))]
    off = [row for row in judged["points"] if row["mark"] != SAME]
    if off:
        lines.append("Not the same in substance: %s." % "; ".join("%s %s, %s" % (r["point"], names[r["point"]], r["mark"]) for r in off))
    else:
        lines.append("Every point of the checklist is the same in substance in %s and %s." % (agreement["id"], standard["id"]))
    absent = []
    for row in judged["points"]:
        if row["mark"] == NOT_ON_FILE:
            for s in agreement["schedules_not_on_file"]:
                if s["sentence"] not in absent and any(ref in s["referred_to_by"] for ref, _ in row["parts"]):
                    absent.append(s["sentence"])
    if absent:
        lines.append(_plain(" ".join(absent) + " Nothing is guessed about what it holds."))
    if any(row["mark"] == DISAGREE for row in judged["points"]):
        lines.append("Where two parts of %s disagree, both are given and neither is chosen." % agreement["id"])
    lines.append(DECIDES)
    return lines


def save_body(agreement, checklist, terms, judged):
    """The body of the save: one finding for each point, the proposal, the summary and the author."""
    agreement, points, standard = checked_reads(agreement, checklist, terms)
    by = {p["id"]: p for p in points}
    findings = []
    for row in judged["points"]:
        c = standard_clause(standard, by[row["point"]])
        findings.append({"checklist_point": row["point"], "the_agreement_says": agreement_cell(agreement, row),
                         "agreement_clauses": "; ".join(ref for ref, _ in row["parts"]) or "-",
                         "the_standard_says": standard_cell(standard, by[row["point"]]),
                         "standard_clause": "%s %s" % (standard["id"], c["ref"]) if c else "-", "mark": row["mark"]})
    return {"findings": findings, "proposal": proposal_of(agreement, standard, judged), "summary": "\n".join(summary_lines(agreement, points, standard, judged)),
            "drafted_by": AUTHOR}


# ---------------------------------------------------------------- step 4: write the reply once the system says it saved

def _saved(answer):
    """The save's answer as a dict, also when a step hands it on wrapped in an envelope."""
    answer = _loaded(answer)
    if isinstance(answer, dict) and "applied" not in answer:
        for key in TEXT_KEYS:
            if isinstance(answer.get(key), str):
                try:
                    return _saved(answer[key])
                except ValueError:
                    continue
    return answer


def render_reply(agreement, checklist, terms, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the review was saved and the saved
    draft holds what was checked."""
    agreement, points, standard = checked_reads(agreement, checklist, terms)
    saved = _saved(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(saved.get("draft"), dict):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The wholesale system did not say that the review of %s was saved: %s. Nothing else was done."
                         % (agreement["id"], _plain(said)))
    body = save_body(agreement, checklist, terms, judged)
    draft = saved["draft"]
    if (draft.get("findings") != body["findings"] or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"]
            or draft.get("drafted_by") != body["drafted_by"]):
        raise SystemExit("The saved draft on %s does not hold the review that was checked. Read the reviews saved on the "
                         "agreement before anything else is done." % agreement["id"])
    names = {p["id"]: p["point"] for p in points}
    lines = ["Summary"] + summary_lines(agreement, points, standard, judged)
    lines.append("Saved: version %s of the review, as a draft." % draft.get("version"))
    lines += ["", HEADING, "", "| # | Checklist point | The agreement says | The standard says | Mark |", "|---|---|---|---|---|"]
    for n, f in enumerate(body["findings"], 1):
        cells = [str(n), "%s %s" % (f["checklist_point"], names[f["checklist_point"]]), f["the_agreement_says"], f["the_standard_says"],
                 f["mark"]]
        lines.append("| " + " | ".join(cell if cell else "-" for cell in cells) + " |")
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
