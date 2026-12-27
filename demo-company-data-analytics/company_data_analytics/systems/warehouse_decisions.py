"""Data warehouse, the decisions part: the changes a member of staff makes in this system, and the rules of who
decides. A request for access is approved or declined, a grant under recertification is kept or revoked, and a scanned
column is confirmed as personal data or not. The helper of every change is decisions.py.

The classification register is the data catalogue's, so a confirmed column is written on the table there.
"""

from datetime import timedelta
from typing import ClassVar, Literal

from fastapi import Path
from pydantic import Field, model_validator

from ..common import Ctx, conflict, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date
from ..seed_register import employee_of, named
from ..seed_warehouse_decisions import SET
from . import warehouse_access, warehouse_grants, warehouse_scans
from . import decisions as D
from .shared import join, plural, received_only

NOT_GRANTED, NOT_CHANGED = "Nothing was granted.", "Nothing was changed."


class AccessBody(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("decline",)
    draft_version: D.Version
    decision: Literal["approve", "decline"] = Field(..., description="approve or decline. To decline needs a reason.")
    days: D.Whole = Field(None, json_schema_extra=lambda form: form.pop("default", None), description=(
        "How many days to approve, where it is fewer than asked. Left out, it is the days asked, or the fewest an "
        "earlier approver gave. It goes with an approval only."))
    reason: D.Reason = ""
    note: D.Note = ""

    @model_validator(mode="after")
    def _days_go_with_an_approval(self):
        if self.decision == "decline" and self.days is not None:
            raise ValueError(f"days: a number of days goes with an approval only. {D.CLOSING}")
        return self


class GrantBody(D.StaffBody):
    draft_version: D.Version
    decision: Literal["keep", "revoke"] = Field(..., description="keep or revoke.")
    reason: D.Reason = ""
    note: D.Note = ""


class ColumnBody(D.StaffBody):
    draft_version: D.Version
    decision: Literal["personal", "not personal"] = Field(..., description=(
        "personal or not personal. To say not personal needs a reason, for the column matches a personal data pattern."))
    reason: D.Reason = ""
    note: D.Note = ""

    @model_validator(mode="after")
    def _not_personal_gives_a_reason(self):
        if self.decision == "not personal" and not self.reason:
            raise ValueError(f"reason: to say not personal needs a reason. {D.CLOSING}")
        return self


def policy_for(d: dict, classification: str) -> dict:
    return next(p for p in d["wh_access_policy"].values() if p["classification"] == classification)


def install(app, ctx: Ctx):
    st = ctx.store
    D.authority_read(app, st, "warehouse", SET)

    def measures_of(operation_id: str, ident: str) -> dict:
        return {m["item"]: m for m in D.measured(app, operation_id, ident)["added_by_the_company"]["measures"]}

    @reg(app, "post", "/access-requests/{access_request_id}/decision", "decide_access_request",
         "Approve or decline an access request (change)",
         "Record one approval of an access request, or decline it, in the name of a member of staff. The data owner of "
         "the table approves; for a restricted table the data governance lead as well, for a personal table the privacy "
         "steward as well, and for a department the access policy does not list the data governance lead as well, with a "
         "reason in every approval. An approval counts for the draft version it was given on, so all of them are given on "
         "one version. With the last one the access is granted: the columns of the least access the review works out, "
         "never more, for the fewest days any approver gave, from the company date. A grant on a restricted or personal "
         "table is added to the grants; for an internal table the request holds the columns and the end date, for the "
         "grants hold no internal table. One decision to decline settles the request. The answer gives the decision, "
         "still_needed (who has yet to approve), the grant or null, and the request. No real access is given and no one is "
         "told. To decline with no reason, or with a number of days, is refused with 422. " + D.refused_when(
             "access request", NOT_GRANTED, "the request is decided already", "the person already approved on this draft version",
             "the person's approval is not one the request needs", "it is the person's own request, which their line "
             "manager decides", "the draft version is not saved", "the draft no longer agrees with the records",
             "an approval of access the policy does not allow gives no reason", "the days are more than were asked",
             "the days are more than the policy allows", "the least access leaves no column to grant"))
    def decide_access_request(body: AccessBody, access_request_id: str = Path(
            ..., description="The access request's id, for example DTY-805.")):
        with st.lock:
            d = st.data
            r = D.record_or_404(d["wh_access_requests"], "access request", access_request_id, NOT_GRANTED)
            D.person_or_404(d, body.decided_by, NOT_GRANTED)
            D.once(d, r, NOT_GRANTED)
            given = [a for a in r.get("approvals", []) if a["draft_version"] == body.draft_version]
            D.given_once(d, {**r, "approvals": given}, body.decided_by, NOT_GRANTED)

            by = measures_of("get_access_request_review", r["id"])
            table = d["ca_tables"][r["table_id"]]
            policy, exception = policy_for(d, table["classification"]), by["DT-AR-1"]["standing"] == "not allowed"
            roles = tuple(h["as"] for h in D.authority_rules(d)["DT-AU-12"]["held_by"]
                          if h["when"] == f"the table is {table['classification']}")
            held = D.deciders(d, r, {"DT-AU-11": None, "DT-AU-12": roles, **({"DT-AU-13": None} if exception else {})},
                              own=(r["requested_by"],))
            seat = D.must_decide(d, held, body.decided_by, NOT_GRANTED)
            draft = D.saved_draft(r, "check_drafts", body.draft_version, "access request check", NOT_GRANTED)
            D.draft_agrees(draft, list(by.values()), NOT_GRANTED)

            who = {"decided_by": body.decided_by, "held_as": seat["as"], "draft_version": body.draft_version,
                   "reason": body.reason, "note": body.note}
            answer = {"applied": True, "kind": "change", "access_request_id": r["id"]}
            if body.decision == "decline":
                r["status"] = "declined"
                made = D.decide(st, r, decision="decline", rule_ids=seat["rule_ids"], **who)
                return {**answer, "decision": made, "still_needed": [], "grant": None,
                        "access_request": received_only(r, warehouse_access.DRAFTS), "message": (
                            f"{r['id']} is declined by {named(d, body.decided_by)}, {seat['as']}, in the simulated "
                            f"company. No access is granted. get_access_request_review shows the decision.")}

            if exception and not body.reason:
                raise conflict(f"{by['DT-AR-1']['sentence']} An approval of access the policy does not allow is an exception "
                               f"and gives a reason (DT-AR-1, DT-AU-13). {NOT_GRANTED}")
            if body.days is not None and body.days > r["days"]:
                raise conflict(f"{r['id']} asks for {plural(r['days'], 'day')}, and an approval gives no more than was asked "
                               f"(DT-AR-3). {NOT_GRANTED}")
            days = body.days or min([r["days"], *(a["days"] for a in given)])
            if days > policy["most_days"]:
                raise conflict(f"{by['DT-AR-3']['sentence']} Give days, {policy['most_days']} at most, to approve it for "
                               f"fewer (DT-AR-3). {NOT_GRANTED}")
            least = by["DT-AR-2"]["facts"]["least"]
            if not least:
                raise conflict(f"{by['DT-AR-2']['sentence']} That leaves no column to grant (DT-AR-2). {NOT_GRANTED}")

            made = D.decide(st, r, decision="approve", rule_ids=seat["rule_ids"], field="approvals", one_of_several=True,
                            days=days, **who)
            given.append(made)
            waiting = D.still_to_decide(held, {"approvals": given})
            if waiting:
                r["status"] = f"awaiting the {join(s['as'] for s in waiting)}"
                st.save()
                needed = [{**s, "name": named(d, s["employee_id"]) if s["employee_id"] else None} for s in waiting]
                return {**answer, "decision": made, "still_needed": needed, "grant": None,
                        "access_request": received_only(r, warehouse_access.DRAFTS), "message": (
                            f"The approval of {named(d, body.decided_by)}, {seat['as']}, is recorded on {r['id']} in the "
                            f"simulated company. No access is granted yet: it still needs {join(s['name'] or 'the ' + s['as'] for s in needed)}, "
                            f"on draft version {body.draft_version}.")}

            days, today = min(a["days"] for a in given), st.settings.company_today
            ends_on, grant = (today + timedelta(days=days)).isoformat(), None
            if table["classification"] in warehouse_grants.SENSITIVE:
                gid = st.next_free("grant", 91, d["wh_grants"], lambda n: f"DTGR-{n}")
                grant = d["wh_grants"][gid] = {
                    "id": gid, "holder_id": r["requested_by"], "table_id": table["id"],
                    "department_at_grant": employee_of(d, r["requested_by"])["department_id"],
                    "granted_at": today.isoformat(), "last_used_at": None, "columns": list(least), "ends_on": ends_on,
                    "access_request_id": r["id"]}
            r["status"] = "approved"
            made = D.decide(st, r, decision="approve", rule_ids=list(dict.fromkeys(i for s in held for i in s["rule_ids"])),
                            columns=list(least), days=days, ends_on=ends_on, grant_id=grant["id"] if grant else None, **who)
            read = (f"The grant is {grant['id']}, which list_grants shows." if grant else
                    "An internal table has no row in the grants: the request holds the columns and the end date.")
            return {**answer, "decision": made, "still_needed": [], "grant": grant,
                    "access_request": received_only(r, warehouse_access.DRAFTS), "message": (
                        f"{r['id']} is approved. {named(d, r['requested_by'])} may read {join(least)} of "
                        f"{table_words(d, table['id'])} for {plural(days, 'day')}, until {long_date(ends_on)}, in the "
                        f"simulated company. {read}")}

    @reg(app, "post", "/recertifications/{recertification_id}/grants/{grant_id}/decision", "decide_recertified_grant",
         "Keep or revoke a grant under recertification (change)",
         "Record the data owner's decision on one grant of a recertification: keep it or revoke it. A revoked grant stays "
         "on file with the day it was revoked and is left out of every other recertification that has not decided on it. A "
         "kept grant is unchanged, "
         "and can be decided on again in the next recertification. Once every grant of the recertification has a decision "
         "its status is decided, and so is the status of another recertification whose last open grant is revoked here. "
         "The decision is one row of grant_decisions on the recertification. "
         + D.refused_when(
             "recertification, the recertification covers no such grant", NOT_CHANGED,
             "the grant is decided on already in this recertification", "the person is not the data owner",
             "it is the person's own access, which their line manager decides on", "the draft version is not saved",
             "the draft no longer agrees with the records on this grant", "a grant is kept whose holder is in a department "
             "the access policy does not list for the table, with or without a reason",
             "a grant that is unused, or whose holder's role has changed, is kept with no reason"))
    def decide_recertified_grant(
            body: GrantBody,
            recertification_id: str = Path(..., description="The recertification's id, for example DTRT-504."),
            grant_id: str = Path(..., description="The id of a grant the recertification covers, for example DTGR-10.")):
        with st.lock:
            d = st.data
            r = D.record_or_404(d["wh_recertifications"], "access recertification", recertification_id, NOT_CHANGED)
            by, gid = measures_of("get_recertification_review", r["id"]), grant_id.strip().upper()
            if gid not in by:
                raise not_found("grant", gid, f"{r['id']} covers no grant with that id. {NOT_CHANGED}")
            D.person_or_404(d, body.decided_by, NOT_CHANGED)
            D.once(d, r, NOT_CHANGED, field="grant_decisions", item=gid)
            grant, m = d["wh_grants"][gid], by[gid]
            held = D.deciders(d, r, {"DT-AU-14": None}, own=(grant["holder_id"],))
            seat = D.must_decide(d, held, body.decided_by, NOT_CHANGED)
            draft = D.saved_draft(r, "recert_drafts", body.draft_version, "recertification list", NOT_CHANGED)
            D.draft_agrees(draft, list(by.values()), NOT_CHANGED, item=gid)

            if body.decision == "keep":
                dep = (employee_of(d, grant["holder_id"]) or {}).get("department_id")
                policy = policy_for(d, d["ca_tables"][grant["table_id"]]["classification"])
                if policy["departments"] != "every department" and dep not in policy["departments"]:
                    # the sentence of a changed role says so itself
                    unlisted = "" if m["standing"] == "role changed" else (
                        f" The access policy {policy['id']} does not list {named(d, dep)} for {policy['classification']} data.")
                    raise conflict(f"{m['sentence']}{unlisted} Such a grant is revoked and not kept (DT-AU-14). {NOT_CHANGED}")
                if m["standing"] != "in use" and not body.reason:
                    what = "an unused grant" if m["standing"] == "unused" else "a grant whose holder's role has changed"
                    raise conflict(f"{m['sentence']} To keep {what} needs a reason (DT-AU-14). {NOT_CHANGED}")
            else:
                grant.update(revoked_on=st.settings.company_today.isoformat(), revoked_in=r["id"])
            also = "" if body.decision == "keep" else D.decided_elsewhere(
                [x for x in d["wh_recertifications"].values() if x["owner_id"] == r["owner_id"] and x is not r],
                lambda x: set(measures_of("get_recertification_review", x["id"]))
                - {g["item"] for g in x.get("grant_decisions", [])})
            made = D.decide(st, r, decision=body.decision, decided_by=body.decided_by, held_as=seat["as"],
                            rule_ids=seat["rule_ids"], draft_version=body.draft_version, reason=body.reason, note=body.note,
                            field="grant_decisions", item=gid, items=list(by))
            left = [i for i in by if i not in {x["item"] for x in r["grant_decisions"]}]
            what = (f"{gid} is kept in the simulated company, and nothing on the grant changes." if body.decision == "keep" else
                    f"{gid} is revoked: {named(d, grant['holder_id'])} no longer reads {table_words(d, grant['table_id'])} "
                    f"in the simulated company, and every other recertification that has not decided on it leaves the "
                    f"grant out.")
            rest = f"Still to decide in {r['id']}: {join(left)}." if left else f"Every grant of {r['id']} is decided."
            return {"applied": True, "kind": "change", "recertification_id": r["id"], "grant_id": gid, "decision": made,
                    "grant": grant, "still_to_decide": left, "status": r["status"], "message": (
                        f"{what} {rest}{also} get_recertification_review shows the decision.")}

    @reg(app, "post", "/field-scans/{field_scan_id}/columns/{column}/classification", "confirm_field_classification",
         "Confirm whether a scanned column is personal data (change)",
         "Record the privacy steward's answer on one scanned column that matches a personal data pattern and is not "
         "classified: personal or not personal. The answer is written in the classification register, which is the data "
         "catalogue's: get_table shows it. A column the register does not hold is added, as text. A table that holds a "
         "personal column is classified personal, which changes who may be granted access to it. Once every column to "
         "confirm has an answer the scan's status is decided, and so is the status of another scan of the table whose last "
         "open column is confirmed as personal here. The decision is one row of column_decisions on the scan. "
         "To say not personal with no reason is refused with 422. "
         + D.refused_when(
             "field scan, the scan holds no such column", NOT_CHANGED, "the column is decided on already in this scan",
             "the person is not the privacy steward of the scan", "the draft version is not saved",
             "the draft no longer agrees with the records on this column", "the column matches no personal data pattern",
             "the register holds the column as personal already"))
    def confirm_field_classification(
            body: ColumnBody,
            field_scan_id: str = Path(..., description="The field scan's id, for example DTPF-404."),
            column: str = Path(..., description="The name of a column of the scan, for example ContactName.")):
        with st.lock:
            d = st.data
            s = D.record_or_404(d["wh_field_scans"], "field scan", field_scan_id, NOT_CHANGED)
            by = measures_of("get_field_scan_review", s["id"])
            name = next((c for c in by if c.casefold() == column.strip().casefold()), None)
            if name is None:
                raise not_found("column", column.strip()[:80], f"{s['id']} holds no column with that name. {NOT_CHANGED}")
            D.person_or_404(d, body.decided_by, NOT_CHANGED)
            D.once(d, s, NOT_CHANGED, field="column_decisions", item=name)
            held_as = D.must_hold(d, "DT-AU-15", s, body.decided_by, NOT_CHANGED)
            draft = D.saved_draft(s, "field_drafts", body.draft_version, "personal data field check", NOT_CHANGED)
            D.draft_agrees(draft, list(by.values()), NOT_CHANGED, item=name)
            if by[name]["standing"] == "no pattern":
                raise conflict(f"{by[name]['sentence']} There is nothing to confirm (DT-PD-4). {NOT_CHANGED}")
            if by[name]["standing"] == "classified":
                raise conflict(f"{by[name]['sentence']} There is nothing to confirm (DT-PD-2). {NOT_CHANGED}")

            table, personal = d["ca_tables"][s["table_id"]], body.decision == "personal"
            on_file = next((c for c in table["columns"] if c["name"] == name), None)
            if on_file is None:
                table["columns"].append({"name": name, "type": "text", "personal": personal})
            elif personal:
                on_file["personal"] = True
            was = table["classification"]
            if personal:
                table["classification"] = "personal"
            to_confirm = {c for c, m in by.items() if m["standing"] == "not classified"}
            to_confirm |= {x["item"] for x in s.get("column_decisions", [])}
            also = D.decided_elsewhere(
                [x for x in d["wh_field_scans"].values() if x["table_id"] == table["id"] and x is not s
                 and any(c["name"] == name for c in x["columns"])],
                lambda x: {c for c, m in measures_of("get_field_scan_review", x["id"]).items()
                           if m["standing"] == "not classified"} - {c["item"] for c in x.get("column_decisions", [])}
            ) if personal else ""
            made = D.decide(st, s, decision=body.decision, decided_by=body.decided_by, held_as=held_as,
                            rule_ids=["DT-AU-15"], draft_version=body.draft_version, reason=body.reason, note=body.note,
                            field="column_decisions", item=name, items=sorted(to_confirm))
            left = [c for c in by if c in to_confirm - {x["item"] for x in s["column_decisions"]}]
            told = [f"{name} of {table_words(d, table['id'])} is recorded as {body.decision} data in the simulated "
                    f"company."]
            if on_file is None:
                told.append("The classification register did not hold the column, so it is added.")
            if table["classification"] != was:
                told.append(f"The table was classified {was} and is classified personal, for it holds a personal column "
                            "(DTPL-3).")
            told.append(f"Still to confirm in {s['id']}: {join(left)}." if left else
                        f"Every column to confirm in {s['id']} has an answer.")
            told[-1] += also
            told.append("get_table shows the register, and get_field_scan_review the decision.")
            return {"applied": True, "kind": "change", "field_scan_id": s["id"], "column": name, "decision": made,
                    "table": table, "still_to_confirm": left, "status": s["status"], "message": " ".join(told)}
