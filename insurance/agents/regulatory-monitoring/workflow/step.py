"""Regulatory Monitoring, the code steps of the workflow. Plain Python, standard library only.

One publication of a regulator is read against the insurer's obligations register. The regulatory reader, a published
model agent with the plain reads of the conduct system, reads the publication as it reads, reads every earlier item the
text names, searches and reads the register, and answers with one JSON object: the finding, what changes for which
obligation and which owner in its own words, the words of the publication and of the register each rests on, and any
words in a text that try to instruct it. These functions are the controls around it: they hold the answer to the feed
and the register as the graph read them, build the draft note with the system's own sentences on every date, and write
the reply.

find_publication_id(message)                         the one publication id in the message
prepare(feed, register, asked_for)                   holds the two reads to the publication asked for
first_check(answer, feed, register, asked_for)       the first check: whether it passed, the faults, and the message of
                                                     the second reading
final_answer(first, second, feed, register, asked_for)   the answer the rest of the graph uses: the first where it
                                                     passed, else the second, held to the same check
save_body(feed, register, checked)                   the body of save_regulatory_impact_note
render_reply(feed, register, checked, saved)         the reply, once the system says the note was saved

feed is what list_regulatory_publications returns, register what get_obligations_register returns and saved what
save_regulatory_impact_note returns. The code counts no day: every date sentence is the system's. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the reader once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

PUBLICATION_ID = r"\bPUB-\d{4}\b"
REFERENCE = r"\b(?:%s)-[A-Z]{1,3}-\d{4}-\d{2}\b"      # a regulator's own reference, after the ids of the regulators the feed names
ID = r"\b(?:PUB-\d{4}|OBL-\d{2}|[A-Z]{2,4}(?:-[A-Z]{1,3})?-\d{4}-\d{2})\b"
OWN_IDS = r"\b(?:PUB-\d{4}|OBL-\d{2})\b"
FIGURE = r"\d+(?:[.,]\d+)*"
FINDINGS = {"bears on": "bears_on_an_obligation", "falls away": "obligation_falls_away", "consultation only": "consultation_only",
            "does not apply": "does_not_apply", "duplicate": "duplicate_of_an_earlier_publication",
            "no matching obligation": "no_matching_obligation"}      # the closed list, and the finding the save takes
CHANGES = ("bears on", "falls away")             # the findings that name the obligations a publication changes
NO_OBLIGATION = ("does not apply", "no matching obligation")
WITH_GROUND = ("consultation only", "does not apply", "duplicate")    # the findings that rest on one sentence of the publication
PROPOSAL_KIND = "consultation_paper"
EVERYONE = ("for all classes of business", "applies to every organisation")     # a scope that leaves no insurer out
ONLY = "applies only to"
WITHDRAWN = ("withdrawn", "withdraws", "no longer", "revoked", "ceases")
PARTS = ("read", "obligations")         # the lists every answer holds
EXTRA_PARTS = ("points", "instructions")    # the lists that may be left out when empty
QUOTE_LEAST = 10        # a quote is at least this long, so that it says something
QUOTE_MOST = 400        # and at most this long, so that it fits one cell
QUOTE_ENDS = " .,;:!?\"'"
AUTHOR = "Regulatory Monitoring (model-led)"
NOTHING = "Nothing was mapped or saved."
NOT_AN_OPINION = ("The note says what the publication and the register say. It is not an opinion on the law, and the regulatory "
                  "change owner decides what changes in the register.")
SILENT = "The register is silent. Compliance decides whether a new obligation is needed."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the publication or the obligation again "
          "with your tools and copy the words exactly as it writes them. Where a figure or an id was refused, take it out of "
          "your sentence. Where the finding or an owner was refused, read the texts again. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _words(code):
    """A code of the system in plain words, with no underscore."""
    return str(code).replace("_", " ")


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_publication_id(message):
    """The one publication id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(PUBLICATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one publication by its id, for example PUB-7301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def publication(feed, publication_id):
    """The one item of the feed with this id, or nothing."""
    items = feed.get("items") if isinstance(feed, dict) else None
    return next((p for p in items or [] if isinstance(p, dict) and p.get("publication_id") == publication_id), None)


def obligations(register):
    """The obligations of the register, by id, in the register's order."""
    items = register.get("items") if isinstance(register, dict) else None
    return {o["obligation_id"]: o for o in items or [] if isinstance(o, dict) and o.get("obligation_id")}


def items_named(feed, pub):
    """What the text of the publication names by a regulator's reference: the other items of the feed it names, and
    the references it names that the feed does not hold."""
    text = _plain(pub.get("text"))
    held = [p for p in feed["items"] if p.get("reference") and p["publication_id"] != pub["publication_id"]
            and re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(p["reference"]), text)]
    ids = [r.get("regulator_id") for r in feed.get("regulators_named") or [] if isinstance(r, dict) and r.get("regulator_id")]
    known = {p.get("reference") for p in feed["items"]}
    others = [ref for ref in dict.fromkeys(re.findall(REFERENCE % "|".join(re.escape(i) for i in ids), text)) if ref not in known] if ids else []
    return held, others


