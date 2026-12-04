# Penetration Test Finding Tracker

Reads one penetration test report and lists each finding with its owner, its fix ticket, its due date and its retest, so that the vulnerability management lead sees every finding with no owner, every failed retest, every overdue fix and every finding ready for retest, each in the sentence of the company's exposure management system. It runs no test.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Exposure management, when a penetration test report is received |
| How people meet it | Work Room, Automations, with the form; the vulnerability management lead reads the result |
| Reads from | The company's exposure management system: the report as held, and each of its findings measured for owner, fix ticket, due date and retest, in one read |
| Changes | Saves a draft finding tracker. The report, its findings and their tickets are unchanged; no test is run. |

## What it does

- Reads the report, every time. One read gives the report as held (its title, who tested, the day it was reported and its findings) and what the system worked out: one standing and one sentence for each finding.
- Writes one row for each finding, the ones to act on first, with the system's sentence and its standing as the mark: no owner, retest failed, overdue, ready for retest, open or closed.
- Gives each finding's due date, 14, 30, 90 or 180 days after the report by its rating.
- Holds a finding due on the day of the review as not overdue.
- Counts a finding as closed only where a retest passed.
- Saves the finding tracker as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Run a test or a retest.
- Close a finding or change a ticket.
- Contact an owner or the testers.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the exposure management system's fields and sentences.
- The company's exposure management system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft finding tracker. For the vulnerability management lead. No test run.", a five-column table (#, Finding, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Penetration Test Finding Tracker".
- **The form.** One field, "Test report": the test report's id.
- **What else starts it.** A webhook. When exposure management receives a penetration test report, the arrival `test-report-received` calls the workflow's webhook with the test report's id. On the simulated company, `POST /admin/simulate/test-report-received` makes one arrive, numbered from `SEPT-991`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEPT-901`: Five findings: one with no owner, one overdue by 15 days, one fixed and waiting for its retest. Proposal: for the vulnerability management lead, find an owner for each finding marked no owner.
- `SEPT-902`: Four findings: a retest that failed, and a high finding due on the day of the review. Proposal: for the vulnerability management lead, return each finding marked retest failed to its owner.
- `SEPT-903`: Two findings on the gateway: one closed by a retest, one fixed and waiting for its retest. Proposal: for the vulnerability management lead, book the retest of each finding marked ready for retest.
- `SEPT-899`: the system holds no such test report. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The vulnerability management lead decides what is done about each finding and books each retest with the testers. The agent decides nothing, writes to no one and changes nothing.
