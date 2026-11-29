"""Assets, part 2: inspection rounds and the condition rules AC-1 to AC-6, added to the assets system's app.

For each asset of a round the system works out its age, the grade of each test result, whether a test series is rising,
the failures in the last 36 months, the open work orders, whether the inspection is overdue and by how many days, the
health index from 1 (good) to 5 (poor), and the one condition rule that applies. Nothing here raises a work order or
changes an asset record.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_assets_condition import HEALTH_INDEX_METHOD, RULE_ORDER, TEST_BANDS, TEST_NEEDED, add_months
from ..seed_common import long_date, long_time
from ..seed_network import usage_points_behind

DRAFT_SETS = ("review_drafts",)
RULE = Literal["AC-1", "AC-2", "AC-3", "AC-4", "AC-5", "AC-6"]
CONDITION_MARK = Literal["replace", "refurbish", "monitor", "inspection overdue", "cannot be told"]
CONDITION_PROPOSAL = Literal["for the asset manager, the round is reviewed", "for the asset manager, a record to settle first"]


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


def _num(value) -> str:
    return f"{value:g}"


def grade_of(test: str, value: float) -> int:
    """The band a test value falls in. A value exactly on a lower bound takes that band's grade."""
    grade = 1
    for g, low in TEST_BANDS[test]["bands"]:
        if value >= low:
            grade = g
    return grade


class ConditionRow(ForgivingModel):
    asset_id: str = Field(..., min_length=1, description="The asset the row is for, as the round lists it, for example TX-622.")
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the inspection, the tests, the failures and the work orders show for the asset, in one line, with the figures as "
        "the system gave them. Where nothing was found, say so in plain words, for example: no oil test is held."))
    rule: RULE = Field(..., description="The condition rule the system applied to the asset: one of AC-1 to AC-6.")
    source: str = Field("-", description="Where the facts come from: the round's id, the test's sample reference, the outage "
                                         "or the work order. A hyphen when there is no source to name.")
    mark: CONDITION_MARK = Field(..., description=(
        "replace (AC-1 or AC-4), refurbish (AC-2), monitor (AC-3), inspection overdue (AC-5) or cannot be told (AC-6)."))

    @field_validator("asset_id", mode="before")
    @classmethod
    def _id_upper(cls, value):
        return value.strip().upper() if isinstance(value, str) else value


