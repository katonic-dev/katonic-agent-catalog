"""People, part 10: Reference Check Summary (RK-1 to RK-5), registered on the people app.

For one reference check the system reads the offer's conditions, the employment history the application gives and the
references received, and measures each condition: two written references, one from the most recent employer, the 36
months before the offer confirmed with no stretch of more than 92 days unconfirmed, and each reference agreeing with the
application on the employer, the title and the dates within one calendar month. A gap is a condition the references do
not yet meet; a contradiction is a reference that disagrees with the application. A referee's opinions, the candidate's
name and protected fields, and a note marked as holding personal details are never read. Nothing here confirms or
withdraws an offer, contacts a referee or changes a record.
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, reg
from .people_checks import first_of
from .people_shared import add_months, draft_model, join, long_date, measure, not_held, plural, row_model, strip

RK_MARKS = ("met", "gap", "contradiction", "cannot tell", "personal data point")
RK_PROPOSALS = ("for the HR business partner, the reference conditions are met",
                "for the HR business partner, contradictions to resolve before the offer is confirmed",
                "for the recruiter, references to chase", "for the recruiter, references to complete")
RULES = ("RK-1", "RK-2", "RK-3")
LONGEST_GAP = 92  # days


def month_index(iso: str) -> int:
    return int(iso[:4]) * 12 + int(iso[5:7])


def span(a: str | None, b: str | None) -> str:
    return f"{long_date(a)} to {long_date(b)}" if a and b else "no dates given"


def summary_of(d: dict, c: dict) -> dict:
    refs, hist = c["references"], sorted(c["application_history"], key=lambda h: h["from"])
    rows, found = [], []

    def add(item, rule, standing, sentence, source, **facts):
        rows.append(measure(item, rule, standing, sentence, source, **facts))
        found.append(standing)

    written = [r for r in refs if r.get("in_writing")]
    add("RK-1 two written references", "RK-1", "met" if len(written) >= 2 else "gap",
        f"{plural(len(written), 'written reference')} received ({join(r['employer'] + ', ' + long_date(r['received_on']) for r in written)})"
        + (", at least the two the offer asks." if len(written) >= 2 else f", {2 - len(written)} short of the two the offer asks."),
        "the references", written=len(written))
    latest = hist[-1]
    from_latest = [r for r in refs if r["employer"] == latest["employer"]]
    add("RK-2 most recent employer", "RK-2", "met" if from_latest else "gap",
        f"The most recent employer the application names is {latest['employer']}, {span(latest['from'], latest['to'])}: "
        + ("a reference from it is received." if from_latest else "no reference from it is received."),
        "the application and the references", most_recent_employer=latest["employer"])
    offered = c["offer_made_on"]
    start = add_months(f"{int(offered[:4]) - 3}{offered[4:]}", 0)  # 36 months before the offer
    end = min(offered, latest["to"] or offered)
    if any(not (r.get("from") and r.get("to")) for r in refs):
        add("RK-3 the 36 months confirmed", "RK-3", "cannot tell",
            f"{join(r['id'] for r in refs if not (r.get('from') and r.get('to')))} gives no dates, so what the references "
            f"confirm from {long_date(start)} to {long_date(end)} cannot be told.", "the references")
    else:
        covered = sorted((max(r["from"], start), min(r["to"], end)) for r in refs if r["to"] >= start and r["from"] <= end)
        gaps, cursor = [], start
        for a, b in covered:
            if a > cursor:
                gaps.append((cursor, (date.fromisoformat(a) - timedelta(days=1)).isoformat()))
            cursor = max(cursor, (date.fromisoformat(b) + timedelta(days=1)).isoformat())
        if cursor <= end:
            gaps.append((cursor, end))
        long = [(a, b) for a, b in gaps if (date.fromisoformat(b) - date.fromisoformat(a)).days + 1 > LONGEST_GAP]
        head = f"From {long_date(start)}, 36 months before the offer, to {long_date(end)}: "
        if long:
            add("RK-3 the 36 months confirmed", "RK-3", "gap",
                head + "no reference confirms " + join(f"{long_date(a)} to {long_date(b)} "
                                                       f"({plural((date.fromisoformat(b) - date.fromisoformat(a)).days + 1, 'day')})"
                                                       for a, b in long) + f", more than {LONGEST_GAP} days.",
                "the application and the references", unconfirmed=[{"from": a, "to": b} for a, b in long])
        else:
            add("RK-3 the 36 months confirmed", "RK-3", "met", head + "confirmed by the references with no stretch of more "
                f"than {LONGEST_GAP} days unconfirmed.", "the application and the references")
    for r in refs:
        item = f"RK-4 reference from {r['employer']}"
        app = next((h for h in hist if h["employer"] == r["employer"]), None)
        if app is None:
            add(item, "RK-4", "contradiction", f"{r['id']} names {r['employer']}, an employer the application does not name.",
                "the reference and the application")
            continue
        if not (r.get("from") and r.get("to")):
            add(item, "RK-4", "cannot tell", f"{r['id']} confirms the title {r['title']} and gives no dates; the application "
                                             f"gives {span(app['from'], app['to'])}: the dates cannot be told.",
                "the reference and the application")
            continue
        off = []
        if r["title"] != app["title"]:
            off.append(f"the title: by the application, {app['title']}; by {r['id']}, {r['title']}")
        for end_name, key in (("start", "from"), ("end", "to")):
            apart = abs(month_index(r[key]) - month_index(app[key]))
            if apart > 1:
                off.append(f"the {end_name}: by the application, {long_date(app[key])}; by {r['id']}, {long_date(r[key])}, "
                           f"{apart} months apart")
        if off:
            add(item, "RK-4", "contradiction", f"{r['id']}, {r['referee_role']} at {r['employer']}, disagrees with the "
                                               f"application on {'; and on '.join(off)}. Neither is chosen.",
                "the reference and the application")
        else:
            near = [k for k in ("from", "to") if r[k] != app[k]]
            add(item, "RK-4", "met", f"{r['id']}, {r['referee_role']} at {r['employer']}: {r['title']}, "
                                     f"{span(r['from'], r['to'])}, as the application gives it"
                + (f" ({join('the ' + ('start' if k == 'from' else 'end') + ' ' + long_date(app[k]) + ' by the application' for k in near)}, "
                   "one month apart, which agrees)." if near else "."), "the reference and the application")
    withheld = sum(1 for x in c.get("notes", []) if x.get("personal_details"))
    if withheld:
        rows.append(measure("Note on the reference check", "personal data", "personal data point",
                            f"{plural(withheld, 'note')} withheld by the system as holding personal details, and not used.",
                            "the reference check"))
    proposal = first_of(found, [("contradiction", RK_PROPOSALS[1]), ("gap", RK_PROPOSALS[2]), ("cannot tell", RK_PROPOSALS[3])],
                        RK_PROPOSALS[0])
    sentence = (f"Reference check {c['id']}: the offer of {long_date(offered)} for {c['position_title']}, {c['grade']}, "
                f"{c['entity_id']}, with {plural(len(refs), 'reference')} received; the candidate's name and protected fields "
                "are not in the read.")
    return {"rows": rows, "proposal": proposal, "notes_withheld": withheld, "case_sentence": sentence}


RK_ROW = row_model("ReferenceCheckRow", "condition", "The condition, for example RK-2 most recent employer, or Note on the "
                   "reference check. Never a hyphen.", "what_the_records_show", "source",
                   "The record the row rests on (the references, the application). A hyphen when there is none.", RK_MARKS)
RK_DRAFT = draft_model("ReferenceCheckSummary", RK_ROW, RK_PROPOSALS,
                       "RK-1 to RK-3 a row each, then an RK-4 row for each reference received, then a personal data point "
                       "row for a withheld note.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def check_or_404(cid: str) -> dict:
        key = cid.strip().upper()
        c = d().get("pp_reference_checks", {}).get(key)
        if c is None:
            raise not_held("reference check", key, "Nothing else was looked up and nothing was saved.")
        return c

    @reg(app, "get", "/reference-checks/{check_id}/summary", "get_reference_check_summary",
         "Get a reference check with each offer condition measured",
         "Read one reference check whole, in one call: the offer's date, position, grade and entity, its conditions, the "
         "employment history the application gives (employer, title, first and last day) and each reference received "
         "(employer, the referee's role, the title and the dates it confirms, when it was received and whether in "
         "writing). A referee's opinions, the candidate's name and protected fields, and notes are never in the read; the "
         "count withheld is given. Under added_by_the_company: the case sentence and rule_measures, RK-1 to RK-3 a row "
         "each, then an RK-4 row for each reference, then a personal data point row for a withheld note. Each row has a "
         "standing (met, gap, contradiction, cannot tell, personal data point), a sentence with the dates, the source and "
         "the facts. A start or an end one calendar month apart agrees; a stretch of more than 92 days unconfirmed is a "
         "gap. Then proposal_the_rules_give. It confirms no offer, contacts no referee and changes no record. An id not "
         "held answers 404.")
    def get_reference_check_summary(check_id: str = Path(..., description="The reference check's id, for example RFC-5401.")):
        c = check_or_404(check_id)
        r = summary_of(d(), c)
        return {**strip(c, "notes", "summary_drafts"), "notes_withheld": r["notes_withheld"],
                "rules": list(d().get("pp_reference_rules", {}).values()),
                "drafts_on_file": {"reference_check_summaries": len(c.get("summary_drafts", []))},
                "added_by_the_company": {"case_sentence": r["case_sentence"], "rule_measures": r["rows"],
                                         "proposal_the_rules_give": r["proposal"],
                                         "note": "The HR business partner confirms the offer, and the recruiter chases a "
                                                 "reference. The system names the records only."}}

    @reg(app, "get", "/reference-checks/{check_id}/summaries", "list_reference_check_summaries",
         "List the reference check summaries saved on a check",
         "Read every reference check summary saved on one check, oldest first, each with its version number, who wrote it "
         "and when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so. An "
         "id not held answers 404.")
    def list_reference_check_summaries(check_id: str = Path(..., description="The reference check's id, for example RFC-5401.")):
        c = check_or_404(check_id)
        items = c.get("summary_drafts", [])
        return {"count": len(items), "items": items, "check_id": c["id"],
                "sentence": f"{plural(len(items), 'summary', 'summaries')} saved on {c['id']}." if items
                else f"No summary is saved on {c['id']}."}

    @reg(app, "post", "/reference-checks/{check_id}/summaries", "save_reference_check_summary",
         "Save a reference check summary for the HR business partner (draft)",
         "Save the summary of one reference check: the rows (condition, what the records show, the source, and a mark: "
         + ", ".join(RK_MARKS) + "), the proposal (" + "; ".join(RK_PROPOSALS) + ") and an optional summary. This is a "
         "draft: kept on the check with who wrote it, a time and a version number, earlier versions kept. It confirms no "
         "offer and changes no record. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
         "words above or no row is sent; 404 for a check not held.")
    def save_reference_check_summary(body: RK_DRAFT, check_id: str = Path(..., description="The reference check's id.")):  # type: ignore[valid-type]
        c = check_or_404(check_id)
        v = st.add_draft(c, "summary_drafts", {"check_id": c["id"], "rows": [r.model_dump() for r in body.rows],
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "check_id": c["id"], "draft": v,
                "message": f"Summary version {v['version']} is saved on {c['id']}. No offer was confirmed and no record "
                           "was changed."}


__all__ = ["register", "summary_of", "RK_MARKS", "RK_PROPOSALS"]
