"""Disconnection Review, the code steps of the workflow. Plain Python, standard library only.

The utility's customer system already does the whole of this job but the writing. One read of an account proposed for
disconnection gives the proposal as made and what the system worked out: a sentence on the arrears, and one measure for
each protection rule, DR-1 to DR-4, with its title, a standing, a sentence and a source; then a sentence that lists the
rules by standing. So code writes every row of the review and every line of the summary from those fields and
sentences, and the workflow has no model step.

find_proposal_id(message)     the one disconnection proposal id in the message
checked_read(case, asked_for) holds the read to the proposal asked for, or stops
review_rows(case, titled)     the rows of the review: one for each rule, DR-1 to DR-4
proposal(case)                the proposal, from the standings of the rules
save_body(case)               the body of save_disconnection_review: rows, proposal, summary, author
render_reply(case, saved)     the reply, in the shape the agent's instructions set

case is what get_disconnection_proposal returns and saved what save_disconnection_review returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PROPOSAL_ID = r"\bDCN-\d{4}\b"
AUTHOR = "Disconnection Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
CLEAR = "for the credit manager, no protection found"
PROTECTED = "for the credit manager, a protected customer"
SETTLE = "for the credit manager, a record to settle first"
SHORT = "for the credit manager, the notice falls short"
MARKS = ("clear", "protected", "notice short", "cannot be told")
RULES = ("DR-1", "DR-2", "DR-3", "DR-4")
READ_KEYS = ("id", "status", "account_holder", "premises", "added_by_the_utility")
WORKED_KEYS = ("arrears_sentence", "rule_measures", "standings_sentence")
MEASURE_KEYS = ("rule", "rule_title", "standing", "sentence", "source")
DECIDES = "The credit manager decides whether the disconnection goes ahead; this review disconnects nobody and sends no notice."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_proposal_id(message):
    """The one disconnection proposal the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(PROPOSAL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one disconnection proposal by its id, for example DCN-4101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the proposal, held to the proposal asked for and to one measure for each rule, in order."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the disconnection proposal did not come back as one proposal. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the proposal that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_utility"]["rule_measures"]
    if tuple(m.get("rule") for m in measures) != RULES:
        raise SystemExit("The read of %s does not give one measure for each protection rule, DR-1 to DR-4, in order. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read gives %s of %s no measure the review can use. %s" % (m["rule"], case["id"], NOTHING))
    return case


def review_rows(case, titled=False):
    """One row for each rule. With titled, the first cell gives the rule's id and its title, as the table shows it."""
    return [{"rule": "%s, %s" % (m["rule"], m["rule_title"]) if titled else m["rule"], "what_the_records_show": _plain(m["sentence"]),
             "source": _plain(m["source"]), "mark": m["standing"]} for m in case["added_by_the_utility"]["rule_measures"]]


def proposal(case):
    standings = [m["standing"] for m in case["added_by_the_utility"]["rule_measures"]]
    if "protected" in standings:
        return PROTECTED
    if "cannot be told" in standings:
        return SETTLE
    if "notice short" in standings:
        return SHORT
    return CLEAR


def summary_lines(case):
    """Five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    measures = worked["rule_measures"]
    protects = [m for m in measures if m["standing"] == "protected"]
    other = [m for m in measures if m["standing"] in ("cannot be told", "notice short")]
    lines = ["%s, status %s. %s" % (case["id"], str(case["status"]).replace("_", " "), worked["arrears_sentence"]),
             worked["standings_sentence"],
             " ".join("Protected under %s: %s" % (m["rule"], m["sentence"]) for m in protects) if protects else "No rule protects the customer.",
             " ".join("%s, %s: %s" % (m["rule"], m["standing"], m["sentence"]) for m in other) if other else
             "Every rule can be told from the records, and the notices meet DR-4."]
    lines.append(DECIDES)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_disconnection_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"proposal_id": case["id"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The customer system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the proposal before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. Nobody was disconnected." % draft["version"],
        "", "Draft disconnection review. For the credit manager. Not issued.", "",
        "| # | Protection | What the records show | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(review_rows(case, True), start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names DCN-4101"    prints the proposal id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_proposal_id(" ".join(sys.argv[1:])))
