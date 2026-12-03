"""Parking: penalty charge notices, the appeals against them, the grounds GR-1 to GR-6 an appeal may rest on and the time
rule AP-1, and the records the grounds are checked against.

For an appeal the system measures every ground against the records, whatever the statement says: the restriction and its
hours at the time of the notice, a permit for the vehicle, the last survey of the signs and lines, a police report of the
vehicle as stolen, the keeper of the vehicle and the amount due for the contravention. It also measures whether the appeal
came in time. It does not read the appellant's statement. Nothing here cancels or upholds a notice.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import days_between, long_date, long_time, usd
from ..seed_parking import APPEAL_DAYS, CONTRAVENTIONS, RESTRICTIONS
from .licensing_shared import clean_proposal, received_only, words
from .review_shared import measure

KEY = "parking"
TITLE = "Parking"
LINE = ("Penalty charge notices, the appeals against them, the grounds GR-1 to GR-6 and the time rule AP-1, with the "
        "restrictions, permits, sign surveys, police reports and keepers the grounds are checked against.")

DRAFTS = {"recommendation_drafts": "appeal_recommendations"}
MARK = Literal["recorded", "met", "not met", "supported", "not supported", "cannot tell", "to weigh", "none raised"]
PROPOSAL = Literal["for the appeals officer, the appeal is out of time", "for the appeals officer, cancel the notice: a ground is supported",
                   "for the appeals officer, the records cannot settle a ground",
                   "for the appeals officer, no allowed ground is raised",
                   "for the appeals officer, uphold the notice: no ground raised is supported"]


class RecommendationRow(ForgivingModel):
    item: str = Field(..., min_length=1, description="What the row is about: the notice, the time rule, a ground by its id "
                                                     "and title, or mitigation.")
    what_the_records_show: str = Field(..., min_length=1, description="What the appeal says and what the records show, in one line.")
    source: str = Field("-", description="The record the fact comes from, by id. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "recorded for the notice; met or not met for the time rule; supported, not supported or cannot tell for a ground "
        "the appeal raises, as the records show it; to weigh for mitigation that is no ground; none raised when the appeal "
        "raises no allowed ground."))


class AppealRecommendation(ForgivingModel):
    rows: list[RecommendationRow] = Field(..., min_length=1, description="The rows of the table, in order.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the appeals officer, the appeal is out of time; for the appeals officer, cancel the "
        "notice: a ground is supported; for the appeals officer, the records cannot settle a ground; for the appeals "
        "officer, no allowed ground is raised; for the appeals officer, uphold the notice: no ground raised is supported. "
        "Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the appeals officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The parking system of the simulated authority. It holds penalty charge notices (PCN-) with the vehicle, the street, "
        "the contravention, the time and the amount charged; the appeals against them (PAP-) with the appellant's statement "
        "as written; the grounds GR-1 to GR-6 an appeal may rest on and the time rule AP-1; and the records the grounds are "
        "checked against: the restriction and hours of each street, resident permits (PMT-), the surveys of signs and lines, "
        "police reports of stolen vehicles and the keepers of vehicles. One read measures every ground and the time rule for "
        "an appeal; it does not read the statement. The save is a draft recommendation for the appeals officer: nothing "
        "here cancels or upholds a notice."))
    st = ctx.store

    def d() -> dict:
        return st.data

    appeal_p = Path(..., description="The appeal's id, for example PAP-4201.")

    def appeal_or_404(appeal_id: str) -> dict:
        r = d().get("pk_appeals", {}).get(appeal_id.strip().upper())
        if r is None:
            raise not_found("parking appeal", appeal_id, "The parking system holds no parking appeal with that id. Nothing "
                                                         "else was looked up and nothing was saved.")
        return r

    def m(rule, standing, sentence, source, **facts):
        return measure(d().get("pk_grounds", {}), rule, standing, sentence, source, **facts)

    def gr1(n):
        what = RESTRICTIONS.get(n["street"])
        if not what:
            return m("GR-1", "cannot tell", f"The parking system holds no restriction for {n['street']}.", n["id"])
        kind, (start, end), _, _ = what
        clock = n["issued_at"][11:16]
        inside = start <= clock < end
        said = (f"The restriction on {n['street']}, {kind}, applies from {start} to {end}; the notice was issued at {clock}, "
                f"{'inside' if inside else 'outside'} those hours.")
        return m("GR-1", "not supported" if inside else "supported", said, n["id"])

    def gr2(n):
        _, _, zone, _ = RESTRICTIONS.get(n["street"], (None, None, None, None))
        day = n["issued_at"][:10]
        mine = [p for p in d().get("pk_permits", {}).values() if p["vehicle"] == n["vehicle"]]
        if not zone:
            return m("GR-2", "not supported", f"No permit applies on {n['street']}, and the parking system holds no permit or "
                                              f"ticket for {n['vehicle']} that covers the time of the notice.", n["id"])
        good = [p for p in mine if p["zone"] == zone and p["valid_from"] <= day <= p["valid_to"]]
        if good:
            p = good[0]
            return m("GR-2", "supported", f"Resident permit {p['id']} for {p['vehicle']}, zone {p['zone']}, valid from "
                                          f"{long_date(p['valid_from'])} to {long_date(p['valid_to'])}, covers the time of "
                                          "the notice.", p["id"])
        return m("GR-2", "not supported", f"The parking system holds no permit for {n['vehicle']} in zone {zone} that covers "
                                          "the time of the notice.", n["id"])

    def gr3(n):
        found = [s for s in d().get("pk_surveys", []) if s["street"] == n["street"] and s["surveyed_on"] <= n["issued_at"][:10]]
        if not found:
            return m("GR-3", "cannot tell", f"No survey of the signs and lines of {n['street']} before the notice is held, so "
                                            "whether they could be read cannot be told.", n["id"])
        s = max(found, key=lambda x: x["surveyed_on"])
        said = f"The signs and lines of {n['street']} were surveyed on {long_date(s['surveyed_on'])}: {s['finding']}."
        return m("GR-3", "not supported" if s["clear"] else "supported", said, n["id"])

    def gr4(n):
        found = [t for t in d().get("pk_theft_reports", []) if t["vehicle"] == n["vehicle"]]
        if found:
            t = found[0]
            return m("GR-4", "supported", f"Police report {t['reference']} gives {n['vehicle']} as stolen on "
                                          f"{long_date(t['reported_on'])}.", n["id"])
        return m("GR-4", "cannot tell", f"The parking system holds no police report of {n['vehicle']} as stolen, so whether "
                                        "it had been stolen cannot be told from the records.", n["id"])

    def gr5(n):
        k = next((k for k in d().get("pk_keepers", []) if k["vehicle"] == n["vehicle"]), None)
        if not k:
            return m("GR-5", "cannot tell", f"The parking system holds no keeper of {n['vehicle']}.", n["id"])
        if k["keeper_since"] <= n["issued_at"][:10]:
            return m("GR-5", "not supported", f"The keeper record gives the same keeper of {n['vehicle']} since "
                                              f"{long_date(k['keeper_since'])}, before the notice.", n["id"])
        return m("GR-5", "supported", f"The keeper record gives a new keeper of {n['vehicle']} from "
                                      f"{long_date(k['keeper_since'])}, after the notice.", n["id"])

    def gr6(n):
        due = CONTRAVENTIONS[n["contravention_code"]][1]
        said = f"{usd(n['amount_charged_usd'])} charged; the amount due for {n['contravention_code']} is {usd(due)}."
        return m("GR-6", "supported" if n["amount_charged_usd"] > due else "not supported", said, n["id"])

    def ap1(a, n):
        day = n["issued_at"][:10]
        k = days_between(day, a["received_on"])
        base = (f"Received {long_date(a['received_on'])}, {k} days after the notice of {long_date(day)}")
        if k <= APPEAL_DAYS:
            exact = ", on the 28th day, which is in time" if k == APPEAL_DAYS else ""
            return m("AP-1", "met", f"{base}{exact}; within 28 days.", a["id"], days=k)
        return m("AP-1", "not met", f"{base}; the 28 days are over.", a["id"], days=k)

    def review(a: dict) -> dict:
        n = d()["pk_notices"][a["notice_id"]]
        grounds = [gr1(n), gr2(n), gr3(n), gr4(n), gr5(n), gr6(n)]
        return {**received_only(a, DRAFTS), "added_by_the_authority": {
            "day_of_the_review": long_date(st.settings.municipality_today.isoformat()),
            "received_written_out": long_date(a["received_on"]),
            "notice": {**n, "issued_written_out": long_time(n["issued_at"])},
            "notice_sentence": (f"{n['id']}, issued {long_time(n['issued_at'])} on {n['street']} to {n['vehicle']}: "
                                f"{n['contravention']}. {usd(n['amount_charged_usd'])} charged."),
            "time_rule": ap1(a, n),
            "ground_measures": grounds,
            "grounds_allowed": [{"id": g["rule"], "title": g["title"],
                                 "ground": d()["pk_grounds"][g["rule"]]["ground"]} for g in grounds],
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/appeal-grounds", "get_appeal_grounds", "Get the grounds of appeal GR-1 to GR-6 and the time rule",
         "Read the grounds an appeal against a penalty charge notice may rest on, GR-1 to GR-6, each with its id, title and "
         "words, and the time rule AP-1: an appeal is received within 28 days of the date of the notice, and one received on "
         "the 28th day is in time. A reason that is none of the grounds, such as an emergency, is mitigation for the appeals "
         "officer to weigh. It judges no appeal.")
    def get_appeal_grounds():
        return listing(list(d().get("pk_grounds", {}).values()), sentence="The grounds are GR-1 to GR-6; the time rule is AP-1.")

    @reg(app, "get", "/notices", "list_penalty_notices", "List penalty charge notices",
         "List the penalty charge notices: id, vehicle, street, contravention, the time issued, the amount charged and the "
         "status. One filter, optional: words, which match any word over the id, the vehicle, the street and the "
         "contravention. A list that finds nothing answers 200 with an empty list and a sentence.")
    def list_penalty_notices(q: str | None = Query(None, description="Words to look for. Any word matches.")):
        want = set(words(q or ""))
        items = [n for n in d().get("pk_notices", {}).values()
                 if not want or want & set(words(" ".join([n["id"], n["vehicle"], n["street"], n["contravention"]])))]
        return listing(items, sentence=f"Found {len(items)}." if items else "The parking system holds no notice that matches.")

    @reg(app, "get", "/notices/{notice_id}", "get_penalty_notice", "Get one penalty charge notice",
         "Read one penalty charge notice: id, vehicle, street, contravention code and words, the time issued, the amount "
         "charged, the officer's note, the count of photos and the status. An id the system does not hold answers 404 with "
         "the id written out.")
    def get_penalty_notice(notice_id: str = Path(..., description="The notice's id, for example PCN-4251.")):
        n = d().get("pk_notices", {}).get(notice_id.strip().upper())
        if n is None:
            raise not_found("penalty charge notice", notice_id, "The parking system holds no notice with that id.")
        return {**n, "issued_written_out": long_time(n["issued_at"])}

    @reg(app, "get", "/appeals", "list_parking_appeals", "List parking appeals",
         "List the appeals against penalty charge notices as received: id, the notice, the appellant, the date received, the "
         "channel, the statement as written and the status. A list that finds nothing answers 200 with an empty list. Saved "
         "recommendations are not listed: drafts_on_file only counts them.")
    def list_parking_appeals():
        items = [received_only(a, DRAFTS) for a in d().get("pk_appeals", {}).values()]
        return listing(items, sentence=f"Found {len(items)}.")

    @reg(app, "get", "/appeals/{appeal_id}", "get_parking_appeal", "Get one parking appeal as received",
         "Read one appeal as the appellant sent it: id, the notice, the appellant, the date received, the channel, the "
         "statement as written and the status. Nothing is worked out here: the review measures each ground. An id the system "
         "does not hold answers 404 with the id written out.")
    def get_parking_appeal(appeal_id: str = appeal_p):
        return received_only(appeal_or_404(appeal_id), DRAFTS)

    @reg(app, "get", "/appeals/{appeal_id}/review", "get_appeal_review",
         "Get one appeal with every ground measured against the records",
         "Read one appeal whole, in one call. First the appeal as received, with the appellant's statement as written. Then, "
         "under added_by_the_authority: the notice with its time written out and a sentence that gives it; the date "
         "received written out; time_rule, the measure of AP-1 (met or not met, with the days after the notice); "
         "ground_measures, one for each ground GR-1 to GR-6 with a standing (supported, not supported, cannot tell) and a "
         "sentence of what the records show; and the grounds allowed with their words. Every ground is measured whether or "
         "not the statement raises it: the system does not read the statement. It cancels nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_appeal_review(appeal_id: str = appeal_p):
        return review(appeal_or_404(appeal_id))

    @reg(app, "get", "/appeals/{appeal_id}/recommendations", "list_appeal_recommendations",
         "List the recommendations saved on an appeal",
         "Read every draft recommendation saved on one appeal, oldest first, each with its version number, who wrote it and "
         "when, its rows (item, what the records show, source, mark), its proposal and its summary. A saved recommendation is "
         "a draft for the appeals officer, not a decision. With none saved the list is empty and a sentence says so. An id "
         "the system does not hold answers 404 with the id written out.")
    def list_appeal_recommendations(appeal_id: str = appeal_p):
        a = appeal_or_404(appeal_id)
        items = a.get("recommendation_drafts", [])
        return listing(items, appeal_id=a["id"], sentence=(
            f"{len(items)} saved recommendation{'' if len(items) == 1 else 's'} on {a['id']}." if items else
            f"No recommendation is saved on {a['id']}."))

    @reg(app, "post", "/appeals/{appeal_id}/recommendations", "save_appeal_recommendation",
         "Save a recommendation on an appeal for the appeals officer (draft)",
         "Save the draft recommendation on one appeal: its rows (the notice, the time rule, each ground the appeal raises with "
         "what the records show, any mitigation), each with a mark (recorded, met, not met, supported, not supported, cannot "
         "tell, to weigh, none raised), the proposal (for the appeals officer, the appeal is out of time; cancel the notice: "
         "a ground is supported; the records cannot settle a ground; no allowed ground is raised; uphold the notice: no "
         "ground raised is supported) and an optional summary. This is a draft: stored with who wrote it, a time and a "
         "version number, earlier versions kept. It cancels nothing and leaves the notice and the appeal as they were. "
         "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. "
         "An id the system does not hold answers 404 and nothing is saved.")
    def save_appeal_recommendation(body: AppealRecommendation, appeal_id: str = appeal_p):
        a = appeal_or_404(appeal_id)
        v = st.add_draft(a, "recommendation_drafts", {"appeal_id": a["id"], "rows": [r.model_dump() for r in body.rows],
                                                       "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "appeal_id": a["id"], "draft": v,
                "message": (f"Recommendation version {v['version']} is saved on {a['id']} as a draft. The notice and the "
                            "appeal are unchanged and nothing was cancelled.")}

    return app
