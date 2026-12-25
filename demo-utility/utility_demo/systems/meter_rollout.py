"""Meter data, part 3: the smart meter rollout batches and the rollout rules SM-1 to SM-5, added to the meter app.

For a batch the system measures each failed installation: the cause the installer recorded, the one rollout rule that
cause falls under, whether a revisit is needed and what it needs. It groups the failed installations by cause, in the
order of the rules. Nothing here books a revisit, changes a meter or contacts a customer.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date

DRAFT_SETS = ("exception_review_drafts",)
MARK = Literal["revisit", "no revisit", "cannot be told"]
PROPOSAL = Literal["for the rollout manager, no revisit needed", "for the rollout manager, revisits to book",
                   "for the rollout manager, a record to settle first"]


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


class ExceptionRow(ForgivingModel):
    job_id: str = Field(..., min_length=1, description="The failed installation's id, for example SMJ-71999, or the batch's id where no installation failed.")
    what_the_records_show: str = Field(..., min_length=1, description="What the records show for the installation, in one line, as the system gave it.")
    rule: str = Field("-", description="The id of the rollout rule, SM-1 to SM-5, or a hyphen for the batch's own row.")
    source: str = Field("-", description="The batch's id and the installation's id.")
    mark: MARK = Field(..., description="revisit, no revisit or cannot be told.")


class ExceptionReview(ForgivingModel):
    rows: list[ExceptionRow] = Field(..., min_length=1, description="One row for each failed installation, grouped by cause, or one row for the batch where none failed.")
    proposal: PROPOSAL = Field(..., description=(
        "for the rollout manager, no revisit needed: no failed installation needs one. for the rollout manager, revisits to "
        "book: a failed installation needs a revisit. for the rollout manager, a record to settle first: an installation's "
        "cause is not recorded. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the rollout manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    batch_p = Path(..., description="The rollout batch's id, for example SMB-7199.")

    def batch_or_404(batch_id: str) -> dict:
        b = d().get("md_rollout_batches", {}).get(batch_id.strip().upper())
        if b is None:
            raise not_found("rollout batch", batch_id, "The meter data system holds no smart meter rollout batch with that id. "
                                                       "Nothing else was looked up and nothing was saved.")
        return b

    def received(b: dict) -> dict:
        return {**{k: v for k, v in b.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"exception_reviews": len(b.get("exception_review_drafts", []))}}

    def whole(b: dict) -> dict:
        rules = list(d().get("md_rollout_rules", {}).values())
        by_cause = {r["cause"]: r for r in rules}
        items = []
        for j in b["failed_installations"]:
            r = by_cause.get(j["cause"] or "cause not recorded") or by_cause["cause not recorded"]
            said = f" The installer noted: {j['installer_note']}" if j.get("installer_note") else ""
            cause = (f"recorded the cause as {j['cause']}" if j["cause"] else "recorded no cause")
            items.append({"job_id": j["job_id"], "rule": r["id"], "cause": r["cause"], "standing": r["gives"],
                          "revisit_needs": r["revisit_needs"],
                          "sentence": (f"{j['job_id']} at {j['premises']}, existing meter {j['existing_meter']}: the installer "
                                       f"{cause} on {long_date(j['attempted_on'])}.{said}"),
                          "rule_sentence": f"{r['id']}, {r['cause']}: {r['gives']}, {r['revisit_needs']}.",
                          "source": f"{b['id']}; {j['job_id']}"})
        order = {r["id"]: n for n, r in enumerate(rules)}
        items.sort(key=lambda m: (order[m["rule"]], m["job_id"]))
        groups = []
        for r in rules:
            jobs = [m["job_id"] for m in items if m["rule"] == r["id"]]
            if jobs:
                groups.append({"rule": r["id"], "cause": r["cause"], "jobs": jobs, "standing": r["gives"], "revisit_needs": r["revisit_needs"]})
        revisits = [g for g in groups if g["standing"] == "revisit"]
        unknown = [m["job_id"] for m in items if m["standing"] == "cannot be told"]
        failed = len(b["failed_installations"])
        return {**received(b), "added_by_the_utility": {
            "week_written_out": f"{long_date(b['week_from'])} to {long_date(b['week_to'])}",
            "counts_sentence": (f"{b['installed']} of {b['planned']} planned installations of {b['id']} were completed; "
                                f"{failed} failed." if failed else
                                f"All {b['planned']} planned installations of {b['id']} were completed; no installation failed."),
            "installation_measures": items,
            "groups": groups,
            "groups_sentence": (" ".join(f"{g['cause'][0].upper() + g['cause'][1:]} ({g['rule']}): {_join(g['jobs'])}." for g in groups)
                                if groups else "No failed installation to group."),
            "revisits_sentence": ("Revisits needed: " + "; ".join(f"{_join(g['jobs'])}, with {g['revisit_needs']}" for g in revisits) + "."
                                  if revisits else "No revisit is needed."),
            "causes_not_recorded": unknown,
            "records_to_settle_sentence": (f"The cause of {_join(unknown)} is not recorded, so whether a revisit is needed cannot be told."
                                           if unknown else f"Every failed installation of {b['id']} has its cause recorded."),
        }}

    @reg(app, "get", "/rollout-batches", "list_rollout_batches", "List the smart meter rollout batches",
         "List the weekly batches of the smart meter rollout, as closed: id, the area and region, the installer, the week, the "
         "installations planned and completed, and each failed installation with its premises, its existing meter, the day it "
         "was attempted, the cause the installer recorded and the installer's note. The list holds nothing worked out and no "
         "saved review: drafts_on_file only counts them.")
    def list_rollout_batches():
        items = [received(b) for b in d().get("md_rollout_batches", {}).values()]
        return listing(items, sentence=f"Rollout batches listed: {len(items)}.")

    @reg(app, "get", "/rollout-batches/{batch_id}", "get_rollout_batch", "Get one rollout batch with each failed installation measured",
         "Read one weekly batch of the smart meter rollout, whole, in one call. First the batch as closed: the area, the region, "
         "the installer, the week, the installations planned and completed, and each failed installation with its premises, "
         "its existing meter, the day attempted, the cause the installer recorded (empty where none was recorded) and the "
         "installer's note. Then, under added_by_the_utility: the week written out; a sentence on the installations completed "
         "and failed; installation_measures, one for each failed installation grouped by cause in the order of the rules "
         "SM-1 to SM-5, each with the rule, the cause, a standing (revisit, no revisit, cannot be told), what a revisit needs, "
         "a sentence on the installation, a sentence on the rule and a source; the groups by cause; a sentence that groups "
         "the installations by cause; a sentence that lists the revisits needed with what each needs; and a sentence on the "
         "installations whose cause is not recorded. SM-1 no access, SM-2 unsafe meter position and SM-3 no signal need a "
         "revisit; SM-4 customer refused needs none; SM-5, a cause not recorded, cannot be told. The read books nothing and "
         "changes no meter. Saved reviews are not part of this read: drafts_on_file only counts them. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_rollout_batch(batch_id: str = batch_p):
        return whole(batch_or_404(batch_id))

    @reg(app, "get", "/rollout-batches/{batch_id}/exception-reviews", "list_rollout_exception_reviews",
         "List the exception reviews saved on a rollout batch",
         "Read every exception review saved on one rollout batch, oldest first, each with its version number, who wrote it and "
         "when, its rows (installation, what the records show, rule, source, mark), its proposal and its summary. A saved "
         "review is a proposal for the rollout manager, not a booking. With none saved the list is empty and a sentence says "
         "so. An id the system does not hold answers 404 with the id written out.")
    def list_rollout_exception_reviews(batch_id: str = batch_p):
        b = batch_or_404(batch_id)
        items = b.get("exception_review_drafts", [])
        return listing(items, batch_id=b["id"], sentence=(f"{len(items)} saved review{'' if len(items) == 1 else 's'} on {b['id']}."
                                                          if items else f"No exception review is saved on {b['id']}."))

    @reg(app, "post", "/rollout-batches/{batch_id}/exception-reviews", "save_rollout_exception_review",
         "Save an exception review of a rollout batch for the rollout manager (draft)",
         "Save the exception review of one rollout batch: one row for each failed installation (or one row for the batch "
         "where none failed), each with what the records show, the rule, the source and a mark (revisit, no revisit, cannot "
         "be told), then the proposal (for the rollout manager, no revisit needed; revisits to book; a record to settle "
         "first) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, with "
         "earlier versions kept. It books no revisit, changes no meter and leaves the batch as it was. Refused with 422, and "
         "nothing saved, when a mark or the proposal is not one of the words above, no row is sent, a row names an "
         "installation that is not one of the batch's failed installations, or a rule is not SM-1 to SM-5 (a hyphen stands only "
         "on the batch's own row). An id the system does not hold answers 404 and nothing is saved.")
    def save_rollout_exception_review(body: ExceptionReview, batch_id: str = batch_p):
        b = batch_or_404(batch_id)
        rows = [r.model_dump() for r in body.rows]
        for r in rows:
            r["job_id"], r["rule"] = r["job_id"].strip().upper(), r["rule"].strip().upper()
        jobs = [j["job_id"] for j in b["failed_installations"]]
        stray = list(dict.fromkeys(r["job_id"] for r in rows if r["job_id"] not in (b["id"], *jobs)))
        if stray:
            raise HTTPException(422, f"{_join(stray)} {'is' if len(stray) == 1 else 'are'} not in {b['id']}, whose failed installations "
                                     f"are {_join(jobs)}. Nothing was saved.")
        bad = list(dict.fromkeys(r["rule"] or "no rule" for r in rows if r["rule"] not in d().get("md_rollout_rules", {})
                                 and not (r["rule"] == "-" and r["job_id"] == b["id"])))
        if bad:
            raise HTTPException(422, f"The review names {_join(bad)}, which is not a rollout rule. Use SM-1 to SM-5, or a hyphen on the "
                                     "batch's own row. Nothing was saved.")
        v = st.add_draft(b, "exception_review_drafts", {"batch_id": b["id"], "rows": rows, "proposal": body.proposal,
                                                        "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "batch_id": b["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {b['id']} as a draft. No revisit was booked."}
