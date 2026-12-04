"""Risk, the committee part: the committee paper rules RX-RC-1 to RX-RC-6 and the units' lines for the quarter's risk
committee paper.

Two reads serve Risk Committee Report Preparation. The question gives a unit's lines, by part of the report, and asks
for the line the report leads with in each part: the risk that moved, the indicator over its threshold, the incident
of the quarter, the control test with exceptions and the issue past due. The review takes the model's answer and
measures each pick: one of the lines of that part or not, its words in that line or not, and every figure of the line
against the records. It works out the cover paper's counts from the records. Nothing here approves a paper or rates a
risk.
"""

import re
from datetime import date

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_risk_committee import QUARTER_DAYS
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("cited", "check the words", "not a choice", "none this quarter", "missed", "does not hold", "counted")
PROPOSALS = ("for the chief risk officer, a pick is missing or not one of the unit's lines: write that part by hand",
             "for the chief risk officer, check the words a pick rests on, then the paper",
             "for the chief risk officer, a line does not hold against the records: have the unit correct it before the "
             "paper goes to the committee",
             "for the chief risk officer, the answer says none where the records hold one: add it to the paper",
             "for the chief risk officer, every line holds against the records: read the draft and approve the paper")
DRAFTS = {"paper_drafts": "committee_papers"}
ITEMS = {"risk": ("RX-RC-1", "Risk that moved", "risk", "a risk whose rating moved in the quarter"),
         "indicator": ("RX-RC-2", "Indicator over its threshold", "indicator", "a key risk indicator over its threshold"),
         "incident": ("RX-RC-3", "Incident of the quarter", "incident", "an incident of the quarter"),
         "control test": ("RX-RC-4", "Control test with exceptions", "test", "a control test that found exceptions"),
         "issue": ("RX-RC-5", "Issue past due", "issue", "an open issue past its due date")}
