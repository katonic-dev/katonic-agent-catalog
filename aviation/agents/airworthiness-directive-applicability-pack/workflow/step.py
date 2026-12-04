"""Airworthiness Directive Applicability Pack, the code steps of the workflow. Plain Python, standard library only.

One new airworthiness directive, set beside the parts installed on the fleet, for the engineer. The engineering system's
read gives the directive's text in sentences, the date to comply by and every installed part with its serial number and
its modifications. A model reads the sentences and copies the part numbers, the serial ranges and the modifications the
directive names, each with its whole sentence; code holds that answer to the text letter for letter, marks each installed
part itself and writes every row, every line and the reply. No model writes a word of the pack.

find_directive(message)        the one directive id the message names, such as DIR-0603
checked_read(case, asked)      holds the read to the directive asked for and to the parts the pack is written from, or stops
question(case)                 what the model reads: the directive's id, title and sentences
check_answer(case, answer)     holds the model's answer to the directive's sentences, or stops
table_rows(case, answer)       one row for each installed part of a part number the directive names, in the read's order
save_body(case, answer)        the body of save_directive_applicability_pack: the id, rows, proposal, summary, author
render_reply(case, answer, saved)   the reply, in the shape the agent's instructions set

case is what get_directive_applicability_inputs returns, answer what the model step returns and saved what
save_directive_applicability_pack returns. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run.
"""
import json
import re
import sys

PATTERN = r"(?i)\bDIR-\d{4}\b"
AUTHOR = "Airworthiness Directive Applicability Pack (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("applies", "does not apply", "cannot tell")
TO_CONFIRM = "for the engineer, serials or modifications to confirm before the order is raised"
TO_RAISE = "for the engineer, an engineering order to raise"
NONE_AFFECTED = "for the engineer, no installed part affected to confirm"
READ_KEYS = ("id", "title", "effective_on", "comply_within_days")
WORKED_KEYS = ("headline", "comply_by", "sentences", "installed_parts")
PART_KEYS = ("aircraft_id", "position", "part_number", "description", "serial_number", "modifications")
TEXT_KEYS = ("text", "result", "output", "content", "response")
PART_NUMBER = r"(?<![\w-])\d{2}-\d{4}(?![\w-])"
MODIFICATION = r"\bMOD-[\d-]*\d\b"
QUESTION_LIMIT = 30000
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DECIDES = "The engineer decides the engineering order, and no aircraft is grounded or released on the strength of this pack."
HEADING = "Draft directive applicability pack. For the engineer. Not an engineering order or a release to service."
COLUMNS = "| # | Installed part | What the records show | Source | Mark |"
SAVED = "as a draft directive applicability pack. No engineering order was raised and no record was changed."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(value):
    """A copied text compared without an end mark: a full stop copied or dropped is not a difference."""
    return _plain(value).rstrip(".;,:")


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _day(iso):
    """2027-02-18 as 18 Feb 2027."""
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)


def find_directive(message):
    """The one directive id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (directive_id: DIR-0603 or directive_id DIR-0603), in the form as JSON ({"directive_id": "DIR-0603"}), or with the
    field again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no directive. Give the directive's id, for example DIR-0603. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one directive, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def checked_read(case, asked=""):
    """The read, held to the directive asked for and to the parts the pack is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_system"), dict):
        raise SystemExit("The read did not come back as one directive with the parts installed on the fleet. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the read is of %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_system"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the pack is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    if not isinstance(worked["sentences"], list) or not worked["sentences"] \
            or not all(isinstance(s, str) and _plain(s) for s in worked["sentences"]):
        faults.append("the directive's text holds no sentence")
    if not isinstance(worked["installed_parts"], list):
        faults.append("the installed parts are not a list")
    else:
        for p in worked["installed_parts"]:
            lacks = [k for k in PART_KEYS if k not in p] if isinstance(p, dict) else list(PART_KEYS)
            if lacks:
                faults.append("an installed part lacks %s" % ", ".join(lacks))
            elif not _plain(p["aircraft_id"]) or not _plain(p["part_number"]):
                faults.append("an installed part has no aircraft or no part number")
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def question(case):
    """What the model reads: the directive's id, its title and its sentences, in order. A text longer than one model
    step reads stops the run."""
    case = checked_read(case)
    out = {"directive_id": case["id"], "title": case["title"], "sentences": list(case["added_by_the_system"]["sentences"])}
    text = json.dumps(out, ensure_ascii=False)
    if len(text) > QUESTION_LIMIT:
        raise SystemExit("The text of %s runs to %d characters, more than the %d one model step reads. A person reads the "
                         "directive. %s" % (case["id"], len(text), QUESTION_LIMIT, NOTHING))
    return out


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "applicability" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("applicability"), list) \
            or not isinstance(answer.get("exclusions", []), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list of applicability "
                         "statements and a list of exclusions. %s" % NOTHING)
    return answer


