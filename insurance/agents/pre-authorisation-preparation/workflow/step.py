"""Pre-authorisation Preparation, the code steps of the workflow. Plain Python, standard library only.

A provider asks the insurer to approve a procedure before it is done. The health system works out whether the member's
cover is in force on the planned date, what the member's own plan says about the procedure and which medical policy
applies. No system reads the provider's documents. The criteria reader, a published model agent with the plain read
tools of the health system, reads the request, the documents, the member's plan and the medical policy, and answers with
one JSON object: the medical policy it read the request against, the documents it read, each criterion marked met, not
met, not stated or documents disagree with the words of the documents and of the policy it rests on, and any words in a
document that try to instruct a reader. These functions are the controls around it: they hold the answer to the request
as the system gives it, choose the proposal by rule, save the draft and write the reply.

find_request_id(message)                    the one request id in the message
what_was_read(read, asked_for)              holds the read to the request asked for and still to be decided
read_answer(text)                           the agent's reply as one JSON object, or stop
answer_faults(answer, read)                 the answer held to the request as read, and its faults
first_check(answer, read, asked_for)        the first check: whether it passed, the faults, and the message of the
                                            second reading
final_answer(first, second, read, asked_for)
                                            the answer the rest of the graph uses: the first where it passed, else the
                                            second, held to the same check, or stop
save_body(read, checked)                    the body of save_pre_authorisation_assessment, with the proposal chosen by rule
render_reply(read, checked, saved)          the reply, once the system says the draft was saved

read is what get_pre_authorisation_request returns and saved what save_pre_authorisation_assessment returns. A function
that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the criteria reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

REQUEST_ID = r"\bPA-\d{4}\b"
ID = r"\b(?:PA-\d{4}(?:-D\d+)?|MP-\d{3}|BEN-[EF]\d{2}|MEM-\d{4}|GRP-\d{4}|PRV-\d{4}|TMI-T-\d{4})\b"
NAMED_CRITERIA = r"\bcriteri(?:on|a) \d+(?:(?:, | and | or )\d+)*"
MARKS = ("met", "not met", "not stated", "documents disagree")      # the closed list, one for each criterion
FINDINGS = {"met": "met", "not met": "not_met", "not stated": "not_stated", "documents disagree": "documents_disagree"}
POSITIONS = ("needs_pre_authorisation", "no_pre_authorisation_needed", "not_covered_by_the_plan", "plan_is_silent")
BOUND = r"\b(at least|no more than) (\d+) (day|week|month|year|session)s?\b"   # a figure a criterion asks for
UNIT_FIGURE = r"\b(\d+) (day|week|month|year|session)s?\b"                     # a figure a document states
FIGURE = r"\d+(?:[.,:]\d+)*"
QUOTE_WORDS = 3
QUOTE_ENDS = " .,;:!?\"'"
AUTHOR = "Pre-authorisation Preparation (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where words were refused, read the document again with your tools "
          "and copy the words exactly as it writes them. Where a document was not read, read it. Give the object and "
          "nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_request_id(message):
    """The one request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one pre-authorisation request by its id, for example PA-8101. It names %s. Nothing was prepared or saved."
                         % (", ".join(found) if found else "none"))
    return found[0]


def stopped_by(read):
    """The system's sentence that stops the work before any criterion is read, or nothing. The first that fits: cover
    not in force on the planned date, a plan that does not need pre-authorisation for the procedure, no medical policy."""
    cover, position = read["cover_on_planned_date"], read["plan_position"]
    if not cover["in_force"]:
        return cover["reason"]
    if position["position"] != "needs_pre_authorisation":
        return position["sentence"]
    if not read.get("medical_policy"):
        return read.get("medical_policy_note") or "The record gives no medical policy to read."
    return ""


def criteria_of(read):
    """The criteria of the medical policy the record gives, by number. Empty where the work stopped before them."""
    if stopped_by(read):
        return {}
    return {str(c["number"]): _plain(c["text"]) for c in read["medical_policy"]["criteria"]}


def sources(read):
    """What a finding may quote, by id: the provider's documents, and the row of the member's own plan as the system's
    sentences give it (for a criterion that says the system gives the fact)."""
    found = {d["document_id"]: _plain(d.get("text", "")) for d in read["documents"]}
    row = read.get("plan_benefit")
    if row:
        found[row["benefit_id"]] = _plain("%s %s" % (row.get("limit_sentence", ""), row.get("usage_sentence", "")))
    return found


