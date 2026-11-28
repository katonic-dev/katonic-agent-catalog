"""Settlement Calculation, the code steps of the workflow form. Plain Python, standard library only.

The model's one judgement is which invoice or estimate lines the policy wording does not cover. The claims system
does every sum. The code here does the rest:

find_claim_id(message)                      the one claim id in the message
prepare(claim, wording, asked_for)          checks what was read and builds the question the model answers
check_answer(claim, wording, answer)        holds the model's answer to what was read, or stops
save_body(claim, judged)                    the body of calculate_settlement and of save_settlement_calculation
render_reply(claim, judged, calculation, saved)   the reply, in the shape the chat form's instructions set

claim is what get_claim returns, wording what get_policy_wording returns, calculation what calculate_settlement
returns and saved what save_settlement_calculation returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date
from fractions import Fraction

CLAIM_ID = r"\bCLM-\d{4}\b"
MARKS = ("covered", "not covered", "cannot tell")   # the closed list the model chooses from, one for each line
SECTION_2 = "2."                                    # clause numbers of section 2, what is not covered
REASON_LIMIT = 200
AUTHOR = "Settlement Calculation (workflow form)"
NO_DECISION = "No decision on cover is recorded on the claim."
NOTHING = "Nothing was worked out or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FIGURES = ("total_claimed", "total_allowed", "deductible", "deductible_clause", "amount_payable", "approval_needed_from")
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _same_amount(given, true):
    if isinstance(given, bool) or not isinstance(given, (int, float)):
        return False
    return Fraction(str(given)) == Fraction(str(true))


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_claim_id(message):
    """The one claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one claim by its id, for example CLM-4009. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def claim_lines(claim):
    """Every invoice and estimate line of the claim, in the system's order, each with the id of its document."""
    return [dict(line, document_id=doc["document_id"]) for doc in claim.get("documents", []) for line in doc.get("lines", [])]


def exclusions(wording):
    """The clauses of section 2 of the wording, by number."""
    return {c["clause"]: c for c in wording.get("clauses", []) if str(c.get("clause", "")).startswith(SECTION_2)}


def decision_sentence(claim):
    d = claim.get("decision")
    if not d:
        return NO_DECISION
    who = "%s, %s," % (d["decided_by"], d["role"]) if d.get("role") else d["decided_by"]
    if d["decision"] == "cover_accepted":
        return "Cover was accepted by %s on %s under clause %s." % (who, long_date(d["decided_on"]), d["clause"])
    if d["decision"] == "declined":
        return "Claim %s was declined by %s on %s under clause %s." % (claim["claim_id"], who, long_date(d["decided_on"]), d["clause"])
    raise SystemExit("Claim %s holds a decision this form does not know: %s. %s" % (claim["claim_id"], d["decision"], NOTHING))


