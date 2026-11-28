"""Medical Claims Adjudication Support, the code steps of the workflow form. Plain Python, standard library only.

The model's one judgement is, for a claim held for medical necessity, whether the documents of the claim state the
fact each criterion of the medical policy turns on: met, not met or not stated, with the words it rests on. For the
three other hold reasons the model has no part: the health system says whether an earlier claim is the same, whether
cover was in force and what is over a limit. The system does every sum. The code here does the rest:

find_claim_id(message)               the one medical claim id in the message
prepare(read, asked_for)             checks what was read and builds the question the model answers
check_answer(read, answer)           holds the model's answer to what was read, or stops
save_body(read, judged)              the body of save_medical_claim_determination, with the suggestion worked out by rule
render_reply(read, judged, saved)    the reply, in the shape the chat form's instructions set

read is what get_medical_claim returns and saved what save_medical_claim_determination returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bMC-\d{4}\b"
MARKS = ("met", "not met", "not stated")            # the closed list the model chooses from, one for each criterion
FINDINGS = {"met": "met", "not met": "not_met", "not stated": "not_stated"}   # the mark, as the health system names it
HOLDS = {"duplicate": "duplicate", "eligibility": "eligibility", "limit": "limit", "medical_necessity": "medical necessity"}
TOTALS = ("total_claimed", "total_within_the_limits", "total_over_the_limits", "member_share", "plan_pays", "member_pays")
IF_MET = "plan_pays_if_the_medical_policy_is_met"
BOUND = r"\b(at least|no more than) (\d+) (day|week|month|year|session)s?\b"   # a figure a criterion asks for
FIGURE = r"\b(\d+) (day|week|month|year|session)s?\b"                          # a figure a document states
QUOTE_WORDS = 3
AUTHOR = "Medical Claims Adjudication Support (workflow form)"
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


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_claim_id(message):
    """The one medical claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one medical claim by its id, for example MC-9104. It names %s. Nothing was reviewed or saved."
                         % (", ".join(found) if found else "none"))
    return found[0]


def criteria_of(read):
    """The criteria of the medical policy, by number, for a claim held for medical necessity. Empty for any other hold."""
    if read.get("hold_reason") != "medical_necessity":
        return {}
    return {str(c["number"]): _words(c["text"]) for c in read["medical_policy"]["criteria"]}


def sources(read):
    """What a criterion may be judged from, by id: the documents of the claim, and under the claim's own id the health
    system's sentence on the sessions used (for a criterion that says the system gives the fact)."""
    found = {d["document_id"]: {"title": d.get("title", ""), "text": d.get("text", "")} for d in read["documents"]}
    used = read.get("sessions_used_before_this_claim")
    if isinstance(used, dict) and used.get("sentence"):
        found[read["claim_id"]] = {"title": "The health system's own sentence on the sessions used", "text": used["sentence"]}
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
    cover, figures, compared, documents, lines = (read.get(k) for k in (
        "cover_on_date_of_service", "if_paid_under_the_plan", "compared_with", "documents", "lines"))
    whole = read.get("hold_reason") in HOLDS and read.get("hold_note") and isinstance(read.get("member"), dict) \
        and isinstance(cover, dict) and isinstance(cover.get("in_force"), bool) and cover.get("reason") \
        and isinstance(lines, list) and bool(lines) and isinstance(documents, list) \
        and all(isinstance(x, dict) and x.get("document_id") for x in documents) and len({x["document_id"] for x in documents}) == len(documents) \
        and isinstance(compared, list) and all(isinstance(x, dict) and x.get("earlier_claim_id") and x.get("sentence")
                                               and isinstance(x.get("member_provider_date_and_code_all_match"), bool) for x in compared) \
        and isinstance(figures, dict) and all(_number(figures.get(k)) for k in TOTALS) and (IF_MET not in figures or _number(figures[IF_MET])) \
        and isinstance(figures.get("lines"), list) and [x.get("line_id") for x in figures["lines"]] == [x.get("line_id") for x in lines] \
        and all(_number(x.get("over_the_limit")) and x.get("note") for x in figures["lines"]) \
        and isinstance(figures.get("working"), list) and bool(figures["working"])
    if not whole:
        raise SystemExit("Claim %s cannot be read whole: the hold reason, the cover on the date of service, the earlier claims, the lines "
                         "or what the plan's terms give is missing or cannot be read. %s" % (claim_id, NOTHING))
    if read["hold_reason"] == "medical_necessity":
        policy = read.get("medical_policy")
        rows = policy.get("criteria") if isinstance(policy, dict) else None
        if not (isinstance(rows, list) and rows and policy.get("medical_policy_id") and all(isinstance(c, dict) and c.get("number") and c.get("text") for c in rows)
                and len({str(c["number"]) for c in rows}) == len(rows)):
            raise SystemExit("Claim %s is held for medical necessity and the record gives no medical policy that can be read. %s" % (claim_id, NOTHING))
    return read


