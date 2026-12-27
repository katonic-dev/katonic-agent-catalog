"""Model operations, the drift part: the drift rules DT-DF-1 to DT-DF-3 and the monitoring weeks. One read gives the whole
brief of a week: the drift of each input against the training baseline, the performance against its baseline, and the
retrain-or-hold note. Nothing here retrains or deploys a model.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("stable", "drifted", "held", "degraded", "not measured", "hold", "retrain to consider")
PROPOSALS = ("for the model owner, weigh retraining the model: the brief shows drift or a drop in performance",
             "for the model owner, hold, and read the performance when the outcomes of the week are on file",
             "for the model owner, hold: no drop in performance")
DRAFTS = {"drift_drafts": "drift_briefs"}
LIMIT = 0.2


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def week_or_404(ident: str) -> dict:
        w = d().get("mo_weeks", {}).get(ident.strip().upper())
        if w is None:
            raise not_found("monitoring week", ident.strip().upper(),
                            "The model operations system holds no monitoring week with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return w

    def fig(value) -> str:
        return f"{value:.2f}"

    def whole(w: dict) -> dict:
        m = d().get("mo_models", {}).get(w["model_id"], {})
        drifted = [i for i in w["inputs"] if i["index"] > LIMIT]
        exact = [i for i in w["inputs"] if i["index"] == LIMIT]
        listed = "; ".join(f"{i['feature']} {fig(i['index'])}" for i in w["inputs"])
        rows = []
        tail = (" The input " + join(f"{i['feature']}, at exactly {fig(LIMIT)}," for i in exact) + " has not drifted."
                if exact else "")
        if drifted:
            rows.append(measure("DT-DF-1", "Input drift", "drifted",
                                f"The population stability index of each input against the training baseline: {listed}. "
                                f"The {'input' if len(drifted) == 1 else 'inputs'} {join(i['feature'] for i in drifted)} "
                                f"{'is' if len(drifted) == 1 else 'are'} above "
                                f"{fig(LIMIT)} and {'has' if len(drifted) == 1 else 'have'} drifted.{tail}",
                                w["id"]))
        else:
            rows.append(measure("DT-DF-1", "Input drift", "stable",
                                f"The population stability index of each input against the training baseline: {listed}. "
                                f"No input is above {fig(LIMIT)}.{tail}", w["id"]))
        if w["value"] is None:
            perf = "not measured"
            rows.append(measure("DT-DF-2", "Performance", "not measured",
                                f"The outcomes of the week are not yet on file, so the {w['measure']} of the week is not "
                                f"measured; the training baseline is {fig(w['baseline'])}.", w["id"]))
        else:
            worse = (w["baseline"] - w["value"]) if w["better"] == "higher" else (w["value"] - w["baseline"])
            worse = round(worse, 4)
            perf = "degraded" if worse > w["tolerance"] else "held"
            how = "worse" if worse > 0 else "no worse"
            rows.append(measure("DT-DF-2", "Performance", perf,
                                f"The {w['measure']} of the week was {fig(w['value'])} over {w['rows_scored']:,} rows "
                                f"scored, against {fig(w['baseline'])} at training ({w['better']} is better): "
                                f"{fig(abs(worse))} {how}, "
                                + (f"more than the tolerance of {fig(w['tolerance'])}." if perf == "degraded" else
                                   f"within the tolerance of {fig(w['tolerance'])}."), w["id"]))
        if perf == "degraded" or (drifted and perf == "not measured"):
            why = ("performance is degraded" if perf == "degraded" else
                   "an input has drifted and performance is not measured")
            rows.append(measure("DT-DF-3", "Retrain or hold", "retrain to consider",
                                f"Retrain to consider, as {why}.", "DT-DF-1; DT-DF-2"))
        else:
            why = ("performance held, although an input has drifted" if drifted and perf == "held" else
                   "no input has drifted and performance is not yet measured" if perf == "not measured" else
                   "no input has drifted and performance held")
            rows.append(measure("DT-DF-3", "Retrain or hold", "hold", f"Hold, as {why}.", "DT-DF-1; DT-DF-2"))
        facts = [("model", f"{w['model_id']} {m.get('name', '')}, owned by {named(d(), m.get('owner_id'))}"),
                 ("week", f"{long_date(w['week_from'])} to {long_date(w['week_to'])}"),
                 ("trained on", f"data to {long_date(w['trained_on'])}"),
                 ("closed", long_time(w["closed_at"])), ("status", w["status"])]
        return {**received_only(w, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system retrains nothing and deploys nothing: the model owner decides.")}

    @reg(app, "get", "/monitoring-weeks/rules", "get_drift_rules", "Get the rules of a model drift brief",
         "Read the rules of a model drift brief, DT-DF-1 to DT-DF-3, each with its id, title and words: input drift, "
         "performance, and retrain or hold. It judges no week.")
    def get_drift_rules():
        return listing(list(d().get("mo_drift_rules", {}).values()),
                       sentence="The rules of a model drift brief are DT-DF-1 to DT-DF-3.")

    wid_p = Path(..., description="The monitoring week's id, for example DTO-101.")

    @reg(app, "get", "/monitoring-weeks/{monitoring_week_id}/review", "get_monitoring_week_review",
         "Get one monitoring week with its drift brief worked out",
         "Read one monitoring week whole, in one call, with its drift brief worked out. First the week as closed: the "
         "model, the dates, the measure of performance with its baseline, value and tolerance, the rows scored, and the "
         "population stability index of each input. Then, under added_by_the_company: the day of the review; the facts "
         "the reply opens with (model, week, trained on, closed, status); and measures, one for each rule DT-DF-1 to "
         "DT-DF-3 in order, each with a standing in the words of the marks (stable, drifted, held, degraded, not "
         "measured, hold, retrain to consider), a sentence and a source. An index of exactly 0.2 has not drifted. The "
         "read retrains nothing. An id the system does not hold answers 404 with the id written out.")
    def get_monitoring_week_review(monitoring_week_id: str = wid_p):
        return whole(week_or_404(monitoring_week_id))

    draft_operations(app, st, path="/monitoring-weeks/{monitoring_week_id}/drift-briefs", id_name="monitoring_week_id",
                     id_example="DTO-101", record_or_404=week_or_404, review_of=whole,
                     field="drift_drafts", label="drift_briefs",
                     what="model drift brief", list_op="list_drift_briefs", save_op="save_drift_brief",
                     for_whom="model owner", marks=MARKS, proposals=PROPOSALS, item_words="a rule of the brief",
                     model_name="DriftBrief",
                     unchanged="The model, its deployment and its monitoring are unchanged; nothing is retrained or "
                               "deployed.")
