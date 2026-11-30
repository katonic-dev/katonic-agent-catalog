"""Supplier Due Diligence, the code steps of the workflow. Plain Python, standard library only.

The authority's procurement system already does the whole of this job but the writing. One read of the supplier checked
for the tender gives the supplier from the registry with its owners and their identifiers, the tender with its minimum
insurance cover and its committee, the supplier's bids on the tender, its debarment entries, compliance documents,
money owed and contracts, and what the system worked out: the day of the check, the start of the 36 months, the
committee by name, a sentence naming the bids, the declarations matched by identifier and by name only, and one
measure for each rule SD-1 to SD-7 with a standing, a sentence and a source. So code writes every row of the check and
every line of the summary from those fields and sentences, and the workflow has no model step.

find_ids(message)                  the one supplier id and the one tender id in the message
checked_read(case, asked_for)      holds the read to the supplier and the tender asked for, or stops
check_rows(case)                   the rows of the table, SD-1 to SD-7 in the system's order
proposal(case)                     the one proposal, the first of the instructions' list that holds
save_body(case)                    the fields of save_due_diligence: the tender, rows, proposal, summary, author
render_reply(case, saved)          the reply, in the shape the agent's instructions set

case is what get_supplier_due_diligence returns and saved what save_due_diligence returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

SUPPLIER_ID = r"\bBUS-\d{4}\b"
TENDER_ID = r"\bTND-\d{4}\b"
AUTHOR = "Supplier Due Diligence (workflow form)"
NOTHING = "Nothing was prepared or saved."
RULES = ("SD-1", "SD-2", "SD-3", "SD-4", "SD-5", "SD-6", "SD-7")
MARKS = ("met", "not met", "recorded", "declared interest", "not a match", "disagree", "rules silent")
NOTHING_FOUND = "for the procurement officer, nothing found"
A_FINDING = "for the procurement officer, a finding to weigh"
DEBARRED = "for the procurement manager, an active debarment entry"
DECLARED = "for the procurement officer, a declared interest to manage"
DISAGREE = "for the procurement officer, the records disagree"
SILENT = "for the procurement manager, the rules do not cover it"
READ_KEYS = ("id", "supplier", "tender", "added_by_the_authority")
WORKED_KEYS = ("day_of_the_check", "thirty_six_months_from_written_out", "bids_sentence",
               "declarations_matched_by_identifier", "rule_measures")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_ids(message):
    """The one supplier id and the one tender id the message names. No id of either, or two different ids of either,
    stops the run."""
    out = {}
    for key, pattern, kind, example in (("supplier_id", SUPPLIER_ID, "supplier", "BUS-2108"),
                                        ("tender_id", TENDER_ID, "tender", "TND-9101")):
        found = sorted(set(re.findall(pattern, message or "")))
        if len(found) != 1:
            raise SystemExit("The message must name one %s by its id, for example %s. It names %s. %s"
                             % (kind, example, ", ".join(found) if found else "none", NOTHING))
        out[key] = found[0]
    return out


def checked_read(case, asked_for=None):
    """The read of the supplier checked for the tender, held to the supplier and the tender asked for and to the parts
    the check is written from: every rule SD-1 to SD-7 once, in order, each with a standing the instructions know."""
    case, asked = _loaded(case), _loaded(asked_for) or {}
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the supplier did not come back as one supplier checked for one tender. %s" % NOTHING)
    tender = (case.get("tender") or {}).get("id")
    if asked.get("supplier_id") and case["id"] != asked["supplier_id"]:
        raise SystemExit("The message names %s and the supplier that was read is %s. %s" % (asked["supplier_id"], case["id"], NOTHING))
    if asked.get("tender_id") and tender != asked["tender_id"]:
        raise SystemExit("The message names %s and the tender that was read is %s. %s" % (asked["tender_id"], tender, NOTHING))
    missing = [k for k in READ_KEYS if k not in case]
    missing += [k for k in WORKED_KEYS if k not in (case.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_authority"]["rule_measures"]
    given = [m.get("rule") for m in measures]
    if tuple(given) != RULES:
        raise SystemExit("The read of %s gives the rules %s, not SD-1 to SD-7 in order. %s"
                         % (case["id"], ", ".join(str(g) for g in given) or "none", NOTHING))
    strange = [m["standing"] for m in measures if m.get("standing") not in MARKS]
    if strange:
        raise SystemExit("The read of %s gives the standing %s, which is not one of the marks. %s"
                         % (case["id"], ", ".join(str(s) for s in strange), NOTHING))
    return case


def _measures(case):
    return {m["rule"]: m for m in case["added_by_the_authority"]["rule_measures"]}


def _source(value):
    """The system's source, or a hyphen where it gives none."""
    text = _plain(value)
    return "-" if text.lower() in ("", "none", "-") else text


