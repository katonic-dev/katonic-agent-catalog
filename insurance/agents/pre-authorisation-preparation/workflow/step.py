"""Pre-authorisation Preparation, the code steps of the workflow form. Plain Python, standard library only.

The model's one judgement is whether the provider's documents state the fact each criterion of the medical policy
turns on: met, not met or not stated, with the words of the document it rests on. The health system says whether
cover is in force, what the plan says and which medical policy is read. The code here does the rest:

find_request_id(message)             the one request id in the message
prepare(read, asked_for)             checks what was read and builds the question the model answers
check_answer(read, answer)           holds the model's answer to what was read, or stops
save_body(read, judged)              the body of save_pre_authorisation_assessment, with the proposal worked out by rule
render_reply(read, judged, saved)    the reply, in the shape the chat form's instructions set

read is what get_pre_authorisation_request returns and saved what save_pre_authorisation_assessment returns. A
function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

REQUEST_ID = r"\bPA-\d{4}\b"
MARKS = ("met", "not met", "not stated")            # the closed list the model chooses from, one for each criterion
FINDINGS = {"met": "met", "not met": "not_met", "not stated": "not_stated"}   # the mark, as the health system names it
POSITIONS = ("needs_pre_authorisation", "no_pre_authorisation_needed", "not_covered_by_the_plan", "plan_is_silent")
BOUND = r"\b(at least|no more than) (\d+) (day|week|month|year|session)s?\b"   # a figure a criterion asks for
FIGURE = r"\b(\d+) (day|week|month|year|session)s?\b"                          # a figure a document states
QUOTE_WORDS = 3
AUTHOR = "Pre-authorisation Preparation (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(value):
    """Text with every run of spaces and line breaks as one space, for comparing a quote with its source."""
    return " ".join(str(value if value is not None else "").split())


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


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
    return {str(c["number"]): _words(c["text"]) for c in read["medical_policy"]["criteria"]}


def sources(read):
    """What a criterion may be judged from, by id: the provider's documents, and the row of the member's own plan as the
    system's sentences give it (for a criterion that says the system gives the fact)."""
    found = {d["document_id"]: {"title": d.get("title", ""), "text": d.get("text", "")} for d in read["documents"]}
    row = read.get("plan_benefit")
    if row:
        found[row["benefit_id"]] = {"title": "The row of the member's plan, as the health system gives it",
                                    "text": "%s %s" % (row.get("limit_sentence", ""), row.get("usage_sentence", ""))}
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
        and isinstance(documents, list) and all(isinstance(x, dict) and x.get("document_id") for x in documents) \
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


