"""People, part 1: requisitions (Job Requisition Check, RQ-1 to RQ-7), candidates (Candidate Screening Summary, SC-1 to
SC-6) and offers (Offer Letter Check, OF-1 to OF-9, with the send for the HR business partner), registered on the people
app.

The system works out every figure: the range against the band under each grade given, the yearly cost against the
approver's limit, the remaining headcount, each criterion against RQ-6's list, the months of experience under each record,
the panel's average per criterion against the expected rating and when that rating was recorded, the position in band,
the notice end and earliest start under each notice record, and the accept by date. A candidate's protected fields and the
panel's notes never leave the system. Each check is saved as a draft; the send of an offer letter is a change for the HR
business partner, made only after approval.
"""

from __future__ import annotations

from datetime import date

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, reg
from ..seed_common import is_working_day, whole_months_between
from ..seed_registry import approver_limit, covers, employee_of, entity_of, named
from ..store import now_iso
from .payables_shared import NeededText, looked_for, names_nobody
from .people_shared import (ShownText, add_working_days, day_after, draft_model, first_that_applies, grade_row, long_date, long_time,
                            measure, next_working_day_after, not_held, one_decimal, plural, position_facts, position_info,
                            row_model, strip, weeks_after, who, whole)

DRAFT_FIELDS = {"requisition": "check_drafts", "candidate": "screening_drafts", "offer": "check_drafts"}

# ------------------------------------------------------------------ RQ-6's list
AGE_WORDS = {"age", "aged", "ages", "young", "younger", "older", "youthful"}
TRAITS = [  # (what the list names, words that match it)
    ("age", AGE_WORDS | {"born"}),
    ("year of leaving school", {"school-leaver", "schoolleaver"}),
    ("sex", {"male", "female", "man", "men", "woman", "women", "sex", "gender", "he", "she"}),
    ("marital or family status", {"married", "single", "marital", "children", "childless", "family"}),
    ("pregnancy", {"pregnant", "pregnancy", "maternity"}),
    ("religion", {"religion", "religious", "faith", "church"}),
    ("race", {"race", "racial", "ethnic", "ethnicity"}),
    ("nationality", {"nationality", "national", "nationals", "citizen", "citizenship", "native"}),
    ("disability or health", {"disability", "disabled", "health", "healthy", "able-bodied"}),
]


def rq6_matches(text: str) -> list[str]:
    """The words of RQ-6's list a criterion matches, in the list's order. 'Right to work' is never nationality."""
    low = text.lower()
    ws = [w.strip(".,;:()\"'") for w in low.replace("/", " ").split()]
    out = []
    for _, words_ in TRAITS:
        out += [w for w in ws if w in words_ and w not in out]
    if any(w in AGE_WORDS for w in ws) and "between" in ws and sum(w.isdigit() for w in ws) >= 2:
        out.append("age range")
    if "year of birth" in low and "year of birth" not in out:
        out.append("year of birth")
    if ("left school" in low or "leaving school" in low) and "year of leaving school" not in out:
        out.append("year of leaving school")
    if "right to work" in low:
        out = [w for w in out if w not in ("nationality", "national", "citizen", "citizenship")]
    return out


# ------------------------------------------------------------------ Job Requisition Check
RQ_MARKS = ("met", "not met", "does not apply", "disagree", "rules silent", "fairness point", "control point")
RQ_PROPOSALS = ("for the HR business partner, every rule met", "back to the hiring manager to correct the requisition",
                "for the HR business partner, a rule not met", "for the HR business partner, the records disagree",
                "for the HR business partner, the rules do not cover it")


def band_text(d, grade):
    g = grade_row(d, grade)
    return f"{grade} ({whole(g['band_minimum'])} to {whole(g['band_maximum'])})" if g else f"{grade} (no band held)"


def range_against_band(d, grade, lo, hi, label="the range"):
    g = grade_row(d, grade)
    if not g:
        return {"grade": grade, "inside": None}, f"The grade table holds no band for {grade}."
    bottom, top = lo - g["band_minimum"], g["band_maximum"] - hi
    parts = [("the bottom exactly on the band's minimum, which is inside" if bottom == 0 else
              f"the bottom {whole(bottom)} above the minimum" if bottom > 0 else f"the bottom {whole(-bottom)} under the minimum"),
             ("the top exactly on the band's maximum, which is inside" if top == 0 else
              f"the top {whole(top)} under the maximum" if top > 0 else f"the top {whole(-top)} over the maximum")]
    facts = {"grade": grade, "band_minimum": g["band_minimum"], "band_maximum": g["band_maximum"],
             "bottom_above_the_minimum": bottom, "top_under_the_maximum": top, "inside": bottom >= 0 and top >= 0}
    return facts, (f"{label} {whole(lo)} to {whole(hi)} against the {band_text(d, grade)} band: {parts[0]}; {parts[1]}")