def prepare(read, asked_for=""):
    """Check the read, then build what the model is given: the criteria of the medical policy and the documents. For a
    claim not held for medical necessity the model is given nothing to judge and its answer is not used."""
    read = checked_read(read, asked_for)
    criteria = criteria_of(read)
    question = {"claim_id": read["claim_id"], "medical_policy": read["medical_policy"]["medical_policy_id"] if criteria else "",
                "criteria": [{"number": number, "text": text} for number, text in criteria.items()],
                "documents": [{"document_id": key, "title": s["title"], "text": s["text"]} for key, s in sources(read).items()] if criteria else []}
    if not criteria:
        question["note"] = "This claim is not held for medical necessity. There is nothing to judge: answer with an empty list of criteria."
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
    """Hold the model's answer to the claim that was read. Returns one judged row for each criterion of the medical
    policy, in the policy's order. For a claim not held for medical necessity the answer is not used and no row is
    returned. Any fault stops the run before anything is saved."""
    read = checked_read(read)
    criteria, known = criteria_of(read), sources(read)
    if not criteria:
        return []
    answer = parse_answer(answer)
    faults = []
    if answer.get("claim_id") != read["claim_id"]:
        faults.append("it names claim %s and the claim read is %s" % (answer.get("claim_id"), read["claim_id"]))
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
        if mark == "not stated":
            if quote or stated or document_id:
                faults.append("%s is marked not stated and still names or quotes a document" % name)
            document_id, quote, stated, asked = "", "", "", ""
        elif document_id not in known:
            faults.append("%s names the document %s, which is not a document of the claim" % (name, document_id or "(none)"))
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


def hold_mark(read, judged):
    """The mark of the first row: the finding on the hold reason, from the rows below it."""
    hold, marks = read["hold_reason"], [j["mark"] for j in judged]
    if hold == "duplicate":
        return "duplicate" if any(x["member_provider_date_and_code_all_match"] for x in read["compared_with"]) else "not a duplicate"
    if hold == "eligibility":
        return "in force" if read["cover_on_date_of_service"]["in_force"] else "not in force"
    if hold == "limit":
        return "over the limit" if read["if_paid_under_the_plan"]["total_over_the_limits"] > 0 else "within the limit"
    return "not met" if "not met" in marks else "not stated" if "not stated" in marks else "met"


