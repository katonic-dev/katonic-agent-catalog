# Cloud Cost Showback Report

Reads the monthly showback run of a cloud account and prepares the allocation of the month's bill, one row for each line, so that the IT finance manager signs off a complete report: each cost centre with the cost of its resources, its share of the account's shared charges and its manager; the cost of resources with no cost centre tag on a line of its own, marked where it is above 5 percent of the bill; a cost whose tag names no cost centre; and a cost the rules hold nothing for, each with the sentence of the company's cloud system. The lines add up to the bill. It signs nothing off, changes no tag and moves no cost.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The cloud system, when the monthly showback run of a cloud account is made |
| How people meet it | Work Room, Automations, with the form; the IT finance manager reads the result |
| Reads from | The company's cloud system: the showback run as made, the provider's bill lines of the month, the tags of the resources and the cost centres of the register, with the allocation the system worked out, in one read |
| Changes | Saves a draft showback report. The run, the bill and the tags are unchanged; nothing is signed off, no cost is moved and no one is told. |

## What it does

- Reads the showback run, every time. One read gives the run as made (the cloud account, the month and its bill lines) and what the system worked out: the bill, what goes to cost centres, the shared charges, the untagged cost, and one standing and one sentence for each line of the allocation.
- Writes one row for each line of the allocation, the cost centres first, with the system's sentence and its standing as the mark: allocated, untagged, untagged above the limit, tag not valid or rules silent. It works out no amount, share or percent of its own.
- Gives each cost centre its share of the account's shared charges, in proportion to its cost, rounded down to the cent, with the cents left over on the largest line, as the system worked it out.
- Shows the cost of resources with no cost centre tag on a line of its own, and marks it where it is more than 5 percent of the bill.
- Marks a cost whose tag names no cost centre of the register as tag not valid, on a line of its own.
- Marks a cost billed for a resource that is not on record as a case the rules hold nothing for.
- Saves the showback report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Sign the report off.
- Change a tag, or tag a resource.
- Move a cost from one line to another, or spread untagged cost over the cost centres.
- Send the report to a cost centre's manager.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the cloud system's fields and sentences.
- The company's cloud system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft showback report. For the IT finance manager. Not issued.", a five-column table (#, Line, What the bill shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Cloud Cost Showback Report".
- **The form.** One field, "Showback run": the showback run's id.
- **What else starts it.** A webhook. When the cloud system makes the monthly showback run of a cloud account, the arrival `showback-run` calls the workflow's webhook with the showback run's id. On the simulated company, `POST /admin/simulate/showback-run` makes one arrive, numbered from `CSB-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CSB-8801`: The production account, with a support plan of USD 100.00 shared among three cost centres and 2 cents left over: ready to sign off. Proposal: for the IT finance manager, ready to sign off.
- `CSB-8802`: The staging account two months back, with untagged cost of exactly 5 percent of the bill: within the limit. Proposal: for the IT finance manager, ready to sign off.
- `CSB-8803`: The staging account for the last full month, with untagged cost of 5.9 percent of the bill: above the limit. Proposal: for the IT finance manager, ready to sign off, with untagged cost above the limit for the owner of the account to tag.
- `CSB-8804`: The data platform account, where one database is tagged CC-140, which is not a cost centre: not ready to sign off. Proposal: for the IT finance manager, not ready to sign off until the tag that is not valid is put right.
- `CSB-8805`: The development account, with USD 61.30 billed for a resource that is no longer on record: rules silent. Proposal: for the IT manager, the rules do not cover a cost.
- `CSB-8899`: the system holds no such showback run. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The IT finance manager decides whether the report is signed off. The owner of the account tags the resources that carry no cost centre tag and puts right a tag that is not valid. The IT manager decides where the showback rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
