# Warranty Claim Assessment

For a warranty claim, sets out from the company's QMS what the warranty administrator needs first: whether the failure falls in the unit's two-year warranty from shipping, whether the claim was made within 30 days of the failure, whether the unit's commissioning is recorded, and any non-conformance report on the component lots it was built from, against the rules WC-1 to WC-5. It accepts or rejects no claim, names no cause and sends nothing to the customer.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A warranty claim being received, or a warranty administrator starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the claim as held, and the system's row for the warranty, the claim, the commissioning and the non-conformances, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft warranty assessment. The draft accepts or rejects no claim and sends nothing to the customer |

## What it does

- Reads the claim, every time. One read gives the claim as held and what the QMS worked out: the warranty, the claim, the commissioning and the non-conformances, the headline, who decides and the proposal the rules give.
- Writes one row for each in the system's order, with the system's sentence and its standing as the mark: in warranty, out of warranty, in time, late, recorded, cannot tell, linked or none.
- Treats a failure on the warranty's last day as in warranty, and a claim made exactly 30 days after the failure as in time, as the system does.
- Gives each non-conformance report on the unit's component lots as the system lists it, and draws no conclusion from it.
- Says that the installation cannot be told where no commissioning is recorded.
- Saves the assessment as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: out of warranty; claim made late; cannot tell, commissioning not recorded; in warranty, with a non-conformance on the build; or in warranty.

## What it does not do

- Accept, reject or settle a claim, or promise a repair, a replacement or a refund.
- Write to the customer.
- Name a cause of the failure, or say that a non-conformance caused it.
- Work out a date or a count of days of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft warranty assessment. For the warranty administrator. Not a decision on the claim.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Warranty Claim Assessment".
- **The form.** One field, "Warranty claim": the claim's id.
- **What else starts it.** A webhook. When a warranty claim is received, the arrival `warranty-claim-received` calls the workflow's webhook with the claim's id. On the simulated company, `POST /admin/simulate/warranty-claim-received` makes one arrive, numbered from `WCL-9170`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `WCL-9101`: A CP-40 pump of Marlow Reach Water with a leaking seal, claimed exactly 30 days after the failure, which is in time; commissioned, and no report on its build. Proposal: in warranty.
- `WCL-9102`: A CP-65 pump shipped 25 Nov 2024 failed on 26 Nov 2026, the day after its warranty ran out. Proposal: out of warranty.
- `WCL-9103`: A GV-50 gate valve claimed 36 days after it failed. Proposal: claim made late.
- `WCL-9104`: A cracked CP-40 housing failed on the last day of its warranty, which counts; NCR-8112 is held on the housing lot it was built from. Proposal: in warranty, with a non-conformance on the build.
- `WCL-9105`: A CP-40 pump with the impeller rubbing and no commissioning recorded, so its installation cannot be told. Proposal: cannot tell, commissioning not recorded.
- `WCL-9199`: the system holds no such warranty claim. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The warranty administrator decides whether the claim is accepted and what the customer is told. The agent decides nothing, sends nothing and changes nothing.
