"""Assets, the patch part: the patch rules IT-PD-1 to IT-PD-5, the deployment rings and the security updates on device
management's list. One read measures every rule for one update: the day each ring is set for, the devices of a ring that
have not taken it, and the exception of each device held back. Nothing here sends out an update, changes a ring or its
day, or approves an exception.
"""

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_assets import device_of, devices
from ..seed_assets_compliance import COMPLIANCE_LEAD, EXCEPTION_DAYS, exceptions
from ..seed_assets_patch import CRITICAL_DAYS, ring_of
from ..seed_common import days_between, long_date
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("met", "not met", "does not apply", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover it",
             "for the end-user computing engineer, put the plan right before the update goes further",
             "for the end-user computing engineer, roll the update out as planned")
DRAFTS = {"patch_plan_drafts": "patch_plans"}
RING_ORDER = ("RNG-1", "RNG-2", "RNG-3")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def update_or_404(ident: str) -> dict:
        u = d().get("as_updates", {}).get(ident.strip().upper())
        if u is None:
            raise not_found("security update", ident.strip().upper(),
                            "The assets system holds no security update with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return u

    def today() -> str:
        return st.settings.company_today.isoformat()

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["as_patch_rules"][rid]["title"], standing, sentence, source, **facts)

    def rings() -> list:
        return [d()["as_rings"][r] for r in RING_ORDER if r in d().get("as_rings", {})]

    def of_holder(x: dict) -> str:
        return f"{x['id']} of {named(d(), x['assigned_to'])}"

    def count_words(found: list, kinds: list) -> str:
        """'19 laptops', or '10 laptops, 3 phones and no tablet' for an update several kinds of device take."""
        parts = []
        for kind in kinds:
            n = len([x for x in found if x["kind"] == kind])
            parts.append(plural(n, kind) if n else f"no {kind}")
        return join(parts)

    def after_words(after: int) -> str:
        return "the day of the release" if after == 0 else f"{plural(after, 'day')} after the release"

    def state(u: dict, ring: dict, limit: int) -> dict:
        """How one ring stands against a number of days from the release: the ring's devices that take the update, the
        ones held back, the day the ring is set for, the last day, and the devices that had not taken it by that day."""
        step = next(s for s in u["schedule"] if s["ring_id"] == ring["id"])
        held = {h["device_id"] for h in u["held_back"]}
        mine = [x for x in sorted(devices(d()), key=lambda x: x["id"])
                if x["kind"] in u["kinds"] and ring_of(d(), x) == ring["id"]]
        takes = [x for x in mine if x["id"] not in held]
        last = (date.fromisoformat(u["released_on"]) + timedelta(days=limit)).isoformat()
        open_ones = [x for x in takes if x["id"] in step.get("not_taken", [])]
        return {"step": step, "mine": mine, "takes": takes, "held": [x for x in mine if x["id"] in held],
                "after": days_between(u["released_on"], step["set_for"]), "last": last, "not_taken": open_ones,
                "missing": open_ones if today() > last else []}

    def ring_rule(u: dict, ring: dict) -> dict:
        uid, rid, rule, limit = u["id"], ring["id"], ring["rule_id"], ring["days"]
        name = f"The {ring['name'].lower()} ring, {rid},"
        s = state(u, ring, limit)
        if not s["mine"]:
            none = join(f"no {kind}" for kind in u["kinds"])
            if rid == RING_ORDER[0]:
                return m(rule, "rules silent",
                         f"{name} holds {none}, so no device takes {uid} before the early ring. The rules send an update "
                         "to the pilot ring first, and say nothing of an update no device of the pilot ring takes.", rid)
            return m(rule, "does not apply", f"{name} holds {none}, so no device of it takes {uid}.", rid)
        back = f", {len(s['held'])} of them held back" if s["held"] else ""
        holds = f"{name} holds {count_words(s['mine'], u['kinds'])}{back}"
        day, after = long_date(s["step"]["set_for"]), s["after"]
        if after > limit:
            return m(rule, "not met",
                     f"{holds}. {uid} is set for {day}, {after_words(after)}, {after - limit} more than the {limit} days the "
                     "rule gives.", rid, days_after_the_release=after)
        taken = f"{len(s['takes']) - len(s['not_taken'])} of the {len(s['takes'])} have taken it"
        if s["missing"]:
            have = "has" if len(s["missing"]) == 1 else "have"
            return m(rule, "not met",
                     f"{holds}. {uid} went out on {day}, and the ring's last day by the rule was {long_date(s['last'])}. "
                     f"{taken}; {join(of_holder(x) for x in s['missing'])} {have} not.", rid,
                     not_taken=[x["id"] for x in s["missing"]])
        when = f"exactly {limit} days after the release, which is in time" if after == limit else after_words(after)
        if s["step"]["set_for"] > today():
            return m(rule, "met", f"{holds}. {uid} is set for {day}, {when}.", rid, days_after_the_release=after)
        if s["step"]["set_for"] == today():
            return m(rule, "met", f"{holds}. {uid} is set for {day}, the day of the plan, {when}.", rid,
                     days_after_the_release=after)
        if s["not_taken"]:
            return m(rule, "met", f"{holds}. {uid} went out on {day}, {when}. {taken}; the others have until "
                                  f"{long_date(s['last'])}.", rid, days_after_the_release=after)
        return m(rule, "met", f"{holds}. {uid} went out on {day}, {when}, and every one has taken it.", rid,
                 days_after_the_release=after)

    def critical_rule(u: dict) -> dict:
        uid = u["id"]
        if not u["critical"]:
            return m("IT-PD-4", "does not apply", f"{uid} is not a critical update.", uid)
        late, in_time = [], []
        for ring in rings():
            s = state(u, ring, CRITICAL_DAYS)
            if not s["mine"]:
                continue
            label, after = f"the {ring['name'].lower()} ring", s["after"]
            if after > CRITICAL_DAYS:
                late.append(f"{label} is set for {long_date(s['step']['set_for'])}, {after_words(after)}, "
                            f"{after - CRITICAL_DAYS} more than the {CRITICAL_DAYS}")
            elif s["missing"]:
                have = "has" if len(s["missing"]) == 1 else "have"
                late.append(f"{join(of_holder(x) for x in s['missing'])} of {label} {have} not taken it, and the "
                            f"{CRITICAL_DAYS} days ended on {long_date(s['last'])}")
            elif after == CRITICAL_DAYS:
                in_time.append(f"{label} exactly {CRITICAL_DAYS} days after it, which is in time")
            else:
                in_time.append(f"{label} on the day of the release" if after == 0
                               else f"{label} {plural(after, 'day')} after it")
        if late:
            return m("IT-PD-4", "not met",
                     f"{uid} is a critical update, which reaches every ring within {CRITICAL_DAYS} days of its release: "
                     f"{join(late)}.", uid)
        return m("IT-PD-4", "met", f"{uid} is a critical update, and every ring is set within {CRITICAL_DAYS} days of its "
                                   f"release: {join(in_time)}.", uid)

    def held_rule(u: dict) -> dict:
        uid = u["id"]
        if not u["held_back"]:
            return m("IT-PD-5", "does not apply", f"No device is held back from {uid}.", uid)
        parts, short, sources = [], [], []
        for h in u["held_back"]:
            did = h["device_id"]
            x = device_of(d(), did)
            lead = f"{of_holder(x) if x and x.get('assigned_to') else did} is held back, as {h['reason']}, and holds"
            mine = sorted((e for e in exceptions(d()).values()
                           if e["device_id"] == did and e.get("exception_from") == "updates"),
                          key=lambda e: (e["approved_on"], e["id"]))
            e = mine[-1] if mine else None
            if e is None:
                parts.append(f"{lead} no exception")
                short.append(did)
                sources.append(did)
                continue
            sources.append(e["id"])
            length = days_between(e["approved_on"], e["ends_on"])
            if e["approved_by"] != COMPLIANCE_LEAD:
                parts.append(f"{lead} {e['id']}, approved by {named(d(), e['approved_by'])}; an exception is approved by "
                             "the IT compliance lead")
                short.append(did)
            elif length > EXCEPTION_DAYS:
                parts.append(f"{lead} {e['id']}, which runs {length} days, more than {EXCEPTION_DAYS}")
                short.append(did)
            elif e["ends_on"] < today():
                parts.append(f"{lead} {e['id']}, which ended on {long_date(e['ends_on'])}")
                short.append(did)
            else:
                parts.append(f"{lead} {e['id']}, approved by {named(d(), e['approved_by'])}, until "
                             f"{long_date(e['ends_on'])}")
        sentence = " ".join(f"{p}." for p in parts)
        return m("IT-PD-5", "not met" if short else "met", sentence, "; ".join(sources), without_an_exception=short)

    def whole(u: dict) -> dict:
        found = [state(u, ring, ring["days"]) for ring in rings()]
        measures = [ring_rule(u, ring) for ring in rings()] + [critical_rule(u), held_rule(u)]
        takes = [len(s["takes"]) for s in found]
        by_ring = ", ".join(f"{ring['name'].lower()} ring {n}" for ring, n in zip(rings(), takes))
        window = d().get("op_windows", {}).get(u.get("window_id")) or {}
        facts = [("update", f"{u['id']} {u['title']}"), ("for", join(f"{kind}s" for kind in u["kinds"])),
                 ("critical", "yes" if u["critical"] else "no"), ("released", long_date(u["released_on"])),
                 ("devices that take it", f"{sum(takes)}: {by_ring}"),
                 ("held back", str(len(u["held_back"])) if u["held_back"] else "none"),
                 ("window", f"{u.get('window_id')} {window.get('name', '')}, {window.get('hours', '')}".strip(" ,")),
                 ("status", u["status"])]
        return {**received_only(u, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, devices_that_take_it=sum(takes),
            decision_note="The system sends out no update and changes no ring: the end-user computing engineer decides.")}

    @reg(app, "get", "/patching/rules", "get_patch_rules", "Get the patch rules",
         "Read the patch rules IT-PD-1 to IT-PD-5, each with its id, title and words and the clause of the IT policy it "
         "comes from, and the days in which a critical update reaches every ring. It judges no update.")
    def get_patch_rules():
        return listing(list(d().get("as_patch_rules", {}).values()), critical_days=CRITICAL_DAYS,
                       sentence="The patch rules are IT-PD-1 to IT-PD-5.")

    @reg(app, "get", "/rings", "list_rings", "List the deployment rings",
         "List the deployment rings in the order an update reaches them: id, name, what the ring holds, the rule that "
         "sets its days, the days after the release in which it has an update, and the devices it holds by kind. No "
         "filter. It reads only.")
    def list_rings():
        items = []
        for ring in rings():
            held = [x for x in devices(d()) if ring_of(d(), x) == ring["id"]]
            by_kind = {}
            for x in held:
                by_kind[x["kind"]] = by_kind.get(x["kind"], 0) + 1
            items.append({**ring, "devices": dict(sorted(by_kind.items()))})
        return listing(items, sentence=f"{len(items)} deployment rings.")

    @reg(app, "get", "/updates", "list_updates", "List the security updates",
         "List the security updates on device management's list: id, title, the kinds of device that take it, whether "
         "it is critical, the day it was released and its status. No filter. It reads only and judges none.")
    def list_updates():
        items = [{k: u[k] for k in ("id", "title", "kinds", "critical", "released_on", "status")}
                 for u in d().get("as_updates", {}).values()]
        return listing(items, sentence=f"{len(items)} security updates are on the list.")

    uid_p = Path(..., description="The security update's id, for example UPD-8401.")

    @reg(app, "get", "/updates/{update_id}/review", "get_update_review",
         "Get one security update with every patch rule measured",
         "Read one security update whole, in one call, with each of IT-PD-1 to IT-PD-5 measured. First the update as "
         "listed: its title, the kinds of device that take it, whether it is critical, the day it was released, the "
         "window, the day each ring is set for with the devices of the ring that have not taken it, and the devices held "
         "back with the reason. Then, under added_by_the_company: the day of the review; the facts the reply opens with "
         "(update, for, critical, released, devices that take it, held back, window, status); and measures, one for each "
         "rule with a standing in the words of the marks (met, not met, does not apply, rules silent), a sentence, a "
         "source and the facts. A ring set for exactly the last day the rule gives is in time. A ring is late where its "
         "last day has passed and a device of it has not taken the update; the sentence names the device and who holds "
         "it. A pilot ring that holds no device of the kind is a case the rules hold nothing for. The read sends out "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_update_review(update_id: str = uid_p):
        return whole(update_or_404(update_id))

    draft_operations(app, st, path="/updates/{update_id}/plans", id_name="update_id", id_example="UPD-8401",
                     record_or_404=update_or_404, field="patch_plan_drafts", label="patch_plans",
                     what="patch deployment plan", list_op="list_patch_plans", save_op="save_patch_plan",
                     for_whom="end-user computing engineer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a patch rule", model_name="PatchPlan",
                     unchanged="The update, the rings and the devices are unchanged; no update is sent out, no ring or "
                               "day is changed and no exception is approved.")
