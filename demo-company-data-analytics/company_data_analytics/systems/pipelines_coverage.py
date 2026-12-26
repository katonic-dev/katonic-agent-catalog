"""Pipelines and data quality, the test coverage part: the coverage rules DT-TC-1 to DT-TC-4, the tests of the
transformation models and the pull requests to the transformation code. One read gives each model a pull request
changes, with the tests it has once merged, the tests removed and its quality incidents of the last 90 days, and each
critical model downstream with its owner and tests. Nothing here approves, merges or changes a pull request or a test.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import downstream, table_words
from ..seed_common import days_between, long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("tested", "no tests", "tests removed", "critical downstream")
PROPOSALS = ("for the reviewer, ask for tests on each changed model left with none before approving",
             "for the reviewer, ask why each test was removed before approving",
             "for the reviewer, approve or ask for more tests: every changed model keeps its tests")
DRAFTS = {"coverage_drafts": "coverage_checks"}
WINDOW = 90


def _test_words(t: dict) -> str:
    return f"{t['kind']} on {join(t['columns'])}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def pr_or_404(ident: str) -> dict:
        p = d().get("pi_pull_requests", {}).get(ident.strip().upper())
        if p is None:
            raise not_found("pull request", ident.strip().upper(),
                            "The pipelines and data quality system holds no pull request to the transformation code "
                            "with that id. Nothing else was looked up and nothing was saved.")
        return p

    def tests_of(table_id: str) -> list:
        return [t for t in d().get("pi_model_tests", {}).values() if t["table_id"] == table_id]

    def incidents_on(table_id: str) -> list:
        today = st.settings.company_today.isoformat()
        out = []
        for i in d().get("pi_quality_incidents", {}).values():
            m = d()["pi_monitors"][i["monitor_id"]]
            if m["table_id"] == table_id and 0 <= days_between(i["opened_at"], today) <= WINDOW:
                out.append(i["id"])
        return sorted(out)

    def whole(p: dict) -> dict:
        rows = []
        for table_id in p["changed"]:
            had = tests_of(table_id)
            removed = [t for t in had if t["id"] in p["tests_removed"]]
            kept = [t for t in had if t["id"] not in p["tests_removed"]]
            added = [t for t in p["tests_added"] if t["table_id"] == table_id]
            after = [f"{t['id']} {_test_words(t)}" for t in kept] + [f"a new test, {_test_words(t)}" for t in added]
            incidents = incidents_on(table_id)
            inc = (f" {len(incidents)} quality incident{'' if len(incidents) == 1 else 's'} on it in the last {WINDOW} "
                   f"days: {join(incidents)}." if incidents else f" No quality incident on it in the last {WINDOW} days.")
            owner = named(d(), d()["ca_tables"][table_id]["owner_id"])
            head = f"{table_words(d(), table_id)}, owner {owner}, is changed."
            if removed:
                left = f", leaving {join(after)}" if after else ", leaving no test"
                rows.append(measure(table_id, "changed", "tests removed",
                                    f"{head} The pull request removes {join(t['id'] + ' ' + _test_words(t) for t in removed)}"
                                    f"{left}.{inc}", p["id"], tests=len(after)))
            elif not after:
                rows.append(measure(table_id, "changed", "no tests",
                                    f"{head} It has no test, before or after the pull request.{inc}", p["id"], tests=0))
            else:
                rows.append(measure(table_id, "changed", "tested",
                                    f"{head} Once merged it has {len(after)} test{'' if len(after) == 1 else 's'}: "
                                    f"{join(after)}.{inc}", p["id"], tests=len(after)))
        seen = set(p["changed"])
        for table_id in p["changed"]:
            for down in downstream(d(), table_id):
                t = d()["ca_tables"][down]
                if down in seen or not t["critical"]:
                    continue
                seen.add(down)
                tests = tests_of(down)
                said = join(f"{x['id']} {_test_words(x)}" for x in tests) if tests else "no test"
                rows.append(measure(down, "downstream", "critical downstream",
                                    f"{table_words(d(), down)}, owner {named(d(), t['owner_id'])}, is critical and is "
                                    f"built from {table_id}; the pull request does not change it. Its tests: {said}.",
                                    down))
        facts = [("pull request", f"{p['id']} {p['title']}"), ("author", named(d(), p["author_id"])),
                 ("opened", long_time(p["opened_at"])), ("changed models", join(p["changed"])),
                 ("tests added", str(len(p["tests_added"]))), ("tests removed", join(p["tests_removed"])),
                 ("reviewer", named(d(), p["reviewer_id"])), ("status", p["status"])]
        return {**received_only(p, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system approves, merges and changes nothing: the reviewer approves or asks for tests.")}

    @reg(app, "get", "/transformation-pull-requests/rules", "get_coverage_rules",
         "Get the rules of a transformation test coverage check",
         "Read the rules of a transformation test coverage check, DT-TC-1 to DT-TC-4, each with its id, title and "
         "words: changed models, no tests and tests removed, incident history and critical models downstream. It judges "
         "no pull request.")
    def get_coverage_rules():
        return listing(list(d().get("pi_coverage_rules", {}).values()),
                       sentence="The rules of a transformation test coverage check are DT-TC-1 to DT-TC-4.")

    @reg(app, "get", "/model-tests", "list_model_tests", "List the tests of the transformation models",
         "List the tests of the transformation models: id, table_id, kind (unique, not null, accepted values) and "
         "columns. No filter. It reads only.")
    def list_model_tests():
        items = list(d().get("pi_model_tests", {}).values())
        return listing(items, sentence=f"The system holds {len(items)} model tests.")

    pid_p = Path(..., description="The pull request's id, for example DTPR-201.")

    @reg(app, "get", "/transformation-pull-requests/{pull_request_id}/review", "get_pull_request_coverage",
         "Get one pull request with each changed model and each critical model downstream measured",
         "Read one pull request to the transformation code whole, in one call, with each model it changes and each "
         "critical model downstream measured. First the pull request as opened: its title, author, when, the models it "
         "changes, the tests it adds and removes, its reviewer and its status. Then, under added_by_the_company: the "
         "day of the review; the facts the reply opens with (pull request, author, opened, changed models, tests added, "
         "tests removed, reviewer, status); and measures, first one for each changed model, then one for each critical "
         "model built from one that the pull request does not change, each with the model's id as the item, a title, a "
         "standing in the words of the marks (tested, no tests, tests removed, critical downstream), a sentence with the "
         "tests, the quality incidents of the last 90 days and the owner, and a source. The read changes nothing. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_pull_request_coverage(pull_request_id: str = pid_p):
        return whole(pr_or_404(pull_request_id))

    draft_operations(app, st, path="/transformation-pull-requests/{pull_request_id}/coverage-checks",
                     id_name="pull_request_id", id_example="DTPR-201", record_or_404=pr_or_404, review_of=whole,
                     field="coverage_drafts", label="coverage_checks", what="test coverage check",
                     list_op="list_coverage_checks", save_op="save_coverage_check", for_whom="reviewer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a changed or critical model", model_name="CoverageCheck",
                     unchanged="The pull request and every test are unchanged; nothing is approved or merged.")
