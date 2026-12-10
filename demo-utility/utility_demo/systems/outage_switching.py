"""Outage, part 2: switching plans and the switching rules SR-1 to SR-8, added to the outage system's app.

For a plan the system measures every rule against the network model, the asset register (the crews) and the outages,
so that nobody has to count. A plan's steps are records of the outage system; nothing here changes the network model,
which keeps only each device's normal state.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_time, minutes_between
from ..seed_network import customers_behind, transformers_behind, usage_points_behind
from ..seed_outage_switching import RULES_COVER

RULE_IDS = ("SR-1", "SR-2", "SR-3", "SR-4", "SR-5", "SR-6", "SR-7", "SR-8")
SKILL = "high voltage switching"
DRAFT_SETS = ("review_drafts",)

RULE = Literal["SR-1", "SR-2", "SR-3", "SR-4", "SR-5", "SR-6", "SR-7", "SR-8"]
REVIEW_MARK = Literal["met", "not met", "not stated", "disagree", "rules silent"]
REVIEW_PROPOSAL = Literal["for the control engineer, complete", "back to the planner",
                          "for the control manager, the rules do not cover it"]


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


def _clean_proposal(value, choices):
    """A proposal may arrive as the agent wrote it in its reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in text).split() if w]


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


class SwitchingReviewRow(ForgivingModel):
    rule_id: RULE = Field(..., description="The switching rule the row is for: one of SR-1 to SR-8.")
    what_the_plan_shows: str = Field(..., min_length=1, description=(
        "What the plan or the system's measure shows for this rule, in one line, with the figures and device ids as the system "
        "gave them. Where nothing was found, say so in plain words, for example: the plan names no checker."))
    source: str = Field("-", description="Where the fact comes from: the plan's id and step (for example SWP-8002 step 5), the "
                                         "network model, the crew's id or the outage's id. A hyphen when there is no source to name.")
    mark: REVIEW_MARK = Field(..., description=(
        "met when the rule is met. not met when it is not. not stated when the plan does not give what is needed to tell. "
        "disagree when the plan and another record give different figures. rules silent when no switching rule covers the plan, "
        "for example work on the gas or water network."))


