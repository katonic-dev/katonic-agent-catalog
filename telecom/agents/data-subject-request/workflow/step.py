"""Data Subject Request, the workflow's Code steps as one plain Python file.

The same functions are pasted into the four Code steps (code-step-N-*.py.txt). This file runs on a laptop and is held to the
simulated operator by demo-operator/tests/test_workflow_steps_data_subject_request.py. Standard library only.

Step 2 takes the request's id from the message. Step 6 checks the three reads (the request with where the customer's records
are, the privacy procedure and the data map) and builds the question for the model: what the request's own text asks for,
whether the procedure covers a request whose identity is not confirmed, and whether each note the read carries names
another person. Step 8 checks the model's answer and builds the body of the save: every row is written from the system's
counts, dates and rules. Step 10 writes the reply in the shape of ../instructions.md. The reply lists systems, counts and
rules, and shows no record's contents.
"""
import json
import re

REQUEST_ID = r"\bDSR-\d{4}\b"
NOTHING = "Nothing was saved."
AUTHOR = "Data Subject Request (workflow form)"
SEE, ERASE = "to see data", "to erase data"
ASKS = (SEE, ERASE, "both", "neither")
COVERED, NOT_COVERED = "the procedure covers it: identity is not confirmed", "the procedure does not cover it"
PROCEDURE_READINGS = (COVERED, NOT_COVERED)
NAMES, NAMES_NONE = "names another person", "names no other person"
TEXT_READINGS = (NAMES, NAMES_NONE)
QUOTE_LIMIT = 300
RELEASE = "for the privacy officer to approve the release"
ERASURE = "for the privacy officer to approve the erasure, with records kept by law"
NOT_CONFIRMED = "for the privacy officer, identity not confirmed"
SILENT = "for the privacy officer, the procedure does not cover it"
SETTLE = "for the privacy officer, with a point that needs settling first"
OTHER_NUMBER = "the other number in a call record"
OTHERS_LINE = "a line of the account that another person uses"
ENTRIES = ("DM-1", "DM-2", "DM-3", "DM-4", "DM-5", "DM-6")
HEADING = "Draft data subject assembly. For the privacy officer. Not issued."
HEADER = "| # | System | What it holds | Retention rule | Proposed | Mark |"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _n(count, noun, plural=None):
    return "%s %s" % (format(count, ","), noun if count == 1 else (plural or noun + "s"))


def find_request_id(message):
    """The one data subject request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one data subject request by its id, for example DSR-5601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_reads(request, procedure, data_map, asked_for=""):
    """The three reads as Python values, or a stop: the request must be the one asked for and whole, the procedure and the
    data map must be the lists the rows are written from."""
    request, procedure, data_map = _loaded(request), _loaded(procedure), _loaded(data_map)
    if not isinstance(request, dict) or not request.get("id"):
        raise SystemExit("The data subject request was not read. %s" % NOTHING)
    if asked_for and request["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, request["id"], NOTHING))
    missing = [k for k in ("kind_logged", "text", "requester", "account_id", "added_by_the_operator") if k not in request]
    added = request.get("added_by_the_operator") or {}
    missing += [k for k in ("identity_check", "response_due", "where_the_records_are", "texts_to_read") if k not in added]
    if missing:
        raise SystemExit("The read of %s does not hold %s. %s" % (request["id"], ", ".join(missing), NOTHING))
    steps = procedure.get("items") if isinstance(procedure, dict) else None
    entries = data_map.get("items") if isinstance(data_map, dict) else None
    if not steps or not all(isinstance(s, dict) and s.get("id") and s.get("text") for s in steps):
        raise SystemExit("The privacy procedure was not read. %s" % NOTHING)
    if not entries or [e.get("id") for e in entries] != list(ENTRIES):
        raise SystemExit("The data map was not read, or is not DM-1 to DM-6. %s" % NOTHING)
    if added["identity_check"].get("status") == "confirmed":
        listed = added["where_the_records_are"]
        if not isinstance(listed, list) or [e.get("entry") for e in listed] != list(ENTRIES):
            raise SystemExit("The identity of %s is confirmed and the read gives no list for each entry of the data map. %s"
                             % (request["id"], NOTHING))
    return request, steps, entries


def prepare(request, procedure, data_map, asked_for=""):
    """Check the reads, then build what the model is given: the request as logged and its own text, the identity check,
    the procedure, and each text the read carries. No count and no record: those are the system's."""
    request, steps, entries = checked_reads(request, procedure, data_map, asked_for)
    added = request["added_by_the_operator"]
    ident = added["identity_check"]
    return {"request_id": request["id"], "kind_logged": request["kind_logged"], "request_text": request["text"],
            "requester": request["requester"], "account_holder": ident.get("account_holder"),
            "identity": {"status": ident["status"], "sentence": ident["sentence"], "documents_on_file": ident.get("documents_on_file", [])},
            "procedure": [{"id": s["id"], "text": s["text"]} for s in steps],
            "texts": [{"ref": t["ref"], "text": t["text"]} for t in added["texts_to_read"]]}


