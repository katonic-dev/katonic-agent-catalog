# Device Compliance Exception List

Reads a compliance scan of the plant's shared devices and lists each device it found with a mark, so that the IT compliance lead decides from a complete picture: in order where a valid exception holds, bring into compliance where a device is out of compliance with no exception on file, exception ended where the exception has ended, exception not valid where it was not approved by the IT compliance lead or runs more than 90 days, and rules silent where one exception follows another, each with the sentence of the company's assets system. It approves, renews and ends no exception and changes no device.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The assets system, when device management's weekly scan of a place's shared devices finishes |
| How people meet it | Work Room, Automations, with the form; the IT compliance lead reads the result |
| Reads from | The company's assets system: the compliance scan as run, and each device it found with the exception on file and the system's measure, in one read |
| Changes | Saves a draft compliance exception list. The scan, the devices and the exceptions are unchanged; no exception is approved, renewed or ended, no device is changed and no one is told. |

## What it does

- Reads the compliance scan, every time. One read gives the scan as run (the place, the day and the devices it found) and what the system worked out: the devices in order and to bring into compliance, the exceptions ended and not valid, and one standing and one sentence for each device.
- Writes one row for each device the scan found, in the scan's order, with the system's sentence, which names who keeps the device and the rule it fails, and its standing as the mark: in order, bring into compliance, exception ended, exception not valid or rules silent. It works out no count of its own.
- Marks a device that is not encrypted, not managed or has not checked in for more than 30 days, with no exception on file, as bring into compliance.
- Marks an exception that ended before the scan as exception ended, and one that ends on the day of the scan as still holding.
- Marks an exception approved by someone other than the IT compliance lead, or one that ends more than 90 days after it was approved, as exception not valid.
- Marks an exception that follows another for the same device as a case the rules hold nothing for.
- Saves the compliance exception list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Approve, renew or end an exception.
- Weigh the reason given for an exception.
- Change a device or bring it into compliance.
- Tell the person who keeps a device anything.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the assets system's fields and sentences.
- The company's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft compliance exception list. For the IT compliance lead. Not issued.", a five-column table (#, Device, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Device Compliance Exception List".
- **The form.** One field, "Compliance scan": the compliance scan's id.
- **What else starts it.** A webhook. When the assets system finishes the compliance scan of a place's shared devices, the arrival `compliance-scan` calls the workflow's webhook with the compliance scan's id. On the simulated company, `POST /admin/simulate/compliance-scan` makes one arrive, numbered from `DCS-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DCS-8301`: The press shop, with an exception of exactly 90 days and a desktop that checked in exactly 30 days before the scan: every device in order. Proposal: for the IT compliance lead, every device is in order.
- `DCS-8302`: The finishing line, with a desktop that is not managed and one that last checked in 31 days before the scan: two to bring into compliance. Proposal: for the end-user computing engineer, bring the devices marked into compliance, or ask for an exception.
- `DCS-8303`: The goods-in bay, with an exception that ended 5 days before the scan and one that ends on the day: one exception ended. Proposal: for the IT compliance lead, an exception has ended.
- `DCS-8304`: The quality laboratory, with an exception the IT manager approved and one that runs 91 days: two exceptions not valid. Proposal: for the IT compliance lead, an exception is not valid as it stands.
- `DCS-8305`: The tool room, where a second exception of 90 days follows the first: rules silent. Proposal: for the IT manager, the rules do not cover an exception.
- `DCS-8399`: the system holds no such compliance scan. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The IT compliance lead decides each exception: whether one is approved, renewed or ended. The end-user computing engineer brings a device into compliance. The IT manager decides where the compliance rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
