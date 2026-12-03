"""Vessel Call Readiness, the code steps of the workflow. Plain Python, standard library only.

The operator's terminal system already does the whole of this job but the writing. One read of a vessel call's
readiness gives the call as booked with its pre-arrival notice, documents, dangerous goods manifest and stowage plan, the
vessel, the line and the berth from the register, and one measure for each berth and call rule BR-1 to BR-9 and for each
container the manifest lists, each with a standing in the words of the marks and a sentence. So code writes every row
of the check and every line of the summary from those fields and sentences, and the workflow has no model step.

find_call_id(message)           the one vessel call id in the message, in any shape the platform sends it
checked_read(case, asked_for)   holds the read to the call asked for and to the parts the check is written from
readiness_rows(case)            the rows of the table: BR-1 to BR-9, then each container of the manifest, in the system's order
save_body(case)                 the fields of save_vessel_call_readiness: rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_vessel_call_readiness returns and saved what save_vessel_call_readiness returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CALL_ID = r"\bVC-\d{4}\b"
AUTHOR = "Vessel Call Readiness (workflow form)"
NOTHING = "Nothing was checked or saved."
HEADING = "Draft vessel call readiness check. For the harbour master's office. Not issued."
MARKS = ("met", "not met", "does not apply", "disagree", "rules silent", "safety point")
ALL_MET = "for the harbour master's office, every rule met"
DOCUMENTS = "back to the shipping line for documents"
NOT_MET = "for the harbour master's office, a rule not met"
DISAGREE = "for the harbour master's office, the records disagree"
SILENT = "for the harbour master's office, the rules do not cover it"
RULES = ("BR-1", "BR-2", "BR-3", "BR-4", "BR-5", "BR-6", "BR-7", "BR-8", "BR-9")
READ_KEYS = ("id", "vessel_id", "line_id", "berth_id", "previous_port", "added_by_the_operator")
WORKED_KEYS = ("vessel", "line", "berth", "window_written_out", "notice_received_written_out", "rule_measures",
               "proposal_the_rules_give")
MEASURE_KEYS = ("rule", "standing", "sentence", "source")
TOLD = ("not met", "disagree", "rules silent")
TO_SETTLE = ("disagree", "rules silent")
ALL_WELL = "Every rule is met or does not apply."
DECIDES = "The harbour master's office clears the vessel and allocates the berth."
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value, key):
    """A step's output as a Python value. Some steps hand it on as JSON text, and some wrap it in an envelope whose text
    holds the JSON: that is unwrapped until a dict that has key is found."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return value
    if isinstance(value, dict) and key not in value:
        for name in TEXT_KEYS:
            if isinstance(value.get(name), str):
                inner = _loaded(value[name], key)
                if isinstance(inner, dict) and key in inner:
                    return inner
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one line, never empty and never starting with a dash unless it is the dash of an empty cell."""
    text = _plain(value).lstrip("-").strip()
    return text or "-"


def find_call_id(message):
    """The one vessel call id the message names. The id is taken by one pattern from anywhere in the message, so a bare
    id, a sentence, "call_id: VC-5101", "call_id VC-5101" and the form as JSON all give it. The same id given twice is
    one id. No id, or two different ids, stops the run."""
    found = sorted(set(x.upper() for x in re.findall(CALL_ID, str(message or ""), re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one vessel call by its id, for example VC-5101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_operator"]["rule_measures"]


def _rules(case):
    """The measures of the nine rules, without the rows of the manifest's containers."""
    return [m for m in _measures(case) if m["standing"] != "safety point"]


def proposal_of(case):
    """The first that holds: rules silent; disagree; BR-1 to BR-4 or BR-9 not met; BR-5 to BR-8 not met; otherwise
    every rule met. A row marked does not apply or safety point changes nothing here."""
    standing = {m["rule"]: m["standing"] for m in _rules(case)}
    if "rules silent" in standing.values():
        return SILENT
    if "disagree" in standing.values():
        return DISAGREE
    if [r for r in ("BR-1", "BR-2", "BR-3", "BR-4", "BR-9") if standing.get(r) == "not met"]:
        return NOT_MET
    if [r for r in ("BR-5", "BR-6", "BR-7", "BR-8") if standing.get(r) == "not met"]:
        return DOCUMENTS
    return ALL_MET


def checked_read(case, asked_for=""):
    """The read of the call, held to the call asked for and to the parts the check is written from."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit(_plain(case["detail"]))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the vessel call did not come back as one call. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the call that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS or (m["standing"] == "safety point"
                                                                                         and not m.get("item")):
            raise SystemExit("The read of %s gives a measure the check cannot be written from: %s. %s"
                             % (case["id"], _plain(json.dumps(m)), NOTHING))
    rules = [m["rule"] for m in measures if m["standing"] != "safety point"]
    containers = [m for m in measures if m["standing"] == "safety point"]
    if rules != list(RULES) or measures[:9] != _rules(case):
        raise SystemExit("The read of %s does not give the rules BR-1 to BR-9 in order, then the manifest's containers. %s"
                         % (case["id"], NOTHING))
    if len(set(m["item"] for m in containers)) != len(containers):
        raise SystemExit("The read of %s gives a container of the manifest twice. %s" % (case["id"], NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(case) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (case["id"], given, proposal_of(case), NOTHING))
    return case


def readiness_rows(case):
    """One row for each measure the system gives, in its order: the rule, or for a container of the manifest its number,
    the system's sentence, the source, the mark."""
    return [{"rule": _cell(m["item"] if m["standing"] == "safety point" else m["rule"]), "what_the_call_shows": _cell(m["sentence"]),
             "source": _cell(m["source"]), "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_operator"]
    vessel, berth = worked["vessel"], worked["berth"]
    port = ("from %s" % case["previous_port"]) if case["previous_port"] else "no previous port"
    lines = ["%s: vessel %s %s; line %s; berth %s %s; window %s; %s; the notice received on %s." % (
        case["id"], vessel["id"], vessel["name"], worked["line"], berth["id"], berth["name"], worked["window_written_out"], port,
        worked["notice_received_written_out"])]
    shown = [m for m in _rules(case) if m["standing"] in TOLD]
    lines.append(" ".join("%s, %s: %s" % (m["rule"], m["standing"], m["sentence"]) for m in shown) if shown else ALL_WELL)
    containers = [m for m in _measures(case) if m["standing"] == "safety point"]
    if containers:
        lines.append("Dangerous goods on the manifest: %s." % "; ".join(
            "%s (%s), declaration %s" % (m["item"], (m.get("facts") or {}).get("dangerous_goods_class") or "class not given",
                                         (m.get("facts") or {}).get("declaration_id") or "none held") for m in containers))
    settle = [m for m in _rules(case) if m["standing"] in TO_SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join("%s, %s" % (m["rule"], m["standing"]) for m in settle)
                            if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_vessel_call_readiness, each given to the Tool step as its own argument."""
    case = _loaded(case, "id")
    return {"call_id": case["id"], "rows": readiness_rows(case), "proposal": proposal_of(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case, "id"), _loaded(saved, "applied")
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The terminal system did not say that the readiness check of %s was saved: %s. No reply was written."
                         % (case["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in ("call_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved readiness check of %s, version %s, does not hold the check that was built. No reply was "
                         "written. Read the readiness checks saved on the call before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the readiness check is saved as a draft. The call and the berth plan are unchanged." % draft["version"],
        "", HEADING, "", "| # | Rule | What the call shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_call_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names VC-5101"     prints the call id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_call_id(" ".join(sys.argv[1:])))
