"""Claim Summary, the code steps of the workflow form. Plain Python, standard library only.

Most of a claim summary is what the claims system already holds, and code writes it. The model's judgement is what
only a reader can give: whether a document names another policyholder, vehicle, home or date than the record,
whether two records disagree about the loss, whether anyone was injured, which signs of a vulnerable customer the
file shows, and whether the file names a party to recover from. Each of these is given as a choice from a closed
list with the words of the record that carry it, quoted. The code here does the rest:

find_claim_id(message)                      the one claim id in the message
prepare(claim, policy, guide, asked_for)    checks the three reads and builds the question the model answers
check_answer(claim, policy, guide, answer)  holds the model's answer to what was read, or stops
save_body(claim, policy, judged)            the body of save_claim_summary
render_reply(claim, policy, judged, saved)  the reply, in the shape the chat form's instructions set

claim is what get_claim returns, policy what get_policy returns, guide what get_claims_handling_guide returns and
saved what save_claim_summary returns. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bCLM-\d{4}\b"
POINT = r"[A-Za-z][A-Za-z' -]{2,79}"                    # what two records disagree on: a few plain words, no figure and no id
SIGNS_START = "Signs of a vulnerable customer:"
SIGNS_RULE, RECOVERY_RULE = "HG-1", "HG-7"
RECORD = "claim record"
AGREES, ANOTHER, NAMES_NONE, UNREADABLE = "agrees with the record", "names another", "names none of them", "cannot be read"
DOCUMENT_MARKS = (AGREES, ANOTHER, NAMES_NONE, UNREADABLE)
SHOWN, NOT_SHOWN = "the file shows it", "the file does not show it"
INJURED, NOBODY, NOT_SAID = "a person was injured", "nobody was injured", "the file does not say"
ROWS_OF_A_POINT = ("the loss", "people")
RECOVERY = ("recovery possible", "no recovery indicated")
MARKS = ("records disagree", "open", "not provided", "stated")
QUOTE_LIMIT = 200
AUTHOR = "Claim Summary (workflow form)"
NOTHING = "Nothing was checked or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _lower(text):
    return text[:1].lower() + text[1:]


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
        raise SystemExit("The message must name one claim by its id, for example CLM-4007. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def signs_of(guide):
    """The signs of a vulnerable customer, each in the words of rule HG-1 of the handling guide."""
    rules = (guide.get("sorting_rules") or {}).get("rules") or [] if isinstance(guide, dict) else []
    text = next((str(rule.get("applies_when", "")) for rule in rules if isinstance(rule, dict) and rule.get("rule_id") == SIGNS_RULE), "")
    if SIGNS_START not in text:
        return []
    return [sign.strip().rstrip(".") for sign in text.split(SIGNS_START, 1)[1].split(";") if sign.strip()]


def checked_reads(claim, policy, guide, asked_for=""):
    """The three reads as Python values, or a stop: the policy must be the claim's and the guide must hold both rules."""
    claim, policy, guide = _loaded(claim), _loaded(policy), _loaded(guide)
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    claim_id = claim["claim_id"]
    if asked_for and claim_id != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, claim_id, NOTHING))
    cover = claim.get("cover_on_loss_date")
    if not isinstance(policy, dict) or policy.get("policy_id") != claim.get("policy_id") or not isinstance(cover, dict) \
            or cover.get("in_force") not in (True, False) or not cover.get("reason"):
        raise SystemExit("The policy of claim %s cannot be read as the claim names it (policy %s), so no summary was written. %s"
                         % (claim_id, claim.get("policy_id"), NOTHING))
    ids = [doc.get("document_id") for doc in claim.get("documents", [])]
    if len(ids) != len(set(ids)) or not isinstance(claim.get("document_checklist"), list):
        raise SystemExit("The file of claim %s cannot be read as one list of documents with its checklist. %s" % (claim_id, NOTHING))
    rule = guide.get("recovery_rule") if isinstance(guide, dict) else None
    if not signs_of(guide) or not isinstance(rule, dict) or rule.get("rule_id") != RECOVERY_RULE or not rule.get("text"):
        raise SystemExit("The claims handling guide was not read with the signs of a vulnerable customer in rule %s and with rule %s on recovery. %s"
                         % (SIGNS_RULE, RECOVERY_RULE, NOTHING))
    return claim, policy, guide