def requisition_check(d: dict, req: dict, today: str) -> dict:
    rows, marks = [], []
    pid, cc, ent = req["position_id"], req["cost_centre_id"], req["entity_id"]
    pos = position_info(d, pid, today)
    budget = d.get("pp_headcount_budgets", {}).get(f"HCB-{cc}")
    reason = req["reason"]
    add = lambda m: (rows.append(m), marks.append((m["rule"], m["standing"])))  # noqa: E731
    # RQ-1
    if pos is None:
        add(measure("RQ-1 position", "RQ-1", "not met", f"{pid} is not held on the register.", "the register"))
    else:
        title = f"{pid} {pos['title']}"
        place = pos["entity_id"] == ent and pos["cost_centre_id"] == cc
        counted = bool(budget) and pid in budget.get("new_positions_counted", [])
        last = (f"; its last holder, {named(d, pos['last_holder_id'])}, left on {long_date(pos['holder_left_on'])}"
                if pos["last_holder_id"] else "")
        facts = {"position": pid, "entity_on_the_register": pos["entity_id"], "cost_centre_on_the_register":
                 pos["cost_centre_id"], "holder": pos["holder_id"], "holder_leaving_date": pos["holder_leaving_date"],
                 "last_holder": pos["last_holder_id"], "new_position_counted_in_the_budget": counted}
        if not place:
            add(measure("RQ-1 position", "RQ-1", "not met",
                        f"{title} is held on the register in {pos['entity_id']} and {pos['cost_centre_id']}, not in the "
                        f"requisition's {ent} and {cc}.", "the register", **facts))
        elif pos["holder_id"] is None:
            add(measure("RQ-1 position", "RQ-1", "met",
                        f"{title} is held on the register in {ent} and {cc} with no holder{last}"
                        + (f"; a new position the headcount budget of {cc} counts." if counted else "."), "the register",
                        **facts))
        elif pos["holder_leaving_date"]:
            add(measure("RQ-1 position", "RQ-1", "met",
                        f"{title} is held on the register in {ent} and {cc}; its holder, {named(d, pos['holder_id'])}, has "
                        f"a leaving date of {long_date(pos['holder_leaving_date'])}.", "the register and the people system",
                        **facts))
        elif pos["holder_leave_category"]:
            add(measure("RQ-1 position", "RQ-1", "rules silent",
                        f"{title} is held on the register in {ent} and {cc}; its holder, {named(d, pos['holder_id'])}, is "
                        f"on leave (the people system's category: \"{pos['holder_leave_category']}\") with no leaving date. "
                        "RQ-1 names a vacant seat, a holder leaving or a new seat, and a cover for a holder on leave is none "
                        "of these: the rules hold nothing on it.", "the register and the people system", **facts))
        else:
            add(measure("RQ-1 position", "RQ-1", "not met",
                        f"{title} has a holder, {named(d, pos['holder_id'])}, with no leaving date recorded, and is not a "
                        "new position the headcount budget counts.", "the register", **facts))
    # RQ-2
    lo, hi = req["range_bottom"], req["range_top"]
    reg_grade = (pos or {}).get("grade")
    f_req, t_req = range_against_band(d, req["grade"], lo, hi, "The range")
    if reg_grade and reg_grade != req["grade"]:
        f_reg, t_reg = range_against_band(d, reg_grade, lo, hi, "the range")
        same = f_req["inside"] == f_reg["inside"]
        add(measure("RQ-2 salary range", "RQ-2", ("met" if f_req["inside"] else "not met") if same else "disagree",
                    f"By the requisition's grade {req['grade']}: {t_req[0].lower()}{t_req[1:]}, "
                    f"{'inside' if f_req['inside'] else 'outside'}. By the register's grade {reg_grade} for {pid}: "
                    f"{t_reg}, {'inside' if f_reg['inside'] else 'outside'}. Neither is chosen.",
                    "the requisition and the register", by_the_requisition=f_req, by_the_register=f_reg))
    else:
        add(measure("RQ-2 salary range", "RQ-2", "met" if f_req["inside"] else "not met", t_req + ".", "the grade table",
                    **f_req))
    # RQ-3
    cost = hi * req["positions_asked"]
    lim = approver_limit(d, req["approver_id"], "requisitions")
    ok = covers(lim, cost)
    margin = (lim["up_to"] or 0) - cost
    lim_text = (f"{named(d, req['approver_id'])}'s {lim['limit_id']} for requisitions, {whole(lim['up_to'])}"
                if lim["limit_id"] else f"{named(d, req['approver_id'])}, who holds no limit for requisitions")
    add(measure("RQ-3 approver's limit", "RQ-3", "met" if ok else "not met",
                f"Yearly cost {whole(cost)} (the top of the range, {whole(hi)}, times {plural(req['positions_asked'], 'position')}) "
                f"against {lim_text}: " + ("exactly on the limit, which is within it." if ok and margin == 0 else
                                           f"{whole(margin)} under." if ok else
                                           f"{whole(-margin)} over." if lim["limit_id"] else "not covered."),
                "the approval matrix", yearly_cost=cost, limit_id=lim["limit_id"], limit=lim["up_to"],
                margin=margin if lim["limit_id"] else None))
    # RQ-4
    same = req["approver_id"] == req["requester_id"]
    add(measure("RQ-4 approver and requester", "RQ-4", "not met" if same else "met",
                (f"The requester and the approver named are the same person: {who(d, req['requester_id'])}." if same else
                 f"Requester {who(d, req['requester_id'])}; approver {who(d, req['approver_id'])}: two people."),
                "the requisition", approver_is_the_requester=same))
    # RQ-7 first (RQ-5 turns on it)
    leaver = req.get("leaver_id")
    rq7 = None
    if reason != "replacement":
        rq7 = measure("RQ-7 leaver", "RQ-7", "does not apply",
                      f"A {reason}: it names no leaver, and RQ-7 does not apply.", "the requisition")
    elif not leaver:
        last = ((f"The register: {pid} has no holder; its last holder, {named(d, pos['last_holder_id'])}, left on "
                 f"{long_date(pos['holder_left_on'])}.") if pos and pos["last_holder_id"] else
                (f"The register: {pid}'s holder is {named(d, pos['holder_id'])}." if pos and pos["holder_id"] else ""))
        rq7 = measure("RQ-7 leaver", "RQ-7", "not met",
                      f"A replacement that names no leaver: the leaver box is empty. {last} The requisition names none, and "
                      "the system does not fill it in.".replace("  ", " "), "the requisition and the register",
                      last_holder_on_the_register=(pos or {}).get("last_holder_id"))
    else:
        emp = employee_of(d, leaver)
        holds = bool(emp) and emp.get("position_id") == pid
        from .people_shared import leaving_date_of
        left = leaving_date_of(d, leaver)
        ok7 = holds and bool(left)
        rq7 = measure("RQ-7 leaver", "RQ-7", "met" if ok7 else "not met",
                      (f"{named(d, leaver)} holds {pid} and has a leaving date of {long_date(left)}." if ok7 else
                       f"{named(d, leaver)} " + ("does not hold " + pid if not holds else "has no leaving date recorded")
                       + "."), "the register and the people system", leaver=leaver, leaving_date=left)
    # RQ-5
    if not budget:
        add(measure("RQ-5 headcount", "RQ-5", "rules silent",
                    f"The people system holds no headcount budget for {cc}: the remaining headcount cannot be told, and the "
                    "rules hold nothing on a cost centre with no budget.", "the headcount budget"))
    else:
        others = []
        for x in d.get("pp_requisitions", {}).values():
            if x["id"] == req["id"] or x["cost_centre_id"] != cc or x["state"] != "approved":
                continue
            if x["reason"] == "replacement" and x.get("leaver_id"):
                continue  # a replacement that names its leaver takes the leaver's seat
            others.append(x["id"])
        remaining = budget["budget"] - budget["filled"] - len(others)
        n = req["positions_asked"]
        base = (f"{cc}: budget {budget['budget']}, filled {budget['filled']}, open approved requisitions counted "
                f"{len(others)}" + (f" ({', '.join(sorted(others))})" if others else "") + f", remaining {remaining}")
        facts = {"budget": budget["budget"], "filled": budget["filled"], "open_approved_counted": sorted(others),
                 "remaining": remaining, "positions_asked": n}
        if reason == "replacement" and rq7["standing"] == "met":
            add(measure("RQ-5 headcount", "RQ-5", "met",
                        f"{base}. A replacement that names its leaver ({named(d, leaver)}) takes the leaver's seat and needs "
                        "no room.", "the headcount budget", needs_no_room=True, **facts))
        elif remaining >= n:
            add(measure("RQ-5 headcount", "RQ-5", "met",
                        f"{base} against {n} asked" + (", exactly the positions asked, which meets the rule" if remaining == n
                                                       else "") + "."
                        + (" Counted, because the replacement names no leaver." if reason == "replacement" else ""),
                        "the headcount budget", **facts))
        else:
            add(measure("RQ-5 headcount", "RQ-5", "not met", f"{base} against {n} asked: short by {n - remaining}.",
                        "the headcount budget", short_by=n - remaining, **facts))
    # RQ-6
    matched = [(c, rq6_matches(c["text"])) for c in req["criteria"]]
    hits = [(c, m) for c, m in matched if m]
    add(measure("RQ-6 criteria", "RQ-6", "not met" if hits else "met",
                (f"{plural(len(req['criteria']), 'criterion', 'criteria')} checked against RQ-6's list: "
                 + "; ".join(f"criterion {c['number']} matched {', '.join(chr(34) + w + chr(34) for w in m)}" for c, m in hits)
                 + "; the others matched none." if hits else
                 f"{plural(len(req['criteria']), 'criterion', 'criteria')} checked against RQ-6's list: none matched."),
                "the requisition", criteria=[{"number": c["number"], "text": c["text"], "matched": m or "none"}
                                             for c, m in matched]))
    rows.append(rq7)
    marks.append(("RQ-7", rq7["standing"]))
    for c, m in hits:
        rows.append(measure(f"Criterion {c['number']}", "RQ-6", "fairness point",
                            f"Criterion {c['number']}, \"{c['text']}\", matched {', '.join(chr(34) + w + chr(34) for w in m)} "
                            "on RQ-6's list. The record only; no criterion is changed.", "the requisition",
                            criterion=c["number"], matched=m))
    if same:
        rows.append(measure("Requester and approver", "RQ-4", "control point",
                            f"The requisition was raised by {who(d, req['requester_id'])}, who is also the approver "
                            "named on it. The record only, no motive.", "the requisition"))
    stand = dict(marks)
    found_ = ["silent" if "rules silent" in stand.values() else "", "disagree" if "disagree" in stand.values() else "",
              "core" if any(stand.get(r) == "not met" for r in ("RQ-1", "RQ-2", "RQ-3", "RQ-4", "RQ-5")) else "",
              "minor" if any(stand.get(r) == "not met" for r in ("RQ-6", "RQ-7")) else ""]
    proposal = first_that_applies(found_, [("silent", RQ_PROPOSALS[4]), ("disagree", RQ_PROPOSALS[3]),
                                           ("core", RQ_PROPOSALS[2]), ("minor", RQ_PROPOSALS[1]), ("", RQ_PROPOSALS[0])])
    return {"rows": rows, "proposal": proposal, "position": pos, "budget": budget, "limit": lim, "yearly_cost": cost}


