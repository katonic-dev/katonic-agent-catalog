# Scholarship Eligibility Assessment

Assesses a scholarship application against the award's criteria SC-1 to SC-7, one row for each criterion, so that the scholarships panel decides from a complete picture: the level of study, the mode of study, the fee status as the register holds it, the average mark for the last completed year, the household income on the income statement, the two statements and any other scholarship held for the same year, each with the sentence of the university's admissions system. It lists what is met, not met and missing. It awards nothing and refuses nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The scholarship portal, for each application once the award's closing date has passed |
| How people meet it | Work Room, Automations, with the form; the scholarships office reads the result |
| Reads from | The university's admissions system: the scholarship application as received, and the award, the student as the register holds them and the system's measure of each criterion, in one read |
| Changes | Saves a draft scholarship assessment. The scholarship application and its status are unchanged; nothing is awarded or refused. |

## What it does

- Reads the scholarship application, every time. One read gives the application as received (the student, the award, the average mark, the household income, the statements, the received date) and what the system worked out: one standing and one sentence for each criterion.
- Writes one row for each criterion, SC-1 to SC-7, with the system's sentence and its standing as the mark: met, not met, missing, rules silent or does not apply. It works out no mark, no income and no difference.
- Marks a mark or an income exactly on its limit as met, with the system's sentence that says so.
- Marks a case the criteria say nothing of, such as a part-time student, as rules silent, and never as met or not met.
- Saves the assessment as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the scholarships panel, or first the scholarships officer.

## What it does not do

- Award or refuse a scholarship, or rank applicants.
- Write to the student or ask for an income statement.
- Decide whether a part-time student may hold a full-time award, or judge a statement.
- Work out a mark, an income or a difference of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the admissions system's fields and sentences.
- The university's admissions system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft scholarship assessment. For the scholarships panel. Not issued.", a five-column table (#, Criterion, What the application shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Scholarship Eligibility Assessment".
- **The form.** One field, "Scholarship application": the scholarship application's id.
- **What else starts it.** A call. The scholarship portal calls the workflow's API with the scholarship application's id once the award's closing date has passed. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `SCA-5201`: Corrowdale Access Scholarship. Every criterion met; the household income of USD 32,000.00 is exactly on the threshold and meets it. Proposal: for the scholarships panel, every criterion met.
- `SCA-5202`: Corrowdale Access Scholarship; the student already holds the Corrowdale Merit Scholarship for 2027-28 (SCA-5190): SC-7 not met. Proposal: for the scholarships panel, a criterion not met.
- `SCA-5203`: Corrowdale Access Scholarship with no income statement: SC-5 missing. Proposal: for the scholarships officer, ask the student for what is missing.
- `SCA-5204`: Corrowdale Access Scholarship for a part-time student; the criteria say nothing of part-time study: SC-2 rules silent. Proposal: for the scholarships officer, the rules do not cover it.
- `SCA-5205`: Corrowdale Merit Scholarship with an average mark of 78 against 80: SC-4 not met; SC-3 and SC-5 do not apply. Proposal: for the scholarships panel, a criterion not met.
- `SCA-5299`: the system holds no such scholarship application. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The scholarships panel decides whether to award the scholarship. The scholarships officer decides how a case the criteria say nothing of is assessed and whether to ask the student for what is missing. The agent decides nothing, writes to no one and changes nothing.
