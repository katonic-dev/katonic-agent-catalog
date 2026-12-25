"""Assets, part 5: capital projects and the status rules CP-1 to CP-4, added to the assets app.

For a project the system measures each milestone against its baseline (the days done or forecast after it, or before it)
and the forecast at completion (spend to date, orders committed and the estimate to complete) against the approved
budget. Nothing here changes a plan, a budget or an order.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date

DRAFT_SETS = ("status_report_drafts",)
MARK = Literal["on track", "slipped", "over budget", "cannot be told"]
PROPOSAL = Literal["for the project sponsor, on track", "for the project sponsor, slippage or overspend to review",
                   "for the project sponsor, a record to settle first"]
STANDINGS = ("on track", "slipped", "over budget", "cannot be told")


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


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _usd(n: int) -> str:
    return f"USD {n:,}"


class StatusRow(ForgivingModel):
    item: str = Field(..., min_length=1, description="The milestone's id and name, or the forecast at completion.")
    what_the_records_show: str = Field(..., min_length=1, description="What the records show, in one line, as the system gave it.")
    rule: str = Field(..., min_length=1, description="The id of the status rule, CP-1 to CP-4.")
    source: str = Field("-", description="The project's id.")
    mark: MARK = Field(..., description="on track, slipped, over budget or cannot be told.")


class StatusReport(ForgivingModel):
    rows: list[StatusRow] = Field(..., min_length=1, description="One row for each milestone in order, then one row for the forecast at completion.")
    proposal: PROPOSAL = Field(..., description=(
        "for the project sponsor, on track: every milestone and the spend on track. for the project sponsor, slippage or "
        "overspend to review: a milestone slipped or the forecast over budget. for the project sponsor, a record to settle "
        "first: a milestone with no forecast, which comes first. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the project sponsor. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    proj_p = Path(..., description="The capital project's id, for example CPX-1199.")

    def project_or_404(project_id: str) -> dict:
        p = d().get("am_capital_projects", {}).get(project_id.strip().upper())
        if p is None:
            raise not_found("capital project", project_id, "The assets system holds no capital project with that id. Nothing "
                                                           "else was looked up and nothing was saved.")
        return p

    def received(p: dict) -> dict:
        return {**{k: v for k, v in p.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"status_reports": len(p.get("status_report_drafts", []))}}

    def title(rid):
        return d().get("am_capital_rules", {}).get(rid, {}).get("title", rid)

    def against(day: str, base: str) -> tuple[int, str]:
        n = (date.fromisoformat(day) - date.fromisoformat(base)).days
        if n == 0:
            return 0, "on the baseline"
        return n, f"{abs(n)} day{'' if abs(n) == 1 else 's'} {'after' if n > 0 else 'before'} the baseline"

    def whole(p: dict) -> dict:
        items = []
        for ms in p["milestones"]:
            head = f"{ms['milestone_id']}, {ms['name']}: baseline {long_date(ms['baseline'])}"
            if ms.get("done_on"):
                n, words = against(ms["done_on"], ms["baseline"])
                sentence, slip = f"{head}, done on {long_date(ms['done_on'])}, {words}.", n
            elif ms.get("forecast"):
                n, words = against(ms["forecast"], ms["baseline"])
                sentence, slip = f"{head}, forecast {long_date(ms['forecast'])}, {words}.", n
            else:
                sentence, slip = f"{head}, not done and with no forecast date, so whether it slips cannot be told.", None
            rid = "CP-3" if slip is None else ("CP-2" if slip > 0 else "CP-1")
            standing = {"CP-1": "on track", "CP-2": "slipped", "CP-3": "cannot be told"}[rid]
            items.append({"item": f"{ms['milestone_id']}, {ms['name']}", "milestone_id": ms["milestone_id"], "rule": rid,
                          "rule_title": title(rid), "standing": standing, "days_after_baseline": slip, "sentence": sentence,
                          "source": p["id"]})
        fac = p["spent_to_date_usd"] + p["committed_usd"] + p["estimate_to_complete_usd"]
        diff = fac - p["budget_usd"]
        spend = (f"Approved budget {_usd(p['budget_usd'])}; spent {_usd(p['spent_to_date_usd'])}, committed {_usd(p['committed_usd'])}, "
                 f"estimate to complete {_usd(p['estimate_to_complete_usd'])}; forecast at completion {_usd(fac)}, ")
        if diff > 0:
            spend += f"{_usd(diff)} over the budget, {diff * 100 / p['budget_usd']:.1f}% of it."
        elif diff < 0:
            spend += f"{_usd(-diff)} under the budget."
        else:
            spend += "exactly the budget."
        items.append({"item": "forecast at completion", "milestone_id": None, "rule": "CP-4", "rule_title": title("CP-4"),
                      "standing": "over budget" if diff > 0 else "on track", "days_after_baseline": None, "sentence": spend,
                      "source": p["id"], "forecast_at_completion_usd": fac, "over_budget_usd": max(diff, 0)})
        by: dict = {}
        for x in items:
            by.setdefault(x["standing"], []).append(x["item"].split(",")[0])
        slipped = [x for x in items if x["standing"] == "slipped"]
        unknown = [x for x in items if x["standing"] == "cannot be told"]
        return {**received(p), "added_by_the_utility": {
            "as_at_written_out": long_date(p["as_at"]),
            "item_measures": items,
            "standings_sentence": " ".join(f"{s[0].upper() + s[1:]}: {_join(by.get(s, []))}." for s in STANDINGS),
            "slippage_sentence": ("Slipped: " + "; ".join(f"{x['milestone_id']} by {x['days_after_baseline']} day"
                                                          f"{'' if x['days_after_baseline'] == 1 else 's'}" for x in slipped) + "."
                                  if slipped else "No milestone has slipped against its baseline."),
            "spend_sentence": spend,
            "milestones_not_told": [x["milestone_id"] for x in unknown],
            "records_to_settle_sentence": (f"{_join([x['milestone_id'] for x in unknown])} of {p['id']} "
                                           f"{'has' if len(unknown) == 1 else 'have'} no forecast date." if unknown else
                                           f"Every milestone of {p['id']} is done or has a forecast date."),
        }}

    @reg(app, "get", "/capital-projects", "list_capital_projects", "List the capital projects",
         "List the capital projects in delivery, as reported: id, title, region, project manager, sponsor, status, the date "
         "reported, the approved budget, the spend to date, the orders committed and the estimate to complete in USD, and the "
         "milestones with their baseline, done and forecast dates. The list holds nothing worked out and no saved report: "
         "drafts_on_file only counts them.")
    def list_capital_projects():
        items = [received(p) for p in d().get("am_capital_projects", {}).values()]
        return listing(items, sentence=f"Capital projects listed: {len(items)}.")

    @reg(app, "get", "/capital-projects/{project_id}", "get_capital_project", "Get one capital project with its milestones and spend measured",
         "Read one capital project, whole, in one call. First the project as reported: title, region, project manager, sponsor, "
         "status, the date reported, the approved budget, the spend to date, the orders committed and the estimate to "
         "complete in USD, and each milestone with its baseline date and the date it was done or its forecast date. Then, "
         "under added_by_the_utility: the date reported written out; item_measures, one for each milestone in order and then "
         "one for the forecast at completion, each with its rule (CP-1 to CP-4) and title, a standing (on track, slipped, "
         "over budget, cannot be told), the days done or forecast after the baseline (negative before it), a sentence and a "
         "source; a sentence that lists the items by standing; a sentence on the slippage; a sentence on the spend; and a "
         "sentence on the milestones with no forecast. CP-1: done or forecast on or before the baseline, on track. CP-2: "
         "after it, slipped, by the system's days. CP-3: not done and no forecast, cannot be told. CP-4: the forecast at "
         "completion (spend, committed and estimate to complete) against the approved budget, over budget by the amount and "
         "its share. The read changes no plan, budget or order. Saved reports are not part of this read: drafts_on_file only "
         "counts them. An id the system does not hold answers 404 with the id written out.")
    def get_capital_project(project_id: str = proj_p):
        return whole(project_or_404(project_id))

    @reg(app, "get", "/capital-projects/{project_id}/status-reports", "list_project_status_reports",
         "List the status reports saved on a capital project",
         "Read every status report saved on one capital project, oldest first, each with its version number, who wrote it and "
         "when, its rows (item, what the records show, rule, source, mark), its proposal and its summary. A saved report is a "
         "draft for the project sponsor, not an issued report. With none saved the list is empty and a sentence says so. An "
         "id the system does not hold answers 404 with the id written out.")
    def list_project_status_reports(project_id: str = proj_p):
        p = project_or_404(project_id)
        items = p.get("status_report_drafts", [])
        return listing(items, project_id=p["id"], sentence=(f"{len(items)} saved report{'' if len(items) == 1 else 's'} on {p['id']}."
                                                            if items else f"No status report is saved on {p['id']}."))

    @reg(app, "post", "/capital-projects/{project_id}/status-reports", "save_project_status_report",
         "Save a status report of a capital project for the project sponsor (draft)",
         "Save the status report of one capital project: one row for each milestone and one for the forecast at completion, "
         "each with what the records show, the rule, the source and a mark (on track, slipped, over budget, cannot be told), "
         "then the proposal (for the project sponsor, on track; slippage or overspend to review; a record to settle first) "
         "and an optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier "
         "versions kept. It changes no plan, budget or order and leaves the project as it was. Refused with 422, and nothing "
         "saved, when a mark or the proposal is not one of the words above, a rule is not CP-1 to CP-4, or no row is sent. An id "
         "the system does not hold answers 404 and nothing is saved.")
    def save_project_status_report(body: StatusReport, project_id: str = proj_p):
        p = project_or_404(project_id)
        rows = [r.model_dump() for r in body.rows]
        for r in rows:
            r["rule"] = r["rule"].strip().upper()
        bad = list(dict.fromkeys(r["rule"] for r in rows if r["rule"] not in d().get("am_capital_rules", {})))
        if bad:
            raise HTTPException(422, f"The report names {_join(bad)}, which is not a status rule. Use CP-1 to CP-4. Nothing was saved.")
        v = st.add_draft(p, "status_report_drafts", {"project_id": p["id"], "rows": rows, "proposal": body.proposal,
                                                     "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "project_id": p["id"], "draft": v,
                "message": f"Status report version {v['version']} is saved on {p['id']} as a draft. Nothing was issued."}