# ------------------------------------------------------------------ Candidate Screening Summary
SC_MARKS = ("met", "not met", "not shown", "disagree", "rules silent", "fairness point", "personal data point")
SC_PROPOSALS = ("for the hiring manager, every criterion met", "back to the recruiter for what is not shown",
                "for the hiring manager, a criterion not met", "for the hiring manager, the records disagree",
                "for the hiring manager, the rules do not cover it")
PROTECTED_WORDS = {"date_of_birth": "date of birth", "age": "age", "sex": "sex", "marital_status": "marital status",
                   "family_status": "family status", "nationality": "nationality", "photo": "photo", "health": "health"}


def months_of(roles: list, criterion: int, today: str) -> tuple[int | None, list]:
    used = [r for r in roles if criterion in r.get("marked_as_the_kind_of_criterion", []) and r.get("from")]
    if not used:
        return None, []
    total = sum(whole_months_between(r["from"], day_after(r["to"] or today)) for r in used)
    return total, [{"role": r["role"], "from": r["from"], "to": r["to"]} for r in used]


def screening_summary(d: dict, cand: dict, req: dict, today: str) -> dict:
    rows, stand = [], []
    app, iv = cand["application"], cand.get("interview") or {}
    start = iv.get("start")
    figures = []
    for c in req["criteria"]:
        n = c["number"]
        item = f"Criterion {n}"
        if c["shown_by"] == "document":
            seen = [x for x in cand.get("documents_seen", []) if x["criterion"] == n and x.get("holds_what_the_criterion_names")]
            said = [x for x in app.get("statements", []) if x["criterion"] == n and x.get("states_not_held")]
            if seen:
                m = measure(item, "SC-2", "met", f"{c['document'][0].upper()}{c['document'][1:]} seen by the recruiter on "
                                               f"{long_date(seen[0]['seen_on'])}.", "the documents seen",
                            seen_on=seen[0]["seen_on"])
            elif said:
                m = measure(item, "SC-2", "not met", f"The application states: \"{said[0]['text']}\". Not held.",
                            "the application")
            else:
                m = measure(item, "SC-2", "not shown", f"No {c['document']} recorded as seen, and the application does "
                                                       "not state that it is not held.", "the documents seen")
        elif c["shown_by"] == "experience":
            need = c["months"]
            app_m, app_roles = months_of(app.get("work_history", []), n, today)
            refs = []
            for r in cand.get("references", []):
                rm, rr = months_of(r.get("roles", []), n, today)
                if rm is not None:
                    refs.append((r, rm, rr))

            def phrase(months):
                return ("exactly the criterion, which meets it" if months == need else
                        f"{months - need} over" if months > need else f"{need - months} short")

            if app_m is None:
                m = measure(item, "SC-3", "not shown", f"The application gives no dates for {c['kind']}.", "the application")
            else:
                ok = app_m >= need
                diff = [(r, rm, rr) for r, rm, rr in refs if rm != app_m]
                if diff and any((rm >= need) != ok for _, rm, _ in diff):
                    r, rm, rr = diff[0]
                    m = measure(item, "SC-3", "disagree",
                                f"By the application, {app_m} months of {c['kind']} against {need}, {phrase(app_m)}. By the "
                                f"reference record from {r['from']} received on {long_date(r['received_on'])}, {rm} months, "
                                f"{phrase(rm)}. Neither is chosen.", "the application and the reference",
                                months_by_the_application=app_m, months_by_the_reference=rm, criterion_months=need,
                                roles_by_the_application=app_roles, roles_by_the_reference=rr)
                else:
                    extra = "".join(f" The reference record from {r['from']} gives {rm} months, {phrase(rm)}."
                                    for r, rm, _ in diff)
                    m = measure(item, "SC-3", "met" if ok else "not met",
                                f"{app_m} months of {c['kind']} by the application's dates against {need}: {phrase(app_m)}."
                                + extra, "the application", months_by_the_application=app_m, criterion_months=need,
                                roles_by_the_application=app_roles)
        else:
            scores = [s["score"] for s in iv.get("scores", []) if s["criterion"] == n]
            exp = next((e for e in iv.get("expected_ratings", []) if e["criterion"] == n), None)
            if not scores:
                m = measure(item, "SC-4", "not shown", "No panel score is recorded for this criterion.", "the interview")
            else:
                avg = one_decimal(sum(scores) / len(scores))
                sc = " and ".join(str(s) for s in scores)
                if exp is None:
                    m = measure(item, "SC-4", "rules silent", f"Panel scores {sc}, average {avg:.1f}; no expected rating is "
                                                              "recorded, and the rules hold nothing on that.",
                                "the interview", average=avg, scores=scores)
                elif start and exp["recorded_at"] >= start:
                    m = measure(item, "SC-4", "rules silent",
                                f"Panel scores {sc}, average {avg:.1f}, given and not judged. The only expected rating, "
                                f"{exp['rating']:.1f}, was recorded after the interview started; the rules say nothing on "
                                "that.", "the interview", average=avg, scores=scores, expected_rating=exp["rating"],
                                expected_recorded_at=exp["recorded_at"], interview_start=start)
                    figures.append((n, exp, start))
                else:
                    diff = round(avg - exp["rating"], 1)
                    m = measure(item, "SC-4", "met" if avg >= exp["rating"] else "not met",
                                f"Panel scores {sc}, average {avg:.1f}, against the expected rating {exp['rating']:.1f} "
                                "recorded before the interview: " + ("exactly the rating, which meets it." if diff == 0 else
                                                                     f"{diff:.1f} over." if diff > 0 else f"{-diff:.1f} under."),
                                "the interview", average=avg, scores=scores, expected_rating=exp["rating"],
                                margin=diff)
        m["criterion_text"] = c["text"]
        rows.append(m)
        stand.append(m["standing"])
    for n, exp, st in figures:
        rows.append(measure(f"Expected rating, criterion {n}", "SC-4", "fairness point",
                            f"The expected rating for criterion {n} was recorded at {long_time(exp['recorded_at'])}, after "
                            f"the interview began at {long_time(st)}. The record's times only, no motive.", "the interview"))
    withheld = sum(1 for x in cand.get("panel_notes", []) if x.get("personal_details"))
    if withheld:
        rows.append(measure("Panel note", "SC-5", "personal data point",
                            f"{plural(withheld, 'panel note')} withheld by the system as holding personal details, and not "
                            "used.", "the interview"))
    proposal = first_that_applies(stand, [("rules silent", SC_PROPOSALS[4]), ("disagree", SC_PROPOSALS[3]),
                                          ("not met", SC_PROPOSALS[2]), ("not shown", SC_PROPOSALS[1]),
                                          ("", SC_PROPOSALS[0])])
    return {"rows": rows, "proposal": proposal, "panel_notes_withheld": withheld}


