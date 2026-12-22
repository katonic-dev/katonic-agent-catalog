"""Medical Claims Adjudication Support, the code steps of the workflow. Plain Python, standard library only.

The claims engine holds a medical claim for review, for one reason or more: a possible duplicate, eligibility, a limit of
the plan, or medical necessity. The health system says whether an earlier claim is the same in member, provider, code and
date of service, whether cover was in force on the date of service, and what the plan's terms give. No system reads the
clinical notes, the referral or a physiotherapist's report. The claim reader, a published model agent with the plain read
tools of the health system, reads the claim as it arrived, its documents, the member's earlier claims, the member's plan
and the medical policy where it needs them, and answers with one JSON object: a finding on each hold with the words it
rests on, each criterion of the medical policy marked met, not met or not stated, and any words in a document that try to
instruct a reader. These functions are the controls around it: they hold the answer to the claim as the system gives it,
choose the suggestion by rule, save the draft and write the reply.

find_claim_id(message)                      the one medical claim id in the message
what_was_read(read, asked_for)              holds the read to the claim asked for and still held for review
read_answer(text)                           the agent's reply as one JSON object, or stop
answer_faults(answer, read)                 the answer held to the claim as read, and its faults
first_check(answer, read, asked_for)        the first check: whether it passed, the faults, and the message of the
                                            second reading
final_answer(first, second, read, asked_for)
                                            the answer the rest of the graph uses: the first where it passed, else the
                                            second, held to the same check, or stop
save_body(read, checked)                    the body of save_medical_claim_determination, with the suggestion chosen by rule
render_reply(read, checked, saved)          the reply, once the system says the draft was saved

read is what get_medical_claim returns and saved what save_medical_claim_determination returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the claim reader once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bMC-\d{4}\b"
ID = r"\b(?:MC-\d{4}(?:-[DLH]\d+)?|MP-\d{3}|BEN-[EF]\d{2}|MEM-\d{4}|GRP-\d{4}|PRV-\d{4}|TMI-T-\d{4})\b"
NAMED_CRITERIA = r"\bcriteri(?:on|a) \d+(?:(?:, | and | or )\d+)*"
HOLDS = {"duplicate": "duplicate", "eligibility": "eligibility", "limit": "limit", "medical_necessity": "medical necessity"}
HOLD_MARKS = {"duplicate": ("duplicate", "not a duplicate"), "eligibility": ("in force", "not in force"),
              "limit": ("within the limit", "over the limit"), "medical_necessity": ("met", "not met", "not stated")}
MARKS = ("met", "not met", "not stated")            # the closed list for a criterion of the medical policy
TOTALS = ("total_claimed", "total_within_the_limits", "total_over_the_limits", "member_share", "plan_pays", "member_pays")
IF_MET = "plan_pays_if_the_medical_policy_is_met"
SYSTEM_GIVES = "The system gives"                    # a criterion whose fact is the system's count, not a document's
BOUND = r"\b(at least|no more than) (\d+) (day|week|month|year|session)s?\b"   # a figure a criterion asks for
UNIT_FIGURE = r"\b(\d+) (day|week|month|year|session)s?\b"                     # a figure a document states
FIGURE = r"\d+(?:[.,:]\d+)*"
QUOTE_WORDS = 3
QUOTE_ENDS = " .,;:!?\"'"
AUTHOR = "Medical Claims Adjudication Support (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where words were refused, read the record again with your tools "
          "and copy the words exactly as it writes them. Where a document was not read, read it. Give the object and "
          "nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_claim_id(message):
    """The one medical claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one medical claim by its id, for example MC-9104. It names %s. Nothing was reviewed or saved."
                         % (", ".join(found) if found else "none"))
    return found[0]


def policy_of(read):
    """The id of the medical policy the record gives for a medical necessity hold, or an empty string."""
    return (read.get("medical_policy") or {}).get("medical_policy_id", "")


def criteria_of(read):
    """The criteria of the medical policy, by number, for a claim with a medical necessity hold. Empty otherwise."""
    if not policy_of(read):
        return {}
    return {str(c["number"]): _plain(c["text"]) for c in read["medical_policy"]["criteria"]}


