# Baggage Claim Assessment

Assesses one baggage claim against the airline's passenger charter, for the baggage claims officer: rule by rule, from the booking, the flight and the bag's tracing record.

| | |
|---|---|
| Type and form | Workflow, started by a claim that is received |
| What starts it | A baggage claim being received, or a baggage claims officer asking for one claim |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's passenger system: one read of the claim with the bag's tracing record and every rule measured |
| Changes | Saves a draft baggage assessment on the claim. It pays nothing and changes no claim |

## What it does

- Reads the claim with its items, the booking's checked bags, the flight's arrival and the bag's tracing record.
- Gives one row for each rule BG-1 to BG-5: on the booking, agrees with tracing, reported in time, receipts, within the limit.
- Shows where the claim and the tracing record differ, such as a bag claimed as lost that was delivered, and decides neither.
- Takes a value exactly on its limit as meeting the rule: a report on the last day, exactly USD 1,800.
- Saves the assessment as a draft and proposes supported, not supported, differing records or that the records do not settle it.

## What it does not do

- Pay, approve or refuse a claim, or promise an amount to a passenger.
- Read the claimant's own words for a rule, or judge them.
- Trace a bag or change its tracing record.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the passenger system's fields and sentences.
- The company's passenger system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft baggage assessment. For the baggage claims officer. Not paid.", a five-column table (the first column is # and the fifth is called Mark) with one row for each baggage rule, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Baggage Claim Assessment".
- **The form.** One field, "Baggage claim": the claim's id, such as BGC-0000.
- **What else starts it.** A baggage claim that is received starts it: the passenger system's arrival `baggage-claim` names the new claim.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `BGC-5201`: a delayed bag, every rule met; supported as claimed.
- `BGC-5202`: claimed as lost and delivered by the tracing record; the claim and the tracing record differ.
- `BGC-5203`: no receipts for the dearer items, BG-4 not met; not supported as claimed.
- `BGC-5204`: USD 2,140 claimed, above the limit, BG-5 not met; not supported as claimed.
- `BGC-5205`: damage reported 9 days after arrival, BG-3 not met; not supported as claimed.
- `BGC-5206`: no tracing record, BG-2 and BG-3 cannot tell; the records do not settle it.
- `BGC-5299`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The baggage claims officer decides every claim and any payment, settles a claim that differs from the tracing record, and has a bag with no tracing record traced.