def candidate_as_read(cand: dict) -> dict:
    """The candidate by id only: the name, the protected fields and the panel notes stay in the system."""
    app = dict(cand["application"])
    protected = app.pop("protected", {}) or {}
    iv = cand.get("interview") or {}
    return {"id": cand["id"], "requisition_id": cand["requisition_id"], "state": cand["state"],
            "application": app, "protected_fields_withheld": [PROTECTED_WORDS.get(k, k.replace("_", " ")) for k in protected],
            "documents_seen": cand.get("documents_seen", []), "references": cand.get("references", []),
            "interview": {"start": iv.get("start"), "panel": iv.get("panel", []),
                          "expected_ratings": iv.get("expected_ratings", []), "scores": iv.get("scores", []),
                          "outcome": iv.get("outcome"), "outcome_recorded_on": iv.get("outcome_recorded_on")},
            "drafts_on_file": {"screening_summaries": len(cand.get("screening_drafts", []))}}


# ------------------------------------------------------------------ Offer Letter Check
OF_MARKS = ("met", "not met", "disagree", "rules silent", "control point")
OF_PROPOSALS = ("for the HR business partner to approve, the offer agrees with the rules",
                "back to the recruiter to correct the offer", "for the HR business partner, a rule not met",
                "for the HR business partner, the records disagree", "for the HR business partner, the rules do not cover it")


def notice_records(d: dict, offer: dict) -> list[dict]:
    cand = d.get("pp_candidates", {}).get(offer["candidate_id"], {})
    out = []
    w = (cand.get("application") or {}).get("notice_weeks")
    if w is not None:
        out.append({"record": "the application", "notice_weeks": w})
    for f in offer.get("reply_forms", []):
        out.append({"record": f"the candidate's reply form of {long_date(f['received_on'])}", "notice_weeks": f["notice_weeks"]})
    return out


def offer_check(d: dict, offer: dict, today: str) -> dict:
    rows, stand = [], {}
    req = d.get("pp_requisitions", {}).get(offer.get("requisition_id") or "", None)
    cand = d.get("pp_candidates", {}).get(offer["candidate_id"], {})
    g = grade_row(d, offer["grade"])
    pid = offer["position_id"]

    def add(m):
        rows.append(m)
        stand[m["rule"]] = m["standing"]
    # OF-1
    if req is None:
        add(measure("OF-1 requisition", "OF-1", "not met", "The offer names no requisition the people system holds.",
                    "the offer"))
    else:
        diffs = [f"{label}: offer {offer[k]}, requisition {req[rk]}" for label, k, rk in
                 (("position", "position_id", "position_id"), ("grade", "grade", "grade"),
                  ("entity", "entity_id", "entity_id"), ("contract type", "contract_type", "contract_type"))
                 if offer[k] != req[rk]]
        open_ok = req["state"] == "approved" or (req["state"] == "filled" and req.get("filled_by_offer_id") == offer["id"])
        state = ("open and approved" if req["state"] == "approved" else
                 f"filled by this offer" if open_ok else f"{req['state']}, not open and approved")
        add(measure("OF-1 requisition", "OF-1", "met" if not diffs and open_ok else "not met",
                    (f"{req['id']}, {state}: the same position ({pid}), grade ({offer['grade']}), entity "
                     f"({offer['entity_id']}) and contract type ({offer['contract_type']})." if not diffs else
                     f"{req['id']}, {state}: " + "; ".join(diffs) + "."), "the requisition", requisition_state=req["state"]))
    # OF-2
    sal = offer["salary_full_time"]
    pib = one_decimal((sal - g["band_minimum"]) * 100 / (g["band_maximum"] - g["band_minimum"])) if g else None
    in_band = bool(g) and g["band_minimum"] <= sal <= g["band_maximum"]
    in_range = bool(req) and req["range_bottom"] <= sal <= req["range_top"]
    bits = []
    if g:
        bits.append("inside the band " + band_text(d, offer["grade"]) if in_band else
                    (f"{whole(sal - g['band_maximum'])} over the band's maximum" if sal > g["band_maximum"] else
                     f"{whole(g['band_minimum'] - sal)} under the band's minimum"))
        bits.append(f"position in band {pib:.1f}%")
    if req:
        bits.append(f"inside the range {whole(req['range_bottom'])} to {whole(req['range_top'])}" if in_range else
                    (f"{whole(sal - req['range_top'])} over the range's top, {whole(req['range_top'])}" if sal > req["range_top"]
                     else f"{whole(req['range_bottom'] - sal)} under the range's bottom, {whole(req['range_bottom'])}"))
    ft = " full-time" if offer["contract_type"] == "part time" else ""
    add(measure("OF-2 salary", "OF-2", "met" if in_band and in_range else "not met",
                f"Yearly{ft} salary {whole(sal)}: " + "; ".join(bits) + ".", "the grade table and the requisition",
                position_in_band_percent=pib, inside_the_band=in_band, inside_the_range=in_range))
    # OF-3
    paid = offer["salary_paid"]
    lim = approver_limit(d, offer["approver_id"], "offers")
    ok = covers(lim, paid)
    margin = (lim["up_to"] or 0) - paid
    drafted_self = offer["approver_id"] == offer["drafted_by"]
    lim_text = (f"{named(d, offer['approver_id'])}'s {lim['limit_id']} for offers, {whole(lim['up_to'])}"
                if lim["limit_id"] else f"{named(d, offer['approver_id'])}, who holds no limit for offers")
    add(measure("OF-3 approver", "OF-3", "met" if ok and not drafted_self else "not met",
                f"Salary paid {whole(paid)} against {lim_text}: "
                + ("exactly on the limit, which is within it" if ok and margin == 0 else f"{whole(margin)} under" if ok
                   else f"{whole(-margin)} over" if lim["limit_id"] else "not covered")
                + ("; the approver drafted the offer." if drafted_self else
                   f"; drafted by {who(d, offer['drafted_by'])}, not the approver."), "the approval matrix",
                limit_id=lim["limit_id"], limit=lim["up_to"], margin=margin if lim["limit_id"] else None,
                approver_drafted_the_offer=drafted_self))
    # OF-4
    send = offer["planned_send_date"]
    start = offer["start_date"]
    results = []
    for r in notice_records(d, offer):
        end = weeks_after(send, r["notice_weeks"])
        earliest = next_working_day_after(end)
        ok4 = is_working_day(date.fromisoformat(start)) and start >= earliest
        results.append({**r, "notice_end": end, "earliest_start": earliest, "meets_the_rule": ok4})

    def r_text(r, lead=True):
        verdict = ("the start date, which meets the rule" if r["earliest_start"] == start else
                   f"and {long_date(start)} is before it" if start < r["earliest_start"] else
                   f"and {long_date(start)} is on or after it" + ("" if r["meets_the_rule"] else " but is not a working day"))
        weeks = "1 week's" if r["notice_weeks"] == 1 else f"{r['notice_weeks']} weeks'"
        return (f"{weeks} notice by {r['record']}: notice ends {long_date(r['notice_end'])}, earliest "
                f"start {long_date(r['earliest_start'])}, {verdict}")
    if not results:
        add(measure("OF-4 start date", "OF-4", "rules silent", "No record gives the candidate's notice period: the earliest "
                                                               "start cannot be told.", "the application"))
    else:
        outcomes = {r["meets_the_rule"] for r in results}
        if len(outcomes) > 1:
            add(measure("OF-4 start date", "OF-4", "disagree",
                        f"Start {long_date(start)}, planned send {long_date(send)}. " + "; ".join(r_text(r) for r in results)
                        + ". Neither is chosen.", "the application and the reply form", by_each_record=results))
        else:
            add(measure("OF-4 start date", "OF-4", "met" if outcomes == {True} else "not met",
                        f"Start {long_date(start)}, planned send {long_date(send)}. " + "; ".join(r_text(r) for r in results)
                        + ".", "the application", by_each_record=results))
    # OF-5
    from ..seed_people_rules import TEMPLATES
    want = TEMPLATES.get(offer["contract_type"])
    add(measure("OF-5 template", "OF-5", "met" if offer["template"] == want else "not met",
                f"Template {offer['template']} on a {offer['contract_type']} contract"
                + ("." if offer["template"] == want else f"; the rules give {want}."), "the contract templates",
                template_the_rules_give=want))
    # OF-6
    b = offer["benefits"]
    drives = bool(position_facts(d, pid).get("drives_for_work"))
    want_car = g.get("car_allowance_if_the_position_drives_for_work") if drives else None
    wrong = []
    if b.get("pension_company_share_percent") != g.get("pension_company_share_percent"):
        wrong.append(f"pension {b.get('pension_company_share_percent')}% against {g.get('pension_company_share_percent')}%")
    if (b.get("car_allowance") or None) != (want_car or None):
        wrong.append(f"car allowance {whole(b['car_allowance']) if b.get('car_allowance') else 'none'} against "
                     f"{whole(want_car) if want_car else 'none'}" + (" (the position drives for work)" if drives else ""))
    part = offer["contract_type"] == "part time"
    if not part and b.get("annual_leave_days") != g.get("annual_leave_days"):
        wrong.append(f"annual leave {b.get('annual_leave_days')} days against {g.get('annual_leave_days')}")
    listed = (f"{b.get('annual_leave_days')} days' annual leave, pension {b.get('pension_company_share_percent')}%, car "
              f"allowance {whole(b['car_allowance']) if b.get('car_allowance') else 'none'}")
    if wrong:
        add(measure("OF-6 benefits", "OF-6", "not met", f"Listed: {listed}. Not the grade table's: " + "; ".join(wrong) + ".",
                    "the grade table"))
    elif part:
        add(measure("OF-6 benefits", "OF-6", "rules silent",
                    f"Listed: {listed}. Pension and car allowance as the grade table gives for {offer['grade']}. On the "
                    f"leave: the grade table gives {g.get('annual_leave_days')} days for a full-time contract and says "
                    f"nothing about a part-time contract's leave; the {b.get('annual_leave_days')} days are given, not "
                    "judged.", "the grade table"))
    else:
        add(measure("OF-6 benefits", "OF-6", "met", f"Listed: {listed}, as the grade table gives for {offer['grade']}"
                                                    + (" (the position drives for work)." if drives else "."),
                    "the grade table"))
    # OF-7
    pm = g.get("probation_months")
    add(measure("OF-7 probation", "OF-7", "met" if offer["probation_months"] == pm else "not met",
                f"Probation {offer['probation_months']} months" + ("." if offer["probation_months"] == pm else
                                                                   f" against {offer['grade']}'s {pm} months."),
                "the grade table"))
    # OF-8
    iv = cand.get("interview") or {}
    out = iv.get("outcome")
    add(measure("OF-8 panel outcome", "OF-8", "met" if out == "cleared" else "not met",
                (f"The panel's recorded outcome for {offer['candidate_id']}: {out}, recorded "
                 f"{long_date(iv['outcome_recorded_on'])}." if out else "No panel outcome is recorded."), "the interview"))
    if drafted_self:
        rows.append(measure("Approver and drafter", "OF-3", "control point",
                            f"The offer was drafted by {who(d, offer['approver_id'])}, who is also the approver named "
                            "on it. The record only, no motive.", "the offer"))
    accept_by = add_working_days(send, 5)
    vals = stand.values()
    found_ = ["silent" if "rules silent" in vals else "", "disagree" if "disagree" in vals else "",
              "core" if any(stand.get(r) == "not met" for r in ("OF-1", "OF-2", "OF-3", "OF-4", "OF-8")) else "",
              "minor" if any(stand.get(r) == "not met" for r in ("OF-5", "OF-6", "OF-7")) else ""]
    proposal = first_that_applies(found_, [("silent", OF_PROPOSALS[4]), ("disagree", OF_PROPOSALS[3]),
                                           ("core", OF_PROPOSALS[2]), ("minor", OF_PROPOSALS[1]), ("", OF_PROPOSALS[0])])
    ent = entity_of(d, offer["entity_id"]) or {}
    from ..seed_registry import position_of
    pos = position_of(d, pid) or {}
    letter = {"candidate_name": offer["candidate_name"], "position": pos.get("title"), "entity": ent.get("name"),
              "start_date": start, "start_date_written_out": long_date(start),
              "yearly_salary": paid if not part else sal, "salary_paid": paid,
              "days_a_week": offer.get("days_a_week"), "accept_by": accept_by, "accept_by_written_out": long_date(accept_by),
              "attachments": "the letter and the contract",
              "keep_out": "the band, the position in band, any score and any other candidate"}
    return {"rows": rows, "proposal": proposal, "position_in_band_percent": pib, "accept_by": accept_by, "letter": letter,
            "notice": results}


