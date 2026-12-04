# Transfer Credit Evaluation Pack

Reads a transfer credit request, its incoming transcript course by course, against the university's articulation table and the credit rules TCE-1 to TCE-6, so that the registrar sees every proposal at once: the module each course is proposed to match with the articulation entry behind it, each course not proposed with the rule it fails, each course the table does not list, each course that cannot be judged, and the credit proposed against the limit of 120. It awards no credit.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The admissions office, when a transfer credit request is received, or the registrar |
| How people meet it | Work Room, Automations, with the form; the registrar reads the result |
| Reads from | The university's admissions system: the request as held, the articulation table and the system's measure of each course and of the limit, in one read |
| Changes | Saves a draft transfer credit evaluation. The request is unchanged; no credit is awarded and no application is changed. |

## What it does

- Reads the transfer credit request, every time. One read gives the request as held (the applicant, the programme, the institution and each course with its credits, grade and date) and what the system worked out: one standing and one sentence for each course, and one for the credit limit.
- Writes one row for each course, in the transcript's order, and a last row for TCE-5, with the system's sentence and its standing as the mark: proposed match, not met, not in the table, cannot tell, rules silent, within the limit or over the limit.
- Names each course the table does not list as not in the table, and leaves it unmatched for the registrar.
- Marks a course graded pass or fail, which the table says nothing of, as rules silent, and a course without a grade as cannot tell.
- Saves the transfer credit evaluation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the registrar.

## What it does not do

- Award credit, change an application or write to an applicant.
- Match a course the articulation table does not list.
- Guess a grade the transcript does not give, or judge a pass or fail grade.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the admissions system's fields and sentences.
- The university's admissions system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft transfer credit evaluation. For the registrar. Not issued.", a five-column table (#, Course or rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Transfer Credit Evaluation Pack".
- **The form.** One field, "Transfer credit request": the transfer credit request's id.
- **What else starts it.** A call. The admissions office calls the workflow's API with the request's id when a transfer credit request is received. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `TCR-6201`: Three courses from Brackwater College, each paired with a module; one grade exactly on the minimum; 60 credits, within the limit. Proposal: for the registrar, every course has a proposed match.
- `TCR-6202`: TIT 205 graded 58 against a minimum of 65: not met. TIT 220 is not in the table. Proposal: for the registrar, matches proposed with courses left unmatched.
- `TCR-6203`: TIT 210 has no grade on the transcript: cannot tell. Proposal: for the registrar, a course to complete before it is judged.
- `TCR-6204`: BWC 120 is graded pass, which the table says nothing of: rules silent. Proposal: for the registrar, the rules do not cover a course.
- `TCR-6205`: Six courses all proposed, 160 credits: TCE-5 over the limit by 40. Proposal: for the registrar, credit over the limit.
- `TCR-6299`: the system holds no such transfer credit request. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The registrar decides every award of credit, judges each course left unmatched, gets a missing grade from the sending institution and decides a course graded in a way the table says nothing of. The agent decides nothing and writes to no one.
