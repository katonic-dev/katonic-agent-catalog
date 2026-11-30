"""Claim Denial Review, the code steps of the workflow. Plain Python, standard library only.

The organisation's revenue system already does the whole of this job's judging. One read of the claim measures each
claim line against the denial rules DN-1 to DN-7 and gives it a standing (paid, records contradict, records support,
disagree, rules silent, recorded) with the system's own sentence, its source and its facts: the reason code and the
payer's words, the track and who carries the amount from the payer's table, the amount written out and the step the
rule gives. It measures the filing limit (in time or limit passed) with its own sentence, and gives a row of its own
for a patient the register flags. So code writes every row of the review, every line of the summary and the
proposal from those fields, and there is no model step: nothing is left for a reader to judge.

find_claim_id(message)             the one claim id in the message
checked_read(read, asked_for)      the read as a Python value, or a stop: the claim asked for, with every part
save_body(read, asked_for)         the arguments of save_denial_review: the rows, the proposal, the summary, the author
render_reply(read, saved)          the reply, in the shape the agent's instructions set

read is what get_denial_review_case returns and saved what save_denial_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

CLAIM_ID = r"\bCLM-\d{4}\b"
AUTHOR = "Claim Denial Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
LINE_MARKS = ("paid", "records contradict", "records support", "disagree", "rules silent", "recorded")
LIMIT_MARKS = ("in time", "limit passed")
SILENT = "for the billing officer, the rules are silent"
DISAGREE = "for the billing officer, the records disagree"
APPEAL = "for the billing officer, appeal"
CORRECT = "for the billing officer, correct and resubmit"
ACCEPT = "for the billing officer, accept the adjustment"
FIRST = {SILENT: "the billing officer first decides how a reason code the payer's table does not hold is dealt with",
         DISAGREE: "the billing officer first settles the records that disagree, as neither is chosen here",
         APPEAL: "", CORRECT: "", ACCEPT: ""}
SHOWS = {"records contradict": "the records contradict the denial",
         "records support": "the records support the denial",
         "disagree": "the records disagree, and neither is chosen",
         "rules silent": "the rules are silent, as the code is not in the payer's table",
         "recorded": "recorded as the system gives it"}
HEADING = "Draft denial review. For the billing officer. Not issued."
TABLE_HEAD = "| # | Claim line | What the records show | Payer's reason | Amount | Track | Mark |"
READ_KEYS = ("id", "patient_id", "payer_id", "lines", "added_by_the_organisation")
ADDED_KEYS = ("service_on_written_out", "patient", "payer", "latest_claim_response", "line_measures",
              "proposal_the_rules_give")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_claim_id(message):
    """The one claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, (message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one claim by its id, for example CLM-8201. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(read, asked_for=""):
    """The read of the claim as a Python value, or a stop: it must be the claim asked for, hold every part the review is
    written from and a claim response, and measure each claim line in order, then the filing limit, then a flagged
    patient where the register flags one, each once, each with a standing of the closed list and a sentence."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    if asked_for and read["id"] != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, read["id"], NOTHING))
    added = read.get("added_by_the_organisation") or {}
    missing = [k for k in READ_KEYS if k not in read] + [k for k in ADDED_KEYS if k not in added]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the review cannot be written from it. %s"
                         % (read["id"], ", ".join(missing), NOTHING))
    if not added["latest_claim_response"]:
        raise SystemExit("The revenue system holds no claim response for %s, so there is no denial to review. %s"
                         % (read["id"], NOTHING))
    patient = added["patient"] or {}
    expected = ["line %s %s" % (ln.get("line"), ln.get("procedure_code")) for ln in read["lines"]] + ["filing limit"]
    if patient.get("flag_kind"):
        expected.append("%s flag" % read["patient_id"])
    measures = added["line_measures"] or []
    if [m.get("item") for m in measures] != expected:
        raise SystemExit("The read of %s does not measure each claim line, the filing limit and the register's flag in "
                         "order, each once. %s" % (read["id"], NOTHING))
    for m in measures:
        marks = LINE_MARKS if m["item"].startswith("line ") else LIMIT_MARKS if m["item"] == "filing limit" else ("recorded",)
        if m.get("standing") not in marks or not _plain(m.get("sentence")) or not isinstance(m.get("facts"), dict):
            raise SystemExit("The measure of %s on %s has no sentence or a standing outside the list. %s"
                             % (m.get("item"), read["id"], NOTHING))
    return read


def proposal_for(lines):
    """The first proposal of the instructions' list that holds, from each claim line's standing and the step the rule
    gives. The filing limit and a flagged patient change nothing, nor does a line paid."""
    standings = [m["standing"] for m in lines]
    steps = [m["facts"].get("step") for m in lines if m["standing"] == "records contradict"]
    if "rules silent" in standings:
        return SILENT
    if "disagree" in standings:
        return DISAGREE
    if "appeal" in steps:
        return APPEAL
    if "correct and resubmit" in steps:
        return CORRECT
    return ACCEPT


def row_of(read, m):
    """One row of the review from one measure of the system, in the order of the save's fields."""
    facts = m["facts"]
    row = {"claim_line": m["item"], "payers_reason": "-", "amount": "-", "track": "-",
           "what_the_records_show": _plain(m["sentence"]), "mark": m["standing"]}
    if m["item"] == "filing limit":
        row["claim_line"] = "Filing limit"
    elif not m["item"].startswith("line "):
        row["claim_line"] = read["patient_id"]
    elif m["standing"] == "paid":
        row["amount"] = "USD {:,.2f}".format(facts.get("paid") or 0)
    elif facts.get("reason_code"):
        words = _plain(facts.get("payer_words")) or "no words sent"
        row["payers_reason"] = "%s %s" % (facts["reason_code"], words)
        row["amount"] = _plain(facts.get("amount_written_out")) or "-"
        row["track"] = _plain(facts.get("track")) or "-"
    return row


def summary_lines(read, proposal):
    """The lines of the summary before the Saved line: the claim, what the records show, the flag where there is one,
    and what a person decides. No count of marks."""
    added = read["added_by_the_organisation"]
    patient, payer, response = added["patient"] or {}, added["payer"] or {}, added["latest_claim_response"]
    lines = ["%s: %s %s, %s %s, date of service %s; latest claim response %s of %s, %s." % (
        read["id"], read["patient_id"], _plain(patient.get("name")), payer.get("id"), _plain(payer.get("name")),
        _plain(added["service_on_written_out"]), response.get("id"), _plain(response.get("received_on_written_out")),
        _plain(response.get("outcome")))]
    measures = added["line_measures"]
    shown = ["%s, %s: %s" % (m["item"], m["facts"].get("reason_code") or "no reason code", SHOWS[m["standing"]])
             for m in measures if m["item"].startswith("line ") and m["standing"] != "paid"]
    limit = next(m for m in measures if m["item"] == "filing limit")
    when = _plain(limit["facts"].get("last_date_written_out"))
    shown_text = ("; ".join(shown) + ". ") if shown else "No line is denied by the system's measure. "
    lines.append(shown_text[0].upper() + shown_text[1:] + ("The filing limit is in time, last date %s." % when
                                                           if limit["standing"] == "in time" else
                                                           "The filing limit has passed, last date %s." % when))
    if patient.get("flag_kind"):
        lines.append("%s %s carries the register's %s flag: \"%s\". The flag changes no mark and no proposal."
                     % (read["patient_id"], _plain(patient.get("name")), _plain(patient.get("flag_kind")),
                        _plain(patient.get("flag_reason"))))
    decide = "The billing officer decides the next step for the claim"
    lines.append(decide + ("; %s." % FIRST[proposal] if FIRST[proposal] else "."))
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_denial_review: one row for each measure, the proposal, the summary and the author. The
    proposal code works out must be the one the system's rules give, or the run stops."""
    read = checked_read(read, asked_for)
    added = read["added_by_the_organisation"]
    measures = added["line_measures"]
    proposal = proposal_for([m for m in measures if m["item"].startswith("line ")])
    if proposal != added["proposal_the_rules_give"]:
        raise SystemExit("The proposal the standings of %s give is \"%s\" and the revenue system's rules give \"%s\". %s"
                         % (read["id"], proposal, added["proposal_the_rules_give"], NOTHING))
    rows = [row_of(read, m) for m in measures]
    return {"claim_id": read["id"], "rows": rows, "proposal": proposal,
            "summary": "\n".join(summary_lines(read, proposal)), "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows and the proposal that code built from the same read."""
    body = save_body(read)
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The revenue system did not say the denial review of %s was applied: %s. Read the denial reviews "
                         "saved on %s before starting again." % (body["claim_id"], said, body["claim_id"]))
    draft = saved.get("draft") or {}
    if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
        raise SystemExit("The draft the revenue system saved on %s is not the review that was built. Read the denial "
                         "reviews saved on %s." % (body["claim_id"], body["claim_id"]))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the review is saved as a draft. Nothing was appealed, resubmitted or written off."
                 % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s | %s | %s |" % (n, row["claim_line"], row["what_the_records_show"],
                                                             row["payers_reason"], row["amount"], row["track"], row["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)
