"""QMS, the inspection lots (Inspection Readiness Check), against the rules IK-1 to IK-5. Registered on the QMS app by
qms.build.

For an inspection lot due the system works out, from its inspection plan, the specifications, the gauges and the
inspectors' authorisations, one row for the plan, one for each characteristic's specification, one for each gauge and one
for the inspector, each with a standing in the words of the marks, and the proposal the rules give. Nothing here starts or
signs an inspection.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, measure, plural, register_check

IK_MARKS = ("ready", "not ready", "cannot tell")
IK_NOT_READY = "for the quality engineer, not ready: items to clear before the inspection"
IK_MISSING = "for the quality engineer, cannot tell: records missing"
IK_READY = "for the quality engineer, ready to inspect"
IK_PROPOSALS = (IK_NOT_READY, IK_MISSING, IK_READY)
CLASS_RANK = {"minor": 1, "major": 2, "critical": 3}


def readiness_of(d: dict, lot: dict) -> dict:
    rows: list[dict] = []
    lid, due = lot["id"], lot["due_on"]
    plan = d.get("qms_inspection_plans", {}).get(lot["plan_id"])
    if plan is None:
        rows.append(measure("plan", "IK-1", "cannot tell",
                            f"The QMS holds no inspection plan {lot['plan_id']}, so the characteristics and gauges cannot "
                            f"be told.", lid, held=False, status=None, revision=None, wanted=lot["plan_revision"]))
    else:
        ok = plan["status"] == "released" and plan["revision"] == lot["plan_revision"]
        why = ("released at the revision the lot names" if ok else
               f"a {plan['status']}" if plan["status"] != "released" else
               f"at revision {plan['revision']}, not the revision {lot['plan_revision']} the lot names")
        rows.append(measure("plan", "IK-1", "ready" if ok else "not ready",
                            f"{plan['id']} revision {plan['revision']} for {who(d, plan['item_id'])}: {why}.", plan["id"],
                            held=True, status=plan["status"], revision=plan["revision"], wanted=lot["plan_revision"]))
    classes: list[str] = []
    gauges_seen: list[str] = []
    for ch in (plan or {}).get("characteristics", []):
        spec = d.get("qms_specifications", {}).get(ch["specification_id"])
        sid = ch["specification_id"]
        if spec is None:
            rows.append(measure(f"specification {sid}", "IK-2", "cannot tell",
                                f"The QMS holds no specification {sid}.", sid, revision=None,
                                wanted=ch["specification_revision"]))
        else:
            classes.append(spec["class"])
            rev = spec.get("revision")
            ok = rev == ch["specification_revision"]
            rows.append(measure(f"specification {sid}", "IK-2", "ready" if ok else "not ready",
                                f"{sid} {spec['characteristic']}, {spec['class']}: held at revision {rev}"
                                + ("." if ok else f"; the plan was written to revision {ch['specification_revision']}."),
                                sid, revision=rev, wanted=ch["specification_revision"]))
        gid = ch["gauge_id"]
        if gid in gauges_seen:
            continue
        gauges_seen.append(gid)
        g = d.get("qms_gauges", {}).get(gid)
        if g is None or not g.get("calibration_due"):
            rows.append(measure(f"gauge {gid}", "IK-3", "cannot tell", f"The QMS holds no calibration date for {gid}.", gid,
                                calibration_due=None, due=due))
        else:
            ok = g["calibration_due"] >= due
            rows.append(measure(f"gauge {gid}", "IK-3", "ready" if ok else "not ready",
                                f"{gid} {g['name']}: calibration due {long_date(g['calibration_due'])}, "
                                + ("on or after" if ok else "before") + f" the lot is due on {long_date(due)}.", gid,
                                calibration_due=g["calibration_due"], due=due))
    person = lot.get("inspector_id")
    if not person:
        rows.append(measure("inspector", "IK-4", "not ready", "No inspector is assigned to the lot.", lid, assigned=False,
                            covered=False, needed=None))
    elif plan is None or len(classes) < len((plan or {}).get("characteristics", [])):
        rows.append(measure("inspector", "IK-4", "cannot tell",
                            f"{who(d, person)} is assigned; without the plan's characteristics the authorisation needed "
                            f"cannot be told.", person, assigned=True, covered=None, needed=None))
    else:
        needed = max(classes, key=lambda k: CLASS_RANK[k]) if classes else "minor"
        auths = sorted((a for a in d.get("qms_inspector_authorisations", {}).values()
                        if a["person_id"] == person and a["valid_until"] >= due
                        and CLASS_RANK[a["highest_class"]] >= CLASS_RANK[needed]), key=lambda a: a["id"])
        if auths:
            a = auths[0]
            s = (f"{who(d, person)} is assigned; {a['id']} covers {a['highest_class']} characteristics until "
                 f"{long_date(a['valid_until'])}, and the plan needs {needed}.")
        else:
            held = sorted((a for a in d.get("qms_inspector_authorisations", {}).values() if a["person_id"] == person),
                          key=lambda a: a["id"])
            words = "; ".join(f"{a['id']} covers {a['highest_class']} until {long_date(a['valid_until'])}" for a in held)
            s = (f"{who(d, person)} is assigned; the plan needs {needed} on {long_date(due)} and no authorisation covers it"
                 + (f" ({words})." if held else "."))
        rows.append(measure("inspector", "IK-4", "ready" if auths else "not ready", s, auths[0]["id"] if auths else person,
                            assigned=True, covered=bool(auths), needed=needed))
    marks = [x["standing"] for x in rows]
    proposal = IK_NOT_READY if "not ready" in marks else IK_MISSING if "cannot tell" in marks else IK_READY
    return {
        "headline": (f"{lid}: {lot['quantity']} of {who(d, lot['item_id'])} from {lot['lot_id']}, due "
                     f"{long_date(due)}, under {lot['plan_id']} revision {lot['plan_revision']}."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The quality engineer {who(d, 'EMP-406')} starts the inspection.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/ik-rules", "get_inspection_readiness_rules", "Get the inspection readiness rules IK-1 to IK-5",
         "Read the rules of an inspection readiness check, IK-1 to IK-5, each with its id, title and words: the plan, the "
         "specifications, the gauges, the inspector and the proposal. It judges no lot.")
    def get_inspection_readiness_rules():
        return listing(list(d().get("qms_ik_rules", {}).values()), sentence="The readiness rules are IK-1 to IK-5.")

    @reg(app, "get", "/inspection-plans", "list_inspection_plans", "List the inspection plans",
         "List the inspection plans as held: id, item_id, revision, status (released, draft) and characteristics, each "
         "with its specification, the revision the plan was written to and the gauge. It reads only.")
    def list_inspection_plans():
        items = list(d().get("qms_inspection_plans", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'inspection plan')}.")

    @reg(app, "get", "/inspector-authorisations", "list_inspector_authorisations", "List the inspectors' authorisations",
         "List the inspectors' authorisations as held: id, person_id, highest_class (minor, major, critical) and "
         "valid_until. It reads only.")
    def list_inspector_authorisations():
        items = list(d().get("qms_inspector_authorisations", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'authorisation')}.")

    models = draft_models(
        "InspectionReadiness", IK_MARKS, IK_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: plan; specification SPC-0000; gauge "
                   "GAU-000; inspector.",
        rule_example="IK-3", source_help="The record the fact comes from, by id: the plan, specification, gauge or "
                                         "authorisation.",
        proposal_help="The first that applies: " + "; ".join(IK_PROPOSALS) + ".",
        summary_help="The few lines of summary for the quality engineer. May be left empty.")
    register_check(
        app, ctx, path="inspection-lots/{id}", param="inspection_lot_id",
        param_help="The inspection lot's id, for example ILT-7601.",
        kind="inspection lot", holder="QMS", lookup=lambda x: d().get("qms_inspection_lots", {}).get(x),
        whole=lambda x: readiness_of(d(), x), draft_field="readiness_drafts", draft_label="inspection_readiness_checks",
        draft_path="readiness-checks", models=models,
        get_op=("get_inspection_lot", "Get one inspection lot as held",
                "Read one inspection lot as held: id, item_id, lot_id, quantity, due_on, plan_id, plan_revision, "
                "inspector_id and status. Nothing is worked out here. Saved readiness checks are not part of this read: "
                "drafts_on_file only counts them. An id the QMS does not hold answers 404 with the id written out."),
        case_op=("get_inspection_readiness", "Get one inspection lot with its readiness worked out",
                 "Read one inspection lot whole, in one call. First the lot as held. Then, under added_by_the_company: the "
                 "headline sentence; check_rows: the inspection plan (IK-1), the specification of each characteristic "
                 "(IK-2), each gauge with its calibration date against the day the lot is due (IK-3) and the inspector's "
                 "authorisation (IK-4), each with the rule, a standing, a sentence, a source and the facts; "
                 "standing_by_row; proposal_the_rules_give; and the sentence on who decides. It starts nothing. An id the "
                 "QMS does not hold answers 404 with the id written out."),
        list_op=("list_inspection_readiness_checks", "List the readiness checks saved on an inspection lot",
                 "Read every readiness check saved on one inspection lot, oldest first, each with its version number, who "
                 "wrote it and when, its rows, its proposal and its summary. With none saved the list is empty and a "
                 "sentence says so."),
        save_op=("save_inspection_readiness", "Save an inspection readiness check for the quality engineer (draft)",
                 "Save the readiness check of one inspection lot: one row for each row the system gives, each with what "
                 "the records show, the rule, the source and a mark (" + ", ".join(IK_MARKS) + "), then the proposal and "
                 "an optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier "
                 "versions kept. It changes nothing else: no inspection is started or signed. Refused with 422, and "
                 "nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="No inspection is started or signed.")