def prepare(read, asked_for=""):
    """Check the read, then build what the model is given: the criteria of the medical policy and the documents. Where
    the work stopped before the criteria, the model is given nothing to judge and its answer is not used."""
    read = checked_read(read, asked_for)
    criteria = criteria_of(read)
    question = {"request_id": read["pre_authorisation_id"], "procedure": read.get("procedure", ""),
                "medical_policy": read["medical_policy"]["medical_policy_id"] if criteria else "",
                "criteria": [{"number": number, "text": text} for number, text in criteria.items()],
                "documents": [{"document_id": key, "title": s["title"], "text": s["text"]} for key, s in sources(read).items()] if criteria else []}
    if not criteria:
        question["note"] = "No medical policy is read for this request. There is nothing to judge: answer with an empty list of criteria."
    return question


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "criteria" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("criteria"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named criteria. %s" % NOTHING)
    return answer


def figure_fault(mark, text, stated):
    """Where a criterion asks for one figure (at least or no more than a number of days, weeks, months, years or
    sessions) and the words given as stated hold a figure in the same unit, code compares the two. Returns the fault."""
    bounds = re.findall(BOUND, text)
    if len(bounds) != 1:
        return ""
    how, asked, unit = bounds[0][0], int(bounds[0][1]), bounds[0][2]
    figures = re.findall(FIGURE, stated)
    same = [int(n) for n, u in figures if u == unit]
    if not same:
        return "it is marked met and the words given as stated hold no figure" if mark == "met" and not figures else ""
    reaches = same[0] >= asked if how == "at least" else same[0] <= asked
    if reaches and mark == "not met":
        return "it is marked not met and %d %ss stated meets %s %d %ss" % (same[0], unit, how, asked, unit)
    if not reaches and mark == "met":
        return "it is marked met and %d %ss stated does not meet %s %d %ss" % (same[0], unit, how, asked, unit)
    return ""


def check_answer(read, answer):
    """Hold the model's answer to the request that was read. Returns one judged row for each criterion of the medical
    policy, in the policy's order. Where no medical policy is read the answer is not used and no row is returned. Any
    fault stops the run before anything is saved."""
    read = checked_read(read)
    criteria, known = criteria_of(read), sources(read)
    if not criteria:
        return []
    answer = parse_answer(answer)
    faults = []
    if answer.get("request_id") != read["pre_authorisation_id"]:
        faults.append("it names request %s and the request read is %s" % (answer.get("request_id"), read["pre_authorisation_id"]))
    rows = [row for row in answer["criteria"] if isinstance(row, dict)]
    if len(rows) != len(answer["criteria"]):
        faults.append("an entry of criteria is not an object")
    given = [str(row.get("number")) for row in rows]
    for number in criteria:
        if given.count(number) == 0:
            faults.append("criterion %s is missing" % number)
        elif given.count(number) > 1:
            faults.append("criterion %s is given %d times" % (number, given.count(number)))
    for number in sorted({x for x in given if x not in criteria}):
        faults.append("%s is not a criterion of %s" % (number, read["medical_policy"]["medical_policy_id"]))
    judged = {}
    for row in rows:
        number = str(row.get("number"))
        if number not in criteria:
            continue
        name, mark, document_id = "criterion %s" % number, row.get("mark"), str(row.get("document_id") or "")
        quote, stated, asked = _words(row.get("quote")), _words(row.get("stated")), _words(row.get("asked"))
        if mark not in MARKS:
            faults.append('%s has the mark "%s", which is not one of: %s' % (name, mark, ", ".join(MARKS)))
            continue
        if _words(row.get("criterion_text")) != criteria[number]:
            faults.append("%s is not given in its own words" % name)
        if document_id not in known:
            faults.append("%s names the document %s, which is not a document of the request" % (name, document_id or "(none)"))
        elif mark == "not stated":
            if quote or stated:
                faults.append("%s is marked not stated and still quotes the file" % name)
            quote, stated, asked = "", "", ""
        else:
            if len(quote.split()) < QUOTE_WORDS or quote not in _words(known[document_id]["text"]):
                faults.append("%s does not quote %s word for word, in at least %d words" % (name, document_id, QUOTE_WORDS))
            if not stated or stated not in quote:
                faults.append("for %s the words given as stated are not in the quote" % name)
            if not asked or asked not in criteria[number]:
                faults.append("for %s the words given as asked are not in the criterion" % name)
            fault = figure_fault(mark, criteria[number], stated)
            if fault:
                faults.append("for %s %s" % (name, fault))
        judged[number] = {"number": number, "mark": mark, "document_id": document_id, "quote": quote, "stated": stated, "asked": asked}
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return [judged[number] for number in criteria]


def not_met_points(read, judged):
    policy = (read.get("medical_policy") or {}).get("medical_policy_id")
    return ["criterion %s of %s, %s stated where the criterion asks for %s" % (j["number"], policy, j["stated"], j["asked"])
            for j in judged if j["mark"] == "not met"]


def questions(read, judged):
    """One question for each criterion not stated, in the criterion's own words."""
    criteria, policy = criteria_of(read), (read.get("medical_policy") or {}).get("medical_policy_id")
    return ['what do the patient\'s records state on criterion %s of %s: "%s"' % (j["number"], policy, criteria[j["number"]].rstrip("."))
            for j in judged if j["mark"] == "not stated"]


def proposal_of(read, judged):
    """The proposal, by the rule of the chat form: the first that fits. Returns the system's word, the tail of the last
    line and the reason for the draft."""
    stop = stopped_by(read)
    if stop:
        return "refer_to_the_assessor", "refer to the assessor: %s" % stop.rstrip("."), stop
    policy = read["medical_policy"]["medical_policy_id"]
    not_met, asks = not_met_points(read, judged), questions(read, judged)
    unstated = ", ".join(j["number"] for j in judged if j["mark"] == "not stated")
    if not_met:
        reason = "Not met: %s." % "; ".join(not_met) + (" Not stated in the documents: criterion %s of %s." % (unstated, policy) if asks else "")
        return "refer_to_the_medical_reviewer", "refer to the medical reviewer: %s" % "; ".join(not_met), reason
    if asks:
        return "ask_the_provider", "ask the provider: %s" % "; ".join(asks), "The documents say nothing about criterion %s of %s." % (unstated, policy)
    return "send_to_the_assessor_as_met", "send to the assessor as met", "Every criterion of %s is marked met from the provider's documents." % policy


def save_body(read, judged):
    """The body of save_pre_authorisation_assessment. Cover and the plan's position are the record's. The proposal
    follows from the marks by rule."""
    read = checked_read(read)
    proposal, _, reason = proposal_of(read, judged)
    rows = [{"criterion": j["number"], "finding": FINDINGS[j["mark"]],
             "evidence": ("The documents say nothing about it. %s would have to state it." % j["document_id"]) if j["mark"] == "not stated"
             else '"%s" (%s)' % (j["quote"], j["document_id"])} for j in judged]
    asks = questions(read, judged)
    return {"cover_in_force_on_planned_date": "yes" if read["cover_on_planned_date"]["in_force"] else "no",
            "plan_position": read["plan_position"]["position"], "criteria": rows, "proposal": proposal,
            "question_for_the_provider": (asks[0][0].upper() + "; ".join(asks)[1:] + "?") if proposal == "ask_the_provider" else "",
            "reason": reason, "drafted_by": AUTHOR}


def render_reply(read, judged, saved):
    """The reply in the chat form's shape. Rows 1 to 3 are the system's sentences. A criterion row is the criterion in
    its own words, the model's mark and the words of the document it gave."""
    read, saved = checked_read(read), _loaded(saved)
    request_id, body = read["pre_authorisation_id"], save_body(read, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The health system did not say that the draft for request %s was saved. No reply was written." % request_id)
    if [draft.get(k) for k in ("cover_in_force_on_planned_date", "plan_position", "proposal", "criteria")] != \
            [body[k] for k in ("cover_in_force_on_planned_date", "plan_position", "proposal", "criteria")]:
        raise SystemExit("The saved draft for request %s, version %s, does not hold the marks and the proposal that were checked. "
                         "No reply was written. Read the drafts on the request before relying on any of them." % (request_id, draft["version"]))
    member, cover, position, row = read["member"], read["cover_on_planned_date"], read["plan_position"], read.get("plan_benefit")
    form = next((d["document_id"] for d in read["documents"] if d.get("doc_type") == "request_form"), read["documents"][0]["document_id"] if read["documents"] else "-")
    planned, what = long_date(read["planned_date"]), "%s (%s)" % (read["procedure"], read["procedure_code"])
    stop, criteria = stopped_by(read), criteria_of(read)
    proposal, last, _ = proposal_of(read, judged)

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
    for j in judged:
        check = "%s criterion %s" % (read["medical_policy"]["medical_policy_id"], j["number"])
        if j["mark"] == "not stated":
            table.append((check, criteria[j["number"]], "The documents say nothing about it.", j["mark"],
                          "%s would settle it: it would have to state what the criterion asks." % j["document_id"]))
        else:
            table.append((check, criteria[j["number"]], '"%s" (%s)' % (j["quote"], j["document_id"]), j["mark"],
                          "%s stated; %s asked" % (j["stated"], j["asked"])))

    if stop:
        shows = "The work stopped before any criterion was read: %s" % stop
        decide = "To decide: the assessor reads the file and decides on the request."
    else:
        policy = read["medical_policy"]["medical_policy_id"]
        marks = [(m, ", ".join(j["number"] for j in judged if j["mark"] == m)) for m in ("not met", "not stated")]
        shows = "Cover is in force on the planned date, and the plan needs pre-authorisation for %s %s. " % (row["benefit_id"], row["name"]) + (
            " ".join("Of %s, criterion %s is %s." % (policy, numbers, m) for m, numbers in marks if numbers)
            or "Every criterion of %s is marked met." % policy)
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
        prepare(got)
        print(json.dumps(save_body(got, check_answer(got, said)), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