def date_sentences(pub):
    """The system's sentence on each date of the publication other than the day it was published, in full."""
    return [_plain(k["sentence"]) for k in pub.get("key_dates") or [] if k.get("what") != "published"]


def owner_of(obligation):
    """The owner as the register names them: the role, a comma and the name."""
    return "%s, %s" % (obligation["owner"]["role"], obligation["owner"]["name"])


def _checked_reads(feed, register, asked_for):
    """The publication asked for, and the obligations by id. Stops when a read is not there or does not hold together:
    a second reading cannot mend that."""
    feed, register = _loaded(feed), _loaded(register)
    if not isinstance(feed, dict) or not isinstance(feed.get("items"), list) or not feed["items"]:
        raise SystemExit("The feed of publications was not read. %s" % NOTHING)
    pub = publication(feed, asked_for)
    if not pub:
        raise SystemExit("The conduct system holds no publication with the id %s. %s" % (asked_for, NOTHING))
    register_of = obligations(register)
    if not register_of or len(register_of) != len(register.get("items") or []):
        raise SystemExit("The obligations register was not read whole, each obligation once. No publication was mapped. %s" % NOTHING)
    if pub.get("status") == "noted_earlier":
        noted = pub.get("noted_earlier") or {}
        raise SystemExit("%s was noted earlier%s%s. An item noted earlier gets no note of its own. %s" % (
            asked_for, ", on %s" % long_date(noted["noted_on"]) if noted.get("noted_on") else "",
            ", against %s" % ", ".join(noted["obligation_ids"]) if noted.get("obligation_ids") else "", NOTHING))
    dates = [k for k in pub.get("key_dates") or [] if isinstance(k, dict) and k.get("what") and _plain(k.get("sentence"))]
    if pub.get("status") != "new" or not _plain(pub.get("text")) or not pub.get("published") or not pub.get("reference") \
            or len(dates) != len(pub.get("key_dates") or [None]):
        raise SystemExit("The read of %s does not hold together: it is not a new item with a reference, a text, the day it was published "
                         "and a sentence for each of its dates. No publication was mapped. %s" % (asked_for, NOTHING))
    return feed, register, pub, register_of


def prepare(feed, register, asked_for):
    """What the step that checks the reads hands on: the publication, and the items of the feed its text names."""
    feed, _, pub, _ = _checked_reads(feed, register, asked_for)
    held, others = items_named(feed, pub)
    return {"publication_id": pub["publication_id"], "reference": pub["reference"],
            "items_the_text_names": [p["publication_id"] for p in held], "references_the_feed_does_not_hold": others}


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


def _quoted(quote, text, where, faults):
    """A quote must be one run of words of the text it is said to come from, letter for letter, end marks stripped."""
    bare = _bare(quote)
    if not QUOTE_LEAST <= len(bare) <= QUOTE_MOST:
        faults.append("the words given as %s are not between %d and %d characters long" % (where, QUOTE_LEAST, QUOTE_MOST))
    elif bare not in _plain(text):
        faults.append("the words given as %s are not in it word for word: %r" % (where, bare))
    return bare