class ConditionReview(ForgivingModel):
    rows: list[ConditionRow] = Field(..., min_length=1, description=(
        "One row for each asset of the round, each asset once. They are stored in the order of the round."))
    proposal: CONDITION_PROPOSAL = Field(..., description=(
        "for the asset manager, the round is reviewed: every asset has a mark from a record. for the asset manager, a record "
        "to settle first: an asset's index cannot be told. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary of the review. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, CONDITION_PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return st.settings.utility_today

    round_p = Path(..., description="The inspection round's id, for example INS-311.")

    def round_or_404(round_id: str) -> dict:
        r = d().get("am_inspection_rounds", {}).get(round_id.strip().upper())
        if r is None:
            raise not_found("inspection round", round_id, "The assets system holds no inspection round with that id. Nothing "
                                                          "else was looked up and nothing was saved.")
        return r

    def received(r: dict) -> dict:
        return {**{k: v for k, v in r.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"condition_reviews": len(r.get("review_drafts", []))}}

    # ------------------------------------------------------------ the asset, where it is held
    def find_asset(aid: str) -> dict | None:
        pole = d().get("am_assets", {}).get(aid)
        if pole:
            region = d().get("nw_feeders", {}).get(pole.get("feeder_id"), {}).get("region")
            return {"kind": "pole", "held_in": "the asset register", "place": pole.get("place"), "region": region,
                    "year": pole.get("year_installed"), "record": pole}
        dev = d().get("nw_devices", {}).get(aid)
        if dev:
            return {"kind": dev["kind"], "held_in": "the network model", "place": dev.get("place"), "region": dev.get("region"),
                    "year": None, "record": dev}
        main = d().get("nw_water_mains", {}).get(aid)
        if main:
            region = d().get("nw_water_zones", {}).get(main.get("zone_id"), {}).get("region")
            return {"kind": "water main", "held_in": "the network model", "place": main.get("place"), "region": region,
                    "year": main.get("year_laid"), "record": main}
        gov = d().get("nw_gas_governors", {}).get(aid)
        if gov:
            region = d().get("nw_gas_areas", {}).get(gov.get("area_id"), {}).get("region")
            return {"kind": "gas governor", "held_in": "the network model", "place": gov.get("place"), "region": region,
                    "year": None, "record": gov}
        return None

    # ------------------------------------------------------------ the parts of an asset's measure
    def tests_part(aid, klass, cr):
        test = TEST_NEEDED.get(klass)
        if not test:
            return {"test_needed": None, "series": [], "latest": None, "latest_grade": None, "rising": None,
                    "sentence": f"A {klass} needs no test under the condition rules; its index comes from the inspection."}
        series = sorted((t for t in cr.get("tests", []) if t.get("test") == test and t.get("taken_on", "") <= today().isoformat()),
                        key=lambda t: t["taken_on"])
        if not series:
            return {"test_needed": test, "series": [], "latest": None, "latest_grade": None, "rising": None,
                    "sentence": f"A {klass} needs an {test} under the condition rules, and no {test} result is held for {aid}."
                    if test[0] in "aeiou" else
                    f"A {klass} needs a {test} under the condition rules, and no {test} result is held for {aid}."}
        rows = [{**t, "grade": grade_of(test, t["value"]), "taken_on_written_out": long_date(t["taken_on"])} for t in series]
        values = [t["value"] for t in series]
        rising = len(values) >= 3 and all(b > a for a, b in zip(values, values[1:]))
        unit = series[0]["unit"]
        listed = ", ".join(f"{_num(t['value'])} on {long_date(t['taken_on'])} ({t['sample_ref']})" for t in series)
        if rising:
            trend = "Rising: each result is higher than the one before."
        elif len(values) < 3:
            trend = f"Not rising: {len(values)} result{'' if len(values) == 1 else 's'} held, and rising needs at least three."
        else:
            trend = "Not rising: a result is not higher than the one before it."
        latest = rows[-1]
        return {"test_needed": test, "measure": series[0]["measure"], "unit": unit, "series": rows, "latest": latest,
                "latest_grade": latest["grade"], "rising": rising,
                "sentence": (f"{test.capitalize()}, {series[0]['measure']} in {unit}: {listed}. The latest, "
                             f"{_num(latest['value'])} {unit}, is grade {latest['grade']}. {trend}")}

    def failures_part(aid, cr):
        start = add_months(today().isoformat(), -36)
        found = [{**f, "source": f"the condition record of {aid}", "outage_id": None} for f in cr.get("failures", [])]
        for o in d().get("ou_outages", {}).values():
            if o.get("kind") == "unplanned" and aid in (o.get("main_id"), o.get("device_id")) and o.get("start"):
                found.append({"kind": "burst" if o.get("service") == "water" else "fault", "on": o["start"][:10],
                              "what": o.get("title", ""), "supply_restored_at": o.get("end"), "source": o["id"],
                              "outage_id": o["id"], "recorded_by": "the outage system"})
        found.sort(key=lambda f: f["on"], reverse=True)
        counted = [f for f in found if start <= f["on"] <= today().isoformat()]
        older = [f for f in found if f["on"] < start]
        for f in found:
            f["on_written_out"] = long_date(f["on"])
            f["in_the_36_months"] = f in counted
        def name(f):
            return f"{f['on_written_out']} ({f['outage_id']})" if f["outage_id"] else f["on_written_out"]
        if counted:
            sentence = (f"{len(counted)} failure{'' if len(counted) == 1 else 's'} on {aid} from {long_date(start)} to "
                        f"{long_date(today().isoformat())}: {_join([name(f) for f in counted])}.")
        else:
            sentence = f"No failure on {aid} is recorded from {long_date(start)} to {long_date(today().isoformat())}."
        if older:
            sentence += (f" {len(older)} earlier failure{'' if len(older) == 1 else 's'}, on {_join([name(f) for f in older])}, "
                         f"{'is' if len(older) == 1 else 'are'} before the 36 months and not counted.")
        return {"window_from": start, "window_to": today().isoformat(), "failures": found,
                "failures_in_36_months": len(counted), "earlier_failures_not_counted": len(older), "sentence": sentence}

    def work_orders_part(aid):
        wos = [w for w in d().get("am_work_orders", {}).values() if w.get("asset_id") == aid and w.get("status") != "completed"]
        rows = [{"id": w["id"], "work": w.get("work"), "status": w.get("status"), "raised_on": long_date(w["raised_at"]),
                 "priority": w.get("priority")} for w in sorted(wos, key=lambda w: w["id"])]
        if rows:
            sentence = f"Open work orders on {aid}: " + "; ".join(
                f"{w['id']}, {w['work']}, {w['status']}, raised {w['raised_on']}" for w in rows) + "."
        else:
            sentence = f"No open work order on {aid} is held."
        return {"open_work_orders": rows, "sentence": sentence}

    def inspection_part(aid, entry, cr, rid):
        interval = cr.get("inspection_interval_months")
        if entry.get("inspected"):
            due = add_months(entry["inspected_on"], interval) if interval else None
            return {"inspected_in_the_round": True, "inspected_on": entry["inspected_on"], "due_on": due, "overdue": False,
                    "days_overdue": 0,
                    "sentence": f"{aid} was inspected in {rid} on {long_date(entry['inspected_on'])}." + (
                        f" Its next inspection is due on {long_date(due)}." if due else "")}
        due = cr.get("next_inspection_due_on")
        why = entry.get("not_inspected_because") or "No reason is recorded."
        if not due:
            return {"inspected_in_the_round": False, "inspected_on": None, "due_on": None, "overdue": None, "days_overdue": None,
                    "sentence": f"{aid} was not inspected in {rid}. {why} Its inspection due date is not held, so whether it "
                                "is overdue cannot be told."}
        days = (today() - date.fromisoformat(due)).days
        if days > 0:
            return {"inspected_in_the_round": False, "inspected_on": None, "due_on": due, "overdue": True, "days_overdue": days,
                    "sentence": f"{aid} was not inspected in {rid}. {why} Its inspection was due on {long_date(due)}, "
                                f"{days} days before the utility date, so it is overdue by {days} days."}
        return {"inspected_in_the_round": False, "inspected_on": None, "due_on": due, "overdue": False, "days_overdue": 0,
                "sentence": f"{aid} was not inspected in {rid}. {why} Its inspection is due on {long_date(due)}, which is not "
                            "before the utility date, so it is not overdue."}

    def findings_part(aid, entry, cr, rid):
        if entry.get("inspected"):
            return entry.get("findings", []), f"the inspection of {long_date(entry['inspected_on'])} in {rid}"
        last = cr.get("last_inspection") or {}
        if last.get("findings"):
            return last["findings"], f"the last inspection, on {long_date(last['on'])}"
        return [], None

    def index_part(aid, klass, findings, findings_from, tests):
        grades = [f["grade"] for f in findings if isinstance(f.get("grade"), int)]
        worst = max(grades) if grades else None
        if tests["test_needed"] and tests["latest"] is None:
            return {"health_index": None, "highest_finding_grade": worst, "latest_test_grade": None,
                    "sentence": f"The health index of {aid} cannot be told: a {klass} needs an {tests['test_needed']} result, "
                                "and none is held." if tests["test_needed"][0] in "aeiou" else
                                f"The health index of {aid} cannot be told: a {klass} needs a {tests['test_needed']} result, "
                                "and none is held."}
        parts = [g for g in (worst, tests["latest_grade"]) if g is not None]
        if not parts:
            return {"health_index": None, "highest_finding_grade": None, "latest_test_grade": None,
                    "sentence": f"The health index of {aid} cannot be told: no finding and no test result is held."}
        index = max(parts)
        words = []
        if worst is not None:
            words.append(f"the highest finding grade at {findings_from} ({worst})")
        if tests["latest_grade"] is not None:
            words.append(f"the grade of the latest {tests['test_needed']} ({tests['latest_grade']})")
        return {"health_index": index, "highest_finding_grade": worst, "latest_test_grade": tests["latest_grade"],
                "sentence": f"Health index {index}: the higher of {_join(words)}." if len(words) > 1 else
                            f"Health index {index}: {words[0]}."}

    def rule_part(aid, klass, index, tests, failures, inspection):
        applies = {}
        if klass == "water main" and failures["failures_in_36_months"] >= 3:
            applies["AC-4"] = ("replace", f"AC-4: {aid} is a water main with {failures['failures_in_36_months']} bursts in the "
                                          "last 36 months, three or more, so it is to be replaced whatever its health index.")
        if inspection["overdue"]:
            applies["AC-5"] = ("inspection overdue", f"AC-5: {aid} is past its inspection date by {inspection['days_overdue']} "
                                                     "days and was not inspected.")
        if tests["test_needed"] and tests["latest"] is None:
            applies["AC-6"] = ("cannot be told", f"AC-6: no {tests['test_needed']} result is held for {aid}, so its health "
                                                 "index cannot be told.")
        if index == 5:
            applies["AC-1"] = ("replace", f"AC-1: {aid} has health index 5.")
        elif index == 4 and tests.get("rising"):
            applies["AC-1"] = ("replace", f"AC-1: {aid} has health index 4 and its {tests['test_needed']} result is rising.")
        elif index == 4:
            applies["AC-2"] = ("refurbish", f"AC-2: {aid} has health index 4 and no rising test result.")
        if index in (1, 2, 3):
            extra = (f" Its {tests['test_needed']} result is rising, and AC-1 does not fire: AC-1 asks for index 4 or 5."
                     if tests.get("rising") else "")
            applies["AC-3"] = ("monitor", f"AC-3: {aid} has health index {index}, in 1 to 3.{extra}")
        order = [r for r in RULE_ORDER if r in applies]
        if not order:
            return {"rule": None, "standing": "cannot be told", "rules_set_aside": [],
                    "sentence": f"No condition rule can be applied to {aid}: its health index cannot be told."}
        first = order[0]
        mark, sentence = applies[first]
        aside = [{"rule": r, "would_give": applies[r][0]} for r in order[1:]]
        if aside:
            sentence += " Set aside, because " + first + " comes first: " + "; ".join(
                f"{a['rule']}, which would give {a['would_give']}" for a in aside) + "."
        return {"rule": first, "standing": mark, "rules_set_aside": aside, "sentence": sentence}

    def served_part(aid, klass, found):
        """The usage points registered for life support (electricity) or as priority customers (water, gas) that the asset serves."""
        rec = (found or {}).get("record") or {}
        ups = d().get("nw_usage_points", {}).values()
        if klass == "water main":
            zone = rec.get("zone_id")
            rows, how, word = [u for u in ups if u.get("connected_to") == zone and u.get("service") == "water"],                 f"in the water supply zone {zone} of the main", "priority customer"
        elif klass == "gas governor":
            area = rec.get("area_id")
            rows, how, word = [u for u in ups if u.get("connected_to") == area and u.get("service") == "gas"],                 f"in the gas pressure area {area} of the governor", "priority customer"
        elif klass == "pole":
            dev = rec.get("below_device_id")
            rows, how, word = (usage_points_behind(d(), dev) if dev else []),                 f"fed through {dev}, the device the pole stands below", "usage point registered for life support"
        else:
            rows, how, word = usage_points_behind(d(), aid), f"fed through {aid}", "usage point registered for life support"
        named = [u for u in rows if u.get("life_support_registered")]
        out = [{"usage_point_id": u["id"], "premises": u.get("premises"), "service": u.get("service"),
                "registered_as": "life support" if u.get("service") == "electricity" else "priority customer",
                "connected_to": u.get("connected_to"), "contact_by": u.get("contact_by")} for u in named]
        if out:
            names = "; ".join(f"{u['usage_point_id']}, {u['premises']}" for u in out)
            plural = "" if len(out) == 1 else "s"
            sentence = f"{aid} serves {len(out)} {word}{plural} {how}: {names}."
        else:
            sentence = f"{aid} serves no {word} {how}."
        return {"customers": out, "sentence": sentence}

    def asset_measure(entry, rid):
        aid = entry["asset_id"]
        found = find_asset(aid)
        cr = d().get("am_condition_records", {}).get(f"CR-{aid}", {})
        klass = cr.get("asset_class") or (found["kind"] if found else None)
        year = (found or {}).get("year") or cr.get("year_installed")
        age = today().year - year if year else None
        if found is None:
            held = {"held": False, "kind": klass, "held_in": None, "place": None, "region": None, "record": None,
                    "sentence": f"The asset register holds no asset with id {aid}, and neither does the network model."}
        else:
            held = {"held": True, "kind": found["kind"], "held_in": found["held_in"], "place": found["place"],
                    "region": found["region"], "record": found["record"],
                    "sentence": f"{aid} is a {found['kind']} at {found['place']}, held in {found['held_in']}."}
        findings, findings_from = findings_part(aid, entry, cr, rid)
        tests = tests_part(aid, klass, cr)
        failures = failures_part(aid, cr)
        wos = work_orders_part(aid)
        inspection = inspection_part(aid, entry, cr, rid)
        index = index_part(aid, klass, findings, findings_from, tests)
        rule = rule_part(aid, klass, index["health_index"], tests, failures, inspection)
        served = served_part(aid, klass, found)
        return {"asset_id": aid, "asset": held, "asset_class": klass, "year_installed": year, "age_years": age,
                "age_sentence": (f"Installed in {year}, {age} years before the utility year." if year else
                                 f"The year {aid} was installed is not held, so its age cannot be told."),
                "findings_used": findings, "findings_from": findings_from, "tests": tests, "failures": failures,
                "work_orders": wos, "inspection": inspection, "health_index": index["health_index"],
                "health_index_parts": {"highest_finding_grade": index["highest_finding_grade"],
                                       "latest_test_grade": index["latest_test_grade"]},
                "health_index_sentence": index["sentence"], "rule": rule["rule"], "standing": rule["standing"],
                "rules_set_aside": rule["rules_set_aside"], "rule_sentence": rule["sentence"],
                "life_support_or_priority_customers": served["customers"],
                "life_support_or_priority_sentence": served["sentence"],
                "condition_record_id": cr.get("id")}

    def whole(r: dict) -> dict:
        measures = [asset_measure(e, r["id"]) for e in r.get("assets", [])]
        by: dict = {}
        for m in measures:
            by.setdefault(m["standing"], []).append(m["asset_id"])
        marks = ("replace", "refurbish", "monitor", "inspection overdue", "cannot be told")
        sentence = f"Of the {len(measures)} assets of {r['id']}: " + " ".join(
            f"{mark.capitalize()}: {_join(by.get(mark, []))}." for mark in marks)
        unsettled = by.get("cannot be told", [])
        return {**received(r), "added_by_the_utility": {
            "utility_date": today().isoformat(),
            "closed_written_out": long_time(r["closed_at"]) if r.get("closed_at") else None,
            "asset_measures": measures,
            "standing_by_asset": {m["asset_id"]: m["standing"] for m in measures},
            "standings_sentence": sentence,
            "assets_whose_index_cannot_be_told": unsettled,
            "records_to_settle_sentence": (f"The health index cannot be told for {_join(unsettled)}: a record to settle."
                                           if unsettled else "Every asset of the round has a health index or a rule from a record."),
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/condition-rules", "get_condition_rules", "Get the condition rules AC-1 to AC-6 and the health index method",
         "Read the condition rules of the asset register, AC-1 to AC-6, each with its id, its title, the rule as one sentence, the "
         "mark it gives (replace, refurbish, monitor, inspection overdue, cannot be told), how the system judges it, and its order. "
         "Also the health index method: the scale from 1 (good) to 5 (poor); how the index is worked out (the highest grade among "
         "the inspector's findings at the latest inspection and the grade of the latest result of the test the class needs); the "
         "test each class needs (an oil test for a distribution transformer, an outlet pressure test for a gas governor, none for "
         "a pole or a water main); the grade bands of each test, where a value exactly on a band's lower bound takes that band's "
         "grade; what rising means (at least three results, each higher than the one before; equal is not rising); the 36-month "
         "window for failures (its first day included); and the order the rules are applied in (AC-4, AC-5, AC-6, AC-1, AC-2, "
         "AC-3: each asset gets the first that applies). The operation judges no asset: the read of a round does that.")
    def get_condition_rules():
        rules = sorted(d().get("am_condition_rules", {}).values(), key=lambda r: r["id"])
        return listing(rules, health_index_method=HEALTH_INDEX_METHOD,
                       sentence="The condition rules are AC-1 to AC-6. Each asset gets one rule, the first that applies in the "
                                "order AC-4, AC-5, AC-6, AC-1, AC-2, AC-3.")

    @reg(app, "get", "/inspection-rounds", "list_inspection_rounds", "List inspection rounds",
         "List the inspection rounds the assets system holds, as the inspector closed them: id, title, regions, status, the date "
         "started, when it closed, and each asset of the round with whether it was inspected, the date, the findings with their "
         "grades and the reason an asset was not inspected. Two filters, both optional: a status and words. The words match any "
         "word, never all of them, over the id, the title, the regions and the asset ids; with no words everything is listed. A "
         "list that finds nothing answers 200 with an empty list and a sentence. The list holds nothing worked out and no saved "
         "review: drafts_on_file only counts the reviews.")
    def list_inspection_rounds(
            status: str | None = Query(None, description="Only rounds with this status, for example closed."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        words = set(_words(q or ""))
        want = _flat(status or "")
        items = []
        for r in d().get("am_inspection_rounds", {}).values():
            if want and _flat(r.get("status", "")) != want:
                continue
            text = " ".join([r["id"], r.get("title", ""), *r.get("regions", []), *[e["asset_id"] for e in r.get("assets", [])]])
            if words and not words & set(_words(text)):
                continue
            items.append(received(r))
        looked = "; ".join(x for x in (f"status {status}" if status else "",
                                       f"any of the words {', '.join(sorted(words))}" if words else "") if x) or "every inspection round"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The assets system holds no inspection round that matches."))

    @reg(app, "get", "/inspection-rounds/{round_id}", "get_inspection_round",
         "Get one inspection round with the condition of each asset worked out",
         "Read one inspection round, whole, in one call. First the round as the inspector closed it: id, title, regions, status, "
         "started_on, closed_at, and assets: for each asset its id, whether it was inspected, the date, the findings each with a "
         "grade from 1 (good) to 5 (poor), a note, and the reason it was not inspected. "
         "Then, under added_by_the_utility, asset_measures, one for each asset in the order of the round: the asset and where it "
         "is held (the asset register for a pole, the network model for a transformer, a water main or a gas governor) with its "
         "place and region; its class, year installed and age in years (the utility year less the year installed); the findings "
         "the index uses (those of this round, or of the last inspection for an asset not inspected in it); tests: the test the "
         "class needs, every result held in date order with its value, unit, sample reference and grade, the latest, and rising "
         "(true when at least three results each rise above the one before; equal is not rising), or the sentence that no result "
         "is held; failures: every failure recorded on the asset (the outages of the outage system on it and the failures on its "
         "condition record), each with its date and source, the count in the 36 months to the utility date (the first day of the "
         "window included) and the earlier failures not counted; work_orders: the open work orders on the asset (any status but "
         "completed); inspection: whether it was inspected in the round, the due date, overdue and days_overdue (due before the "
         "utility date and not inspected; due exactly on the utility date is not overdue); health_index from 1 to 5, the highest "
         "of the finding grades and the latest test grade, or empty when it cannot be told; rule, the one condition rule that "
         "applies (the first in the order AC-4, AC-5, AC-6, AC-1, AC-2, AC-3); standing, the mark in the words of the review "
         "(replace, refurbish, monitor, inspection overdue, cannot be told); rules_set_aside, the later rules that would also "
         "apply; life_support_or_priority_customers, the usage points the asset serves that are registered for life support "
         "(electricity: behind the transformer, or behind the device a pole stands below, in the network model) or as priority "
         "customers (water: in the main's supply zone; gas: in the governor's pressure area), each with its premises, or an "
         "empty list; and a sentence for each part. Then standing_by_asset, standings_sentence and the assets whose index cannot be "
         "told. The read raises no work order and changes no asset record. Saved reviews are not part of this read: "
         "drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_inspection_round(round_id: str = round_p):
        return whole(round_or_404(round_id))

    @reg(app, "get", "/inspection-rounds/{round_id}/reviews", "list_condition_reviews",
         "List the condition reviews saved on an inspection round",
         "Read every condition review saved on one inspection round, oldest first, each with its version number, who wrote it "
         "and when, its rows (asset, what the records show, rule, source, mark), its proposal and its summary. A saved review is "
         "a proposal for the asset manager, not a fact of the round. With no review saved the list is empty and a sentence says "
         "so. An id the system does not hold answers 404 with the id written out.")
    def list_condition_reviews(round_id: str = round_p):
        r = round_or_404(round_id)
        items = r.get("review_drafts", [])
        return listing(items, round_id=r["id"], sentence=(f"{len(items)} saved review{'' if len(items) == 1 else 's'} on {r['id']}." if items
                                                          else f"No condition review is saved on {r['id']}."))

    @reg(app, "post", "/inspection-rounds/{round_id}/reviews", "save_condition_review",
         "Save a condition review of an inspection round for the asset manager (draft)",
         "Save the condition review of one inspection round: one row for each asset of the round, each with what the records "
         "show, the rule (AC-1 to AC-6), the source and a mark (replace, refurbish, monitor, inspection overdue, cannot be told), "
         "then the proposal (for the asset manager, the round is reviewed; for the asset manager, a record to settle first) and an "
         "optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. "
         "It changes nothing else: no work order is raised, no asset record changes and the round stays as it is. Refused with "
         "422, and nothing saved, when an asset of the round is left out or given twice, or a row names an asset the round does "
         "not hold (the refusal names them), or when a rule, a mark or the proposal is not one of the words above. Rows are "
         "stored in the order of the round whatever order they were sent in. An id the system does not hold answers 404 and "
         "nothing is saved.")
    def save_condition_review(body: ConditionReview, round_id: str = round_p):
        r = round_or_404(round_id)
        order = [e["asset_id"] for e in r.get("assets", [])]
        sent = [row.asset_id for row in body.rows]
        left_out = [a for a in order if a not in sent]
        twice = [a for a in order if sent.count(a) > 1]
        strange = sorted({a for a in sent if a not in order})
        if left_out or twice or strange:
            raise HTTPException(422, f"A condition review holds one row for each asset of {r['id']} ({', '.join(order)}), each "
                                     f"once. Left out: {', '.join(left_out) or 'none'}. Given more than once: "
                                     f"{', '.join(twice) or 'none'}. Not in the round: {', '.join(strange) or 'none'}. "
                                     "Nothing was saved.")
        rows = sorted((row.model_dump() for row in body.rows), key=lambda x: order.index(x["asset_id"]))
        v = st.add_draft(r, "review_drafts", {"round_id": r["id"], "rows": rows, "proposal": body.proposal,
                                              "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "round_id": r["id"], "draft": v,
                "message": f"Condition review version {v['version']} is saved on {r['id']} as a draft. No work order was "
                           "raised and no asset record changed."}
