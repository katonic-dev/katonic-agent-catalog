"""Pipelines and data quality, the failed runs part: the brief rules DT-PF-1 to DT-PF-4, the known errors list and the
failed run review. One read gives the whole brief: the failing step with its error, the code changes and the source
schema changes since the last good run, and the fix the known errors list gives for the error. Nothing here reruns or
redeploys a pipeline, or changes code.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_pipelines_runs import changes_between, last_good_before, runs_of
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("found", "not found", "changed", "no change", "not known", "on file", "not on file")
PROPOSALS = ("for the data engineer, the run log does not show the failing step: look into the run before acting",
             "for the data engineer, the run log holds no good run: find when the pipeline last ran well before acting",
             "for the data engineer, no fix is on file for the error: work out the fix before any rerun",
             "for the data engineer, weigh the suggested fix and decide whether to rerun")
DRAFTS = {"failure_brief_drafts": "failed_run_briefs"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def run_or_404(ident: str) -> dict:
        r = d().get("pi_runs", {}).get(ident.strip().upper())
        if r is None or r["status"] != "failed":
            raise not_found("failed run", ident.strip().upper(),
                            "The pipelines and data quality system holds no failed run with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def pipeline_words(pid) -> str:
        p = d().get("pi_pipelines", {}).get(pid)
        return f"{pid} {p['name']}" if p else str(pid)

    def failing_step(r: dict) -> tuple:
        for n, step in enumerate(r["steps"]):
            if step["status"] == "failed" and step.get("error"):
                return n, step
        return None, None

    def step_row(r: dict) -> dict:
        n, step = failing_step(r)
        if step is None:
            names = join(s["name"] for s in r["steps"])
            last = r["log"][-1] if r["log"] else "nothing"
            return measure("DT-PF-1", "The failing step", "not found",
                           f"No step of {r['id']} recorded an error: its steps, {names}, all succeeded, and the last line "
                           f"of its log reads: {last}. The failing step is not found.", f"the run log of {r['id']}")
        before = [s["name"] for s in r["steps"][:n]]
        after = [s["name"] for s in r["steps"][n + 1:]]
        said = [f"The step {step['name']} of {r['id']} failed. Its error, of the kind {step['error']['kind']}, reads: "
                f"{step['error']['message']}"]
        if before:
            said.append(f"The {'step' if len(before) == 1 else 'steps'} before it, {join(before)}, succeeded.")
        if after:
            said.append(f"The {'step' if len(after) == 1 else 'steps'} after it, {join(after)}, "
                        f"{'was' if len(after) == 1 else 'were'} skipped.")
        return measure("DT-PF-1", "The failing step", "found", " ".join(said), f"the run log of {r['id']}",
                       step=step["name"], kind=step["error"]["kind"])

    def change_row(r: dict, good, item: str, title: str, kind: str, plain: str) -> dict:
        pid = r["pipeline_id"]
        if good is None:
            failed = [x["id"] for x in runs_of(d(), pid) if x["started_at"] <= r["started_at"]]
            return measure(item, title, "not known",
                           f"No run of {pipeline_words(pid)} in the run log succeeded: {join(failed)} all failed. The "
                           f"last good run is earlier than the log, so the {plain} since it are not known.",
                           "the run log")
        changes = changes_between(d(), pid, good["started_at"], r["started_at"], kind)
        window = (f"the last good run {good['id']}, started {long_time(good['started_at'])}, and the failed run "
                  f"{r['id']}, started {long_time(r['started_at'])}")
        if not changes:
            return measure(item, title, "no change",
                           f"The change log holds no {kind} to {pipeline_words(pid)} between {window}.",
                           "the change log")
        said = []
        for c in changes:
            who = f"merged by {named(d(), c['made_by'])}" if c["made_by"] else "seen by the pipeline's schema reader"
            said.append(f"{c['id']}, {who} on {long_time(c['at'])}: {c['what'].rstrip('.')}")
        return measure(item, title, "changed",
                       f"Between {window}, the change log holds {plural(len(changes), kind)}: " + "; ".join(said) + ".",
                       join(c["id"] for c in changes))

    def fix_row(r: dict) -> dict:
        _, step = failing_step(r)
        if step is None:
            return measure("DT-PF-4", "The suggested fix", "not on file",
                           "No step recorded an error, so no known error can be matched: no fix is on file.",
                           "the known errors list")
        kind = step["error"]["kind"]
        known = [k for k in d().get("pi_known_errors", {}).values() if k["kind"] == kind]
        if not known:
            return measure("DT-PF-4", "The suggested fix", "not on file",
                           f"The known errors list holds no fix for the kind {kind}: no fix is on file.",
                           "the known errors list")
        k = known[0]
        return measure("DT-PF-4", "The suggested fix", "on file",
                       f"The known error {k['id']}, for the kind {kind}, written by {named(d(), k['written_by'])}, gives "
                       f"the fix: {k['fix']}", k["id"], known_error=k["id"])

    def brief(r: dict) -> tuple:
        good = last_good_before(d(), r)
        rows = [step_row(r),
                change_row(r, good, "DT-PF-2", "Code changes since the last good run", "code change", "code changes"),
                change_row(r, good, "DT-PF-3", "Source schema changes since the last good run", "source schema change",
                           "source schema changes"),
                fix_row(r)]
        return rows, good

    def whole(r: dict) -> dict:
        rows, good = brief(r)
        pipe = d().get("pi_pipelines", {}).get(r["pipeline_id"], {})
        facts = [("pipeline", f"{pipeline_words(r['pipeline_id'])}, {pipe.get('schedule', 'on no schedule')}, owned "
                              f"by {named(d(), pipe.get('owner_id'))}"),
                 ("started", long_time(r["started_at"])), ("status", r["status"]),
                 ("last good run", f"{good['id']}, started {long_time(good['started_at'])}" if good
                  else "none in the run log")]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system reruns nothing and changes no code: the data engineer decides.")}

    @reg(app, "get", "/failed-runs/rules", "get_failed_run_rules", "Get the rules of a failed run brief",
         "Read the rules of a failed run brief, DT-PF-1 to DT-PF-4, each with its id, title and words: the failing step, "
         "the code changes and the source schema changes since the last good run, and the suggested fix. It judges no "
         "run.")
    def get_failed_run_rules():
        return listing(list(d().get("pi_failed_run_rules", {}).values()),
                       sentence="The rules of a failed run brief are DT-PF-1 to DT-PF-4.")

    @reg(app, "get", "/known-errors", "list_known_errors", "List the known errors with their fixes",
         "List the known errors list: id, kind (the kind of error a step records), fix and written_by (the person who "
         "wrote the fix). No filter. It reads only.")
    def list_known_errors():
        items = list(d().get("pi_known_errors", {}).values())
        return listing(items, sentence=f"The known errors list holds {len(items)} errors.")

    rid_p = Path(..., description="The failed run's id, for example DTR-201.")

    @reg(app, "get", "/failed-runs/{run_id}/review", "get_failed_run_review",
         "Get one failed run with its brief worked out",
         "Read one failed run whole, in one call, with its brief worked out. First the run as the run log holds it: the "
         "pipeline, when it started, its status, its steps with their errors, and its log. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (pipeline, started, status, last "
         "good run); and measures, one for each rule DT-PF-1 to DT-PF-4 in order, each with a standing in the words of "
         "the marks (found, not found, changed, no change, not known, on file, not on file), a sentence and a source: the "
         "failing step with its error; the code changes and the source schema changes the change log holds between the "
         "last good run and the failed run; and the fix the known errors list gives for the error. The read reruns "
         "nothing and changes no code. An id the system does not hold as a failed run answers 404 with the id written "
         "out.")
    def get_failed_run_review(run_id: str = rid_p):
        return whole(run_or_404(run_id))

    draft_operations(app, st, path="/failed-runs/{run_id}/briefs", id_name="run_id", id_example="DTR-201",
                     record_or_404=run_or_404, review_of=whole, field="failure_brief_drafts", label="failed_run_briefs",
                     what="failed run brief", list_op="list_failed_run_briefs", save_op="save_failed_run_brief",
                     for_whom="data engineer", marks=MARKS, proposals=PROPOSALS, item_words="a rule of the brief",
                     model_name="FailedRunBrief",
                     unchanged="The run, the pipeline and its code are unchanged; nothing is rerun or redeployed.")