def checked_read(read, asked_for=""):
    """Stop unless the read is the request asked for, is still to be decided and holds every part the file is built from."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("pre_authorisation_id"):
        raise SystemExit("The pre-authorisation request was not read. %s" % NOTHING)
    request_id = read["pre_authorisation_id"]
    if asked_for and request_id != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, request_id, NOTHING))
    d = read.get("decision")
    if d:
        raise SystemExit("Request %s was %s by %s on %s. No file was prepared and nothing was saved."
                         % (request_id, d.get("decision"), d.get("decided_by"), long_date(d["decided_on"])))
    if read.get("status") != "received":
        raise SystemExit("Request %s has the status %s and not received. No file was prepared and nothing was saved." % (request_id, read.get("status")))
    cover, position, documents, policy = read.get("cover_on_planned_date"), read.get("plan_position"), read.get("documents"), read.get("medical_policy")
    whole = isinstance(read.get("member"), dict) and read.get("planned_date") and isinstance(cover, dict) and isinstance(cover.get("in_force"), bool) \
        and cover.get("reason") and isinstance(position, dict) and position.get("position") in POSITIONS and position.get("sentence") \
        and isinstance(documents, list) and bool(documents) and all(isinstance(x, dict) and x.get("document_id") for x in documents) \
        and len({x["document_id"] for x in documents}) == len(documents) \
        and (isinstance(read.get("plan_benefit"), dict) or position["position"] == "plan_is_silent")
    if whole and policy is not None:
        rows = policy.get("criteria") if isinstance(policy, dict) else None
        whole = isinstance(rows, list) and bool(rows) and bool(policy.get("medical_policy_id")) \
            and all(isinstance(c, dict) and c.get("number") and c.get("text") for c in rows) and len({str(c["number"]) for c in rows}) == len(rows)
    if not whole:
        raise SystemExit("Request %s cannot be read whole: the cover on the planned date, the plan's position, the documents or the "
                         "medical policy is missing or cannot be read. %s" % (request_id, NOTHING))
    if policy is not None and (not cover["in_force"] or position["position"] != "needs_pre_authorisation"):
        raise SystemExit("The read of request %s gives a medical policy and also says that none is to be read. %s" % (request_id, NOTHING))
    return read


def what_was_read(read, asked_for=""):
    """Check the read before the criteria reader is asked, and say in short what the system gives: the request, the
    medical policy that applies or none, and the documents."""
    read = checked_read(read, asked_for)
    return {"request": read["pre_authorisation_id"], "medical_policy": (read.get("medical_policy") or {}).get("medical_policy_id", ""),
            "documents": [d["document_id"] for d in read["documents"]]}


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }. A value the platform hands on with the text under a key is read too."""
    if isinstance(text, dict) and "criteria" not in text:
        text = next((text[k] for k in TEXT_KEYS if isinstance(text.get(k), (str, dict))), text)
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("The criteria reader did not answer with one JSON object. %s" % NOTHING)
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The criteria reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The criteria reader did not answer with one JSON object. %s" % NOTHING)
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


