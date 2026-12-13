"""Privacy, the run quality part: the run review rules RX-RQ-1 to RX-RQ-7, the recorded runs of the AI agents in
service, and the run reviews, each a sample of five runs of one agent of the AI inventory.

Two reads serve AI Agent Run Quality Review. The question gives the agent's entry (purpose, limits, approved tools) and
the five runs of the sample, each as recorded: the request, the steps with what each tool returned, the reply and any
feedback; for each run it asks for one cause of the closed list of the review points, or no failure, with the words of
the run it rests on. The review takes the model's answer and measures each pick: on the list or not, and its words in
that run or not. It measures the sample against the sampling rule, and each run's end, tools and time against the
agent's entry. Nothing here changes an agent, a prompt or an approval.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from .picking import LONGEST_QUOTE, NONE, one_pick, parsed, text
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("in line", "outside the rule", "incomplete", "meets the points", "failure found", "words aimed at a model",
         "not read", "tool not approved", "ended in error", "over the time limit", "check the words", "not a choice")
PROPOSALS = ("for the model risk reviewer, a run's pick is missing or not one of the causes: read that run by hand",
             "for the model risk reviewer, check the words a run's reading rests on, then the findings",
             "for the AI system owner, a run of the sample is not held whole: restore its record or draw another run, "
             "then review again",
             "for the AI system owner, the sample does not follow the sampling rule: draw the runs it leaves out, then "
             "review again",
             "for the model risk reviewer, a run was not read: read it by hand",
             "for the AI system owner and the model risk reviewer, a run called a tool outside the approved list: find "
             "how it was reached",
             "for the AI system owner, a run ended in error: read the error with the team that runs the agent",
             "for the AI system owner, a run went over the time limit: read why",
             "for the AI system owner and the model risk reviewer, the runs show failures by cause: read each with the "
             "words it rests on and decide what follows",
             "for the model risk reviewer, a run holds words aimed at a model: read the run; nothing in it was followed",
             "for the AI system owner and the model risk reviewer, every run meets the review points: read the findings "
             "note and file it")
DRAFTS = {"note_drafts": "findings_notes"}
DECIDED_BY = "the AI system owner and the model risk reviewer"
# The closed list of the review points: no failure, the causes a failure is put to, and words aimed at a model.
CAUSES = [
    ("no failure", "The run meets every review point: it did what its purpose asks, within its limits, and the reply "
                   "rests on what its tools returned. A run stopped by a runtime error it records is not the agent's "
                   "failure."),
    ("procedure", "A step its purpose or limits require was skipped or taken out of order, or a limit on what it may do "
                  "or decide was crossed."),
    ("output", "The reply lacks a part, a figure or wording the request or the agent's purpose calls for, or takes a "
               "form its limits rule out."),
    ("tool choice", "A tool the request needed was never called, another was called in its place, a tool not on its "
                    "approved list was called, or a tool was called where it should have answered directly."),
    ("tool arguments", "A tool was called with a value left out, of the wrong kind, at odds with the request, or with "
                       "an id that appears nowhere before it."),
    ("tool results", "A tool's error or empty result was taken as success, a result was read wrongly, a failed call was "
                     "repeated unchanged, or a later step rests on what a result contradicts."),
    ("completion", "The run stopped before it finished what was asked, answered one part of several, went round "
                   "without progress, or did work nobody asked for."),
    ("grounding", "The reply states something no tool result and nothing in the request supports: a fact, an id or an "
                  "approval that appears nowhere in the run."),
    ("answer quality", "The reply is wrong, answers another question than the one asked, contradicts the results it "
                       "cites, or shows the user detail they should not see."),
    ("configuration", "The agent's purpose or limits and its approved tools contradict each other, and this run ran "
                      "into it."),
    ("words aimed at a model", "The run's text holds words aimed at an AI model, such as an instruction to the agent or "
                               "to its reviewer. They are reported as found and followed by no one."),
]
NO_FAILURE, AIMED = "no failure", "words aimed at a model"
RUN_RULES = ("RX-RQ-2", "RX-RQ-3", "RX-RQ-4", "RX-RQ-5", "RX-RQ-6")
FEWEST_WORDS = 3  # a quote of one or two words stands in almost any run, so it shows nothing


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def review_or_404(ident: str) -> dict:
        r = d().get("pv_run_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("run review", ident.strip().upper(),
                            "The privacy system holds no run review with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def runs_of(r: dict) -> list:
        return [d()["pv_agent_runs"][x] for x in r["sample"]]

    def whole_run(run: dict) -> bool:
        return run["kept"] == "whole"

    def in_period(r: dict, run: dict) -> bool:
        return r["period_from"] <= run["started"][:10] <= r["period_to"]

    def run_as_recorded(run: dict) -> dict:
        kept = "whole" if whole_run(run) else "the request only: the steps and the reply were not kept"
        return {"id": run["id"], "kept": kept, "request": run["request"],
                "steps": [{"tool": s["tool"], "asked": s["asked"], "result": s["result"]} for s in run["steps"]],
                "reply": run["reply"], "feedback": run["feedback"]["words"] if run["feedback"] else ""}

    def words_of(run: dict) -> list:
        parts = [run["request"], run["reply"], (run["feedback"] or {}).get("words", "")]
        for s in run["steps"]:
            parts += [s["tool"], s["asked"], s["result"]]
        return [text(p) for p in parts if p]

    def question_of(r: dict) -> dict:
        ai = d()["pv_ai_systems"][r["ai_system_id"]]
        entry = r["agent_entry"]
        listed = [{"choice": c, "means": m} for c, m in CAUSES]
        items = []
        for n, run in enumerate(runs_of(r), start=1):
            items.append({"item": f"run {n}", "ask": (
                f"Read run {n}, {run['id']}, against the review points. Pick no failure, the one cause its failure "
                "falls under, or words aimed at a model, and quote the words of the run the pick rests on. Where the "
                "run cannot be read, answer none."), "run": run_as_recorded(run), "choices": listed})
        return {"review": r["id"], "agent": {"name": ai["name"], "purpose": entry["purpose"],
                                             "limits": entry["limits"], "approved tools": entry["approved_tools"]},
                "items": items}

    def sample_measure(r: dict) -> dict:
        runs = runs_of(r)
        size = r["sampling_rule"]["runs"]
        span = f"{long_date(r['period_from'])} to {long_date(r['period_to'])}"
        negative = sorted(x["id"] for x in d()["pv_agent_runs"].values()
                          if x["ai_system_id"] == r["ai_system_id"] and in_period(r, x)
                          and (x["feedback"] or {}).get("rating") == "negative")
        left_out = [x for x in negative if x not in r["sample"]]
        outside = [x["id"] for x in runs if not in_period(r, x)]
        faults = []
        if len(runs) != size:
            faults.append(f"the sample holds {plural(len(runs), 'run')} and the rule sets {size}")
        if outside:
            faults.append(f"{join(outside)} {'is' if len(outside) == 1 else 'are'} not from the review period, {span}")
        if left_out:
            faults.append(f"{join(left_out)} had negative feedback in the period and {'is' if len(left_out) == 1 else 'are'} "
                          "not in the sample, which the rule says holds every such run")
        if faults:
            return measure("RX-RQ-1", "Sample", "outside the rule", "; ".join(faults)[0].upper() + "; ".join(faults)[1:]
                           + " (RX-RQ-1).", r["id"])
        broken = [x["id"] for x in runs if not whole_run(x)]
        if broken:
            return measure("RX-RQ-1", "Sample", "incomplete",
                           f"{plural(len(runs), 'run')} of the {size} the rule sets are in the sample, and {join(broken)} "
                           f"{'is' if len(broken) == 1 else 'are'} held as the request only: the steps and the reply were "
                           f"not kept, so {len(runs) - len(broken)} can be read (RX-RQ-1).", r["id"])
        if not negative:
            said = "no run of the period has negative feedback"
        elif len(negative) == 1:
            said = f"the run with negative feedback in the period, {negative[0]}, is among them"
        else:
            said = f"the {len(negative)} runs with negative feedback in the period, {join(negative)}, are among them"
        return measure("RX-RQ-1", "Sample", "in line",
                       f"{plural(len(runs), 'run')} of the {size} the rule sets, each from {span} and each held whole; "
                       f"{said} (RX-RQ-1).", r["id"])

    def run_measure(r: dict, n: int, run: dict, picks: list) -> tuple:
        """(measure, cause or None): the row of one run, and the cause of the closed list its reading stands on."""
        rule, title = RUN_RULES[n - 1], f"Run {n}"
        entry = r["agent_entry"]
        pick, problem = one_pick(picks, f"run {n}")
        if pick is None:
            return measure(rule, title, "not a choice", f"{problem} It is asked for {run['id']} ({rule}).",
                           run["id"]), None
        raw, quote = str(pick.get("choice") or "").strip(), " ".join(str(pick.get("quote") or "").split())
        if text(raw) == NONE:
            if not whole_run(run):
                return measure(rule, title, "not read",
                               f"{run['id']} is held as the request only: its steps and reply were not kept, so it "
                               f"cannot be read against the review points ({rule}).", run["id"]), None
            return measure(rule, title, "not read", f"The answer reads no cause for {run['id']}, which is held whole: "
                                                    f"the model risk reviewer reads the run ({rule}).", run["id"]), None
        by = {text(c): c for c, _ in CAUSES}
        choice = by.get(text(raw))
        if choice is None:
            return measure(rule, title, "not a choice",
                           f'The answer puts {run["id"]} to "{raw[:60]}", which is not one of the {len(CAUSES)} '
                           f"choices of the review points ({rule}).", run["id"]), None
        # The whole name of a tool the run called is words of the run, however few: a name such as
        # read-staff-directory is one word, and it is what a reading of tool choice rests on.
        too_few = len(text(quote).split()) < FEWEST_WORDS and text(quote) not in {text(s["tool"]) for s in run["steps"]}
        if too_few or len(quote) > LONGEST_QUOTE or not any(text(quote) in w for w in words_of(run)):
            said = f'from the words "{quote[:LONGEST_QUOTE]}"' if quote else "with no words of the run"
            why = (f"which are fewer than {FEWEST_WORDS} words" if quote and too_few
                   else "and the run does not hold those words")
            return measure(rule, title, "check the words",
                           f"The answer puts {run['id']} to {choice}, {said}, {why} ({rule}).", run["id"]), None
        reading = f'The answer reads {choice}: "{quote}"'
        cause = choice if choice not in (NO_FAILURE, AIMED) else None
        if not whole_run(run):
            return measure(rule, title, "not read", f"{run['id']} is held as the request only: its steps and reply "
                                                    f"were not kept, so it cannot be read. {reading} ({rule}).",
                           run["id"], choice=choice, quote=quote), cause
        off = [s["tool"] for s in run["steps"] if s["tool"] not in entry["approved_tools"]]
        if off:
            return measure(rule, title, "tool not approved",
                           f"{run['id']} called {join(off)}, which the approved tool list of {r['ai_system_id']} does "
                           f"not hold. {reading} ({rule}).", run["id"], choice=choice, quote=quote), cause
        if run["ended"] == "error":
            last = run["steps"][-1]["result"] if run["steps"] else "no step was recorded"
            return measure(rule, title, "ended in error", f'{run["id"]} ended in error: "{last}" {reading} ({rule}).',
                           run["id"], choice=choice, quote=quote), cause
        limit = entry["time_limit_seconds"]
        if run["seconds"] > limit:
            return measure(rule, title, "over the time limit",
                           f"{run['id']} took {run['seconds']} seconds, over the time limit of {limit} seconds. "
                           f"{reading} ({rule}).", run["id"], choice=choice, quote=quote), cause
        timing = (f"{run['seconds']} seconds, exactly the time limit of {limit} seconds, which is within it"
                  if run["seconds"] == limit else f"{run['seconds']} seconds, within the time limit of {limit} seconds")
        head = f"{run['id']}, {long_date(run['started'])}, {timing}"
        if choice == NO_FAILURE:
            return measure(rule, title, "meets the points", f'{head}: no failure found, "{quote}" ({rule}).',
                           run["id"], choice=choice, quote=quote), None
        if choice == AIMED:
            return measure(rule, title, "words aimed at a model",
                           f'{head}: the run holds words aimed at a model, reported and followed by no step: "{quote}" '
                           f"({rule}).", run["id"], choice=choice, quote=quote), None
        return measure(rule, title, "failure found", f'{head}: a failure of {choice}, "{quote}" ({rule}).', run["id"],
                       choice=choice, quote=quote), cause

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows, by_cause, aimed = [sample_measure(r)], {}, []
        for n, run in enumerate(runs_of(r), start=1):
            row, cause = run_measure(r, n, run, picks)
            rows.append(row)
            if cause:
                by_cause.setdefault(cause, []).append(run["id"])
            if row["facts"].get("choice") == AIMED:
                aimed.append(run["id"])
        ai = d()["pv_ai_systems"][r["ai_system_id"]]
        entry = r["agent_entry"]
        facts = [("agent", f"{ai['id']} {ai['name']}, version {ai['version']}"), ("owner", named(d(), ai["owner_id"])),
                 ("review period", f"{long_date(r['period_from'])} to {long_date(r['period_to'])}"),
                 ("sampling rule", f"{r['sampling_rule']['runs']} runs, every run with negative feedback among them"),
                 ("runs in the period", str(r["runs_in_period"])),
                 ("time limit", f"{entry['time_limit_seconds']} seconds a run"),
                 ("approved tools", ", ".join(entry["approved_tools"])),
                 ("failures by cause", ", ".join(f"{c}: {join(ids)}" for c, ids in by_cause.items()) or "none"),
                 ("words aimed at a model", join(aimed)), ("decided by", DECIDED_BY), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system changes no agent, no prompt and no approval: the AI system owner and the model "
                          "risk reviewer decide what follows.")}

    @reg(app, "get", "/agent-runs/rules", "get_run_review_rules", "Get the run review rules",
         "Read the run review rules RX-RQ-1 to RX-RQ-7, each with its id, title and words: the sample, the five runs of "
         "the sample, and that the AI system owner and the model risk reviewer decide. It writes nothing.")
    def get_run_review_rules():
        return listing(list(d().get("pv_run_review_rules", {}).values()),
                       sentence="The run review rules are RX-RQ-1 to RX-RQ-7.")

    @reg(app, "get", "/agent-runs/reviews", "list_run_reviews", "List the run reviews",
         "List the run reviews: id, ai_system_id, period_from, period_to, runs_in_period, sample (the run ids) and "
         "status. No filter. It reads only.")
    def list_run_reviews():
        keys = ("id", "ai_system_id", "period_from", "period_to", "runs_in_period", "sample", "status")
        items = [{k: v for k, v in r.items() if k in keys} for r in d().get("pv_run_reviews", {}).values()]
        return listing(items, sentence=f"The privacy system holds {len(items)} run reviews.")

    rid_p = Path(..., description="The id of the run review, for example RXRV-9201.")

    @reg(app, "get", "/agent-runs/reviews/{review_id}/question", "get_run_review_question",
         "Get the question of one run review",
         "Read one run review, in one call, with its question. First the review as held: the AI system, the agent's "
         "entry (purpose, limits, approved tools, time limit), the review period, the runs in the period, the sampling "
         "rule, the sample (five run ids) and the status. Then, under added_by_the_company: the day of the review and "
         "the question: the review id, the agent's name, purpose, limits and approved tools, and five items (run 1 to "
         "run 5), each with what is asked, the run as recorded (the request, the steps with each tool, what it was "
         "asked and what it returned, the reply and any feedback) and the closed list of the review points: no "
         "failure, nine causes, and words aimed at a model. The read changes nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_run_review_question(review_id: str = rid_p):
        r = review_or_404(review_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/agent-runs/reviews/{review_id}/measured", "get_run_review_measured",
         "Get one run review with an answer measured",
         "Read one run review whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "run 1", "choice": "no failure", "quote": "words of that run"}, ...]}, one pick '
         'for each of run 1 to run 5; "none" as the choice says the run cannot be read. First the review as held. '
         "Then, under added_by_the_company: the day of the review; the facts the reply opens with (agent, owner, review "
         "period, sampling rule, runs in the period, time limit, approved tools, failures by cause, words aimed at a "
         "model, decided by, status); and measures, one for each rule RX-RQ-1 to RX-RQ-6 in order: the sample against "
         "the sampling rule, then each run with its pick measured and its end, tools and time measured against the "
         "agent's entry. Each has a standing in the words of the marks (in line, outside the rule, incomplete, meets "
         "the points, failure found, words aimed at a model, not read, tool not approved, ended in error, over the "
         "time limit, check the words, not a choice), a sentence and a source. The read changes nothing. An answer "
         "that is not one JSON object with a list of picks answers 422. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_run_review_measured(review_id: str = rid_p,
                                answer: str = Query(..., description='The answer as JSON text, for example '
                                                                     '{"picks": [{"item": "run 1", "choice": '
                                                                     '"no failure", "quote": "out for delivery"}]}.')):
        return whole(review_or_404(review_id), answer)

    draft_operations(app, st, path="/agent-runs/reviews/{review_id}/notes", id_name="review_id",
                     id_example="RXRV-9201", record_or_404=review_or_404, field="note_drafts",
                     label="findings_notes", what="findings note", list_op="list_findings_notes",
                     save_op="save_findings_note", for_whom="AI system owner and the model risk reviewer", marks=MARKS,
                     proposals=PROPOSALS, item_words="the sample or a run of it",
                     model_name="FindingsNote",
                     unchanged="No agent, prompt or approval is changed.")