def note_labels(claim):
    """A handler's note has no id. Each is named by its date and who wrote it, and by its place when two share both."""
    labels = []
    for n, note in enumerate(claim.get("notes", []), start=1):
        label = "the note of %s by %s" % (long_date(note["date"]), note.get("by", "a handler"))
        labels.append("%s, note %d" % (label, n) if any(x.startswith(label) for x in labels) else label)
    return labels


def record_values(claim, policy):
    """What the claim record and the policy give for the four things a document may name."""
    values = {"the policyholder": claim.get("claimant"), "the date of the loss": long_date(claim["loss_date"]),
              "the registration of the insured vehicle": claim.get("insured_vehicle_registration"),
              "the address of the insured home": (policy.get("schedule") or {}).get("insured_home")}
    return {what: value for what, value in values.items() if value}


def sources_of(claim):
    """Every record a statement may rest on, by the name the reply gives it, with its text. A document that
    cannot be read has no text, so nothing can be quoted from it."""
    texts = {doc["document_id"]: _plain(doc.get("text")) if doc.get("readable", True) else "" for doc in claim.get("documents", [])}
    texts[RECORD] = _plain(claim.get("description"))
    texts.update(zip(note_labels(claim), (_plain(note.get("text")) for note in claim.get("notes", []))))
    return texts


def prepare(claim, policy, guide, asked_for=""):
    """Check the three reads, then build what the model is given: the records to read, each under the name it must
    be cited by, what the record gives for the policyholder, the vehicle or home and the date, and the two rules.
    It is not given the checklist, the amounts or the cover: code writes those rows from the system's fields."""
    claim, policy, guide = checked_reads(claim, policy, guide, asked_for)
    return {
        "claim_id": claim["claim_id"], "claim_type": claim.get("claim_type_label", ""),
        "the_record_gives": record_values(claim, policy),
        "claim_record": {"source": RECORD, "text": claim.get("description", "")},
        "handlers_notes": [{"source": label, "text": note.get("text", "")} for label, note in zip(note_labels(claim), claim.get("notes", []))],
        "documents": [{"document_id": doc["document_id"], "title": doc.get("title", ""), "can_be_read": yes_no(doc.get("readable", True)),
                       "text": doc.get("text", "") if doc.get("readable", True) else ""} for doc in claim.get("documents", [])],
        "signs_of_a_vulnerable_customer": {"rule_id": SIGNS_RULE, "signs": signs_of(guide)},
        "recovery_rule": {"rule_id": RECOVERY_RULE, "text": guide["recovery_rule"]["text"]},
    }


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "documents" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not all(isinstance(answer.get(k), list) for k in ("documents", "signs", "disagreements")):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the lists documents, signs and disagreements. %s" % NOTHING)
    return answer


def quote_fault(what, source, quote, texts):
    """None when the words are in the record they are said to come from, letter for letter. Otherwise the fault."""
    if source not in texts:
        return '%s gives "%s" as its source, which is not a record of the claim' % (what, source)
    if len(quote) < 3 or len(quote) > QUOTE_LIMIT:
        return "%s quotes fewer than 3 or more than %d characters" % (what, QUOTE_LIMIT)
    if quote not in texts[source]:
        return "%s quotes words that %s does not hold word for word" % (what, source)
    return None


