"""Licensing, part 5: code enforcement case files, added to the licensing app.

For a violation report the system gives, in one read, the parts of the case file: the violation as reported, the premises
and the business the registry holds there, the earlier violations of the same kind at the premises with the window of 24
months, the inspections of the premises, the enforcement steps taken on the case, the money owed by the business and its
owner, and the options the enforcement policy lists for the next step. Where the business the report names is not the one
the registry holds at the premises, the records disagree and no options are given; where the policy does not cover the
kind, it says so. Nothing here serves a notice, fines anyone or decides the outcome.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import long_date
from ..seed_licensing_enforcement import KINDS_COVERED
from ..seed_licensing_inspections import reports_at
from ..seed_registry import business_of, business_of_premises, money_owed_by, name_of, owed_measure, premises_of, staff_of
from .review_shared import plural
from .case_files import case_file_operations, draft_body, drafts_left_out, part
from .licensing_shared import join, same_date_months_before

FIELD = "case_file_drafts"
STANDINGS = ("on file", "nothing held", "records disagree", "policy silent", "cannot tell")
PROPOSALS = ("for the licensing manager, the records disagree: settle them first",
             "for the licensing manager, the enforcement policy does not cover it",
             "for the licensing manager, the options of the enforcement policy are set out")

CaseFileDraft = draft_body(
    "EnforcementCaseFileDraft",
    part_words="the violation reported; the premises and the business; earlier violations here; inspections here; "
               "enforcement steps taken; money owed; options under the enforcement policy.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: the records disagree (any part is records disagree); the enforcement policy does "
                   "not cover it (any part is policy silent); otherwise the options of the enforcement policy are set out."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def lookup(ident: str):
        return d().get("lc_violation_reports", {}).get(ident.upper())

    def whole(r: dict) -> dict:
        data = d()
        policy = data.get("lc_enforcement_policy", {})
        reporter = staff_of(data, r.get("reported_by")) or {}
        prem = premises_of(data, r.get("premises_id")) or {}
        named = business_of(data, r.get("business_id")) or {}
        held = business_of_premises(data, r.get("premises_id"))
        parts = []

        parts.append(part("The violation reported", (
            f"{r['id']}, reported on {long_date(r['reported_on'])} by {reporter.get('id')} {reporter.get('name')}, "
            f"{reporter.get('role')}: {r['what_was_seen']} The kind is {r['kind']}."), r["id"], "on file"))

        held_ids = [b["id"] for b in held]
        agree = r.get("business_id") in held_ids
        if agree:
            text = (f"{r['premises_id']}, {prem.get('address')}; the registry holds {named.get('id')} "
                    f"{named.get('trading_name')} there, the business the report names.")
        else:
            there = join([f"{b['id']} {b['trading_name']}" for b in held]) if held else "no business"
            text = (f"The report names {r.get('business_id')} {named.get('trading_name')} at {r['premises_id']}, "
                    f"{prem.get('address')}; the registry holds {there} there. The two records disagree; neither is chosen.")
        parts.append(part("The premises and the business", text, f"{r['premises_id']}, {r.get('business_id')}",
                          "on file" if agree else "records disagree"))

        start = same_date_months_before(r["reported_on"], 24)
        earlier = sorted([x for x in data.get("lc_violation_reports", {}).values()
                          if x["id"] != r["id"] and x["premises_id"] == r["premises_id"] and x["kind"] == r["kind"]
                          and x["reported_on"] < r["reported_on"]], key=lambda x: x["reported_on"], reverse=True)
        inside = [x for x in earlier if x["reported_on"] >= start]
        if earlier:
            listed = "; ".join(f"{x['id']} reported on {long_date(x['reported_on'])}, "
                               f"{'inside' if x['reported_on'] >= start else 'before'} the window" for x in earlier)
            text = (f"Earlier violations of the same kind here: {listed}. The window of 24 months starts on "
                    f"{long_date(start)}, so {'an earlier violation is' if inside else 'no earlier violation is'} inside it.")
        else:
            text = f"No earlier violation of the same kind at {r['premises_id']}."
        parts.append(part("Earlier violations here", text, ", ".join(x["id"] for x in earlier) or "-",
                          "on file" if inside else "nothing held"))

        reports = reports_at(data, r["premises_id"])
        if reports:
            listed = "; ".join(f"{x['id']}, a {x['kind']} inspection on {long_date(x['inspected_on'])}, "
                               f"{'passed' if x['outcome'] == 'passed' else plural(len(x['findings']), 'finding')}"
                               for x in reports)
            text = f"Inspections of {r['premises_id']}, latest first: {listed}."
        else:
            text = f"No inspection of {r['premises_id']} is held."
        parts.append(part("Inspections here", text, ", ".join(x["id"] for x in reports) or "-",
                          "on file" if reports else "nothing held"))

        steps = r.get("steps", [])
        if steps:
            listed = "; ".join(f"{long_date(s['on'])}, {s['step']}, by {s['by']} {name_of(data, s['by'])}"
                               + (f", to comply by {long_date(s['comply_by'])}" if s.get("comply_by") else "")
                               for s in steps)
            text = f"Steps taken on {r['id']}: {listed}."
        else:
            text = f"No enforcement step has been taken on {r['id']}."
        parts.append(part("Enforcement steps taken", text, r["id"] if steps else "-", "on file" if steps else "nothing held"))

        owner = named.get("owner_resident_id") if agree else None
        owed = [owed_measure(o, r_today()) for o in money_owed_by(data, r.get("business_id") if agree else None, owner)]
        if owed:
            text = " ".join(o["sentence"] for o in owed) + " EP-5: money owed is recovered apart and does not change the step."
        elif agree:
            text = f"No money owed by {r['business_id']} or its owner is held."
        else:
            text = "Not looked up: the business is not settled."
        parts.append(part("Money owed", text, ", ".join(o["id"] for o in owed) or "-",
                          "on file" if owed else ("nothing held" if agree else "cannot tell")))

        rule = None
        if r["kind"] not in KINDS_COVERED:
            text = (f"EP-6: the policy covers goods on the pavement, trading after the licensed hours and trade waste on the "
                    f"highway. It does not cover {r['kind']}, so it lists no option.")
            standing, source = "policy silent", "EP-6"
        elif not agree:
            text = "No option is given until the business at the premises is settled."
            standing, source = "cannot tell", "-"
        else:
            notices = [x for x in steps if x.get("comply_by") and x["comply_by"] < r_today()]
            visits = [x for x in steps if notices and x["on"] > notices[-1]["comply_by"] and x.get("found_complied") is False]
            if notices and visits:
                rule = "EP-3"
                why = (f"a formal notice was served on {long_date(notices[-1]['on'])} to comply by "
                       f"{long_date(notices[-1]['comply_by'])}, and the visit of {long_date(visits[-1]['on'])} "
                       "found it not complied with")
            elif inside or any(s["step"] == "a warning letter" for s in steps):
                rule = "EP-2"
                why = join(([f"{inside[0]['id']} is inside the window"] if inside else []) +
                           (["a warning letter has been sent on this case"] if any(s["step"] == "a warning letter"
                                                                                   for s in steps) else []))
            else:
                rule = "EP-1"
                why = "no earlier violation of the same kind is inside the window and no step has been taken"
            text = f"{rule}, {policy[rule]['title'].lower()}: {why}. Options: {'; '.join(policy[rule]['options'])}."
            standing, source = "on file", rule
        parts.append(part("Options under the enforcement policy", text, source, standing, rule=rule))

        settle = [p["part"] for p in parts if p["standing"] in ("records disagree", "policy silent")]
        business_name = named.get("trading_name")
        return {**drafts_left_out(r, FIELD, "enforcement case files"), "added_by_the_authority": {
            "case_line": (f"{r['id']}, a violation of the kind {r['kind']} at {r['premises_id']}, {prem.get('address')}, "
                          f"reported against {r.get('business_id')} {business_name} on {long_date(r['reported_on'])}."),
            "for_whom": "the licensing manager",
            "parts": parts,
            "rule": rule,
            "sentence": (f"{len(parts)} parts, {len(settle)} to settle first, so the policy gives no option yet." if settle else
                         f"{len(parts)} parts. The enforcement policy's {rule} gives the options."),
        }}

    def r_today() -> str:
        return st.settings.municipality_today.isoformat()

    case_file_operations(
        app, st, base="/violation-reports", param="report_id", example="ENF-5601", noun="violation report",
        system="licensing system", lookup=lookup, whole=whole, field=FIELD, body=CaseFileDraft,
        read_op="get_enforcement_case_file", read_summary="Get one violation report as an enforcement case file",
        read_description=(
            "Read one violation report whole, in one call, as the parts of its case file. First the report as received: the "
            "premises, the business the reporter names, who reported it and when, the kind and what was seen, its status and "
            "each enforcement step taken (date, step, who, and a date to comply for a notice). Then, under "
            "added_by_the_authority: case_line, a sentence naming the case; for_whom; parts, each with part, sentence, "
            "source and standing (on file, nothing held, records disagree, policy silent, cannot tell): the violation "
            "reported; the premises and the business the registry holds there (records disagree when it is not the business "
            "the report names); earlier violations of the same kind at the premises with the window of 24 months (a "
            "violation on the window's first day counts); inspections of the premises; enforcement steps taken; money owed "
            "by the business and its owner on the authority date; and the options the enforcement policy EP-1 to EP-6 "
            "lists for the next step (policy silent for a kind it does not cover). Then rule and a sentence. The read serves "
            "no notice, fines no one and decides nothing. Saved case files are not part of this read: drafts_on_file only "
            "counts them. An id the system does not hold answers 404 with the id written out."),
        list_op="list_enforcement_case_files", list_summary="List the case files saved on a violation report",
        save_op="save_enforcement_case_file",
        save_summary="Save the case file of a violation report for the licensing manager (draft)",
        save_description=(
            "Save the case file of one violation report: one row for each part of the file, each with what the records "
            "show, the source and the standing (on file, nothing held, records disagree, policy silent, cannot tell), then "
            "the proposal (for the licensing manager: the records disagree, settle them first; the enforcement policy does "
            "not cover it; or the options of the enforcement policy are set out) and an optional summary. This is a draft: "
            "stored with who wrote it, a time and a version number, with earlier versions kept. It changes nothing else: no "
            "notice is served, no fine is set and the case stays open. Refused with 422, and nothing saved, when a standing "
            "or the proposal is not one of the words above or no row is sent. An id the system does not hold answers 404 "
            "and nothing is saved."),
        draft_noun="case file", unchanged="The violation report itself is unchanged.")