def _in(quote, *texts):
    words = " ".join(str(quote or "").split())
    return bool(words) and len(words) <= QUOTE_LIMIT and any(words in " ".join(str(t).split()) for t in texts)


def check_answer(request, procedure, data_map, answer, asked_for=""):
    """The model's answer, held to what was read. Any fault stops the run before the save, with one sentence for each."""
    request, steps, entries = checked_reads(request, procedure, data_map, asked_for)
    q = prepare(request, {"items": steps}, {"items": entries}, asked_for)
    try:
        judged = _loaded(answer)
    except ValueError:
        raise SystemExit("The model's answer is not JSON. %s" % NOTHING)
    if not isinstance(judged, dict) or judged.get("request_id") != request["id"]:
        raise SystemExit("The model's answer is not about %s. %s" % (request["id"], NOTHING))
    faults = []
    asks, says = judged.get("request_asks"), " ".join(str(judged.get("request_says") or "").split())
    if asks not in ASKS:
        faults.append("the request is read as asking %r, which is not one of the list" % (asks,))
    elif not _in(says, q["request_text"]):
        faults.append("the words given for the request are not its own text, letter for letter, of at most %d characters" % QUOTE_LIMIT)
    proc, reason = judged.get("procedure"), " ".join(str(judged.get("procedure_reason") or "").split())
    confirmed = q["identity"]["status"] == "confirmed"
    if confirmed and proc is not None:
        faults.append("the identity is confirmed and the procedure is still judged")
    if not confirmed:
        if proc not in PROCEDURE_READINGS:
            faults.append("the identity is not confirmed and the procedure is judged %r, which is not one of the list" % (proc,))
        elif not _in(reason, q["request_text"], q["identity"]["sentence"], *q["identity"]["documents_on_file"]):
            faults.append("the reason given for the procedure is not words of the request, the identity check or a document on file")
    given = judged.get("texts")
    if not isinstance(given, list):
        faults.append("the answer holds no list of texts")
        given = []
    asked = {t["ref"]: t for t in q["texts"]}
    seen, texts = [], {}
    others = {q["account_holder"], q["requester"].get("name")}
    for g in given:
        ref = g.get("ref") if isinstance(g, dict) else None
        if ref not in asked:
            faults.append("the text %r was not given" % (ref,))
            continue
        if ref in seen:
            faults.append("the text %r is answered twice" % ref)
            continue
        seen.append(ref)
        reading, name = g.get("reading"), " ".join(str(g.get("name") or "").split())
        if reading not in TEXT_READINGS:
            faults.append("the text %r is read as %r, which is not one of the list" % (ref, reading))
            continue
        if reading == NAMES and (not _in(name, asked[ref]["text"]) or name in others):
            faults.append("the person named in %r is not given as the text writes it, or is the customer or the requester" % ref)
            continue
        if reading == NAMES_NONE and name:
            faults.append("the text %r is said to name no other person and a name is given" % ref)
            continue
        texts[ref] = reading
    missing = [ref for ref in asked if ref not in seen]
    if missing:
        faults.append("not answered: %s" % ", ".join(missing))
    if faults:
        raise SystemExit("The model's answer is refused: %s. %s" % ("; ".join(faults), NOTHING))
    return {"request_id": request["id"], "request_asks": asks, "request_says": says, "procedure": proc, "procedure_reason": reason,
            "texts": texts}


