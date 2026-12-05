"""Regulatory Monitoring, the workflow's Code steps as one plain Python file.

The same functions are pasted into the four Code steps (code-step-N-*.py.txt). This file runs on a laptop and is held to the
simulated operator by demo-operator/tests/test_workflow_steps_regulatory_monitoring.py. Standard library only.

Step 2 reads the message: the date of the last run, or one publication's id. Step 5 checks the two reads (the publications
and the obligations register) and builds the question for the model: each publication that is not already noted, with its
text. Step 7 checks the model's answer against what was read and builds the body of the save. Step 9 writes the reply in
the shape of ../instructions.md. Code decides which rows are noted earlier and which regulator's feed was not read; the
model only reads each other publication's text and chooses from a closed list.
"""
import json
import re
from datetime import date, datetime

PUB_ID = r"\bPUB-\d{4}\b"
ISO_DAY = r"\b(\d{4}-\d{2}-\d{2})\b"
LONG_DAY = r"\b(\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4})\b"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NOTHING = "Nothing was saved."
AUTHOR = "Regulatory Monitoring (workflow form)"
CHANGES, PROPOSES, UNCOVERED, CANNOT_TELL = ("changes what an obligation asks", "proposes a change only",
                                             "asks something no obligation covers", "cannot be told what it changes")
READINGS = (CHANGES, PROPOSES, UNCOVERED, CANNOT_TELL)
MARK_OF = {CHANGES: "bears on an obligation", PROPOSES: "consultation only", UNCOVERED: "no matching obligation",
           CANNOT_TELL: "cannot be told"}
NOTED, FEED_NOT_READ = "noted earlier", "feed not read"
CONSULTATION = "consultation paper"
# The proposal names the next step for the compliance officer: the first of these that holds, by the marks of the rows.
PROPOSALS = ((FEED_NOT_READ, "check the regulator's own site, since a feed could not be read"),
             (MARK_OF[CHANGES], "review the obligations the new publications bear on"),
             (MARK_OF[CANNOT_TELL], "look at the publications whose effect cannot be told"),
             (MARK_OF[UNCOVERED], "decide whether the register needs a new obligation"),
             (MARK_OF[PROPOSES], "decide whether to comment on the consultation"))