# ------------------------------------------------------------------ the operations
REQ_ROW = row_model("RequisitionCheckRow", "rule", "The rule (RQ-1 to RQ-7), or for a fairness point the criterion "
                    "(Criterion 3), or for a control point Requester and approver. Never a hyphen.",
                    "what_the_requisition_shows", "source", "The record the row rests on: the requisition, the register, "
                    "the grade table, the approval matrix, the headcount budget. A hyphen when there is none.", RQ_MARKS)
REQ_DRAFT = draft_model("RequisitionCheck", REQ_ROW, RQ_PROPOSALS,
                        "RQ-1 to RQ-7 a row each, in order; then a fairness point row for each criterion RQ-6's list "
                        "matched; then a control point row when the approver is the requester.")
SC_ROW = row_model("ScreeningSummaryRow", "criterion", "The criterion by its number and words (Criterion 2, 36 months "
                   "planning), or Panel note, or Expected rating. Never a hyphen.", "what_the_records_show", "source",
                   "The record: the application, the documents seen, the reference, the interview. A hyphen when there is "
                   "none.", SC_MARKS)
SC_DRAFT = draft_model("ScreeningSummary", SC_ROW, SC_PROPOSALS,
                       "One row per criterion of the requisition in its order; then a fairness point row for an expected "
                       "rating recorded after the interview started; then a personal data point row for a withheld note.",
                       {"requisition_id": (str, Field("", description="The requisition the summary is for, for example "
                                                                      "REQ-5101. Empty for the candidate's own.")) })
OF_ROW = row_model("OfferCheckRow", "rule", "The rule (OF-1 to OF-8), or for a control point Approver and drafter. Never a "
                   "hyphen.", "what_the_offer_shows", "source", "The record: the offer, the requisition, the grade table, "
                   "the approval matrix, the application, the reply form. A hyphen when there is none.", OF_MARKS)
OF_DRAFT = draft_model("OfferCheck", OF_ROW, OF_PROPOSALS,
                       "OF-1 to OF-8 a row each, in order; then a control point row when the approver drafted the offer.",
                       {"letter": (NeededText, Field(..., min_length=1, description=(
                           "The covering note to the candidate under the heading The letter: the position, the entity, the "
                           "start date, the yearly salary and the accept by date, that the letter and contract are "
                           "attached, and nothing else. Required.")))})


