# Backup Failure Review

Reads the backup report the backup tool writes each morning for one backup set and lists each configuration item of the set with a mark, so that the infrastructure engineer decides the fix from a complete picture: in order, failed where the night's run failed, missed where it did not start, overdue where an item has had no good backup for 2 nights or more, restore test due where no restore test has passed within 92 days, and rules silent where a run completed with warnings, each with the sentence of the company's operations system. It runs no backup again and restores nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The operations system, when the backup tool writes the morning report of a backup set |
| How people meet it | Work Room, Automations, with the form; the infrastructure engineer reads the result |
| Reads from | The company's operations system: the backup report as written, the backup jobs of its set with their runs of the last five nights and the restore tests on file, with the system's measure of each configuration item, in one read |
| Changes | Saves a draft backup failure review. The report, the jobs and the restore tests are unchanged; no backup is run again, nothing is restored and no one is told. |

## What it does

- Reads the backup report, every time. One read gives the report as written (the backup set, the night and its configuration items) and what the system worked out: the backups that failed or did not start, the items overdue, the restore tests due, and one standing and one sentence for each configuration item.
- Writes one row for each configuration item of the backup set, in the set's order, with the system's sentence, which names the backup job, how its run ended and the rule it fails, and its standing as the mark: in order, failed, missed, overdue, restore test due or rules silent. It works out no count of its own.
- Marks a run that failed as failed and one that did not start as missed, each with the note on record and when the last good backup ended.
- Marks a configuration item with no good backup for 2 nights or more as overdue, exactly 2 nights included.
- Marks a configuration item whose run ended well as restore test due where no restore test is on file, the last test failed, or the last test that passed is more than 92 days old.
- Marks a run that completed with warnings as a case the rules hold nothing for.
- Saves the backup failure review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Run a backup again, or start one.
- Restore anything, or test a restore.
- Change a backup job or the clock it starts.
- Say why a backup failed, beyond the note on record.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft backup failure review. For the infrastructure engineer. Not issued.", a five-column table (#, Configuration item, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Backup Failure Review".
- **The form.** One field, "Backup report": the backup report's id.
- **What else starts it.** A webhook. When the backup tool writes the morning report of a backup set in the operations system, the arrival `backup-report` calls the workflow's webhook with the backup report's id. On the simulated company, `POST /admin/simulate/backup-report` makes one arrive, numbered from `BKR-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `BKR-8601`: The ERP and payroll set, with every backup ended well and a restore test exactly 92 days old: every backup in order. Proposal: for the infrastructure engineer, every backup is in order.
- `BKR-8602`: The files, mail and print set, where the file server's backup failed and the mail gateway's did not start: one failed, one missed. Proposal: for the infrastructure engineer, run again the backups that failed or did not start.
- `BKR-8603`: The warehouse and field service set, with no good backup of the warehouse server for 3 nights and of the field service app for exactly 2: two overdue. Proposal: for the infrastructure lead, a configuration item has had no good backup for 2 nights or more.
- `BKR-8604`: The directory, sign-in and devices set, where every backup ended well but one restore test is 93 days old, one item was never tested and one test failed: three restore tests due. Proposal: for the infrastructure engineer, test a restore of the configuration items marked.
- `BKR-8605`: The plant floor set, where the press shop control server's backup completed with warnings: rules silent. Proposal: for the IT manager, the rules do not cover a backup run.
- `BKR-8699`: the system holds no such backup report. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The infrastructure engineer decides the fix: which backup is run again and which restore is tested. The infrastructure lead decides what is done about a configuration item that is overdue. The IT manager decides where the backup rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