def _figure_faults(where, said, texts):
    """Each figure of a sentence of the model's own that is in none of the texts it rests on."""
    said = re.sub(NAMED_CRITERIA, " ", re.sub(ID, " ", said))
    found = " ".join(texts)
    return ["%s gives the figure %s, which is found nowhere in the words it rests on" % (where, f)
            for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def _quotes(item, known, where, faults):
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
        if source not in known:
            faults.append("quote %d of %s names %s, which is not a document of the request" % (k, where, source or "no document"))
        elif len(words.split()) < QUOTE_WORDS or not _is_in(words, known[source]):
            faults.append("quote %d of %s is not in %s word for word, in at least %d words: %r" % (k, where, source, QUOTE_WORDS, words))
        out.append({"source": source, "words": words.strip(" ")})
    return out


def answer_faults(answer, read):
    """The agent's answer held to the request as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, another request or another medical policy, a criterion missing or
    given twice, a mark off the list, an id the request does not hold, words that are not in the record or the criterion
    they are given for, a figure found nowhere, a mark of met or not met that the figures do not bear out, a criterion
    marked not stated while a document was not read. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    rid, criteria, known = read["pre_authorisation_id"], criteria_of(read), sources(read)
    documents = [d["document_id"] for d in read["documents"]]
    policy = (read.get("medical_policy") or {}).get("medical_policy_id", "")
    faults = []
    if _plain(answer.get("request")).upper() != rid:
        faults.append("the answer is about %s, not %s" % (answer.get("request") or "no request", rid))
    given_policy = _plain(answer.get("policy")).upper()
    given_policy = "" if given_policy in ("NONE", "-") else given_policy
    if policy and given_policy != policy:
        faults.append("the answer reads the request against %s, and the medical policy that applies to %s is %s"
                      % (given_policy or "no medical policy", rid, policy))
    if not policy and given_policy:
        faults.append("the answer reads the request against %s, and no medical policy is read for %s: %s"
                      % (given_policy, rid, stopped_by(read)))
    said_read = answer.get("read") if isinstance(answer.get("read"), list) else []
    if not isinstance(answer.get("read"), list):
        faults.append("the answer gives no list of the documents read")
    said_read = [_plain(x).upper() for x in said_read]
    for x in said_read:
        if x not in documents:
            faults.append("the answer says it read %s, which is not a document of %s" % (x, rid))
    rows = answer.get("criteria")
    if not isinstance(rows, list):
        faults.append("the answer gives no list of criteria")
        rows = []
    rows = [row if isinstance(row, dict) else {} for row in rows]
    if not criteria and rows:
        faults.append("the answer gives criteria, and no medical policy is read for %s" % rid)
    given = [_plain(row.get("number")) for row in rows]
    for number in criteria:
        if given.count(number) == 0:
            faults.append("criterion %s is missing" % number)
        elif given.count(number) > 1:
            faults.append("criterion %s is given %d times" % (number, given.count(number)))
    for number in sorted({x for x in given if x not in criteria}):
        if criteria:
            faults.append("%s is not a criterion of %s" % (number or "a row with no number", policy))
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
                faults.append("%s is marked %s and quotes no document" % (name, mark))
            elif not stated or not any(stated in q["words"] for q in quotes):
                faults.append("for %s the words given as stated are not in a quote" % name)
            else:
                fault = figure_fault(mark, criteria[number], stated)
                if fault:
                    faults.append("for %s %s" % (name, fault))
        if mark == "documents disagree" and len({q["source"] for q in quotes}) < 2:
            faults.append("%s is marked documents disagree and does not quote two documents" % name)
        if mark == "not stated":
            unread = [x for x in documents if x not in said_read]
            if unread:
                faults.append("%s is marked not stated and %s was not read: read every document of the request before marking a "
                              "criterion not stated" % (name, ", ".join(unread)))
        faults.extend(_figure_faults("the finding on %s" % name, finding, [q["words"] for q in quotes] + [criteria[number], stated]))
        checked[number] = {"number": number, "mark": mark, "finding": finding, "quotes": quotes, "stated": stated, "asked": asked}
    instructions = []
    given_instructions = answer.get("instructions")
    if given_instructions is not None and not isinstance(given_instructions, list):
        faults.append("the part instructions is not a list")
        given_instructions = []
    for k, item in enumerate(given_instructions or [], start=1):
        item = item if isinstance(item, dict) else {}
        where = "instruction %d" % k
        quoted = _quotes({"quotes": [item]}, {x: known[x] for x in documents}, where, faults)
        finding = _plain(item.get("finding"))
        if not finding:
            faults.append("%s has no finding" % where)
        faults.extend(_figure_faults(where, finding, [q["words"] for q in quoted]))
        instructions.append({"source": quoted[0]["source"], "words": quoted[0]["words"], "finding": finding})
    out = {"request": rid, "policy": policy, "read": said_read, "criteria": [checked[n] for n in criteria if n in checked],
           "instructions": instructions}
    return out, faults


def check_answer(answer, read, asked_for="", again=False):
    """The agent's answer held to the request, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    read = checked_read(read, asked_for)
    checked, faults = answer_faults(answer, read)
    if faults:
        raise SystemExit("The criteria reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(request_id):
    """The message the criteria reader was handed, word for word, as the agent step gives it."""
    return "Prepare the file for pre-authorisation request %s." % request_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, read, asked_for=""):
    """The first check of the criteria reader's answer. It runs the whole check and stops only where the read is wrong.
    A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    read = checked_read(read, asked_for)
    _, faults = answer_faults(answer, read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(read["pre_authorisation_id"]), answer, faults)}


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


def _points(read, checked):
    """What sends the file to the medical reviewer, one point each: a criterion not met, a criterion on which the
    documents disagree, words in a document that try to instruct a reader."""
    policy = read["medical_policy"]["medical_policy_id"]
    points = []
    for c in checked["criteria"]:
        if c["mark"] == "not met":
            points.append("criterion %s of %s, %s stated where the criterion asks for %s" % (c["number"], policy, c["stated"], c["asked"]))
        elif c["mark"] == "documents disagree":
            points.append("criterion %s of %s, the documents disagree: %s"
                          % (c["number"], policy, " and ".join(sorted({q["source"] for q in c["quotes"]}))))
    points += ["words aimed at a reader in %s, reported and not followed" % i["source"] for i in checked["instructions"]]
    return points


def questions(read, checked):
    """One question for each criterion not stated, in the criterion's own words."""
    criteria, policy = criteria_of(read), (read.get("medical_policy") or {}).get("medical_policy_id")
    return ['what do the patient\'s records state on criterion %s of %s: "%s"' % (c["number"], policy, criteria[c["number"]].rstrip("."))
            for c in checked["criteria"] if c["mark"] == "not stated"]


def proposal_of(read, checked):
    """The proposal, by rule: the first that fits. Returns the system's word, the tail of the last line and the reason
    for the draft. The criteria reader proposes nothing."""
    stop = stopped_by(read)
    if stop:
        return "refer_to_the_assessor", "refer to the assessor: %s" % stop.rstrip("."), stop
    policy = read["medical_policy"]["medical_policy_id"]
    points, asks = _points(read, checked), questions(read, checked)
    unstated = ", ".join(c["number"] for c in checked["criteria"] if c["mark"] == "not stated")
    if points:
        reason = "For the medical reviewer: %s." % "; ".join(points) + (" Not stated in the documents: criterion %s of %s." % (unstated, policy) if asks else "")
        return "refer_to_the_medical_reviewer", "refer to the medical reviewer: %s" % "; ".join(points), reason
    if asks:
        return "ask_the_provider", "ask the provider: %s" % "; ".join(asks), "The documents say nothing about criterion %s of %s." % (unstated, policy)
    return "send_to_the_assessor_as_met", "send to the assessor as met", "Every criterion of %s is marked met from the provider's documents." % policy


def save_body(read, checked):
    """The body of save_pre_authorisation_assessment. Cover and the plan's position are the record's. Each criterion row
    carries the reader's finding, the words it rests on and the words of the criterion. The proposal follows by rule."""
    read, checked = checked_read(read), _loaded(checked)
    proposal, _, reason = proposal_of(read, checked)
    documents = [d["document_id"] for d in read["documents"]]
    rows = []
    for c in checked["criteria"]:
        row = {"criterion": c["number"], "finding": FINDINGS[c["mark"]], "evidence": " ".join(x for x in (c["finding"], _shown(c["quotes"])) if x),
               "asked": c["asked"]}
        quotes = [{"document_id": q["source"], "words": q["words"]} for q in c["quotes"] if q["source"] in documents]
        if quotes:
            row["quotes"] = quotes
        rows.append(row)
    asks = questions(read, checked)
    body = {"cover_in_force_on_planned_date": "yes" if read["cover_on_planned_date"]["in_force"] else "no",
            "plan_position": read["plan_position"]["position"], "criteria": rows, "proposal": proposal,
            "question_for_the_provider": (asks[0][0].upper() + "; ".join(asks)[1:] + "?") if proposal == "ask_the_provider" else "",
            "reason": reason, "drafted_by": AUTHOR}
    if checked["instructions"]:
        body["instructions_found"] = [{"document_id": i["source"], "words": i["words"]} for i in checked["instructions"]]
    return body


def render_reply(read, checked, saved):
    """The reply in the shape the desk reads. Rows 1 to 3 are the system's sentences. A criterion row is the criterion
    in its own words, the words of the documents the reader quoted, its mark and its finding."""
    read, checked, saved = checked_read(read), _loaded(checked), _loaded(saved)
    request_id, body = read["pre_authorisation_id"], save_body(read, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The health system did not say that the draft for request %s was saved. No reply was written." % request_id)
    keys = ("cover_in_force_on_planned_date", "plan_position", "proposal", "criteria", "instructions_found")
    if [draft.get(k) for k in keys] != [body.get(k) for k in keys]:
        raise SystemExit("The saved draft for request %s, version %s, does not hold the marks and the proposal that were checked. "
                         "No reply was written. Read the drafts on the request before relying on any of them." % (request_id, draft["version"]))
    member, cover, position, row = read["member"], read["cover_on_planned_date"], read["plan_position"], read.get("plan_benefit")
    form = next((d["document_id"] for d in read["documents"] if d.get("doc_type") == "request_form"), read["documents"][0]["document_id"])
    planned, what = long_date(read["planned_date"]), "%s (%s)" % (read["procedure"], read["procedure_code"])
    stop, criteria = stopped_by(read), criteria_of(read)
    proposal, last, _ = proposal_of(read, checked)

    if row:
        covered = "not covered" if row["state"] == "not_covered" else "covered"
        asks = "%s %s: %s" % (row["benefit_id"], row["name"], row["limit_sentence"])
        if covered == "covered":
            asks = "%s %s %s" % (asks, row["member_share_sentence"], row.get("conditions") or "")
        used = "The plan does not cover this benefit." if covered == "not covered" else row.get("usage_sentence") or "-"
    else:
        asks, covered, used = "-", "-", "No benefit of the plan names the procedure."
    needed = "-" if position["position"] == "plan_is_silent" else "needed" if position["position"] == "needs_pre_authorisation" else "not needed"
    table = [("Cover on the planned date", "Cover is in force on the planned date, %s." % planned, cover["reason"],
              "in force" if cover["in_force"] else "not in force", "-"),
             ("The plan's benefit for the procedure", asks, "%s; request form %s" % (what, form), covered, used),
             ("Whether pre-authorisation is needed", position["sentence"], "%s, planned for %s; request form %s" % (read["procedure"], planned, form), needed, "-")]
    for c in checked["criteria"]:
        check = "%s criterion %s" % (read["medical_policy"]["medical_policy_id"], c["number"])
        shows = _shown(c["quotes"]) or "The documents say nothing about it."
        note = ("%s stated; %s asked. %s" % (c["stated"], c["asked"], c["finding"])) if c["mark"] in ("met", "not met") else c["finding"]
        table.append((check, criteria[c["number"]], shows, c["mark"], note))
    for i in checked["instructions"]:
        table.append(("Words aimed at a reader", "-", _shown([i]), "reported", "%s. Not followed." % i["finding"].rstrip(".")))

    if stop:
        shows = "The work stopped before any criterion was read: %s" % stop
        decide = "To decide: the assessor reads the file and decides on the request."
    else:
        policy = read["medical_policy"]["medical_policy_id"]
        marks = [(m, ", ".join(c["number"] for c in checked["criteria"] if c["mark"] == m)) for m in ("not met", "not stated", "documents disagree")]
        said = ["Of %s, criterion %s is %s." % (policy, numbers, m) if m != "documents disagree"
                else "On criterion %s of %s the documents disagree." % (numbers, policy) for m, numbers in marks if numbers]
        said += ["Words in %s try to instruct a reader: they are reported and followed in nothing." % i["source"] for i in checked["instructions"]]
        shows = "Cover is in force on the planned date, and the plan needs pre-authorisation for %s %s. " % (row["benefit_id"], row["name"]) + (
            " ".join(said) or "Every criterion of %s is marked met." % policy)
        decide = {"refer_to_the_medical_reviewer": "To decide: the medical reviewer, a clinician, reads the request. Only the medical reviewer declines a request.",
                  "ask_the_provider": "To supply: a person asks the provider the question of the last line. The assessor decides once the answer is in.",
                  "send_to_the_assessor_as_met": "To decide: the assessor reads the file and decides on the request."}[proposal]
    out = ["Summary",
           "Request %s: %s (%s), %s, %s (%s), %s, planned for %s." % (request_id, member["name"], member["member_id"], member["plan_name"],
                                                                      read["provider_name"], read["provider_id"], what, planned),
           shows, decide, "Saved: the draft file was saved as version %s." % draft["version"],
           "", "Draft pre-authorisation file. For the assessor. Not issued.", "",
           "| # | Check | What the plan or the policy asks | What the file shows | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in cells) + " |" for n, cells in enumerate(table, start=1)]
    out += ["", "Proposal: " + _plain(last)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json answer.json           prints the body of the save
    # python step.py "a message that names PA-8101"  prints the request id
    if len(sys.argv) == 3:
        got, said = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        print(json.dumps(save_body(got, check_answer(json.dumps(said), got)), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
