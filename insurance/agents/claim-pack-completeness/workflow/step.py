"""Claim Pack Completeness, the code steps of the workflow form. Plain Python, standard library only.

The checklist is the claims system's, and it already says which documents are not in the file and which cannot be
read. The model's judgement is the rest: whether each document that is in the file and can be read shows what the
checklist says it must, and whether two documents disagree on a fact. The code here does everything else:

find_claim_id(message)              the one claim id in the message
prepare(claim, asked_for)           checks what was read and builds the question the model answers
check_answer(claim, answer)         holds the model's answer to the file that was read, or stops
pack_rows(claim, judged)            one row for every line of the checklist, in its order, with the finding
save_body(claim, judged)            the body of save_pack_check
render_reply(claim, judged, saved)  the reply, in the shape the chat form's instructions set

claim is what get_claim returns and saved what save_pack_check returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bCLM-\d{4}\b"
AUTHOR = "Claim Pack Completeness (workflow form)"
NOTHING = "Nothing was checked or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
MARKS = ("shows it", "does not show it")   # the closed list the model chooses from, one for each document it is given
NOTE_LIMIT = 200
POINT_LIMIT = 80
QUOTE_LIMIT = 300
QUOTE_LEAST = 8
INSURED_VEHICLE = "registration of the insured vehicle"   # the checklist's words where a document must name the registration
WORDS = {"received": "received", "missing": "missing", "cannot_be_read": "cannot be read", "does_not_show_what_it_must": "does not show what it must"}


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _line(value):
    """One line of text: no line break and no run of spaces."""
    return " ".join(str(value if value is not None else "").split())


def _plain(value):
    """One line of text that can stand in a table cell: no vertical bar."""
    return _line(value).replace("|", "/")


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_claim_id(message):
    """The one claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one claim by its id, for example CLM-4002. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def readable(claim):
    """Every document of the file that can be read, by its id."""
    return {doc["document_id"]: doc for doc in claim.get("documents") or [] if doc.get("readable") and doc.get("text")}


def to_judge(claim):
    """The checklist rows the model must judge: the documents the checklist says are in the file and can be read."""
    return [row for row in claim.get("document_checklist") or [] if row.get("in_the_file") and row.get("readable")]


def extras(claim):
    """Documents in the file whose type is not on the checklist. They get no row and are named in the summary."""
    on_the_list = {row.get("doc_type") for row in claim.get("document_checklist") or []}
    return [doc for doc in claim.get("documents") or [] if doc.get("doc_type") not in on_the_list]