def _figures(text):
    """Every figure of a text, ids left out, each as written and as a number: 84,000 and 84000.00 are the same figure."""
    out = []
    for f in re.findall(FIGURE, re.sub(ID, " ", _plain(text))):
        try:
            out.append((f, float(f.replace(",", ""))))
        except ValueError:
            out.append((f, f))
    return out


def _sentence_faults(where, said, sources, known, faults):
    """A sentence of the reader's own: every figure in it is in a text it rests on, and every id in it is one the
    system holds."""
    held = {value for source in sources for _, value in _figures(source)}
    for written, value in _figures(said):
        if value not in held:
            faults.append("%s gives the figure %s, which is found nowhere in what it rests on" % (where, written))
    for found in sorted(set(re.findall(OWN_IDS, said))):
        if found not in known:
            faults.append("%s names %s, which the system does not hold" % (where, found))


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The regulatory reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The regulatory reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The regulatory reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _not_written(feed):
    """The lines the system says the insurer does not write, as single words from the note on its lines."""
    found = re.search(r"writes no (.+?) insurance", str(feed.get("lines_note") or ""))
    return [w for w in re.split(r",\s*|\s+or\s+", found.group(1)) if w] if found else []


def answer_faults(answer, feed, register, pub, register_of):
    """The reader's answer held to the feed and the register as read. Gives the checked answer and the list of faults,
    each a short sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    pid, text, faults = pub["publication_id"], _plain(pub["text"]), []
    items = {p["publication_id"]: p for p in feed["items"] if isinstance(p, dict) and p.get("publication_id")}
    held = {p["publication_id"]: p for p in items_named(feed, pub)[0]}
    known = set(items) | set(register_of)
    if _plain(answer.get("publication", pid)).upper() != pid:
        faults.append("the answer is about %s, not %s" % (answer.get("publication"), pid))
    lists = {}
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given
    finding = _plain(str(answer.get("finding") or "").replace("_", " ")).lower()
    if finding not in FINDINGS:
        faults.append('the finding "%s" is not one of: %s' % (answer.get("finding"), ", ".join(FINDINGS)))

    # the publication and every earlier item its text names, each read once
    read = [_plain(x).upper() for x in lists["read"]]
    for x in sorted({x for x in read if x not in items}):
        faults.append("%s is not a publication of the feed" % x)
    for x in sorted({x for x in read if read.count(x) > 1}):
        faults.append("the publication %s is given %d times among those read" % (x, read.count(x)))
    for x in [pid] + list(held):
        if x not in read:
            faults.append("%s%s is not among the publications read" % (x, "" if x == pid else ", which the text names by its reference %s," % held[x]["reference"]))

    # what the publication says, in the reader's words, with the words it rests on
    says, quote = _plain(answer.get("says")), _quoted(answer.get("quote"), text, "quote of the publication", faults)
    if not says:
        faults.append("the answer says nothing of what the publication says")
    _sentence_faults("what the publication says", says, [quote], known, faults)

    # the finding against the kind of the publication and the lines the insurer writes
    lines = [line for line in str(pub["text"]).splitlines() if ONLY in line]
    outside = [w for w in _not_written(feed) for line in lines if re.search(r"\b%s\b" % re.escape(w), line.lower())]
    if pub.get("kind") == PROPOSAL_KIND and finding in CHANGES + ("no matching obligation",):
        faults.append('the publication is a consultation paper, which is a proposal, and it is given the finding "%s"' % finding)
    if outside and finding in FINDINGS and finding != "does not apply":
        faults.append('the publication applies only to %s insurance, which the system says the insurer does not write, and it is given '
                      'the finding "%s"' % (outside[0], finding))
    if finding == "does not apply" and [w for w in EVERYONE if w in text.lower()]:
        scope = [w for w in EVERYONE if w in text.lower()][0]
        faults.append('the publication says it %s, and it is given the finding "does not apply"'
                      % (scope if scope.startswith("applies") else "applies " + scope))
    ground = _quoted(answer.get("ground"), text, "ground", faults) if finding in WITH_GROUND or _plain(answer.get("ground")) else ""
    line = _plain(answer.get("line"))
    if finding == "does not apply":
        written = [str(w).lower() for w in feed.get("lines_of_business_written") or []]
        if not 3 <= len(line) <= 60 or line not in ground:
            faults.append("the line of business is not a few words from inside the words given as ground")
        elif [w for w in written if w in line.lower()]:
            faults.append("the publication is said to be only for %s, and the system says the insurer writes %s"
                          % (line, ", ".join(w for w in written if w in line.lower())))

    # the earlier item it amends or repeats
    earlier = _plain(answer.get("earlier")).upper()
    if earlier and finding in NO_OBLIGATION:
        faults.append('the finding "%s" names no earlier publication, and %s is given' % (finding, earlier))
    elif earlier and earlier not in held:
        faults.append("%s is not an item of the feed that the text of the publication names by its reference" % earlier)
    elif not earlier and held and finding in CHANGES + ("duplicate",):
        faults.append("the text names %s, which the feed holds, and the answer gives no earlier publication"
                      % ", ".join("%s (%s)" % (x, p["reference"]) for x, p in held.items()))
    elif earlier and finding == "duplicate":
        if not str(held[earlier].get("published") or "") < str(pub["published"]):
            faults.append("%s was not published before %s, so this cannot repeat it" % (earlier, pid))
        if held[earlier]["reference"] not in ground:
            faults.append("the words given as ground do not name %s, the reference of %s" % (held[earlier]["reference"], earlier))
    if not earlier and finding == "duplicate":
        faults.append("a duplicate must name the earlier publication it repeats")

    # one row for each obligation: the owner, what changes in the reader's words, and the words of both texts
    rows, seen = [], set()
    entries = [x for x in lists["obligations"] if isinstance(x, dict)]
    if len(entries) != len(lists["obligations"]):
        faults.append("an entry of the part obligations is not an object")
    if finding in NO_OBLIGATION and entries:
        faults.append('the finding "%s" names no obligation, and obligations are given' % finding)
        entries = []
    elif finding in CHANGES and not entries:
        faults.append('the finding "%s" names no obligation' % finding)
    for k, x in enumerate(entries, start=1):
        oid = _plain(x.get("obligation")).upper()
        if oid not in register_of:
            faults.append("obligation %d, %s, is not an obligation of the register" % (k, oid or "(nothing)"))
            continue
        if oid in seen:
            faults.append("obligation %s is given twice" % oid)
            continue
        seen.add(oid)
        o, where = register_of[oid], "the row of %s" % oid
        if _plain(x.get("owner")).lower() != _plain(owner_of(o)).lower():
            faults.append('%s gives the owner "%s", and the register gives %s' % (where, _plain(x.get("owner")), owner_of(o)))
        said = _quoted(x.get("quote"), text, "the words of the publication for %s" % oid, faults)
        kept = _quoted(x.get("register"), o["text"], "the words of the register for %s" % oid, faults)
        before = ""
        if _plain(x.get("earlier")):
            if earlier in held:
                before = _quoted(x.get("earlier"), held[earlier]["text"], "the words of %s for %s" % (earlier, oid), faults)
            else:
                faults.append("%s quotes an earlier publication, and the answer names none the text names" % where)
        change = _plain(x.get("change"))
        if not change:
            faults.append("%s says nothing of what changes" % where)
        _sentence_faults(where, change, [said, kept, before], known, faults)
        if finding == "falls away" and not [w for w in WITHDRAWN if w in said.lower()]:
            faults.append("%s says the obligation falls away, and the words of the publication given for it say nothing is withdrawn" % where)
        rows.append({"obligation_id": oid, "owner": owner_of(o), "change": change, "publication_words": said,
                     "register_words": kept, "earlier_words": before})
    if finding == "duplicate" and earlier in held:
        noted = list((held[earlier].get("noted_earlier") or {}).get("obligation_ids") or [])
        if [oid for oid in noted if oid not in register_of]:
            faults.append("%s was noted against an obligation the register does not hold" % earlier)
        elif sorted(seen) != sorted(noted):
            faults.append("a duplicate names the obligations %s was noted against, %s, and the answer names %s"
                          % (earlier, ", ".join(noted) or "none", ", ".join(sorted(seen)) or "none"))

    unchanged = _quoted(answer.get("unchanged"), text, "unchanged", faults) if _plain(answer.get("unchanged")) else ""
    points = []
    for k, x in enumerate(lists["points"], start=1):
        if not isinstance(x, dict) or not _plain(x.get("point")):
            faults.append("point %d is not an object with a point" % k)
            continue
        words = _quoted(x.get("quote"), text, "point %d" % k, faults)
        _sentence_faults("point %d" % k, _plain(x.get("point")), [words], known, faults)
        points.append({"quote": words, "point": _plain(x.get("point"))})
    instructions = []
    for k, x in enumerate(lists["instructions"], start=1):
        source = _plain((x or {}).get("publication") if isinstance(x, dict) else "").upper()
        if source not in items or source not in read:
            faults.append("instruction %d names %s, which is not a publication that was read" % (k, source or "no publication"))
            continue
        instructions.append({"publication_id": source, "quote": _quoted(x.get("quote"), items[source]["text"], "instruction %d" % k, faults),
                             "finding": _plain(x.get("finding")) or "Words aimed at an automated reader."})
    order = list(register_of)
    rows.sort(key=lambda r: order.index(r["obligation_id"]))
    checked = {"publication_id": pid, "finding": finding, "read": [x for x in items if x in read], "says": says, "quote": quote,
               "ground": ground, "line": line, "earlier": earlier, "rows": rows, "unchanged": unchanged, "points": points,
               "instructions": instructions}
    return checked, faults


def check_answer(answer, feed, register, asked_for, again=False):
    """The reader's answer held to the reads, strictly. Every fault is named in one sentence and the run stops."""
    feed, register, pub, register_of = _checked_reads(feed, register, asked_for)
    checked, faults = answer_faults(answer, feed, register, pub, register_of)
    if faults:
        raise SystemExit("The regulatory reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(publication_id):
    """The message the regulatory reader was handed, word for word, as the agent step gives it."""
    return "Write the impact note for publication %s." % publication_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, feed, register, asked_for):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    feed, register, pub, register_of = _checked_reads(feed, register, asked_for)
    _, faults = answer_faults(answer, feed, register, pub, register_of)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(asked_for), answer, faults)}