def check_answer(claim, policy, guide, answer):
    """Hold the model's answer to what was read. Every document and every sign is judged once, every mark is one of
    its list, and every quoted word is in the record it is said to come from. Any fault stops the run before the save."""
    claim, policy, guide = checked_reads(claim, policy, guide)
    answer = parse_answer(answer)
    texts, record, signs = sources_of(claim), record_values(claim, policy), signs_of(guide)
    documents = {doc["document_id"]: doc for doc in claim.get("documents", [])}
    faults = []
    if answer.get("claim_id") != claim["claim_id"]:
        faults.append("it names claim %s and the claim read is %s" % (answer.get("claim_id"), claim["claim_id"]))
    for name in ("documents", "signs", "disagreements"):
        if not all(isinstance(row, dict) for row in answer[name]):
            faults.append("an entry of %s is not an object" % name)

    def once(given, wanted, what, not_one):
        for item in wanted:
            if given.count(item) == 0:
                faults.append("%s %s is missing" % (what, item))
            elif given.count(item) > 1:
                faults.append("%s %s is given %d times" % (what, item, given.count(item)))
        for item in sorted({str(x) for x in given if x not in wanted}):
            faults.append(not_one % item)

    rows = [row for row in answer["documents"] if isinstance(row, dict)]
    once([row.get("document_id") for row in rows], list(documents), "document", "%s is not a document of the claim")
    other = []
    for row in rows:
        doc_id, mark = row.get("document_id"), row.get("mark")
        if doc_id not in documents:
            continue
        what, says = _plain(row.get("what")), _plain(row.get("document_says"))
        if mark not in DOCUMENT_MARKS:
            faults.append('document %s has the mark "%s", which is not one of: %s' % (doc_id, mark, ", ".join(DOCUMENT_MARKS)))
        elif (mark == UNREADABLE) is documents[doc_id].get("readable", True):
            faults.append('document %s has the mark "%s", and the claims system says it %s be read' % (
                doc_id, mark, "can" if documents[doc_id].get("readable", True) else "cannot"))
        elif mark != ANOTHER:
            if what not in ("", "none") or says not in ("", "none"):
                faults.append("document %s is not marked as naming another and still gives what it names" % doc_id)
        elif what not in record:
            faults.append('document %s is said to name another "%s", which is not one of: %s' % (doc_id, what, ", ".join(record)))
        else:
            fault = quote_fault("document %s" % doc_id, doc_id, says, texts)
            if fault:
                faults.append(fault)
            elif says in record[what] or record[what] in says:
                faults.append("document %s is said to name another %s, and the words quoted are the record's own (%s)" % (doc_id, _lower(what)[4:], record[what]))
            else:
                other.append({"document_id": doc_id, "what": what, "document_says": says, "record_says": record[what]})

    rows = [row for row in answer["signs"] if isinstance(row, dict)]
    once([row.get("sign") for row in rows], signs, "the sign", '"%s" is not a sign that rule ' + SIGNS_RULE + " lists, in its own words")
    shown = []
    for row in rows:
        sign, mark, source, says = row.get("sign"), row.get("mark"), _plain(row.get("source")), _plain(row.get("says"))
        if sign not in signs:
            continue
        if mark not in (SHOWN, NOT_SHOWN):
            faults.append('the sign "%s" has the mark "%s", which is not one of: %s, %s' % (sign, mark, SHOWN, NOT_SHOWN))
        elif mark == NOT_SHOWN:
            if source not in ("", "none") or says not in ("", "none"):
                faults.append('the sign "%s" is not shown and still gives a source' % sign)
        else:
            fault = quote_fault('the sign "%s"' % sign, source, says, texts)
            if fault:
                faults.append(fault)
            shown.append({"sign": sign, "source": source, "says": says})

    disagreements = []
    for n, row in enumerate((r for r in answer["disagreements"] if isinstance(r, dict)), start=1):
        point, belongs_to = _plain(row.get("point")), row.get("belongs_to")
        first, second = _plain(row.get("first_source")), _plain(row.get("second_source"))
        first_says, second_says = _plain(row.get("first_says")), _plain(row.get("second_says"))
        if not re.fullmatch(POINT, point):
            faults.append("disagreement %d does not name its point in a few plain words with no figure" % n)
        if belongs_to not in ROWS_OF_A_POINT:
            faults.append('disagreement %d belongs to "%s", which is not one of: %s' % (n, belongs_to, ", ".join(ROWS_OF_A_POINT)))
        if first == second:
            faults.append("disagreement %d gives the same record twice (%s)" % (n, first))
        if first_says == second_says:
            faults.append("disagreement %d quotes the same words from both records" % n)
        for fault in (quote_fault("disagreement %d" % n, first, first_says, texts), quote_fault("disagreement %d" % n, second, second_says, texts)):
            if fault:
                faults.append(fault)
        disagreements.append({"point": point, "belongs_to": belongs_to, "first_source": first, "first_says": first_says,
                              "second_source": second, "second_says": second_says})

    injured = answer.get("injured") if isinstance(answer.get("injured"), dict) else {}
    finding, who = injured.get("finding"), _plain(injured.get("who"))
    source, says = _plain(injured.get("source")), _plain(injured.get("says"))
    if finding not in (INJURED, NOBODY, NOT_SAID):
        faults.append('the finding on injuries is "%s", which is not one of: %s' % (finding, ", ".join((INJURED, NOBODY, NOT_SAID))))
    elif finding == NOT_SAID:
        if any(x not in ("", "none") for x in (who, source, says)):
            faults.append("the file is said not to speak of injuries and a source is still given")
        who = source = says = ""
    else:
        fault = quote_fault("the finding on injuries", source, says, texts)
        if fault:
            faults.append(fault)
        elif who not in ("", "none") and (finding == NOBODY or who not in texts[source]):
            faults.append('the finding on injuries names "%s", and %s does not hold that name' % (who, source)
                          if finding == INJURED else "nobody was injured and a person is still named")

    recovery = answer.get("recovery") if isinstance(answer.get("recovery"), dict) else {}
    found, party, doc_id = recovery.get("finding"), _plain(recovery.get("party")), _plain(recovery.get("document_id"))
    if found not in RECOVERY:
        faults.append('the recovery finding is "%s", which is not one of: %s' % (found, ", ".join(RECOVERY)))
    elif found == RECOVERY[0]:
        if doc_id not in documents:
            faults.append("the recovery names document %s, which is not a document of the claim" % (doc_id or "(none)"))
        elif len(party) < 3 or party not in texts[doc_id]:
            faults.append('the recovery names "%s", and document %s does not hold that name' % (party, doc_id))
    elif party not in ("", "none") or doc_id not in ("", "none"):
        faults.append("no recovery is indicated and a party or a document is still named")
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"claim_id": claim["claim_id"], "names_another": other, "signs": shown, "disagreements": disagreements,
            "injured": {"finding": finding, "who": who if who != "none" else "", "source": source, "says": says},
            "recovery": {"finding": found, "party": party if found == RECOVERY[0] else "", "document_id": doc_id if found == RECOVERY[0] else ""}}


