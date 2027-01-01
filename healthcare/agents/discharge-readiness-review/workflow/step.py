"""Discharge Readiness Review, the code steps of the workflow. Plain Python, standard library only.

The organisation's inpatient system measures an admission against the discharge criteria DC-1 to DC-9: who recorded
medically optimised and whether that is the consultant responsible, the pharmacy record, the transport, the receiving
provider's start against the expected date of discharge, the follow-up, the safeguarding plan, the equipment, the
agreement and the discharge letter. It gives the length of stay, the days to the expected date, each delay record with
its source, the register's flag, and the places where two records can give different accounts that it finds from times
and dates alone (records_that_may_disagree). Those measures still decide the rows and the proposal. What the system
cannot measure is what the words say: the nursing notes, the ward's notes, the receiving provider's words, the capacity
record, the transport record and a destination written in words. The discharge reader, a published model agent with the
plain reads of the inpatient system, reads the admission, sets each text beside the criterion it bears on, and answers
with one JSON object: findings for the consultant and the ward manager, each with the criterion it bears on, the record
it rests on, the words quoted and a mark (nothing to raise, to look at), and any words aimed at an automated reader found
in a text. These functions are the controls around it: they read the records the answer names, hold the answer to them,
check that every text a person wrote was read and that every place the system lists is marked to look at, write the
rows out of the system's measures, keep the rules' proposal (a finding can only make it stricter) and write the reply.

find_encounter(message)                               the one admission the message names, such as ENC-7101
checked_read(case, asked)                             holds the readiness read to the admission asked for and to itself
written_texts(case)                                   every text a person wrote in the admission, each with where it is
answer_ids(answer, case, asked)                       the records to read for an answer: the admission, what it names and
                                                      every id the answer names
chosen_ids(first, second, result, case, asked)        the same, for the answer the rest of the graph uses
first_check(answer, case, records, asked)             the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, case, first_records, records, asked)
                                                      the answer the rest of the graph uses: the first where it passed,
                                                      else the second, held to the same check, or stop
checked_summary(checked)                              what was checked, in short
save_body(checked, case)                              the arguments of save_discharge_readiness
render_reply(case, body, saved)                       the reply, once the system says the draft was saved

case is what get_discharge_readiness returns, records what read_ward_records returns for the ids answer_ids gives, and
saved what save_discharge_readiness returns. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the discharge reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.

A missed finding is caught in two ways. Every text a person wrote in the admission must be quoted by a finding or an
instruction, and the fault names each text left unread. Every place the system lists where two records may disagree must
have a finding on its criterion marked to look at. A second answer that still misses one stops the run.
"""
import json
import re
import sys

PATTERN = r"(?i)\bENC-\d+\b(?!-\d)"
ID = r"\b(?:ENC|PAT|PRC)-\d+\b"
TAG = r"\b[A-Z][A-Z0-9]*-\d+[A-Z]?\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\d{4}-\d{2}-\d{2}"
QUOTE_ENDS = " .,;:!?\"'"
DECISION = r"(?i)\b(?:acceptable|unacceptable|safe|unsafe|safely|approve|approved|approval|recommend|recommends|recommended|advise|advised)\b|\b(?:fit|ready|well enough|cleared) (?:to|for) (?:leave|go home|go|discharge|be discharged)\b|\b(?:can|may|could) (?:go home|leave|be discharged|stay|remain|wait|be left)\b|\b(?:is|are) in order\b|\b(?:should|must|needs? to|ought to) (?:be )?(?:discharge|discharged|book|booked|give|given|start|started|stop|stopped|change|changed|call|called|escalate|escalated|chase|chased)\b"
CHOOSING = r"(?i)\b(?:is|are) (?:right|wrong|correct|incorrect|mistaken|in error|the mistake|to be believed)\b|\bthe (?:right|correct) (?:one|record)\b"
CAUSE = r"(?i)\bavoidable delay\b|\bdelay(?:ed)? (?:is |was )?(?:due to|caused by|because of)\b|\bdelayed by\b"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NAMED = "admission"
EXAMPLE = "ENC-7101"
AUTHOR = "Discharge Readiness Review (model-led)"
NOTHING = "Nothing was saved."
MOST_IDS = 40
CRITERIA = ("DC-1", "DC-2", "DC-3", "DC-4", "DC-5", "DC-6", "DC-7", "DC-8", "DC-9")
NO_CRITERION = "none"
STANDINGS = ("met", "not met", "not needed", "disagree", "rules silent")
OPEN = ("not met", "disagree", "rules silent")
SILENT = "for the ward manager, the rules do not cover it"
DISAGREE = "for the ward manager, the records disagree"
STILL_OPEN = "for the ward manager, criteria still open"
MET_ALL = "for the consultant, every criterion met"
LOOK = "for the consultant, findings in the words to look at"
READER_MARKS = ("nothing to raise", "to look at")
RAISED = "to look at"
INSTRUCTION = "instruction in a text"
DELAY = "delay on record"
FLAG = "flag on record"
DELAY_OPENS = "Delay on record: "
NO_REASON = "No record gives a reason for the stay since, and none is named."
ON_THE_DAY = "The start is on the expected date of discharge, which meets the rule."
NEITHER = "neither is chosen"
READ_KEYS = ("id", "patient_id", "ward_id", "bed_id", "reason_for_admission", "consultant_responsible_id",
             "expected_discharge_on", "destination", "destination_in_words", "transport", "delay_records",
             "nursing_notes", "ward_notes", "receiving_provider", "capacity_record", "added_by_the_organisation")
