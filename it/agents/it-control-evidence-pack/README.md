# IT Control Evidence Pack

Reads an evidence request, the IT controls an auditor asks to see shown for a period, and prepares the pack, one row for each control, so that the IT compliance lead decides what is submitted from a complete picture: the records that show each item the request lists, with their dates and who signed them, and each gap, an item with no record, a record dated outside the period or a record nobody signed, each with the sentence of the company's service desk system. It submits nothing, writes no record and signs none.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when an auditor's evidence request is raised |
| How people meet it | Work Room, Automations, with the form; the IT compliance lead reads the result |
| Reads from | The company's service desk system: the evidence request as raised, the control list and the evidence records, with the pack the system worked out, in one read |
| Changes | Saves a draft control evidence pack. The request and the evidence records are unchanged; nothing is submitted, no record is written or signed and no one is told. |

## What it does

- Reads the evidence request, every time. One read gives the request as raised (who asks, the period, and the controls with the items each must show) and what the system worked out: the controls evidenced, the gaps, and one standing and one sentence for each control.
- Writes one row for each control the request lists, with the system's sentence and its standing as the mark: evidence complete, gap or rules silent. It adds no record and works out no date of its own.
- Names each record that shows an item, with its date and who signed it.
- Counts a record dated on the first or the last day of the period, with the system's sentence that says so.
- Marks an item with no record, a record dated outside the period and a record nobody signed as gaps, and says which.
- Marks a control with no item to show as a case the rules hold nothing for.
- Saves the control evidence pack as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Submit a pack to an auditor.
- Write, change or sign an evidence record.
- Fill a gap with a record of another item or from outside the period.
- Say whether a control worked.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the service desk system's fields and sentences.
- The company's service desk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft control evidence pack. For the IT compliance lead. Not issued.", a five-column table (#, Control, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Control Evidence Pack".
- **The form.** One field, "Evidence request": the evidence request's id.
- **What else starts it.** A webhook. When the service desk system raises an auditor's evidence request, the arrival `evidence-request` calls the workflow's webhook with the evidence request's id. On the simulated company, `POST /admin/simulate/evidence-request` makes one arrive, numbered from `EVP-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `EVP-8601`: Internal audit's request for the access reviews and the restore tests, with one restore test dated on the last day of the period: every control evidenced. Proposal: for the IT compliance lead, ready to submit.
- `EVP-8602`: The external auditor's sample of three changes, where one approval is not on file: a gap. Proposal: for the IT compliance lead, not ready to submit until each gap is closed.
- `EVP-8603`: Two restore tests, one dated on the first day of the period and one the day after it ended: a gap. Proposal: for the IT compliance lead, not ready to submit until each gap is closed.
- `EVP-8604`: Two change approvals, one of them with no signer: a gap. Proposal: for the IT compliance lead, not ready to submit until each gap is closed.
- `EVP-8605`: A request that asks for the leavers control in a period when nobody left: rules silent. Proposal: for the IT manager, the rules do not cover a control.
- `EVP-8699`: the system holds no such evidence request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The IT compliance lead decides what is submitted, and a pack with a gap is not submitted until the gap is closed. The IT manager decides where the evidence rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