def documents_state(claim):
    """The documents row, from the claims system alone: each checklist document in the file or not, any that cannot
    be read, and any document in the file that is not on the checklist."""
    documents = {doc["document_id"]: doc for doc in claim.get("documents", [])}
    missing, unreadable, parts, on_checklist = [], [], [], set()
    for item in claim["document_checklist"]:
        if not item.get("in_the_file"):
            missing.append(item["label"])
            parts.append("%s: not in the file" % item["label"])
            continue
        on_checklist.add(item["document_id"])
        if documents.get(item["document_id"], {}).get("readable", True):
            parts.append("%s: in the file as %s" % (item["label"], item["document_id"]))
        else:
            unreadable.append((item["label"], item["document_id"]))
            parts.append("%s: in the file as %s, cannot be read" % (item["label"], item["document_id"]))
    extra = [doc_id for doc_id in documents if doc_id not in on_checklist]
    parts += ["%s (%s): extra, not on the checklist" % (doc_id, documents[doc_id].get("title", "")) for doc_id in extra]
    return {"parts": parts, "missing": missing, "unreadable": unreadable, "ids": sorted(on_checklist) + extra}


def open_points(claim, policy, judged):
    """What a person must supply or settle: a checklist document that is not in the file or cannot be read, a
    document that names another policyholder, vehicle, home or date, and each point two records disagree on."""
    state = documents_state(claim)
    points = ["the %s" % _lower(label) for label in state["missing"]] + ["%s that can be read" % _lower(label) for label, _ in state["unreadable"]]
    points += ["which is right on %s: %s or %s" % (d["what"], d["document_id"], policy["policy_id"]) for d in judged["names_another"]]
    points += ["which record is right on %s: %s or %s" % (g["point"], g["first_source"], g["second_source"]) for g in judged["disagreements"]]
    return points


def refer_reasons(judged):
    """Why a handler takes the claim first: a person injured, a sign of a vulnerable customer, then records that disagree about the loss."""
    reasons = []
    if judged["injured"]["finding"] == INJURED:
        reasons.append("a person was injured (%s)" % judged["injured"]["source"])
    reasons += ["the file shows a sign of a vulnerable customer under rule %s, %s (%s)" % (SIGNS_RULE, s["sign"], s["source"]) for s in judged["signs"]]
    reasons += ["two records disagree on %s (%s, %s)" % (g["point"], g["first_source"], g["second_source"]) for g in judged["disagreements"]]
    return reasons


