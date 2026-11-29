"""Coverage Check, the code steps of the workflow form. Plain Python, standard library only.

The model's judgement is the reading itself: which clauses and endorsements bear on the loss, the mark each one
takes, the fact of the file each mark rests on, where the wording is silent, and whether the file names a party to
recover from. The code here does the rest:

find_claim_id(message)                               the one claim id in the message
prepare(claim, policy, wording, guide, asked_for)    checks the four reads and builds the question the model answers
check_answer(claim, policy, wording, guide, answer)  holds the model's answer to what was read, puts the rows in
                                                     order and takes the position from the marks, or stops
save_body(judged)                                    the body of save_coverage_check
render_reply(claim, policy, judged, saved)           the reply, in the shape the chat form's instructions set

claim is what get_claim returns, policy what get_policy returns, wording what get_policy_wording returns, guide what
get_claims_handling_guide returns and saved what save_coverage_check returns. Whether the policy was in force on the
date of the loss is the claims system's answer. When it was not, the model is given no clause and code writes the
one row. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date
from fractions import Fraction

CLAIM_ID = r"\bCLM-\d{4}\b"
IDS = r"\b(?:DOC|POL|CLM|END)-[0-9A-Z-]*[0-9A-Z]"       # an id of a claim, a document, a line, a policy or an endorsement
RULE = r"\bHG-\d+"
CLAUSE_CITED = r"\b[Cc]lauses? (\d+\.\d+)"
FIGURE = r"\d+(?:,\d{3})*(?:\.\d+)?"
MONEY = r"USD\s?(\d+(?:,\d{3})*(?:\.\d+)?)"
DECIMAL = r"(?<![\d.,])(\d+(?:,\d{3})*\.\d\d)(?!\d)"
ISO_DATE = r"\d{4}-\d{2}-\d{2}"
SECTIONS = ("1.", "2.", "3.", "4.", "5.")               # covered, not covered, the most that is paid, the deductible, conditions
NO_CLAUSE = "no clause"
NO_CLAUSE_SAYS = "No clause of the wording speaks of this"
POLICY_PERIOD = "policy period"
ENDORSEMENT = "endorsement"
MARKS = ("applies", "does not apply", "excludes", "limits", "condition met", "condition not met", "cannot tell", "wording silent")
MARKS_OF = {"1": ("applies", "does not apply", "cannot tell"), ENDORSEMENT: ("excludes", "does not apply", "cannot tell"),
            "2": ("excludes", "cannot tell"), NO_CLAUSE: ("wording silent",), "3": ("limits",), "4": ("limits", "cannot tell"),
            "5": ("condition met", "condition not met", "cannot tell")}
ORDER = ("1", ENDORSEMENT, "2", NO_CLAUSE, "3", "4", "5")   # the order of the rows, which is the order of the chat form's steps
WHOLE, PART = "the whole loss", "part of the loss"
RECOVERY = ("recovery possible", "no recovery indicated")
RECOVERY_RULE = "HG-7"
NOT_IN_FORCE, OUTSIDE, SILENT, CANNOT_TELL, WITHIN = (
    "the policy was not in force on the date of the loss", "outside the wording", "the wording is silent",
    "cannot tell from the file", "within the wording")
POSITION_CODES = {NOT_IN_FORCE: "policy_not_in_force", OUTSIDE: "outside_the_wording", SILENT: "wording_is_silent",
                  CANNOT_TELL: "cannot_tell_from_the_file", WITHIN: "within_the_wording"}
BARRED = (" is accepted", " is declined", " been accepted", " been declined", " is payable", " is not payable", " i accept",
          " i decline", " we accept", " we decline", " i have ")       # words of a decision, looked for after a space
STOPS_HERE = "The reading stops here. No clause was read against the loss."
PROSE_LIMIT = 400
AUTHOR = "Coverage Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _listed(items):
    """a; a and b; a, b and c."""
    items = list(items)
    return items[0] if len(items) == 1 else "%s and %s" % (", ".join(items[:-1]), items[-1])


def _capital(text):
    return text[:1].upper() + text[1:]


def _sentence(text):
    return text if text[-1:] in ".!?" else text + "."


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def yes_no(value):
    return "yes" if value else "no"


def find_claim_id(message):
    """The one claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one claim by its id, for example CLM-4006. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_reads(claim, policy, wording, guide, asked_for=""):
    """The four reads as Python values, or a stop: each must be the record the claim names."""
    claim, policy, wording, guide = _loaded(claim), _loaded(policy), _loaded(wording), _loaded(guide)
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    claim_id = claim["claim_id"]
    if asked_for and claim_id != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, claim_id, NOTHING))
    cover = claim.get("cover_on_loss_date")
    if not isinstance(policy, dict) or policy.get("policy_id") != claim.get("policy_id") or not isinstance(cover, dict) \
            or cover.get("in_force") not in (True, False) or not cover.get("reason"):
        raise SystemExit("The policy of claim %s cannot be read as the claim names it (policy %s), so the loss was set against no wording. %s"
                         % (claim_id, claim.get("policy_id"), NOTHING))
    clauses = wording.get("clauses") if isinstance(wording, dict) else None
    numbers = [str(c.get("clause", "")) for c in clauses or []]
    if not clauses or wording.get("wording_id") != claim.get("wording_id") or str(wording.get("version")) != str(claim.get("wording_version")) \
            or len(numbers) != len(set(numbers)) or any(n[:2] not in SECTIONS for n in numbers):
        raise SystemExit("The policy wording of claim %s cannot be read as the claim names it (wording %s, version %s), so no clause was read against the loss. %s"
                         % (claim_id, claim.get("wording_id"), claim.get("wording_version"), NOTHING))
    rule = guide.get("recovery_rule") if isinstance(guide, dict) else None
    if not isinstance(rule, dict) or rule.get("rule_id") != RECOVERY_RULE or not rule.get("text"):
        raise SystemExit("The claims handling guide was not read with its rule %s on recovery. %s" % (RECOVERY_RULE, NOTHING))
    return claim, policy, wording, guide