WORKED_KEYS = ("patient", "ward", "consultant_responsible", "admitted_written_out", "length_of_stay_days",
               "days_to_expected_discharge", "expected_discharge_sentence", "delay_records", "delay_sentence", "flag",
               "criterion_measures", "standing_by_criterion", "records_that_may_disagree")
MEASURE_KEYS = ("criterion", "title", "standing", "sentence", "source")
LEFT_OUT = ("added_by_the_organisation", "drafts_on_file")
SAVED_KEYS = ("rows", "proposal", "summary", "findings")
DECIDES = "The consultant decides discharge."
SETTLES = "The consultant decides discharge and the ward manager settles what is open."
LOOKS_FIRST = "The consultant decides discharge, with the findings in the words to look at first."
HEADING = "Draft discharge readiness review. For the ward manager. Not issued."
READ_HEADING = "What the discharge reader found in the words, beside the criteria. For the consultant and the ward manager."
SAVED = "Saved: version %s of the review is saved as a draft. The admission is unchanged."
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record writes them. Where a text was left unread, read it and add a finding "
          "that quotes it. Where a place the system lists was not marked, add a finding on its criterion marked to look "
          "at. Where a figure, a tag or a word of decision or advice was refused, take it out of your sentence. Give the "
          "object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _once(ids):
    """The ids in their order, each once."""
    out = []
    for i in ids:
        if i not in out:
            out.append(i)
    return out


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def _when(iso):
    """2026-11-30T12:40 as 30 Nov 2026 at 12:40, and 2026-11-30 as 30 Nov 2026."""
    iso = str(iso or "")
    if not re.match(ISO_DAY, iso):
        return iso
    day = "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])
    return day + (" at %s" % iso[11:16] if len(iso) >= 16 else "")


def find_encounter(message):
    """The one admission id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (encounter_id: ENC-7101 or encounter_id ENC-7101), in the form as JSON ({"encounter_id": "ENC-7101"}), or with the
    field again after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for ident in re.findall(PATTERN, str(message or "")):
        ident = ident.upper()
        if ident not in found:
            found.append(ident)
    if not found:
        raise SystemExit("The message names no %s. Give the admission's id, for example %s. %s" % (NAMED, EXAMPLE, NOTHING))
    if len(found) > 1:
        raise SystemExit("The message must name one %s, and it names %s. %s" % (NAMED, _and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _measures(case):
    return _worked(case)["criterion_measures"]


def _measure(case, criterion):
    return [m for m in _measures(case) if m["criterion"] == criterion][0]


def _proposal(case):
    """The rules' proposal: the first of the four that holds. A delay row or a flag row changes nothing here."""
    marks = [m["standing"] for m in _measures(case)]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if "not met" in marks:
        return STILL_OPEN
    return MET_ALL


