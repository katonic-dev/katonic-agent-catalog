"""Clinical Audit Sample Check, the code steps of the workflow. Plain Python, standard library only.

The organisation's quality system already does the whole of this job's judging. One read of the audit sample sets each
sampled record's result against each audit standard (compliant, not compliant, missing, unclear, not applicable,
disagree, rules silent) with the system's own sentence, works out each standard's percentage against its target with
its own sentence and standing, lays out the rows of the table in order, gives a row of its own for each flagged patient
and the proposal the rules give. So code writes every row of the check, every line of the summary and the proposal from
those fields, and there is no model step: nothing is left for a reader to judge.

find_sample_id(message)            the one audit sample id in the message
checked_read(read, asked_for)      the read as a Python value, or a stop: the sample asked for, with every part
save_body(read, asked_for)         the arguments of save_audit_check: the rows, the proposal, the summary, the author
render_reply(read, saved)          the reply, in the shape the agent's instructions set

read is what get_audit_sample_check returns and saved what save_audit_check returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

SAMPLE_ID = r"\bAUD-\d{4}\b(?!-\d)"
AUTHOR = "Clinical Audit Sample Check (workflow form)"
NOTHING = "Nothing was checked or saved."
RESULTS = ("compliant", "not compliant", "missing", "unclear", "not applicable", "disagree", "rules silent")
STANDINGS = ("target met", "target not met", "disagree", "rules silent", "not applicable")
SILENT = "for the clinical audit lead, the standards are silent"
DISAGREE = "for the clinical audit lead, the records disagree"
NOT_FINAL = "back to the ward, a document not final"
BELOW = "for the clinical audit lead, a standard below target"
ON_TARGET = "for the clinical audit lead, every standard on or above target"
FIRST = {SILENT: "the clinical audit lead first decides how a record the standards do not cover is dealt with",
         DISAGREE: "the clinical audit lead first settles the records that disagree",
         NOT_FINAL: "the ward first finishes the document that is not final",
         BELOW: "",
         ON_TARGET: ""}
SHOWN = (("unclear", "Unclear, the only document preliminary and not final"), ("disagree", "In disagreement"),
         ("rules silent", "Rules silent"))
HEADING = "Draft audit check. For the clinical audit lead. Not issued."
TABLE_HEAD = "| # | Standard | Records | What the records show | Source | Mark |"
READ_KEYS = ("id", "audit", "standards", "location_id", "state", "records", "added_by_the_organisation")
ADDED_KEYS = ("place", "drawn_on_written_out", "ready_on_written_out", "patients", "results", "standards", "table_rows",
              "flags", "proposal_the_rules_give")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_sample_id(message):
    """The one audit sample id the message names. A sampled record's id, AUD-9201-3, is not a sample's id. No id, or
    two different ids, stops the run."""
    found = sorted(set(re.findall(SAMPLE_ID, (message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one audit sample by its id, for example AUD-9201. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def labels_of(read):
    """Each sampled record written in full with its patient, as the system writes it: AUD-9201-3 (PAT-1176)."""
    return ["%s (%s)" % (r.get("id"), r.get("patient_id")) for r in read.get("records") or []]


def proposal_for(marks):
    """The first proposal of the instructions' list that holds, from the marks of the rows of the table."""
    marks = set(marks)
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if "unclear" in marks:
        return NOT_FINAL
    if "target not met" in marks:
        return BELOW
    return ON_TARGET


