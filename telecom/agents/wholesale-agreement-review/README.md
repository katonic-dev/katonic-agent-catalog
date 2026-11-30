# Wholesale Agreement Review

Sets a roaming, interconnect or wholesale access agreement that a partner operator sent for review against Larkstone's standard terms for that kind of agreement, on each of the nine points of the review checklist, with the agreement's words and the standard's beside each other, and prepares the review for the wholesale manager and the legal team. It accepts and rejects no clause and proposes no wording.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the wholesale team's contract system when a partner's agreement is sent for review. Staff can also start it from Work Room, Automations |
| How people meet it | No desk: the result goes to the wholesale manager and the legal team |
| Reads from | The operator's wholesale system: the agreement with its clauses and schedules, the review checklist, and the standard terms |
| Changes | Saves a draft review. The draft changes no status and sends nothing to the partner |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the agreement, the review checklist and the standard terms, every time. One read gives the agreement whole: every clause with the figures its record carries, the schedules on file with their numbered paragraphs, and each schedule a clause refers to that is not on file. The checklist names the clause of the standard that covers each point.
- Writes one row for each of the nine points, in the checklist's order: the parts of the agreement that address the point with their own words and figures, and the standard's clause with its words and figures.
- Marks each row: same in substance, differs, missing, disagree, not on file, or neither text addresses it. Words that differ and say the same, with the same figures, are the same in substance and are not listed as a difference.
- Where a clause refers to a schedule that is not on file, says so in the system's sentence and guesses nothing about what the schedule holds.
- Where two parts of the agreement say different things, such as a clause and a schedule paragraph with two payment periods, gives both and chooses neither.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no difference found; with points that differ; or with a part of the agreement not on file.

## What it does not do

- Accept or reject a clause or the agreement, or record the wholesale manager's decision. The wholesale manager and the legal team decide every point.
- Write or propose a clause, or any wording of its own.
- Say whether a difference is acceptable, which of two terms is larger or better, or what a difference would cost.
- Guess what a schedule that is not on file holds.
- Guarantee the same reading on every run. Which part of the agreement addresses a point, and whether words that differ say the same, rest on a model; code holds every reference, quote, figure and silence to the records. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the one model step.
- The operator's wholesale system, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- Whatever calls the published workflow when an agreement is sent for review: the wholesale team's contract system, or a person in Work Room, Automations.
- For the try with documents only: the standard terms and the checklist from [`../../library/wholesale/`](../../library/wholesale/README.md) in a knowledge source.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the model step and the code apply. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `AGR-5301`: Tessaly Mobile's roaming agreement. Clause 2 rewords the standard's term and notice, and is the same in substance. Clause 6 gives 60 days to pay against the standard's 30; no clause caps liability; clause 9 has Larkstone bear every loss from fraud; clause 11 refers to a Schedule C that is not on file; and neither text speaks of new ownership. Proposal: with a part of the agreement not on file.
- `AGR-5302`: Corran Networks' interconnect agreement. Three clauses are worded differently and say the same. Nine rows the same in substance. Proposal: no difference found.
- `AGR-5303`: Vale and Hythe Fibre's wholesale access agreement. Clause 5 and Schedule 1 paragraph 4 give 30 and 45 days to pay: both are given, marked disagree. The notice to end and the cap on liability differ, and the clause on new ownership is missing. Proposal: with points that differ.
- `AGR-5399`: the system holds no such agreement. Nothing is saved.

Everyone and everything in the invented operator is invented, the partner operators included.

## Also tried with documents

Not yet run. The documents exist in [`../../library/wholesale/`](../../library/wholesale/README.md): the three standard terms and the checklist for a knowledge source, and AGR-5301 for an upload. [`workflow/README.md`](workflow/README.md) says what the try asks for and what to look at. The result is to be recorded in the agent's State as it comes out, pass or not.

## Where it stops for a person

The wholesale manager and the legal team read the review and decide every point, and any wording. The wholesale manager records the decision on the agreement. The agent decides nothing and changes nothing.