def table_rows(claim, policy, judged):
    """The seven rows, in the chat form's order: point, what the file shows, source, mark, note."""
    cover, state, points = claim["cover_on_loss_date"], documents_state(claim), open_points(claim, policy, judged)
    days = claim.get("days_from_loss_to_report")
    after = "the same day" if days == 0 else "%s day%s after the loss" % (days, "" if days == 1 else "s")

    def both(g):
        return '%s says "%s"; %s says "%s"' % (g["first_source"], g["first_says"], g["second_source"], g["second_says"])

    def differing(row):
        return [g for g in judged["disagreements"] if g["belongs_to"] == row]

    def chosen(found):
        return "Two records disagree on %s. Both are shown and neither is chosen." % " and on ".join(g["point"] for g in found) if found else "-"

    loss = differing("the loss")
    rows = [("The loss", "; ".join([_sentence(_plain(claim.get("description")) or "Not provided") + " Loss on %s; reported %s, %s" % (
                 long_date(claim["loss_date"]), long_date(claim["reported_date"]), after)] + [both(g) for g in loss]),
             "; ".join([RECORD] + [x for g in loss for x in (g["first_source"], g["second_source"]) if x != RECORD]),
             "records disagree" if loss else "stated", chosen(loss))]
    rows.append(("The policy", "%s, holder %s, insures %s. %s on %s: %s" % (
        policy["policy_id"], policy.get("holder", "Not provided"), claim.get("insured_item") or "Not provided",
        "In force" if cover["in_force"] else "Not in force", long_date(claim["loss_date"]), cover["reason"]),
        "%s; %s" % (policy["policy_id"], RECORD), "stated", "-"))
    other = judged["names_another"]
    rows.append(("Documents", "; ".join(state["parts"] + ['%s says "%s"; %s gives %s as %s' % (
        d["document_id"], d["document_says"], policy["policy_id"], d["what"], d["record_says"]) for d in other]) or "Not provided",
        "; ".join(state["ids"] + [policy["policy_id"]] * bool(other)) or RECORD,
        "records disagree" if other else "open" if state["missing"] or state["unreadable"] else "stated" if state["parts"] else "not provided",
        "; ".join("%s names another %s than the record. Neither is chosen" % (d["document_id"], d["what"][4:]) for d in other) + "." if other else "-"))
    lines = [(doc["document_id"], line) for doc in claim.get("documents", []) for line in doc.get("lines", [])]
    estimate = claim.get("estimate")
    rows.append(("Amounts", "; ".join(["Estimate %s (%s)" % (usd(estimate), RECORD) if estimate is not None else "Estimate: Not provided"]
                                      + ["%s %s %s" % (line["line_id"], line.get("description", ""), usd(line["amount"])) for _, line in lines]),
                 "; ".join([RECORD] + list(dict.fromkeys(doc_id for doc_id, _ in lines))),
                 "stated" if estimate is not None or lines else "not provided", "-"))
    injured, signs, people = judged["injured"], judged["signs"], differing("people")
    if injured["finding"] == NOT_SAID:
        hurt = "Injuries: Not provided"
    else:
        hurt = '%s%s: %s says "%s"' % (_sentence(injured["finding"])[:-1].capitalize(), ", %s" % injured["who"] if injured["who"] else "",
                                      injured["source"], injured["says"])
    shown = ['%s (rule %s): %s says "%s"' % (s["sign"], SIGNS_RULE, s["source"], s["says"]) for s in signs] \
        or ["no sign of a vulnerable customer as rule %s lists them" % SIGNS_RULE]
    rows.append(("People", "; ".join([hurt] + shown + [both(g) for g in people]),
                 "; ".join(dict.fromkeys([x for x in [injured["source"]] + [s["source"] for s in signs]
                                          + [x for g in people for x in (g["first_source"], g["second_source"])] if x] + [SIGNS_RULE])),
                 "records disagree" if people else "not provided" if injured["finding"] == NOT_SAID and not signs else "stated",
                 chosen(people) if people else "For a handler first." if injured["finding"] == INJURED or signs else "-"))
    recovery = judged["recovery"]
    if recovery["finding"] == RECOVERY[0]:
        rows.append(("Recovery", "Recovery possible: %s, named in %s" % (recovery["party"], recovery["document_id"]),
                     "%s; %s" % (recovery["document_id"], RECOVERY_RULE), "stated", "The recoveries team decides."))
    else:
        rows.append(("Recovery", "No recovery indicated", RECOVERY_RULE, "stated", "-"))
    rows.append(("Open points", "; ".join(points) or "No open points", "; ".join(state["ids"]) if points else RECORD,
                 "open" if points else "stated", "-"))
    return rows


