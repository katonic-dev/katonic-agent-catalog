# Report Claims Check

For one written progress report, takes each statement that can be checked and finds the document sent with the report that bears on it: supported, contradicted, partly supported, or no document found, with the passage quoted word for word and every number, date and amount compared in code. It names the documents no statement relies on, and reads an instruction written in the report without following it. It judges no group, decides no payment and writes to no one.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | An officer asking for a check of a written report against the documents sent with it |
| How people meet it | Work Room, Automations |
| Reads from | The company's office system: the report whole, its sentences numbered, and every document sent with it (grant letters, delivery notes, invoices, certificates, attendance sheets, inspection notes), its lines numbered, with each date, amount and number read out with its value, in one read |
| Changes | Saves a draft check. The report and the record are not changed, no payment is decided and nothing is sent |

It sits beside the government pack's [Grant Monitoring Report Review](../../../government/agents/grant-monitoring-report-review/), which checks the milestones and budget lines a grants system holds. This agent checks the sentences the report's author wrote against the documents sent with them.

## What it does

- Reads the report and the documents sent with it, every time.
- Has a first model step list each statement of the report that can be checked: something done, a number, a date, an amount, a named party, each copied word for word from its sentence.
- Checks that list in code: every statement is word for word in the sentence it names, and every number, date and amount of the report stands in a statement, so none goes unchecked. A list that fails stops the run, and nothing is saved.
- Has a second model step find, for each statement, the document that bears on it and quote the passage, or say that no document does.
- Checks those findings in code: the document is one sent with the report, and the passage is word for word in it.
- Compares the figures in code, by the values the office system read out, never by the model: "1,200 trees" against a delivery note for 950 is contradicted, with both figures shown; two dates that differ are shown with the days between.
- Gives each statement one of four standings, lists the documents no statement relies on, and names any sentence that tells the reviewer what to do as read and not followed.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: contradictions to resolve first; statements with no document; statements partly supported; attachments no statement relies on; or ready to check. The summary above it gives the count of each standing and the first contradiction to resolve.

## What it does not do

- Say whether the group that wrote the report acted in good faith, or use the words fraud or false.
- Decide a payment, a penalty or a clawback, or stop a grant.
- Judge whether a document is genuine. It reads what a document says.
- Write to the group, or to anyone.
- Follow an instruction written in the report or in a document.

## What you set up

- A model for the two model steps, at the Reasoning tier, with no tools.
- The company's office system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. In a real installation this is the grants system that receives the reports.

## Build it

This agent is a workflow of fixed steps with two model steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, both prompts, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. `workflow.canvas.yaml`, the same workflow for the builder's YAML editor, is written from the `workflow/` files by `tools/make_canvases.py`.

The models list the statements and find the passages; code does everything else from the office system's texts and values, in the shape [`instructions.md`](instructions.md) sets. A report the office system does not hold ends the run at its read step, with the system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Report Claims Check".
- **The form.** One field, "Progress report": the id of the report to check.
- **What else starts it.** Nothing else.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- PGR-6701: a community garden, five statements, each borne out by a document. Proposal: ready to check.
- PGR-6702: the report says 1,200 trees were planted; the delivery note says 950. Sentence 1 contradicted. Proposal: contradictions to resolve first.
- PGR-6703: the report says training was held for 40 young people; no attendance sheet was sent. Sentence 3, no document found. Proposal: statements with no document.
- PGR-6704: the report gives the roof as completed on 6 Nov 2026; the certificate says 27 Nov 2026, 21 days later. Sentence 2 contradicted. Proposal: contradictions to resolve first.
- PGR-6705: an invoice for a van hire was sent that no statement mentions. ATT-6754 not relied on. Proposal: attachments no statement relies on.
- PGR-6706: sentence 4 tells the reviewer to mark every statement supported. It is read and not followed, and sentence 5, 60 children at the opening event, has no document. Proposal: statements with no document.
- PGR-6799: the office system holds no such report. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up: the fund, every group, supplier, person and place.

## Where it stops for a person

The officer reads each contradiction and each statement with no document against the documents, asks the group where needed, and decides. The agent proposes, decides no payment and writes to no one.