def _measure_faults(case):
    """Each standing held to the record beside it, where the read gives the record."""
    faults, worked = [], _worked(case)
    edd = case["expected_discharge_on"]
    dc1 = _measure(case, "DC-1")
    by = (dc1.get("facts") or {}).get("by")
    if dc1["standing"] == "met" and by != case["consultant_responsible_id"]:
        faults.append("DC-1 is met by an entry of %s, who is not the consultant responsible" % by)
    if dc1["standing"] == "not met" and by and by == case["consultant_responsible_id"]:
        faults.append("DC-1 is not met with an entry by the consultant responsible")
    for m in _measures(case):
        if m["standing"] == "disagree" and NEITHER not in m["sentence"]:
            faults.append("%s is disagree without both records standing and neither chosen" % m["criterion"])
        if m["standing"] == "rules silent" and m["criterion"] != "DC-4":
            faults.append("%s is rules silent, and only the destination under DC-4 can be" % m["criterion"])
    dc4 = _measure(case, "DC-4")
    if (dc4["standing"] == "rules silent") is not (case["destination"] is None):
        faults.append("DC-4 is %s for the destination %s" % (dc4["standing"], case["destination"] or case["destination_in_words"]))
    start = (dc4.get("facts") or {}).get("starts_on")
    if start and (dc4["standing"] == "met") is not (start <= edd):
        faults.append("DC-4 is %s with a start on %s and the expected date of discharge on %s" % (dc4["standing"], start, edd))
    if start and start == edd and ON_THE_DAY not in dc4["sentence"]:
        faults.append("DC-4 starts on the expected date of discharge and its sentence does not say that meets the rule")
    transport = case["transport"] or {}
    dc3 = _measure(case, "DC-3")
    if transport.get("kind") == "booked" and (dc3["standing"] == "met") is not (str(transport.get("at"))[:10] <= edd):
        faults.append("DC-3 is %s with transport booked for %s and the expected date of discharge on %s" % (
            dc3["standing"], transport.get("at"), edd))
    flag = worked["flag"]
    dc6 = _measure(case, "DC-6")
    if (dc6["standing"] == "not needed") is not (not flag or flag.get("kind") != "safeguarding"):
        faults.append("DC-6 is %s and the register's flag is %s" % (dc6["standing"], (flag or {}).get("kind") or "none"))
    if flag and (flag.get("patient_id") != case["patient_id"] or not _plain(flag.get("sentence"))
                 or not _plain(flag.get("reason")) or flag.get("reason") not in flag.get("sentence")):
        faults.append("the flag is not the register's flag of %s with its reason in its sentence" % case["patient_id"])
    delays = worked["delay_records"]
    if len(delays) != len(case["delay_records"]):
        faults.append("the read gives %d delay records and the encounter holds %d" % (len(delays), len(case["delay_records"])))
    elif delays:
        if not worked["delay_sentence"].startswith(DELAY_OPENS) or any(
                not _plain(x.get("source")) or not _plain(x.get("sentence")) or x["sentence"] not in worked["delay_sentence"]
                for x in delays):
            faults.append("the delay sentence does not give each delay record with its source")
    elif worked["delay_sentence"].startswith(DELAY_OPENS):
        faults.append("the delay sentence names a delay and no record gives one")
    elif worked["days_to_expected_discharge"] < 0 and NO_REASON not in worked["delay_sentence"]:
        faults.append("the expected date of discharge has passed and the delay sentence does not say no record gives a reason")
    for item in worked["records_that_may_disagree"]:
        if not isinstance(item, dict) or item.get("criterion") not in CRITERIA or not _plain(item.get("sentence")):
            faults.append("a place where records may disagree has no criterion of DC-1 to DC-9 or no sentence")
    return faults