def checked_read(read, asked_for=""):
    """The read of the audit sample as a Python value, or a stop: it must be the sample asked for, hold every part the
    check is written from, and lay out its rows by standard in the sample's order, each standard's results first and
    its percentage row last, each with a mark of the closed lists, every record one of the sample's."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The audit sample was not read. %s" % NOTHING)
    if asked_for and read["id"] != asked_for:
        raise SystemExit("The message names %s and the audit sample that was read is %s. %s" % (asked_for, read["id"], NOTHING))
    added = read.get("added_by_the_organisation") or {}
    missing = [k for k in READ_KEYS if k not in read] + [k for k in ADDED_KEYS if k not in added]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the check cannot be written from it. %s"
                         % (read["id"], ", ".join(missing), NOTHING))
    standards = list(read["standards"] or [])
    if not standards or [s.get("standard") for s in added["standards"]] != standards:
        raise SystemExit("The read of %s does not work out each standard of the sample in order, each once. %s"
                         % (read["id"], NOTHING))
    labels = set(labels_of(read))
    rows = added["table_rows"] or []
    order = []
    for row in rows:
        sid, mark = row.get("standard"), row.get("mark")
        if not order or order[-1][0] != sid:
            order.append((sid, []))
        order[-1][1].append(row)
        if sid not in standards or not _plain(row.get("what_the_records_show")):
            raise SystemExit("A row of %s names no standard of the sample or has no sentence. %s" % (read["id"], NOTHING))
        records = [x.strip() for x in str(row.get("records") or "").split(";")]
        if _plain(row.get("records")) != "-" and not set(records) <= labels:
            raise SystemExit("A row of %s on %s names a record the sample does not hold. %s" % (read["id"], sid, NOTHING))
    if [sid for sid, _ in order] != standards:
        raise SystemExit("The rows of %s are not set out by standard in the sample's order. %s" % (read["id"], NOTHING))
    for (sid, mine), worked in zip(order, added["standards"]):
        last = mine[-1]
        if (_plain(last.get("records")) != "-" or last.get("mark") not in STANDINGS or last["mark"] != worked.get("standing")
                or any(r.get("mark") not in RESULTS or _plain(r.get("records")) == "-" for r in mine[:-1])):
            raise SystemExit("The rows of %s on %s do not end with one percentage row, or hold a mark outside the list. %s"
                             % (read["id"], sid, NOTHING))
    flagged = sorted(p["id"] for p in added["patients"] or [] if p and p.get("flag_kind"))
    flags = added["flags"] or []
    if sorted(f.get("source") for f in flags) != flagged or any(
            f.get("standing") != "recorded" or not _plain(f.get("sentence")) or not _plain(f.get("item")) for f in flags):
        raise SystemExit("The flags of %s and the register's flagged patients do not agree. %s" % (read["id"], NOTHING))
    if proposal_for(r["mark"] for r in rows) != added["proposal_the_rules_give"]:
        raise SystemExit("The marks of %s do not give the proposal the system gives. %s" % (read["id"], NOTHING))
    return read


def disagree_source(read, row):
    """The Source of a row marked disagree: the sample's id and each record the system names in it, as it names them."""
    added = read["added_by_the_organisation"]
    if _plain(row["records"]) == "-":
        worked = [s for s in added["standards"] if s["standard"] == row["standard"]][0]
        named = [a.get("by") for a in worked.get("percentage_by_record") or []]
    else:
        named = [b.get("recorded_in") for x in added["results"]
                 if x.get("standard") == row["standard"] and x.get("result") == "disagree" and x.get("written") in row["records"]
                 for b in (x.get("facts") or {}).get("results_by_record") or []]
    named = [_plain(n) for n in named if n]
    if len(named) < 2 or [n for n in named if n not in _plain(row["what_the_records_show"])]:
        raise SystemExit("The row of %s on %s marked disagree does not name the two records it rests on. %s"
                         % (read["id"], row["standard"], NOTHING))
    return "; ".join([read["id"]] + named)


