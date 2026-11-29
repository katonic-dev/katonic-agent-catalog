"""Quality, part 2: audit samples with their sampled records and documents, and the audit standards AS-1 to AS-9 (Clinical
Audit Sample Check). Registered on the quality app by quality.build.

For a sample the system sets each sampled record's result against each standard of its audit (compliant, not compliant with
what the record shows, missing, unclear, not applicable), with the figure it turns on: the longest gap between two scored
sets of observations in the first 72 hours, the minutes from a score of 5 or more to the escalation, the hours from
admission to the reconciliation. Where two records give different figures it gives the result by each; where the standards
hold nothing it says so. Per standard it counts each result and works out the percentage against the target. Nothing here
passes or fails a ward.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import is_working_day, long_date, minutes_between
from ..seed_quality import (AUDITS, ESCALATION_MINUTES, FIRST_HOURS, LONGEST_GAP_MINUTES, RECONCILIATION_MINUTES, TARGETS)
from ..seed_registry import name_of
from .flow_shared import clean_proposal, flat, join, percent, plural, received_only
from .quality_shared import flag_row, hm, measure, patient_brief, when, who

DRAFTS = {"check_drafts": "audit_checks"}
FINAL = ("final", "amended")
RESULTS = ["compliant", "not compliant", "missing", "unclear", "not applicable", "disagree", "rules silent"]
MARK = Literal["compliant", "not compliant", "missing", "unclear", "not applicable", "target met", "target not met", "disagree",
               "rules silent", "recorded"]
ON_TARGET, BELOW = "for the clinical audit lead, every standard on or above target", "for the clinical audit lead, a standard below target"
NOT_FINAL, DISAGREE = "back to the ward, a document not final", "for the clinical audit lead, the records disagree"
SILENT = "for the clinical audit lead, the standards are silent"
PROPOSAL = Literal["for the clinical audit lead, every standard on or above target",
                   "for the clinical audit lead, a standard below target", "back to the ward, a document not final",
                   "for the clinical audit lead, the records disagree", "for the clinical audit lead, the standards are silent"]


class CheckRow(ForgivingModel):
    standard: str = Field(..., min_length=1, description=(
        "The standard the row is about, for example AS-1, or a row for a vulnerable patient, for example: PAT-1186 "
        "vulnerability."))
    records: str = Field("-", description=(
        "The sampled records with this result, each written in full with its patient, separated by semicolons, for example "
        "AUD-9201-1 (PAT-1174); AUD-9201-2 (PAT-1175). A hyphen when there is none, as in the percentage row."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the figures as the system gave them: a gap in hours and minutes, minutes to "
        "an escalation, a percentage against the target."))
    source: str = Field("-", description="The documents or records the fact comes from. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "One of: compliant, not compliant, missing, unclear, not applicable, target met, target not met, disagree, rules silent, "
        "recorded."))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class Check(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description=(
        "Per standard, one row for each result that occurs and one row with the percentage against the target; and a row of "
        "its own for a vulnerable patient."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the clinical audit lead, the standards are silent; for the clinical audit lead, the records "
        "disagree; back to the ward, a document not final (a result is unclear); for the clinical audit lead, a standard below "
        "target; for the clinical audit lead, every standard on or above target. Send the words without the word Proposal in "
        "front."))
    summary: str = Field("", description="The few lines of summary for the clinical audit lead. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def first_working_day(year: int, month: int) -> date:
    day = date(year, month, 1)
    while not is_working_day(day):
        day += timedelta(days=1)
    return day


def next_first_working_day(today: date) -> date:
    this = first_working_day(today.year, today.month)
    if this > today:
        return this
    year, month = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
    return first_working_day(year, month)


def _plus_hours(iso: str, hours: int) -> str:
    return (datetime.fromisoformat(iso) + timedelta(hours=hours)).isoformat(timespec="minutes")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    smp_p = Path(..., description="The audit sample's id, for example AUD-9201.")

    def smp_or_404(sample_id: str) -> dict:
        s = d().get("ql_audit_samples", {}).get(sample_id.strip().upper())
        if s is None:
            raise not_found("audit sample", sample_id.strip().upper(),
                            "The quality system holds no audit sample with that id. Nothing else was looked up and nothing was "
                            "saved.")
        return s

    def label(rec: dict) -> str:
        return f"{rec['id']} ({rec.get('patient_id')})"

    def doc_text(x: dict) -> str:
        by = f", authenticated by {who(d(), x['authenticator'])}" if x.get("authenticator") else ", not authenticated"
        return f"the {x['kind']} ({x['state']}{by})"

    def res(rec, standard, result, sentence, figure=None, **facts) -> dict:
        return {"record": rec["id"], "patient_id": rec.get("patient_id"), "written": label(rec), "standard": standard,
                "result": result, "figure": figure, "sentence": f"{label(rec)}: {sentence}", "facts": facts}

    # ------------------------------------------------------------ results per record
    def consent_results(rec: dict) -> list[dict]:
        proc = rec["procedure"]
        on = long_date(proc["planned_on"])
        if not proc.get("took_place"):
            s = (f"the {proc['name']} planned for {on} was cancelled on {long_date(proc['cancelled_on'])} before it took place: "
                 "the standard does not apply (AS-8).")
            return [res(rec, sid, "not applicable", s) for sid in ("AS-1", "AS-2", "AS-3")]
        forms = [x for x in rec.get("documents", []) if x["kind"] == "consent form"]
        if not forms:
            return [res(rec, "AS-1", "missing", f"no consent form is held for the {proc['name']} on {on}."),
                    res(rec, "AS-2", "missing", "no consent form is held, so AS-2 is missing too (AS-8)."),
                    res(rec, "AS-3", "missing", "no consent form is held, so AS-3 is missing too (AS-8).")]
        finals = [x for x in forms if x["state"] in FINAL]
        if not finals:
            s = f"the only consent form is {doc_text(forms[-1])}: it is not final and proves neither way."
            return [res(rec, sid, "unclear", s) for sid in ("AS-1", "AS-2", "AS-3")]
        f = finals[-1]
        out = []
        dated, form = f["dated"], doc_text(f)
        if dated < proc["planned_on"]:
            out.append(res(rec, "AS-1", "compliant", f"{form}, dated {long_date(dated)}, before the {proc['name']} on {on}."))
        elif dated == proc["planned_on"]:
            out.append(res(rec, "AS-1", "compliant", f"{form}, dated {long_date(dated)}, the day of the {proc['name']}: on or "
                                                     "before the day keeps the standard."))
        else:
            out.append(res(rec, "AS-1", "not compliant", f"{form}, dated {long_date(dated)}, after the {proc['name']} on {on}."))
        lacking = ([] if f.get("procedure_named") else ["the procedure not named"]) + \
                  ([] if f.get("risks_section") == "completed" else [f"the risks section {f.get('risks_section') or 'blank'}"])
        out.append(res(rec, "AS-2", "not compliant" if lacking else "compliant",
                       f"{form}: {join(lacking)}." if lacking else f"{form} names the procedure and its risks section is "
                                                                    "completed."))
        clinician = f.get("signed_by_clinician")
        if f.get("signed_for_the_patient_by"):
            out.append(res(rec, "AS-3", "rules silent", (
                f"AS-3 asks for the patient's signature and holds nothing on a form signed for the patient by another person: "
                f"{form} is signed and dated by {f['signed_for_the_patient_by']} and by "
                f"{clinician['by'] if clinician else 'no clinician'}, not by the patient."),
                signed_for_the_patient_by=f["signed_for_the_patient_by"]))
        elif f.get("signed_by_patient") and clinician:
            out.append(res(rec, "AS-3", "compliant", f"{form} is signed and dated by the patient and by {clinician['by']}, the "
                                                     "clinician who took consent."))
        else:
            gone = ([] if f.get("signed_by_patient") else ["the patient's signature"]) + ([] if clinician else
                                                                                          ["the clinician's signature"])
            out.append(res(rec, "AS-3", "not compliant", f"{form} lacks {join(gone)}."))
        return out

    def ews_results(rec: dict) -> list[dict]:
        start = rec["admitted_at"]
        end = _plus_hours(start, FIRST_HOURS)
        charts = [x for x in rec.get("documents", []) if x["kind"] == "observation chart"]
        if not charts:
            return [res(rec, "AS-4", "missing", "no observation chart is held."),
                    res(rec, "AS-5", "missing", "no observation chart is held, so the scores cannot be read.")]
        finals = [x for x in charts if x["state"] in FINAL]
        if not finals:
            s = f"the only observation chart is {doc_text(charts[-1])}: it is not final and proves neither way."
            return [res(rec, "AS-4", "unclear", s), res(rec, "AS-5", "unclear", s)]
        chart = finals[-1]
        obs = sorted([o for o in chart["observations"] if start <= o["at"] <= end], key=lambda o: o["at"])
        out = []
        gaps = [(minutes_between(a["at"], b["at"]), a["at"], b["at"]) for a, b in zip(obs, obs[1:])]
        longest = max(gaps) if gaps else None
        if longest is None:
            out.append(res(rec, "AS-4", "missing", "fewer than two scored sets of observations in the first 72 hours."))
        else:
            n, a, b = longest
            exact = f"; exactly {hm(LONGEST_GAP_MINUTES)} keeps the standard" if n == LONGEST_GAP_MINUTES else ""
            s = (f"longest gap between two scored sets in the first 72 hours (admitted {when(start)}): {hm(n)}, from {when(a)} to "
                 f"{when(b)}{exact}" + ("." if n <= LONGEST_GAP_MINUTES else f", longer than {hm(LONGEST_GAP_MINUTES)}."))
            out.append(res(rec, "AS-4", "compliant" if n <= LONGEST_GAP_MINUTES else "not compliant", s, hm(n),
                           longest_gap_minutes=n, gap_from=a, gap_to=b, sets_in_window=len(obs)))
        highs = [o for o in obs if o["score"] >= 5]
        if not highs:
            top = max((o["score"] for o in obs), default=None)
            out.append(res(rec, "AS-5", "not applicable", f"no score of 5 or more in the first 72 hours (highest score {top}): "
                                                          "the standard does not apply.", highest_score=top))
            return out
        found = []
        for o in highs:
            notes = [x for x in rec.get("documents", []) if (x.get("escalation") or {}).get("score_at") == o["at"]]
            fin = [x for x in notes if x["state"] in FINAL]
            if fin:
                e = fin[-1]["escalation"]
                m = minutes_between(o["at"], e["escalated_at"])
                exact = "; exactly 60 minutes keeps it" if m == ESCALATION_MINUTES else ""
                found.append(("compliant" if m <= ESCALATION_MINUTES else "not compliant",
                              f"a score of {o['score']} at {when(o['at'])}, escalation to {e['to']} recorded at "
                              f"{when(e['escalated_at'])} in {doc_text(fin[-1])}: {m} minutes{exact}", m))
            elif notes:
                e = notes[-1]["escalation"]
                m = minutes_between(o["at"], e["escalated_at"])
                found.append(("unclear", f"a score of {o['score']} at {when(o['at'])}; the only record of the escalation, to "
                                         f"{e['to']} at {when(e['escalated_at'])}, is in {doc_text(notes[-1])}: it is not "
                                         "final and proves neither way, and the result may change when the note is final", m))
            else:
                found.append(("not compliant", f"a score of {o['score']} at {when(o['at'])} with no escalation recorded", None))
        results = [x[0] for x in found]
        result = "not compliant" if "not compliant" in results else ("unclear" if "unclear" in results else "compliant")
        mins = [x[2] for x in found if x[2] is not None]
        out.append(res(rec, "AS-5", result, "; ".join(x[1] for x in found) + ".",
                       f"{max(mins)} minutes" if mins else None, minutes_to_escalation=mins))
        return out

    def meds_results(rec: dict) -> list[dict]:
        start, left = rec["admitted_at"], rec.get("left_at")
        if left and minutes_between(start, left) < RECONCILIATION_MINUTES:
            s = (f"admitted {when(start)}, left hospital {when(left)}, {hm(minutes_between(start, left))} after admission, less "
                 "than 24 hours: the standard does not apply.")
            return [res(rec, "AS-6", "not applicable", s), res(rec, "AS-7", "not applicable", s.replace(
                "the standard does not apply.", "AS-6 does not apply, so AS-7 does not apply."))]
        recs = [x for x in rec.get("documents", []) if x["kind"] == "medicines reconciliation"]
        if not recs:
            return [res(rec, "AS-6", "missing", f"admitted {when(start)}; no reconciliation is recorded."),
                    res(rec, "AS-7", "missing", "no reconciliation is recorded, so no source of the medicines list is held.")]
        finals = [x for x in recs if x["state"] in FINAL]
        if not finals:
            s = f"the only reconciliation is {doc_text(recs[-1])}: it is not final and proves neither way."
            return [res(rec, "AS-6", "unclear", s), res(rec, "AS-7", "unclear", s)]
        by = []
        for x in finals:
            m = minutes_between(start, x["completed_at"])
            exact = "; exactly 24 h 00 keeps it" if m == RECONCILIATION_MINUTES else ""
            by.append({"recorded_in": x.get("recorded_in"), "completed_at": x["completed_at"], "minutes": m, "figure": hm(m),
                       "result": "compliant" if m <= RECONCILIATION_MINUTES else "not compliant",
                       "sentence": f"completed {when(x['completed_at'])} in {x.get('recorded_in')}, {hm(m)} after admission"
                                   f"{exact}"})
        out = []
        if len({x["minutes"] for x in by}) > 1:
            out.append(res(rec, "AS-6", "disagree", (
                f"admitted {when(start)}; two records give different completion times: " +
                "; ".join(f"{x['figure']} in {x['recorded_in']} (completed {when(x['completed_at'])}), {x['result']}" for x in by)
                + ". Both stand; neither is chosen."), None, results_by_record=by))
        else:
            x = by[0]
            out.append(res(rec, "AS-6", x["result"], f"admitted {when(start)}, reconciliation {x['sentence']}" +
                           ("." if x["result"] == "compliant" else ", more than 24 h 00."), x["figure"], minutes=x["minutes"]))
        sources = []
        for x in finals:
            sources += [s for s in x.get("sources", []) if s not in sources]
        out.append(res(rec, "AS-7", "compliant" if sources else "not compliant",
                       f"source of the medicines list recorded: {join(sources)}." if sources else
                       "no source of the medicines list is recorded.", sources=sources))
        return out

    def results_of(sample: dict) -> list[dict]:
        out = []
        for rec in sample.get("records", []):
            if sample["audit"] == "consent for planned procedures":
                out += consent_results(rec)
            elif sample["audit"] == "early warning score observations":
                out += ews_results(rec)
            else:
                out += meds_results(rec)
        return out

    # ------------------------------------------------------------ per standard
    def standard_of(sid: str, results: list[dict]) -> dict:
        mine = [x for x in results if x["standard"] == sid]
        groups = {r: [x["written"] for x in mine if x["result"] == r] for r in RESULTS}
        groups = {k: v for k, v in groups.items() if v}
        counts = {k: len(v) for k, v in groups.items()}
        target = TARGETS[sid]
        silent = [x for x in mine if x["result"] == "rules silent"]
        disagree = [x for x in mine if x["result"] == "disagree"]
        base_c = counts.get("compliant", 0)
        base_n = sum(n for k, n in counts.items() if k not in ("not applicable", "disagree", "rules silent"))
        out = {"standard": sid, "target_percent": target, "records_by_result": groups, "count_by_result": counts,
               "percentage": None, "target_met": None, "percentage_by_record": []}
        if silent:
            out["sentence"] = (f"{sid}: the standards hold nothing on {join(x['written'] for x in silent)}, so {sid}'s percentage "
                               f"cannot be told. Compliant: {join(groups.get('compliant', []))}.")
            out["standing"] = "rules silent"
        elif disagree:
            alts = []
            for x in disagree[0]["facts"]["results_by_record"]:
                c = base_c + (1 if x["result"] == "compliant" else 0)
                p = percent(c, base_n + 1)
                alts.append({"by": x["recorded_in"], "result_of_the_record": x["result"], "percentage": p,
                             "target_met": p is not None and p >= target})
            out["percentage_by_record"] = alts
            out["sentence"] = (f"{sid}: two records give {disagree[0]['written']} two results, so the percentage is given by "
                               "each: " + "; ".join(f"{a['percentage']}% by {a['by']}, target "
                                                    f"{'met' if a['target_met'] else 'not met'}" for a in alts) +
                               f", against {target}%. Both stand; neither is chosen.")
            out["standing"] = "disagree"
        else:
            p = percent(base_c, base_n)
            out["percentage"] = p
            if p is None:
                out["sentence"] = f"{sid}: every record is not applicable, so no percentage can be told."
                out["standing"] = "not applicable"
            else:
                met = p >= target
                out["target_met"] = met
                exact = ", exactly on the target, which meets it" if p == target else ""
                na = counts.get("not applicable", 0)
                left_out = f" ({plural(na, 'record')} not applicable left out)" if na else ""
                out["sentence"] = (f"{sid}: {base_c} compliant of {base_n} counted{left_out}: {p}% against {target}%{exact}, "
                                   f"target {'met' if met else 'not met'}.")
                if counts.get("unclear"):
                    out["sentence"] += " An unclear result counts against it, and the percentage may change when the document is final."
                out["standing"] = "target met" if met else "target not met"
        return out

    def check_of(sample: dict) -> dict:
        results = results_of(sample)
        standards = [standard_of(sid, results) for sid in sample["standards"]]
        flags, seen = [], set()
        for rec in sample.get("records", []):
            if rec.get("patient_id") in seen:
                continue
            seen.add(rec.get("patient_id"))
            f = flag_row(d(), rec.get("patient_id"), "register flag", rec["id"])
            if f:
                flags.append(f)
        table = []
        for s in standards:
            for r, recs in s["records_by_result"].items():
                table.append({"standard": s["standard"], "records": "; ".join(recs), "mark": r,
                              "what_the_records_show": " ".join(x["sentence"] for x in results
                                                                if x["standard"] == s["standard"] and x["result"] == r)})
            table.append({"standard": s["standard"], "records": "-", "mark": s["standing"], "what_the_records_show": s["sentence"]})
        all_results = {x["result"] for x in results}
        if "rules silent" in all_results:
            proposal = SILENT
        elif "disagree" in all_results:
            proposal = DISAGREE
        elif "unclear" in all_results:
            proposal = NOT_FINAL
        elif any(s["standing"] == "target not met" for s in standards):
            proposal = BELOW
        else:
            proposal = ON_TARGET
        silent = [x["sentence"] for x in results if x["result"] == "rules silent"]
        disagree = [x["sentence"] for x in results if x["result"] == "disagree"]
        return {"results": results, "standards": standards, "table_rows": table, "flags": flags,
                "disagree_sentences": disagree, "standards_silent_sentences": silent, "proposal_the_rules_give": proposal}

    def whole(sample: dict) -> dict:
        m = check_of(sample)
        return {**received_only(sample, DRAFTS), "added_by_the_organisation": {
            "day_of_the_check": long_date(today()),
            "place": {"id": sample.get("location_id"), "name": name_of(d(), sample.get("location_id"))},
            "drawn_on_written_out": long_date(sample["drawn_on"]),
            "ready_on_written_out": long_date(sample["ready_on"]) if sample.get("ready_on") else "not marked ready",
            "patients": [patient_brief(d(), r.get("patient_id")) for r in sample.get("records", [])],
            "standards_text": [d().get("ql_audit_standards", {}).get(s) for s in sample["standards"]],
            **m,
            "note": "The system passes and fails nothing. A preliminary document is not final and proves neither way. The "
                    "clinical audit lead decides what the results mean.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/audit-standards", "get_audit_standards", "Get the audit standards AS-1 to AS-9",
         "Read the audit standards AS-1 to AS-9, each with its id, title and words; the three audits with the standards each "
         "reads (consent for planned procedures AS-1 to AS-3; early warning score observations AS-4 and AS-5; medicines "
         "reconciliation AS-6 and AS-7); and the target of each standard. Exactly on a limit keeps a standard: a longest gap of "
         "12 h 00, an escalation at 60 minutes, a reconciliation at 24 h 00, a percentage exactly on the target. It judges no "
         "sample: the check read of a sample does that.")
    def get_audit_standards():
        return listing(list(d().get("ql_audit_standards", {}).values()), audits=AUDITS, targets_percent=TARGETS,
                       sentence="The audit standards are AS-1 to AS-9.")

    @reg(app, "get", "/audit-samples", "list_audit_samples", "List audit samples, or those ready for checking",
         "List the audit samples as held: id, audit, standards, location_id, drawn_on, ready_on (empty until marked ready for "
         "checking), state (drawn; ready for checking; checked and closed), closed_on and the sampled records. Filters, all "
         "optional: a state, ready_only (only the samples marked ready for checking: the ones the monthly clock run starts), an "
         "audit and a ward or clinic. The answer also gives the clock: whether the organisation date is the first working day "
         "of its month (the first day of the month that is not a Saturday, a Sunday or a holiday of Meridia) and the date of "
         "the next first working day. A list that finds nothing answers 200 with an empty list and a sentence. Saved checks are "
         "not listed: drafts_on_file counts them. It reads only.")
    def list_audit_samples(
            state: str | None = Query(None, description="drawn; ready for checking; or checked and closed."),
            ready_only: bool = Query(False, description="Only the samples marked ready for checking."),
            audit: str | None = Query(None, description="Only this audit, for example medicines reconciliation."),
            location_id: str | None = Query(None, description="Only samples of this ward or clinic, for example WRD-31.")):
        items = []
        for s in d().get("ql_audit_samples", {}).values():
            if ready_only and s.get("state") != "ready for checking":
                continue
            if state and flat(s.get("state")) != flat(state):
                continue
            if audit and flat(s.get("audit")) != flat(audit):
                continue
            if location_id and s.get("location_id") != location_id.strip().upper():
                continue
            items.append(received_only(s, DRAFTS))
        now = st.settings.health_today
        first = first_working_day(now.year, now.month)
        nxt = next_first_working_day(now)
        parts = [f"{k} {v}" for k, v in (("state", state), ("audit", audit), ("place", location_id)) if v]
        if ready_only:
            parts.append("ready for checking only")
        looked = "; ".join(parts) or "every audit sample"
        clock = {"today_is_a_first_working_day": now == first, "next_first_working_day": nxt.isoformat(),
                 "next_first_working_day_written_out": long_date(nxt.isoformat()),
                 "sentence": (f"{long_date(now.isoformat())} is the first working day of its month: the clock run starts today."
                              if now == first else f"{long_date(now.isoformat())} is not a first working day: the clock starts "
                              f"nothing today. The next run is on {long_date(nxt.isoformat())}.")}
        return listing(items, clock=clock, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                                     f"Looked for: {looked}. The quality system holds no audit sample that "
                                                     "matches."))

    @reg(app, "get", "/audit-samples/{sample_id}", "get_audit_sample", "Get one audit sample as held",
         "Read one audit sample as held: id, audit, standards, location_id, drawn_on, ready_on, state, closed_on, note and its "
         "sampled records (numbered as AUD-9201-1), each with its patient and the documents the audit reads, each with its kind, "
         "state (preliminary, final or amended), authenticator (empty when not authenticated), date and time and what it holds "
         "for the standard. Nothing is worked out here: the check read does that. Saved checks are not part of this read: "
         "drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_audit_sample(sample_id: str = smp_p):
        return received_only(smp_or_404(sample_id), DRAFTS)

    @reg(app, "get", "/audit-samples/{sample_id}/check", "get_audit_sample_check",
         "Get one audit sample whole, with every standard worked out",
         "Read one audit sample whole, in one call. First the sample as held. Then, under added_by_the_organisation: the ward or "
         "clinic by name; the days written out; the patients from the register with any flag and its reason; the words of the "
         "standards; results, one per sampled record and standard, each with the record written in full with its patient (as "
         "AUD-9201-3 (PAT-1176)), the result (compliant, not compliant, missing, unclear, not applicable, disagree where two "
         "records give different figures, rules silent where the standards hold nothing), a sentence and the figure it turns on "
         "(a longest gap in hours and minutes, minutes to an escalation, hours to a reconciliation); standards, one per standard "
         "of the audit, with the records by result, the count of each, the percentage to one decimal (compliant divided by all "
         "results other than not applicable, rounded half up), the target and whether it is met (exactly on the target meets "
         "it), the percentage by each record where two records disagree, or the sentence that the percentage cannot be told; "
         "table_rows, the rows of the table in order; flags, a row of its own for each flagged patient; and "
         "proposal_the_rules_give. A preliminary document is not final and proves neither way: the result is unclear. The read "
         "passes and fails nothing. An id the system does not hold answers 404 with the id written out.")
    def get_audit_sample_check(sample_id: str = smp_p):
        return whole(smp_or_404(sample_id))

    @reg(app, "get", "/audit-samples/{sample_id}/checks", "list_audit_checks", "List the audit checks saved on a sample",
         "Read every check saved on one audit sample, oldest first, each with its version number, who wrote it and when, its "
         "rows (standard, records, what the records show, source, mark), its proposal and its summary. A saved check is a "
         "proposal for the clinical audit lead, not a decision. With none saved the list is empty and a sentence says so. An id "
         "the system does not hold answers 404 with the id written out.")
    def list_audit_checks(sample_id: str = smp_p):
        s = smp_or_404(sample_id)
        items = s.get("check_drafts", [])
        return listing(items, sample_id=s["id"], sentence=(
            f"{plural(len(items), 'saved check')} on {s['id']}." if items else f"No audit check is saved on {s['id']}."))

    @reg(app, "post", "/audit-samples/{sample_id}/checks", "save_audit_check",
         "Save an audit check for the clinical audit lead (draft)",
         "Save the check of one audit sample: per standard one row for each result that occurs and one row with the percentage, "
         "and a row of its own for a vulnerable patient, each with the records, what the records show, the source and a mark "
         "(compliant, not compliant, missing, unclear, not applicable, target met, target not met, disagree, rules silent, "
         "recorded), then the proposal (for the clinical audit lead, every standard on or above target; a standard below "
         "target; back to the ward, a document not final; for the clinical audit lead, the records disagree; the standards are "
         "silent) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier "
         "versions kept. It changes nothing else: the sample's state stays as it was and nothing is passed or failed. Refused "
         "with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An id the "
         "system does not hold answers 404 and nothing is saved.")
    def save_audit_check(body: Check, sample_id: str = smp_p):
        s = smp_or_404(sample_id)
        v = st.add_draft(s, "check_drafts", {"sample_id": s["id"], "rows": [x.model_dump() for x in body.rows],
                                             "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "sample_id": s["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {s['id']} as a draft. The sample itself is unchanged and "
                           "nothing was passed or failed."}