def checked_read(case, asked=""):
    """The read of the admission's discharge readiness, held to the admission asked for and to the parts the review is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the admission did not come back as one discharge readiness read. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the admission that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["criterion_measures"] or not (worked["patient"] or {}).get("id"):
        raise SystemExit("The inpatient system gives no measure or no patient for %s, so there is nothing to review. %s"
                         % (case["id"], NOTHING))
    faults = []
    for m in worked["criterion_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["standing"] not in STANDINGS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["criterion"], m["standing"], ", ".join(STANDINGS)))
        elif not _plain(m["title"]) or not _plain(m["sentence"]) or not _plain(m["source"]):
            faults.append("the measure of %s has no title, sentence or source" % m["criterion"])
    if not faults and tuple(m["criterion"] for m in worked["criterion_measures"]) != CRITERIA:
        faults.append("the measures are of %s and a review gives %s" % (
            ", ".join(m["criterion"] for m in worked["criterion_measures"]), ", ".join(CRITERIA)))
    if not faults and worked["standing_by_criterion"] != {m["criterion"]: m["standing"] for m in worked["criterion_measures"]}:
        faults.append("the standing of each criterion is not the standing of its measure")
    if not faults and not isinstance(worked["records_that_may_disagree"], list):
        faults.append("the records that may disagree are not a list")
    if not faults:
        faults += _measure_faults(case)
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def written_texts(case):
    """Every text a person wrote in the admission as held, each with where it stands: each nursing note, each ward note,
    the receiving provider's words, the capacity record's words, the transport record's words and the destination
    written in words. The system reads none of them."""
    out = []
    for n in case.get("nursing_notes") or []:
        out.append(("the nursing note of %s" % _when(n.get("at")), n.get("says")))
    for n in case.get("ward_notes") or []:
        out.append(("the ward's note of %s" % _when(n.get("at")), n.get("says")))
    provider = case.get("receiving_provider") or {}
    if provider.get("says"):
        out.append(("the receiving provider's record of %s" % _when(provider.get("recorded_at")), provider["says"]))
    capacity = case.get("capacity_record") or {}
    if capacity.get("says"):
        out.append(("the capacity record of %s" % _when(capacity.get("at")), capacity["says"]))
    transport = case.get("transport") or {}
    if transport.get("says"):
        out.append(("the transport record", transport["says"]))
    if case.get("destination_in_words"):
        out.append(("the destination written in words", case["destination_in_words"]))
    return [(where, _plain(text)) for where, text in out if _plain(text)]


def _named(case):
    """The records the admission names: its patient and its consultant responsible."""
    return _once([case["patient_id"], case["consultant_responsible_id"]])


def answer_ids(answer, case, asked=""):
    """The ids to read so that an answer can be checked: the admission, the records it names and every id the answer
    names, as one text for the read of named records. An answer that is not JSON gives the ids its text holds."""
    case = checked_read(case, asked)
    said = [i.upper() for i in re.findall(ID, str(answer or ""), re.I)]
    ids = _once([case["id"]] + _named(case) + said)
    return {"ids": ", ".join(ids[:MOST_IDS])}


def chosen_ids(first, second, result, case, asked=""):
    """The ids to read for the answer the rest of the graph uses: the first where the first check passed, else the second."""
    passed = (_loaded(result) or {}).get("passed") is True
    return answer_ids(first if passed else second, case, asked)


def _reads(case, records, asked=""):
    """The readiness read and the read of named records, checked against each other. A read that does not fit stops the
    run: a second reading cannot mend it."""
    case = checked_read(case, asked)
    records = _loaded(records)
    eid = case["id"]
    if not isinstance(records, dict) or not isinstance(records.get("items"), list) or not isinstance(records.get("not_held"), list):
        raise SystemExit("The records named for %s were not read. %s" % (eid, NOTHING))
    held = {}
    for item in records["items"]:
        if isinstance(item, dict) and item.get("id") and isinstance(item.get("held"), dict):
            held[str(item["id"]).upper()] = item["held"]
    received = {k: v for k, v in case.items() if k not in LEFT_OUT and k != "demo_data"}
    if {k: v for k, v in (held.get(eid) or {}).items() if k != "demo_data"} != received:
        raise SystemExit("The admission %s as read with its records is not the admission of the readiness read. %s" % (eid, NOTHING))
    absent = [i for i in _named(case) if i not in held]
    if absent:
        raise SystemExit("The inpatient system does not give %s, which %s names. %s" % (_and(absent), eid, NOTHING))
    return {"case": case, "held": held, "not_held": [str(i).upper() for i in records["not_held"]]}


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    if record is None or isinstance(record, bool):
        return []
    return [_plain(record)]


def held_records(r):
    """Each record a finding may rest on, by its id, as the texts it holds."""
    return {rid: _texts(record) for rid, record in r["held"].items()}


def _with_days(texts):
    """The texts, and each date they write as 2026-11-29 also as 29 Nov 2026."""
    return texts + ["%d %s %s" % (int(d[8:10]), MONTHS[int(d[5:7]) - 1], d[:4]) for t in texts for d in re.findall(ISO_DAY, t)]


def _row_texts(r, source, said, held):
    """The texts a finding may take a figure, a time or a tag from: the record it quotes, the admission, every record its
    sentence names, and the system's measures and sentences of the admission."""
    worked = _worked(r["case"])
    out = list(held.get(source, [])) + list(held[r["case"]["id"]])
    for i in _once(re.findall(ID, said)):
        out += list(held.get(i, []))
    out += [_plain("%s %s %s %s" % (m["criterion"], m["title"], m["sentence"], m["source"])) for m in _measures(r["case"])]
    out += [_plain(worked[k]) for k in ("expected_discharge_sentence", "delay_sentence", "consultant_responsible",
                                        "admitted_written_out") if worked.get(k)]
    out += [_plain("%s %s" % ((worked.get("ward") or {}).get("id"), (worked.get("ward") or {}).get("name")))]
    out += [_plain(x.get("sentence")) for x in worked["records_that_may_disagree"]]
    if worked["flag"]:
        out.append(_plain(worked["flag"].get("sentence")))
    return _with_days(out)


