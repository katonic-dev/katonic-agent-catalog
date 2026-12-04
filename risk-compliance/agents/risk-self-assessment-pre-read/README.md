# Risk Self-Assessment Pre-Read

Reads a risk unit's self-assessment and prepares the pre-read for the workshop, so that the unit head sets each rating from a complete picture: one row for each risk of the unit's register with the rating of the last self-assessment, the incidents, indicator movements, issues and test results that came after it, and the register's gaps (an owner no longer in the register, a review overdue, a risk with no control, a possible duplicate), each with the sentence of the company's risk system. It sets no rating and changes no risk.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The risk system, when a risk unit's self-assessment opens for the quarter |
| How people meet it | Work Room, Automations, with the form; the unit head reads the result |
| Reads from | The company's risk system: the self-assessment as opened, the last one held, the risk register, the indicators and the incident log, with the issues and the test results of the control testing system, in one read |
| Changes | Saves a draft self-assessment pre-read. The self-assessment and the risk register are unchanged; no rating is set and no risk is changed. |

## What it does

- Reads the self-assessment, every time. One read gives the self-assessment as opened (the risk unit, the day it opened, the last one held) and what the system worked out: one standing and one sentence for each risk of the unit.
- Writes one row for each risk, in the register's order, with the system's sentence and its standing as the mark: register gap, new, changed or no change.
- Gives each risk's owner, its controls and the rating of the last self-assessment.
- Names each incident, indicator crossing its threshold, issue opened or closed, and test result after the last self-assessment.
- Keeps a record of the day of the last self-assessment, and a reading at its threshold, out of what changed, and says so.
- Flags an owner no longer in the register, a review overdue, a risk with no control and a possible duplicate.
- Saves the self-assessment pre-read as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Set, suggest or change a rating, even for a new risk.
- Change the risk register or close an issue.
- Say that two risks are the same.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the risk system's fields and sentences.
- The company's risk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft self-assessment pre-read. For the unit head. No rating set.", a five-column table (#, Risk, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Risk Self-Assessment Pre-Read".
- **The form.** One field, "Self-assessment": the self-assessment's id.
- **What else starts it.** A webhook. When the risk system opens a risk unit's self-assessment for the quarter, the arrival `self-assessment` calls the workflow's webhook with the self-assessment's id. On the simulated company, `POST /admin/simulate/self-assessment` makes one arrive, numbered from `RXW-3901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXW-3101`: The production unit's pre-read: an injury and a maintenance issue since the last workshop, and a return logged on the workshop's own day. Proposal: for the unit head, read what changed before setting each rating.
- `RXW-3102`: The warehouse unit's pre-read: a risk whose owner has left, a review overdue, and near misses exactly at their threshold. Proposal: for the unit head, settle the register gaps before the ratings are set.
- `RXW-3103`: The finance unit's pre-read: two fraud risks worded alike, a tax risk with no control, and a review due on the very day. Proposal: for the unit head, settle the register gaps before the ratings are set.
- `RXW-3104`: The procurement unit's pre-read: a single-source risk added since the last workshop, with no rating to carry over. Proposal: for the unit head, a risk added since the last self-assessment needs its first rating.
- `RXW-3105`: The IT unit's pre-read, where nothing changed since the last workshop and the restore test came before it. Proposal: for the unit head, nothing changed since the last self-assessment: set each rating at the workshop.
- `RXW-3199`: the system holds no such self-assessment. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The unit head sets each rating at the workshop and settles each gap of the register. The agent decides nothing, writes to no one and changes nothing.