def prepare(claim, asked_for=""):
    """Check the read, then build what the model is given: each document to judge with what it must show, and the other texts."""
    claim = _loaded(claim)
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    claim_id = claim["claim_id"]
    if asked_for and claim_id != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, claim_id, NOTHING))
    checklist = claim.get("document_checklist") or []
    types = [row.get("doc_type") for row in checklist]
    if not checklist or len(types) != len(set(types)) or not all(types):
        raise SystemExit("The claims system gives no usable checklist of documents for claim %s, so the pack was not checked. %s" % (claim_id, NOTHING))
    docs, rows = readable(claim), to_judge(claim)
    lost = [str(row.get("document_id")) for row in rows if row.get("document_id") not in docs]
    if lost:
        raise SystemExit("The checklist of claim %s says %s can be read, and the file holds no text for it, so the pack was not checked. %s"
                         % (claim_id, ", ".join(lost), NOTHING))
    judged_ids = [row["document_id"] for row in rows]
    return {
        "claim_id": claim_id,
        "claim_type": claim.get("claim_type_label", ""),
        "date_of_the_loss": long_date(claim["loss_date"]),
        "what_the_policy_insures": claim.get("insured_item", ""),
        "documents_to_judge": [{"document_id": row["document_id"], "document": row.get("label", ""), "must_show": row.get("must_show", ""),
                                "text": docs[row["document_id"]]["text"]} for row in rows],
        "other_documents": [{"document_id": key, "document": _line(doc.get("title")), "text": doc["text"]}
                            for key, doc in docs.items() if key not in judged_ids],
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
    if not isinstance(answer, dict) or not isinstance(answer.get("documents"), list) or not isinstance(answer.get("disagreements"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named documents and a list named disagreements. %s" % NOTHING)
    return answer


def _quote_fault(what, document_id, quote, docs):
    """Why a quote cannot stand, or nothing. A quote must be in the text of the document it is given for, word for word."""
    if document_id not in docs:
        return "%s names %s, which is not a document of the file that can be read" % (what, document_id or "(none)")
    if not QUOTE_LEAST <= len(quote) <= QUOTE_LIMIT:
        return "%s gives a quote that is not between %d and %d characters long" % (what, QUOTE_LEAST, QUOTE_LIMIT)
    if quote not in _line(docs[document_id]["text"]):
        return "%s gives a quote that is not in %s word for word" % (what, document_id)
    return ""


def _words_fault(what, words, limit):
    """Why a sentence of the model's own cannot stand, or nothing. It is one line, not too long, and holds no amount."""
    if not words:
        return "%s is empty" % what
    if len(words) > limit:
        return "%s is longer than %d characters" % (what, limit)
    if re.search(r"\d[\d,]*\.\d\d|USD", words):
        return "%s holds an amount" % what
    return ""


def check_answer(claim, answer):
    """Hold the model's answer to the file that was read. Returns the judged documents in the checklist's order and
    the disagreements. Any fault stops the run before the save."""
    claim, answer = _loaded(claim), parse_answer(answer)
    docs, faults = readable(claim), []
    wanted = {row["document_id"]: row for row in to_judge(claim)}
    if answer.get("claim_id") != claim["claim_id"]:
        faults.append("it names claim %s and the claim read is %s" % (answer.get("claim_id"), claim["claim_id"]))
    rows = [row for row in answer["documents"] if isinstance(row, dict)]
    if len(rows) != len(answer["documents"]):
        faults.append("an entry of documents is not an object")
    given = [row.get("document_id") for row in rows]
    for document_id in wanted:
        if given.count(document_id) == 0:
            faults.append("document %s is missing" % document_id)
        elif given.count(document_id) > 1:
            faults.append("document %s is given %d times" % (document_id, given.count(document_id)))
    for document_id in sorted({str(x) for x in given if x not in wanted}):
        faults.append("%s is not a document that was to be judged" % document_id)
    judged = {}
    for row in rows:
        document_id, mark = row.get("document_id"), row.get("mark")
        if document_id not in wanted:
            continue
        what, quote, note = "document %s" % document_id, _line(row.get("quote")), _line(row.get("note"))
        if mark not in MARKS:
            faults.append('%s has the mark "%s", which is not one of: %s' % (what, mark, ", ".join(MARKS)))
            continue
        if quote or mark == "shows it":
            faults.append(_quote_fault(what, document_id, quote, docs))
        if mark == "shows it":
            registration = _line(claim.get("insured_vehicle_registration"))
            if INSURED_VEHICLE in str(wanted[document_id].get("must_show")) and registration and registration not in docs[document_id]["text"]:
                faults.append("%s is marked as showing the registration of the insured vehicle, and its text does not hold %s" % (what, registration))
            note = ""
        else:
            faults.append(_words_fault("the note on %s" % what, note, NOTE_LIMIT))
        judged[document_id] = {"document_id": document_id, "mark": mark, "quote": quote, "note": note}

    disagreements = []
    for n, row in enumerate(answer["disagreements"], start=1):
        what = "disagreement %d" % n
        if not isinstance(row, dict):
            faults.append("%s is not an object" % what)
            continue
        point, first, second = _line(row.get("point")), _line(row.get("first")), _line(row.get("second"))
        first_quote, second_quote = _line(row.get("first_quote")), _line(row.get("second_quote"))
        faults.append(_words_fault("the point of %s" % what, point, POINT_LIMIT))
        if first == second:
            faults.append("%s names one document twice" % what)
        faults.append(_quote_fault(what, first, first_quote, docs))
        faults.append(_quote_fault(what, second, second_quote, docs))
        disagreements.append({"point": point.rstrip("."), "first": first, "first_quote": first_quote, "second": second, "second_quote": second_quote})
    faults = [f for f in faults if f]
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"documents": [judged[document_id] for document_id in wanted], "disagreements": disagreements}


def pack_rows(claim, judged):
    """One row for every line of the checklist, in its order. Missing and cannot be read are the checklist's own;
    received and does not show what it must follow the checked marks."""
    claim = _loaded(claim)
    by_id = {j["document_id"]: j for j in judged["documents"]}
    documents = {doc["document_id"]: doc for doc in claim.get("documents") or []}
    rows = []
    for item in claim.get("document_checklist") or []:
        document_id = item.get("document_id") if item.get("in_the_file") else None
        row = {"doc_type": item["doc_type"], "label": _line(item.get("label")), "must_show": _line(item.get("must_show")), "document_id": document_id}
        if not document_id:
            row.update(finding="missing", in_the_file="not in the file", note="Not in the file.")
        elif not item.get("readable"):
            row.update(finding="cannot_be_read", in_the_file="%s: cannot be read" % document_id,
                       note=_line(documents.get(document_id, {}).get("note")) or "The claims system says the document cannot be read.")
        else:
            j = by_id[document_id]
            shown = '%s: "%s"' % (document_id, j["quote"]) if j["quote"] else "%s: what it must show is not there" % document_id
            if j["mark"] == "shows it":
                row.update(finding="received", in_the_file=shown, note="")
            else:
                insures = " The claim says the policy insures: %s." % _line(claim.get("insured_item")).rstrip(".") if "insured" in row["must_show"] else ""
                row.update(finding="does_not_show_what_it_must", in_the_file=shown, note=j["note"].rstrip(".") + "." + insures)
        about = ["disagrees with %s on %s." % (d["second"] if d["first"] == document_id else d["first"], d["point"])
                 for d in judged["disagreements"] if document_id and document_id in (d["first"], d["second"])]
        row["note"] = " ".join([row["note"]] + (["For the adjuster:"] + about if about else [])).strip()
        rows.append(row)
    return rows


def proposal(rows):
    """The proposal as the claims system takes it, and the last line of the reply."""
    ask = [row["label"] for row in rows if row["finding"] != "received"]
    if ask:
        return "ask_the_customer", "Proposal: ask the customer for: %s" % "; ".join(ask)
    return "pack_complete", "Proposal: the pack is complete"


def save_body(claim, judged):
    """The body of save_pack_check: one item for every document type on the checklist, in its order, and the proposal."""
    rows = pack_rows(claim, judged)
    items = [{"doc_type": row["doc_type"], "finding": row["finding"], "document_id": row["document_id"],
              "note": row["note"] or ("Shows: %s" % row["in_the_file"] if row["finding"] == "received" else "")} for row in rows]
    return {"items": items, "proposal": proposal(rows)[0], "drafted_by": AUTHOR}


def render_reply(claim, judged, saved):
    """The reply in the chat form's shape. It is written only when the saved draft holds the items that were checked."""
    claim, saved = _loaded(claim), _loaded(saved)
    body, rows = save_body(claim, judged), pack_rows(claim, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the draft pack check for claim %s was saved. No reply was written." % claim["claim_id"])
    if [draft.get(k) for k in body] != list(body.values()):
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the pack check that was checked. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (claim["claim_id"], draft["version"]))
    faults = []
    for finding, words in (("missing", "Missing"), ("cannot_be_read", "Cannot be read"), ("does_not_show_what_it_must", "Does not show what it must")):
        named = ["%s (%s)" % (row["label"], row["document_id"]) if row["document_id"] else row["label"] for row in rows if row["finding"] == finding]
        if named:
            faults.append("%s: %s." % (words, "; ".join(named)))
    out = ["Summary",
           "Claim %s: %s, %s, loss on %s." % (claim["claim_id"], _line(claim.get("claimant")), _line(claim.get("claim_type_label")), long_date(claim["loss_date"])),
           " ".join(faults) or "Every document on the checklist is in the file, can be read and shows what it must."]
    not_listed = ["%s, %s, is in the file and is not a checklist item." % (doc["document_id"], _line(doc.get("title"))) for doc in extras(claim)]
    if not_listed:
        out.append(" ".join(not_listed))
    if judged["disagreements"]:
        out.append("For the adjuster: " + " ".join(
            'two documents disagree on %s: %s says "%s" and %s says "%s". Neither is chosen.' % (d["point"], d["first"], d["first_quote"].rstrip("."), d["second"], d["second_quote"].rstrip("."))
            for d in judged["disagreements"]))
    out += ["To decide: the claims handler decides what is asked of the customer. Nobody was written to.",
            "Saved: the draft pack check was saved as version %s." % draft["version"],
            "", "Draft pack check. For the claims handler. Not issued.", "",
            "| # | Document | Must show | In the file | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in (n, row["label"], row["must_show"], row["in_the_file"], WORDS[row["finding"]], row["note"])) + " |"
            for n, row in enumerate(rows, start=1)]
    out += ["", proposal(rows)[1]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py claim.json answer.json            prints the body of the save
    # python step.py "a message that names CLM-4002"   prints the claim id
    if len(sys.argv) == 3:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        prepare(read[0])
        print(json.dumps(save_body(read[0], check_answer(*read)), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))