def summary_lines(claim, policy, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    cover, state, points = claim["cover_on_loss_date"], documents_state(claim), open_points(claim, policy, judged)
    injured, recovery = judged["injured"], judged["recovery"]
    estimate = claim.get("estimate")
    documents = []
    if state["missing"]:
        documents.append("Not in the file: %s." % ", ".join(state["missing"]))
    if state["unreadable"]:
        documents.append("Cannot be read: %s." % ", ".join("%s (%s)" % pair for pair in state["unreadable"]))
    documents += ["%s names another %s than the record." % (d["document_id"], d["what"][4:]) for d in judged["names_another"]]
    people = ["Injuries are not provided." if injured["finding"] == NOT_SAID else "%s (%s)." % (_sentence(injured["finding"])[:-1].capitalize(), injured["source"])]
    people += ["Sign of a vulnerable customer under rule %s: %s (%s)." % (SIGNS_RULE, s["sign"], s["source"]) for s in judged["signs"]]
    people += ["Records disagree on %s (%s, %s); neither is chosen." % (g["point"], g["first_source"], g["second_source"]) for g in judged["disagreements"]]
    people.append("Recovery possible: %s (%s)." % (recovery["party"], recovery["document_id"]) if recovery["finding"] == RECOVERY[0] else "No recovery indicated.")
    return ["Claim %s: %s, %s, loss on %s." % (claim["claim_id"], claim.get("claimant", ""), claim.get("claim_type_label", ""), long_date(claim["loss_date"])),
            "Policy %s was %s on the date of the loss. %s" % (policy["policy_id"], "in force" if cover["in_force"] else "not in force",
                                                             "The estimate is %s." % usd(estimate) if estimate is not None else "No estimate is on the claim record."),
            "Documents: %s" % (" ".join(documents) or "every checklist document is in the file and can be read."),
            " ".join(people),
            "To supply or settle: %s." % "; ".join(points) if points else "Nothing is open."]


def save_body(claim, policy, judged):
    """The body of save_claim_summary: the summary text, the open points, each disagreement with both records, the recovery."""
    claim, policy = _loaded(claim), _loaded(policy)
    both = [{"point": d["what"][4:], "first_source": d["document_id"], "first_says": d["document_says"], "second_source": policy["policy_id"],
             "second_says": d["record_says"]} for d in judged["names_another"]]
    both += [{k: g[k] for k in ("point", "first_source", "first_says", "second_source", "second_says")} for g in judged["disagreements"]]
    return {"summary_text": "\n".join(summary_lines(claim, policy, judged)), "open_points": open_points(claim, policy, judged),
            "disagreements": both, "recovery": judged["recovery"]["finding"].replace(" ", "_"), "drafted_by": AUTHOR}


def render_reply(claim, policy, judged, saved):
    """The reply in the chat form's shape. Every row is written here, from the system's fields and the checked answer."""
    claim, policy, saved = _loaded(claim), _loaded(policy), _loaded(saved)
    body = save_body(claim, policy, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the draft for claim %s was saved. No reply was written." % judged["claim_id"])
    if claim.get("claim_id") != judged["claim_id"] or [draft.get(k) for k in body] != list(body.values()):
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the summary that was checked. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (judged["claim_id"], draft["version"]))
    reasons, points = refer_reasons(judged), open_points(claim, policy, judged)
    if reasons:
        proposal = "Proposal: refer to a handler: %s" % "; ".join(reasons)
    elif points:
        proposal = "Proposal: open points first: %s" % "; ".join(points)
    else:
        proposal = "Proposal: ready for the adjuster"
    out = ["Summary"] + summary_lines(claim, policy, judged) + [
        "Saved: the draft summary was saved as version %s." % draft["version"],
        "", "Draft claim summary. For the adjuster. Not issued.", "",
        "| # | Point | What the file shows | Source | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s |" % (n, " | ".join(_plain(cell) for cell in row)) for n, row in enumerate(table_rows(claim, policy, judged), start=1)]
    return "\n".join(out + ["", proposal])


if __name__ == "__main__":
    # python step.py claim.json policy.json guide.json answer.json   prints the body of the save
    # python step.py "a message that names CLM-4007"                 prints the claim id
    if len(sys.argv) == 5:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:5]]
        print(json.dumps(save_body(read[0], read[1], check_answer(*read)), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))
