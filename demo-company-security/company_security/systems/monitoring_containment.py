"""Security monitoring, the containment part: the containment rules SE-CT-1 to SE-CT-4, the register of containment
targets and the containment asks. One read checks an ask against each rule and prepares the request to isolate a host
or disable an account, with its justification and the approver named. Nothing here isolates a host, disables an account
or sends a request.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_monitoring_containment import APPROVERS, EVIDENCE_NEEDED
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("not ready", "ready", "request")
PROPOSALS = (
    "for the security operations lead, complete what is marked not ready before any request goes to an approver",
    "for the security operations lead, send the request to the approver named, who approves or refuses it")
DRAFTS = {"request_drafts": "containment_requests"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def ask_or_404(ident: str) -> dict:
        r = d().get("mo_containment_asks", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("containment ask", ident.strip().upper(),
                            "Security monitoring holds no containment ask with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def shown(name: str) -> str:
        return named(d(), name) if name.startswith("EMP-") else name

    def whole(a: dict) -> dict:
        case = d()["mo_cases"][a["case_id"]]
        alert = d()["mo_alerts"][case["alert_id"]]
        rule = d()["mo_detections"][alert["rule_id"]]
        tech = d()["mo_techniques"].get(rule["technique_id"]) if rule["technique_id"] else None
        target = next((t for t in d()["mo_containment_targets"].values() if t["name"] == a["target"]), None)
        rows = []
        # SE-CT-1, the target
        on_alert = a["target"] in (alert["host"], alert["account"])
        what = (f"{shown(a['target'])}, {target['what']}, of {target['criticality']} criticality" if target
                else f"{shown(a['target'])}, which is not in the register of containment targets")
        problems = ([] if on_alert else [f"it is not the host or the account named on the alert {alert['id']} of the "
                                         f"case"]) + \
                   ([] if target is None or target["owner_id"] else ["it has no owner in the register"]) + \
                   ([] if target else ["it has no entry in the register"])
        if problems:
            rows.append(measure("SE-CT-1", "The target", "not ready",
                                f"The target is {what}: {join(problems)}.", target["id"] if target else a["id"]))
        else:
            rows.append(measure("SE-CT-1", "The target", "ready",
                                f"The target is {what}; it is named on the alert {alert['id']} of the case, and its "
                                f"owner is {named(d(), target['owner_id'])}.", target["id"]))
        # SE-CT-2, the evidence
        held = case["evidence"]
        listed = join(f"{e['code']} ({e['source']})" for e in held)
        if len(held) >= EVIDENCE_NEEDED:
            edge = ", exactly the two that are needed" if len(held) == EVIDENCE_NEEDED else ""
            rows.append(measure("SE-CT-2", "Evidence", "ready",
                                f"The case {case['id']} holds {plural(len(held), 'piece')} of evidence{edge}: "
                                f"{listed}.", case["id"], pieces=len(held)))
        else:
            rows.append(measure("SE-CT-2", "Evidence", "not ready",
                                f"The case {case['id']} holds {plural(len(held), 'piece')} of evidence, and two are "
                                f"needed: {listed}.", case["id"], pieces=len(held)))
        # SE-CT-3, the justification
        tagged = f", tagged {tech['id']} {tech['name']}" if tech else ", which carries no technique"
        rows.append(measure("SE-CT-3", "Justification", "ready",
                            f"{alert['id']}, raised {long_time(alert['raised_at'])} by the rule {rule['id']} "
                            f"{rule['name']}{tagged}: {alert['summary']}", alert["id"]))
        # SE-CT-4, the approver
        approver = APPROVERS.get(target["criticality"], APPROVERS["normal"]) if target else APPROVERS["normal"]
        level = target["criticality"] if target else "unknown"
        rows.append(measure("SE-CT-4", "Approver", "ready",
                            f"The approver is {named(d(), approver)}, for a target of {level} criticality.", approver,
                            approver=approver))
        # SE-CT-5, the request
        not_ready = [m["item"] for m in rows if m["standing"] == "not ready"]
        if not_ready:
            rows.append(measure("SE-CT-5", "The request", "not ready",
                                f"No request is prepared: {join(not_ready)} is not ready.", a["id"]))
        else:
            rows.append(measure("SE-CT-5", "The request", "request",
                                f"Request to {a['action']}: {shown(a['target'])}, on the case {case['id']}, asked by "
                                f"{named(d(), a['asked_by'])}. Approver: {named(d(), approver)}. The owner, "
                                f"{named(d(), target['owner_id'])}, is told once the approver has decided.",
                                a["id"]))
        facts = [("case", case["id"]), ("target", shown(a["target"])), ("action asked", a["action"]),
                 ("asked by", named(d(), a["asked_by"])), ("asked", long_time(a["asked_at"]))]
        return {**received_only(a, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system isolates no host, disables no account and sends no request: the approver "
                          "decides.")}

    @reg(app, "get", "/containment-asks/rules", "get_containment_rules", "Get the containment rules",
         "Read the containment rules SE-CT-1 to SE-CT-4 of the incident response standard, each with its id, title and "
         "words, with the register of containment targets and the pieces of evidence a request needs. It prepares no "
         "request.")
    def get_containment_rules():
        return listing(list(d().get("mo_containment_rules", {}).values()), evidence_needed=EVIDENCE_NEEDED,
                       targets=list(d().get("mo_containment_targets", {}).values()),
                       sentence="The containment rules are SE-CT-1 to SE-CT-4: two pieces of evidence are needed.")

    aid_p = Path(..., description="The containment ask's id, for example SECQ-9801.")

    @reg(app, "get", "/containment-asks/{ask_id}/request", "get_containment_ask_request",
         "Get one containment ask checked against each rule, with the request prepared",
         "Read one containment ask whole, in one call, checked against each containment rule. First the ask as held: "
         "its case, its target, the action asked and who asked. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (case, target, action asked, asked by, asked); and measures, one for "
         "each rule SE-CT-1 to SE-CT-4 (the target, evidence, justification, approver) and the request, each with a "
         "standing in the words of the marks (not ready, ready, request), a sentence, a source and the facts. Exactly "
         "two pieces of evidence is enough. The read changes nothing and contains nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_containment_ask_request(ask_id: str = aid_p):
        return whole(ask_or_404(ask_id))

    draft_operations(app, st, path="/containment-asks/{ask_id}/requests", id_name="ask_id",
                     id_example="SECQ-9801", record_or_404=ask_or_404, field="request_drafts",
                     label="containment_requests", what="containment request", list_op="list_containment_requests",
                     save_op="save_containment_request", for_whom="security operations lead", marks=MARKS,
                     proposals=PROPOSALS, item_words="a containment rule", model_name="ContainmentRequest",
                     unchanged="The ask, the case and the target are unchanged; no host is isolated and no account is "
                               "disabled.")