def percentage_words(worked):
    """A standard's percentage against its target as the system gives it, or by each record, or that it cannot be told."""
    sid, target = worked["standard"], worked.get("target_percent")
    if worked["standing"] == "rules silent":
        return "%s's percentage cannot be told, as the standards hold nothing on %s." % (
            sid, "; ".join(worked["records_by_result"].get("rules silent") or []))
    if worked["standing"] == "disagree":
        return "%s is given by each record: %s, against %s%%." % (sid, "; ".join(
            "%s%% by %s, target %s" % (a["percentage"], _plain(a["by"]), "met" if a.get("target_met") else "not met")
            for a in worked["percentage_by_record"]), target)
    if worked["standing"] == "not applicable":
        return _plain(worked["sentence"])
    exact = ", exactly on the target, which meets it" if worked["percentage"] == target else ""
    words = "%s %s%% against %s%%%s, %s" % (sid, worked["percentage"], target, exact, worked["standing"])
    if (worked.get("count_by_result") or {}).get("unclear"):
        words += "; it may change when the document is final"
    return words + "."


def summary_lines(read, proposal):
    """The lines of the summary before the Saved line: the sample, what the records show, the flags where there are
    any, and what a person decides. No count of marks."""
    added = read["added_by_the_organisation"]
    place = added["place"] or {}
    lines = ["%s: %s, %s %s, drawn %s, marked ready for checking %s; state %s." % (
        read["id"], _plain(read["audit"]), _plain(place.get("id") or read["location_id"]), _plain(place.get("name")),
        _plain(added["drawn_on_written_out"]), _plain(added["ready_on_written_out"]), _plain(read["state"]))]
    shown = [percentage_words(s) for s in added["standards"]]
    for result, words in SHOWN:
        found = ["%s on %s" % (x["written"], x["standard"]) for x in added["results"] if x.get("result") == result]
        if found:
            shown.append("%s: %s." % (words, "; ".join(found)))
    lines.append(" ".join(shown))
    flags = added["flags"] or []
    if flags:
        lines.append(" ".join("%s %s carries the register's %s flag: \"%s\"." % (
            f["source"], _plain((f.get("facts") or {}).get("name")), _plain((f.get("facts") or {}).get("flag_kind")),
            _plain((f.get("facts") or {}).get("flag_reason"))) for f in flags) + " The flag changes no result and no proposal.")
    decide = "The clinical audit lead decides what the results mean"
    lines.append(decide + ("; %s." % FIRST[proposal] if FIRST[proposal] else "."))
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_audit_check: one row for each row of the system's table, then one row for each flagged
    patient, the proposal, the summary and the author."""
    read = checked_read(read, asked_for)
    added = read["added_by_the_organisation"]
    rows = []
    for row in added["table_rows"]:
        rows.append({"standard": _plain(row["standard"]), "records": _plain(row["records"]) or "-",
                     "what_the_records_show": _plain(row["what_the_records_show"]),
                     "source": disagree_source(read, row) if row["mark"] == "disagree" else read["id"],
                     "mark": row["mark"]})
    for f in added["flags"] or []:
        mine = [label for label, r in zip(labels_of(read), read["records"]) if r.get("patient_id") == f["source"]]
        rows.append({"standard": _plain(f["item"]), "records": "; ".join(mine) or "-",
                     "what_the_records_show": _plain(f["sentence"]), "source": _plain(f["source"]), "mark": "recorded"})
    proposal = proposal_for(row["mark"] for row in rows)
    return {"sample_id": read["id"], "rows": rows, "proposal": proposal,
            "summary": "\n".join(summary_lines(read, proposal)), "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows and the proposal that code built from the same read."""
    body = save_body(read)
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The quality system did not say the check of %s was applied: %s. Read the checks saved on %s "
                         "before starting again." % (body["sample_id"], said, body["sample_id"]))
    draft = saved.get("draft") or {}
    if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
        raise SystemExit("The draft the quality system saved on %s is not the check that was built. Read the checks saved "
                         "on %s." % (body["sample_id"], body["sample_id"]))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the check is saved as a draft. The sample is unchanged and nothing was passed or "
                 "failed." % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s | %s |" % (n, row["standard"], row["records"], row["what_the_records_show"],
                                                         row["source"], row["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