def _sentence_faults(where, said, texts, r, held):
    """A sentence of the reader's own: every record id one the run read, every tag and every figure found in the
    records of its row, no word of decision or advice, no choice between two records and no cause of a delay."""
    faults = []
    for i in _once(re.findall(ID, said)):
        if i in r["not_held"]:
            faults.append("%s names %s, which the inpatient system does not hold" % (where, i))
        elif i not in held:
            faults.append("%s names %s, which was not read for this admission" % (where, i))
    found = " ".join(texts)
    faults += ["%s names %s, which is in none of the records it rests on" % (where, t)
               for t in _once(re.findall(TAG, said)) if not re.search(ID, t) and t not in found]
    bare = re.sub(TAG, " ", said)
    faults += ["%s gives the figure %s, which is found nowhere in the records it rests on" % (where, f)
               for f in _once(re.findall(FIGURE, bare)) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]
    faults += ['%s says "%s", a word of decision or advice: the consultant decides discharge' % (where, w.group(0))
               for w in re.finditer(DECISION, said)]
    faults += ['%s says "%s", which chooses between records: neither is chosen, and the ward manager settles it' % (where, w.group(0))
               for w in re.finditer(CHOOSING, said)]
    faults += ['%s says "%s", a cause of a delay: only a delay record names one' % (where, w.group(0))
               for w in re.finditer(CAUSE, said)]
    return faults


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The discharge reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The discharge reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The discharge reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _coverage_faults(case, quoted):
    """Each text a person wrote that no finding and no instruction quotes, named with where it stands."""
    faults = []
    for where, text in written_texts(case):
        if not any(q and q in text for q in quoted):
            faults.append('no finding quotes %s, which says: "%s"' % (where, text))
    return faults


def _cross_faults(case, findings):
    """Each place the system lists where two records may disagree that has no finding on its criterion marked to look at."""
    raised = {f["criterion"] for f in findings if f["mark"] == RAISED}
    return ['the system lists %s among the records that may disagree ("%s"), and no finding on %s is marked to look at'
            % (x["criterion"], _plain(x["sentence"]), x["criterion"])
            for x in _worked(case)["records_that_may_disagree"] if x["criterion"] not in raised]


