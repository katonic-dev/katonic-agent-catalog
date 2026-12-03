# Leaver Access and Asset Checklist

Reads one leaver record, IT's record of HR's notice of a leaver, and lists every item of the leaver with a mark, so that the identity administrator acts from a complete picture: each account, each service account the leaver owns, each device, each seat and the mailbox, marked done, to do, overdue or rules silent, each with the sentence of the company's identity system and the day it is due. It disables nothing and takes nothing back.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The identity system, when HR's notice of a leaver arrives |
| How people meet it | Work Room, Automations, with the form; the identity administrator reads the result |
| Reads from | The company's identity system: the leaver record as received, and every account, device and seat of the leaver and the mailbox with the system's measure, in one read |
| Changes | Saves a draft leaver checklist. The leaver record, the accounts, the devices and the seats are unchanged; nothing is disabled or taken back. |

## What it does

- Reads the leaver record, every time. One read gives the record as received (the leaver, the last working day, when the notice came, where the mailbox is kept, the seats already taken back) and what the system worked out: the facts, the day devices are due back, and one standing and one sentence for each item.
- Writes one row for each item in the system's order (the accounts, the accounts the leaver owns, the devices, the seats, the mailbox) with the system's sentence and its standing as the mark: done, to do, overdue or rules silent. It works out no date.
- Marks an account still enabled after the last working day, a device not returned within the 5 working days and a mailbox not yet under the line manager as overdue.
- Marks a service account the leaver owns as a case the rules hold nothing for.
- Saves the leaver checklist as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Disable an account, or take a device or a seat back.
- Move or remove a mailbox.
- Name an owner for a service account.
- Weigh why a person leaves, or work out a date of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the identity system's fields and sentences.
- The company's identity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft leaver checklist. For the identity administrator. Not issued.", a five-column table (#, Item, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Leaver Access and Asset Checklist".
- **The form.** One field, "Leaver record": the leaver record's id.
- **What else starts it.** A webhook. When HR's notice of a leaver arrives in the identity system, the arrival `leaver-notice` calls the workflow's webhook with the leaver record's id. On the simulated company, `POST /admin/simulate/leaver-notice` makes one arrive, numbered from `OFB-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `OFB-6201`: A leaver who owns the service planning export account: the rules hold nothing on who owns it next, so it is named to settle first. Proposal: for the IT manager, the rules do not cover an item.
- `OFB-6202`: A leaver gone ten days: account disabled, laptop and phone returned, mailbox under the line manager, but the tablet was due back by 27 Nov 2026 and is not returned. Proposal: for the identity administrator, act on the overdue items first.
- `OFB-6203`: A leaver whose last working day, 27 Nov 2026, has passed with the account still enabled and the mailbox not moved: both overdue; the scanner is due back by 4 Dec 2026. Proposal: for the identity administrator, act on the overdue items first.
- `OFB-6204`: A leaver whose last working day is 8 Jan 2027: every item to do, with the day each is due. Proposal: for the identity administrator, the items to do by their dates.
- `OFB-6205`: The end of a fixed term on 11 Dec 2026 with no company device: the account, the seat and the mailbox to do. Proposal: for the identity administrator, the items to do by their dates.
- `OFB-6206`: A leaver gone twelve days with the account disabled, the laptop returned, the seat taken back and the mailbox under the line manager: every item done. Proposal: for the identity administrator, every item done.
- `OFB-6299`: the system holds no such leaver record. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The identity administrator decides on the accounts and the mailbox, and the IT asset manager on the devices and seats. The IT manager decides where the leaver rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