def _number(sentences, copied):
    """The place (1, 2, ...) of the one sentence the model copied, letter for letter but for an end mark, or 0."""
    found = [n for n, s in enumerate(sentences, start=1) if _bare(s) == _bare(copied)]
    return found[0] if found else 0


def _within(word, sentence):
    """A value the model copied, standing in its sentence as a whole word."""
    return bool(word) and re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(word), sentence) is not None


def check_answer(case, answer):
    """The model's answer, held to the directive. The directive must be the one read. Each applicability statement must
    give one of the directive's sentences letter for letter, a part number in it, and a first and last serial in it, both
    digits with the first no higher than the last, or both empty where the sentence names every serial. Each exclusion
    must give one of the sentences and a modification in it. A sentence that names a part number the fleet carries must
    be given as an applicability statement, and a sentence that names a modification as an exclusion. Otherwise the run
    stops and saves nothing. It gives the statements with the place of their sentences."""
    case = checked_read(case)
    answer = parse_answer(answer)
    sentences = case["added_by_the_system"]["sentences"]
    fleet = {p["part_number"] for p in case["added_by_the_system"]["installed_parts"]}
    faults, ranges, exclusions = [], [], []
    if answer.get("directive_id") != case["id"]:
        faults.append("it is about %s, not %s" % (answer.get("directive_id") or "no directive", case["id"]))
    if not answer["applicability"]:
        faults.append("it gives no applicability statement")
    for a in answer["applicability"]:
        a = a if isinstance(a, dict) else {}
        n = _number(sentences, a.get("sentence", ""))
        pn, first, last = (_plain(a.get(k, "")) for k in ("part_number", "first_serial", "last_serial"))
        if not n:
            faults.append('the sentence "%s" is not one of the directive\'s' % _plain(a.get("sentence", "")))
            continue
        said = sentences[n - 1]
        if not re.fullmatch(PART_NUMBER, pn) or not _within(pn, said):
            faults.append('the part number "%s" is not one written in sentence %d' % (pn, n))
        elif (first or last) and not (first.isdigit() and last.isdigit() and _within(first, said) and _within(last, said)):
            faults.append("the serials %s and %s are not both written in sentence %d" % (first or "(none)", last or "(none)", n))
        elif first and int(first) > int(last):
            faults.append("the first serial %s is higher than the last %s" % (first, last))
        else:
            ranges.append({"n": n, "sentence": said, "part_number": pn, "first": first, "last": last})
    for x in answer.get("exclusions", []):
        x = x if isinstance(x, dict) else {}
        n = _number(sentences, x.get("sentence", ""))
        mod = _plain(x.get("modification", ""))
        if not n:
            faults.append('the sentence "%s" is not one of the directive\'s' % _plain(x.get("sentence", "")))
        elif not re.fullmatch(MODIFICATION, mod) or not _within(mod, sentences[n - 1]):
            faults.append('the modification "%s" is not one written in sentence %d' % (mod, n))
        else:
            exclusions.append({"n": n, "sentence": sentences[n - 1], "modification": mod})
    given = {r["n"] for r in ranges}
    for n, s in enumerate(sentences, start=1):
        named = [pn for pn in re.findall(PART_NUMBER, s) if pn in fleet]
        if named and n not in given:
            faults.append("sentence %d names part %s, which the fleet carries, and no applicability statement is given from it"
                          % (n, named[0]))
        mods = re.findall(MODIFICATION, s)
        if mods and not any(x["n"] == n for x in exclusions):
            faults.append("sentence %d names %s, and no exclusion is given from it" % (n, mods[0]))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return ranges, exclusions


def _item(p):
    serial = "s/n %s" % p["serial_number"] if _plain(p["serial_number"]) else "s/n not recorded"
    return _plain("%s %s %s, part %s, %s" % (p["aircraft_id"], p["position"], p["description"], p["part_number"], serial))


def _span(r):
    return "%s to %s, both included" % (r["first"], r["last"]) if r["first"] else "every serial of part %s" % r["part_number"]