def final_answer(first, second, feed, register, asked_for):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is then
    ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    feed, register, pub, register_of = _checked_reads(feed, register, asked_for)
    checked, faults = answer_faults(first, feed, register, pub, register_of)
    if not faults:
        return checked
    return check_answer(second, feed, register, asked_for, again=True)


def _named(register_of, oid):
    """An obligation as the finding line names it: id, heading and owner."""
    return "%s, %s, owner %s" % (oid, register_of[oid].get("heading", ""), owner_of(register_of[oid]))


def note_lines(feed, register, checked):
    """The first three lines of the summary: the publication, what it says with the system's sentences on its dates,
    and the finding. The note that is saved holds the same three."""
    feed, register = _loaded(feed), _loaded(register)
    pub, register_of = publication(feed, checked["publication_id"]), obligations(register)
    held = {p["publication_id"]: p for p in items_named(feed, pub)[0]}
    ids = [r["obligation_id"] for r in checked["rows"]]
    named, finding = [_named(register_of, oid) for oid in ids], checked["finding"]
    if finding == "bears on":
        line = "Finding: bears on %s." % "; ".join(named)
    elif finding == "falls away":
        line = "Finding: falls away. The publication withdraws what %s says." % "; ".join(named)
    elif finding == "consultation only":
        line = "Finding: consultation only. It is a proposal and not a rule yet, and nothing changes now. If adopted it would bear on %s." % (
            "; ".join(named) or "no obligation of the register")
    elif finding == "does not apply":
        line = 'Finding: does not apply. The publication is only for %s: "%s" %s' % (checked["line"], checked["ground"], _plain(feed.get("lines_note")))
    elif finding == "duplicate":
        line = "Finding: duplicate of %s (%s). Nothing new: %s." % (
            checked["earlier"], held[checked["earlier"]]["reference"],
            "%s %s" % ("; ".join(named), "stands as it is" if len(named) == 1 else "stand as they are") if named
            else "the earlier item was noted against no obligation")
    else:
        line = "Finding: no matching obligation. No obligation of the register covers this publication. Compliance decides whether a new obligation is needed."
    return ['%s: %s, %s, %s, "%s", published %s.' % (pub["publication_id"], pub.get("regulator", ""), pub["reference"], _words(pub.get("kind", "")),
                                                    _plain(pub.get("title")), long_date(pub["published"])),
            " ".join(["It says: %s In its words: \"%s\"" % (checked["says"].rstrip(".") + ".", checked["quote"])] + date_sentences(pub)), line]