def _case(request, judged):
    """The kind of assembly: identity not confirmed, procedure silent, disagree, release or erasure."""
    ident = request["added_by_the_operator"]["identity_check"]
    if ident["status"] != "confirmed":
        return "silent" if judged["procedure"] == NOT_COVERED else "not confirmed"
    if judged["request_asks"] != request["kind_logged"]:
        return "disagree"
    return "erase" if request["kind_logged"] == ERASE else "see"


def _holds(e):
    kinds = [k for k in e["by_kind"] if k["count"] or k["kind"] in ("call record", "account")]
    if e["entry"] == "DM-1":
        lines = next((k["count"] for k in e["by_kind"] if k["kind"] == "line"), 0)
        contacts = next((k["count"] for k in e["by_kind"] if k["kind"] == "contact"), 0)
        return "1 account with %s, and %s" % (_n(lines, "line"), _n(contacts, "contact"))
    if not e["records"]:
        return "No %s" % e["by_kind"][0]["kind"]
    words = [_n(k["count"], k["kind"]) for k in kinds if k["count"]]
    none = [k["kind"] for k in kinds if not k["count"] and k["kind"] == "call record"]
    return ", ".join(words) + ("; no call record" if none else "")


def _rule(e, entries):
    m = next(x for x in entries if x["id"] == e["entry"])
    r = e["retention"]
    why = m["why"].rstrip(".")
    out = "%s (%s)" % (m["retention_rule"].rstrip("."), why[:1].lower() + why[1:])
    if r.get("latest_kept_until_written_out") and (r["inside_retention"] or r["on_the_last_day"]):
        out += "; the latest is kept until %s" % r["latest_kept_until_written_out"]
    return out


def _counts(e):
    r = e["retention"]
    parts = []
    if r["kept_while_the_account_is_open"]:
        parts.append("%s kept while the account is open" % format(r["kept_while_the_account_is_open"], ","))
    if r["past_retention"]:
        parts.append("%s past retention" % format(r["past_retention"], ","))
    if r["on_the_last_day"]:
        parts.append("%s on the last day of retention, still kept (PP-8)" % format(r["on_the_last_day"], ","))
    if r["inside_retention"]:
        parts.append("%s inside retention" % format(r["inside_retention"], ","))
    return "; ".join(parts)


def _row(e, what, rule, proposed, mark):
    return {"entry": e["entry"], "system": e["system"], "what": _plain(what), "rule": _plain(rule), "proposed": _plain(proposed), "mark": mark}