NUMBER = re.compile(r"\d+(?:\.\d+)?")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return st.settings.company_today

    def paper_or_404(ident: str) -> dict:
        r = d().get("rk_committee_papers", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("committee paper", ident.strip().upper(),
                            "The risk system holds no unit's lines for the committee paper with that id. Nothing else "
                            "was looked up and nothing was saved.")
        return r

    def of_kind(r: dict, kind: str) -> list:
        return [p for p in r["lines"] if p["kind"] == kind]

    def days_ago(iso: str) -> int:
        return (today() - date.fromisoformat(iso)).days

    def stated(p: dict) -> list:
        return NUMBER.findall(p["text"])

    def problem(p: dict):
        """A sentence that says why the line does not hold against the records, or None."""
        rec, k = p["records"], p["kind"]
        if k == "risk":
            if rec["rating_before"] == rec["rating_now"]:
                return f"the register holds {rec['rating_now']} before and now, so the rating did not move"
            if f"from {rec['rating_before']} to {rec['rating_now']}" not in p["text"]:
                return f"the register holds a move from {rec['rating_before']} to {rec['rating_now']}"
            return None
        if k == "indicator":
            want = {str(rec["reading"]), str(rec["threshold"])}
            if set(stated(p)) - want:
                return (f"the records hold a reading of {rec['reading']} against a threshold of {rec['threshold']}, and "
                        f"the line says {', '.join(stated(p))}")
            if rec["reading"] <= rec["threshold"]:
                return f"the reading of {rec['reading']} is not over the threshold of {rec['threshold']}"
            return None
        if k == "incident":
            if set(stated(p)) - {str(rec["hours_lost"])}:
                return f"the incident log holds {rec['hours_lost']} hours lost, and the line says {', '.join(stated(p))}"
            if days_ago(rec["occurred_on"]) > QUARTER_DAYS:
                return (f"the incident log holds it on {long_date(rec['occurred_on'])}, before the quarter of "
                        f"{QUARTER_DAYS} days")
            return None
        if k == "test":
            if set(stated(p)) - {str(rec["exceptions"]), str(rec["sample"])}:
                return (f"the results hold {rec['exceptions']} exceptions in {rec['sample']}, and the line says "
                        f"{', '.join(stated(p))}")
            if rec["exceptions"] == 0:
                return "the results hold no exceptions"
            return None
        past = days_ago(rec["due_on"])
        if set(stated(p)) - {str(abs(past))}:
            return f"the tracker gives {past} days past due, and the line says {', '.join(stated(p))}"
        if past <= 0:
            return f"the tracker gives a due date of {long_date(rec['due_on'])}, not yet past"
        return None

    def qualifies(p: dict) -> bool:
        """Whether, by the records alone, the line is one of its part: moved, over, in the quarter, with exceptions or
        past due."""
        rec, k = p["records"], p["kind"]
        return {"risk": lambda: rec["rating_before"] != rec["rating_now"],
                "indicator": lambda: rec["reading"] > rec["threshold"],
                "incident": lambda: days_ago(rec["occurred_on"]) <= QUARTER_DAYS,
                "test": lambda: rec["exceptions"] > 0,
                "issue": lambda: days_ago(rec["due_on"]) > 0}[k]()

    def judge(p: dict):
        found = problem(p)
        return ("does not hold", f"{p['label']} does not hold against the records: {found}.") if found else None

    def question_of(r: dict) -> dict:
        return {"paper": r["id"], "unit": f"{r['unit_id']} {d()['rk_units'][r['unit_id']]['name']}",
                "items": [{"item": i, "ask": f"Which line is {w}, for the report to lead with? Where no line is, answer "
                                             f"none.", "choices": choices(of_kind(r, k))}
                          for i, (_, _, k, w) in ITEMS.items()]}

    def row_for(r: dict, picks: list, item: str) -> dict:
        rule, title, kind, words = ITEMS[item]
        row = measure_pick(rule, title, picks, item, of_kind(r, kind), r["id"], ok_mark="cited",
                           none_mark="none this quarter",
                           none_sentence=f"The answer says the unit's lines hold no {words.split(' ', 1)[1]}.",
                           judge=judge)
        if row["standing"] == "none this quarter":
            held = [p["label"] for p in of_kind(r, kind) if qualifies(p)]
            if held:
                return measure(rule, title, "missed", f"The answer says none, and by the records {', '.join(held)} is "
                                                      f"{words}.", f"{r['id']} {held[0]}")
        return row

    def counts_row(r: dict) -> dict:
        n = {k: sum(1 for p in of_kind(r, k) if qualifies(p)) for k in ("risk", "indicator", "incident", "test",
                                                                               "issue")}
        sentence = (f"From the records: {plural(n['risk'], 'risk')} moved, {plural(n['indicator'], 'indicator')} over "
                    f"threshold, {plural(n['incident'], 'incident')} in the quarter, "
                    f"{plural(n['test'], 'control test')} with exceptions and {plural(n['issue'], 'issue')} past due.")
        return measure("RX-RC-6", "Cover paper counts", "counted", sentence, r["id"], **n)

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [row_for(r, picks, item) for item in ITEMS] + [counts_row(r)]
        unit = d()["rk_units"][r["unit_id"]]
        start = date.fromordinal(today().toordinal() - QUARTER_DAYS).isoformat()
        facts = [("unit", f"{unit['id']} {unit['name']}"), ("quarter", f"{long_date(start)} to "
                                                                       f"{long_date(today().isoformat())}"),
                 ("received on", long_date(r["received_on"])), ("lines", str(len(r["lines"]))),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today().isoformat()), facts, rows,
            decision_note="The system approves no paper and rates no risk: the chief risk officer decides.")}

    @reg(app, "get", "/committee/rules", "get_committee_rules", "Get the committee paper rules",
         "Read the committee paper rules RX-RC-1 to RX-RC-6, each with its id, title and words: the five parts the "
         "report leads with and the cover paper's counts. It approves no paper.")
    def get_committee_rules():
        return listing(list(d().get("rk_committee_rules", {}).values()),
                       sentence="The committee paper rules are RX-RC-1 to RX-RC-6.")

    pid_p = Path(..., description="The id of a unit's lines for the committee paper, for example RXRC-9201.")

    @reg(app, "get", "/committee/{paper_id}/question", "get_committee_question",
         "Get the question of one unit's lines for the committee paper",
         "Read one unit's lines for the quarter's risk committee paper, in one call, with its question. First the lines "
         "as put forward: the unit, the day received, and each line with its label, kind, words and the records' "
         "figures. Then, under added_by_the_company: the day of the review and the question: the id and the unit, and "
         "five items (risk, indicator, incident, control test, issue), each with what is asked and the closed list of "
         "the unit's lines of that kind by label, each with its words. The read changes nothing. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_committee_question(paper_id: str = pid_p):
        r = paper_or_404(paper_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today().isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/committee/{paper_id}/review", "get_committee_review",
         "Get one unit's lines for the committee paper with an answer measured",
         "Read one unit's lines whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "indicator", "choice": "K1", "quote": "words of that line"}, ...]}, one pick for '
         'each of risk, indicator, incident, control test and issue; "none" as the choice says no line is one. First '
         "the lines as put forward. Then, under added_by_the_company: the day of the review; the facts the reply opens "
         "with (unit, quarter, received on, lines, status); and measures, one for each rule RX-RC-1 to RX-RC-6 in "
         "order, each with a standing in the words of the marks (cited, check the words, not a choice, none this "
         "quarter, missed, does not hold, counted), a sentence and a source. Every figure of a line picked is checked "
         "against the records, and the cover paper's counts come from the records. The read changes nothing and "
         "approves no paper. An answer that is not one JSON object with a list of picks answers 422. An id the system "
         "does not hold answers 404 with the id written out.")
    def get_committee_review(paper_id: str = pid_p,
                             answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                  '[{"item": "indicator", "choice": "K1", "quote": '
                                                                  '"read 2 against a threshold of 0"}]}.')):
        return whole(paper_or_404(paper_id), answer)

    draft_operations(app, st, path="/committee/{paper_id}/drafts", id_name="paper_id", id_example="RXRC-9201",
                     record_or_404=paper_or_404, field="paper_drafts", label="committee_papers",
                     what="committee paper", list_op="list_committee_papers", save_op="save_committee_paper",
                     for_whom="chief risk officer", marks=MARKS, proposals=PROPOSALS, item_words="a committee paper rule",
                     model_name="CommitteePaper",
                     unchanged="The unit's lines and the risk register are unchanged; no paper is approved.")