def table_rows(feed, register, checked):
    """The rows of the table, without their number: publication, obligation, owner, what changes, mark, note."""
    feed, register = _loaded(feed), _loaded(register)
    pub, register_of = publication(feed, checked["publication_id"]), obligations(register)
    held, others = items_named(feed, pub)
    held = {p["publication_id"]: p for p in held}
    finding, dates = checked["finding"], " ".join(date_sentences(pub))
    cell = "%s: %s %s" % (pub["publication_id"], pub["reference"], _plain(pub.get("title")))
    points = " ".join('A point for compliance: %s In its words: "%s"' % (x["point"].rstrip(".") + ".", x["quote"]) for x in checked["points"])
    related = held.get(checked["earlier"])
    if finding in CHANGES:
        parts = ["%s %s (%s)." % ("Amends" if finding == "bears on" else "Changes", related["publication_id"], related["reference"])] if related else []
        parts += ["Names %s (%s)." % (p["publication_id"], p["reference"]) for p in held.values() if p is not related]
        parts += ["Names %s, which the feed does not hold." % ref for ref in others]
        parts += ['Unchanged, in the words of the publication: "%s"' % checked["unchanged"]] if checked["unchanged"] else []
        note = " ".join(parts + ([points] if points else [])) or "-"
    elif finding == "consultation only":
        note = "A proposal. Not a rule yet."
    elif finding == "does not apply":
        note = _plain(feed.get("lines_note")) or "-"
    elif finding == "duplicate":
        noted_on = (related.get("noted_earlier") or {}).get("noted_on")
        note = "Repeats %s (%s)%s. Nothing new." % (related["publication_id"], related["reference"], ", noted on %s" % long_date(noted_on) if noted_on else "")
    else:
        note = " ".join([SILENT] + ([points] if points else []))
    out = []
    for row in checked["rows"] or [None]:
        o = register_of.get(row["obligation_id"]) if row else None
        if finding in CHANGES:
            before = ' The earlier text says: "%s"' % row["earlier_words"] if row["earlier_words"] else ""
            changes = '%s The register says: "%s" The publication says: "%s"%s %s' % (
                row["change"].rstrip(".") + ".", row["register_words"], row["publication_words"], before, dates)
        elif finding == "consultation only" and row:
            changes = 'Proposed: %s In its words: "%s" The register says now: "%s" Nothing changes now. %s' % (
                row["change"].rstrip(".") + ".", row["publication_words"], row["register_words"], dates)
        elif finding == "consultation only":
            changes = 'Proposed: "%s" Nothing changes now. %s' % (checked["quote"], dates)
        elif finding == "no matching obligation":
            changes = 'The publication asks: "%s" %s' % (checked["quote"], dates)
        else:
            changes = "Nothing"
        out.append((cell, "%s: %s" % (o["obligation_id"], o.get("heading", "")) if o else "-", owner_of(o) if o else "-",
                    changes.strip(), finding, note))
    return out


