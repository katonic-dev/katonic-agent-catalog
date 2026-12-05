# Supplier Non-Conformance Notice Draft

When a non-conformance report caused by supplier material is raised, sets out from the records of the company's QMS the notice and corrective action request to the supplier: who it goes to, the supplier lot and goods receipt with the quantity affected, each measurement outside its specification, each cost recorded with the total, and the days to contain the stock and answer, each against the rules SN-1 to SN-5. So the supplier quality engineer sends one notice with its evidence. It sends nothing and charges no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A non-conformance report caused by supplier material being raised, or a supplier quality engineer starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the report as held, and the system's row for the supplier, the lot, the measurements, the cost and the request, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft supplier notice. The draft sends nothing |

## What it does

- Reads the report, every time. One read gives the report as held and what the QMS worked out for the company date: a row for the supplier, the lot, the measurements, the cost and the request, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each, with the system's sentence and its standing as the mark.
- Lists the evidence: the lot, the receipt, each measurement outside and each cost, with the total.
- Says what evidence is missing before the notice can go.
- Saves the notice as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: evidence missing before the notice; cannot tell, records missing; or notice ready to send.

## What it does not do

- Send a notice to a supplier.
- Charge a supplier.
- Change a non-conformance report.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft supplier non-conformance notice. For the supplier quality engineer. Nothing sent.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Supplier Non-Conformance Notice Draft".
- **The form.** One field, "Non-conformance report": the non-conformance report's id.
- **What else starts it.** A webhook. When a non-conformance report caused by supplier material is raised, the arrival `supplier-non-conformance-raised` calls the workflow's webhook with the report's id. On the simulated company, `POST /admin/simulate/supplier-non-conformance-raised` makes one arrive, numbered from `NCR-7870`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `NCR-7821`: thin impeller vanes from one supplier lot: the lot, the receipt, the measurement and two costs are all on record. Proposal: notice ready to send.
- `NCR-7822`: the second thin impeller has its evidence but no cost recorded yet. Proposal: evidence missing before the notice.
- `NCR-7823`: the CP-40 impeller report has its goods receipt but no supplier lot. Proposal: evidence missing before the notice.
- `NCR-7824`: an oversize bearing bore: the notice goes to the bearing supplier with sorting and return freight. Proposal: notice ready to send.
- `NCR-7899`: the system holds no such non-conformance report caused by supplier material. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The supplier quality engineer sends the notice and decides any charge. The agent decides nothing and changes nothing.
