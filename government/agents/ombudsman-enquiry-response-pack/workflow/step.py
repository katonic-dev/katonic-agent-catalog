"""Ombudsman Enquiry Response Pack, the code steps of the workflow. Plain Python, standard library only.

The authority's case system already does the whole of this job but the writing. One read of an ombudsman enquiry gives
each part of the response pack with the system's sentence and standing: the enquiry with the date the response is due,
each stage of the complaint with the working days it took against the complaint rules, the chronology of the complaint's
file in date order, and each document the ombudsman asks for, held or not held. So code writes every row and every line
of the summary from those fields and sentences, and the workflow has no model step. Nothing in it sends the pack or
offers a remedy.

find_id(message)                    the one ombudsman enquiry id in the message
checked_read(case, asked_for)       holds the read to the ombudsman enquiry asked for, or stops
file_rows(case)                     the rows of the table, one for each part of the read, in its order
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_ombudsman_pack_draft
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_ombudsman_enquiry_pack returns and saved what save_ombudsman_pack_draft returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID = r"\bOEQ-\d{4}\b"
AUTHOR = "Ombudsman Enquiry Response Pack (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft response pack. For the complaints manager. Not sent to the ombudsman."
PART_HEADER = "Part of the pack"
SETTLE = {"records disagree": "the records disagree", "not held": "documents not held", "late": "a stage answered late"}
PROPOSALS = ((("records disagree",), "for the complaints manager, the records disagree: settle them before the pack goes to the ombudsman"), (("not held",), "for the complaints manager, documents the ombudsman asks for are not held: find them or say why before the pack goes"), (("late",), "for the complaints manager, a stage was answered outside the complaint rules' time: the covering letter should say so"))
DEFAULT = "for the complaints manager, the pack is ready to check before it goes to the ombudsman"
DECIDES = {"for the complaints manager, the records disagree: settle them before the pack goes to the ombudsman": "The complaints manager settles the dates that disagree with the service before the pack goes to the ombudsman.", "for the complaints manager, documents the ombudsman asks for are not held: find them or say why before the pack goes": "The complaints manager finds each document not held, or says why it is not held, before the pack goes.", "for the complaints manager, a stage was answered outside the complaint rules' time: the covering letter should say so": "The complaints manager checks the pack, says in the covering letter which stage was late, and sends the response.", "for the complaints manager, the pack is ready to check before it goes to the ombudsman": "The complaints manager checks the pack and sends the response to the ombudsman."}
ALL_CLEAR = "Nothing to settle before the pack goes to the ombudsman."
SAVED = "Saved: version %s of the pack draft is saved as a draft. Nothing is sent to the ombudsman and no complaint is changed."
READ_KEYS = ("id", "added_by_the_authority")
WORKED_KEYS = ("case_line", "for_whom", "parts", "sentence")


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


def find_id(message):
    """The one ombudsman enquiry id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one ombudsman enquiry by its id, for example OEQ-8101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the ombudsman enquiry, held to the ombudsman enquiry asked for and to the parts the draft is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the ombudsman enquiry did not come back as one ombudsman enquiry. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the ombudsman enquiry that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the draft is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["parts"]:
        raise SystemExit("The read of %s gives no part to write a row for. %s" % (case["id"], NOTHING))
    return case


def file_rows(case):
    """One row for each part the system gives, in its order, each with the system's sentence whole."""
    return [{"part": _cell(p["part"]), "what_the_records_show": _cell(_sentence(p["sentence"])), "source": _cell(p["source"]),
             "standing": _plain(p["standing"])} for p in case["added_by_the_authority"]["parts"]]


def proposal(case):
    """The first proposal whose standings any part has; otherwise the default."""
    standings = {p["standing"] for p in case["added_by_the_authority"]["parts"]}
    for wanted, words in PROPOSALS:
        if standings & set(wanted):
            return words
    return DEFAULT


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    settle = [p for p in worked["parts"] if p["standing"] in SETTLE]
    lines = [_sentence(worked["case_line"]), _sentence(worked["sentence"]),
             "To settle first: %s." % "; ".join("%s, %s" % (_plain(p["part"]), SETTLE[p["standing"]]) for p in settle)
             if settle else ALL_CLEAR, DECIDES[proposal(case)]]
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_ombudsman_pack_draft: the ombudsman enquiry's id, which the tool puts in the path, then each field of the body by
    itself."""
    case = _loaded(case)
    return {"enquiry_id": case["id"], "rows": file_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the pack draft of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("enquiry_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved pack draft of %s, version %s, does not hold the pack draft that was built. No reply was "
                         "written. Read the drafts on the ombudsman enquiry before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "",
                                               "| # | %s | What the records show | Source | Standing |" % PART_HEADER,
                                               "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], r["source"], r["standing"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                          prints the arguments of the save
    # py step.py "a message that names OEQ-8101"   prints the ombudsman enquiry's id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_id(" ".join(sys.argv[1:])))
