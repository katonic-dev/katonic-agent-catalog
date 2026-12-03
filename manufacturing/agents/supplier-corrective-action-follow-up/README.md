# Supplier Corrective Action Follow-Up

For one supplier, sets out from the company's QMS where each corrective action request stands: overdue, with the working days since the response was due; awaiting response, with the working days left; answered but not verified; closed in the last 90 days; or a request with no due date recorded, which cannot be told. Each against the rules SC-1 to SC-6. So the supplier quality engineer starts the week from one list of what to chase and what to verify. It sends nothing to a supplier, accepts no answer and closes no request.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The weekly clock, once for each supplier with a request listed, or a supplier quality engineer starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's QMS: the system's row for each corrective action request of the supplier, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft follow-up. The draft sends nothing to the supplier and leaves every request as it was |

## What it does

- Reads the supplier's requests, every time. One read gives one row for each request that is open or closed in the 90 days before the company date, the headline, who decides and the proposal the rules give.
- Writes one row for each request in the system's order, with the system's sentence and its standing as the mark: overdue, awaiting response, answered not verified, closed or cannot tell.
- Gives the working days overdue, or left, as the system counts them, and treats a request due on the company date as not yet overdue.
- Quotes the problem and the supplier's response as recorded, and judges neither.
- Saves the follow-up as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: chase the overdue responses; verify the answered requests; cannot tell, due dates missing; or nothing to follow up.

## What it does not do

- Send a reminder, a request or a letter to a supplier.
- Accept or reject a supplier's answer, record an effectiveness check or close a request.
- Work out a due date or a count of working days of its own.
- Rate or rank a supplier.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the QMS's fields and sentences.
- The company's QMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft supplier follow-up. For the supplier quality engineer. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Supplier Corrective Action Follow-Up".
- **The form.** One field, "Supplier": the supplier's id.
- **What else starts it.** A clock. Each Monday at 07:00 the workflow starts once for each supplier the QMS lists with a corrective action request, each start carrying the supplier's id. On 30 Nov 2026 those are SUP-3101 to SUP-3105.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `SUP-3101`: Corrowdale Castings: SCA-8501 closed on 10 Nov 2026, SCA-8502 awaiting response. SCA-8512, closed 120 days before, is not listed. Proposal: nothing to follow up.
- `SUP-3102`: Pellbrook Bearings: SCA-8503 was due on 24 Nov 2026 and is overdue by 4 working days. Proposal: chase the overdue responses.
- `SUP-3103`: Harrowgate Seal Works: SCA-8505 answered on 18 Nov 2026 with no effectiveness check recorded. Proposal: verify the answered requests.
- `SUP-3104`: Ilvane Fasteners: SCA-8507 has no response due date recorded, so it cannot be told. Proposal: cannot tell, due dates missing.
- `SUP-3105`: Quarrendon Impellers: SCA-8509 overdue, SCA-8510 answered not verified, SCA-8511 due on 30 Nov 2026 and not yet overdue. Proposal: chase the overdue responses.
- `SUP-3199`: the system holds no such supplier. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The supplier quality engineer decides what to send to each supplier, whether to accept an answer, and when to verify it and close the request. The agent decides nothing, sends nothing and changes nothing.