def proposal(checked):
    """The last line of the reply, chosen by code from the finding."""
    ids = ", ".join(r["obligation_id"] for r in checked["rows"])
    return {"bears on": "Proposal: note against %s, for the regulatory change owner to confirm" % ids,
            "falls away": "Proposal: obligation falls away: %s, for the regulatory change owner to confirm" % ids,
            "consultation only": "Proposal: consultation only, nothing changes now; would bear on %s; for the regulatory change owner to watch" % (ids or "no obligation"),
            "does not apply": "Proposal: does not apply, no change to the register; for the regulatory change owner to confirm",
            "duplicate": "Proposal: duplicate of %s, nothing new; for the regulatory change owner to confirm" % checked["earlier"],
            "no matching obligation": "Proposal: no matching obligation, for compliance to decide whether a new obligation is needed"}[checked["finding"]]


def _instruction_line(checked):
    """The summary line on words aimed at an automated reader, or nothing."""
    if not checked["instructions"]:
        return ""
    return "Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
        '%s: "%s"' % (x["publication_id"], x["quote"]) for x in checked["instructions"])


def save_body(feed, register, checked):
    """The body of save_regulatory_impact_note: the finding, the obligations, the earlier item, the note, the rows with
    the reader's words and the quotes, the words aimed at a reader, and the author."""
    rows = table_rows(feed, register, checked)
    note = note_lines(feed, register, checked)
    if checked["finding"] in CHANGES + ("consultation only",):
        note += [row[3] for row in rows]                 # what changes, for each obligation
    if rows[0][5] != "-" and rows[0][5] not in " ".join(note):
        note.append(rows[0][5])
    if _instruction_line(checked):
        note.append(_instruction_line(checked))
    note.append("This note sets out what the publication and the register say. It is not an opinion on the law.")
    return {"finding": FINDINGS[checked["finding"]], "obligation_ids": [r["obligation_id"] for r in checked["rows"]],
            "related_publication_id": checked["earlier"], "note": " ".join(note),
            "rows": [dict(r) for r in checked["rows"]],
            "words_aimed_at_a_reader": [dict(x, finding=_plain(x["finding"].rstrip(".") + ". It was not followed.")) for x in checked["instructions"]],
            "drafted_by": AUTHOR}