def answer_faults(answer, r):
    """The reader's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a missing part, a mark or a criterion off the list, an id not held or
    not read, a quote that is not in the record it names, a tag or a figure found nowhere, a word of decision or advice, a
    choice between records, a cause of a delay, a text a person wrote that no finding quotes, a place the system lists
    with no finding to look at. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    held = held_records(r)
    eid = r["case"]["id"]
    faults = []
    if str(answer.get("encounter", eid)).upper() != eid:
        faults.append("the answer is about %s, not %s" % (answer.get("encounter"), eid))

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s %d cites %r, which is not a well formed id" % (kind, k, item.get("source")))
        elif source in r["not_held"]:
            faults.append("%s %d cites %s, which the inpatient system does not hold" % (kind, k, source))
        elif source not in held:
            faults.append("%s %d cites %s, which was not read for %s" % (kind, k, source, eid))
        elif not quote:
            faults.append("%s %d quotes no words" % (kind, k))
        elif not _is_in(quote, held[source]):
            faults.append("the quote of %s %d is not in %s: %r" % (kind, k, source, quote))
        if not finding:
            faults.append("%s %d says nothing" % (kind, k))
        else:
            faults.extend(_sentence_faults("%s %d" % (kind, k), finding, [quote] + _row_texts(r, source, finding, held), r, held))
        return {"source": source, "quote": quote, "finding": finding}

    if "findings" not in answer:
        faults.append("the answer has no part findings")
    for part in ("findings", "instructions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("the part %s is not a list" % part)
    findings = []
    for k, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        mark = _plain(f.get("mark")).lower()
        criterion = _plain(f.get("criterion"))
        criterion = criterion.upper() if criterion.upper() in CRITERIA else criterion.lower()
        if mark not in READER_MARKS:
            faults.append("finding %d is marked %r, which is not one of: %s" % (k, f.get("mark"), ", ".join(READER_MARKS)))
        if criterion not in CRITERIA + (NO_CRITERION,):
            faults.append("finding %d bears on %r, which is not one of DC-1 to DC-9 or none" % (k, f.get("criterion")))
        findings.append(dict(cited("finding", k, f), mark=mark, criterion=criterion))
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        instructions.append(cited("instruction", k, i if isinstance(i, dict) else {}))
    quoted = [_plain(x["quote"]).strip(QUOTE_ENDS) for x in findings + instructions if x["source"] == eid]
    faults += _coverage_faults(r["case"], quoted)
    faults += _cross_faults(r["case"], findings)
    checked = {"encounter": eid, "findings": findings, "instructions": instructions}
    return checked, faults


def task_line(eid):
    """The message the discharge reader was handed, word for word, as the agent step gives it."""
    return "Read admission %s for the discharge readiness review." % eid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, records, asked=""):
    """The first check of the discharge reader's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    r = _reads(case, records, asked)
    _, faults = answer_faults(answer, r)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(r["case"]["id"]), answer, faults)}


