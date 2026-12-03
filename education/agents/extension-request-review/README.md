# Assessment Extension Request Review

Reads an extension request against the extension rules EX-1 to EX-6, one row for each rule, so that the extensions officer decides from a complete picture: whether the request was made by the deadline, whether the assessment is coursework or an examination, the days asked for against the most of 7, the grounds, the evidence the grounds need and any earlier extension on the same assessment, each with the sentence of the university's records system. It grants nothing and refuses nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The student portal, when a student submits an extension request |
| How people meet it | Work Room, Automations, with the form; the extensions officer reads the result |
| Reads from | The university's records system: the extension request as made, and the assessment with its deadline and the system's measure of each rule, in one read |
| Changes | Saves a draft extension review. The extension request and its status are unchanged; nothing is granted or refused. |

## What it does

- Reads the extension request, every time. One read gives the request as made (the student, the assessment, the days asked for, the grounds, the evidence, when it was made) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, EX-1 to EX-6, with the system's sentence and its standing as the mark: met, not met, missing, rules silent or does not apply. It works out no date and no count of days.
- Marks a request made on the deadline day as in time, and a request for exactly 7 days as keeping to the most, with the system's sentence that says so.
- Marks grounds the rules do not list as rules silent, and never as met or not met.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the extensions officer.

## What it does not do

- Grant or refuse an extension, or set a new deadline.
- Write to the student or ask for evidence.
- Weigh grounds the rules do not list, or judge a medical note or any evidence.
- Work out a date or a count of days of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft extension review. For the extensions officer. Not issued.", a five-column table (#, Rule, What the request shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Assessment Extension Request Review".
- **The form.** One field, "Extension request": the extension request's id.
- **What else starts it.** A call. The student portal calls the workflow's API with the extension request's id when a student submits one. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `EXR-5401`: Marketing plan report. Made on the deadline day itself, for exactly 7 days, illness with a medical note: every rule met. Proposal: for the extensions officer, every rule met.
- `EXR-5402`: Programming project 2, bereavement with the notice, for 10 days: EX-3 not met, 3 days more than the most. Proposal: for the extensions officer, a rule not met.
- `EXR-5403`: Reflective practice essay, illness with no medical note: EX-5 missing. Proposal: for the extensions officer, ask the student for the evidence.
- `EXR-5404`: Financial Accounting examination: EX-2 not met, an examination is not extended under these rules. Proposal: for the extensions officer, a rule not met.
- `EXR-5405`: Source analysis essay, caring responsibilities, which the rules do not list: EX-4 rules silent, EX-5 does not apply. Proposal: for the extensions officer, the rules do not cover it.
- `EXR-5499`: the system holds no such extension request. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The extensions officer decides whether to grant the extension and for how long, how grounds the rules do not list are weighed and whether to ask the student for evidence. The agent decides nothing, writes to no one and changes nothing.
