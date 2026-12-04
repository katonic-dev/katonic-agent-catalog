# Student Data Return Check

Reads a school's slice of the statutory student data return, as the records system extracts it, so that the data returns officer sees every record to correct before the return is submitted: each field with no value, each code not on its list, each programme or year that does not hold, each study load out of range and each fee status that does not agree with the domicile, with the field, the rule and the sentence of the university's records system. It never submits the return or edits a record.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The data returns officer, for a school's slice of the return |
| How people meet it | Work Room, Automations, with the form; the data returns officer reads the result |
| Reads from | The university's records system: the return check as held, the records as extracted, the code lists and the system's measure of each record, in one read |
| Changes | Saves a draft student data return check. The return is not submitted and no record is edited. |

## What it does

- Reads the return check, every time. One read gives the check as held (the return, the school and its records) and what the system worked out: one standing and one sentence for each record.
- Writes one row for each record, in the check's order, with the system's sentence and its standing as the mark: passes, fails or warning.
- Names every field that fails and the rule it fails.
- Lists every warning with the reason it needs.
- Saves the student data return check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the data returns officer.

## What it does not do

- Submit the return, or edit a record.
- Correct a value, or guess the right one.
- Judge a student.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft student data return check. For the data returns officer. Not submitted.", a five-column table (#, Record, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Student Data Return Check".
- **The form.** One field, "Return check": the return check's id.
- **What else starts it.** A call. The data returns officer calls the workflow's API with the return check's id. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `DRT-7601`: Three records, one at exactly 120 credits: every record passes. Proposal: for the data returns officer, every record passes.
- `DRT-7602`: An entry qualification with no value, and a domicile code not on the list. Proposal: for the data returns officer, records that fail.
- `DRT-7603`: A year 4 on a three-year programme, and a programme the system does not hold. Proposal: for the data returns officer, records that fail.
- `DRT-7604`: 140 credits full time is a warning; 100 credits part time fails. Proposal: for the data returns officer, records that fail.
- `DRT-7605`: An overseas domicile with the home fee status: fails DVR-5. Proposal: for the data returns officer, records that fail.
- `DRT-7699`: the system holds no such return check. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The data returns officer decides how each failure is corrected at its source, has the school give a reason for each warning, and submits the return. The agent decides nothing and writes to no one.
