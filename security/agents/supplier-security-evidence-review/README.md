# Supplier Security Evidence Review

Reviews the security evidence a supplier sent, so that the security assurance lead asks the right questions: whether the assurance report's period, the certificate and the penetration test are current on the day of the review; the service the company buys that a model finds excluded from the report's scope; the control area of any exception the auditor noted; and one standard follow-up question for each, each in the sentence of the company's security assurance system. It never writes to a supplier or accepts its evidence.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security assurance, when a supplier's security evidence arrives |
| How people meet it | Work Room, Automations, with the form; the security assurance lead reads the result |
| Reads from | The company's security assurance system: a supplier evidence set's question (the report's scope, the auditor's exceptions, the services bought and the control areas), then the set with the model's picks measured, every period checked and the follow-up questions written, in two reads |
| Changes | Saves a draft supplier evidence memo. The evidence set is unchanged; nothing is sent to the supplier and no evidence is accepted. |

## What it does

- Reads the evidence set's question, every time: the report's scope and the auditor's exceptions, and two closed lists.
- Has a model pick the service the scope excludes and the control area of any exception, each with the words of the report it rests on. The model writes nothing else.
- Reads the set with the picks measured, and writes one row for each rule, SE-SE-1 to SE-SE-6, with the system's sentence and its standing as the mark.
- Checks the report's period and the test against 365 days, with exactly 365 days still current, and the certificate against the day it is valid to.
- Gives one standard follow-up question for each out-of-date period, gap, exclusion and exception.
- Saves the supplier evidence memo as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Write to the supplier or send a question.
- Accept or reject the supplier's evidence, or rate the supplier.
- Add a question the system did not write.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the security assurance system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's security assurance system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Supplier evidence memo. For the security assurance lead. Not sent.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Supplier Security Evidence Review".
- **The form.** One field, "Supplier evidence set": the supplier evidence set's id.
- **What else starts it.** A webhook. When a supplier's security evidence arrives, the arrival `supplier-evidence-received` calls the workflow's webhook with the supplier evidence set's id. On the simulated company, `POST /admin/simulate/supplier-evidence-received` makes one arrive, numbered from `SESE-9791`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SESE-9701`: A hosting supplier with current evidence, whose report leaves out the backup service. Proposal: for the security assurance lead, send the follow-up questions to the supplier before the review is closed.
- `SESE-9702`: A payroll supplier whose report ended exactly 365 days before, with a lapsed certificate and a late-leaver exception. Proposal: for the security assurance lead, send the follow-up questions to the supplier before the review is closed.
- `SESE-9703`: A print supplier with a current report, certificate and test, and no exclusion or exception. Proposal: for the security assurance lead, record the supplier's evidence as complete, or change the memo.
- `SESE-9704`: A courier whose report ended 366 days before, with two high test findings still open. Proposal: for the security assurance lead, send the follow-up questions to the supplier before the review is closed.
- `SESE-9699`: the system holds no such supplier evidence set. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The security assurance lead reads the memo against the report, sends the follow-up questions and decides whether the evidence is accepted. The agent decides nothing, writes to no one and changes nothing.
