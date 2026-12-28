"""Control testing, the results part: the results of the tests done and the issue tracker. These are reads only; the
agents measure them in their own reviews.
"""

from ..common import Ctx, listing, reg
from .shared import plural


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/test-results", "list_test_results", "List the results of the tests done",
         "List the results of the tests of controls that were done: id, the control tested (control_id), the day it "
         "was tested (tested_on) and the result the control tester recorded. No filter. It passes or fails nothing and "
         "reads only.")
    def list_test_results():
        items = list(d().get("ct_test_results", {}).values())
        return listing(items, sentence=f"The system holds the results of {plural(len(items), 'test')}.")

    @reg(app, "get", "/issues", "list_control_issues", "List the issues of the issue tracker",
         "List the issues of the issue tracker: id, the control it was raised against (control_id), title, the owner "
         "(owner_id), the day it was opened (opened_on), the day it was closed (closed_on, empty while it is open) and "
         "status. An issue raised from a check also has raised_by and raised_from. No filter. It closes nothing and reads "
         "only.")
    def list_control_issues():
        items = list(d().get("ct_issues", {}).values())
        return listing(items, sentence=f"The issue tracker holds {plural(len(items), 'issue')}.")