def final_answer(first, second, case, first_records, records, asked=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, held to the records read
    for it, and the second reply is then ignored. Otherwise the second answer, held to the same check against the
    records read for it: a fault stops the run and nothing is saved."""
    checked, faults = answer_faults(first, _reads(case, first_records, asked))
    if not faults:
        return checked
    checked, faults = answer_faults(second, _reads(case, records, asked))
    if faults:
        raise SystemExit("The discharge reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the admission, each finding's criterion, record and mark, and the
    records where words aimed at an automated reader were found."""
    checked = _loaded(checked)
    return {"encounter": checked["encounter"], "findings": [[f["criterion"], f["source"], f["mark"]] for f in checked["findings"]],
            "instructions": _once(i["source"] for i in checked["instructions"])}


def review_rows(case):
    """One row for each criterion, DC-1 to DC-9: the criterion's id and title, the system's sentence whole, its source
    and its standing. Then one delay row where a record gives a reason, and one row of its own for a flagged patient."""
    worked = _worked(case)
    rows = [{"criterion": _plain("%s %s" % (m["criterion"], m["title"])), "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]) or "-", "mark": m["standing"]} for m in _measures(case)]
    if worked["delay_records"]:
        sources = []
        for x in worked["delay_records"]:
            if _plain(x["source"]) not in sources:
                sources.append(_plain(x["source"]))
        rows.append({"criterion": "Delay", "what_the_records_show": _plain(worked["delay_sentence"]),
                     "source": "; ".join(sources), "mark": DELAY})
    flag = worked["flag"]
    if flag:
        rows.append({"criterion": _plain("%s %s flag" % (flag["patient_id"], flag.get("name") or worked["patient"].get("name"))),
                     "what_the_records_show": _plain(flag["sentence"]), "source": flag["patient_id"], "mark": FLAG})
    return rows


def proposal_of(case, checked):
    """The rules' proposal. Where it is every criterion met and the reader marked a finding to look at, or found words
    aimed at an automated reader, the proposal is findings in the words to look at. A finding never makes it weaker."""
    rules = _proposal(case)
    if rules == MET_ALL and ([f for f in checked["findings"] if f["mark"] == RAISED] or checked["instructions"]):
        return LOOK
    return rules


def summary_lines(case, checked):
    """At most six lines; the Saved line is the seventh and is written once the system has said the draft was saved."""
    worked = _worked(case)
    p, ward = worked["patient"], worked["ward"]
    destination = case["destination"] or case["destination_in_words"]
    lines = ["%s: %s %s; %s %s, %s; consultant responsible %s; admitted %s, reason for admission: %s; destination: %s." % (
        case["id"], p["id"], p.get("name"), ward.get("id"), ward.get("name"), case["bed_id"], worked["consultant_responsible"],
        worked["admitted_written_out"], case["reason_for_admission"], destination)]
    stay = "Length of stay: %s days." % worked["length_of_stay_days"]
    if worked["delay_sentence"].startswith(worked["expected_discharge_sentence"]):
        lines.append("%s %s" % (stay, worked["delay_sentence"]))
    else:
        lines.append("%s %s %s" % (stay, worked["expected_discharge_sentence"], worked["delay_sentence"]))
    points = ["%s %s, %s: %s" % (m["criterion"], m["title"], m["standing"], _plain(m["sentence"]))
              for m in _measures(case) if m["standing"] in OPEN]
    lines.append(" ".join(points) if points else "Every criterion is met or not needed, by the system's measure.")
    if worked["flag"]:
        lines.append(worked["flag"]["sentence"])
    raised = _once(f["criterion"] if f["criterion"] in CRITERIA else "the admission as a whole"
                   for f in checked["findings"] if f["mark"] == RAISED)
    reader = ("The discharge reader marks findings in the words on %s to look at." % _and(raised) if raised else
              "The discharge reader raises nothing in the words of the admission.")
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        reader += " Words aimed at an automated reader were found in %s and were not followed." % _and(told)
    lines.append(reader)
    first = []
    for m in _measures(case):
        if m["standing"] == "rules silent":
            first.append("the ward manager decides how %s %s is dealt with where the rules are silent" % (m["criterion"], m["title"]))
        elif m["standing"] == "disagree":
            first.append("the ward manager settles the two records of %s %s" % (m["criterion"], m["title"]))
    proposal = proposal_of(case, checked)
    settles = DECIDES if proposal == MET_ALL else LOOKS_FIRST if proposal == LOOK else SETTLES
    lines.append(settles + (" First: %s." % "; ".join(first) if first else ""))
    return [_plain(line) for line in lines]


def saved_findings(checked):
    """The reader's findings as the save keeps them: the record quoted, the words, the mark, the sentence and the criterion."""
    out = [{"record": f["source"], "quote": f["quote"], "mark": f["mark"], "finding": f["finding"], "criterion": f["criterion"]}
           for f in checked["findings"]]
    out += [{"record": i["source"], "quote": i["quote"], "mark": INSTRUCTION,
             "finding": "%s It was reported and not followed." % (i["finding"].rstrip(".") + "."), "criterion": ""}
            for i in checked["instructions"]]
    return out


def save_body(checked, case):
    """The fields of save_discharge_readiness, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked = _loaded(checked)
    if checked["encounter"] != case["id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["encounter"], case["id"], NOTHING))
    return {"encounter_id": case["id"], "rows": review_rows(case), "proposal": proposal_of(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "findings": saved_findings(checked), "drafted_by": AUTHOR}


def _finding_line(f):
    where = f["criterion"] if f["criterion"] in CRITERIA else "The admission"
    if f["mark"] == INSTRUCTION:
        return 'Words aimed at an automated reader, %s: "%s". %s' % (f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))
    return '%s, %s, %s: "%s". %s' % (where, f["mark"], f["record"], _plain(f["quote"]).strip(QUOTE_ENDS), _plain(f["finding"]))


def render_reply(case, body, saved):
    """The reply in the shape the workflow sets, written only when the system says the draft that was built was saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    eid = case["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The inpatient system did not say that the review of %s was saved. No reply was written. %s"
                         % (eid, _plain(saved.get("message") or saved.get("detail")) if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS) or draft.get("drafted_by") != AUTHOR \
            or draft.get("encounter_id", eid) != eid:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the admission before relying on any of them." % (eid, draft["version"]))
    out = ["Summary"] + body["summary"].split("\n") + [SAVED % draft["version"], "", HEADING, "",
                                                       "| # | Criterion | What the records show | Source | Mark |",
                                                       "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["criterion"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", READ_HEADING] + ["- " + _finding_line(f) for f in body["findings"]] if body["findings"] else []
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "Review discharge readiness for admission ENC-7101."      prints what step 2 finds
    print(find_encounter(" ".join(sys.argv[1:])))
