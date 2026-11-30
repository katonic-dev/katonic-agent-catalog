"""New Connection Application Check, the code steps of the workflow. Plain Python, standard library only.

The utility's network system already does the whole of this job but the writing. One read of the connection
application gives the application as received and what the system worked out: the date received written out, the
supplying transformer from the network model with its rating, peak load and headroom and a sentence, every usage point
the model holds at the same address with its service and whether it is registered for life support, and one measure
for each checklist item, CL-1 to CL-6, with its title, a standing, a sentence and a source. So code writes every row of
the check and every line of the summary from those fields and sentences, and the workflow has no model step.

find_application_id(message)  the one connection application id in the message
checked_read(case, asked_for) holds the read to the application asked for, or stops
check_rows(case)              the rows of the check: one for each item, and one for each usage point registered for life support
proposal(case)                the proposal, from the standings of the items
save_body(case)               the body of save_connection_check: rows, proposal, summary, author
render_reply(case, saved)     the reply, in the shape the agent's instructions set

case is what get_connection_application returns and saved what save_connection_check returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

APPLICATION_ID = r"\bNC-\d{4}\b"
AUTHOR = "New Connection Application Check (workflow form)"
NOTHING = "Nothing was checked or saved."
COMPLETE = "for the connections engineer, complete"
STUDY = "for the connections engineer, a network study is needed"
BACK = "back to the applicant"
MARKS = ("met", "not met", "not stated", "disagree")
ITEMS = ("CL-1", "CL-2", "CL-3", "CL-4", "CL-5", "CL-6")
LIFE_SUPPORT = "Registered for life support"
READ_KEYS = ("id", "status", "applicant", "premises_kind", "address", "load_kva", "added_by_the_utility")
WORKED_KEYS = ("received_written_out", "transformer_sentence", "usage_points_at_the_address", "checklist_measures",
               "standing_by_item", "standings_sentence")
MEASURE_KEYS = ("checklist_item", "title", "kind", "standing", "sentence", "source")
DECIDES = "The connections engineer decides on the application, and any charge is quoted by the utility."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_application_id(message):
    """The one connection application the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(APPLICATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one connection application by its id, for example NC-8101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the application, held to the application asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the connection application did not come back as one application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_utility"]
    measures = worked["checklist_measures"]
    if tuple(m.get("checklist_item") for m in measures) != ITEMS:
        raise SystemExit("The read of %s does not give one measure for each item of the checklist, CL-1 to CL-6, in order. %s"
                         % (case["id"], NOTHING))
    for m in measures:
        lacks = [k for k in MEASURE_KEYS if not m.get(k)]
        if lacks or m["standing"] not in MARKS or worked["standing_by_item"].get(m["checklist_item"]) != m["standing"]:
            raise SystemExit("The read gives %s of %s no measure the check can use. %s" % (m["checklist_item"], case["id"], NOTHING))
    return case


def _row(check, shows, source, mark):
    return {"check": _plain(check), "what_the_application_shows": _plain(shows) or "-", "source": _plain(source) or "-", "mark": mark}


def _life_support(case):
    return [u for u in case["added_by_the_utility"]["usage_points_at_the_address"] if u.get("life_support_registered")]


def check_rows(case, titled=False):
    """Every row, in the order of the checklist, with a row of its own after CL-6 for each usage point registered for life
    support. With titled, the Check cell gives the item's id and its title, as the table shows it; without, the item's
    id alone, as the save takes it."""
    rows = []
    for m in case["added_by_the_utility"]["checklist_measures"]:
        check = "%s, %s" % (m["checklist_item"], m["title"]) if titled else m["checklist_item"]
        rows.append(_row(check, m["sentence"], m["source"], m["standing"]))
        if m["checklist_item"] == "CL-6":
            for u in _life_support(case):
                rows.append(_row(LIFE_SUPPORT, "%s, the %s usage point at %s, is registered for life support." % (u["id"], u["service"], u["premises"]),
                                 u["id"], m["standing"]))
    return rows


def proposal(case):
    """Every item met: complete. A document not met, an item not stated or in disagreement: back to the applicant.
    Otherwise only the load does not fit the headroom: a network study."""
    measures = case["added_by_the_utility"]["checklist_measures"]
    if all(m["standing"] == "met" for m in measures):
        return COMPLETE
    if any(m["standing"] in ("not stated", "disagree") or (m["standing"] == "not met" and m["kind"] == "document") for m in measures):
        return BACK
    return STUDY


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    load = "%s kVA asked" % case["load_kva"] if case.get("load_kva") is not None else "the load asked is not stated"
    lines = ["%s, %s, %s %s at %s, received %s, %s. Status: %s." % (
        case["id"], case["applicant"], "an" if case["premises_kind"][:1] in "aeiou" else "a", case["premises_kind"], case["address"],
        worked["received_written_out"], load, str(case["status"]).replace("_", " "))]
    lines.append(worked["transformer_sentence"])
    open_items = [m for m in worked["checklist_measures"] if m["standing"] != "met"]
    lines.append(" ".join("%s %s: %s" % (m["checklist_item"], "is in disagreement" if m["standing"] == "disagree" else "is " + m["standing"],
                                         m["sentence"]) for m in open_items) if open_items else "Every checklist item is met.")
    ups = worked["usage_points_at_the_address"]
    lines.append("The network model holds at the address: " + "; ".join(
        "%s (%s)%s" % (u["id"], u["service"], ", registered for life support" if u.get("life_support_registered") else "") for u in ups) + "."
        if ups else "The network model holds no usage point at the address.")
    settle = {COMPLETE: "", STUDY: " The load over the headroom needs a network study: %s.",
              BACK: " What is not met, not stated or in disagreement is settled with the applicant: %s."}[proposal(case)]
    lines.append(DECIDES + (settle % _join([m["checklist_item"] for m in open_items]) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_connection_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"application_id": case["id"], "rows": check_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the check that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The network system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks on the application before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the check is saved as a draft. The application is unchanged." % draft["version"],
        "", "Draft connection check. For the connections engineer. Not issued.", "",
        "| # | Check | What the application shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_application_shows"], r["source"], r["mark"])
            for n, r in enumerate(check_rows(case, True), start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names NC-8101"     prints the application id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))
