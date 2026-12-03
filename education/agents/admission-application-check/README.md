# Admission Application Check

Checks an application for the next intake against the programme's entry requirements ER-1 to ER-7, one row for each requirement, so that the admissions tutor decides from a complete picture: the qualification converted to points out of 100 by the table of qualifications, the required subject, the English language test, the three documents, the age on the start date, the closing date and the portfolio, each with the sentence of the university's admissions system. It lists what is met, not met and missing. It makes no offer and rejects nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An application being received, or handed to the admissions office |
| How people meet it | Work Room, Automations, with the form; the admissions office reads the result |
| Reads from | The university's admissions system: the application as received, and the programme's entry figures, the intake's dates and the system's measure of each requirement, in one read |
| Changes | Saves a draft application check. The application and its status are unchanged; no offer is made and nothing is rejected. |

## What it does

- Reads the application, every time. One read gives the application as received (the applicant, the programme, the qualification and where it was taken, the results, the English language test, the documents, the portfolio, the received date) and what the system worked out: one standing and one sentence for each requirement.
- Writes one row for each requirement, ER-1 to ER-7, with the system's sentence and its standing as the mark: met, not met, missing, rules silent or does not apply. It works out no points, no age and no date.
- Marks a result, a score or an age exactly on its limit as met, and an application received on the closing date as in time, with the system's sentence that says so.
- Marks a qualification the table does not list as rules silent, and never as met or not met.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the admissions tutor, or first the admissions officer.

## What it does not do

- Make an offer, conditional or unconditional, or reject an application.
- Write to the applicant or ask for a document.
- Convert a qualification the table does not list, or judge a personal statement or a reference.
- Work out points, an age, a date or a count of days of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the admissions system's fields and sentences.
- The university's admissions system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft application check. For the admissions tutor. Not issued.", a five-column table (#, Requirement, What the application shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Admission Application Check".
- **The form.** One field, "Application": the application's id.
- **What else starts it.** A webhook. When an application is received, the arrival `application-received` calls the workflow's webhook with the application's id. On the simulated university, `POST /admin/simulate/application-received` makes one arrive, numbered from `APP-5170`, received on the university date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `APP-5101`: BSc Computer Science. Every requirement met; Mathematics at 70 is exactly on the minimum and meets it. Proposal: for the admissions tutor, every requirement met.
- `APP-5102`: BEng Civil Engineering. Mathematics at 64 against 70: ER-2 not met. Proposal: for the admissions tutor, a requirement not met.
- `APP-5103`: MSc Data Analytics, a degree taken in Calloran: no English language test certificate and no reference, ER-3 and ER-4 missing. Proposal: for the admissions officer, ask the applicant for what is missing.
- `APP-5104`: BA History with a Tessaly Leaving Award, which the table does not list: ER-1 rules silent; the English test score of 6.0 is exactly on the minimum. Proposal: for the admissions officer, the rules do not cover it.
- `APP-5105`: BA Fine Art, received 2 days after the early closing date: ER-6 not met; the applicant turns 17 on the start date, ER-5 met. Proposal: for the admissions tutor, a requirement not met.
- `APP-5199`: the system holds no such application. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The admissions tutor decides whether to make an offer. The admissions officer decides how a qualification the table does not list is assessed and whether to ask the applicant for what is missing. The agent decides nothing, writes to no one and changes nothing.