def check_rows(case):
    """One row for each rule, SD-1 to SD-7, in the system's order, from the system's fields and sentences."""
    return [{"check": _plain("%s %s" % (m["rule"], m["title"])), "what_the_records_show": _plain(m["sentence"]) or "-",
             "source": _source(m.get("source")), "mark": m["standing"]}
            for m in case["added_by_the_authority"]["rule_measures"]]


def proposal(case):
    """The first of the instructions' list that holds. A rule marked recorded or not a match changes nothing here."""
    standings = {rule: m["standing"] for rule, m in _measures(case).items()}
    marks = list(standings.values())
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if standings["SD-1"] == "not met":
        return DEBARRED
    if standings["SD-7"] == "declared interest":
        return DECLARED
    if "not met" in marks:
        return A_FINDING
    return NOTHING_FOUND


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked, supplier, tender = case["added_by_the_authority"], case["supplier"], case["tender"]
    lines = ["%s %s, legal form %s, checked for %s, %s. %s" % (
        supplier.get("id") or case["id"], supplier.get("trading_name", ""), supplier.get("legal_form", ""), tender["id"],
        tender.get("title", ""), worked["bids_sentence"]),
        "Day of the check %s; the 36 months run from %s." % (worked["day_of_the_check"], worked["thirty_six_months_from_written_out"])]
    flagged = [m for m in worked["rule_measures"] if m["standing"] in ("not met", "disagree", "rules silent")
               or (m["rule"] == "SD-1" and m["standing"] == "recorded")]
    if flagged:
        lines.append(" ".join("%s %s: %s" % (m["rule"], m["standing"], m["sentence"]) for m in flagged))
    else:
        lines.append("Every rule from SD-1 to SD-6 is met.")
    declared = worked["declarations_matched_by_identifier"]
    if declared:
        lines.append(" ".join("%s: %s %s %s the evaluation committee of %s." % (
            d["declaration_id"], d["staff_id"], d["staff_name"],
            "sits on" if d.get("sits_on_the_evaluation_committee") else "does not sit on", tender["id"]) for d in declared))
    lines.append({SILENT: "The procurement manager decides, since the rules do not cover a point of the check.",
                  DISAGREE: "The procurement officer settles which record is right.",
                  DEBARRED: "The procurement manager decides on the supplier while the debarment entry is active.",
                  DECLARED: "The procurement officer manages the declared interest and decides on the supplier.",
                  A_FINDING: "The procurement officer weighs the findings and decides on the supplier.",
                  NOTHING_FOUND: "The procurement officer decides on the supplier."}[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_due_diligence, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"supplier_id": case["id"], "tender_id": case["tender"]["id"], "rows": check_rows(case),
            "proposal": proposal(case), "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the check of %s for %s was saved. No reply was written. %s"
                         % (case["id"], body["tender_id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "supplier_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s for %s, version %s, does not hold the check that was built. No reply was "
                         "written. Read the checks on the supplier before relying on any of them."
                         % (case["id"], body["tender_id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the supplier check is saved as a draft. The supplier is unchanged and no supplier was "
        "excluded or cleared." % draft["version"], "", "Draft supplier check. For the procurement officer. Not issued.", "",
        "| # | Check | What the records show | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                                       prints the body of the save
    # python step.py "a message that names BUS-2108 and TND-9101"    prints the two ids
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(json.dumps(find_ids(" ".join(sys.argv[1:]))))