def suggestion_of(read, judged):
    """The suggestion, by the rule of the chat form: the first that fits. Returns the system's word, the tail of the
    last line, the reasons for the draft, the earlier claim a duplicate repeats and the question for the provider."""
    figures, cover = read["if_paid_under_the_plan"], read["cover_on_date_of_service"]
    policy = (read.get("medical_policy") or {}).get("medical_policy_id")
    criteria = criteria_of(read)
    same = [x for x in read["compared_with"] if x["member_provider_date_and_code_all_match"]]
    not_met = ["%s criterion %s, %s stated where the criterion asks for %s" % (policy, j["number"], j["stated"], j["asked"])
               for j in judged if j["mark"] == "not met"]
    unstated = [j["number"] for j in judged if j["mark"] == "not stated"]
    if same:
        return ("do_not_pay", "do not pay: a duplicate of %s, for the assessor to decide" % same[0]["earlier_claim_id"],
                [x["sentence"] for x in same], same[0]["earlier_claim_id"], "")
    if not cover["in_force"]:
        return "do_not_pay", "do not pay: cover was not in force on the date of service, for the assessor to decide", [cover["reason"]], None, ""
    if not_met:
        reasons = ["Not met: %s." % point for point in not_met] + ["The file says nothing about criterion %s of %s." % (n, policy) for n in unstated]
        return "refer_to_the_medical_reviewer", "refer to the medical reviewer: %s" % "; ".join(not_met), reasons, None, ""
    if unstated:
        asks = ['for criterion %s of %s, what the criterion asks and the file lacks: "%s"' % (n, policy, criteria[n].rstrip(".")) for n in unstated]
        return ("ask_the_provider", "ask the provider: %s" % "; ".join(asks), ["The file says nothing about criterion %s of %s." % (n, policy) for n in unstated],
                None, "Please send, %s." % "; ".join(asks))
    amount = figures[IF_MET] if judged and IF_MET in figures else figures["plan_pays"]
    reasons = [x["sentence"] for x in read["compared_with"]] if read["hold_reason"] == "duplicate" else []
    reasons += [cover["reason"]] if read["hold_reason"] == "eligibility" else []
    reasons += ["Of the amount claimed, %s is within the plan's limits and %s is over them." % (
        usd(figures["total_within_the_limits"]), usd(figures["total_over_the_limits"]))] if read["hold_reason"] == "limit" else []
    reasons += ["Every criterion of %s is marked met from the documents of the claim." % policy] if judged else []
    reasons.append("As the health system works it out, the plan's terms give %s for the plan to pay." % usd(amount))
    return "pay_as_the_plan_allows", "pay as the plan allows: %s, for the assessor to decide" % usd(amount), reasons, None, ""


def save_body(read, judged):
    """The body of save_medical_claim_determination. It holds no figure of its own working: the system stores its own
    figures with the draft."""
    read = checked_read(read)
    suggestion, _, reasons, duplicate_of, question = suggestion_of(read, judged)
    rows = [{"criterion": j["number"], "finding": FINDINGS[j["mark"]],
             "evidence": "The file holds no document that states it." if j["mark"] == "not stated" else '"%s" (%s)' % (j["quote"], j["document_id"])}
            for j in judged]
    return {"suggestion": suggestion, "reasons": reasons, "duplicate_of": duplicate_of, "criteria": rows, "question_for_the_provider": question,
            "notes": "Held for: %s. The finding on the hold: %s." % (HOLDS[read["hold_reason"]], hold_mark(read, judged)), "drafted_by": AUTHOR}


def plan_sentences(read):
    """What the plan's terms give, in the system's figures, and the system's sentence on a medical policy that is met."""
    figures = read["if_paid_under_the_plan"]
    text = "Claimed %s; within the limits %s; over the limits %s; the member's share %s; the plan pays %s; the member pays %s." % tuple(
        usd(figures[k]) for k in TOTALS)
    if IF_MET not in figures:
        return text, ""
    last = str(figures["working"][-1])
    return text, last if usd(figures[IF_MET]) in last else "If the medical policy is met, the plan would pay %s in all." % usd(figures[IF_MET])