def prepare(claim, wording, asked_for=""):
    """Check the two reads, then build what the model is given: the lines to judge and the clauses of section 2."""
    claim, wording = _loaded(claim), _loaded(wording)
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    claim_id = claim["claim_id"]
    if asked_for and claim_id != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, claim_id, NOTHING))
    sentence = decision_sentence(claim)
    if (claim.get("decision") or {}).get("decision") == "declined":
        raise SystemExit("%s No settlement was worked out and nothing was saved." % sentence)
    clauses = exclusions(wording) if isinstance(wording, dict) else {}
    if not clauses or wording.get("wording_id") != claim.get("wording_id") or str(wording.get("version")) != str(claim.get("wording_version")):
        raise SystemExit("The policy wording of claim %s cannot be read as the claim names it (wording %s, version %s), so no line was judged. %s"
                         % (claim_id, claim.get("wording_id"), claim.get("wording_version"), NOTHING))
    lines = claim_lines(claim)
    ids = [line["line_id"] for line in lines]
    if not lines:
        raise SystemExit("Claim %s has no invoice or estimate line to work from. %s" % (claim_id, NOTHING))
    if len(ids) != len(set(ids)):
        raise SystemExit("Claim %s holds the same line id twice. %s" % (claim_id, NOTHING))
    return {
        "claim_id": claim_id,
        "claim_type": claim.get("claim_type_label", ""),
        "what_happened": claim.get("description", ""),
        "documents": [{"document_id": doc["document_id"], "title": doc.get("title", ""), "text": doc.get("text", "")}
                      for doc in claim.get("documents", []) if doc.get("readable", True)],
        "lines": [{k: line[k] for k in ("line_id", "document_id", "description", "category", "amount", "quantity", "unit_amount") if k in line}
                  for line in lines],
        "wording_id": wording["wording_id"],
        "clauses_of_section_2": [{"clause": c["clause"], "heading": c.get("heading", ""), "text": c["text"]} for c in clauses.values()],
    }


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "lines" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("lines"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named lines. %s" % NOTHING)
    return answer


def check_answer(claim, wording, answer):
    """Hold the model's answer to the claim and the wording that were read. Returns one judged row for each line of
    the claim, in the system's order: line_id, mark, clause, reason. Any fault stops the run before a sum is asked for."""
    claim, wording, answer = _loaded(claim), _loaded(wording), parse_answer(answer)
    by_id = {line["line_id"]: line for line in claim_lines(claim)}
    clauses = exclusions(wording)
    faults = []
    if answer.get("claim_id") != claim["claim_id"]:
        faults.append("it names claim %s and the claim read is %s" % (answer.get("claim_id"), claim["claim_id"]))
    rows = [row for row in answer["lines"] if isinstance(row, dict)]
    if len(rows) != len(answer["lines"]):
        faults.append("an entry of lines is not an object")
    given = [row.get("line_id") for row in rows]
    for line_id in by_id:
        if given.count(line_id) == 0:
            faults.append("line %s is missing" % line_id)
        elif given.count(line_id) > 1:
            faults.append("line %s is given %d times" % (line_id, given.count(line_id)))
    for line_id in sorted({str(x) for x in given if x not in by_id}):
        faults.append("%s is not a line of the claim" % line_id)
    judged = {}
    for row in rows:
        line_id = row.get("line_id")
        if line_id not in by_id:
            continue
        line, mark = by_id[line_id], row.get("mark")
        clause, quoted, reason = _plain(row.get("clause")), _plain(row.get("clause_text")), _plain(row.get("reason"))
        if mark not in MARKS:
            faults.append('line %s has the mark "%s", which is not one of: %s' % (line_id, mark, ", ".join(MARKS)))
            continue
        if not _same_amount(row.get("amount"), line["amount"]):
            faults.append("line %s is given the amount %s and the claim says %s" % (line_id, row.get("amount"), line["amount"]))
        if mark == "covered":
            if clause not in ("", "none") or quoted not in ("", "none"):
                faults.append("line %s is marked covered and still names a clause" % line_id)
            clause, reason = "", ""
        else:
            if clause not in clauses:
                faults.append("line %s names clause %s, which is not a clause of section 2 of wording %s" % (line_id, clause or "(none)", wording.get("wording_id")))
            elif quoted != _plain(clauses[clause]["text"]):
                faults.append("line %s does not give the text of clause %s word for word" % (line_id, clause))
            if not reason:
                faults.append("line %s has no reason" % line_id)
            elif len(reason) > REASON_LIMIT:
                faults.append("the reason for line %s is longer than %d characters" % (line_id, REASON_LIMIT))
            for figure in re.findall(r"\d[\d,]*\.\d\d", reason):
                if Fraction(figure.replace(",", "")) != Fraction(str(line["amount"])):
                    faults.append("the reason for line %s holds the figure %s, which is not the amount of the line" % (line_id, figure))
        judged[line_id] = {"line_id": line_id, "mark": mark, "clause": clause, "reason": reason}
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return [judged[line_id] for line_id in by_id]


def open_points(judged):
    """One sentence for each line the model could not tell about. Such a line stays in the calculation."""
    return ["the file does not settle whether clause %s applies to line %s: %s" % (j["clause"], j["line_id"], j["reason"])
            for j in judged if j["mark"] == "cannot tell"]


def save_body(claim, judged):
    """The body of save_settlement_calculation. calculate_settlement takes the same body and reads only excluded_lines."""
    claim = _loaded(claim)
    notes = [decision_sentence(claim)] + ["The adjuster must settle this first: %s." % point.rstrip(".") for point in open_points(judged)]
    return {"excluded_lines": [{"line_id": j["line_id"], "clause": j["clause"], "reason": j["reason"]} for j in judged if j["mark"] == "not covered"],
            "notes": " ".join(notes), "drafted_by": AUTHOR}


def _agrees(claim, judged, result, what):
    """Stop unless the system's result holds every line of the claim, with its amount, and left out exactly the lines judged not covered."""
    lines = claim_lines(claim)
    rows = result.get("lines") if isinstance(result, dict) else None
    ok = isinstance(rows, list) and result.get("claim_id") == claim["claim_id"] and [r.get("line_id") for r in rows] == [line["line_id"] for line in lines]
    for line, j, r in zip(lines, judged, rows if ok else []):
        left_out = j["mark"] == "not covered"
        ok = ok and _same_amount(r.get("amount"), line["amount"]) and r.get("excluded") is left_out and (not left_out or r.get("clause") == j["clause"])
    if not ok:
        raise SystemExit("The %s of the claims system does not agree with the lines that were checked for claim %s. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (what, claim["claim_id"]))


def render_reply(claim, judged, calculation, saved):
    """The reply in the chat form's shape. Every figure is the system's, from the saved draft."""
    claim, calculation, saved = _loaded(claim), _loaded(calculation), _loaded(saved)
    _agrees(claim, judged, calculation, "calculation")
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the draft for claim %s was saved. No reply was written." % claim["claim_id"])
    _agrees(claim, judged, draft, "saved draft")
    if [draft.get(k) for k in FIGURES] != [calculation.get(k) for k in FIGURES] or \
            [r.get("allowed") for r in draft["lines"]] != [r.get("allowed") for r in calculation["lines"]]:
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the figures of the calculation. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (claim["claim_id"], draft["version"]))
    by_line = {j["line_id"]: j for j in judged}
    points = open_points(judged)
    approver = draft["approval_needed_from"]
    rule = draft.get("authority_rule", "HG-5")
    payable = usd(draft["amount_payable"])
    accepted = (claim.get("decision") or {}).get("decision") == "cover_accepted"

    shows, table = [], []
    for n, r in enumerate(draft["lines"], start=1):
        j = by_line[r["line_id"]]
        if r["excluded"]:
            clause, mark, note = r["clause"], "not covered", j["reason"]
            shows.append("line %s is not covered under clause %s" % (r["line_id"], r["clause"]))
        elif r["limited"]:
            clause, mark, note = r["clause"], "limited", r["note"]
            shows.append("line %s is limited to %s by clause %s" % (r["line_id"], usd(r["allowed"]), r["clause"]))
        else:
            clause, mark, note = "none", "allowed", "allowed in full"
        if j["mark"] == "cannot tell":
            note = "%s; clause %s may apply and the file does not settle it: %s" % (note.rstrip("."), j["clause"], j["reason"])
        table.append((n, "%s: %s" % (r["line_id"], r["description"]), usd(r["amount"]), usd(r["allowed"]), clause, mark, note))
    n = len(table)
    table.append((n + 1, "Total allowed", usd(draft["total_claimed"]), usd(draft["total_allowed"]), "none", "worked out", "-"))
    table.append((n + 2, "Deductible", "none", usd(draft["deductible"]), draft["deductible_clause"], "worked out", "Taken from the total allowed."))
    table.append((n + 3, "Amount payable", "none", payable, "none", "worked out", "Needs the approval of the %s under rule %s." % (approver, rule)))

    figures = "Total claimed %s. %sThe amount payable is %s." % (
        usd(draft["total_claimed"]), "".join(s[0].upper() + s[1:] + ". " for s in shows) or "Every line is allowed in full. ", payable)
    decide = "To decide: the amount needs the approval of the %s under rule %s." % (approver, rule)
    if not accepted:
        decide = "To decide: the adjuster must decide on cover first. The amount would then need the approval of the %s under rule %s." % (approver, rule)
    if points:
        proposal = "Proposal: refer to the adjuster: %s" % "; ".join(points)
    elif accepted:
        proposal = "Proposal: pay %s, for the approval of the %s under rule %s" % (payable, approver, rule)
    else:
        proposal = "Proposal: refer to the adjuster: no decision on cover is recorded; the amount would be %s, for the approval of the %s under rule %s" % (
            payable, approver, rule)

    out = ["Summary",
           "Claim %s: %s, %s, loss on %s." % (claim["claim_id"], claim["claimant"], claim["claim_type_label"], long_date(claim["loss_date"])),
           decision_sentence(claim), figures, decide,
           "Saved: the draft calculation was saved as version %s." % draft["version"],
           "", "Draft settlement. For the adjuster. Not issued.", "",
           "| # | Line | Claimed | Allowed | Clause | Mark | Note |", "|---|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in row) + " |" for row in table]
    out += ["", "Working"] + [str(line) for line in draft["working"]] + ["", proposal]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py claim.json wording.json answer.json   prints the body of the calculation and of the save
    # python step.py "a message that names CLM-4009"       prints the claim id
    if len(sys.argv) == 4:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]
        prepare(read[0], read[1])
        print(json.dumps(save_body(read[0], check_answer(*read)), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))
