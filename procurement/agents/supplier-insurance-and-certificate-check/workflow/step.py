"""Supplier Insurance and Certificate Check, the code steps of the workflow. Plain Python, standard library only.

The company's procurement system already does the whole of this job but the writing. One read of a supplier gives the
vendor from the register with its supply kind, the kinds of certificate that kind needs, every certificate held, and
under added_by_the_company one measure for each kind needed, each with its rule, its standing and a sentence, then the
proposal the rules give. So code writes every row of the check and every line of the summary from those fields and
sentences, and the workflow has no model step.

find_vendor_id(message)        the one vendor id in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the supplier asked for and to the kinds its supply kind needs
check_rows(case)               the rows of the table, in the order the kinds are needed
save_body(case)                the fields of save_certificate_check: rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_certificate_check returns and saved what save_certificate_check returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

VENDOR_ID = r"\bVEN-\d{3}\b"
AUTHOR = "Supplier Insurance and Certificate Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("valid", "expiring", "expired", "missing", "cannot tell")
PROPOSALS = (("cannot tell", "for the supplier onboarding officer, the records cannot tell"),
             ("expired", "for the supplier onboarding officer, expired certificates to renew"),
             ("missing", "for the supplier onboarding officer, missing certificates to obtain"),
             ("expiring", "for the supplier onboarding officer, certificates expiring soon"),
             (None, "for the supplier onboarding officer, every certificate in date"))
SETTLE = ("expiring", "expired", "missing", "cannot tell")
READ_KEYS = ("id", "vendor", "supply_kind", "required", "certificates", "company_date_written_out", "added_by_the_company")
WORKED_KEYS = ("rule_measures", "standings_sentence", "proposal_the_rules_give")
HEADING = "Draft certificate check. For the supplier onboarding officer. Not sent to the supplier."
COLUMNS = "| # | Certificate | What the records show | Rule | Mark |"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. An MCP tool's output can come as
    {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one plain line, "-" where it is empty, and never starting with a dash otherwise."""
    text = _plain(value)
    return text if text and not text.startswith("-") else (text.lstrip("- ") or "-")


def find_vendor_id(message):
    """The one vendor id the message names. The id is taken by one pattern from anywhere in the message, so the bare id,
    a sentence that holds it, "vendor_id: VEN-510", "vendor_id VEN-510" and the form as JSON text all give it. No id, or
    two different ids, stops the run."""
    found = sorted(set(re.findall(VENDOR_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one supplier by its vendor id, for example VEN-510. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read of the supplier's certificates, held to the supplier asked for, to the kinds its supply kind needs and to
    the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("vendor"), dict):
        raise SystemExit("The read of the supplier's certificates did not come back as one supplier. %s" % NOTHING)
    vendor = case["vendor"].get("id")
    if asked_for and vendor != asked_for:
        raise SystemExit("The message names %s and the supplier that was read is %s. %s" % (asked_for, vendor, NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (vendor, ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if not case["required"] or [m.get("item") for m in measures] != case["required"]:
        raise SystemExit("The read of %s gives the rows %s, which are not one for each kind %s needs, in its order. %s"
                         % (vendor, "; ".join(str(m.get("item")) for m in measures) or "none", case["supply_kind"], NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("rule")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words, a rule and a "
                             "sentence. %s" % (vendor, m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (vendor, case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def check_rows(case):
    """One row for each kind needed, in its order: the kind, the system's sentence whole, the rule and the standing."""
    return [{"certificate": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most four lines; the Saved line is the fifth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    vendor = case["vendor"]
    lines = ["%s %s, supply kind %s: %d certificates needed (CE-1), read on %s." % (
        vendor.get("id"), vendor.get("name"), case["supply_kind"], len(case["required"]), case["company_date_written_out"]),
        "The rows by mark: %s" % worked["standings_sentence"]]
    settle = [m for m in worked["rule_measures"] if m["standing"] in SETTLE]
    if settle:
        lines.append("To settle: " + "; ".join("%s, %s" % (m["item"], m["standing"]) for m in settle) + ".")
    else:
        lines.append("Every certificate needed is held and in date.")
    lines.append("The supplier onboarding officer decides what is asked of the supplier.")
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_certificate_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"vendor_id": case["vendor"]["id"], "rows": check_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the check that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    vendor = case["vendor"]["id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the certificate check of %s was saved. No reply was "
                         "written. %s" % (vendor, _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("vendor_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved certificate check of %s, version %s, does not hold the check that was built. No reply "
                         "was written. Read the checks saved for the supplier before relying on any of them."
                         % (vendor, draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the certificate check is saved as a draft. No supplier was asked for anything."
        % draft["version"], "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["certificate"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                         prints the body of the save
    # python step.py "a message that names VEN-510"    prints the vendor id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_vendor_id(" ".join(sys.argv[1:])))
