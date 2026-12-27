"""Access, part 1: referrals (service requests) with the service table and the referral criteria RC-1 to RC-9, and
appointments. The waiting list part (access_waiting), the outpatient weeks (access_noshow) and the changes made by named
staff (access_changes) register their operations on the same app.

For a referral the system measures each criterion: the service against the table, the cover on the received date, the
referrer against the register's practices, each required item held or missing, each statement of the urgency, the last day
to book a two week referral with the days left, the patient's age on the received date, the other open referrals for the
same patient and service, and the register's flag. No read and no saved triage grades, accepts, rejects or books.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_access import TWO_WEEK_DAYS, URGENCIES, appointment_of, service_of
from ..seed_common import days_between, long_date, long_time
from ..seed_registry import (age_on, cover_on, cover_sentence, flag_of, is_referring_practice, name_of, organisation_of,
                             patient_of, practitioner_of)
from . import access_changes, access_noshow, access_waiting
from .flow_shared import DraftModel, clean_proposal, flat, join, plural, received_only, words

KEY = "access"
TITLE = "Access"
LINE = "Referrals with the referral criteria and the service table, appointments, and waiting list entries with their rules."

DRAFTS = {"triage_drafts": "referral_triages"}
MARK = Literal["met", "not met", "disagree", "rules silent", "does not apply", "flag on record"]
PROPOSAL = Literal["for the clinician to grade, every criterion met", "for the referral coordinator, a two week booking is due",
                   "back to the referrer for information", "for the referral coordinator, a criterion not met",
                   "for the referral coordinator, the records disagree", "for the referral coordinator, the rules do not cover it"]
CRITERIA_IDS = [f"RC-{n}" for n in range(1, 10)]
BOOKED_STATES = ("booked", "attended", "did not attend")


class TriageRow(DraftModel):
    criterion: str = Field(..., min_length=1, description=(
        "The criterion the row is about, its id and a few words, for example: RC-4 required items. A flag row names the "
        "patient, for example: RC-9 PAT-1105 flag."))
    what_the_referral_shows: str = Field(..., min_length=1, description=(
        "What the referral and the records show for the criterion, in one line, with the figures and dates as the system gave "
        "them. Where nothing was found, say so in plain words, for example: no other referral is held for the patient."))
    source: str = Field("-", description="The record the fact comes from, by id: the referral, the patient, the service table, "
                                         "another referral or an appointment. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "met when the criterion is kept. not met when it is not. disagree when two records give different words and neither "
        "is chosen. rules silent when the criteria hold nothing for the case. does not apply when the criterion does not apply "
        "(RC-6 for a routine or urgent referral, RC-9 without a flag). flag on record for the row of a flagged patient."))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class Triage(DraftModel):
    rows: list[TriageRow] = Field(..., min_length=1, description="One row for each criterion, in order, and a row of its own "
                                                                 "for a flagged patient.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the referral coordinator, the rules do not cover it (a criterion is rules silent); for "
        "the referral coordinator, the records disagree; for the referral coordinator, a two week booking is due (RC-6 not "
        "met); back to the referrer for information (RC-4 or RC-5 the only criteria not met); for the referral coordinator, a "
        "criterion not met; for the clinician to grade, every criterion met. Send the words without the word Proposal in "
        "front."))
    summary: str = Field("", description="The few lines of summary for the referral coordinator. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The access system of the simulated hospital and clinic network. It holds the service table (each clinical service "
        "with its ages, whether it offers the two week pathway and the items a referral must carry), the referral criteria "
        "RC-1 to RC-9, the referrals received with their urgency, items and letter, the appointments, the waiting list rules "
        "WL-1 to WL-8 and the waiting list entries with their clock start and pauses. For a referral one read measures every "
        "criterion; for a service one read measures every open waiting list entry, under added_by_the_organisation. The saves "
        "are drafts for a named coordinator and change no referral, appointment or waiting list entry. Three operations are "
        "changes, each made in the name of the member of staff the decision belongs to: the referral coordinator books a "
        "first appointment, a consultant of the service accepts a referral or returns it to the referrer, and a consultant "
        "of the service restarts a waiting list clock after a missed appointment."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    ref_p = Path(..., description="The referral's id, for example REF-6101.")

    def ref_or_404(referral_id: str, nothing: str = "Nothing else was looked up and nothing was saved.") -> dict:
        r = d().get("ac_referrals", {}).get(referral_id.strip().upper())
        if r is None:
            raise not_found("referral", referral_id.strip().upper(), "The access system holds no referral with that id. "
                                                                     f"{nothing}")
        return r

    def crit(cid, standing, sentence, source, **facts) -> dict:
        title = d().get("ac_referral_criteria", {}).get(cid, {}).get("title")
        return {"criterion": cid, "title": title, "standing": standing, "sentence": sentence, "source": source, "facts": facts}

    def statements(r) -> list[dict]:
        out = [{"record": "the referral form", "urgency": r.get("urgency_on_the_form")}]
        if r.get("urgency_in_the_letter"):
            out.append({"record": "the referral letter", "urgency": r["urgency_in_the_letter"]})
        return out

    def is_two_week(r) -> bool:
        """Whether any record states two week, or the consultant who accepted the referral graded it so."""
        return "two week" in [s["urgency"] for s in statements(r)] + [(r.get("decision") or {}).get("urgency")]

    def referrer_text(r) -> str:
        who = r.get("referring_practitioner")
        prc = practitioner_of(d(), who)
        return f"{who} {prc['name']}" if prc else (who or "no practitioner named")

    def appointments_for(rid) -> list[dict]:
        return sorted((a for a in d().get("ac_appointments", {}).values() if a.get("referral_id") == rid),
                      key=lambda a: a["at"])

    # ------------------------------------------------------------ the measures
    def rc1(r, svc):
        if svc:
            return crit("RC-1", "met", f"{r['id']} names {r['service']}, a service in the service table.", r["id"],
                        service=svc["service"])
        return crit("RC-1", "not met", f"{r['id']} names {r['service']}. The service table holds no service of that name.",
                    r["id"], service=r.get("service"))

    def rc2(r, p):
        on = r["received_on"]
        if p is None:
            return crit("RC-2", "not met", f"The register holds no patient {r.get('patient_id')}.", r["id"])
        c = cover_on(p, on)
        sentence = cover_sentence(d(), p, on).replace(long_date(on), f"{long_date(on)}, the received date", 1)
        return crit("RC-2", "met" if c else "not met", sentence, p["id"], cover_in_force=c)

    def rc3(r):
        org, who = r.get("referrer_organisation_id"), r.get("referring_practitioner")
        prc = practitioner_of(d(), who)
        if not org and prc:
            return crit("RC-3", "rules silent", (
                f"The criteria name referring practices only. The referrer of {r['id']} is {prc['id']} {prc['name']}, a "
                f"{prc['role']} in {prc.get('specialty') or 'the organisation'} of the organisation, referring from "
                f"{r.get('referred_from') or 'the hospital'}, not a practice. The criteria hold nothing for a referral from "
                "inside the organisation."), r["id"], referrer=prc["id"])
        if not org:
            return crit("RC-3", "not met", f"{r['id']} names no referring organisation.", r["id"])
        rec = organisation_of(d(), org)
        if not rec:
            return crit("RC-3", "not met", f"The register holds no organisation {org}.", r["id"], referrer=org)
        if not is_referring_practice(d(), org):
            return crit("RC-3", "not met", f"{org} {rec['name']} is a {rec['kind']} in the register, not a referring practice.",
                        r["id"], referrer=org)
        if not who:
            return crit("RC-3", "not met", f"{org} {rec['name']} is a referring practice, but {r['id']} names no referring "
                                           "practitioner.", r["id"], referrer=org)
        return crit("RC-3", "met", f"{org} {rec['name']} is a referring practice in the register, and {r['id']} names the "
                                   f"referring practitioner, {referrer_text(r)}.", r["id"], referrer=org,
                    referring_practitioner=who)

    def rc4(r, svc, two_week):
        held = [x["item"] for x in r.get("items_attached", [])]
        if not svc:
            return crit("RC-4", "rules silent", f"The service table names no service called {r['service']}, so it lists no "
                                                "items for it.", r["id"], items_held=held)
        required = svc["required_items"] + (svc["required_for_two_week"] if two_week else [])
        missing = [x for x in required if x not in held]
        if missing:
            return crit("RC-4", "not met", f"{plural(len(missing), 'required item')} missing from {r['id']}: {join(missing)}. "
                                           f"Held: {join([x for x in required if x in held])}.", r["id"],
                        items_required=required, items_held=held, items_missing=missing)
        return crit("RC-4", "met", f"Every item the service table names for {svc['service']}"
                                   f"{' and a two week referral' if two_week else ''} is attached: {join(required)}.", r["id"],
                    items_required=required, items_held=held, items_missing=[])

    def rc5(r):
        st_ = statements(r)
        said = [s["urgency"] for s in st_]
        if not any(said):
            return crit("RC-5", "not met", f"{r['id']} states no urgency.", r["id"], statements=st_)
        bad = [s for s in st_ if s["urgency"] not in URGENCIES]
        if bad:
            return crit("RC-5", "not met", f"{join([repr(s['urgency']) for s in bad])} is not one of the closed list: routine, "
                                           "urgent, two week.", r["id"], statements=st_)
        if len(set(said)) > 1:
            return crit("RC-5", "disagree", "The statements of the urgency differ: " + "; ".join(
                f"{s['urgency']} by {s['record']} of {r['id']}" for s in st_) + ". Each stands after its record; neither is "
                "chosen.", r["id"], statements=st_)
        where = " and ".join(s["record"] for s in st_)
        return crit("RC-5", "met", f"The urgency is {said[0]}, stated in {where}, one of the closed list.", r["id"],
                    statements=st_)

    def rc6(r, svc, two_week):
        if not two_week:
            return crit("RC-6", "does not apply", f"{r['id']} is not a two week referral, so the rule does not apply.", r["id"])
        received = r.get("received_on")
        if not received:
            return crit("RC-6", "not met", f"{r['id']} is a two week referral with no received date recorded.", r["id"])
        last = (date.fromisoformat(received) + timedelta(days=TWO_WEEK_DAYS)).isoformat()
        left = days_between(today(), last)
        facts = {"last_day_to_book": last, "last_day_written_out": long_date(last), "days_left": left}
        if svc and not svc["two_week_pathway"]:
            return crit("RC-6", "not met", f"{svc['service']} does not offer the two week pathway.", r["id"], **facts)
        if not svc:
            return crit("RC-6", "rules silent", f"The service table names no service called {r['service']}.", r["id"], **facts)
        firsts = [a for a in appointments_for(r["id"]) if a["state"] in BOOKED_STATES]
        if firsts:
            first = firsts[0]
            ok = first["at"][:10] <= last
            on_last = " A booking on the last day meets the rule." if first["at"][:10] == last else ""
            return crit("RC-6", "met" if ok else "not met", (
                f"The first appointment, {first['id']}, is on {long_date(first['at'])}; the last day to book is "
                f"{long_date(last)}.{on_last}" if ok else
                f"The first appointment, {first['id']}, is on {long_date(first['at'])}, after the last day to book, "
                f"{long_date(last)}."), first["id"], first_appointment=first["id"], **facts)
        if left > 0:
            when = f"The last day to book is {long_date(last)}, {plural(left, 'day')} left."
        elif left == 0:
            when = (f"The last day to book is {long_date(last)}, the day of the review: 0 days left. A booking made on "
                    f"{long_date(last)} still meets the rule; the last day has not passed.")
        else:
            when = f"The last day to book was {long_date(last)}; it passed {plural(-left, 'day')} before the day of the review."
        return crit("RC-6", "not met", f"No first appointment is booked against {r['id']}. {when}", r["id"],
                    first_appointment=None, **facts)

    def rc7(r, p, svc):
        if p is None:
            return crit("RC-7", "not met", f"The register holds no patient {r.get('patient_id')}.", r["id"])
        age = age_on(p, r["received_on"])
        facts = {"age_on_the_received_date": age}
        if not svc:
            return crit("RC-7", "rules silent", f"The service table names no service called {r['service']}, so it gives no "
                                                "ages.", p["id"], **facts)
        lo, hi = svc["youngest_age"], svc["oldest_age"]
        ages = f"{lo} and over" if hi is None and lo else ("any age" if hi is None else f"{lo} to {hi}")
        birthday = p["date_of_birth"][5:] == r["received_on"][5:]
        note = (f" The received date, {long_date(r['received_on'])}, is the patient's birthday, so the new age counts on "
                "that day.") if birthday else ""
        inside = age >= lo and (hi is None or age <= hi)
        on_limit = " It is exactly on the limit." if inside and age in (lo, hi) and ages != "any age" else ""
        return crit("RC-7", "met" if inside else "not met",
                    f"{p['id']} is {age} in whole years on the received date, {long_date(r['received_on'])}, against "
                    f"the ages of {svc['service']}, {ages}.{on_limit}{note}", p["id"], ages_of_the_service=ages,
                    birthday_on_the_received_date=birthday, **facts)

    def rc8(r, others):
        same = [o for o in others if flat(o.get("service")) == flat(r.get("service"))]
        open_ = [o for o in same if o.get("state") == "open"]
        closed = [o for o in same if o.get("state") != "open"]
        def placed(o) -> str:
            return ("an earlier" if o["received_on"] < r["received_on"] else
                    "a later" if o["received_on"] > r["received_on"] else "another")

        closed_note = (" " + "; ".join(f"{o['id']}, {placed(o)} {o['service']} referral, closed on {long_date(o['closed_on'])}, does "
                                       "not count" for o in closed if o.get("closed_on")) + ".") if closed else ""
        if open_:
            return crit("RC-8", "not met", "Another open referral is held for the same patient and service: " + "; ".join(
                f"{o['id']} from {o.get('referrer_organisation_id') or referrer_text(o)}, received "
                f"{long_date(o['received_on'])}, open" for o in open_) + "." + closed_note, open_[0]["id"],
                        open_referrals=[o["id"] for o in open_], closed_referrals=[o["id"] for o in closed])
        return crit("RC-8", "met", f"No other open {r['service']} referral is held for {r.get('patient_id')}.{closed_note}",
                    r["id"], open_referrals=[], closed_referrals=[o["id"] for o in closed])

    def rc9(r):
        f = flag_of(d(), r.get("patient_id"))
        if f:
            return crit("RC-9", "flag on record", f["sentence"] + " The flag does not change the urgency, the other criteria "
                                                                   "or the proposal.", f["patient_id"], flag_kind=f["kind"],
                        flag_reason=f["reason"])
        return crit("RC-9", "does not apply", f"The register holds no flag for {r.get('patient_id')}, so the rule does not "
                                              "apply.", r.get("patient_id"))

    def others_of(r: dict) -> list[dict]:
        return [o for o in d().get("ac_referrals", {}).values() if o.get("patient_id") == r.get("patient_id")
                and o["id"] != r["id"]]

    def measures_of(r: dict, as_two_week: bool = False) -> list[dict]:
        """Each criterion measured, in order. as_two_week measures the referral as a two week one, whatever its records state."""
        p, svc, two_week = patient_of(d(), r.get("patient_id")), service_of(d(), r.get("service")), as_two_week or is_two_week(r)
        return [rc1(r, svc), rc2(r, p), rc3(r), rc4(r, svc, two_week), rc5(r), rc6(r, svc, two_week), rc7(r, p, svc),
                rc8(r, others_of(r)), rc9(r)]

    def urgency_note(r: dict) -> str:
        note = "The system sets no urgency: the urgency is the referrer's, as each record gives it."
        graded = r.get("decision") or {}
        if graded.get("urgency"):
            note += (f" {graded['by']} {graded['name']}, {graded['role']}, graded the referral {graded['urgency']} on "
                     f"{long_date(graded['on'])}.")
        return note

    def decision_sentence(r: dict) -> str:
        x = r["decision"]
        how = f"accepted and graded {x['urgency']}" if x["decision"] == "accept" else "returned to the referrer"
        return (f"{r['id']} is decided: {how}, by {x['by']} {x['name']}, {x['role']}, on {long_date(x['on'])}. Nothing is left to "
                "propose.")

    def whole(r: dict) -> dict:
        p = patient_of(d(), r.get("patient_id"))
        svc, others, measures = service_of(d(), r.get("service")), others_of(r), measures_of(r)
        by: dict = {}
        for m in measures:
            by.setdefault(m["standing"], []).append(m["criterion"])
        flag = flag_of(d(), r.get("patient_id"))
        org = organisation_of(d(), r.get("referrer_organisation_id"))
        return {**received_only(r, DRAFTS), "added_by_the_organisation": {
            "day_of_the_review": long_date(today()),
            "received_written_out": long_date(r["received_on"]),
            "patient": ({"id": p["id"], "name": p["name"], "date_of_birth": p["date_of_birth"],
                         "date_of_birth_written_out": long_date(p["date_of_birth"]),
                         "cover_on_the_received_date": cover_on(p, r["received_on"]),
                         "flag_kind": p.get("flag_kind"), "flag_reason": p.get("flag_reason")} if p else None),
            "referrer": {"organisation": {"id": org["id"], "name": org["name"], "kind": org["kind"]} if org else None,
                         "practitioner": referrer_text(r)},
            "urgency_statements": statements(r),
            "service_table_row": svc,
            "other_referrals_of_the_patient": [{"id": o["id"], "service": o["service"], "state": o["state"],
                                                "status": o.get("status"), "received_on": o["received_on"],
                                                "closed_on": o.get("closed_on")} for o in others],
            "appointments_against_the_referral": [{"id": a["id"], "at": a["at"], "at_written_out": long_time(a["at"]),
                                                   "state": a["state"]} for a in appointments_for(r["id"])],
            "flag": flag,
            "criterion_measures": measures,
            "standing_by_criterion": {m["criterion"]: m["standing"] for m in measures},
            "standings_sentence": "; ".join(f"{k.capitalize()}: {join(v)}" for k, v in by.items()) + ".",
            "urgency_note": urgency_note(r),
            **({"decision_sentence": decision_sentence(r)} if r.get("decision") else {}),
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/referral-criteria", "get_referral_criteria", "Get the referral criteria RC-1 to RC-9 and the service table",
         "Read the referral criteria a referral is checked against, RC-1 to RC-9, each with its id, its title and its words; "
         "the closed list of urgencies (routine, urgent, two week); and the service table, each service with its youngest and "
         "oldest age (an oldest age left empty has no upper limit), whether it offers the two week pathway, the items every "
         "referral must carry and the items a two week referral adds. A booking on the last day to book meets RC-6; a cover "
         "ending on the received date is in force on that date; a birthday on the received date gives the new age. It judges "
         "no referral: the triage read of a referral does that.")
    def get_referral_criteria():
        return listing(list(d().get("ac_referral_criteria", {}).values()), urgencies=URGENCIES,
                       service_table=list(d().get("ac_services", {}).values()),
                       sentence="The referral criteria are RC-1 to RC-9, over a service table of "
                                f"{len(d().get('ac_services', {}))} services.")

    @reg(app, "get", "/referrals", "list_referrals", "List or search referrals",
         "List the referrals as received: id, patient_id, service in words, received_on, urgency_on_the_form, "
         "urgency_in_the_letter (empty when the letter states none), the referring organisation and practitioner, the items "
         "attached, the letter, status and state (open or closed). Filters, all optional: a patient, a service, a state and "
         "words. The words match any word, never all of them, over the id, the patient id, the service and the letter; with no "
         "words everything is listed. A list that finds nothing answers 200 with an empty list and a sentence. The list holds "
         "nothing worked out and no saved triage: drafts_on_file only counts them. It reads only.")
    def list_referrals(patient_id: str | None = Query(None, description="Only referrals of this patient, for example PAT-1105."),
                       service: str | None = Query(None, description="Only referrals for this service, for example orthopaedics."),
                       state: str | None = Query(None, description="open or closed."),
                       q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = []
        for r in d().get("ac_referrals", {}).values():
            if patient_id and r.get("patient_id") != patient_id.strip().upper():
                continue
            if service and flat(r.get("service")) != flat(service):
                continue
            if state and flat(r.get("state")) != flat(state):
                continue
            if want and not want & set(words(" ".join([r["id"], r.get("patient_id", ""), r.get("service", ""),
                                                       r.get("letter", "")]))):
                continue
            items.append(received_only(r, DRAFTS))
        parts = [f"{k} {v}" for k, v in (("patient", patient_id), ("service", service), ("state", state)) if v]
        if want:
            parts.append(f"any of the words {', '.join(sorted(want))}")
        looked = "; ".join(parts) or "every referral"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The access system holds no referral that matches."))

    @reg(app, "get", "/referrals/{referral_id}", "get_referral", "Get one referral as received",
         "Read one referral as the referrer sent it: id, patient_id, service in words, received_on, urgency_on_the_form, "
         "urgency_in_the_letter (empty when the letter states none; the form and the letter are kept apart), "
         "referrer_organisation_id (empty for a referral from inside the organisation, with referred_from saying where), "
         "referring_practitioner, items_attached (each with what it holds and its date), the letter, status and state, and, once "
         "a consultant has decided the referral, decision: who decided it, when and how. Nothing is worked out here: the "
         "triage read measures each criterion. Saved triages are not part of this read: drafts_on_file only counts them. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_referral(referral_id: str = ref_p):
        return received_only(ref_or_404(referral_id), DRAFTS)

    @reg(app, "get", "/referrals/{referral_id}/triage", "get_referral_triage", "Get one referral with every criterion measured",
         "Read one referral whole, in one call, with each of RC-1 to RC-9 measured. First the referral as received. Then, "
         "under added_by_the_organisation: the day of the review; the patient from the register with the date of birth, the "
         "cover on the received date and any flag with its reason; the referring organisation and practitioner; each statement "
         "of the urgency with the record that gives it (the form and the letter kept apart); the service table's row; the "
         "patient's other referrals with service and state; the appointments booked against the referral; and "
         "criterion_measures, one for each criterion with a standing in the words of the marks (met, not met, disagree, rules "
         "silent, does not apply, flag on record), a sentence, a source and the facts it turns on: the items missing, the last "
         "day to book a two week referral and the days left (0 is the last day itself, which still meets the rule if booked "
         "that day; a negative figure is days past), the age in whole years on the received date (a birthday on that date "
         "gives the new age; an age on the limit is inside), and the other open referrals for the same service (a closed one "
         "does not count). standings_sentence lists the criteria by standing. Once a consultant has decided the "
         "referral, decision_sentence says how, by whom and when, and nothing is left to propose. The read grades, accepts and "
         "rejects nothing and sets no urgency. An id the system does not hold answers 404 with the id written out.")
    def get_referral_triage(referral_id: str = ref_p):
        return whole(ref_or_404(referral_id))

    @reg(app, "get", "/referrals/{referral_id}/triages", "list_referral_triages", "List the triages saved on a referral",
         "Read every triage saved on one referral, oldest first, each with its version number, who wrote it and when, its rows "
         "(criterion, what the referral shows, source, mark), its proposal and its summary. A saved triage is a proposal for "
         "the referral coordinator, not a decision. With none saved the list is empty and a sentence says so. An id the system "
         "does not hold answers 404 with the id written out.")
    def list_referral_triages(referral_id: str = ref_p):
        r = ref_or_404(referral_id)
        items = r.get("triage_drafts", [])
        return listing(items, referral_id=r["id"], sentence=(
            f"{plural(len(items), 'saved triage')} on {r['id']}." if items else f"No referral triage is saved on {r['id']}."))

    @reg(app, "post", "/referrals/{referral_id}/triages", "save_referral_triage",
         "Save a triage of a referral for the referral coordinator (draft)",
         "Save the triage of one referral: one row for each criterion and a row of its own for a flagged patient, each with "
         "what the referral shows, the source and a mark (met, not met, disagree, rules silent, does not apply, flag on "
         "record), then the proposal (for the clinician to grade, every criterion met; for the referral coordinator, a two "
         "week booking is due; back to the referrer for information; for the referral coordinator, a criterion not met; for "
         "the referral coordinator, the records disagree; for the referral coordinator, the rules do not cover it) and an "
         "optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions "
         "kept. It changes nothing else: the referral's status and urgency stay as they were, and nothing is graded, accepted, "
         "rejected or booked. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or "
         "no row is sent. An id the system does not hold answers 404 and nothing is saved.")
    def save_referral_triage(body: Triage, referral_id: str = ref_p):
        r = ref_or_404(referral_id)
        v = st.add_draft(r, "triage_drafts", {"referral_id": r["id"], "rows": [x.model_dump() for x in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "referral_id": r["id"], "draft": v,
                "message": f"Triage version {v['version']} is saved on {r['id']} as a draft. The referral itself is unchanged."}

    # ------------------------------------------------------------ appointments
    @reg(app, "get", "/appointments", "list_appointments", "List appointments",
         "List the appointments: id, patient_id, referral_id (empty for a follow-up after an admission), service, at (date and "
         "time), location (a clinic id, the hospital, or telephone), kind (outpatient appointment, telephone assessment, "
         "follow-up appointment), state (booked, attended, did not attend, cancelled by the hospital, cancelled by the patient) "
         "and a note, and, on one booked here, booking: who booked it and when, and cancelled_because once the referral it was "
         "booked against is returned. Filters, all optional: a patient, a referral and a state. A list that finds nothing "
         "answers 200 with an empty list and a sentence. It reads only and books nothing.")
    def list_appointments(patient_id: str | None = Query(None, description="Only this patient's appointments, for example PAT-1114."),
                          referral_id: str | None = Query(None, description="Only appointments against this referral, for example REF-6124."),
                          state: str | None = Query(None, description="Only appointments in this state, for example did not attend.")):
        items = [a for a in d().get("ac_appointments", {}).values()
                 if (not patient_id or a.get("patient_id") == patient_id.strip().upper())
                 and (not referral_id or a.get("referral_id") == referral_id.strip().upper())
                 and (not state or flat(a.get("state")) == flat(state))]
        parts = [f"{k} {v}" for k, v in (("patient", patient_id), ("referral", referral_id), ("state", state)) if v]
        looked = "; ".join(parts) or "every appointment"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The access system holds no appointment that matches."))

    @reg(app, "get", "/appointments/{appointment_id}", "get_appointment", "Get one appointment",
         "Read one appointment: id, patient_id, referral_id, service, at, location, kind, state and note, on one booked here "
         "booking and any cancelled_because, and under added_by_the_organisation the date and time written out and the location "
         "by name. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_appointment(appointment_id: str = Path(..., description="The appointment id, for example APT-6206.")):
        a = appointment_of(d(), appointment_id)
        if a is None:
            raise not_found("appointment", appointment_id.strip().upper(),
                            "The access system holds no appointment with that id. Nothing else was looked up.")
        return {**a, "added_by_the_organisation": {"at_written_out": long_time(a["at"]),
                                                   "location_name": name_of(d(), a.get("location")) or a.get("location")}}

    measure_entry = access_waiting.register(app, ctx)
    access_noshow.register(app, ctx)
    access_changes.register(app, ctx, referral_of=ref_or_404, measures_of=measures_of, appointments_for=appointments_for,
                            booked_states=BOOKED_STATES, measure_entry=measure_entry)
    return app