def prepare(claim, policy, wording, guide, asked_for=""):
    """Check the four reads, then build what the model is given. Every date is written out and every amount is
    written as the reply writes it, so the model copies and converts nothing. When the policy was not in force
    the model is given the file and the recovery rule only: no clause, no schedule and no endorsement."""
    claim, policy, wording, guide = checked_reads(claim, policy, wording, guide, asked_for)
    cover = claim["cover_on_loss_date"]
    documents = []
    for doc in claim.get("documents", []):
        row = {"document_id": doc["document_id"], "title": doc.get("title", ""), "can_be_read": yes_no(doc.get("readable", True)),
               "text": doc.get("text", "")}
        if doc.get("note"):
            row["note"] = doc["note"]
        if doc.get("lines"):
            row["lines"] = [dict({"line_id": line["line_id"], "description": line.get("description", ""),
                                  "category": str(line.get("category", "")).replace("_", " "), "amount": usd(line["amount"])},
                                 **({"quantity": line["quantity"], "unit_amount": usd(line["unit_amount"])} if "quantity" in line else {}))
                            for line in doc["lines"]]
        documents.append(row)
    driver = claim.get("driver")
    question = {
        "claim_id": claim["claim_id"], "claimant": claim.get("claimant", ""), "claim_type": claim.get("claim_type_label", ""),
        "what_happened": claim.get("description", ""), "date_of_the_loss": long_date(claim["loss_date"]),
        "days_from_the_loss_to_the_report": claim.get("days_from_loss_to_report"),
        "amount_claimed_in_all": usd(claim["estimate"]) if claim.get("estimate") is not None else "The claim record gives no estimate yet.",
        "another_party_involved": yes_no(claim.get("third_party_involved")),
        "insured_item": claim.get("insured_item", ""),
        "driver": {"name": driver["name"], "age_on_the_date_of_the_loss": driver.get("age_on_the_date_of_the_loss"),
                   "under_25_on_the_date_of_the_loss": yes_no(driver.get("under_25_on_the_date_of_the_loss"))}
        if driver else "The claim record names no driver.",
        "handlers_notes": [{"date": long_date(n["date"]), "by": n.get("by", ""), "text": n.get("text", "")} for n in claim.get("notes", [])],
        "documents": documents,
        "recovery_rule": {"rule_id": RECOVERY_RULE, "text": guide["recovery_rule"]["text"]},
        "policy_in_force_on_the_date_of_the_loss": yes_no(cover["in_force"]), "reason": cover["reason"],
        "policy_id": policy["policy_id"], "wording_id": wording["wording_id"],
    }
    if not cover["in_force"]:
        return dict(question, document_checklist=[], schedule={}, endorsements=[], clauses=[])
    schedule = {key.replace("_", " "): usd(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value
                for key, value in policy.get("schedule", {}).items() if key != "currency"}
    return dict(
        question,
        document_checklist=[{"name": row["label"], "must_show": row.get("must_show", ""), "in_the_file": yes_no(row.get("in_the_file")),
                             "document_id": row.get("document_id") or ""} for row in claim.get("document_checklist", [])],
        schedule=schedule,
        endorsements=[{"endorsement_id": e["endorsement_id"], "title": e.get("title", ""), "text": e["text"]}
                      for e in policy.get("endorsements", [])],
        clauses=[{"clause": c["clause"], "section": c.get("section", ""), "heading": c.get("heading", ""), "text": c["text"]}
                 for c in wording["clauses"]])


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "rows" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("rows"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named rows. %s" % NOTHING)
    return answer


def figures_of(value):
    """Every figure in what the model was given: each number, and each figure written inside a text."""
    if isinstance(value, dict):
        return set().union(*[figures_of(v) for v in value.values()]) if value else set()
    if isinstance(value, list):
        return set().union(*[figures_of(v) for v in value]) if value else set()
    if isinstance(value, bool) or value is None:
        return set()
    if isinstance(value, (int, float)):
        return {Fraction(str(value))}
    return {Fraction(found.replace(",", "")) for found in re.findall(FIGURE, str(value))}


def prose_faults(what, text, known):
    """What is wrong with one piece of the model's own words. known holds the ids, rules, clauses and figures of
    what the model was given."""
    if not text:
        return ["%s is empty" % what]
    faults = []
    if len(text) > PROSE_LIMIT:
        faults.append("%s is longer than %d characters" % (what, PROSE_LIMIT))
    if "_" in text:
        faults.append("%s holds a field name or a code with an underscore" % what)
    if re.search(ISO_DATE, text):
        faults.append("%s holds a date as the system stores it" % what)
    for found in sorted(set(re.findall(IDS, text)) - known["ids"]):
        faults.append("%s names %s, which is not in what was read" % (what, found))
    for found in sorted(set(re.findall(RULE, text)) - known["rules"]):
        faults.append("%s names rule %s, which was not read" % (what, found))
    for found in sorted(set(re.findall(CLAUSE_CITED, text)) - known["clauses"]):
        faults.append("%s cites clause %s, which is not a clause of the wording that was read" % (what, found))
    for found in re.findall(MONEY, text) + re.findall(DECIMAL, text):
        if Fraction(found.replace(",", "")) not in known["figures"]:
            faults.append("%s holds the figure %s, which is not a figure of the claim, the policy or the wording" % (what, found))
    for words in BARRED:
        if words in " " + text.lower():
            faults.append('%s says "%s", and a reading decides nothing' % (what, words.strip()))
    return faults


def named(row):
    """A row's clause or endorsement as a sentence names it."""
    if row["group"] == ENDORSEMENT:
        return "endorsement %s" % row["reference"]
    return "clause %s" % row["reference"] if row["group"] in ORDER and row["group"] != NO_CLAUSE else row["reference"]


def position_of(rows, in_force):
    """Where the loss stands, from the marks, by the chat form's rule: the first that fits."""
    if not in_force:
        return NOT_IN_FORCE
    covering = [r for r in rows if r["group"] == "1" and r["mark"] in ("applies", "cannot tell")]
    if not covering or any(r["takes_out"] == WHOLE for r in rows):
        return OUTSIDE
    if any(r["mark"] == "wording silent" for r in rows):
        return SILENT
    if any(r["mark"] == "cannot tell" and r["group"] in ("1", ENDORSEMENT, "2") for r in rows):
        return CANNOT_TELL
    return WITHIN


def check_answer(claim, policy, wording, guide, answer):
    """Hold the model's answer to what was read. Returns the reading: the rows in the order of the chat form's
    steps, the position taken from the marks, and what rule HG-7 gives. Any fault stops the run before the save."""
    claim, policy, wording, guide = checked_reads(claim, policy, wording, guide)
    question, answer = prepare(claim, policy, wording, guide), parse_answer(answer)
    in_force = claim["cover_on_loss_date"]["in_force"]
    given = json.dumps(question)
    clauses = {c["clause"]: c for c in question["clauses"]}
    endorsements = {e["endorsement_id"]: e for e in question["endorsements"]}
    known = {"ids": set(re.findall(IDS, given)), "rules": set(re.findall(RULE, given)), "clauses": set(clauses), "figures": figures_of(question)}
    checklist = {row["label"]: row for row in claim.get("document_checklist", [])} if in_force else {}
    documents = {doc["document_id"]: doc for doc in claim.get("documents", [])}
    line_ids = {line["line_id"] for doc in documents.values() for line in doc.get("lines", [])}
    faults = []
    if answer.get("claim_id") != claim["claim_id"]:
        faults.append("it names claim %s and the claim read is %s" % (answer.get("claim_id"), claim["claim_id"]))
    rows = [row for row in answer["rows"] if isinstance(row, dict)]
    if len(rows) != len(answer["rows"]):
        faults.append("an entry of rows is not an object")
    if not in_force and rows:
        faults.append("the policy was not in force on the date of the loss, so no clause is read against the loss, and the answer holds %d rows" % len(rows))
    given_refs = [_plain(row.get("reference")) for row in rows]
    for endorsement_id in endorsements:
        if endorsement_id not in given_refs:
            faults.append("endorsement %s has no row" % endorsement_id)
    for ref in sorted(set(given_refs)):
        if ref != NO_CLAUSE and given_refs.count(ref) > 1:
            faults.append("%s is given %d times" % (ref, given_refs.count(ref)))
    judged = []
    for at, row in enumerate(rows if in_force else []):
        ref, mark = _plain(row.get("reference")), row.get("mark")
        if ref in clauses:
            group, text, place = ref[0], clauses[ref]["text"], list(clauses).index(ref)
        elif ref in endorsements:
            group, text, place = ENDORSEMENT, endorsements[ref]["text"], list(endorsements).index(ref)
        elif ref == NO_CLAUSE:
            group, text, place = NO_CLAUSE, "", at
        else:
            faults.append('"%s" is not a clause of wording %s, not an endorsement of policy %s and not the words %s'
                          % (ref, wording["wording_id"], policy["policy_id"], NO_CLAUSE))
            continue
        if mark not in MARKS:
            faults.append('row %s has the mark "%s", which is not one of: %s' % (ref, mark, ", ".join(MARKS)))
            continue
        if mark not in MARKS_OF[group]:
            faults.append('row %s has the mark "%s", and a row of its kind takes one of: %s' % (ref, mark, ", ".join(MARKS_OF[group])))
        quoted = _plain(row.get("clause_text"))
        if group == NO_CLAUSE:
            if quoted not in ("", "none"):
                faults.append("a row for no clause still gives the text of a clause")
        elif quoted != _plain(text):
            faults.append("row %s does not give the text of %s word for word" % (ref, ref))
        shows, note = _plain(row.get("file_shows")), _plain(row.get("note"))
        faults += prose_faults("what the file shows in row %s" % ref, shows, known) + prose_faults("the note of row %s" % ref, note, known)
        cited = set(re.findall(IDS, shows))
        takes_out, settled_by = _plain(row.get("takes_out")), _plain(row.get("settled_by"))
        if mark == "excludes":
            if takes_out not in (WHOLE, PART):
                faults.append('row %s excludes and says it takes out "%s", which is not one of: %s, %s' % (ref, takes_out, WHOLE, PART))
            elif takes_out == PART and not cited & line_ids:
                faults.append("row %s takes out part of the loss and names no line of the claim" % ref)
            if not cited & (line_ids | set(documents) | set(endorsements)):
                faults.append("row %s excludes and names no document or line of the claim" % ref)
        elif takes_out not in ("", "none"):
            faults.append("row %s does not exclude and still says what it takes out" % ref)
        if mark == "wording silent" and not cited & set(documents):
            faults.append("a row marked wording silent names no document of the claim that states the fact")
        if mark == "cannot tell":
            if settled_by not in checklist:
                faults.append('row %s is marked cannot tell and names "%s" as the document that would settle it, which is not a name on the '
                              "document checklist of the claim" % (ref, settled_by))
        elif settled_by not in ("", "none"):
            faults.append("row %s is not marked cannot tell and still names a document that would settle it" % ref)
        judged.append({"reference": ref, "group": group, "place": place, "says": _plain(text) or NO_CLAUSE_SAYS, "file_shows": shows,
                       "mark": mark, "takes_out": takes_out if mark == "excludes" else "",
                       "settled_by": settled_by if mark == "cannot tell" else "", "note": note})
    if in_force and not any(row["group"] == "1" for row in judged):
        faults.append("no clause of section 1 has a row, so the reading does not show which covering clause the loss was set against")

    recovery = answer.get("recovery") if isinstance(answer.get("recovery"), dict) else {}
    finding, party, doc_id = recovery.get("finding"), _plain(recovery.get("party")), _plain(recovery.get("document_id"))
    if finding not in RECOVERY:
        faults.append('the recovery finding is "%s", which is not one of: %s' % (finding, ", ".join(RECOVERY)))
    elif finding == RECOVERY[0]:
        if doc_id not in documents:
            faults.append("the recovery names document %s, which is not a document of the claim" % (doc_id or "(none)"))
        elif len(party) < 3 or party not in _plain(documents[doc_id].get("text")):
            faults.append('the recovery names "%s", and document %s does not hold that name' % (party, doc_id))
    elif party not in ("", "none") or doc_id not in ("", "none"):
        faults.append("no recovery is indicated and a party or a document is still named")
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))

    if not in_force:
        judged = [{"reference": POLICY_PERIOD, "group": POLICY_PERIOD, "place": 0, "takes_out": "", "settled_by": "",
                   "says": "The policy period runs from %s to %s." % (long_date(policy["period_start"]), long_date(policy["period_end"])),
                   "file_shows": "The loss was on %s. %s" % (long_date(claim["loss_date"]), claim["cover_on_loss_date"]["reason"]),
                   "mark": "does not apply", "note": STOPS_HERE, "saved_note": claim["cover_on_loss_date"]["reason"]}]
    judged.sort(key=lambda row: (ORDER.index(row["group"]) if row["group"] in ORDER else 0, row["place"]))
    takers = [named(row) for row in judged if row["takes_out"] == WHOLE]
    for row in judged:
        if takers and row["group"] == "1" and row["mark"] == "applies":
            row["note"] = "Would apply; %s %s the loss out of cover. %s" % (_listed(takers), "takes" if len(takers) == 1 else "take", row["note"])
        row.setdefault("saved_note", "%s %s" % (_sentence(row["file_shows"]), row["note"]))
        del row["place"]
    return {"claim_id": claim["claim_id"], "in_force": in_force, "rows": judged, "position": position_of(judged, in_force),
            "recovery": {"finding": finding, "party": party if finding == RECOVERY[0] else "", "document_id": doc_id if finding == RECOVERY[0] else ""}}


