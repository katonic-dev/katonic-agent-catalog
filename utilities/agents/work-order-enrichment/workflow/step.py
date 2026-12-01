"""Work Order Enrichment, the code steps of the workflow. Plain Python, standard library only.

The utility's assets system already does the whole of this job but the writing. One read of the work order gives the
asset and where it is held, with its record, or the sentence that no register holds it; the earlier work orders on the
same asset with the crew's notes; the crew with its skills and the skills it lacks; each material with the stock at the
crew's depot, the stock at each depot and the shortfall; the switching plan, or the sentence that one is needed and none
is named; the outage it came from, with a sentence; and the points worked out, each with a standing in the words of the
summary's marks and a sentence. So code writes every row of the table and every line of the summary from those fields
and sentences, and the workflow has no model step.

find_work_order_id(message)       the one work order id in the message
checked_read(case, asked_for)     holds the read to the work order asked for and to the parts the summary is written
                                  from, or stops
summary_rows(case)                the rows of the table, one for each point, in the system's order
save_body(case)                   the body of save_work_order_summary: rows, proposal, summary, author
render_reply(case, saved)         the reply, in the shape the agent's instructions set

case is what get_work_order returns and saved what save_work_order_summary returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

WORK_ORDER_ID = r"\bWO-\d{4}\b"
AUTHOR = "Work Order Enrichment (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("ready", "not met", "not stated", "worth a look", "disagree")
READY = "for the planner, ready to schedule"
SETTLE = "for the planner, a point to settle first"
BACK = "back to the requester"
READ_KEYS = ("id", "status", "work", "asset_id", "crew_id", "depot", "priority", "raised_by", "added_by_the_utility")
WORKED_KEYS = ("raised_written_out", "asset", "earlier_work_orders_on_the_asset", "crew", "materials", "switching_plan", "outage",
               "points_worked_out", "points_sentence")
FINDINGS = {"the asset": "The asset", "crew skills": "Crew skills", "materials": "Materials", "switching plan": "Switching plan",
            "earlier work orders": "Earlier work orders"}
DECIDES = "The planner schedules the work, assigns the crew and orders stock."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def find_work_order_id(message):
    """The one work order id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(WORK_ORDER_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one work order by its id, for example WO-9001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the work order, held to the work order asked for and to the parts the summary is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the work order did not come back as one work order. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the work order that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the summary is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    points = case["added_by_the_utility"]["points_worked_out"]
    if not points:
        raise SystemExit("The read of %s gives no point worked out. %s" % (case["id"], NOTHING))
    odd = [p.get("finding") or "-" for p in points if p.get("standing") not in MARKS or not p.get("sentence")]
    if odd:
        raise SystemExit("The read of %s gives a point with no sentence or a standing that is not one of the five marks: %s. %s"
                         % (case["id"], ", ".join(odd), NOTHING))
    return case


def _asset_row(case, point):
    asset = case["added_by_the_utility"]["asset"]
    rec, shows = asset.get("record") or {}, []
    if asset.get("held") and asset.get("held_in") == "the asset register":
        parts = [x for x in (rec.get("material"), "%s m" % rec["height_m"] if rec.get("height_m") else None,
                             "installed %s" % rec["year_installed"] if rec.get("year_installed") else None,
                             "at %s" % rec["place"] if rec.get("place") else None) if x]
        if parts:
            shows.append(", ".join(parts))
        if rec.get("condition_note"):
            shows.append("the register's note: " + rec["condition_note"])
    elif asset.get("held"):
        kind = asset.get("kind") or rec.get("kind") or "equipment"
        shows.append("%s at %s" % (kind, rec["place"]) if rec.get("place") else kind)
    record = (" Record: " + "; ".join(shows)) if shows else ""
    return point["sentence"] + record + ("" if not shows or record.endswith(".") else "."),         "%s; %s" % (asset.get("id") or case["asset_id"], case["id"])


def _crew_row(case, point):
    crew = case["added_by_the_utility"]["crew"]
    lacks = crew.get("skills_the_crew_lacks") or []
    shows = point["sentence"] + (" Skills the crew lacks: %s." % ", ".join(lacks) if lacks else " The crew lacks no skill the work needs.")
    return shows, (crew.get("crew") or {}).get("id") or case["crew_id"]


def _materials_row(case, point):
    materials = case["added_by_the_utility"]["materials"]
    shows = point["sentence"]
    for m in [m for m in materials.get("materials") or [] if m.get("shortfall")]:
        stock = ", ".join("%s %s" % (depot, n) for depot, n in (m.get("stock_by_depot") or {}).items())
        shows += " Stock of %s at each depot: %s; stock at another depot is not counted for the %s depot." % (
            m["material_id"], stock, m.get("depot") or case["depot"])
    ids = [m["material_id"] for m in materials.get("materials") or []]
    return shows, "; ".join(ids) or case["id"]


def _plan_row(case, point):
    plan = case["added_by_the_utility"]["switching_plan"].get("switching_plan")
    return point["sentence"], (plan or {}).get("id") or case["id"]


def _earlier_row(case, point):
    earlier = case["added_by_the_utility"]["earlier_work_orders_on_the_asset"]
    notes = "; ".join("%s: %s" % (w["id"], w["crew_note"].rstrip(".")) for w in earlier if w.get("crew_note"))
    return point["sentence"] + (" Crew's notes: " + notes + "." if notes else ""), "; ".join(w["id"] for w in earlier) or case["id"]


def summary_rows(case):
    """One row for each point the system worked out, in its order, with the system's standing as the mark."""
    write = {"the asset": _asset_row, "crew skills": _crew_row, "materials": _materials_row, "switching plan": _plan_row,
             "earlier work orders": _earlier_row}
    rows = []
    for n, p in enumerate(case["added_by_the_utility"]["points_worked_out"], start=1):
        key = p["finding"]
        shows, source = write[key](case, p) if key in write else (p["sentence"], case["id"])
        rows.append({"number": n, "finding": FINDINGS.get(key, _plain(key)[:1].upper() + _plain(key)[1:]),
                     "what_the_record_shows": _plain(shows), "source": _plain(source) or "-", "mark": p["standing"]})
    return rows


def proposal(rows):
    marks = {r["mark"] for r in rows}
    if "disagree" in marks:
        return BACK
    return SETTLE if marks - {"ready"} else READY


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    crew = (worked["crew"] or {}).get("crew") or {}
    lines = ["%s: %s, %s, %s priority, raised %s by %s; asset %s; crew %s%s, %s depot." % (
        case["id"], case["work"], case["status"], case["priority"], worked["raised_written_out"], case["raised_by"], case["asset_id"],
        case["crew_id"], " " + crew["name"] if crew.get("name") else "", case["depot"]),
        worked["outage"]["sentence"]]
    open_points = [p for p in worked["points_worked_out"] if p["standing"] != "ready"]
    lines.append(" ".join([worked["points_sentence"]] + [p["sentence"] for p in open_points]))
    against = [p["finding"] for p in open_points if p["standing"] == "disagree"]
    if against:
        lines.append(DECIDES + " The work order goes back to the requester first, on %s." % _and(against))
    elif open_points:
        lines.append(DECIDES + " To settle first: %s." % _and([p["finding"] for p in open_points]))
    else:
        lines.append(DECIDES)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_work_order_summary, each given to the Tool step as its own argument."""
    case = _loaded(case)
    rows = summary_rows(case)
    return {"work_order_id": case["id"], "rows": rows, "proposal": proposal(rows), "summary": "\n".join(summary_lines(case)),
            "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the summary that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The assets system did not say that the summary of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", (saved or {}).get("detail", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved summary of %s, version %s, does not hold the summary that was built. No reply was written. "
                         "Read the summaries saved on the work order before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the summary is saved as a draft. The work order is unchanged." % draft["version"],
        "", "Draft work order summary. For the planner. Not issued.", "",
        "| # | Finding | What the record shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (r["number"], r["finding"], r["what_the_record_shows"], r["source"], r["mark"])
            for r in body["rows"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names WO-9001"    prints the work order id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_work_order_id(" ".join(sys.argv[1:])))
