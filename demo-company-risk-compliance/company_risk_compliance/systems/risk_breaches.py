"""Risk, the breach part: the breach review rules RX-KB-1 to RX-KB-5 and the indicator breach reviews. One read gives the
whole review: one line for each indicator of the unit, with its reading against the threshold, its trend, the
incidents and open issues linked to its risk, and, for a breach, the risk owner who states the cause and the action.
Nothing here states a cause, sets an action or changes a threshold.
"""

from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from ..seed_risk_breaches import WINDOW_DAYS
from .shared import draft_operations, measure, received_only, worked

MARKS = ("over threshold", "at threshold", "within")
PROPOSALS = ("for the risk owners, state the cause and the action for each indicator over its threshold",
             "for the risk owner, an indicator is at its threshold: read the next reading before it is called a breach",
             "for the risk manager, every indicator is within its threshold: nothing to raise")
DRAFTS = {"review_drafts": "indicator_breach_reviews"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def review_or_404(ident: str) -> dict:
        r = d().get("rk_breach_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("indicator breach review", ident.strip().upper(),
                            "The risk system holds no indicator breach review with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def indicators_of(unit: str) -> list:
        risks = d()["rk_risks"]
        return [k for k in sorted(d()["rk_indicators"].values(), key=lambda k: int(k["id"].split("-")[1]))
                if risks[k["risk_id"]]["unit_id"] == unit]

    def one(k: dict, day: str) -> dict:
        risk = d()["rk_risks"][k["risk_id"]]
        owner = named(d(), risk["owner_id"])
        readings = [x for x in sorted(k["readings"], key=lambda x: x["on"]) if x["on"] <= day]
        head = f"{k['title']}, of {risk['id']} {risk['title']}, owned by {owner}."
        now = next((x for x in readings if x["on"] == day), None)
        value = now["value"] if now else None
        if value is None or value < k["threshold"]:
            standing = "within"
            said = (f"The reading of {long_date(day)} is {value} against a threshold of {k['threshold']}: within it."
                    if value is not None else f"The indicator has no reading on {long_date(day)}.")
            return measure(k["id"], k["title"], standing, f"{head} {said}", k["id"])
        last = readings[-3:]
        before = last[-2]["value"] if len(last) > 1 else None
        way = ("the same as the month before" if before == value else "up on the month before" if before is not None
               and value > before else "down on the month before" if before is not None else "with no reading before")
        trend = f"The last three readings are {', '.join(str(x['value']) for x in last)}, {way} (RX-KB-2)."
        if value == k["threshold"]:
            return measure(k["id"], k["title"], "at threshold",
                           f"{head} The reading of {long_date(day)} is {value}, at the threshold of {k['threshold']}, so "
                           f"it is not over it (RX-KB-1). {trend}", k["id"])
        start = date.fromordinal(date.fromisoformat(day).toordinal() - WINDOW_DAYS).isoformat()
        incidents = [i for i in sorted(d()["rk_incidents"].values(), key=lambda i: i["logged_on"])
                     if i["risk_id"] == risk["id"] and start <= i["logged_on"] <= day]
        issues = [i for i in sorted(d().get("ct_issues", {}).values(), key=lambda i: i["opened_on"])
                  if i["control_id"] in risk["control_ids"] and i["status"] == "open"]
        inc = ("Linked incidents: " + "; ".join(f"{i['id']}, {i['title']}, logged on {long_date(i['logged_on'])}"
                                                for i in incidents) if incidents else
               f"No incident is logged against {risk['id']} in the {WINDOW_DAYS} days to the reading")
        iss = ("Linked open issues: " + "; ".join(f"{i['id']}, {i['title']}, against {i['control_id']}" for i in issues)
               if issues else f"No issue is open against a control of {risk['id']}")
        return measure(k["id"], k["title"], "over threshold",
                       f"{head} The reading of {long_date(day)} is {value} against a threshold of {k['threshold']}: over "
                       f"it (RX-KB-1). {trend} {inc} (RX-KB-3). {iss} (RX-KB-4). For {owner}: state the cause and the "
                       "action (RX-KB-5).", k["id"], incidents=[i["id"] for i in incidents],
                       issues=[i["id"] for i in issues])

    def whole(r: dict) -> dict:
        unit = d()["rk_units"][r["unit_id"]]
        measures = [one(k, r["reading_on"]) for k in indicators_of(r["unit_id"])]
        count = {m: sum(1 for x in measures if x["standing"] == m) for m in MARKS}
        facts = [("unit", f"{unit['id']} {unit['name']}"), ("reading of", long_date(r["reading_on"])),
                 ("indicators", str(len(measures))),
                 ("over threshold", str(count["over threshold"]) if count["over threshold"] else "none"),
                 ("at threshold", str(count["at threshold"]) if count["at threshold"] else "none"),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system states no cause and sets no action: the risk owners decide.")}

    @reg(app, "get", "/breach-reviews/rules", "get_breach_rules", "Get the indicator breach review rules",
         "Read the indicator breach review rules RX-KB-1 to RX-KB-5, each with its id, title and words: what a breach "
         "is, the trend, the linked incidents and open issues, and who states the cause. It judges no indicator.")
    def get_breach_rules():
        return listing(list(d().get("rk_breach_rules", {}).values()),
                       sentence="The indicator breach review rules are RX-KB-1 to RX-KB-5.")

    rid_p = Path(..., description="The indicator breach review's id, for example RXKB-5101.")

    @reg(app, "get", "/breach-reviews/{breach_review_id}/review", "get_breach_review",
         "Get one indicator breach review with every indicator measured",
         "Read one indicator breach review whole, in one call, with every indicator of the unit measured. First the "
         "review as opened: the unit and the month-end reading it reviews. Then, under added_by_the_company: the day of "
         "the review; the facts the reply opens with (unit, reading of, indicators, over threshold, at threshold, "
         "status); and measures, one for each indicator of the unit, each with a standing in the words of the marks "
         f"(over threshold, at threshold, within), a sentence and a source. For a breach the sentence gives the trend, "
         f"the incidents logged against the risk in the {WINDOW_DAYS} days to the reading, the open issues against its "
         "controls, and the risk owner who states the cause and the action. A reading at the threshold is not over it. "
         "The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_breach_review(breach_review_id: str = rid_p):
        return whole(review_or_404(breach_review_id))

    draft_operations(app, st, path="/breach-reviews/{breach_review_id}/drafts", id_name="breach_review_id",
                     id_example="RXKB-5101", record_or_404=review_or_404, field="review_drafts",
                     label="indicator_breach_reviews", what="indicator breach review",
                     list_op="list_indicator_breach_reviews", save_op="save_indicator_breach_review",
                     for_whom="risk manager", marks=MARKS, proposals=PROPOSALS,
                     item_words="an indicator of the unit", model_name="IndicatorBreachReview",
                     unchanged="The indicators, the incident log and the issue tracker are unchanged; no cause is "
                               "stated and no threshold is changed.")