def documents_of(read):
    """The documents a quote may name, by id: those of the claim, then those of the member's earlier claims."""
    found = {d["document_id"]: _plain(d.get("text", "")) for d in read["documents"]}
    for earlier in read.get("earlier_claims") or []:
        found.update({d["document_id"]: _plain(d.get("text", "")) for d in earlier.get("documents") or []})
    return found


def sources(read):
    """What a finding may quote, by id: the documents, and the system's own sentences under the id of the record that
    gives them (the member's cover, a benefit of the plan, a line with the plan's note on it, a claim in plain words)."""
    found = documents_of(read)
    found[read["member"]["member_id"]] = _plain(read["cover_on_date_of_service"]["reason"])
    for row in read.get("plan_benefits") or []:
        found[row["benefit_id"]] = _plain(" ".join(str(row.get(k) or "") for k in (
            "limit_sentence", "member_share_sentence", "conditions", "usage_sentence")))
    notes = {x["line_id"]: x["note"] for x in read["if_paid_under_the_plan"]["lines"]}
    for line_id, sentence in (read.get("lines_as_written") or {}).items():
        found[line_id] = _plain("%s %s" % (sentence, notes.get(line_id, "")))
    used = read.get("sessions_used_before_this_claim") or {}
    found[read["claim_id"]] = _plain(" ".join([read.get("as_written", "")] + list(read["if_paid_under_the_plan"]["working"])
                                              + [used.get("sentence", "")]))
    for earlier in read.get("earlier_claims") or []:
        found[earlier["claim_id"]] = _plain(earlier.get("as_written", ""))
        found.update({x["line_id"]: _plain(x.get("as_written", "")) for x in earlier.get("lines") or []})
    return found


