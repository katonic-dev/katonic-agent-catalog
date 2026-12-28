"""Pipelines and data quality, the decisions part: the changes a member of staff makes in this system, and the rules of who
decides. A schema change is approved or sent back, its notice is sent, a proposed check is approved, changed or declined,
and a quality incident is closed. The helper of every change is decisions.py. No pipeline runs, no table is altered and no
message leaves.
"""

from typing import Annotated, ClassVar, Literal

from fastapi import Path
from pydantic import AfterValidator, Field, model_validator

from ..common import Ctx, conflict, not_found, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_pipelines_decisions import SET
from ..seed_pipelines_notices import CLOSED as TOLD_BY, STATUS as TO_SEND
from ..seed_pipelines_schema import APPROVED
from ..seed_register import named
from . import decisions as D
from .pipelines_schema import asset_of
from .shared import join, plural, received_only

CHANGED, SENT, CLOSED = "Nothing was changed.", "Nothing was sent.", "Nothing was closed."
SENT_BACK = "sent back to the person who proposed it"
NO_NOTICE = "approved, no notice needed"
NOTICE_SENT = "approved, notice sent"
FLOOR = 0.5  # of a limit on the share of empty values, by DT-QR-2
NEEDS_DECISION = ("proposed", "unsettled")


def _one_decimal(value: float) -> float:
    if round(value, 1) != value:
        raise ValueError(f"a limit has one decimal place at most. {D.CLOSING}")
    return value


class OwnerRow(D.RowBody):
    asset_id: D.RecordId = Field(..., description="The asset that breaks with no owner on file, for example DTB-6.")
    owner_id: D.StaffId = Field(..., description="The employee id of the person named as its owner for this change, for "
                                                 "example EMP-3054.")


Owners = Annotated[list[OwnerRow], AfterValidator(D.each_once("asset_id"))]
OWNERS = ("An owner for each asset that breaks and has none on file, one row for each asset. They are kept on the notice, "
          "and the asset's own record is unchanged. May be left out where every asset that breaks has an owner.")


