# Passenger Compensation Eligibility Check

Checks one passenger compensation claim against the airline's passenger charter, for the claims officer: rule by rule, from the booking and the flight as the systems hold them.

| | |
|---|---|
| Type and form | Workflow, started by a claim that is received |
| What starts it | A compensation claim being received, or a claims officer asking for one claim |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's passenger system: one read of the claim with every rule of the charter measured |
| Changes | Saves a draft compensation assessment on the claim. It pays nothing and changes no claim |

## What it does

- Reads the claim with its booking and the flight as operations control recorded it.
- Gives one row for each rule CE-1 to CE-6: on the booking, claimed in time, delay or cancellation, cause within the airline's control, not paid before, amount by distance.
- Takes a value exactly on its limit as meeting the rule: a claim on the 60th day, a flight exactly 180 minutes late.
- Gives the amount by distance band for each passenger and in all, only when every other rule is met.
- Saves the assessment as a draft and proposes eligible, not eligible or that the records do not settle it.

## What it does not do

- Pay, approve or refuse a claim, or promise an amount to a passenger.
- Read the claimant's own words for a rule, or judge them.
- Name a cause the operations record does not show.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the passenger system's fields and sentences.
- The company's passenger system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft compensation assessment. For the claims officer. Not paid.", a five-column table (the first column is # and the fifth is called Mark) with one row for each rule of the charter, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Passenger Compensation Eligibility Check".
- **The form.** One field, "Compensation claim": the claim's id, such as CMC-0000.
- **What else starts it.** A compensation claim that is received starts it: the passenger system's arrival `compensation-claim` names the new claim.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `CMC-5101`: every rule met, USD 750 for three passengers; eligible as assessed.
- `CMC-5102`: exactly 180 minutes late, met on the limit; eligible as assessed.
- `CMC-5103`: cancelled for weather, CE-4 not met; not eligible as assessed.
- `CMC-5104`: received 73 days after the flight, CE-2 not met; not eligible as assessed.
- `CMC-5105`: the flight is not on the booking, CE-1 not met; not eligible as assessed.
- `CMC-5106`: no cause recorded, CE-4 cannot tell and no amount; the records do not settle it.
- `CMC-5107`: already paid on the booking, CE-5 not met; not eligible as assessed.
- `CMC-5199`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The claims officer decides every claim and any payment. A rule marked cannot tell has a record missing or names nothing that applies, and the claims officer has it completed.