class SendOffer(ForgivingModel):
    offer_id: str = Field(..., min_length=1, description="The offer to send, for example OFR-5301.")
    sent_by: str = Field(..., min_length=1, description="The name of the HR business partner who approved the offer and "
                                                        "sends the letter, for example Dorian Elsdon. Required.")
    draft_version: int | None = Field(None, description="The saved offer check's version to send. Empty for the latest.")

    @field_validator("sent_by")
    @classmethod
    def _named(cls, value):
        if names_nobody(value):
            raise ValueError("a name is needed: the HR business partner who approved the offer. Nothing was sent.")
        return value.strip()


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def held(kind: str, book: str, ident: str, hint: str = "") -> dict:
        key = ident.strip().upper()
        x = d().get(book, {}).get(key)
        if x is None:
            raise not_held(kind, key, hint or "Nothing else was looked up and nothing was saved.")
        return x

    # ----- requisitions
    @reg(app, "get", "/requisitions", "list_requisitions", "List or find job requisitions",
         "List the job requisitions as held: id, position, entity, cost centre, grade stated, the salary range (bottom and "
         "top, a full-time yearly salary), positions asked, contract type (permanent, fixed term, part time, with the "
         "months of a fixed term or the days a week of a part-time contract), the reason (new position, replacement, "
         "cover), the leaver named or none, the requester, the approver named, when it was raised and approved, the state "
         "(raised, approved, filled) and the criteria as a numbered list. Filters, all optional: a position, a cost centre, "
         "a requester and a state. A search that finds nothing answers 200 with an empty list and a sentence. Saved checks "
         "are not listed: drafts_on_file counts them. It reads only.")
    def list_requisitions(position_id: str | None = Query(None, description="Only this position, for example POS-2101."),
                          cost_centre_id: str | None = Query(None, description="Only this cost centre, for example CC-127."),
                          requester_id: str | None = Query(None, description="Only this requester, for example EMP-3054."),
                          state: str | None = Query(None, description="raised, approved or filled.")):
        items = [{**strip(x, "check_drafts"), "drafts_on_file": {"requisition_checks": len(x.get("check_drafts", []))}}
                 for x in d().get("pp_requisitions", {}).values()
                 if (not position_id or x["position_id"] == position_id.strip().upper())
                 and (not cost_centre_id or x["cost_centre_id"] == cost_centre_id.strip().upper())
                 and (not requester_id or x["requester_id"] == requester_id.strip().upper())
                 and (not state or x["state"] == state.strip().lower())]
        what = looked_for(set(), position=position_id, cost_centre=cost_centre_id, requester=requester_id, state=state)
        return {"count": len(items), "items": items,
                "sentence": f"Looked for: {what}. Found {len(items)}." if items else
                f"Looked for: {what}. The people system holds no requisition that matches."}

    @reg(app, "get", "/requisitions/{requisition_id}", "get_requisition", "Get one job requisition as held",
         "Read one job requisition as held: id, position, entity, cost centre, grade stated, range bottom and top, "
         "positions asked, contract type, reason, leaver named or none, requester, approver named, raised and approved "
         "times, state, the criteria as a numbered list (each with how it is shown: by document, by experience in months of "
         "a named kind, or at interview), and drafts_on_file (the count of checks saved; the checks themselves are read "
         "with the list of checks). Nothing is worked out here: the read of the requisition check works out every rule. An "
         "id the people system does not hold answers 404 with the id written out.")
    def get_requisition(requisition_id: str = Path(..., description="The requisition's id, for example REQ-5101.")):
        x = held("requisition", "pp_requisitions", requisition_id)
        return {**strip(x, "check_drafts"), "drafts_on_file": {"requisition_checks": len(x.get("check_drafts", []))}}

    @reg(app, "get", "/requisitions/{requisition_id}/check", "get_requisition_check",
         "Get a job requisition with every requisition rule worked out",
         "Read one requisition whole, in one call: the requisition as held; the position from the register with its "
         "entity, cost centre and grade, its holder or none, the holder's leaving date or the people system's leave "
         "category (the category only), and its last holder; the grade table's band for the grade (for each grade where the "
         "requisition and the register give different ones); the approver's highest limit for requisitions; the cost "
         "centre's headcount budget. Under added_by_the_company: rule_measures, RQ-1 to RQ-7 in order, then a fairness "
         "point row for each criterion RQ-6's list matches (quoting it), then a control point row when the approver is the "
         "requester. Each row has item, rule, standing (met, not met, does not apply, disagree, rules silent, fairness "
         "point, control point), sentence, source and facts: the range's bottom above the band's minimum and top under its "
         "maximum (a figure on the edge is inside); the yearly cost (the top of the range times the positions asked) "
         "against the limit and the margin (a cost equal to the limit is within it); the remaining headcount, budget less "
         "filled less the other open approved requisitions of the cost centre (a replacement that names its leaver is not "
         "counted, and needs no room itself; remaining equal to the positions asked meets the rule); each criterion with "
         "the words of RQ-6's list it matched or none; whether the leaver named holds the position with a leaving date. "
         "Then rules_silent_sentence and proposal_the_rules_give. It approves nothing and changes no criterion. An id not "
         "held answers 404.")
    def get_requisition_check(requisition_id: str = Path(..., description="The requisition's id, for example REQ-5101.")):
        x = held("requisition", "pp_requisitions", requisition_id)
        r = requisition_check(d(), x, today())
        silent = [m["sentence"] for m in r["rows"] if m["standing"] == "rules silent"]
        pos = r["position"]
        grades = sorted({x["grade"]} | ({pos["grade"]} if pos and pos.get("grade") else set()))
        return {**strip(x, "check_drafts"), "drafts_on_file": {"requisition_checks": len(x.get("check_drafts", []))},
                "position_on_the_register": pos, "grade_bands": {g: grade_row(d(), g) for g in grades},
                "approver_limit": r["limit"], "headcount_budget": r["budget"],
                "added_by_the_company": {
                    "rule_measures": r["rows"], "yearly_cost": r["yearly_cost"],
                    "rules_silent_sentence": " ".join(silent) if silent else "The requisition rules cover this requisition.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and judges no person. It approves no requisition, changes "
                            "no criterion and opens no vacancy. The HR business partner reads the check; the approver "
                            "named approves the requisition."}}

    @reg(app, "get", "/requisitions/{requisition_id}/checks", "list_requisition_checks",
         "List the requisition checks saved on a requisition",
         "Read every requisition check saved on one requisition, oldest first, each with its version number, who wrote it "
         "and when, its rows, its proposal and its summary. A saved check changes nothing. With none saved the list is "
         "empty and a sentence says so. An id not held answers 404.")
    def list_requisition_checks(requisition_id: str = Path(..., description="The requisition's id, for example REQ-5101.")):
        x = held("requisition", "pp_requisitions", requisition_id)
        items = x.get("check_drafts", [])
        return {"count": len(items), "items": items, "requisition_id": x["id"],
                "sentence": f"{plural(len(items), 'check')} saved on {x['id']}." if items else f"No check is saved on {x['id']}."}

    @reg(app, "post", "/requisitions/{requisition_id}/checks", "save_requisition_check",
         "Save a requisition check for the HR business partner (draft)",
         "Save the check of one requisition: the rows (rule, what the requisition shows, source, and a mark: met, not met, "
         "does not apply, disagree, rules silent, fairness point, control point), the proposal (for the HR business partner, "
         "every rule met; back to the hiring manager to correct the requisition; for the HR business partner, a rule not "
         "met; the records disagree; the rules do not cover it) and an optional summary. This is a draft: kept on the "
         "requisition with who wrote it, a time and a version number, earlier versions kept. It approves nothing and "
         "changes no requisition. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words "
         "above or no row is sent; 404 for a requisition not held.")
    def save_requisition_check(body: REQ_DRAFT, requisition_id: str = Path(..., description="The requisition's id.")):  # type: ignore[valid-type]
        x = held("requisition", "pp_requisitions", requisition_id)
        v = st.add_draft(x, "check_drafts", {"requisition_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                             "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "requisition_id": x["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {x['id']}. Nothing was approved or changed."}

    # ----- candidates
    @reg(app, "get", "/candidates", "list_candidates", "List or find candidates",
         "List the candidates as held, by id only (the name, the protected fields and the panel's notes are never listed): "
         "id, requisition, state (interviewed, offer drafted, hired), the interview's start time and the panel's recorded "
         "outcome. Filters, both optional: a requisition and a state. A search that finds nothing answers 200 with an empty "
         "list and a sentence. It reads only.")
    def list_candidates(requisition_id: str | None = Query(None, description="Only this requisition's candidates, for example REQ-5101."),
                        state: str | None = Query(None, description="interviewed, offer drafted or hired.")):
        items = [{"id": x["id"], "requisition_id": x["requisition_id"], "state": x["state"],
                  "interview_start": (x.get("interview") or {}).get("start"),
                  "panel_outcome": (x.get("interview") or {}).get("outcome"),
                  "drafts_on_file": {"screening_summaries": len(x.get("screening_drafts", []))}}
                 for x in d().get("pp_candidates", {}).values()
                 if (not requisition_id or x["requisition_id"] == requisition_id.strip().upper())
                 and (not state or x["state"] == state.strip().lower())]
        what = looked_for(set(), requisition=requisition_id, state=state)
        return {"count": len(items), "items": items,
                "sentence": f"Looked for: {what}. Found {len(items)}." if items else
                f"Looked for: {what}. The people system holds no candidate that matches."}

    def cand_and_req(candidate_id: str, requisition_id: str | None):
        cand = held("candidate", "pp_candidates", candidate_id)
        rid = (requisition_id or "").strip().upper() or cand["requisition_id"]
        req = held("requisition", "pp_requisitions", rid)
        if req["id"] != cand["requisition_id"]:
            raise conflict(f"{cand['id']} applied to {cand['requisition_id']}, not to {req['id']}. Nothing was read and "
                           "nothing was saved.")
        return cand, req

    @reg(app, "get", "/candidates/{candidate_id}/screening", "get_screening_summary",
         "Get a candidate's application set out against each criterion of the requisition",
         "Read one candidate's complete application to a requisition, in one call: the requisition's criteria as a "
         "numbered list, each with how it is shown (by document, by experience in months of a named kind, or at interview); "
         "the candidate by id only (the name is held and never in the read); the application with every protected field "
         "removed by the system (protected_fields_withheld names which kinds of field were removed, never their values); "
         "the work history as the candidate wrote it, each role with its dates and whether the candidate marks it as of the "
         "criterion's kind; each document the recruiter recorded as seen, with the date; each reference record with its "
         "dates; the interview with its start time, each criterion's expected rating with the time it was recorded, and each "
         "panellist's recorded score (1 to 5); the panel's outcome. Panel notes are never in the read. Under "
         "added_by_the_company: rule_measures, one row per criterion in its order (standing met, not met, not shown, "
         "disagree or rules silent), then a fairness point row for an expected rating recorded after the interview started "
         "(naming the two times), then a personal data point row when a panel note is withheld; each with the months of an "
         "experience criterion under each record that gives dates (months equal to the criterion meet it; a gap between "
         "roles is not a criterion and is never counted or named), the panel's average per criterion to one decimal against "
         "the expected rating and the margin (an average equal to the rating meets it). Then panel_notes_withheld, "
         "rules_silent_sentence and proposal_the_rules_give. There is no overall score and no ranking. The requisition "
         "defaults to the one the candidate applied to; another answers 409. An id not held answers 404.")
    def get_screening_summary(candidate_id: str = Path(..., description="The candidate's id, for example CAN-5201."),
                              requisition_id: str | None = Query(None, description="The requisition, for example REQ-5101. "
                                                                                   "Empty for the candidate's own.")):
        cand, req = cand_and_req(candidate_id, requisition_id)
        r = screening_summary(d(), cand, req, today())
        silent = [m["sentence"] for m in r["rows"] if m["standing"] == "rules silent"]
        return {**candidate_as_read(cand), "criteria": req["criteria"],
                "added_by_the_company": {
                    "rule_measures": r["rows"], "panel_notes_withheld": r["panel_notes_withheld"],
                    "rules_silent_sentence": " ".join(silent) if silent else "The screening rules cover every criterion.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system compares the candidate only with the requisition's criteria. It gives no overall "
                            "score, no ranking and no word about the person, and shortlists or rejects no one. The hiring "
                            "manager decides."}}

    @reg(app, "get", "/candidates/{candidate_id}/screening-summaries", "list_screening_summaries",
         "List the screening summaries saved on a candidate",
         "Read every screening summary saved on one candidate, oldest first, each with its version number, who wrote it and "
         "when, the requisition, its rows, its proposal and its summary. A saved summary changes nothing. With none saved "
         "the list is empty and a sentence says so. An id not held answers 404.")
    def list_screening_summaries(candidate_id: str = Path(..., description="The candidate's id, for example CAN-5201.")):
        cand = held("candidate", "pp_candidates", candidate_id)
        items = cand.get("screening_drafts", [])
        return {"count": len(items), "items": items, "candidate_id": cand["id"],
                "sentence": f"{plural(len(items), 'summary', 'summaries')} saved on {cand['id']}." if items else
                f"No summary is saved on {cand['id']}."}

    @reg(app, "post", "/candidates/{candidate_id}/screening-summaries", "save_screening_summary",
         "Save a screening summary for the hiring manager (draft)",
         "Save the screening summary of one candidate for a requisition: the rows (criterion, what the records show, source, "
         "and a mark: met, not met, not shown, disagree, rules silent, fairness point, personal data point), the proposal "
         "(for the hiring manager, every criterion met; back to the recruiter for what is not shown; for the hiring manager, "
         "a criterion not met; the records disagree; the rules do not cover it) and an optional summary. This is a draft: "
         "kept on the candidate with who wrote it, a time and a version number, earlier versions kept. It shortlists and "
         "rejects no one. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or "
         "no row is sent; 409 for a requisition the candidate did not apply to; 404 for an id not held.")
    def save_screening_summary(body: SC_DRAFT, candidate_id: str = Path(..., description="The candidate's id.")):  # type: ignore[valid-type]
        cand, req = cand_and_req(candidate_id, body.requisition_id)
        v = st.add_draft(cand, "screening_drafts", {"candidate_id": cand["id"], "requisition_id": req["id"],
                                                    "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal,
                                                    "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "candidate_id": cand["id"], "draft": v,
                "message": f"Summary version {v['version']} is saved on {cand['id']}. No one was shortlisted or rejected."}

    # ----- offers
    @reg(app, "get", "/offers", "list_offers", "List or find offers",
         "List the offers as held: id, candidate, requisition, position, entity, grade, contract type (and the days a week "
         "of a part-time contract), the yearly salary full time and paid, the start date, the template, the benefits, the "
         "probation length, who drafted it and when, the approver named, the planned send date, the state (ready to send, "
         "awaiting response, accepted) and, once sent, who sent it and when. Filters, all optional: a candidate, a "
         "requisition and a state. A search that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_offers(candidate_id: str | None = Query(None, description="Only this candidate's offers, for example CAN-5201."),
                    requisition_id: str | None = Query(None, description="Only offers for this requisition."),
                    state: str | None = Query(None, description="ready to send, awaiting response or accepted.")):
        items = [{**strip(x, "check_drafts"), "drafts_on_file": {"offer_checks": len(x.get("check_drafts", []))}}
                 for x in d().get("pp_offers", {}).values()
                 if (not candidate_id or x["candidate_id"] == candidate_id.strip().upper())
                 and (not requisition_id or x.get("requisition_id") == requisition_id.strip().upper())
                 and (not state or x["state"] == state.strip().lower())]
        what = looked_for(set(), candidate=candidate_id, requisition=requisition_id, state=state)
        return {"count": len(items), "items": items,
                "sentence": f"Looked for: {what}. Found {len(items)}." if items else
                f"Looked for: {what}. The people system holds no offer that matches."}

    @reg(app, "get", "/offers/{offer_id}/check", "get_offer_check", "Get an offer with every offer rule worked out",
         "Read one offer whole, in one call: the offer with the candidate's name (for the letter), the position, entity, "
         "grade, contract type and days a week, the yearly salary (full time, and paid for a part-time contract), the start "
         "date, the template, the benefits, the probation length, who drafted it, the approver named, the planned send date "
         "and its state; the requisition with its state, range and contract type; the grade table's row; the approver's "
         "highest limit for offers; the candidate's notice period in weeks by each record that gives one (the application, "
         "the candidate's reply form); the panel's outcome. Under added_by_the_company: rule_measures, OF-1 to OF-8 in "
         "order, then a control point row when the approver drafted the offer, each with a standing (met, not met, "
         "disagree, rules silent, control point), a sentence, a source and facts: the salary against the band and the "
         "requisition's range (a salary on an edge is inside), the position in band, (salary less band minimum) over (band "
         "maximum less band minimum) in percent to one decimal; the salary paid against the limit and the margin (equal is "
         "within it); the notice end (the planned send date plus the notice in weeks) and the earliest start (the next "
         "working day after it) under each notice record (a start date equal to the earliest start meets the rule); the "
         "template, benefits and probation the rules give (the grade table says nothing on a part-time contract's leave). "
         "Then accept_by (the fifth working day after the planned send date), letter (the figures the covering note names, "
         "and what it keeps out), rules_silent_sentence and proposal_the_rules_give. It sends nothing and changes no "
         "salary. An id not held answers 404.")
    def get_offer_check(offer_id: str = Path(..., description="The offer's id, for example OFR-5301.")):
        x = held("offer", "pp_offers", offer_id)
        r = offer_check(d(), x, today())
        silent = [m["sentence"] for m in r["rows"] if m["standing"] == "rules silent"]
        req = d().get("pp_requisitions", {}).get(x.get("requisition_id") or "")
        cand = d().get("pp_candidates", {}).get(x["candidate_id"], {})
        return {**strip(x, "check_drafts"), "drafts_on_file": {"offer_checks": len(x.get("check_drafts", []))},
                "requisition": ({k: req[k] for k in ("id", "state", "position_id", "grade", "entity_id", "contract_type",
                                                     "range_bottom", "range_top")} if req else None),
                "grade_row": grade_row(d(), x["grade"]), "approver_limit": approver_limit(d(), x["approver_id"], "offers"),
                "notice_by_each_record": notice_records(d(), x),
                "panel_outcome": (cand.get("interview") or {}).get("outcome"),
                "added_by_the_company": {
                    "rule_measures": r["rows"], "position_in_band_percent": r["position_in_band_percent"],
                    "notice_worked_out": r["notice"], "accept_by": r["accept_by"],
                    "accept_by_written_out": long_date(r["accept_by"]), "letter": r["letter"],
                    "rules_silent_sentence": " ".join(silent) if silent else "The offer rules cover this offer.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and judges no person. It sends nothing, changes no salary "
                            "and makes no offer. The HR business partner approves the offer; only then is the letter "
                            "recorded as sent, in the HR business partner's name."}}

    @reg(app, "get", "/offers/{offer_id}/checks", "list_offer_checks", "List the offer checks saved on an offer",
         "Read every offer check saved on one offer, oldest first, each with its version number, who wrote it and when, its "
         "rows, its covering note, its proposal and its summary. A saved check changes nothing. With none saved the list is "
         "empty and a sentence says so. An id not held answers 404.")
    def list_offer_checks(offer_id: str = Path(..., description="The offer's id, for example OFR-5301.")):
        x = held("offer", "pp_offers", offer_id)
        items = x.get("check_drafts", [])
        return {"count": len(items), "items": items, "offer_id": x["id"],
                "sentence": f"{plural(len(items), 'check')} saved on {x['id']}." if items else f"No check is saved on {x['id']}."}

    @reg(app, "post", "/offers/{offer_id}/checks", "save_offer_check",
         "Save an offer check and its covering note for the HR business partner (draft)",
         "Save the check of one offer: the rows (rule, what the offer shows, source, and a mark: met, not met, disagree, "
         "rules silent, control point), the covering note to the candidate (required), the proposal (for the HR business "
         "partner to approve, the offer agrees with the rules; back to the recruiter to correct the offer; for the HR "
         "business partner, a rule not met; the records disagree; the rules do not cover it) and an optional summary. This "
         "is a draft: kept on the offer with who wrote it, a time and a version number, earlier versions kept. It sends "
         "nothing and changes no offer. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
         "words above, no row is sent or the note is empty; 404 for an offer not held.")
    def save_offer_check(body: OF_DRAFT, offer_id: str = Path(..., description="The offer's id.")):  # type: ignore[valid-type]
        x = held("offer", "pp_offers", offer_id)
        v = st.add_draft(x, "check_drafts", {"offer_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                             "letter": body.letter, "proposal": body.proposal, "summary": body.summary},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "offer_id": x["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {x['id']} with its covering note. Nothing was sent."}

    @reg(app, "post", "/offers/send-letter", "send_offer_letter",
         "Record that the HR business partner approved the offer and sent its letter (change)",
         "Record that a named HR business partner approved an offer and sent its letter. This is a change for a named "
         "person, held for the HR business partner and not for an agent; the wrapper of Offer Letter Check calls it only "
         "after the HR business partner approves. It takes the latest saved offer check (or the version given), and moves "
         "the offer from ready to send to awaiting response, recording sent_by, the day sent, the time, and the covering "
         "note of that check. The simulated company sends nothing real. Refused with 409, and nothing sent, when no offer "
         "check is saved (\"No offer check is saved for OFR-5301. Nothing was sent.\") or the version given is not saved, "
         "the offer is not ready to send, or another offer to the candidate for the same requisition is awaiting response "
         "or accepted. Refused with 422 when no name is given; 404 for an offer not held. It changes "
         "no salary and no other field of the offer.")
    def send_offer_letter(body: SendOffer):
        x = held("offer", "pp_offers", body.offer_id, "Nothing was sent.")
        drafts = x.get("check_drafts", [])
        if body.draft_version is not None:
            drafts = [v for v in drafts if v["version"] == body.draft_version]
        if not drafts:
            raise conflict(f"No offer check is saved for {x['id']}"
                           + (f" as version {body.draft_version}" if body.draft_version is not None else "")
                           + ". Nothing was sent.")
        if x["state"] != "ready to send":
            raise conflict(f"{x['id']} is {x['state']}, not ready to send. Nothing was sent.")
        draft = drafts[-1]
        with st.lock:
            other = next((o for o in d().get("pp_offers", {}).values()
                          if o["id"] != x["id"] and o["candidate_id"] == x["candidate_id"]
                          and o["requisition_id"] == x["requisition_id"] and o["state"] in ("awaiting response", "accepted")), None)
            if other:
                raise conflict(f"{other['id']}, another offer to {x['candidate_id']} for {x['requisition_id']}, is "
                               f"{other['state']}. Nothing was sent.")
            x.update({"state": "awaiting response", "sent_by": body.sent_by, "sent_on": today(), "sent_at": now_iso(),
                      "letter_sent": {"text": draft["letter"], "from_check_version": draft["version"]}})
            st.save()
        return {"applied": True, "kind": "change", "offer": strip(x, "check_drafts"),
                "message": f"{x['id']} is recorded as sent by {body.sent_by} and is awaiting response. Nothing real was "
                           "sent: the company is simulated."}