def checked_read(read, asked_for=""):
    """Stop unless the read is the claim asked for, is held for review and holds every part the determination is built from."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("claim_id"):
        raise SystemExit("The medical claim was not read. %s" % NOTHING)
    claim_id = read["claim_id"]
    if asked_for and claim_id != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, claim_id, NOTHING))
    if read.get("status") != "held":
        since = read.get("paid_on") or (read.get("decision") or {}).get("decided_on")
        raise SystemExit("Claim %s is not held for review: its status is %s%s. No determination was written and nothing was saved."
                         % (claim_id, read.get("status"), ", since %s" % long_date(since) if since else ""))
    cover, figures, compared, documents, lines, holds = (read.get(k) for k in (
        "cover_on_date_of_service", "if_paid_under_the_plan", "compared_with", "documents", "lines", "holds"))
    line_ids = [x.get("line_id") for x in lines] if isinstance(lines, list) else []
    whole = isinstance(read.get("member"), dict) and isinstance(cover, dict) and isinstance(cover.get("in_force"), bool) and cover.get("reason") \
        and bool(line_ids) and isinstance(documents, list) and all(isinstance(x, dict) and x.get("document_id") for x in documents) \
        and len({x["document_id"] for x in documents}) == len(documents) \
        and isinstance(holds, list) and bool(holds) and all(isinstance(h, dict) and h.get("hold_id") and h.get("reason") in HOLDS
                                                            and h.get("line_ids") and set(h["line_ids"]) <= set(line_ids) for h in holds) \
        and isinstance(compared, list) and all(isinstance(x, dict) and x.get("earlier_claim_id") and x.get("sentence")
                                               and isinstance(x.get("member_provider_date_and_code_all_match"), bool) for x in compared) \
        and isinstance(figures, dict) and all(isinstance(figures.get(k), (int, float)) for k in TOTALS) \
        and isinstance(figures.get("lines"), list) and [x.get("line_id") for x in figures["lines"]] == line_ids \
        and all(isinstance(x.get("over_the_limit"), (int, float)) and x.get("note") for x in figures["lines"]) \
        and isinstance(figures.get("working"), list) and bool(figures["working"])
    if not whole:
        raise SystemExit("Claim %s cannot be read whole: the holds, the cover on the date of service, the earlier claims, the lines "
                         "or what the plan's terms give is missing or cannot be read. %s" % (claim_id, NOTHING))
    if any(h["reason"] == "medical_necessity" for h in holds):
        policy = read.get("medical_policy")
        rows = policy.get("criteria") if isinstance(policy, dict) else None
        if not (isinstance(rows, list) and rows and policy.get("medical_policy_id") and all(isinstance(c, dict) and c.get("number") and c.get("text") for c in rows)
                and len({str(c["number"]) for c in rows}) == len(rows)):
            raise SystemExit("Claim %s is held for medical necessity and the record gives no medical policy that can be read. %s" % (claim_id, NOTHING))
    return read


def what_was_read(read, asked_for=""):
    """Check the read before the claim reader is asked, and say in short what the system gives: the claim, its holds, the
    medical policy that applies or none, and the documents."""
    read = checked_read(read, asked_for)
    return {"claim": read["claim_id"], "holds": [{"hold": h["hold_id"], "reason": HOLDS[h["reason"]]} for h in read["holds"]],
            "medical_policy": policy_of(read), "documents": [d["document_id"] for d in read["documents"]]}


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }. A value the platform hands on with the text under a key is read too."""
    if isinstance(text, dict) and "holds" not in text:
        text = next((text[k] for k in TEXT_KEYS if isinstance(text.get(k), (str, dict))), text)
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("The claim reader did not answer with one JSON object. %s" % NOTHING)
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The claim reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The claim reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _is_in(words, text):
    """Words are in a text when it holds them letter for letter, every run of spaces as one and their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    return bool(bare) and bare in text


def figure_fault(mark, text, stated):
    """Where a criterion asks for one figure (at least or no more than a number of days, weeks, months, years or
    sessions) and the words given as stated hold a figure in the same unit, code compares the two. Returns the fault."""
    bounds = re.findall(BOUND, text)
    if len(bounds) != 1:
        return ""
    how, asked, unit = bounds[0][0], int(bounds[0][1]), bounds[0][2]
    figures = re.findall(UNIT_FIGURE, stated)
    same = [int(n) for n, u in figures if u == unit]
    if not same:
        return "it is marked met and the words given as stated hold no figure" if mark == "met" and not figures else ""
    reaches = same[0] >= asked if how == "at least" else same[0] <= asked
    if reaches and mark == "not met":
        return "it is marked not met and %d %ss stated meets %s %d %ss" % (same[0], unit, how, asked, unit)
    if not reaches and mark == "met":
        return "it is marked met and %d %ss stated does not meet %s %d %ss" % (same[0], unit, how, asked, unit)
    return ""


def _figure_faults(where, said, texts, known):
    """Each figure of a sentence of the model's own that is in none of the texts it rests on, nor in a record it names."""
    named = [known[x] for x in re.findall(ID, said) if x in known]
    bare = re.sub(NAMED_CRITERIA, " ", re.sub(ID, " ", said), flags=re.I)
    found = " ".join(list(texts) + named)
    return ["%s gives the figure %s, which is found nowhere in the words it rests on" % (where, f)
            for f in re.findall(FIGURE, bare) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def _quotes(item, known, where, faults, what="a record of the claim"):
    """The quotes of a finding, each held to the record it names. Each fault is added to faults."""
    given = item.get("quotes")
    if given is None:
        given = []
    if not isinstance(given, list):
        faults.append("the quotes of %s are not a list" % where)
        return []
    out = []
    for k, q in enumerate(given, start=1):
        q = q if isinstance(q, dict) else {}
        source, words = _plain(q.get("source")).upper(), _plain(q.get("words"))
        if not source:
            faults.append('quote %d of %s names no record: the id of the record goes under the key "source"' % (k, where))
        elif source not in known:
            faults.append("quote %d of %s names %s, which is not %s" % (k, where, source, what))
        elif len(words.split()) < QUOTE_WORDS or not _is_in(words, known[source]):
            faults.append("quote %d of %s is not in %s word for word, in at least %d words: %r" % (k, where, source, QUOTE_WORDS, words))
        out.append({"source": source, "words": words.strip(" ")})
    return out


def system_mark(read, hold):
    """The system's finding on a hold of duplicate, eligibility or limit, and the system's sentences that give it."""
    lines = set(hold["line_ids"])
    if hold["reason"] == "duplicate":
        rows = [x for x in read["compared_with"] if x.get("line_id") in lines]
        same = [x for x in rows if x["member_provider_date_and_code_all_match"]]
        return ("duplicate" if same else "not a duplicate",
                [x["sentence"] for x in (same or rows)] or [read.get("compared_with_note") or "No earlier claim of this member carries the same code."])
    if hold["reason"] == "eligibility":
        cover = read["cover_on_date_of_service"]
        return ("in force" if cover["in_force"] else "not in force"), [cover["reason"]]
    rows = [x for x in read["if_paid_under_the_plan"]["lines"] if x["line_id"] in lines]
    return ("over the limit" if sum(x["over_the_limit"] for x in rows) > 0 else "within the limit"), [x["note"] for x in rows]


def _criterion_rows(answer, read, known, said_read, faults):
    """The criteria of the answer, each held to the medical policy and to the records it quotes."""
    criteria, policy = criteria_of(read), policy_of(read)
    documents = [d["document_id"] for d in read["documents"]]
    rows = answer.get("criteria")
    if not isinstance(rows, list):
        faults.append("the answer gives no list of criteria")
        rows = []
    rows = [row if isinstance(row, dict) else {} for row in rows]
    if not criteria and rows:
        faults.append("the answer gives criteria, and %s has no medical necessity hold" % read["claim_id"])
    given = [_plain(row.get("number")) for row in rows]
    for number in criteria:
        if given.count(number) == 0:
            faults.append("criterion %s is missing" % number)
        elif given.count(number) > 1:
            faults.append("criterion %s is given %d times" % (number, given.count(number)))
    for number in sorted({x for x in given if x not in criteria}):
        if criteria:
            faults.append("%s is not a criterion of %s" % (number or "a row with no number", policy))
    used = read.get("sessions_used_before_this_claim") or {}
    checked = {}
    for row in rows:
        number = _plain(row.get("number"))
        if number not in criteria or number in checked:
            continue
        name, mark = "criterion %s" % number, _plain(row.get("mark")).lower()
        finding, stated, asked = _plain(row.get("finding")), _plain(row.get("stated")), _plain(row.get("asked"))
        quotes = _quotes(row, known, name, faults)
        if mark not in MARKS:
            faults.append('%s has the mark "%s", which is not one of: %s' % (name, row.get("mark"), ", ".join(MARKS)))
        if not finding:
            faults.append("%s has no finding" % name)
        if not asked or not _is_in(asked, criteria[number]):
            faults.append("for %s the words given as asked are not in the criterion" % name)
        if mark in ("met", "not met"):
            if not quotes:
                faults.append("%s is marked %s and quotes no record" % (name, mark))
            elif not stated or not any(stated in q["words"] for q in quotes):
                faults.append("for %s the words given as stated are not in a quote" % name)
            else:
                fault = figure_fault(mark, criteria[number], stated)
                if fault:
                    faults.append("for %s %s" % (name, fault))
        if SYSTEM_GIVES in criteria[number] and isinstance(used.get("all_used"), bool):
            want = "met" if used["all_used"] else "not met"
            if mark != want or not [q for q in quotes if q["source"] not in documents_of(read)]:
                faults.append("%s says the system gives the fact: mark it %s and quote the system's count of what the member has "
                              "used, which gives %s of the %s" % (name, want, used.get("used"), used.get("plan_gives")))
        if mark == "not stated":
            unread = [x for x in documents if x not in said_read]
            if unread:
                faults.append("%s is marked not stated and %s was not read: read every document of the claim before marking a "
                              "criterion not stated" % (name, ", ".join(unread)))
        faults.extend(_figure_faults("the finding on %s" % name, finding, [q["words"] for q in quotes] + [criteria[number], stated], known))
        checked[number] = {"number": number, "mark": mark, "finding": finding, "quotes": quotes, "stated": stated, "asked": asked}
    return [checked[n] for n in criteria if n in checked]


def _hold_rows(answer, read, known, criteria_rows, faults):
    """The finding on each hold, held to the system's own finding where the system gives one."""
    holds = {h["hold_id"]: h for h in read["holds"]}
    rows = answer.get("holds")
    if not isinstance(rows, list):
        faults.append("the answer gives no list of holds")
        rows = []
    rows = [row if isinstance(row, dict) else {} for row in rows]
    given = [_plain(row.get("hold")).upper() for row in rows]
    for hold_id in holds:
        if given.count(hold_id) == 0:
            faults.append("hold %s is missing" % hold_id)
        elif given.count(hold_id) > 1:
            faults.append("hold %s is given %d times" % (hold_id, given.count(hold_id)))
    for hold_id in sorted({x for x in given if x not in holds}):
        faults.append("%s is not a hold of %s" % (hold_id or "a row with no hold", read["claim_id"]))
    marks = [c["mark"] for c in criteria_rows]
    checked = {}
    for row in rows:
        hold_id = _plain(row.get("hold")).upper()
        if hold_id not in holds or hold_id in checked:
            continue
        hold, name = holds[hold_id], "hold %s" % hold_id
        mark, finding = _plain(row.get("mark")).lower(), _plain(row.get("finding"))
        quotes = _quotes(row, known, name, faults)
        allowed = HOLD_MARKS[hold["reason"]]
        if mark not in allowed:
            faults.append('%s, held for %s, has the mark "%s", which is not one of: %s' % (name, HOLDS[hold["reason"]], row.get("mark"), ", ".join(allowed)))
        if not finding:
            faults.append("%s has no finding" % name)
        if hold["reason"] == "medical_necessity":
            want = "not met" if "not met" in marks else "not stated" if "not stated" in marks else "met"
            if marks and mark in allowed and mark != want:
                faults.append("%s is marked %s, and the criteria give %s" % (name, mark, want))
        else:
            want, said = system_mark(read, hold)
            if mark in allowed and mark != want:
                faults.append("%s is marked %s, and the health system gives %s: %s" % (name, mark, want, " ".join(said)))
            if not quotes:
                faults.append("%s quotes no record" % name)
            if want == "duplicate":
                earlier = [x["earlier_claim_id"] for x in read["compared_with"] if x["member_provider_date_and_code_all_match"]
                           and x.get("line_id") in hold["line_ids"]]
                if earlier and earlier[0] not in finding + " ".join(q["source"] for q in quotes):
                    faults.append("%s does not name %s, the claim it repeats" % (name, earlier[0]))
        rested = [q["words"] for q in quotes]
        if hold["reason"] == "medical_necessity":    # a finding on the hold may give the figures of the criteria rows
            rested += list(criteria_of(read).values()) + [x for c in criteria_rows for x in [c["stated"]] + [q["words"] for q in c["quotes"]]]
        faults.extend(_figure_faults("the finding on %s" % name, finding, rested, known))
        checked[hold_id] = {"hold": hold_id, "reason": hold["reason"], "mark": mark, "finding": finding, "quotes": quotes}
    return [checked[h] for h in holds if h in checked]


def answer_faults(answer, read):
    """The agent's answer held to the claim as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, another claim or another medical policy, a hold or a criterion
    missing or given twice, a mark off the list, a mark on a hold that is not the system's, an id the claim does not
    hold, words that are not in the record or the criterion they are given for, a figure found nowhere, a mark of met or
    not met that the figures do not bear out, a criterion marked not stated while a document was not read. It stops
    nothing: the caller decides."""
    try:
        answer = read_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    cid, known, policy = read["claim_id"], sources(read), policy_of(read)
    readable = documents_of(read)
    faults = []
    if _plain(answer.get("claim")).upper() != cid:
        faults.append("the answer is about %s, not %s" % (answer.get("claim") or "no claim", cid))
    given_policy = _plain(answer.get("policy")).upper()
    given_policy = "" if given_policy in ("NONE", "-") else given_policy
    if policy and given_policy != policy:
        faults.append("the answer reads the claim against %s, and the medical policy that applies to %s is %s"
                      % (given_policy or "no medical policy", cid, policy))
    if not policy and given_policy:
        faults.append("the answer reads the claim against %s, and %s has no medical necessity hold" % (given_policy, cid))
    if not isinstance(answer.get("read"), list):
        faults.append("the answer gives no list of the documents read")
    said_read = [_plain(x).upper() for x in (answer.get("read") if isinstance(answer.get("read"), list) else [])]
    for x in said_read:
        if x not in readable:
            faults.append("the answer says it read %s, which is not a document of %s or of an earlier claim of the member" % (x, cid))
    criteria_rows = _criterion_rows(answer, read, known, said_read, faults)
    hold_rows = _hold_rows(answer, read, known, criteria_rows, faults)
    instructions = []
    given_instructions = answer.get("instructions")
    if given_instructions is not None and not isinstance(given_instructions, list):
        faults.append("the part instructions is not a list")
        given_instructions = []
    for k, item in enumerate(given_instructions or [], start=1):
        item = item if isinstance(item, dict) else {}
        where = "instruction %d" % k
        quoted = _quotes({"quotes": [item]}, readable, where, faults, "a document of the claim or of an earlier claim")
        finding = _plain(item.get("finding"))
        if not finding:
            faults.append("%s has no finding" % where)
        faults.extend(_figure_faults(where, finding, [q["words"] for q in quoted], {}))
        instructions.append({"source": quoted[0]["source"], "words": quoted[0]["words"], "finding": finding})
    out = {"claim": cid, "policy": policy, "read": said_read, "holds": hold_rows, "criteria": criteria_rows, "instructions": instructions}
    return out, faults


def check_answer(answer, read, asked_for="", again=False):
    """The agent's answer held to the claim, strictly. Every fault is named in one sentence and the run stops. again says
    that the answer is the one of the second reading."""
    read = checked_read(read, asked_for)
    checked, faults = answer_faults(answer, read)
    if faults:
        raise SystemExit("The claim reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(claim_id):
    """The message the claim reader was handed, word for word, as the agent step gives it."""
    return "Review medical claim %s, which the claims engine has held." % claim_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, read, asked_for=""):
    """The first check of the claim reader's answer. It runs the whole check and stops only where the read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    read = checked_read(read, asked_for)
    _, faults = answer_faults(answer, read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(read["claim_id"]), answer, faults)}


def final_answer(first, second, read, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    read = checked_read(read, asked_for)
    checked, faults = answer_faults(first, read)
    if not faults:
        return checked
    return check_answer(second, read, asked_for, again=True)


def _shown(quotes):
    return "; ".join('"%s" (%s)' % (q["words"], q["source"]) for q in quotes)


def questions(read, checked):
    """One question for each criterion not stated, in the criterion's own words."""
    criteria, policy = criteria_of(read), policy_of(read)
    return ['what do the patient\'s records state on criterion %s of %s: "%s"' % (c["number"], policy, criteria[c["number"]].rstrip("."))
            for c in checked["criteria"] if c["mark"] == "not stated"]


def proposal_of(read, checked):
    """The suggestion, by rule: the first that fits. Returns the system's word, the tail of the last line, the reasons of
    the system that carry it and the earlier claim a duplicate repeats. The claim reader suggests nothing."""
    figures, cover, policy = read["if_paid_under_the_plan"], read["cover_on_date_of_service"], policy_of(read)
    same = [x for x in read["compared_with"] if x["member_provider_date_and_code_all_match"]]
    if same:
        return ("do_not_pay", "do not pay: a duplicate of %s, for the assessor to decide" % same[0]["earlier_claim_id"],
                [same[0]["sentence"]], same[0]["earlier_claim_id"])
    if not cover["in_force"]:
        return "do_not_pay", "do not pay: cover was not in force on the date of service, for the assessor to decide", [cover["reason"]], None
    points = ["criterion %s of %s, %s stated where the criterion asks for %s" % (c["number"], policy, c["stated"], c["asked"])
              for c in checked["criteria"] if c["mark"] == "not met"]
    points += ["words aimed at a reader in %s, reported and not followed" % i["source"] for i in checked["instructions"]]
    asks = questions(read, checked)
    if points:
        return "refer_to_the_medical_reviewer", "refer to the medical reviewer: %s" % "; ".join(points), ["For the medical reviewer: %s." % "; ".join(points)], None
    if asks:
        return "ask_the_provider", "ask the provider: %s" % "; ".join(asks), ["The file says nothing that settles it: %s." % "; ".join(asks)], None
    amount = figures[IF_MET] if checked["criteria"] and IF_MET in figures else figures["plan_pays"]
    return ("pay_as_the_plan_allows", "pay as the plan allows: %s, for the assessor to decide" % usd(amount),
            ["As the health system works it out, the plan's terms give %s for the plan to pay." % usd(amount)], None)


def _document_quotes(quotes, read):
    documents = documents_of(read)
    return [{"document_id": q["source"], "words": q["words"]} for q in quotes if q["source"] in documents]


def save_body(read, checked):
    """The body of save_medical_claim_determination. It holds no figure of its own working: the system stores its own
    figures with the draft. Each hold and each criterion carries the reader's finding and the words it rests on."""
    read, checked = checked_read(read), _loaded(checked)
    suggestion, _, reasons, duplicate_of = proposal_of(read, checked)
    holds = []
    for h in checked["holds"]:
        row = {"hold": h["hold"], "finding": h["mark"].replace(" ", "_"), "evidence": " ".join(x for x in (h["finding"], _shown(h["quotes"])) if x)}
        quotes = _document_quotes(h["quotes"], read)
        if quotes:
            row["quotes"] = quotes
        holds.append(row)
    rows = []
    for c in checked["criteria"]:
        row = {"criterion": c["number"], "finding": c["mark"].replace(" ", "_"),
               "evidence": " ".join(x for x in (c["finding"], _shown(c["quotes"])) if x), "asked": c["asked"]}
        quotes = _document_quotes(c["quotes"], read)
        if quotes:
            row["quotes"] = quotes
        rows.append(row)
    asks = questions(read, checked)
    body = {"suggestion": suggestion, "reasons": reasons + ["%s, held for %s: %s" % (h["hold"], HOLDS[h["reason"]], h["finding"]) for h in checked["holds"]],
            "duplicate_of": duplicate_of, "criteria": rows,
            "question_for_the_provider": (asks[0][0].upper() + "; ".join(asks)[1:] + "?") if suggestion == "ask_the_provider" else "",
            "notes": "Held for: %s." % "; ".join("%s %s" % (h["hold_id"], HOLDS[h["reason"]]) for h in read["holds"]),
            "holds": holds, "drafted_by": AUTHOR}
    if checked["instructions"]:
        body["instructions_found"] = [{"document_id": i["source"], "words": i["words"]} for i in checked["instructions"]]
    return body


def render_reply(read, checked, saved):
    """The reply in the shape the desk reads. The rows on earlier claims, on cover, on a limit and on the plan's terms are
    the system's sentences and figures. A hold row and a criterion row carry the reader's finding and the words it quoted."""
    read, checked, saved = checked_read(read), _loaded(checked), _loaded(saved)
    claim_id, body = read["claim_id"], save_body(read, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The health system did not say that the draft for claim %s was saved. No reply was written." % claim_id)
    figures, stored = read["if_paid_under_the_plan"], draft.get("figures_worked_out_by_the_system") or {}
    keys = ("suggestion", "duplicate_of", "criteria", "holds", "instructions_found")
    if [draft.get(k) for k in keys] != [body.get(k) for k in keys] \
            or [stored.get(k) for k in TOTALS + (IF_MET,)] != [figures.get(k) for k in TOTALS + (IF_MET,)]:
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the findings and the suggestion that were checked "
                         "and the figures that were read. No reply was written. Read the drafts on the claim before relying on any of "
                         "them." % (claim_id, draft["version"]))
    member, cover, compared = read["member"], read["cover_on_date_of_service"], read["compared_with"]
    criteria, policy = criteria_of(read), policy_of(read)
    suggestion, last, _, _ = proposal_of(read, checked)
    limit_lines = [x for h in read["holds"] if h["reason"] == "limit" for x in h["line_ids"]]

    table = []
    for h, found in zip(read["holds"], checked["holds"]):
        table.append(("Hold reason: %s, %s, %s" % (HOLDS[h["reason"]], h["hold_id"], ", ".join(h["line_ids"])), h["note"], h["hold_id"],
                      found["mark"], " ".join(x for x in (found["finding"], _shown(found["quotes"])) if x)))
    for x in compared:
        same = x["member_provider_date_and_code_all_match"]
        table.append(("Earlier claim %s" % x["earlier_claim_id"], x["sentence"], x["earlier_claim_id"], "duplicate" if same else "not a duplicate",
                      "The system says member, provider, code and date of service are %s." % ("all the same" if same else "not all the same")))
    if any(h["reason"] == "duplicate" for h in read["holds"]) and not compared:
        table.append(("Earlier claim", read.get("compared_with_note") or "No earlier claim of this member carries the same code.", claim_id,
                      "not a duplicate", "The system set no earlier claim line beside this claim."))
    table.append(("Cover on the date of service", cover["reason"], member["member_id"], "in force" if cover["in_force"] else "not in force", "-"))
    used = read.get("sessions_used_before_this_claim") or {}
    if used.get("sentence"):
        table.append(("Sessions used before this claim", used["sentence"], claim_id, "all used" if used.get("all_used") else "some left", "-"))
    table += [("Plan's limit %s" % x["line_id"], x["note"], x["line_id"], "over the limit" if x["over_the_limit"] > 0 else "within the limit", "-")
              for x in figures["lines"] if x["line_id"] in limit_lines]
    for c in checked["criteria"]:
        check = "%s criterion %s: %s" % (policy, c["number"], criteria[c["number"]])
        shows = _shown(c["quotes"]) or "No document of the file speaks of it."
        note = ("%s stated; %s asked. %s" % (c["stated"], c["asked"], c["finding"])) if c["mark"] in ("met", "not met") else c["finding"]
        table.append((check, shows, ", ".join(sorted({q["source"] for q in c["quotes"]})) or policy, c["mark"], note))
    for i in checked["instructions"]:
        table.append(("Words aimed at a reader", _shown([i]), i["source"], "reported", "%s. Not followed." % i["finding"].rstrip(".")))
    plan = "Claimed %s; within the limits %s; over the limits %s; the member's share %s; the plan pays %s; the member pays %s." % tuple(
        usd(figures[k]) for k in TOTALS)
    if_met = ""
    if IF_MET in figures:
        last_working = str(figures["working"][-1])
        if_met = last_working if usd(figures[IF_MET]) in last_working else "If the medical policy is met, the plan would pay %s in all." % usd(figures[IF_MET])
    table.append(("What the plan's terms give", " ".join(x for x in (plan, if_met) if x), claim_id, "worked out",
                  "What the plan's terms give, as the system works it out. It is not a decision to pay."))

    shows = " ".join("Hold %s (%s): marked %s." % (h["hold"], HOLDS[h["reason"]], h["mark"]) for h in checked["holds"])
    unmet = [(m, ", ".join(c["number"] for c in checked["criteria"] if c["mark"] == m)) for m in ("not met", "not stated")]
    shows += "".join(" Of %s, criterion %s is %s." % (policy, numbers, m) for m, numbers in unmet if numbers)
    same = [x["earlier_claim_id"] for x in compared if x["member_provider_date_and_code_all_match"]]
    if same:
        shows += " %s is for the same member, provider, code and date of service." % same[0]
    elif not cover["in_force"]:
        shows += " %s" % cover["reason"]
    shows += "".join(" Words in %s try to instruct a reader: they are reported and followed in nothing." % i["source"] for i in checked["instructions"])
    decide = {"pay_as_the_plan_allows": "To decide: the assessor decides whether the plan pays.",
              "do_not_pay": "To decide: the assessor decides. Nothing is decided here.",
              "refer_to_the_medical_reviewer": "To decide: the medical reviewer reads the claim, and the assessor decides.",
              "ask_the_provider": "To supply: what the last line names, from the provider. A person asks, and the assessor decides once it is in."}[suggestion]
    services = sorted({line["date_of_service"] for line in read["lines"]})
    out = ["Summary",
           "Claim %s: %s (%s), %s (%s), %s claimed, date%s of service %s." % (
               claim_id, member["name"], member["member_id"], read.get("provider_name", ""), read["provider_id"], usd(read["amount_claimed"]),
               "" if len(services) == 1 else "s", ", ".join(long_date(x) for x in services)),
           shows.strip(), "What the plan's terms give, as the system works it out: the plan pays %s and the member pays %s.%s" % (
               usd(figures["plan_pays"]), usd(figures["member_pays"]), " " + if_met if if_met else ""),
           decide, "Saved: the draft determination was saved as version %s." % draft["version"],
           "", "Draft determination. For the assessor. Not issued.", "",
           "| # | Check | What the file shows | Source | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in cells) + " |" for n, cells in enumerate(table, start=1)]
    out += ["", "Proposal: " + _plain(last)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json answer.json           prints the body of the save
    # python step.py "a message that names MC-9104"  prints the claim id
    if len(sys.argv) == 3:
        got, said = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        print(json.dumps(save_body(got, check_answer(json.dumps(said), got)), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))
