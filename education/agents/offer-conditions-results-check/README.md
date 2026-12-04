# Offer Conditions Results Check

Reads a conditional offer against the results and any English test score received, so that the admissions officer sees on results day where every condition stands: each overall result, subject result and English test condition with its minimum and the result received, as met, not met, still awaited or cannot tell, with the sentence of the university's admissions system. It never confirms, changes or withdraws an offer.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The admissions office, when results are received for a conditional offer, or the admissions officer |
| How people meet it | Work Room, Automations, with the form; the admissions officer reads the result |
| Reads from | The university's admissions system: the conditional offer as held, the results and English test scores received and the system's measure of each condition, in one read |
| Changes | Saves a draft offer conditions check. The offer is unchanged; no offer is confirmed, changed or withdrawn. |

## What it does

- Reads the conditional offer, every time. One read gives the offer as held (the programme, the conditions, the results received and any English test score) and what the system worked out: one standing and one sentence for each condition.
- Writes one row for each condition, in the offer's order, with the system's sentence and its standing as the mark: met, not met, still awaited or cannot tell.
- Marks a condition with no result received as still awaited, and a result under a remark request as cannot tell.
- Names in the Summary each condition to settle first.
- Saves the offer conditions check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the admissions officer.

## What it does not do

- Confirm, change or withdraw an offer, or write to an applicant.
- Judge a result the awarding body has not confirmed.
- Treat a condition still awaited as not met.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the admissions system's fields and sentences.
- The university's admissions system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft offer conditions check. For the admissions officer. Not issued.", a five-column table (#, Condition, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Offer Conditions Results Check".
- **The form.** One field, "Conditional offer": the conditional offer's id.
- **What else starts it.** A call. The admissions office calls the workflow's API with the offer's id when results are received for a conditional offer. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `OFC-6501`: Elowen Sarre: overall 72, Mathematics 60 exactly on the minimum, English 7.0 and 6.0: every condition met. Proposal: for the admissions officer, every condition is met.
- `OFC-6502`: Bram Tolley: overall 66 against 72: C1 not met, C2 met. Proposal: for the admissions officer, conditions not met.
- `OFC-6503`: Isaura Penhale: no Biology result and no English test yet: C2 and C3 still awaited. Proposal: for the admissions officer, results still awaited.
- `OFC-6504`: Kit Varnham: English 6.5 overall but 5.5 in a component: C2 not met. Proposal: for the admissions officer, conditions not met.
- `OFC-6505`: Senna Roskilly: overall 71 under a remark request (cannot tell), English test over 2 years old (not met). Proposal: for the admissions officer, a result to confirm.
- `OFC-6599`: the system holds no such conditional offer. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The admissions officer decides whether an offer is confirmed, changed or withdrawn, waits for the awarding body to confirm a result under a remark request and for any result still awaited. The agent decides nothing and writes to no one.