def render_reply(read, judged, saved):
    """The reply in the chat form's shape. Every figure and every sentence on an earlier claim, on cover and on a limit
    is the system's. A criterion row is the criterion in its own words, the model's mark and the words it quoted."""
    read, saved = checked_read(read), _loaded(saved)
    claim_id, body = read["claim_id"], save_body(read, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The health system did not say that the draft for claim %s was saved. No reply was written." % claim_id)
    figures, stored = read["if_paid_under_the_plan"], draft.get("figures_worked_out_by_the_system") or {}
    if [draft.get(k) for k in ("suggestion", "duplicate_of", "criteria")] != [body[k] for k in ("suggestion", "duplicate_of", "criteria")] \
            or [stored.get(k) for k in TOTALS + (IF_MET,)] != [figures.get(k) for k in TOTALS + (IF_MET,)]:
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the suggestion that was checked and the figures that were read. "
                         "No reply was written. Read the drafts on the claim before relying on any of them." % (claim_id, draft["version"]))
    member, cover, hold, compared = read["member"], read["cover_on_date_of_service"], read["hold_reason"], read["compared_with"]
    criteria, policy = criteria_of(read), (read.get("medical_policy") or {}).get("medical_policy_id")
    first, in_force = hold_mark(read, judged), "in force" if cover["in_force"] else "not in force"
    suggestion, last, _, _, _ = suggestion_of(read, judged)
    plan, if_met = plan_sentences(read)

    table = [("Hold reason: %s" % HOLDS[hold], read["hold_note"], claim_id, first, "The finding on the hold reason, from the rows below.")]
    for x in compared:
        same = x["member_provider_date_and_code_all_match"]
        table.append(("Earlier claim %s" % x["earlier_claim_id"], x["sentence"], x["earlier_claim_id"], "duplicate" if same else "not a duplicate",
                      "The system says member, provider, code and date of service are %s." % ("all the same" if same else "not all the same")))
    if hold == "duplicate" and not compared:
        table.append(("Earlier claim", read.get("compared_with_note") or "No earlier claim of this member carries the same code.", claim_id,
                      "not a duplicate", "The system set no earlier claim line beside this claim."))
    table.append(("Cover on the date of service", cover["reason"], member["member_id"], in_force, "-"))
    if hold == "limit":
        table += [("Plan's limit %s" % x["line_id"], x["note"], x["line_id"], "over the limit" if x["over_the_limit"] > 0 else "within the limit", "-")
                  for x in figures["lines"]]
    for j in judged:
        check = "%s criterion %s: %s" % (policy, j["number"], criteria[j["number"]])
        if j["mark"] == "not stated":
            table.append((check, "No document of the file speaks of it.", policy, j["mark"],
                          "What would settle it is the document the criterion names. A person asks the provider for it."))
        else:
            table.append((check, '"%s"' % j["quote"], j["document_id"], j["mark"], "%s stated; %s asked" % (j["stated"], j["asked"])))
    table.append(("What the plan's terms give", " ".join(x for x in (plan, if_met) if x), claim_id, "worked out",
                  "What the plan's terms give, as the system works it out. It is not a decision to pay."))

    if hold == "duplicate":
        shows = "Held as a possible duplicate, and the finding is: %s." % first
    elif hold == "eligibility":
        shows = "Held for eligibility. %s" % cover["reason"]
    elif hold == "limit":
        shows = "Held for the limit: %s is within the plan's limits and %s is over them." % (usd(figures["total_within_the_limits"]), usd(figures["total_over_the_limits"]))
    else:
        marks = [(m, ", ".join(j["number"] for j in judged if j["mark"] == m)) for m in ("not met", "not stated")]
        shows = "Held for medical necessity. " + (" ".join("Of %s, criterion %s is %s." % (policy, numbers, m) for m, numbers in marks if numbers)
                                                  or "Every criterion of %s is marked met." % policy)
    same = [x["earlier_claim_id"] for x in compared if x["member_provider_date_and_code_all_match"]]
    if same:
        shows += " %s is for the same member, provider, code and date of service." % same[0]
    elif hold != "eligibility" and not cover["in_force"]:
        shows += " %s" % cover["reason"]
    decide = {"pay_as_the_plan_allows": "To decide: the assessor decides whether the plan pays.",
              "do_not_pay": "To decide: the assessor decides. Nothing is decided here.",
              "refer_to_the_medical_reviewer": "To decide: the medical reviewer reads the claim, and the assessor decides.",
              "ask_the_provider": "To supply: what the last line names, from the provider. A person asks, and the assessor decides once it is in."}[suggestion]
    services = sorted({line["date_of_service"] for line in read["lines"]})
    out = ["Summary",
           "Claim %s: %s (%s), %s (%s), %s claimed, date%s of service %s." % (
               claim_id, member["name"], member["member_id"], read.get("provider_name", ""), read["provider_id"], usd(read["amount_claimed"]),
               "" if len(services) == 1 else "s", ", ".join(long_date(x) for x in services)),
           shows, "What the plan's terms give, as the system works it out: the plan pays %s and the member pays %s.%s" % (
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
        prepare(got)
        print(json.dumps(save_body(got, check_answer(got, said)), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))
