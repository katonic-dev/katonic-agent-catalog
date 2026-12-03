"""Supplier Due Diligence, the code steps of the workflow. Plain Python, standard library only.

The authority's procurement system already does the whole of this job but the writing. One read of a supplier checked
for one tender gives every due diligence rule SD-1 to SD-7 measured, each with its standing (met, not met, recorded,
declared interest, not a match, disagree, rules silent), its source and the system's sentence with its dates, amounts,
counts, identifiers and ids, the supplier's bids on the tender and each declared interest the system matched by
identifier. So code writes every row and every line of the summary from those fields and sentences, and the workflow
has no model step.

find_case(message)                  the one supplier and the one tender the message names, as JSON text
checked_read(case, asked_for)       holds the read to the supplier and the tender asked for, or stops
check_rows(case)                    the rows of the table, one for each rule in the system's order
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_due_diligence
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_supplier_due_diligence returns and saved what save_due_diligence returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

SUPPLIER_ID = r"\bBUS-\d{4}\b"
TENDER_ID = r"\bTND-\d{4}\b"
AUTHOR = "Supplier Due Diligence (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft supplier check. For the procurement officer. Not issued."
NOTHING_FOUND = "for the procurement officer, nothing found"
WEIGH = "for the procurement officer, a finding to weigh"
DEBARRED = "for the procurement manager, an active debarment entry"
INTEREST = "for the procurement officer, a declared interest to manage"
DISAGREE = "for the procurement officer, the records disagree"
SILENT = "for the procurement manager, the rules do not cover it"
STANDINGS = ("met", "not met", "recorded", "declared interest", "not a match", "disagree", "rules silent")
READ_KEYS = ("id", "supplier", "tender", "added_by_the_authority")
WORKED_KEYS = ("day_of_the_check", "thirty_six_months_from_written_out", "bids_sentence", "declarations_matched_by_identifier",
               "rule_measures")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _one(pattern, text, what, example):
    found = sorted({x.upper() for x in re.findall(pattern, text, re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one %s by its id, for example %s. It names %s. %s"
                         % (what, example, ", ".join(found) if found else "none", NOTHING))
    return found[0]


def find_case(message):
    """The one supplier and the one tender the message names, each by one pattern from anywhere in it: a typed sentence,
    the bare ids, the builder's test lines of the form, or the published form as JSON. No id, or two different ids of
    either kind, stops the run. Printed as JSON text, so the Tool step reads each id as a field."""
    text = str(message or "")
    return {"supplier_id": _one(SUPPLIER_ID, text, "supplier", "BUS-2108"), "tender_id": _one(TENDER_ID, text, "tender", "TND-9101")}


def checked_read(case, asked_for=None):
    """The read of the supplier checked for one tender, held to the supplier and the tender asked for and to the parts
    the check is written from."""
    case, asked_for = _loaded(case), _loaded(asked_for) or {}
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("tender"), dict):
        raise SystemExit("The read of the supplier did not come back as one supplier checked for one tender. %s" % NOTHING)
    read = {"supplier_id": case["id"], "tender_id": case["tender"].get("id")}
    for key, word in (("supplier_id", "supplier"), ("tender_id", "tender")):
        if asked_for.get(key) and asked_for[key] != read[key]:
            raise SystemExit("The message names %s %s and the %s that was read is %s. %s"
                             % (word, asked_for[key], word, read[key], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    odd = [r.get("rule") for r in worked["rule_measures"] if r.get("standing") not in STANDINGS]
    if not worked["rule_measures"] or odd:
        raise SystemExit("The read of %s gives no rule, or a rule with a standing the check does not know: %s. %s"
                         % (case["id"], ", ".join(map(str, odd)) or "none", NOTHING))
    return case


def check_rows(case):
    """One row for each rule, in the system's order, from the system's standing, source and sentence."""
    return [{"check": _plain("%s %s" % (m["rule"], m["title"])), "what_the_records_show": _cell(_sentence(m["sentence"])),
             "source": _cell(m.get("source")), "mark": m["standing"]} for m in case["added_by_the_authority"]["rule_measures"]]


def proposal(case):
    """The first of the instructions' six proposals that holds. A rule marked recorded or not a match changes none."""
    standing = {m["rule"]: m["standing"] for m in case["added_by_the_authority"]["rule_measures"]}
    marks = set(standing.values())
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if standing.get("SD-1") == "not met":
        return DEBARRED
    if standing.get("SD-7") == "declared interest":
        return INTEREST
    return WEIGH if "not met" in marks else NOTHING_FOUND


def summary_lines(case):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked, supplier, tender = case["added_by_the_authority"], case["supplier"], case["tender"]
    lines = ["%s %s, %s, checked for %s, %s. %s" % (supplier["id"], supplier.get("trading_name", ""), supplier.get("legal_form", ""),
                                                    tender["id"], _plain(tender.get("title")), _sentence(worked["bids_sentence"])),
             "Checked on %s; the 36 months run from %s." % (worked["day_of_the_check"], worked["thirty_six_months_from_written_out"])]
    open_rules = [m for m in worked["rule_measures"]
                  if m["standing"] in ("not met", "disagree", "rules silent") or (m["rule"] == "SD-1" and m["standing"] == "recorded")]
    lines.append(" ".join("%s %s: %s" % (m["rule"], m["standing"], _sentence(m["sentence"])) for m in open_rules)
                 or "Every rule is met by the system's measure.")
    matched = worked["declarations_matched_by_identifier"]
    if matched:
        lines.append("Declared interest matched by identifier: %s." % "; ".join(
            "%s %s, %s on the evaluation committee of %s" % (d["staff_id"], d["staff_name"], "who sits" if d.get("sits_on_the_evaluation_committee")
                                                             else "who does not sit", tender["id"]) for d in matched))
    decides = {NOTHING_FOUND: "The procurement officer decides on the supplier before the award.",
               WEIGH: "The procurement officer weighs the findings before the award.",
               DEBARRED: "The procurement manager decides on the supplier with the active debarment entry.",
               INTEREST: "The procurement officer manages the declared interest before the award.",
               DISAGREE: "The procurement officer settles which record is right; neither is chosen.",
               SILENT: "The procurement manager decides how a point the rules do not cover is handled."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_due_diligence: the supplier's id, which the tool puts in the path, then each field of the
    body by itself, the tender's id among them."""
    case = _loaded(case)
    return {"supplier_id": case["id"], "tender_id": case["tender"]["id"], "rows": check_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the supplier check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("supplier_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved supplier check of %s, version %s, does not hold the supplier check that was built. No reply "
                         "was written. Read the checks on the supplier before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the supplier check is saved as a draft. The supplier is unchanged and no supplier was excluded or "
        "cleared." % draft["version"],
        "", HEADING, "", "| # | Check | What the records show | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                                              prints the arguments of the save
    # py step.py "a message that names BUS-2108 and TND-9101"           prints the two ids
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(json.dumps(find_case(" ".join(sys.argv[1:]))))