def _mark(p, ranges, exclusions, did, by):
    """The mark of one installed part and its sentence, from its serial and its modifications. A serial exactly at
    either end of a range is within it."""
    serial = _plain(p["serial_number"])
    mine = [r for r in ranges if r["part_number"] == p["part_number"]]
    if not serial.isdigit() and any(r["first"] for r in mine):
        return "cannot tell", "No serial number is recorded for it, so whether %s applies cannot be told." % did, mine[0]
    inside = [r for r in mine if not r["first"] or int(r["first"]) <= int(serial) <= int(r["last"])]
    if not inside:
        return "does not apply", "Serial %s is outside %s." % (serial, _and([_span(r) for r in mine])), mine[0]
    r = inside[0]
    said = "Serial %s is within %s" % (serial, _span(r)) if r["first"] else "The directive names %s" % _span(r)
    if not exclusions:
        return "applies", "%s. Comply by %s." % (said, _day(by)), r
    left_out = _and([x["modification"] for x in exclusions])
    if p["modifications"] is None:
        return "cannot tell", ("%s, and its modifications are not recorded, so whether %s is embodied cannot be told."
                               % (said, left_out)), r
    embodied = [x["modification"] for x in exclusions if x["modification"] in p["modifications"]]
    if embodied:
        return "does not apply", "%s, and %s is embodied, which the directive leaves out." % (said, embodied[0]), r
    return "applies", "%s, and %s is not embodied. Comply by %s." % (said, left_out, _day(by)), r


def _rows(case, answer):
    case = checked_read(case)
    ranges, exclusions = check_answer(case, answer)
    worked = case["added_by_the_system"]
    named = {r["part_number"] for r in ranges}
    out = []
    for p in worked["installed_parts"]:
        if p["part_number"] not in named:
            continue
        mark, sentence, r = _mark(p, ranges, exclusions, case["id"], worked["comply_by"])
        places = sorted({r["n"]} | {x["n"] for x in exclusions})
        source = "%s %s %s" % (case["id"], "sentence" if len(places) == 1 else "sentences", _and([str(n) for n in places]))
        out.append({"item": _item(p), "what_the_records_show": _plain(sentence), "source": source, "mark": mark,
                    "aircraft_id": p["aircraft_id"], "position": p["position"], "serial": _plain(p["serial_number"])})
    if not out:
        raise SystemExit("No part installed on the fleet carries part %s, which %s names. A person confirms it. %s"
                         % (_and(sorted(named)), case["id"], NOTHING))
    return out, ranges, exclusions


def table_rows(case, answer):
    """One row for each installed part of a part number the directive names, in the read's order: the part, what code
    found from its serial and modifications, the directive's sentences it rests on, and the mark."""
    rows = _rows(case, answer)[0]
    return [{k: r[k] for k in ("item", "what_the_records_show", "source", "mark")} for r in rows]


def _proposal(rows):
    if any(r["mark"] == "cannot tell" for r in rows):
        return TO_CONFIRM
    if any(r["mark"] == "applies" for r in rows):
        return TO_RAISE
    return NONE_AFFECTED


def summary_lines(case, answer):
    """Four lines; the Saved line comes after them and is written once the system has said the draft was saved. The
    directive's sentences are printed whole, as the directive gives them."""
    case = checked_read(case)
    rows, ranges, exclusions = _rows(case, answer)
    worked = case["added_by_the_system"]
    places = sorted({r["n"] for r in ranges} | {x["n"] for x in exclusions})
    lines = [worked["headline"],
             "The directive: " + " ".join('"%s"' % worked["sentences"][n - 1] for n in places)]
    applies = ["%s %s (s/n %s)" % (r["aircraft_id"], r["position"], r["serial"]) for r in rows if r["mark"] == "applies"]
    if applies:
        lines.append("Draft engineering order: carry out %s on %s, by %s." % (case["id"], "; ".join(applies), _day(worked["comply_by"])))
    else:
        lines.append("No installed part is within the directive's applicability, so no engineering order is drafted.")
    settle = [r["item"] for r in rows if r["mark"] == "cannot tell"]
    lines.append(DECIDES + (" To confirm: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines if _plain(line)]


def save_body(case, answer):
    """The fields of save_directive_applicability_pack, each given to the Tool step as its own argument."""
    case = checked_read(_loaded(case))
    rows = table_rows(case, answer)
    return {"directive_id": case["id"], "rows": rows, "proposal": _proposal(rows),
            "summary": "\n".join(summary_lines(case, answer)), "drafted_by": AUTHOR}


def render_reply(case, answer, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = checked_read(_loaded(case)), _loaded(saved)
    body = save_body(case, answer)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The system did not say that the applicability pack of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = {"rows": body["rows"], "proposal": body["proposal"], "summary": body["summary"]}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("id") != case["id"]:
        raise SystemExit("The saved applicability pack of %s, version %s, does not hold the pack that was built. No reply was "
                         "written. Read the drafts saved on %s before relying on any of them." % (case["id"], draft["version"], case["id"]))
    out = ["Summary"] + summary_lines(case, answer) + ["Saved: version %s %s" % (draft["version"], SAVED), "", HEADING, "",
                                                       COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json answer.json     prints the body of the save
    # python step.py "Prepare the applicability pack for DIR-0603."   prints the directive id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8")),
                                   json.load(open(sys.argv[2], encoding="utf-8"))), indent=1))
    else:
        print(find_directive(" ".join(sys.argv[1:])))