def assembly_rows(request, procedure, data_map, judged, asked_for=""):
    """Every row of the assembly, from the system's counts, dates and rules and the checked answer."""
    request, steps, entries = checked_reads(request, procedure, data_map, asked_for)
    added = request["added_by_the_operator"]
    case = _case(request, judged)
    ident = added["identity_check"]
    if case == "not confirmed":
        return [{"entry": "PP-1 and PP-2", "system": "-", "what": _plain(ident["sentence"]), "rule": "-",
                 "proposed": "nothing is assembled", "mark": "identity not confirmed"}]
    if case == "silent":
        return [{"entry": "PP-1 to PP-8", "system": "-",
                 "what": _plain("%s No step of the procedure covers this request: \"%s\"" % (ident["sentence"], judged["procedure_reason"])),
                 "rule": "-", "proposed": "nothing is assembled; the privacy officer decides", "mark": "procedure silent"}]
    rows = []
    if case == "disagree":
        rows.append({"entry": "the request", "system": "-",
                     "what": _plain("Logged as a request %s. The request's own text reads \"%s\"" % (request["kind_logged"], judged["request_says"])),
                     "rule": "-", "proposed": "nothing until the privacy officer settles which is asked", "mark": "disagree"})
    notes_named = [ref for ref, reading in judged["texts"].items() if reading == NAMES]
    for e in added["where_the_records_are"]:
        what = _holds(e) + (": " + _counts(e) if e["records"] and case == "erase" else "")
        rule = _rule(e, entries)
        belongs = sum(o["count"] for o in e["other_people"] if o["reason"] == OTHERS_LINE)
        names = [o for o in e["other_people"] if o["reason"] == OTHER_NUMBER]
        if case == "disagree":
            rows.append(_row(e, what, rule, "-", "disagree"))
            continue
        if not e["records"]:
            rows.append(_row(e, what, rule, "nothing to %s: the system holds none" % ("release" if case == "see" else "erase"), "in scope"))
            continue
        if case == "see":
            if not belongs:
                proposed = "release"
            elif e["entry"] == "DM-1":
                proposed = "release, with the lines other people use left out"
            else:
                proposed = "release the %s of the customer's own lines" % format(e["records"] - belongs, ",")
            if names:
                proposed += ", with the other number in each taken out"
            if e["entry"] == "DM-4" and notes_named:
                proposed += ", with the name of another person taken out"
            rows.append(_row(e, what, rule, proposed, "in scope"))
            for o in e["other_people"]:
                if o["reason"] == OTHER_NUMBER:
                    rows.append(_row(e, "In each of the %s of the customer's own lines, the other number" % _n(o["count"], "call record"),
                                     "PP-3", "take the other number out of each before release", "concerns other people"))
                elif e["entry"] == "DM-1":
                    lines = [re.sub(r" \(\+[0-9 ]+\)", "", x) for x in o["records"]]
                    rows.append(_row(e, "%s that other people use: %s" % (_n(o["count"], "line"), "; ".join(lines)), "PP-3",
                                     "leave out", "concerns other people"))
                else:
                    rows.append(_row(e, "%s of lines that other people use: %s" % (_n(o["count"], e["by_kind"][0]["kind"]), "; ".join(o["records"])),
                                     "PP-3", "leave out", "concerns other people"))
            if e["entry"] == "DM-4":
                for ref in notes_named:
                    rows.append(_row(e, "%s: it names a person other than the customer" % ref, "PP-3", "take the name out before release",
                                     "concerns other people"))
            continue
        r = e["retention"]
        kept = r["inside_retention"] + r["on_the_last_day"] + r["kept_while_the_account_is_open"] + r.get("held_for_an_open_complaint_or_dispute", 0)
        if r["past_retention"] and not kept:
            rows.append(_row(e, what, rule, "erase", "in scope"))
        elif kept and not r["past_retention"]:
            rows.append(_row(e, what, rule, "keep all %s" % format(kept, ","), "kept by law"))
        else:
            rows.append(_row(e, what, rule, "erase the %s past retention" % format(r["past_retention"], ","), "in scope"))
            parts = []
            if r["on_the_last_day"]:
                parts.append("%s on the last day of retention, still kept (PP-8)" % format(r["on_the_last_day"], ","))
            if r["inside_retention"]:
                parts.append("%s inside retention" % format(r["inside_retention"], ","))
            rows.append(_row(e, "%s kept: %s" % (_n(kept, e["by_kind"][0]["kind"]), "; ".join(parts)), rule, "keep", "kept by law"))
    return rows


def proposal(request, judged):
    return {"not confirmed": NOT_CONFIRMED, "silent": SILENT, "disagree": SETTLE, "see": RELEASE, "erase": ERASURE}[_case(request, judged)]


def left_out(rows):
    return ["%s %s: %s; %s (%s)" % (r["entry"], r["system"], r["what"], r["proposed"], r["rule"]) for r in rows
            if r["mark"] in ("concerns other people", "kept by law")]


