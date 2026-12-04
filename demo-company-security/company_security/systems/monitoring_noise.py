"""Security monitoring, the noise part: the noise rules SE-NR-1 to SE-NR-4 and the monthly detection reviews. One read
measures every detection rule a review covers by the share of its closed alerts that were false positives. Nothing
here tunes, switches off or deploys a rule, or closes an alert.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, month_name, percent
from ..seed_monitoring_noise import MIN_CLOSED, NOISY_SHARE, REVIEW_SHARE
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("noisy", "for review", "working", "too few alerts")
PROPOSALS = ("for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for "
             "review",
             "for the detection engineer, look at each rule marked for review",
             "for the detection engineer, no rule needs tuning for the month")
DRAFTS = {"noise_drafts": "noise_reports"}
ORDER = {m: n for n, m in enumerate(MARKS)}


def figure(x: float) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def review_or_404(ident: str) -> dict:
        r = d().get("mo_detection_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("detection review", ident.strip().upper(),
                            "Security monitoring holds no detection review with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def measured(review: dict, t: dict) -> dict:
        rule = d()["mo_detections"][t["rule_id"]]
        fp, tp, still = t["false_positives"], t["true_positives"], t["still_open"]
        closed = fp + tp
        share = percent(fp, closed) if closed else 0.0
        month = month_name(review["period"])
        head = (f"{rule['id']} {rule['name']}: {closed} alerts closed in {month}, {fp} of them false positives "
                f"({figure(share)} per cent)")
        after = f" {still} more still open, not counted." if still else ""
        if t.get("tuning_suggested"):
            tune = (f" Most common false positive: {t['most_common_false_positive']}. Proposed tuning: "
                    f"{t['tuning_suggested']}.")
        else:
            tune = ""

        def m(standing, sentence):
            return measure(rule["id"], rule["name"], standing, sentence, f"{review['id']}; {rule['id']}",
                           closed=closed, false_positives=fp, false_positive_share=share,
                           owner=named(d(), rule["owner_id"]))

        if closed < MIN_CLOSED:
            extra = (f" Though {figure(share)} per cent are false positives, the rule is not judged."
                     if share >= NOISY_SHARE else "")
            return m("too few alerts", f"{head}. {closed} is below the 20 closed alerts a rule needs to be judged."
                                       f"{extra}{after}")
        enough = " Exactly 20 closed alerts is enough to judge." if closed == MIN_CLOSED else ""
        if share >= NOISY_SHARE:
            limit = ("exactly the 80 per cent at which a rule counts as noisy" if share == NOISY_SHARE
                     else "80 per cent or more")
            return m("noisy", f"{head}, {limit}.{enough} Owner: {named(d(), rule['owner_id'])}.{tune}{after}")
        if share >= REVIEW_SHARE:
            limit = ("exactly the 50 per cent at which a rule is for review" if share == REVIEW_SHARE
                     else "50 per cent or more and below the 80 per cent at which a rule counts as noisy")
            return m("for review", f"{head}, {limit}.{enough} Owner: {named(d(), rule['owner_id'])}.{tune}{after}")
        return m("working", f"{head}, below 50 per cent.{enough}{after}")

    def whole(r: dict) -> dict:
        measures = sorted((measured(r, t) for t in r["tallies"]),
                          key=lambda x: (ORDER[x["standing"]], -x["facts"]["false_positive_share"], x["item"]))
        closed = sum(t["false_positives"] + t["true_positives"] for t in r["tallies"])
        fps = sum(t["false_positives"] for t in r["tallies"])
        still = sum(t["still_open"] for t in r["tallies"])
        facts = [("scope", r["scope"]), ("month", month_name(r["period"])), ("rules covered", str(len(r["tallies"]))),
                 ("alerts closed", str(closed)),
                 ("false positives", f"{fps} ({figure(percent(fps, closed) or 0.0)} per cent)"),
                 ("alerts still open, not counted", str(still) if still else "none"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system tunes no rule and switches none off: the detection engineer decides.")}

    @reg(app, "get", "/detection-reviews/rules", "get_noise_rules", "Get the noise rules of the detection review",
         "Read the noise rules SE-NR-1 to SE-NR-4 of the logging and monitoring standard, each with its id, title and "
         "words, with the closed alerts a rule needs to be judged and the false-positive shares at which a rule is "
         "noisy or for review. It measures no rule.")
    def get_noise_rules():
        return listing(list(d().get("mo_noise_rules", {}).values()), min_closed=MIN_CLOSED, noisy_share=NOISY_SHARE,
                       review_share=REVIEW_SHARE,
                       sentence="The noise rules are SE-NR-1 to SE-NR-4. A rule needs 20 closed alerts; 80 per cent "
                                "false positives is noisy and 50 per cent is for review.")

    rid_p = Path(..., description="The detection review's id, for example SEDV-6101.")

    @reg(app, "get", "/detection-reviews/{review_id}/noise", "get_detection_review_noise",
         "Get one detection review with every rule measured",
         "Read one detection review whole, in one call, with each detection rule it covers measured against the noise "
         "rules. First the review as held: its scope, its month and, for each rule, the alerts closed as false "
         "positives, closed as true positives and still open. Then, under added_by_the_company: the day of the review; "
         "the facts the reply opens with (scope, month, rules covered, alerts closed, false positives, alerts still "
         "open, status); and measures, one for each rule, noisiest first, each with the rule's name, a standing in the "
         "words of the marks (noisy, for review, working, too few alerts), a sentence with the closed alerts, the "
         "false positives and their share, a source and the facts. Exactly 20 closed alerts is enough, and exactly 80 "
         "and 50 per cent count. The read changes nothing. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_detection_review_noise(review_id: str = rid_p):
        return whole(review_or_404(review_id))

    draft_operations(app, st, path="/detection-reviews/{review_id}/noise-reports", id_name="review_id",
                     id_example="SEDV-6101", record_or_404=review_or_404, field="noise_drafts",
                     label="noise_reports", what="noise report", list_op="list_noise_reports",
                     save_op="save_noise_report", for_whom="detection engineer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a detection rule", model_name="NoiseReport",
                     unchanged="The detection review and its rules are unchanged; no rule is tuned, switched off or "
                               "deployed.")