class SwitchingReview(ForgivingModel):
    rows: list[SwitchingReviewRow] = Field(..., min_length=1, description=(
        "One row for each of the eight rules SR-1 to SR-8, each rule once. They are stored in the order of the rules."))
    proposal: REVIEW_PROPOSAL = Field(..., description=(
        "for the control engineer, complete: every row is met. back to the planner: a row is not met, not stated or disagree. "
        "for the control manager, the rules do not cover it: the rules are silent on the plan. Send the words without the word "
        "Proposal in front."))
    summary: str = Field("", description="The few lines of summary of the review. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, REVIEW_PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    plan_p = Path(..., description="The switching plan's id, for example SWP-8001.")

    def plan_or_404(plan_id: str) -> dict:
        p = d().get("ou_sw_plans", {}).get(plan_id.strip().upper())
        if p is None:
            raise not_found("switching plan", plan_id, "The outage system holds no switching plan with that id. Nothing else "
                                                       "was looked up and nothing was saved.")
        return p

    def received(p: dict) -> dict:
        return {**{k: v for k, v in p.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"switching_reviews": len(p.get("review_drafts", []))}}

    # ------------------------------------------------------------ the measure of each rule
    def measure(rule_id, standing, sentence, **facts) -> dict:
        met = {"met": True, "not met": False, "disagree": False}.get(standing)
        return {"rule_id": rule_id, "text": d().get("ou_sw_rules", {}).get(rule_id, {}).get("text", ""),
                "standing": standing, "met": met, "sentence": sentence, "facts": facts}

    def steps_of(p, action):
        return [s for s in p["steps"] if s["action"] == action]

    def in_model(p):
        devices = d().get("nw_devices", {})
        return [x for x in p["isolation_points"] if x in devices]

    def sr1(p):
        devices = d().get("nw_devices", {})
        missing = [x for x in p["isolation_points"] if x not in devices]
        if missing:
            return measure("SR-1", "not met", f"{_join(missing)} {'is' if len(missing) == 1 else 'are'} not a device in the "
                           f"network model. The isolation points of {p['id']} are {_join(p['isolation_points'])}.",
                           isolation_points=p["isolation_points"], not_in_the_model=missing)
        return measure("SR-1", "met", f"Every isolation point of {p['id']} is a device in the network model: "
                       f"{_join(p['isolation_points'])}.", isolation_points=p["isolation_points"], not_in_the_model=[])

    def sr2(p):
        opened = [x for s in steps_of(p, "operate") for x in s["devices"]]
        earthed = {x for s in steps_of(p, "earth") for x in s["devices"]}
        permits = steps_of(p, "issue permit")
        not_earthed = [x for x in opened if x not in earthed]
        facts = {"isolation_points": opened, "earth_steps": [s["step"] for s in steps_of(p, "earth")],
                 "permit_step": permits[0]["step"] if permits else None, "isolation_points_without_an_earth": not_earthed}
        if not permits:
            facts["earth_steps_after_the_permit"] = []
            return measure("SR-2", "not stated", f"{p['id']} has no permit step, so the order of the earths cannot be told.", **facts)
        first = permits[0]["step"]
        late = [s["step"] for s in steps_of(p, "earth") if s["step"] > first]
        facts["earth_steps_after_the_permit"] = late
        problems = []
        if not_earthed:
            problems.append(f"{_join(not_earthed)} {'has' if len(not_earthed) == 1 else 'have'} no earth step")
        if late:
            problems.append(f"the earth is step {_join([str(n) for n in late])}, after the permit at step {first}")
        if not facts["earth_steps"]:
            problems.append("the plan has no earth step")
        if problems:
            text = "; ".join(problems)
            return measure("SR-2", "not met", f"In {p['id']} {text}.", **facts)
        return measure("SR-2", "met", f"Every isolation point of {p['id']} is earthed, at step "
                       f"{_join([str(n) for n in facts['earth_steps']])}, before the permit at step {first}.", **facts)

    def sr3(p):
        permit = p.get("permit") or {}
        holder, crew_id = permit.get("holder"), permit.get("holder_crew_id")
        if not permit.get("id") or not holder:
            return measure("SR-3", "not met", f"{p['id']} names no permit to work with a holder.", permit=permit)
        crew = d().get("am_crews", {}).get(crew_id or "", {})
        if not crew:
            return measure("SR-3", "not stated", f"The permit {permit['id']} names {holder} of {crew_id or 'no crew'}, and the "
                           "asset register holds no such crew, so the crew's skills cannot be told.", permit=permit,
                           holder_crew_skills=None)
        skills = crew.get("skills", [])
        if SKILL in skills:
            return measure("SR-3", "met", f"The permit {permit['id']} names {holder} of {crew_id} {crew.get('name', '')}, and "
                           f"the crew holds {SKILL}.", permit=permit, holder_crew_name=crew.get("name"), holder_crew_skills=skills)
        return measure("SR-3", "not met", f"The permit {permit['id']} names {holder} of {crew_id} {crew.get('name', '')}, and the "
                       f"crew does not hold {SKILL}. It holds {_join(skills)}.", permit=permit,
                       holder_crew_name=crew.get("name"), holder_crew_skills=skills)

    def sr4(p):
        opened = [x for s in steps_of(p, "operate") for x in s["devices"]]
        closed = [x for s in steps_of(p, "restore") for x in s["devices"]]
        facts = {"devices_opened_in_order": opened, "devices_closed_in_order": closed,
                 "reverse_of_the_opening_order": list(reversed(opened))}
        if closed == list(reversed(opened)) and len(opened) == 1:
            return measure("SR-4", "met", f"{p['id']} opens one isolation point, {opened[0]}, and closes it again as its "
                           "restoration step.", **facts)
        if closed == list(reversed(opened)):
            return measure("SR-4", "met", f"{p['id']} closes {_join(closed)} in the reverse order of opening {_join(opened)}.", **facts)
        return measure("SR-4", "not met", f"{p['id']} opens {_join(opened)} and closes {_join(closed)}; the reverse order would "
                       f"be {_join(list(reversed(opened)))}.", **facts)

    def model_customers(p):
        txs = []
        for dev in in_model(p):
            txs += [t for t in transformers_behind(d(), dev) if t not in txs]
        devices = d().get("nw_devices", {})
        return txs, sum(devices[t]["customers"] for t in txs)

    def sr5(p):
        txs, count = model_customers(p)
        plan = p.get("customers_off_supply_in_the_plan")
        facts = {"customers_off_in_the_plan": plan, "customers_off_in_the_model": count, "transformers_off_in_the_model": txs,
                 "difference": None if plan is None else count - plan}
        if plan is None:
            return measure("SR-5", "not stated", f"{p['id']} gives no count of customers off supply. The network model gives "
                           f"{count:,} behind {_join(in_model(p))}.", **facts)
        if plan == count:
            return measure("SR-5", "met", f"{p['id']} says {plan:,} customers are off supply, and the network model gives "
                           f"{count:,} behind {_join(in_model(p))} ({_join(txs)}).", **facts)
        return measure("SR-5", "disagree", f"{p['id']} says {plan:,} customers are off supply; the network model gives {count:,} "
                       f"behind {_join(in_model(p))} ({_join(txs)}). The figures differ by {abs(count - plan):,}.", **facts)

    def life_support_behind(p):
        out = []
        for dev in in_model(p):
            for u in usage_points_behind(d(), dev):
                if u["life_support_registered"] and u["id"] not in [x["id"] for x in out]:
                    out.append({"id": u["id"], "premises": u["premises"], "transformer_id": u["connected_to"],
                                "contact_by": u["contact_by"]})
        return out

    def sr6(p):
        behind = life_support_behind(p)
        named = {x.get("usage_point_id"): x for x in p.get("life_support_named_in_the_plan", [])}
        with_backup = [u["id"] for u in behind if named.get(u["id"], {}).get("backup_arrangement")]
        missing = [u["id"] for u in behind if u["id"] not in with_backup]
        facts = {"life_support_usage_points_off_supply": behind, "named_in_the_plan_with_a_backup": with_backup,
                 "not_named_with_a_backup": missing}
        if not behind:
            return measure("SR-6", "met", f"No usage point registered for life support is behind {_join(in_model(p))}, so the "
                           "rule asks the plan to name nobody.", **facts)
        if missing:
            listed = "; ".join(f"{u['id']} at {u['premises']}" for u in behind if u["id"] in missing)
            return measure("SR-6", "not met", f"Registered for life support and off supply, and not named in {p['id']} with a "
                           f"backup arrangement: {listed}.", **facts)
        return measure("SR-6", "met", f"Every life-support usage point off supply is named in {p['id']} with a backup "
                       f"arrangement: {_join(with_backup)}.", **facts)

    def sr7(p):
        outages = d().get("ou_outages", {})
        under = [o for o in outages.values() if o.get("switching_plan_id") == p["id"] and o.get("kind") == "planned"]
        if not under and p.get("outage_id") in outages:
            under = [outages[p["outage_id"]]]
        ws, we = p["window_start"], p["window_end"]
        window = f"{long_time(ws)} to {long_time(we)}"
        facts = {"window": window, "outage_named_in_the_plan": p.get("outage_id"),
                 "planned_outages_found": [{"id": o.get("id"), "kind": o.get("kind"), "status": o.get("status"),
                                            "start": o.get("start"), "end": o.get("end"),
                                            "customers_affected": o.get("customers_affected")} for o in under]}
        for o in under:
            if o.get("kind") == "planned" and o.get("start") and o.get("end") and o["start"] <= ws and o["end"] >= we:
                return measure("SR-7", "met", f"The planned outage {o['id']} runs from {long_time(o['start'])} to "
                               f"{long_time(o['end'])} and covers the window of {p['id']}, {window}.", **facts)
        if under:
            o = under[0]
            if o.get("kind") != "planned":
                return measure("SR-7", "not met", f"{o.get('id')}, the outage the plan names, is not a planned outage.", **facts)
            gap_before = max(0, minutes_between(ws, o["start"])) if o.get("start") else None
            gap_after = max(0, minutes_between(o["end"], we)) if o.get("end") else None
            return measure("SR-7", "not met", f"The planned outage {o.get('id')} runs from "
                           f"{long_time(o['start']) if o.get('start') else 'a time not held'} to "
                           f"{long_time(o['end']) if o.get('end') else 'a time not held'} and does not cover the window of "
                           f"{p['id']}, {window}: {gap_before if gap_before is not None else 'cannot be told'} minutes "
                           f"uncovered at the start and {gap_after if gap_after is not None else 'cannot be told'} at the end.",
                           **facts)
        named = p.get("outage_id")
        return measure("SR-7", "not met", (f"{p['id']} names the outage {named}, and the outage system holds no planned outage "
                                           f"with that id for the window {window}." if named else
                                           f"The outage system holds no planned outage under {p['id']} for the window {window}."),
                       **facts)

    def sr8(p):
        author, checker = p.get("author"), p.get("checked_by")
        people = d().get("ou_sw_rules", {}).get("SR-8", {}).get("authorised_persons", [])
        facts = {"author": author, "checked_by": checker, "checker_is_an_authorised_person": checker in people if checker else False,
                 "checker_is_the_author": bool(checker) and checker == author}
        if not checker:
            return measure("SR-8", "not met", f"{p['id']} records no checker.", **facts)
        if checker == author:
            return measure("SR-8", "not met", f"{p['id']} was checked by {checker}, who is also its author.", **facts)
        if checker not in people:
            return measure("SR-8", "not met", f"{p['id']} was checked by {checker}, who is not on the list of authorised persons.",
                           **facts)
        return measure("SR-8", "met", f"{p['id']} was written by {author} and checked by {checker}, a second authorised person.",
                       **facts)

    def whole(p: dict) -> dict:
        if p.get("service") != "electricity":
            measures = [measure(r, "rules silent", f"{p['id']} is work on the {p.get('service')} network. {RULES_COVER} "
                                f"The system measures no rule for it.") for r in RULE_IDS]
            note = (f"{p['id']} is work on the {p.get('service')} network, and {RULES_COVER[0].lower() + RULES_COVER[1:]} Every rule "
                    "is silent on it. A matter the rules do not cover is for the control manager.")
            txs, count, behind = [], 0, []
        else:
            measures = [sr1(p), sr2(p), sr3(p), sr4(p), sr5(p), sr6(p), sr7(p), sr8(p)]
            by = {}
            for m in measures:
                by.setdefault(m["standing"], []).append(m["rule_id"])
            note = (f"Of the eight rules, met: {_join(by.get('met', []))}. Not met: {_join(by.get('not met', []))}. "
                    f"Disagree: {_join(by.get('disagree', []))}. Not stated: {_join(by.get('not stated', []))}.")
            txs, count = model_customers(p)
            behind = life_support_behind(p)
        return {**received(p),
                "added_by_the_utility": {
                    "window_written_out": f"{long_time(p['window_start'])} to {long_time(p['window_end'])}",
                    "window_minutes": minutes_between(p["window_start"], p["window_end"]),
                    "isolation_points_in_the_model": in_model(p) if p.get("service") == "electricity" else [],
                    "transformers_off_in_the_model": txs,
                    "customers_off_in_the_model": count,
                    "life_support_usage_points_off_supply": behind,
                    "rule_measures": measures,
                    "rule_measures_sentence": note,
                }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/switching-rules", "get_switching_rules", "Get the switching rules SR-1 to SR-8",
         "Read the eight switching rules of the utility, in order. Each rule gives its id (SR-1 to SR-8), a title, the rule as one "
         "sentence, how the system judges it for a plan, and what it covers (the electricity network). SR-8 also lists the "
         "authorised persons who may check a plan. The answer adds a sentence on what the rules do not cover: work on the gas or "
         "water network. The operation judges no plan: the read of a switching plan gives the measure of each rule.")
    def get_switching_rules():
        return listing(list(d().get("ou_sw_rules", {}).values()), covers="the electricity network",
                       sentence="The switching rules are the eight rules SR-1 to SR-8. " + RULES_COVER +
                                " A plan the rules do not cover is for the control manager to decide.")

    @reg(app, "get", "/switching-plans", "list_switching_plans", "List switching plans",
         "List the switching plans the outage system holds, as they were submitted: id, status, service, region, the work, the "
         "equipment worked on, the isolation points, the window, the planned outage the plan names, the steps, the permit, the "
         "customers the plan says are off supply, the life-support customers it names, the author and the checker. Two filters, "
         "both optional: a status and words. The words match any word, never all of them, over the id, the work, the region and "
         "the device ids; with no words everything is listed. A list that finds nothing answers 200 with an empty list and a "
         "sentence. The list holds no measure of a rule and no saved review: drafts_on_file only counts the reviews.")
    def list_switching_plans(
            status: str | None = Query(None, description="Only plans with this status, for example submitted for checking."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        words = set(_words(q or ""))
        want = _flat(status or "")
        items = []
        for p in d().get("ou_sw_plans", {}).values():
            if want and _flat(p["status"]) != want:
                continue
            if words and not words & set(_words(" ".join([p["id"], p["work"], p["region"], *p["devices"]]))):
                continue
            items.append(received(p))
        looked = "; ".join(x for x in (f"status {status}" if status else "",
                                       f"any of the words {', '.join(sorted(words))}" if words else "") if x) or "every switching plan"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The outage system holds no switching plan that matches."))

    @reg(app, "get", "/switching-plans/{plan_id}/as-submitted", "read_switching_plan",
         "Read one switching plan as the planner submitted it, with no measure of a rule",
         "Read one switching plan as it was submitted, and nothing the system worked out: id, status, service (electricity, gas "
         "or water), region, the work, work_equipment_id, isolation_points, devices, window_start and window_end, outage_id (the "
         "planned outage the plan names, empty when none), the steps in order (each with its number, its action, its text and the "
         "devices it names), the permit with its id, its holder and the holder's crew, the customers the plan says are off supply, "
         "the life-support usage points the plan names each with its backup arrangement, the author, the checker (checked_by) and "
         "the planner's notes. It gives no standing, no sentence and no count of the network model: read the plan with the measure "
         "of each rule for those. Saved reviews are not part of this read: drafts_on_file only counts them. An id the system does "
         "not hold answers 404 with the id written out. It reads only.")
    def read_switching_plan(plan_id: str = plan_p):
        return received(plan_or_404(plan_id))

    @reg(app, "get", "/switching-plans/{plan_id}", "get_switching_plan", "Get one switching plan with the measure of each rule",
         "Read one switching plan, whole, in one call. First the plan as it was submitted: id, status, service (electricity, gas "
         "or water), region, the work, work_equipment_id, isolation_points (the devices the plan opens to make the work dead), "
         "devices (every device the plan names), window_start and window_end, outage_id (the planned outage the plan names, empty "
         "when none), steps in order (each with its number, its action: operate, isolate, earth, issue permit, work, cancel permit, "
         "remove earth or restore, its text and the devices it names), the permit with its id, its holder and the holder's crew, "
         "the customers the plan says are off supply, the life-support usage points the plan names each with its backup "
         "arrangement, the author, the checker (checked_by) and notes. "
         "Then, under added_by_the_utility, what the system worked out: the window written out and its length in minutes; the "
         "isolation points that are devices in the network model; the transformers and the customers behind them (the model's "
         "count); the life-support usage points behind the isolation points with their premises; and rule_measures, one entry for "
         "each of SR-1 to SR-8 with standing (met, not met, disagree, not stated or rules silent), met (true, false, or empty when "
         "it cannot be told), a sentence and the facts it turns on. SR-1 lists the isolation points not in the model. SR-2 lists "
         "isolation points with no earth step and earth steps numbered after the permit step. SR-3 reads the skills of the "
         "holder's crew in the asset register. SR-4 compares the closing order with the reverse of the opening order. SR-5 "
         "compares the plan's count with the model's: only exactly equal figures meet it, and different figures stand as "
         "disagree. SR-6 lists the life-support usage points off supply that the plan does not name with a backup. SR-7 looks "
         "for a planned outage under the plan that covers the window: an outage that starts exactly when the window starts and "
         "ends exactly when it ends covers it. SR-8 compares the checker with the author and the authorised persons. For a plan "
         "on the gas or water network every rule stands as rules silent, because the rules cover the electricity network only. "
         "The read does not approve the plan, issue a permit or operate a device, and it changes nothing in the network model. "
         "Saved reviews are not part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_switching_plan(plan_id: str = plan_p):
        return whole(plan_or_404(plan_id))

    @reg(app, "get", "/switching-plans/{plan_id}/reviews", "list_switching_reviews", "List the reviews saved on a switching plan",
         "Read every review saved on one switching plan, oldest first, each with its version number, who wrote it and when, its "
         "eight rows (rule, what the plan shows, source, mark), its proposal and its summary. A saved review is a proposal for the "
         "control engineer, not a fact of the plan and not an approval. With no review saved the list is empty and a sentence "
         "says so. An id the system does not hold answers 404 with the id written out.")
    def list_switching_reviews(plan_id: str = plan_p):
        p = plan_or_404(plan_id)
        items = p.get("review_drafts", [])
        return listing(items, plan_id=p["id"], sentence=(f"{len(items)} saved review(s) on {p['id']}." if items
                                                         else f"No review is saved on {p['id']}."))

    @reg(app, "post", "/switching-plans/{plan_id}/reviews", "save_switching_review",
         "Save a review of a switching plan against the switching rules (draft)",
         "Save the review of one switching plan against the switching rules: one row for each of SR-1 to SR-8, each with what the "
         "plan shows, the source and a mark (met, not met, not stated, disagree, rules silent), then the proposal (for the "
         "control engineer, complete; back to the planner; for the control manager, the rules do not cover it) and an optional "
         "summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It "
         "changes nothing else: the status of the plan stays as it was, no plan is approved, no permit is issued, no device is "
         "operated and the network model is untouched. Refused with 422, and nothing saved, when a rule is left out or given "
         "twice (the refusal names the rules), or when a mark or the proposal is not one of the words above. The rows are stored "
         "in the order of the rules whatever order they were sent in. An id the system does not hold answers 404 and nothing is "
         "saved.")
    def save_switching_review(body: SwitchingReview, plan_id: str = plan_p):
        p = plan_or_404(plan_id)
        sent = [r.rule_id for r in body.rows]
        left_out = [r for r in RULE_IDS if r not in sent]
        twice = sorted({r for r in sent if sent.count(r) > 1}, key=RULE_IDS.index)
        if left_out or twice:
            raise HTTPException(422, "A switching review holds one row for each of the eight rules SR-1 to SR-8, each once. "
                                     f"Left out: {', '.join(left_out) or 'none'}. Given more than once: "
                                     f"{', '.join(twice) or 'none'}. Nothing was saved.")
        rows = sorted((r.model_dump() for r in body.rows), key=lambda r: RULE_IDS.index(r["rule_id"]))
        v = st.add_draft(p, "review_drafts", {"plan_id": p["id"], "rows": rows, "proposal": body.proposal,
                                              "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "plan_id": p["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {p['id']} as a draft. The plan itself is unchanged."}