NOTHING_NEW = "nothing new to act on since the last run"
QUOTE_LIMIT = 300
HEADING = "Draft regulatory impact note. For the compliance officer. Not issued."
HEADER = "| # | Publication | What it says | Obligation and owner | Dates | Mark |"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _long(iso):
    day = date.fromisoformat(iso[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_run(message):
    """The date of the last run, or one publication's id, from the message. A message with neither, or with two ids, stops the run."""
    text = message or ""
    ids = sorted(set(re.findall(PUB_ID, text)))
    if len(ids) > 1:
        raise SystemExit("The message must name one publication or none. It names %s. %s" % (", ".join(ids), NOTHING))
    since = ""
    found = re.findall(ISO_DAY, text)
    if found:
        since = found[0]
    else:
        long = re.findall(LONG_DAY, text)
        if long:
            since = datetime.strptime(long[0], "%d %b %Y").date().isoformat()
    if not since and not ids:
        raise SystemExit("The message must give the date of the last run, for example 21 Nov 2026, or one publication by its "
                         "id, for example PUB-5701. It gives neither. %s" % NOTHING)
    return {"since": since, "publication_id": ids[0] if ids else ""}


def checked_reads(publications, obligations, asked=None):
    """The two reads as Python values, or a stop: the list must answer what was asked and every publication must be whole."""
    pubs, register = _loaded(publications), _loaded(obligations)
    if not isinstance(pubs, dict) or not isinstance(pubs.get("items"), list) or not isinstance(pubs.get("source_status"), list):
        raise SystemExit("The publications were not read. %s" % NOTHING)
    items = register.get("items") if isinstance(register, dict) else register
    if not isinstance(items, list) or not items or not all(isinstance(o, dict) and o.get("id") and o.get("owner") for o in items):
        raise SystemExit("The obligations register was not read. %s" % NOTHING)
    asked = _loaded(asked) if asked else {}
    if asked.get("since") and pubs.get("since") != asked["since"]:
        raise SystemExit("The run asks for the publications since %s and the list read is for %s. %s"
                         % (asked["since"], pubs.get("since"), NOTHING))
    if asked.get("publication_id") and [p.get("id") for p in pubs["items"]] != [asked["publication_id"]]:
        raise SystemExit("The run asks for %s and the list read holds %s. %s"
                         % (asked["publication_id"], ", ".join(p.get("id", "?") for p in pubs["items"]) or "nothing", NOTHING))
    for p in pubs["items"]:
        missing = [k for k in ("id", "regulator", "reference", "kind", "title", "text", "published", "added_by_the_operator") if k not in p]
        if missing:
            raise SystemExit("The read of %s does not hold %s. %s" % (p.get("id", "a publication"), ", ".join(missing), NOTHING))
    return pubs, items


def is_noted_earlier(p):
    """Published on or before the last run and already noted: code marks it, and the model is not asked."""
    added = p["added_by_the_operator"]
    return added.get("after_the_last_run") is False and bool(p.get("noted_on"))


def prepare(publications, obligations, asked=None):
    """Check the reads, then build what the model is given: each publication to read, whole, and the register."""
    pubs, register = checked_reads(publications, obligations, asked)
    to_read = [{"publication_id": p["id"], "regulator": p["regulator"], "reference": p["reference"], "kind": p["kind"],
                "title": p["title"], "text": p["text"], "attachments": len(p.get("attachments") or []),
                "dates": [k["sentence"] for k in p["added_by_the_operator"].get("key_dates", [])]}
               for p in pubs["items"] if not is_noted_earlier(p)]
    return {"publications": to_read,
            "obligations": [{"id": o["id"], "says": o["says"], "owner": o["owner"]} for o in register]}


def _quote_in(quote, text):
    return " ".join(quote.split()) in " ".join(text.split())


def check_answer(publications, obligations, answer, asked=None):
    """The model's answer, held to what was read. Any fault stops the run before the save, with one sentence for each."""
    pubs, register = checked_reads(publications, obligations, asked)
    question = prepare(pubs, register, asked)
    try:
        judged = _loaded(answer)
    except ValueError:
        raise SystemExit("The model's answer is not JSON. %s" % NOTHING)
    given = judged.get("publications") if isinstance(judged, dict) else None
    if not isinstance(given, list):
        raise SystemExit("The model's answer holds no list of publications. %s" % NOTHING)
    asked_for = {q["publication_id"]: q for q in question["publications"]}
    ids = set(o["id"] for o in register)
    faults, seen, out = [], [], {}
    for g in given:
        pid = g.get("publication_id") if isinstance(g, dict) else None
        if pid not in asked_for:
            faults.append("%s was not asked about" % pid)
            continue
        if pid in seen:
            faults.append("%s is answered twice" % pid)
            continue
        seen.append(pid)
        q = asked_for[pid]
        reading, named, says = g.get("reading"), g.get("obligations"), g.get("says")
        if reading not in READINGS:
            faults.append("%s has the reading %r, which is not one of the list" % (pid, reading))
            continue
        if not isinstance(named, list) or not all(isinstance(o, str) for o in named):
            faults.append("%s gives no list of obligations" % pid)
            continue
        unknown = [o for o in named if o not in ids]
        if unknown:
            faults.append("%s names %s, which the register does not hold" % (pid, ", ".join(unknown)))
        if len(named) != len(set(named)):
            faults.append("%s names an obligation twice" % pid)
        if reading == CHANGES and not named:
            faults.append("%s is said to change what an obligation asks and names none" % pid)
        if reading == UNCOVERED and named:
            faults.append("%s is said to ask something no obligation covers and names %s" % (pid, ", ".join(named)))
        if (reading == PROPOSES) != (q["kind"] == CONSULTATION):
            faults.append("%s is a %s and is read as %r" % (pid, q["kind"], reading))
        if not isinstance(says, str) or not says.strip() or len(says) > QUOTE_LIMIT or not _quote_in(says, q["text"]):
            faults.append("the words given for %s are not its text, letter for letter, of at most %d characters" % (pid, QUOTE_LIMIT))
        out[pid] = {"reading": reading, "obligations": [o for o in named if o in ids], "says": " ".join(str(says or "").split())}
    missing = [pid for pid in asked_for if pid not in seen]
    if missing:
        faults.append("not answered: %s" % ", ".join(missing))
    if faults:
        raise SystemExit("The model's answer is refused: %s. %s" % ("; ".join(faults), NOTHING))
    return {"since": pubs.get("since") or "", "read": out}


def _owners(register, named):
    by = {o["id"]: o for o in register}
    return "; ".join("%s, owner the %s" % (o, by[o]["owner"]) for o in named)


def _dates(p):
    added = p["added_by_the_operator"]
    parts = ["Published %s" % added["published"]["sentence"].rstrip(".")]
    parts += [k["sentence"].rstrip(".") for k in added.get("key_dates", [])]
    if is_noted_earlier(p):
        parts.append("noted on %s" % _long(p["noted_on"]["date"]))
    return "; ".join(parts)


def _what(p, row):
    head = "%s reads \"%s\"" % (p["reference"], row["says"])
    if row["reading"] == PROPOSES:
        return head + " It is a consultation: nothing changes until the regulator decides."
    if row["reading"] == CANNOT_TELL:
        return "%s %s What it changes cannot be told from what was published." % (
            head, _plain(p["added_by_the_operator"].get("attachments_sentence", "")))
    return head


def _obligation_cell(register, row):
    named = row["obligations"]
    by = {o["id"]: o for o in register}
    if row["reading"] == UNCOVERED:
        return "No obligation of the register covers it"
    if row["reading"] == CHANGES:
        return "; ".join("Bears on %s, owner the %s, which says: %s" % (o, by[o]["owner"], by[o]["says"]) for o in named)
    if row["reading"] == PROPOSES:
        return ("Would bear on " + _owners(register, named)) if named else "No obligation of the register named"
    return ("May bear on " + _owners(register, named)) if named else "No obligation of the register named"


def note_rows(publications, obligations, judged, asked=None):
    """Every row of the note, in the order of the list, then one row for each regulator whose feed was not read."""
    pubs, register = checked_reads(publications, obligations, asked)
    rows = []
    for p in pubs["items"]:
        name = "%s, %s %s %s" % (p["id"], p["regulator"], p["kind"], p["reference"])
        if is_noted_earlier(p):
            noted = p["noted_on"]
            rows.append({"publication": p["id"], "name": name,
                         "what": "%s: %s. Noted earlier, on %s, by %s" % (p["reference"], _plain(p["title"]), _long(noted["date"]),
                                                                          noted.get("by_role", "the compliance officer")),
                         "obligations": list(noted.get("obligations") or []),
                         "owner_cell": ("Recorded against " + _owners(register, noted["obligations"])) if noted.get("obligations") else "-",
                         "dates": _dates(p), "mark": NOTED})
            continue
        row = judged["read"][p["id"]]
        rows.append({"publication": p["id"], "name": name, "what": _plain(_what(p, row)), "obligations": row["obligations"],
                     "owner_cell": _plain(_obligation_cell(register, row)), "dates": _dates(p), "mark": MARK_OF[row["reading"]]})
    for s in pubs["source_status"]:
        if s.get("status") != "read":
            rows.append({"publication": s["regulator"], "name": "%s, %s" % (s["regulator"], s.get("name", "")),
                         "what": _plain(s.get("sentence", "The feed could not be read.")), "obligations": [], "owner_cell": "-",
                         "dates": "Could not be read on %s" % s.get("at_written_out", ""), "mark": FEED_NOT_READ})
    return rows


def proposal(rows):
    """The next step the proposal names: the first of PROPOSALS whose mark a row holds, or nothing new to act on."""
    marks = [r["mark"] for r in rows]
    return next((words for mark, words in PROPOSALS if mark in marks), NOTHING_NEW)


def summary_lines(publications, obligations, judged, asked=None):
    pubs, register = checked_reads(publications, obligations, asked)
    rows = note_rows(pubs, register, judged, asked)
    if pubs.get("since"):
        first = ("Regulatory impact note for the run since %s, the last run: %d publications listed, %d of them published after "
                 "the last run." % (_long(pubs["since"]), len(pubs["items"]), pubs.get("after_the_last_run", 0)))
        if pubs.get("after_the_last_run", 0) == 0:
            first += " No publication was published after the last run of %s." % _long(pubs["since"])
    else:
        first = "Regulatory impact note for %s, asked about alone." % ", ".join(p["id"] for p in pubs["items"])
    found = []
    for r in rows:
        if r["mark"] == "bears on an obligation":
            found.append("%s bears on %s" % (r["publication"], ", ".join(r["obligations"])))
        elif r["mark"] == "consultation only":
            found.append("%s is a consultation only and changes nothing now" % r["publication"])
        elif r["mark"] == "no matching obligation":
            found.append("%s asks something no obligation of the register covers" % r["publication"])
        elif r["mark"] == "cannot be told":
            found.append("what %s changes cannot be told" % r["publication"])
        elif r["mark"] == NOTED:
            found.append("%s was noted earlier" % r["publication"])
    lines = [first, ("What the publications show: " + "; ".join(found) + ".") if found else "No publication is listed."]
    unread = [s for s in pubs["source_status"] if s.get("status") != "read"]
    read = [s for s in pubs["source_status"] if s.get("status") == "read"]
    feeds = []
    if read:
        names = " and the ".join(s["regulator"] for s in read)
        feeds.append("The feed%s of the %s %s read on %s." % ("s" if len(read) > 1 else "", names, "were" if len(read) > 1 else "was",
                                                            read[0].get("at_written_out", "")))
    for s in unread:
        feeds.append("The feed of the %s could not be read on %s: its publications are not listed, and that does not mean it "
                     "published nothing." % (s["regulator"], s.get("at_written_out", "")))
    lines.append(" ".join(feeds))
    lines.append("The compliance officer decides what each publication means for the operator. No obligation, procedure or owner "
                 "was changed or told.")
    return lines


def save_body(publications, obligations, judged, asked=None):
    """The body of save_regulatory_impact_note."""
    pubs, register = checked_reads(publications, obligations, asked)
    rows = note_rows(pubs, register, judged, asked)
    body = {"last_run": pubs.get("since") or "",
            "findings": [{"publication": r["publication"], "what_it_says": r["what"], "obligations": r["obligations"],
                          "owner": r["owner_cell"], "dates": r["dates"], "mark": r["mark"]} for r in rows],
            "proposal": proposal(rows), "summary": "\n".join(summary_lines(pubs, register, judged, asked)), "drafted_by": AUTHOR}
    if any("_" in str(v) for f in body["findings"] for v in f.values()) or "_" in body["summary"]:
        raise SystemExit("A row or the summary holds a word with an underscore, which the note never shows. %s" % NOTHING)
    return body


def render_reply(publications, obligations, judged, saved, asked=None):
    """The reply in the shape the instructions set, written only when the system says the draft that was checked is saved."""
    pubs, register = checked_reads(publications, obligations, asked)
    saved = _loaded(saved)
    body = save_body(pubs, register, judged, asked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The compliance system did not say that the impact note was saved. No reply was written.")
    if (draft.get("findings") != body["findings"] or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"]
            or draft.get("drafted_by") != AUTHOR or draft.get("last_run") != body["last_run"]):
        raise SystemExit("The saved impact note, version %s, does not hold the note that was checked. No reply was written. Read "
                         "the saved impact notes before relying on any of them." % draft["version"])
    rows = note_rows(pubs, register, judged, asked)
    out = ["Summary"] + summary_lines(pubs, register, judged, asked) + [
        "Saved: the draft impact note was saved as version %s." % draft["version"], "", HEADING, "", HEADER, "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, _plain(r["name"]), r["what"], r["owner_cell"], _plain(r["dates"]), r["mark"])
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])