def summary_lines(request, procedure, data_map, judged, asked_for=""):
    request, steps, entries = checked_reads(request, procedure, data_map, asked_for)
    added = request["added_by_the_operator"]
    ident = added["identity_check"]
    case = _case(request, judged)
    rows = assembly_rows(request, {"items": steps}, {"items": entries}, judged, asked_for)
    req = request["requester"]
    lines = ["%s: a request %s from %s, %s, for the account %s of %s. %s" % (
        request["id"], request["kind_logged"], req["name"], req.get("relation_to_the_account_holder", ""), request["account_id"],
        ident.get("account_holder", ""), _plain(added["response_due"]["sentence"])), "Identity: %s" % _plain(ident["sentence"])]
    if case == "not confirmed":
        lines.append("Nothing is assembled until identity is confirmed (PP-1). The privacy officer decides what is asked of the requester.")
    elif case == "silent":
        lines.append("No step of the procedure covers this request: \"%s\" The privacy officer decides. Nothing is assembled."
                     % judged["procedure_reason"])
    elif case == "disagree":
        lines.append("The request is logged as a request %s, and its own text reads \"%s\" Neither is chosen, and nothing is marked for "
                     "release or erasure." % (request["kind_logged"], judged["request_says"]))
    else:
        held = [e["entry"] for e in added["where_the_records_are"] if e["records"]]
        lines.append("Records are held under %s." % ", ".join(held)
                     + (" Other people's data is taken out or left out before release (PP-3)." if case == "see" and
                        any(r["mark"] == "concerns other people" for r in rows) else "")
                     + (" Nothing names another person." if case == "see" and not any(r["mark"] == "concerns other people" for r in rows) else ""))
        if case == "erase":
            kept = [r for r in rows if r["mark"] == "kept by law"]
            if kept:
                lines.append("Kept, as PP-4 asks: " + "; ".join("%s %s, %s, %s" % (r["entry"], r["system"], r["what"], r["rule"]) for r in kept) + ".")
    lines.append("The privacy officer approves every release and every erasure (PP-7). Nothing was sent, erased or written to anyone.")
    return [_plain(x) for x in lines]


def save_body(request, procedure, data_map, judged, asked_for=""):
    """The body of save_data_subject_assembly."""
    request, steps, entries = checked_reads(request, procedure, data_map, asked_for)
    rows = assembly_rows(request, {"items": steps}, {"items": entries}, judged, asked_for)
    body = {"rows": [{"entry": r["entry"], "system": r["system"], "what_it_holds": r["what"], "retention_rule": r["rule"],
                      "proposed": r["proposed"], "mark": r["mark"]} for r in rows],
            "left_out": left_out(rows), "proposal": proposal(request, judged),
            "summary": "\n".join(summary_lines(request, {"items": steps}, {"items": entries}, judged, asked_for)), "drafted_by": AUTHOR}
    if any("_" in str(v) for r in body["rows"] for v in r.values()) or "_" in body["summary"]:
        raise SystemExit("A row or the summary of %s holds a word with an underscore, which the assembly never shows. %s" % (request["id"], NOTHING))
    return body


def render_reply(request, procedure, data_map, judged, saved, asked_for=""):
    """The reply in the shape the instructions set, written only when the system says the assembly that was checked is saved."""
    request, steps, entries = checked_reads(request, procedure, data_map, asked_for)
    saved = _loaded(saved)
    body = save_body(request, {"items": steps}, {"items": entries}, judged, asked_for)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The compliance system did not say that the assembly of %s was saved. No reply was written." % request["id"])
    if (draft.get("request_id") != request["id"] or draft.get("rows") != body["rows"] or draft.get("left_out") != body["left_out"]
            or draft.get("proposal") != body["proposal"] or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved assembly of %s, version %s, does not hold the assembly that was checked. No reply was written. Read "
                         "the assemblies saved on the request before relying on any of them." % (request["id"], draft["version"]))
    out = ["Summary"] + summary_lines(request, {"items": steps}, {"items": entries}, judged, asked_for) + [
        "Saved: the draft assembly was saved as version %s." % draft["version"], "", HEADING, "", HEADER, "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["entry"] if r["system"] == "-" else r["entry"] + " " + r["system"],
                                                r["what_it_holds"] or "-", r["retention_rule"] or "-", r["proposed"] or "-", r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])
