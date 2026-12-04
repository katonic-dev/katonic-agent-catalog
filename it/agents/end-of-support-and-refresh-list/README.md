# End-of-Support and Refresh List

Reads a refresh run, the quarterly scan of the devices of a department or of the stock, and lists each device it found with a mark, so that the IT asset manager decides from a complete picture: replace where the warranty has ended or has 90 days or fewer left, retire where a device in stock is of a model whose support is ending, not yet due where more than 90 days are left, and rules silent where an extended warranty covers the device, each with the sentence of the company's assets system, and with the approved replacement and the cost of the replacements. It orders no replacement and retires no device.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The assets system, when the quarterly refresh scan of a department's devices or of the stock finishes |
| How people meet it | Work Room, Automations, with the form; the IT asset manager reads the result |
| Reads from | The company's assets system: the refresh run as scanned, and each device the scan found with the system's measure, in one read |
| Changes | Saves a draft refresh list. The run, the register and the devices are unchanged; no replacement is ordered, no device is retired and no one is told. |

## What it does

- Reads the refresh run, every time. One read gives the run as scanned (the department or the stock, the day, the scan's window and the devices it found) and what the system worked out: the devices to replace and to retire, those not yet due, the cost of the replacements, and one standing and one sentence for each device.
- Writes one row for each device the scan found, in the scan's order, with the system's sentence and its standing as the mark: replace, retire, not yet due or rules silent. It works out no cost and no count of its own.
- Marks a device whose warranty has ended, or has 90 days or fewer left, as replace, with the approved replacement of its model and its price.
- Marks a device with more than 90 days of warranty left as not yet due.
- Marks a device in stock whose model's support ends within 180 days as retire.
- Marks a device an extended warranty covers as a case the rules hold nothing for.
- Saves the refresh list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Order a replacement or anything else.
- Retire a device or change its record.
- Tell a holder or a line manager anything.
- Work out a cost of its own, or name a model the system did not give.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the assets system's fields and sentences.
- The company's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft refresh list. For the IT asset manager. Not issued.", a five-column table (#, Device, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "End-of-Support and Refresh List".
- **The form.** One field, "Refresh run": the refresh run's id.
- **What else starts it.** A webhook. When the assets system finishes the refresh scan of a department's devices, the arrival `refresh-run` calls the workflow's webhook with the refresh run's id. On the simulated company, `POST /admin/simulate/refresh-run` makes one arrive, numbered from `RFS-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RFS-8801`: Plant engineering, where one phone has 149 days of warranty left: not yet due. Proposal: for the IT asset manager, no device is due.
- `RFS-8802`: The executive office, with two phones out of warranty, three inside the 90 days and three not yet due: five to replace, USD 2,100.00. Proposal: for the IT asset manager, order the replacements for the devices marked replace.
- `RFS-8803`: The stock, with two laptops of the earlier model, whose support ends in 75 days: retire both. Proposal: for the IT asset manager, retire the devices marked retire.
- `RFS-8804`: Finance, where a phone out of warranty has an extended warranty: rules silent. Proposal: for the IT manager, the rules do not cover a device.
- `RFS-8899`: the system holds no such refresh run. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The IT asset manager decides which devices are replaced and retired, and orders the replacements. The IT manager decides where the refresh rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
