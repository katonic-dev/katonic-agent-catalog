"""Quality, part 3: practitioner credentialing files, the privileges register and the privileges rules CP-1 to CP-9
(Credentialing and Privileges Check). Registered on the quality app by quality.build.

For a file the system works out whether the registration is active today and with which body, whether the indemnity and each
training certificate are in date with the days since any expiry, each item expiring within the 90-day window, per privilege
asked the cases logged as primary operator in the 24 months up to today against the minimum, whether the supervisor holds
the privilege today, the references received, where two records give different values, and where the rules hold nothing.
The check grants, holds or refuses no privilege beyond what the privileges register shows. A decision on a request is a
change, in quality_changes.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_quality import (COUNCIL, FIRST, MINIMUM_CASES, PRIVILEGES, REFERENCE_YEARS, SUPERVISED_MONTHS, TRAINING, WITHIN_DAYS,
                            logbook_window_start)
from ..seed_registry import name_of, years_before
from .flow_shared import DraftModel, clean_proposal, flat, join, plural, received_only
from .quality_shared import measure, practitioner_brief, who

DRAFTS = {"check_drafts": "credentialing_checks"}
MARK = Literal["met", "not met", "missing", "within 90 days", "recorded", "not a privilege", "does not apply", "disagree",
               "rules silent"]
MET_ALL, NOT_MET = "for the credentials committee, every requirement met", "for the credentials committee, a requirement not met"
SEND, DISAGREE = "back to the practitioner, documents to send", "for the medical staffing officer, the records disagree"
SILENT = "for the medical staffing officer, the rules are silent"
PROPOSAL = Literal["for the credentials committee, every requirement met", "for the credentials committee, a requirement not met",
                   "back to the practitioner, documents to send", "for the medical staffing officer, the records disagree",
                   "for the medical staffing officer, the rules are silent"]
RULES = [f"CP-{n}" for n in range(1, 9)]


class CheckRow(DraftModel):
    requirement: str = Field(..., min_length=1, description=(
        "The requirement the row sets out, for example: the privileges asked, registration, indemnity, safeguarding training, "
        "case numbers for gastroscopy, a qualification held, supervised period, references."))
    what_the_file_shows: str = Field(..., min_length=1, description=(
        "What the file shows, in one line, with the dates and counts as the system gave them. Where nothing is held, say so in "
        "plain words, for example: no supervisor named."))
    rule: str = Field("-", description="The rule the row turns on, for example CP-5. A hyphen when there is none.")
    source: str = Field("-", description="The record the fact comes from: the file, the privileges register, the register check. "
                                         "A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "One of: met, not met, missing, within 90 days, recorded, not a privilege, does not apply, disagree, rules silent."))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class Check(DraftModel):
    rows: list[CheckRow] = Field(..., min_length=1, description=(
        "The first row gives the privileges asked and the request (first or renewal), marked recorded; then one row for each "
        "requirement."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the medical staffing officer, the rules are silent; for the medical staffing officer, the "
        "records disagree; for the credentials committee, a requirement not met (CP-1, CP-5 or CP-7 not met); back to the "
        "practitioner, documents to send (CP-2, CP-3 or CP-8 not met); for the credentials committee, every requirement met. "
        "Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the medical staffing officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def privilege_text(code: str) -> str:
    return f"{PRIVILEGES.get(code, 'a privilege not in the privileges table')} ({code})"


def register(app, ctx: Ctx):
    """Register the operations. Returns the check of a file, which the decision on it asks again."""
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    crd_p = Path(..., description="The credentialing file's id, for example CRD-9301.")

    def crd_or_404(file_id: str) -> dict:
        f = d().get("ql_credentialing_files", {}).get(file_id.strip().upper())
        if f is None:
            raise not_found("credentialing file", file_id.strip().upper(),
                            "The quality system holds no credentialing file with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return f

    def grants_of(practitioner_id: str) -> list[dict]:
        return [g for g in d().get("ql_privileges", {}).values() if g.get("practitioner_id") == practitioner_id]

    def holds_today(practitioner_id: str | None, code: str) -> dict | None:
        for g in grants_of(practitioner_id or ""):
            if g["procedure_code"] == code and g["first_day"] <= today() <= g["last_day"]:
                return g
        return None

    def window_end() -> str:
        return (st.settings.health_today + timedelta(days=WITHIN_DAYS)).isoformat()

    def expiry_measure(item: str, rule: str, expires: str, source: str, what: str) -> dict:
        """An item that is in date up to and including its expiry date, with the 90-day window of CP-4."""
        if expires < today():
            since = days_between(expires, today())
            return measure(item, rule, "not met", f"{what} ended on {long_date(expires)}, {plural(since, 'day')} before the "
                                                  "check: not in date.", source, expires_on=expires, in_date=False,
                           days_since_expiry=since, within_90_days=False)
        on_today = (", the day of the check; it is in date up to and including its expiry date" if expires == today() else "")
        if expires <= window_end():
            return measure(item, rule, "within 90 days", f"{what} expires on {long_date(expires)}{on_today}: in date, and "
                                                         f"within the 90 days to {long_date(window_end())} (CP-4). The mark does "
                                                         "not count against the request.", source, expires_on=expires,
                           in_date=True, within_90_days=True)
        nineties = (" It falls on the 91st day after the check, outside the window, and is not marked (CP-4)."
                    if days_between(today(), expires) == WITHIN_DAYS + 1 else "")
        return measure(item, rule, "met", f"{what} runs to {long_date(expires)}: in date.{nineties}", source, expires_on=expires,
                       in_date=True, within_90_days=False)

    # ------------------------------------------------------------ the measures of a file
    def check_of(f: dict) -> dict:
        fid, prc, first = f["id"], f["practitioner_id"], f["request"] == FIRST
        out: list[dict] = []
        asked = f.get("privileges_asked", [])
        grant_words = []
        for code in asked:
            g = next((x for x in grants_of(prc) if x["procedure_code"] == code), None)
            grant_words.append(f"{privilege_text(code)}" + (f", granted to {long_date(g['last_day'])} in the privileges "
                                                            "register" if g else ", not granted in the privileges register"))
        out.append(measure("the privileges asked", "-", "recorded",
                           f"{'First request at Halverne Health' if first else 'Renewal'} of " + "; ".join(grant_words) + ".", fid,
                           request=f["request"], privileges_asked=asked))

        # CP-1 registration
        regs = f.get("registrations", [])
        council = [r for r in regs if r.get("body") == COUNCIL]
        if not council and regs:
            others = join(f"the {r['body']} (expires {long_date(r['records'][0]['expires_on'])})" for r in regs)
            out.append(measure("registration", "CP-1", "rules silent", (
                f"The file holds a registration with {others} and none with the {COUNCIL}. The rule names only the {COUNCIL} "
                "and holds nothing on a registration with a body of another country."), fid, bodies=[r["body"] for r in regs]))
        elif not council:
            out.append(measure("registration", "CP-1", "not met", f"No registration with the {COUNCIL} is in the file.", fid))
        else:
            r = council[0]
            values = {x["expires_on"] for x in r.get("records", [])}
            if len(values) > 1:
                parts, actives, marks = [], [], []
                for x in r["records"]:
                    by = (f"by the check of the Council's register recorded by {x.get('checked_by')} on "
                          f"{long_date(x['checked_on'])}" if x.get("checked_on") else "by the file's copy of the certificate")
                    within = today() <= x["expires_on"] <= window_end()
                    parts.append(f"expires {long_date(x['expires_on'])} {by}" + (", which would mark it within 90 days" if within
                                                                                  else ""))
                    actives.append(x["expires_on"] >= today())
                act = ("Active today by either record." if all(actives) else
                       ("Not active today by either record." if not any(actives) else "Active today by one record only."))
                out.append(measure("registration", "CP-1", "disagree", (
                    f"{COUNCIL} registration {r['number']}: " + "; ".join(parts) + f". Both stand; neither is chosen (CP-9). "
                    f"{act}"), fid, body=COUNCIL, records=r["records"], active_by_each=actives))
            else:
                m = expiry_measure("registration", "CP-1", r["records"][0]["expires_on"], fid,
                                   f"The {COUNCIL} registration {r['number']}")
                if m["standing"] != "not met":
                    m["sentence"] = m["sentence"].replace(": in date", ": active")
                out.append(m)

        # CP-2 indemnity
        ind = f.get("indemnity") or {}
        if not ind.get("ends_on"):
            out.append(measure("indemnity", "CP-2", "missing", "No indemnity certificate is in the file.", fid))
        else:
            m = expiry_measure("indemnity", "CP-2", ind["ends_on"], fid, "The indemnity cover")
            if m["standing"] == "not met":
                m["sentence"] += " A current certificate is the document to send."
            out.append(m)

        # CP-3 training
        held = {x["course"]: x for x in f.get("training", [])}
        for course in TRAINING:
            x = held.get(course)
            if x is None:
                out.append(measure(f"{course} training", "CP-3", "missing", f"No {course} training certificate is in the file.", fid))
            else:
                m = expiry_measure(f"{course} training", "CP-3", x["expires_on"], fid, f"The {course} training certificate")
                if m["standing"] == "not met":
                    m["sentence"] += " A current certificate is the document to send."
                out.append(m)

        # CP-5 case numbers
        since = logbook_window_start(st.settings.health_today)
        lines = (f.get("logbook") or {}).get("lines", [])
        for code in asked:
            minimum = MINIMUM_CASES.get(code)
            mine = [x for x in lines if x["procedure_code"] == code and x.get("role") == "primary operator"]
            inside = sum(x["cases"] for x in mine if x["from"] >= since)
            before = sum(x["cases"] for x in mine if x["to"] < since)
            if minimum is None:
                out.append(measure(f"case numbers for {privilege_text(code)}", "CP-5", "rules silent", (
                    f"The privileges table gives no minimum for {code}: the rules hold nothing on it. {inside} cases logged "
                    f"since {long_date(since)}."), fid, procedure_code=code, cases_in_window=inside))
                continue
            diff = inside - minimum
            if diff > 0:
                s = f"{inside} cases as primary operator on or after {long_date(since)} against the minimum of {minimum}: {diff} over."
            elif diff == 0:
                s = (f"{inside} cases as primary operator on or after {long_date(since)} against the minimum of {minimum}: exactly "
                     "the minimum, and a count equal to the minimum meets it.")
            else:
                s = (f"{inside} cases as primary operator on or after {long_date(since)} against the minimum of {minimum}: "
                     f"{-diff} short.")
            if before:
                s += f" {before} earlier cases, before {long_date(since)}, are listed and not counted."
            out.append(measure(f"case numbers for {privilege_text(code)}", "CP-5", "met" if diff >= 0 else "not met", s, fid,
                               procedure_code=code, minimum=minimum, cases_in_window=inside, cases_before_window=before,
                               difference=diff, window_starts=since))

        # CP-6 qualifications
        quals = f.get("qualifications", [])
        if quals:
            for q in quals:
                out.append(measure(q["name"], "CP-6", "not a privilege", (
                    f"{q['name'].capitalize()}, of {long_date(q['on'])}, is recorded as held. It is not a privilege: no privilege "
                    "was asked or granted for it, and the check reads only the privileges asked."), fid, held_since=q["on"]))
        else:
            out.append(measure("qualifications held", "CP-6", "does not apply", "No qualification or certificate beyond the "
                                                                                "registration and training is in the file.", fid))

        # CP-7 supervised period
        sup = f.get("supervisor_id")
        if not first:
            out.append(measure("supervised period", "CP-7", "does not apply", "A renewal: the supervised period does not apply.",
                               fid))
        elif not sup:
            out.append(measure("supervised period", "CP-7", "not met", f"No supervisor is named for the first {SUPERVISED_MONTHS} "
                                                                       "months.", fid))
        else:
            missing = [code for code in asked if not holds_today(sup, code)]
            if missing:
                out.append(measure("supervised period", "CP-7", "not met", (
                    f"{who(d(), sup)} is named as supervisor and does not hold {join(privilege_text(c) for c in missing)} in the "
                    "privileges register today."), "the privileges register", supervisor_id=sup))
            else:
                held_to = join(f"{privilege_text(c)} to {long_date(holds_today(sup, c)['last_day'])}" for c in asked)
                out.append(measure("supervised period", "CP-7", "met", (
                    f"A supervised period of {SUPERVISED_MONTHS} months under {who(d(), sup)}, who holds {held_to} in the "
                    "privileges register today."), "the privileges register", supervisor_id=sup))

        # CP-8 references
        refs = f.get("references", [])
        if not first:
            out.append(measure("references", "CP-8", "does not apply", "A renewal: references do not apply.", fid))
        else:
            earliest = years_before(f["received_on"], REFERENCE_YEARS)
            good = [r for r in refs if r.get("received_on") and r.get("signed")
                    and r.get("worked_with_the_practitioner_to", "") >= earliest]
            words_ = "; ".join(f"{r['from']}, received {long_date(r['received_on'])}, " + ("signed" if r.get("signed") else "not signed")
                          for r in refs if r.get("received_on"))
            if len(good) >= 2:
                out.append(measure("references", "CP-8", "met", f"{plural(len(good), 'reference')} received and signed: {words_}.",
                                   fid, received=len(good)))
            else:
                received = [r for r in refs if r.get("received_on")]
                out.append(measure("references", "CP-8", "missing" if len(received) < 2 else "not met", (
                    f"{plural(len(good), 'reference')} received and signed of the 2 needed" + (f": {words_}." if words_ else ".")
                    + f" {plural(2 - len(good), 'reference')} missing."), fid, received=len(good)))

        # standing per rule and the proposal
        def rule_standing(rule: str) -> str:
            ss = [m["standing"] for m in out if m["rule"] == rule]
            if not ss:
                return "does not apply"
            for s in ("rules silent", "disagree", "not met", "missing"):
                if s in ss:
                    return s
            if all(s == "does not apply" for s in ss):
                return "does not apply"
            if rule == "CP-6":
                return "recorded"
            return "met"

        by = {r: rule_standing(r) for r in RULES if r != "CP-4"}
        within = [m for m in out if m["standing"] == "within 90 days"]
        by["CP-4"] = "within 90 days" if within else "does not apply"
        by = {r: by[r] for r in RULES}
        values = set(by.values())
        if "rules silent" in values:
            proposal = SILENT
        elif "disagree" in values:
            proposal = DISAGREE
        elif any(by[r] in ("not met", "missing") for r in ("CP-1", "CP-5", "CP-7")):
            proposal = NOT_MET
        elif any(by[r] in ("not met", "missing") for r in ("CP-2", "CP-3", "CP-8")):
            proposal = SEND
        else:
            proposal = MET_ALL
        return {"requirement_measures": out, "standing_by_rule": by,
                "within_90_days": [{"item": m["item"], "expires_on": m["facts"]["expires_on"],
                                    "expires_on_written_out": long_date(m["facts"]["expires_on"])} for m in within],
                "proposal_the_rules_give": proposal}

    def decision_sentence(f: dict) -> str:
        x = f["decision"]
        how = f"granted to {long_date(x['last_day'])}" if x["decision"] == "grant" else "declined"
        return (f"{f['id']} is decided: {how}, by {x['by']} {x['name']}, {x['role']}, on {long_date(x['on'])}. Nothing is left to "
                "propose.")

    def whole(f: dict) -> dict:
        m = check_of(f)
        if f.get("decision"):
            m.update(proposal_the_rules_give=None, decision_sentence=decision_sentence(f))
        since = logbook_window_start(st.settings.health_today)
        return {**received_only(f, DRAFTS), "added_by_the_organisation": {
            "day_of_the_check": long_date(today()),
            "window_of_90_days_ends": long_date(window_end()),
            "logbook_counts_from": long_date(since),
            "practitioner": practitioner_brief(d(), f.get("practitioner_id")),
            "supervisor": practitioner_brief(d(), f.get("supervisor_id")),
            "grants_in_the_privileges_register": [{**g, "first_day_written_out": long_date(g["first_day"]),
                                                   "last_day_written_out": long_date(g["last_day"]),
                                                   "held_today": g["first_day"] <= today() <= g["last_day"]}
                                                  for g in grants_of(f.get("practitioner_id"))],
            "supervisor_grants": [{**g, "last_day_written_out": long_date(g["last_day"]),
                                   "held_today": g["first_day"] <= today() <= g["last_day"]}
                                  for g in grants_of(f.get("supervisor_id") or "")],
            **m,
            "note": "This check grants nothing and refuses nothing. The medical staffing officer prepares the file and the "
                    "credentials committee decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/privileges-rules", "get_privileges_rules", "Get the privileges rules CP-1 to CP-9 and the minimum cases",
         "Read the privileges rules CP-1 to CP-9, each with its id, title and words, and the privileges table: each privilege "
         "by procedure code with its name and the minimum cases as primary operator in the 24 months up to the day of the "
         "check. A registration, cover or certificate is in date up to and including its expiry date; an expiry on the 90th day "
         "after the check is within 90 days and one on the 91st is not; a count equal to the minimum meets it. It judges no "
         "file: the check read of a file does that.")
    def get_privileges_rules():
        table = [{"procedure_code": c, "privilege": PRIVILEGES[c], "minimum_cases": MINIMUM_CASES[c]} for c in PRIVILEGES]
        return listing(list(d().get("ql_privileges_rules", {}).values()), privileges_table=table,
                       logbook_counts_from=long_date(logbook_window_start(st.settings.health_today)),
                       sentence="The privileges rules are CP-1 to CP-9.")

    @reg(app, "get", "/privileges", "list_privileges", "List the privileges register",
         "List the privileges register: each privilege granted, with the practitioner, the procedure code, the privilege, the "
         "first day and the last day, the file it was granted through where the register gives one, the supervisor and the last "
         "day of the supervised months where a first request was granted through a decision, and whether it is held on "
         "the organisation date (first day to last day, both counted). A grant has no id: it is read by practitioner and code. "
         "Filters, both optional: a practitioner and a procedure code. A list that finds nothing answers 200 with an empty list "
         "and a sentence. It reads only and grants nothing.")
    def list_privileges(practitioner_id: str | None = Query(None, description="Only this practitioner's grants, for example PRC-201."),
                        procedure_code: str | None = Query(None, description="Only this procedure code, for example HX-PK210.")):
        items = [{**g, "held_today": g["first_day"] <= today() <= g["last_day"]} for g in d().get("ql_privileges", {}).values()
                 if (not practitioner_id or g["practitioner_id"] == practitioner_id.strip().upper())
                 and (not procedure_code or g["procedure_code"] == procedure_code.strip().upper())]
        parts = [f"{k} {v}" for k, v in (("practitioner", practitioner_id), ("procedure code", procedure_code)) if v]
        looked = "; ".join(parts) or "every grant"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The privileges register holds no grant that matches."))

    @reg(app, "get", "/credentialing-files", "list_credentialing_files", "List credentialing files",
         "List the credentialing files as held: id, practitioner_id, request (first request at Halverne Health, or renewal), "
         "privileges_asked, received_on, state (open; decided by the credentials committee), decided_on, registrations, "
         "indemnity, training, logbook, qualifications, references, supervisor_id and, where a decision was recorded by the "
         "chair, decision. Filters, both optional: a practitioner and a state. A list that "
         "finds nothing answers 200 with an empty list and a sentence. Saved checks are not listed: drafts_on_file counts them. "
         "It reads only.")
    def list_credentialing_files(practitioner_id: str | None = Query(None, description="Only this practitioner's files, for example PRC-241."),
                                 state: str | None = Query(None, description="open; or decided by the credentials committee.")):
        items = [received_only(f, DRAFTS) for f in d().get("ql_credentialing_files", {}).values()
                 if (not practitioner_id or f["practitioner_id"] == practitioner_id.strip().upper())
                 and (not state or flat(f.get("state")) == flat(state))]
        parts = [f"{k} {v}" for k, v in (("practitioner", practitioner_id), ("state", state)) if v]
        looked = "; ".join(parts) or "every credentialing file"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The quality system holds no credentialing file that matches."))

    @reg(app, "get", "/credentialing-files/{file_id}", "get_credentialing_file", "Get one credentialing file as held",
         "Read one credentialing file as held: id, practitioner_id, request, privileges_asked, received_on, state, decided_on, "
         "registrations (each with its body, number and records: the copy of the certificate in the file and any check of the "
         "body's register, with who checked and when, each with an expiry date), indemnity (end date), training (the three "
         "certificates with their expiry dates), logbook (where it was kept and its lines: procedure code, role, the run of days "
         "and the cases), qualifications, references (who from, received date, signed), supervisor_id and, where a decision was "
         "recorded by the chair, decision (who, the day, grant or decline, the last day, the reason). Nothing is worked out "
         "here: the check read does that. Saved checks are not part of this read: drafts_on_file only counts them. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_credentialing_file(file_id: str = crd_p):
        return received_only(crd_or_404(file_id), DRAFTS)

    @reg(app, "get", "/credentialing-files/{file_id}/check", "get_credentialing_check",
         "Get one credentialing file whole, with the privileges rules worked out",
         "Read one credentialing file whole, in one call. First the file as held. Then, under added_by_the_organisation: the "
         "practitioner and any supervisor from the register; the practitioner's and the supervisor's grants in the privileges "
         "register with whether each is held today; the end of the 90-day window; the first day the logbook counts; "
         "requirement_measures, one per requirement, the first giving the privileges asked and the request, each with the rule, "
         "a standing in the words of the marks (met, not met, missing, within 90 days, recorded, not a privilege, does not "
         "apply, disagree, rules silent), a sentence, a source and the facts: whether the registration is active today and with "
         "which body (active up to and including its expiry date), whether the indemnity and each training certificate are in "
         "date with the days since any expiry, each item expiring on or before the 90th day after the check marked within 90 "
         "days (the 91st day is not marked), per privilege asked the cases as primary operator on or after the first counted "
         "day against the minimum with the difference and the earlier cases not counted (a count equal to the minimum meets "
         "it), each qualification recorded as held and not a privilege, whether the supervisor holds the privilege today, the "
         "references received and signed, the sentence where two records give different values (both stand, neither chosen) "
         "and the sentence where the rules hold nothing; standing_by_rule; within_90_days; and proposal_the_rules_give. "
         "Once the chair has recorded a decision on the file the proposal is empty, and decision_sentence says what was decided, "
         "by whom and when. The read grants nothing and refuses nothing. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_credentialing_check(file_id: str = crd_p):
        return whole(crd_or_404(file_id))

    @reg(app, "get", "/credentialing-files/{file_id}/checks", "list_credentialing_checks",
         "List the credentialing checks saved on a file",
         "Read every check saved on one credentialing file, oldest first, each with its version number, who wrote it and when, "
         "its rows (requirement, what the file shows, rule, source, mark), its proposal and its summary. A saved check is a "
         "proposal for the medical staffing officer, not a decision. With none saved the list is empty and a sentence says so. "
         "An id the system does not hold answers 404 with the id written out.")
    def list_credentialing_checks(file_id: str = crd_p):
        f = crd_or_404(file_id)
        items = f.get("check_drafts", [])
        return listing(items, file_id=f["id"], sentence=(
            f"{plural(len(items), 'saved check')} on {f['id']}." if items else f"No credentialing check is saved on {f['id']}."))

    @reg(app, "post", "/credentialing-files/{file_id}/checks", "save_credentialing_check",
         "Save a credentialing check for the medical staffing officer (draft)",
         "Save the check of one credentialing file: the first row the privileges asked and the request, then one row for each "
         "requirement, each with what the file shows, the rule, the source and a mark (met, not met, missing, within 90 days, "
         "recorded, not a privilege, does not apply, disagree, rules silent), then the proposal (for the credentials committee, "
         "every requirement met; for the credentials committee, a requirement not met; back to the practitioner, documents to "
         "send; for the medical staffing officer, the records disagree; for the medical staffing officer, the rules are silent) "
         "and an optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions "
         "kept. It changes nothing else: no privilege is granted or refused and the privileges register stays as it was. "
         "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An "
         "id the system does not hold answers 404 and nothing is saved.")
    def save_credentialing_check(body: Check, file_id: str = crd_p):
        f = crd_or_404(file_id)
        v = st.add_draft(f, "check_drafts", {"file_id": f["id"], "rows": [x.model_dump() for x in body.rows],
                                             "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "file_id": f["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {f['id']} as a draft. The file itself is unchanged and "
                           "nothing was granted or refused."}

    return check_of