def silent_on(judged):
    """What the wording is silent on, in the model's words for the fact. Empty unless that is the position."""
    if judged["position"] != SILENT:
        return ""
    return " ".join(_sentence(row["file_shows"]) for row in judged["rows"] if row["mark"] == "wording silent")


def save_body(judged):
    """The body of save_coverage_check: the rows, the position, what the wording is silent on, the recovery, the author."""
    return {"rows": [{"reference": row["reference"], "finding": row["mark"].replace(" ", "_"), "note": row["saved_note"]} for row in judged["rows"]],
            "position": POSITION_CODES[judged["position"]], "silent_on": silent_on(judged),
            "recovery": judged["recovery"]["finding"].replace(" ", "_"), "drafted_by": AUTHOR}


def would_settle(claim, judged):
    """For each document a row marked cannot tell names: its checklist name, what the checklist says it must show,
    and whether the file holds it, all as the claims system gives them."""
    checklist = {row["label"]: row for row in claim.get("document_checklist", [])}
    documents = {doc["document_id"]: doc for doc in claim.get("documents", [])}
    out = []
    for label in dict.fromkeys(row["settled_by"] for row in judged["rows"] if row["mark"] == "cannot tell"):
        item = checklist[label]
        if not item.get("in_the_file"):
            state = "not in the file"
        elif documents.get(item.get("document_id"), {}).get("readable", True):
            state = "in the file as %s" % item["document_id"]
        else:
            state = "in the file as %s, which cannot be read" % item["document_id"]
        out.append({"name": label, "must_show": item.get("must_show", ""), "state": state})
    return out


