"""Operations, the backups part: the backup rules IT-BK-1 to IT-BK-4, the backup sets and jobs with their runs, the
restore tests and the backup reports, one for each backup set. One read measures every configuration item of a report.
Nothing here starts a backup, runs one again or restores anything.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_operations_backups import OVERDUE_NIGHTS, RESTORE_DAYS
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("in order", "failed", "missed", "overdue", "restore test due", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a backup run",
             "for the infrastructure lead, a configuration item has had no good backup for 2 nights or more",
             "for the infrastructure engineer, run again the backups that failed or did not start",
             "for the infrastructure engineer, run again the backups that did not start",
             "for the infrastructure engineer, test a restore of the configuration items marked",
             "for the infrastructure engineer, every backup is in order")
DRAFTS = {"backup_review_drafts": "backup_reviews"}
GOOD = "ended well"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def report_or_404(ident: str) -> dict:
        r = d().get("op_backup_reports", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("backup report", ident.strip().upper(),
                            "The operations system holds no backup report with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def restore_words(ci_id: str) -> tuple:
        """Whether the restore test of a configuration item is due, the sentence that says how it stands, its source."""
        tests = sorted((t for t in d().get("op_restore_tests", {}).values() if t["configuration_item_id"] == ci_id),
                       key=lambda t: (t["tested_on"], t["id"]))
        if not tests:
            return True, f"No restore test of {ci_id} is on file (IT-BK-4).", ci_id
        last = tests[-1]
        passed = [t for t in tests if t["result"] == "passed"]
        failed = (f"The last restore test, {last['id']} on {long_date(last['tested_on'])}, failed: {last['note']}. "
                  if last["result"] != "passed" else "")
        if not passed:
            return True, f"{failed}No restore test of {ci_id} has passed (IT-BK-4).", last["id"]
        good = passed[-1]
        age = days_between(good["tested_on"], today())
        which = (f"The last test that passed, {good['id']}, was on" if failed
                 else f"The last restore test, {good['id']}, passed on")
        if age > RESTORE_DAYS:
            return True, (f"{failed}{which} {long_date(good['tested_on'])}, {age} days before the review, more than "
                          f"{RESTORE_DAYS} (IT-BK-4)."), good["id"]
        if failed:
            return True, (f"{failed}{which} {long_date(good['tested_on'])}, {plural(age, 'day')} before the review; no "
                          "test has passed since the one that failed (IT-BK-4)."), last["id"]
        when = (f"exactly {RESTORE_DAYS} days before the review, which is in time" if age == RESTORE_DAYS
                else f"{plural(age, 'day')} before the review")
        return False, f"{which} {long_date(good['tested_on'])}, {when}.", good["id"]

    def item_measure(ci_id: str) -> dict:
        ci = d().get("sd_configuration_items", {}).get(ci_id) or {}
        title = ci.get("name") or "no record"
        job = next((j for j in d().get("op_backup_jobs", {}).values() if j["configuration_item_id"] == ci_id), None)
        if job is None:
            return measure(ci_id, title, "rules silent",
                           f"The report lists {ci_id}, which no backup job backs up. The rules read the runs of a backup "
                           "job, and say nothing of a configuration item with no job.", ci_id)
        runs = job["runs"]
        last = runs[0]
        good = next((r for r in runs if r["result"] == GOOD), None)
        last_good = (f"The last good backup ended on {long_time(good['ended_at'])}." if good
                     else f"None of the last {len(runs)} runs ended well.")
        due, restore, restore_source = restore_words(ci_id)
        also = f" Its restore test is also due: {restore[0].lower()}{restore[1:]}" if due else ""
        if last["result"] == GOOD:
            ran = f"{job['id']} ended well on {long_time(last['ended_at'])}."
            if due:
                return measure(ci_id, title, "restore test due", f"{ran} {restore}", restore_source, job_id=job["id"])
            return measure(ci_id, title, "in order", f"{ran} {restore}", job["id"], job_id=job["id"])
        if last["result"] == "completed with warnings":
            return measure(ci_id, title, "rules silent",
                           f"{job['id']} completed with warnings on {long_time(last['ended_at'])}: {last['note']}. The "
                           "rules ask for a run that ends well and name a run that failed or did not start, and say "
                           f"nothing of one that completed with warnings.{also}", job["id"], job_id=job["id"])
        without = 0
        for r in runs:
            if r["result"] == GOOD:
                break
            without += 1
        if last["result"] == "did not start":
            what = f"{job['id']} did not start in the night: {last['note']} (IT-BK-2)."
        else:
            what = f"{job['id']} failed on {long_time(last['ended_at'])}: {last['note']} (IT-BK-2)."
        if without >= OVERDUE_NIGHTS:
            count = (f"exactly {OVERDUE_NIGHTS} nights, which counts" if without == OVERDUE_NIGHTS
                     else f"{without} nights, {OVERDUE_NIGHTS} or more")
            return measure(ci_id, title, "overdue",
                           f"{what} {last_good} No good backup for {count} (IT-BK-3).{also}", job["id"],
                           job_id=job["id"], nights_without_a_good_backup=without)
        mark = "missed" if last["result"] == "did not start" else "failed"
        return measure(ci_id, title, mark, f"{what} {last_good}{also}", job["id"], job_id=job["id"],
                       nights_without_a_good_backup=without)

    def whole(r: dict) -> dict:
        measures = [item_measure(ci) for ci in r.get("systems", [])]
        count = {mark: len([m for m in measures if m["standing"] == mark]) for mark in MARKS}
        backup_set = d().get("op_backup_sets", {}).get(r["backup_set_id"], {})
        facts = [("backup set", f"{r['backup_set_id']} {backup_set.get('name', '')}".strip()),
                 ("night ending", long_date(r["night_ending"])), ("configuration items", str(len(measures))),
                 ("in order", str(count["in order"])), ("failed or missed", str(count["failed"] + count["missed"])),
                 ("overdue", str(count["overdue"])), ("restore tests due", str(count["restore test due"])),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures,
            decision_note="The system runs no backup again and restores nothing: the infrastructure engineer decides "
                          "the fix.")}

    @reg(app, "get", "/backups/rules", "get_backup_rules", "Get the backup rules",
         "Read the backup rules IT-BK-1 to IT-BK-4, each with its id, title and words and the clause of the IT policy it "
         "comes from, the nights without a good backup from which a configuration item is overdue and the days a restore "
         "test counts for. It judges no backup.")
    def get_backup_rules():
        return listing(list(d().get("op_backup_rules", {}).values()), overdue_nights=OVERDUE_NIGHTS,
                       restore_days=RESTORE_DAYS, sentence="The backup rules are IT-BK-1 to IT-BK-4.")

    @reg(app, "get", "/backup-jobs", "list_backup_jobs", "List the backup jobs with their runs",
         "List the backup jobs: id, configuration_item_id, backup_set_id, the clock the job starts, and its runs of the "
         "last five nights, the newest first, each with the night, the result (ended well, failed, did not start, "
         "completed with warnings), when it started and ended and the note on record. No filter. It reads only.")
    def list_backup_jobs():
        items = list(d().get("op_backup_jobs", {}).values())
        return listing(items, sentence=f"{len(items)} backup jobs are on file.")

    @reg(app, "get", "/restore-tests", "list_restore_tests", "List the restore tests",
         "List the restore tests on file: id, configuration_item_id, the day of the test, whether it passed, who tested "
         "and the note on record. No filter. It reads only.")
    def list_restore_tests():
        items = [{**t, "tested_by_name": named(d(), t["tested_by"])} for t in d().get("op_restore_tests", {}).values()]
        return listing(items, sentence=f"{len(items)} restore tests are on file.")

    rid_p = Path(..., description="The backup report's id, for example BKR-8601.")

    @reg(app, "get", "/backup-reports/{backup_report_id}/review", "get_backup_report_review",
         "Get one backup report with every configuration item measured",
         "Read one backup report whole, in one call, with each configuration item of its backup set measured. First the "
         "report as written: the backup set, the night and the configuration items. Then, under added_by_the_company: "
         "the day of the review; the facts the reply opens with (backup set, night ending, configuration items, in "
         "order, failed or missed, overdue, restore tests due, status); and measures, one for each configuration item in "
         "the set's order, with the item's name, a standing in the words of the marks (in order, failed, missed, "
         "overdue, restore test due, rules silent), a sentence that names the rule a run or a restore test fails, and a "
         "source. A configuration item with no good backup for exactly 2 nights is overdue; a restore test that passed "
         "exactly 92 days before the review is in time; a run that completed with warnings is a case the rules hold "
         "nothing for. The read runs nothing. An id the system does not hold answers 404 with the id written out.")
    def get_backup_report_review(backup_report_id: str = rid_p):
        return whole(report_or_404(backup_report_id))

    draft_operations(app, st, path="/backup-reports/{backup_report_id}/reviews", id_name="backup_report_id",
                     id_example="BKR-8601", record_or_404=report_or_404, field="backup_review_drafts",
                     label="backup_reviews", what="backup failure review", list_op="list_backup_reviews",
                     save_op="save_backup_review", for_whom="infrastructure engineer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a configuration item of the backup set",
                     model_name="BackupReview",
                     unchanged="The report, the jobs and the restore tests are unchanged; no backup is run again, "
                               "nothing is restored and no one is told.")