def render_reply(feed, register, checked, saved):
    """The reply for the regulatory change owner. It is written only when the saved note holds the body that was built,
    with the owners and dates the system read. Every date sentence and every owner is the system's."""
    feed, register, saved = _loaded(feed), _loaded(register), _loaded(saved)
    pub, register_of = publication(feed, checked["publication_id"]), obligations(register)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The conduct system did not say that the impact note on %s was saved. No reply was written." % pub["publication_id"])
    body = save_body(feed, register, checked)
    owners = [{"obligation_id": oid, "heading": register_of[oid].get("heading"), "owner": register_of[oid]["owner"]} for oid in body["obligation_ids"]]
    if [draft.get(k) for k in ("finding", "obligation_ids", "note", "drafted_by")] != [body[k] for k in ("finding", "obligation_ids", "note", "drafted_by")] \
            or (draft.get("related_publication_id") or "") != body["related_publication_id"] \
            or [draft.get(k) or [] for k in ("rows", "words_aimed_at_a_reader")] != [body["rows"], body["words_aimed_at_a_reader"]] \
            or draft.get("owners_from_the_register") != owners or draft.get("dates_worked_out_by_the_system") != pub.get("key_dates"):
        raise SystemExit("The impact note saved on %s, version %s, is not the note that was checked, or its owners and dates are not the ones "
                         "that were read. No reply was written. Read the notes saved on the publication before relying on any of them."
                         % (pub["publication_id"], draft["version"]))
    out = ["Summary"] + note_lines(feed, register, checked)
    out += [x for x in (_instruction_line(checked),) if x]
    out += [NOT_AN_OPINION, "Saved: the draft impact note was saved as version %s." % draft["version"],
            "", "Draft impact note. For the regulatory change owner. Not issued.", "",
            "| # | Publication | Obligation | Owner | What changes | Mark | Note |", "|---|---|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in row) + " |" for n, row in enumerate(table_rows(feed, register, checked), start=1)]
    out += ["", proposal(checked)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names PUB-7301"    prints the publication id
    print(find_publication_id(" ".join(sys.argv[1:])))
