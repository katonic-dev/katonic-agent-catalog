"""Service desk, the change quality part: the quality rules IT-CQ-1 to IT-CQ-6, read for a change request before its risk
check. One read measures every rule for one change request. Nothing here approves, rejects or changes a change request,
or sends it back.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_identity import account_of, accounts_of_employee
from ..seed_identity_contractors import MONTHS, add_months
from ..seed_register import named
from ..seed_servicedesk_quality import RISKS
from .servicedesk_changes import change_of
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("met", "not met", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover it",
             "for the change manager, send it back to the requester",
             "for the change manager, ready for the risk check")
DRAFTS = {"quality_check_drafts": "change_quality_checks"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def change_or_404(ident: str) -> dict:
        c = change_of(d(), ident)
        if c is None:
            raise not_found("change request", ident.strip().upper(),
                            "The service desk system holds no change request with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return c

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["sd_change_quality_rules"][rid]["title"], standing, sentence, source, **facts)

    def held(ci: str) -> dict | None:
        return d().get("sd_configuration_items", {}).get(ci)

    def ci_words(ci: str) -> str:
        item = held(ci)
        return f"{ci} {item['name']}" if item else f"{ci} (not in the configuration database)"

    def planned_words(c: dict) -> str:
        if c["planned_start"][:10] == c["planned_end"][:10]:
            return f"on {long_date(c['planned_start'])} from {c['planned_start'][11:16]} to {c['planned_end'][11:16]}"
        return f"from {long_time(c['planned_start'])} to {long_time(c['planned_end'])}"

    def person(x) -> str:
        a = account_of(d(), x)
        if a and a.get("kind") == "contractor":
            return f"{a['name'].replace(' (contractor)', '')} ({a['id']}), a contractor"
        return named(d(), x)

    def leaver_record(emp_id) -> dict | None:
        found = sorted((r for r in d().get("id_leaver_records", {}).values() if r["employee_id"] == emp_id),
                       key=lambda r: r["id"])
        return found[0] if found else None

    def cq1(c):
        cis = c.get("configuration_items") or []
        if not cis:
            return m("IT-CQ-1", "not met", f"{c['id']} names no configuration item.", c["id"])
        unknown = [ci for ci in cis if not held(ci)]
        known = [ci for ci in cis if held(ci)]
        if unknown:
            also = (f" It also names {join(ci_words(x) for x in known)}, which the configuration database holds."
                    if known else "")
            return m("IT-CQ-1", "not met", f"{c['id']} names {join(unknown)}, which the configuration database does not "
                                           f"hold.{also}", c["id"], not_held=unknown)
        which = "which the configuration database holds" if len(cis) == 1 else "each one the configuration database holds"
        return m("IT-CQ-1", "met", f"{c['id']} names {join(ci_words(x) for x in cis)}, {which}.", c["id"])

    def cq2(c):
        risk = c.get("risk_as_given")
        if not risk:
            return m("IT-CQ-2", "not met", f"{c['id']} gives the change no risk.", c["id"])
        if risk not in RISKS:
            return m("IT-CQ-2", "not met", f"{c['id']} gives the change the risk \"{risk}\", which is not low, medium or "
                                           "high.", c["id"])
        return m("IT-CQ-2", "met", f"{c['id']} gives the change {risk} risk. Whether that is at least what the risk matrix "
                                   "gives is for the risk check.", c["id"], risk=risk)

    def cq3(c):
        t = c.get("tested")
        if not t:
            if c["kind"] == "emergency" and c["requested_on"] > c["planned_start"]:
                raised = (f"raised at {c['requested_on'][11:16]} that day" if c["requested_on"][:10] == c["planned_start"][:10]
                          else f"raised on {long_time(c['requested_on'])}")
                return m("IT-CQ-3", "rules silent",
                         f"{c['id']} is an emergency change, made {planned_words(c)} and {raised}, after the work, with no "
                         "test on file. The rules say a request says where the change was tested and that the test "
                         "passed, and say nothing of an emergency change made before its request was raised.", c["id"])
            return m("IT-CQ-3", "not met", f"{c['id']} says nothing of a test: no test is on file.", c["id"])
        if t.get("result") != "passed" or t.get("fault_open"):
            fault = f": {t['fault_open']}" if t.get("fault_open") else ""
            why = (" A test that left a fault open has not passed." if t.get("fault_open")
                   else " The rule asks for a test that passed.")
            return m("IT-CQ-3", "not met", f"{c['id']} was tested {t['where']}, on {long_date(t['on'])}, and the result on "
                                           f"file is {t['result']}{fault}.{why}", c["id"], tested_on=t["on"])
        return m("IT-CQ-3", "met", f"{c['id']} was tested {t['where']}, on {long_date(t['on'])}, and the test passed.",
                 c["id"], tested_on=t["on"])

    def cq4(c):
        steps, minutes, why = c.get("back_out"), c.get("back_out_minutes"), c.get("no_back_out_reason")
        if steps and minutes:
            return m("IT-CQ-4", "met", f"{c['id']} gives the steps to back it out, \"{steps.rstrip('.')}\", and the minutes "
                                       f"they take, about {plural(minutes, 'minute')}.", c["id"], minutes=minutes)
        if steps:
            return m("IT-CQ-4", "not met", f"{c['id']} gives the steps to back it out, \"{steps.rstrip('.')}\", and not the "
                                           "minutes they take.", c["id"])
        if why:
            return m("IT-CQ-4", "met", f"{c['id']} says it cannot be backed out, and why: {why[0].lower()}{why[1:]}",
                     c["id"])
        return m("IT-CQ-4", "not met", f"{c['id']} gives no steps to back it out, and does not say why it cannot be "
                                       "backed out.", c["id"])

    def contractor_end(a: dict) -> tuple[str, str]:
        """The day the account ends, and the words for an extension that counts or one that does not."""
        end, ext = a["ends_on"], a.get("extension")
        if not ext:
            return end, ", and no extension is on file"
        if ext["asked_on"] >= end:
            return end, (f". The extension asked for on {long_date(ext['asked_on'])} came on or after the end date, so the "
                         "end date stands")
        if ext["to"] > add_months(end, MONTHS):
            return end, (f". The extension asked for on {long_date(ext['asked_on'])}, to {long_date(ext['to'])}, runs more "
                         f"than the {MONTHS} months an extension may run, so the end date stands")
        return ext["to"], f", as {named(d(), ext['asked_by'])} extended it on {long_date(ext['asked_on'])}"

    def cq5(c):
        x, day = c.get("implementer_id"), c["planned_start"][:10]
        if not x:
            return m("IT-CQ-5", "not met", f"{c['id']} names no one to carry out the work.", c["id"])
        if x in d()["rg_employees"]:
            lv = leaver_record(x)
            if lv and lv["last_working_day"] < day:
                return m("IT-CQ-5", "not met", f"{c['id']} names {named(d(), x)} to carry out the work on {long_date(day)}, "
                                               f"and {lv['id']} gives the last working day as "
                                               f"{long_date(lv['last_working_day'])}, before the planned day.", lv["id"])
            usable = [a for a in accounts_of_employee(d(), x) if a.get("status") == "enabled"]
            if not usable:
                return m("IT-CQ-5", "not met", f"{c['id']} names {named(d(), x)} to carry out the work, and no account of "
                                               "theirs is enabled.", x)
            return m("IT-CQ-5", "met", f"{c['id']} names {named(d(), x)} to carry out the work on {long_date(day)}, and "
                                       f"{join(a['id'] for a in usable)} {'is' if len(usable) == 1 else 'are'} enabled, "
                                       "with no leaver record.", usable[0]["id"])
        a = account_of(d(), x)
        if not a:
            return m("IT-CQ-5", "not met", f"{c['id']} names {x} to carry out the work, and neither the register nor the "
                                           f"identity system holds {x}.", c["id"])
        if a.get("kind") != "contractor":
            return m("IT-CQ-5", "not met", f"{c['id']} names {x}, a {a.get('kind')} account, to carry out the work, and "
                                           "the work is carried out by a person.", x)
        end, words = contractor_end(a)
        who = person(x) + ","
        if a.get("status") != "enabled":
            return m("IT-CQ-5", "not met", f"{c['id']} names {who} to carry out the work, and the account is "
                                           f"{a.get('status')}.", x)
        if end <= day:
            on = "on the planned day, and an account is disabled on its end date" if end == day else "before the planned day"
            return m("IT-CQ-5", "not met", f"{c['id']} names {who} to carry out the work on {long_date(day)}, and the "
                                           f"account ends on {long_date(end)}, {on}{words}.", x, ends_on=end)
        return m("IT-CQ-5", "met", f"{c['id']} names {who} to carry out the work on {long_date(day)}, and the "
                                   f"account runs to {long_date(end)}, past the planned day{words}.", x, ends_on=end)

    def approval_words(x: dict) -> str:
        how = f", {x['how']}" if x.get("how") else ""
        return f"the {x['as']}, {named(d(), x['by'])}, on {long_time(x['at'])}{how}"

    def cq6(c):
        approvals = c.get("approvals") or []
        if not approvals:
            return m("IT-CQ-6", "met", f"No approval is on {c['id']} yet, so none is by the person who asked for it or "
                                       "carries it out. The risk check says whose approval the change needs.", c["id"])
        for x in approvals:
            if not x.get("by") or not x.get("at"):
                gap = "who gave it" if not x.get("by") else "when it was given"
                return m("IT-CQ-6", "not met", f"The {x['as']}'s approval on {c['id']} does not say {gap}.", c["id"])
        for x in approvals:
            roles = []
            if x["by"] == c.get("requested_by"):
                roles.append("asked for the change")
            if x["by"] == c.get("implementer_id"):
                roles.append("carries the work out")
            if roles:
                how = f", {x['how']}," if x.get("how") else ""
                return m("IT-CQ-6", "not met", f"{named(d(), x['by'])} approved {c['id']} as the {x['as']} on "
                                               f"{long_time(x['at'])}{how} and {join(roles)}. Nobody approves a change they "
                                               "asked for or carry out.", c["id"], approver=x["by"])
        asker, doer = c.get("requested_by"), c.get("implementer_id")
        if doer == asker:
            nobody = f"{named(d(), asker)}, who asked for it and carries it out"
        elif doer:
            nobody = f"{named(d(), asker)}, who asked for it, or by {person(doer)}, who carries it out"
        else:
            nobody = f"{named(d(), asker)}, who asked for it"
        return m("IT-CQ-6", "met", f"Each approval names who gave it and when: {'; '.join(approval_words(x) for x in approvals)}"
                                   f". None is by {nobody}.", c["id"])

    def back_out_words(c: dict) -> str:
        if c.get("back_out") and c.get("back_out_minutes"):
            return f"yes, in about {plural(c['back_out_minutes'], 'minute')}"
        if c.get("back_out"):
            return "yes, minutes not given"
        return "none, and the request says why" if c.get("no_back_out_reason") else "none"

    def whole(c: dict) -> dict:
        measures = [cq1(c), cq2(c), cq3(c), cq4(c), cq5(c), cq6(c)]
        t = c.get("tested")
        facts = [("change", f"{c['id']} {c['title']}"), ("kind", c["kind"]),
                 ("asked for by", f"{named(d(), c['requested_by'])}, on {long_time(c['requested_on'])}"),
                 ("configuration items", join(ci_words(x) for x in c.get("configuration_items") or []) or "none named"),
                 ("risk as given", c.get("risk_as_given") or "none given"), ("planned", planned_words(c)),
                 ("tested", f"{t['where']}, on {long_date(t['on'])}: {t['result']}" if t else "no test on file"),
                 ("way back out", back_out_words(c)),
                 ("carried out by", person(c["implementer_id"]) if c.get("implementer_id") else "no one named"),
                 ("approvals so far", "; ".join(approval_words(x) for x in c.get("approvals") or []) or "none yet"),
                 ("status", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system approves, rejects and sends back nothing: the change manager decides.")}

    @reg(app, "get", "/changes/quality-rules", "get_change_quality_rules", "Get the change quality rules",
         "Read the change quality rules IT-CQ-1 to IT-CQ-6, each with its id, title and words and the clause of the IT "
         "policy it comes from, and the risks a request may give. It judges no change.")
    def get_change_quality_rules():
        return listing(list(d().get("sd_change_quality_rules", {}).values()), risks=list(RISKS),
                       sentence="The change quality rules are IT-CQ-1 to IT-CQ-6.")

    cid_p = Path(..., description="The change request's id, for example CHG-7101.")

    @reg(app, "get", "/changes/{change_id}/quality-review", "get_change_quality_review",
         "Get one change request with every quality rule measured",
         "Read one change request whole, in one call, with each of IT-CQ-1 to IT-CQ-6 measured. First the change as "
         "requested: its title, the configuration items it names, its kind, the risk given to it, the planned start and "
         "end, how it was tested, how it is backed out and in how long or why it cannot be, who carries it out, who asked "
         "and when, the approvals so far, its description and its status. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (change, kind, asked for by, configuration items, risk as given, planned, "
         "tested, way back out, carried out by, approvals so far, status); and measures, one for each rule with a standing "
         "in the words of the marks (met, not met, rules silent), a sentence, a source and the facts. A test that left a "
         "fault open has not passed; a contractor's account is disabled on its end date. The read approves nothing. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_change_quality_review(change_id: str = cid_p):
        return whole(change_or_404(change_id))

    draft_operations(app, st, path="/changes/{change_id}/quality-checks", id_name="change_id", id_example="CHG-7101",
                     record_or_404=change_or_404, field="quality_check_drafts", label="change_quality_checks",
                     what="change quality check", list_op="list_change_quality_checks",
                     save_op="save_change_quality_check", for_whom="change manager", marks=MARKS, proposals=PROPOSALS,
                     item_words="a change quality rule", model_name="ChangeQualityCheck",
                     unchanged="The change request is unchanged; nothing is approved, rejected or sent back.")