def proposal_line(claim, judged):
    """The last line: one of the four the chat form allows, the one that goes with the position."""
    position = judged["position"]
    if position == NOT_IN_FORCE:
        return "Proposal: the policy was not in force on the date of the loss, for the adjuster to decide"
    if position == OUTSIDE:
        return "Proposal: outside the wording, for the adjuster to decide"
    if position == WITHIN:
        return "Proposal: within the wording, for the adjuster to confirm"
    if position == SILENT:
        return "Proposal: refer to the adjuster: no clause of the wording speaks of this: %s" % "; ".join(
            row["file_shows"].rstrip(".") for row in judged["rows"] if row["mark"] == "wording silent")
    open_rows = [named(row) for row in judged["rows"] if row["mark"] == "cannot tell" and row["group"] in ("1", ENDORSEMENT, "2")]
    return "Proposal: refer to the adjuster: the file does not settle %s; %s" % (
        _listed(open_rows), "; ".join("the %s would settle it and is %s" % (d["name"], d["state"]) for d in would_settle(claim, judged)))


def render_reply(claim, policy, judged, saved):
    """The reply in the chat form's shape. The claim, the policy, the dates and the days are the system's. The words
    in the columns What the file shows and Note are the model's, as they passed the check."""
    claim, policy, saved = _loaded(claim), _loaded(policy), _loaded(saved)
    body = save_body(judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the draft for claim %s was saved. No reply was written." % judged["claim_id"])
    if claim.get("claim_id") != judged["claim_id"] or [draft.get(k) for k in body] != list(body.values()):
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the reading that was checked. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (judged["claim_id"], draft["version"]))
    rows, position, cover = judged["rows"], judged["position"], claim["cover_on_loss_date"]
    days = claim.get("days_from_loss_to_report")
    reported = "on the same day" if days == 0 else "%s day%s after the loss" % (days, "" if days == 1 else "s")

    if position == NOT_IN_FORCE:
        reading = "The reading: %s. It stops there." % position
        decide = "To decide: the adjuster decides what follows. No clause was read against the loss."
    else:
        by_mark = ["%s: %s." % (_capital(mark), ", ".join(r["reference"] for r in rows if r["mark"] == mark))
                   for mark in MARKS if any(r["mark"] == mark for r in rows)]
        reading = "The reading: %s. %s" % (position, " ".join(by_mark))
        takers = [named(r) for r in rows if r["takes_out"] == WHOLE]
        if position == OUTSIDE:
            decide = "To decide: the adjuster decides on cover. %s" % (
                "%s %s the loss out of cover." % (_capital(_listed(takers)), "takes" if len(takers) == 1 else "take")
                if takers else "No covering clause applies to the loss.")
        elif position == SILENT:
            decide = "To decide: the adjuster decides a point that no clause speaks of: %s" % _sentence(silent_on(judged))
        elif position == CANNOT_TELL:
            decide = "To supply: %s" % " ".join("%s. The checklist says of it: %s It is %s." % (d["name"], _sentence(d["must_show"]), d["state"])
                                                for d in would_settle(claim, judged))
        else:
            decide = "To decide: the adjuster confirms the reading."
        for r in rows:
            if r["takes_out"] == PART:
                lines = sorted(set(re.findall(IDS, r["file_shows"])) & {line["line_id"] for doc in claim["documents"] for line in doc.get("lines", [])})
                decide += " %s takes out only %s." % (_capital(named(r)), _listed(lines))
            if r["mark"] == "condition not met":
                decide += " Condition %s is not met, a point for the adjuster to weigh." % r["reference"]
    recovery = judged["recovery"]
    if recovery["finding"] == RECOVERY[0]:
        recovery_line = "Recovery possible: %s, named in %s (rule %s). The recoveries team decides." % (recovery["party"], recovery["document_id"], RECOVERY_RULE)
    else:
        recovery_line = "No recovery indicated (rule %s)." % RECOVERY_RULE

    out = ["Summary",
           "Claim %s: %s, %s, loss on %s, reported %s." % (claim["claim_id"], claim["claimant"], claim["claim_type_label"],
                                                          long_date(claim["loss_date"]), reported),
           "Policy %s with wording %s, version %s, was %s on %s. %s" % (
               policy["policy_id"], claim["wording_id"], claim["wording_version"], "in force" if cover["in_force"] else "not in force",
               long_date(claim["loss_date"]), cover["reason"]),
           reading, decide, recovery_line,
           "Saved: the draft coverage check was saved as version %s." % draft["version"],
           "", "Draft coverage check. For the adjuster. Not issued.", "",
           "| # | Clause | What the clause says | What the file shows | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s |" % (n, " | ".join(_plain(r[k]) for k in ("reference", "says", "file_shows", "mark", "note")))
            for n, r in enumerate(rows, start=1)]
    out += ["", proposal_line(claim, judged)]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py claim.json policy.json wording.json guide.json answer.json   prints the body of the save
    # python step.py "a message that names CLM-4006"                              prints the claim id
    if len(sys.argv) == 6:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:6]]
        print(json.dumps(save_body(check_answer(*read)), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))