class SchemaChangeDecision(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("send back",)
    decision: Literal["approve", "send back"] = Field(..., description="Approve the change, or send it back to the person "
                                                                       "who proposed it.")
    draft_version: D.Version
    at: D.Clock = Field("", description="The time of the company date the change is approved at, as HH:MM. Needed to "
                                        "approve, and left out to send back.")
    takes_effect_on: D.Day = Field("", description="The day the change takes effect, as YYYY-MM-DD. Needed to approve, and "
                                                   "left out to send back.")
    migration: D.Note = Field("", description="How a consumer migrates, for the notice. May be left out: the notice then "
                                              "holds no way to migrate, and it is not sent until one is written.")
    owners: Owners = Field(default_factory=list, description=OWNERS)
    reason: D.Reason = ""
    note: D.Note = ""

    @model_validator(mode="after")
    def _fields_of_an_approval(self):
        given = [f for f in ("at", "takes_effect_on", "migration", "owners") if getattr(self, f)]
        missing = [f for f in ("at", "takes_effect_on") if f not in given]
        if self.decision == "approve" and missing:
            raise ValueError(f"{missing[0]}: to approve needs {join(missing)}. {D.CLOSING}")
        if self.decision == "send back" and given:
            raise ValueError(f"{given[0]}: a change that is sent back has no notice, so {join(given)} is left out. {D.CLOSING}")
        return self


class NoticeSending(D.StaffBody):
    draft_version: D.Version
    migration: D.Note = Field("", description="How a consumer migrates, where the notice holds none. Left out where it does.")
    owners: Owners = Field(default_factory=list, description=OWNERS)
    takes_effect_on: D.Day = Field("", description="A later day for the change to take effect, as YYYY-MM-DD. Left out to "
                                                   "keep the day it was approved for.")
    note: D.Note = ""


class CheckDecision(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("decline",)
    decision: Literal["approve", "change", "decline"] = Field(..., description=(
        "Approve the check as proposed, change its limit, or decline it."))
    draft_version: D.Version
    limit: Annotated[D.Figure, AfterValidator(_one_decimal)] = Field(None, ge=0, le=100, description=(
        "The most of the column's values that may be empty, in percent, with one decimal place at most. For the decision "
        "change only."))
    reason: D.Reason = ""
    note: D.Note = ""

    @model_validator(mode="after")
    def _limit_given(self):
        if self.decision == "change" and self.limit is None:
            raise ValueError(f"limit: to change needs a limit. {D.CLOSING}")
        return self


class IncidentClosing(D.StaffBody):
    draft_version: D.Version
    cause: D.Note = Field("", description="The cause, in the pipeline owner's words. Needed where the review does not find "
                                          "one.")
    what_was_done: D.Text = Field(..., description="What was done about the incident.")
    note: D.Note = ""


def install(app, ctx: Ctx):
    st = ctx.store
    D.authority_read(app, st, "pipelines", SET)

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def shown(record: dict) -> dict:
        return {k: v for k, v in received_only(record, {}).items() if k != "drafts_on_file"}

    def measures_of(operation_id: str, record: dict) -> list:
        return D.measured(app, operation_id, record["id"])["added_by_the_company"]["measures"]

    # -------------------------------------------------------------- a schema change and its notice

    def people_named(owners: list, closing: str) -> None:
        for row in owners:
            D.person_or_404(d(), row.owner_id, closing)

    def owners_settled(measures: list, before: list, rows: list, rule: str, closing: str) -> list:
        """The owners named for the assets that have none on file: those named before and those of the body. 409 when a
        row names one for an asset that needs none, or when an asset is left with none."""
        breaking = {m["item"]: m for m in measures if m["standing"] == "owner missing"}
        named_now = {x["asset_id"]: x["owner_id"] for x in before}
        for row in rows:
            if row.asset_id not in breaking or row.asset_id in named_now:
                why = "an owner is named for it already" if row.asset_id in named_now else (
                    "it is not an asset that breaks with no owner on file")
                raise conflict(f"No owner is named for {row.asset_id[:40]} here: {why}. {closing}")
            starts = d()["rg_employees"][row.owner_id]["start_date"]
            if starts > today():
                raise conflict(f"{named(d(), row.owner_id)} starts on {long_date(starts)}, so {row.asset_id} cannot be "
                               f"theirs yet. {closing}")
        named_now.update({row.asset_id: row.owner_id for row in rows})
        left = [m for i, m in breaking.items() if i not in named_now]
        if left:
            raise conflict(" ".join(m["sentence"] for m in left) + f" An owner is named for {join(m['item'] for m in left)} "
                           f"first ({rule}). {closing}")
        return [{"asset_id": i, "owner_id": e} for i, e in named_now.items()]

    def in_time(day: str, closing: str) -> None:
        """409 when the day a change takes effect is nearer than a notice may be sent."""
        least, ahead = D.authority_rules(d())["DT-AU-22"]["limit"], days_between(today(), day)
        if ahead < least:
            gone = f"{plural(ahead, 'day')} ahead" if ahead >= 0 else f"{plural(-ahead, 'day')} ago"
            raise conflict(f"{long_date(day)} is {gone}, and a notice goes out {least} days or more before the change takes "
                           f"effect (DT-AU-22). {closing}")

    def decide_schema_change(body: SchemaChangeDecision, schema_change_id: str = Path(..., description=(
            "The schema change's id, for example DTS-608."))):
        with st.lock:
            c = D.record_or_404(d()["pi_schema_changes"], "schema change", schema_change_id, CHANGED)
            D.person_or_404(d(), body.decided_by, CHANGED)
            people_named(body.owners, CHANGED)
            D.once(d(), c, CHANGED)
            notices = d()["pi_change_notices"]
            notice = next((n for n in notices.values() if n["schema_change_id"] == c["id"]), None)
            if notice:  # approved before the decision was kept on the change
                raise conflict(f"A decision is already recorded on {c['id']}, by {named(d(), notice['approved_by'])} on "
                               f"{long_date(notice['approved_at'])}: approve. Its notice is {notice['id']}. {CHANGED}")
            held = D.deciders(d(), c, {"DT-AU-21": None}, own=(c["proposed_by"],))
            seat = D.must_decide(d(), held, body.decided_by, CHANGED)
            draft = D.saved_draft(c, "impact_drafts", body.draft_version, "schema change impact report", CHANGED)
            measures = measures_of("get_schema_change_review", c)
            D.draft_agrees(draft, measures, CHANGED)
            written = dict(decision=body.decision, decided_by=body.decided_by, held_as=seat["as"], rule_ids=seat["rule_ids"],
                           draft_version=body.draft_version, reason=body.reason, note=body.note)
            if body.decision == "send back":
                c["status"] = SENT_BACK
                made = D.decide(st, c, **written)
                return {"applied": True, "kind": "change", "schema_change_id": c["id"], "decision": made,
                        "schema_change": shown(c), "change_notice": None, "message": (
                            f"{c['id']} is sent back to {named(d(), c['proposed_by'])} in the simulated company. No notice is "
                            "opened and the table is unchanged. get_schema_change_review shows the decision.")}
            approved_at = f"{today()}T{body.at}"
            if approved_at < c["proposed_at"]:
                raise conflict(f"{c['id']} was proposed on {long_time(c['proposed_at'])}, so it cannot be approved on "
                               f"{long_time(approved_at)}. {CHANGED}")
            breaking = [m["item"] for m in measures if m["standing"] in ("breaks", "owner missing")]
            owners = owners_settled(measures, [], body.owners, "DT-SI-3", CHANGED)
            if breaking:
                in_time(body.takes_effect_on, CHANGED)
            elif body.migration:
                raise conflict(f"No asset breaks with {c['id']}, so no notice is opened to say how a consumer migrates. {CHANGED}")
            elif body.takes_effect_on < today():
                raise conflict(f"{long_date(body.takes_effect_on)} is before the company date, {long_date(today())}, so the "
                               f"change cannot take effect on it. {CHANGED}")
            opened = None
            if breaking:
                nid = st.next_free("DTCN", 791, notices, lambda n: f"DTCN-{n}")
                opened = notices[nid] = {
                    "id": nid, "schema_change_id": c["id"], "approved_by": body.decided_by, "approved_at": approved_at,
                    "takes_effect_on": body.takes_effect_on, "migration": body.migration or None, "status": TO_SEND,
                    **({"owners": owners} if owners else {})}
            c["status"] = APPROVED if opened else NO_NOTICE
            made = D.decide(st, c, **written, at=body.at, takes_effect_on=body.takes_effect_on,
                            notice_id=opened["id"] if opened else None)
            told = (f"{plural(len(breaking), 'asset breaks', 'assets break')}, so the change notice {opened['id']} is opened "
                    f"for {named(d(), c['proposed_by'])} to send; get_change_notice_review shows it." if opened else
                    "No asset breaks, so no notice is opened; get_schema_change_review shows the decision.")
            return {"applied": True, "kind": "change", "schema_change_id": c["id"], "decision": made, "schema_change": shown(c),
                    "change_notice": shown(opened) if opened else None, "message": (
                        f"{c['id']} is approved and takes effect on {long_date(body.takes_effect_on)}, in the "
                        f"simulated company. {told} The table itself is not altered.")}

    reg(app, "post", "/schema-changes/{schema_change_id}/decision", "decide_schema_change",
        "Approve a schema change or send it back (change)",
        "Approve a proposed schema change, or send it back, in the name of the member of staff who holds the decision by "
        "DT-AU-21. Where the person proposed the change, their line manager decides (DT-AU-1). An approval gives the time and "
        "the day the change takes effect, and opens a change notice for the person who proposed it, with the way to migrate "
        "and an owner for each asset that breaks and has none on file. Where no asset breaks, no notice is opened. The table "
        "itself is not altered and no one is told. " + D.refused_when(
            "schema change", CHANGED, "the change is approved or sent back already", "the person does not hold the decision",
            "the person proposed the change", "the draft impact report is not saved on the change, or a mark in it differs from "
            "the records", "the time of the approval is before the change was proposed", "an owner is named for an asset that "
            "needs none, or the person named has not started", "an asset that breaks is left with no owner (DT-SI-3)",
            "an asset breaks and the day the change takes effect is fewer than 7 days ahead (DT-AU-22)",
            "no asset breaks and a way to migrate is given, or the day is before the company date")
        + " To approve without at or takes_effect_on, to send back with no reason, and to send back with a field of the "
        "notice answer 422. " + CHANGED)(decide_schema_change)

    def send_change_notice(body: NoticeSending, notice_id: str = Path(..., description=(
            "The change notice's id, for example DTCN-704."))):
        with st.lock:
            n = D.record_or_404(d()["pi_change_notices"], "change notice", notice_id, SENT)
            D.person_or_404(d(), body.decided_by, SENT)
            people_named(body.owners, SENT)
            D.once(d(), n, SENT)
            c = d()["pi_schema_changes"][n["schema_change_id"]]
            other = next((x for x in d()["pi_change_notices"].values()
                          if x["schema_change_id"] == c["id"] and x.get("decision")), None)
            if other:
                raise conflict(f"The owners are told of {c['id']} already, by the notice {other['id']}, sent by "
                               f"{named(d(), other['decision']['decided_by'])} on {long_date(other['decision']['decided_on'])}. "
                               f"{SENT}")
            role = D.must_hold(d(), "DT-AU-22", n, body.decided_by, SENT)
            draft = D.saved_draft(n, "notice_drafts", body.draft_version, "schema change notice", SENT)
            measures = measures_of("get_change_notice_review", n)
            D.draft_agrees(draft, measures, SENT)
            if n["migration"] and body.migration:
                raise conflict(f"{n['id']} holds how a consumer migrates already: {n['migration']} {SENT}")
            if not n["migration"] and not body.migration:
                raise conflict(f"{measures[-1]['sentence']} It is not sent until one is written (DT-CN-3). {SENT}")
            owners = owners_settled(measures, n.get("owners", []), body.owners, "DT-CN-2", SENT)
            day = body.takes_effect_on or n["takes_effect_on"]
            if day < n["takes_effect_on"]:
                raise conflict(f"{c['id']} is approved to take effect on {long_date(n['takes_effect_on'])}, and the day is put "
                               f"back, not brought forward to {long_date(day)}. {SENT}")
            in_time(day, SENT)
            named_for = {x["asset_id"]: x["owner_id"] for x in owners}
            told = []
            for m in measures:
                if m["standing"] in ("must migrate", "owner missing"):
                    name, owner, _ = asset_of(d(), d()["ca_column_reads"][m["source"]])
                    told.append({"asset_id": m["item"], "asset": name, "owner_id": owner or named_for[m["item"]]})
            n.update(status="sent", takes_effect_on=day, migration=n["migration"] or body.migration)
            if owners:
                n["owners"] = owners
            c["status"] = NOTICE_SENT
            others = [x for x in d()["pi_change_notices"].values() if x["schema_change_id"] == c["id"] and x is not n]
            for x in others:
                x["status"] = TOLD_BY.format(n["id"])
            closed = (f" {join(x['id'] for x in others)} {'is' if len(others) == 1 else 'are'} closed, for the owners are "
                      f"told of {c['id']} by {n['id']}." if others else "")
            made = D.decide(st, n, decision="send", decided_by=body.decided_by, held_as=role, rule_ids=["DT-AU-22"],
                            draft_version=body.draft_version, note=body.note, told=told,
                            **({"migration": body.migration} if body.migration else {}))
            return {"applied": True, "kind": "change", "notice_id": n["id"], "decision": made, "change_notice": shown(n),
                    "message": f"{n['id']} is recorded as sent, in the simulated company, to "
                               + join(f"{named(d(), t['owner_id'])} for {t['asset_id']}" for t in told)
                               + f". The change takes effect on {long_date(day)}.{closed} No message leaves and the change is "
                                 "not applied. get_change_notice_review shows who is told."}

    reg(app, "post", "/change-notices/{notice_id}/send", "send_change_notice",
        "Send a schema change notice to the owners it affects (change)",
        "Record a schema change notice as sent, in the name of the person who proposed the change, who holds it by DT-AU-22, "
        "with one row for each asset that breaks and the owner who is told. What the notice still lacks is given with it: how "
        "a consumer migrates, an owner for each asset with none on file, or a later day for the change to take effect. No "
        "message leaves, and the change is not applied. Another notice of the same change is closed with it: its status names "
        "the notice sent, and so does that of a notice opened later. " + D.refused_when(
            "change notice", SENT, "the notice is sent already, or another notice of the same change is", "the person did not "
            "propose the change", "the draft notice is not saved on the notice, or a mark in it differs from the records",
            "a way to migrate is given where the notice holds one", "none is on file or given (DT-CN-3)", "an owner is named "
            "for an asset that needs none, or the person named has not started", "an asset that breaks is left with no owner "
            "(DT-CN-2)", "the day given is earlier than the one approved", "the change takes effect in fewer than 7 days "
            "(DT-AU-22)"))(send_change_notice)

    # -------------------------------------------------------------- a proposed check

    def monitor_for(p: dict, column: dict, check: str, limit: float | None) -> dict:
        """The monitor of an approved check: what it watches and its limit, with no reading yet."""
        name = column["name"]
        measure, most, unit = {
            "unique": (f"{{}} duplicate values of {name}", 0, "values"),
            "accepted values": (f"{{}} values of {name} other than {join(column['values'] or [])}", 0, "values"),
            "not empty": (f"{{}} of {name} values left empty", limit, "%")}[check]
        held = d()["pi_monitors"]
        mid = st.next_free("DTN", 91, held, lambda n: f"DTN-{n}")
        held[mid] = {"id": mid, "table_id": p["table_id"], "pipeline_id": d()["ca_tables"][p["table_id"]]["pipeline_id"],
                     "measure": measure, "limit_kind": "at most", "limit": most, "unit": unit, "readings": [], "column": name}
        return held[mid]

    def decide_check_proposal(
            body: CheckDecision,
            column_profile_id: str = Path(..., description="The column profile's id, for example DTQ-505."),
            column: str = Path(..., description="The column the check is proposed for, for example ContactPhone.")):
        with st.lock:
            p = D.record_or_404(d()["pi_profiles"], "column profile", column_profile_id, CHANGED)
            col = next((x for x in p["columns"] if x["name"].casefold() == column.strip().casefold()), None)
            if col is None:
                raise not_found("column", column.strip()[:80], f"{p['id']} holds {join(x['name'] for x in p['columns'])}. {CHANGED}")
            D.person_or_404(d(), body.decided_by, CHANGED)
            name = col["name"]
            D.once(d(), p, CHANGED, field="check_decisions", item=name)
            role = D.must_hold(d(), "DT-AU-23", p, body.decided_by, CHANGED)
            draft = D.saved_draft(p, "proposal_drafts", body.draft_version, "check proposal", CHANGED)
            measures = measures_of("get_column_profile_review", p)
            m = next((x for x in measures if x["item"] == name), None)
            if m is None:
                raise conflict(f"{name} is not a critical column of {p['id']}: {plural(col['queries'], 'query reads', 'queries read')} "
                               f"it over {p['days_of_history']} days, so no check is proposed for it (DT-QR-1). {CHANGED}")
            D.draft_agrees(draft, measures, CHANGED, item=name)
            if m["standing"] not in NEEDS_DECISION:
                raise conflict(f"{m['sentence']} {CHANGED}")
            if body.limit is not None and body.decision != "change":
                raise conflict(f"A limit is given with the decision change only, and this one is {body.decision}. {CHANGED}")
            unsettled = m["standing"] == "unsettled"
            check, limit = m["title"], m["facts"].get("limit")
            if body.decision == "approve" and unsettled:
                raise conflict(f"{m['sentence']} The data owner sets the limit, with the decision change. {CHANGED}")
            if body.decision == "change":
                if check != "not empty":
                    raise conflict(f"The check proposed for {name} is {check}, which has no limit to change: approve it or "
                                   f"decline it. {CHANGED}")
                if body.limit < FLOOR:
                    raise conflict(f"A limit of {body.limit:.1f}% is below the {FLOOR} percent a limit on empty values never "
                                   f"goes under (DT-QR-2). {CHANGED}")
                if not body.reason and (unsettled or body.limit > limit):
                    why = (f"{m['sentence']} A limit on it" if unsettled else
                           f"The limit proposed for {name} is {limit:.1f}%, and {body.limit:.1f}% is looser. A looser limit")
                    raise conflict(f"{why} needs a reason (DT-AU-23). {CHANGED}")
                limit = float(body.limit)
            needed = [name] + [x["item"] for x in measures if x["standing"] in NEEDS_DECISION]
            monitor = None if body.decision == "decline" else monitor_for(p, col, check, limit)
            also = D.decided_elsewhere(
                [x for x in d()["pi_profiles"].values() if x["table_id"] == p["table_id"] and x is not p
                 and any(c["name"] == name for c in x["columns"])],
                lambda x: {r["item"] for r in measures_of("get_column_profile_review", x) if r["standing"] in NEEDS_DECISION}
                - {r["item"] for r in x.get("check_decisions", [])}) if monitor else ""
            made = D.decide(st, p, decision=body.decision, decided_by=body.decided_by, held_as=role, rule_ids=["DT-AU-23"],
                            draft_version=body.draft_version, reason=body.reason, note=body.note, field="check_decisions",
                            item=name, items=needed, check=check, limit=limit if monitor and check == "not empty" else None,
                            monitor_id=monitor["id"] if monitor else None)
            on = (f"The check on {name} is on in the simulated company: monitor {monitor['id']} of {p['table_id']}, {check}"
                  + (f", at most {limit:.1f}%" if check == "not empty" else "") + ". It has no reading until the pipeline next "
                  "runs, and no pipeline is run here. list_monitors shows it." if monitor else
                  f"The check on {name} is declined in the simulated company and no monitor is switched "
                  "on. get_column_profile_review shows the decision.")
            return {"applied": True, "kind": "change", "column_profile_id": p["id"], "column": name, "decision": made,
                    "monitor": monitor, "column_profile_status": p["status"], "message": on + also}

    reg(app, "post", "/column-profiles/{column_profile_id}/checks/{column}/decision", "decide_check_proposal",
        "Approve, change or decline a proposed quality check (change)",
        "Decide on the check proposed for one critical column of a column profile, in the name of the data owner of the table, "
        "who holds it by DT-AU-23. To approve switches a monitor on with the check as proposed; to change switches it on with "
        "the limit given; to decline switches nothing on. A monitor has no reading until its pipeline runs, and none is run. "
        "Once every check that needs a decision has one, the profile's status is decided, and so is the status of another "
        "profile of the table whose last open check is switched on here. " + D.refused_when(
            "column profile, the profile no such column", CHANGED, "the check is decided already", "the person is not the data "
            "owner of the table", "the draft check proposal is not saved on the profile", "the column is not critical "
            "(DT-QR-1)", "the draft's mark for the column differs from the records", "a monitor checks the column already "
            "(DT-QR-1)", "the history is too short (DT-QR-4)", "a limit is given to approve or to decline", "a check whose "
            "history is unsettled is approved as it is (DT-QR-4)", "a limit is given for a check that has none",
            "the limit is below 0.5 percent (DT-QR-2)", "a limit looser than the one proposed, or one on an unsettled history, "
            "has no reason") + " To change with no limit and to decline with no reason answer 422. " + CHANGED)(decide_check_proposal)

    # -------------------------------------------------------------- a quality incident

    def close_quality_incident(body: IncidentClosing, quality_incident_id: str = Path(..., description=(
            "The quality incident's id, for example DTI-406."))):
        with st.lock:
            i = D.record_or_404(d()["pi_quality_incidents"], "quality incident", quality_incident_id, CLOSED)
            D.person_or_404(d(), body.decided_by, CLOSED)
            D.once(d(), i, CLOSED)
            role = D.must_hold(d(), "DT-AU-24", i, body.decided_by, CLOSED)
            draft = D.saved_draft(i, "brief_drafts", body.draft_version, "quality incident brief", CLOSED)
            measures = {m["item"]: m for m in measures_of("get_quality_incident_review", i)}
            D.draft_agrees(draft, list(measures.values()), CLOSED)
            m = d()["pi_monitors"][i["monitor_id"]]
            last = m["readings"][-1]
            if last["value"] < m["limit"] if m["limit_kind"] == "at least" else last["value"] > m["limit"]:
                def said(value) -> str:
                    return m["measure"].format(f"{value:.1f}%" if m["unit"] == "%" else f"{value:,}")
                raise conflict(f"The latest reading of {m['id']}, of the run {last['run_id']}, is {said(last['value'])}, and the "
                               f"limit is {m['limit_kind']} {said(m['limit'])}. An incident is closed once the latest reading is "
                               f"within the limit (DT-AU-24). {CLOSED}")
            cause = measures["DT-QI-2"]
            if not body.cause:  # with the latest reading within the limit the review finds none
                raise conflict(f"{cause['sentence']} The pipeline owner gives the cause to close it (DT-QI-2). {CLOSED}")
            i["status"] = "closed"
            made = D.decide(st, i, decision="close", decided_by=body.decided_by, held_as=role, rule_ids=["DT-AU-24"],
                            draft_version=body.draft_version, note=body.note, cause=body.cause,
                            what_was_done=body.what_was_done)
            return {"applied": True, "kind": "change", "quality_incident_id": i["id"], "decision": made,
                    "quality_incident": shown(i), "message": (
                        f"{i['id']} is closed in the simulated company, with its cause and what was done. The data is "
                        "unchanged and no pipeline is rerun. get_quality_incident_review shows it, and a scorecard of its "
                        "domain counts open incidents only.")}

    reg(app, "post", "/quality-incidents/{quality_incident_id}/close", "close_quality_incident",
        "Close a data quality incident (change)",
        "Close a data quality incident with its cause and what was done, in the name of the owner of the pipeline its monitor "
        "watches, who holds it by DT-AU-24. It is closed once the monitor's latest reading is within its limit; a reading "
        "exactly on the limit is within it. The data is unchanged and no pipeline is rerun. " + D.refused_when(
            "quality incident", CLOSED, "the incident is closed already", "the person does not own the pipeline", "the draft "
            "brief is not saved on the incident, or a mark in it differs from the records", "the monitor's latest reading breaks "
            "its limit (DT-AU-24)", "no cause is given where the review does not find one (DT-QI-2)"))(close_quality_incident)
