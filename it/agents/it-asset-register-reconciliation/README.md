# IT Asset Register Reconciliation

Reads a reconciliation run, which sets the asset register beside what the device management service saw in the 30 days before, and lists each device the comparison found a difference on with a mark, so that the IT asset manager decides from a complete picture: add a record where the service saw a company device the register holds no record of, confirm the holder where the holder did not sign in, another person signed in on 14 or more of the days or a person signed in to a device in stock, no change where the rules call for nothing, and rules silent where the service saw a personal device, each with the sentence of the company's assets system. It adds and changes no record of the register and asks no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The assets system, when the monthly reconciliation of a department's devices or of the stock finishes |
| How people meet it | Work Room, Automations, with the form; the IT asset manager reads the result |
| Reads from | The company's assets system: the reconciliation run as compared, and each device it found a difference on with the system's measure, in one read |
| Changes | Saves a draft reconciliation list. The run, the register and the devices are unchanged; no record is added or changed, and no one is asked or told. |

## What it does

- Reads the reconciliation run, every time. One read gives the run as compared (the department or the stock, the day, the register's devices it compared and the service's row for each device that differs) and what the system worked out: the differences found, the records to add, the holders to confirm, and one standing and one sentence for each device that differs.
- Writes one row for each device the comparison found a difference on, in the run's order, with the system's sentence and its standing as the mark: no change, add a record, confirm the holder or rules silent. It works out no count of its own.
- Marks a company device the service saw with no record as add a record, with its serial number, its model and who signed in.
- Marks a device as confirm the holder where another person signed in on exactly 14 of the 30 days, and as no change where it was 13.
- Marks a device its holder did not sign in to, and a device in stock a person signed in to, as confirm the holder.
- Marks a personal device the service saw as a case the rules hold nothing for.
- Saves the reconciliation list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Add or change a record of the register.
- Name who should hold a device.
- Ask or tell a holder or a line manager anything.
- Work out a count of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the assets system's fields and sentences.
- The company's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft reconciliation list. For the IT asset manager. Not issued.", a five-column table (#, Device, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Asset Register Reconciliation".
- **The form.** One field, "Reconciliation run": the reconciliation run's id.
- **What else starts it.** A webhook. When the assets system finishes the reconciliation of a department's devices, the arrival `reconciliation-run` calls the workflow's webhook with the reconciliation run's id. On the simulated company, `POST /admin/simulate/reconciliation-run` makes one arrive, numbered from `ARR-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `ARR-8701`: Plant engineering, where two technicians signed in to each other's laptops on fewer than 14 days: no change. Proposal: for the IT asset manager, no change to the register is called for.
- `ARR-8702`: Production, where the service saw a plant floor desktop the register holds no record of: add a record. Proposal: for the IT asset manager, add the records marked.
- `ARR-8703`: The warehouse, where one operative used another's scanner on exactly 14 days and left the operative's own unused: two holders to confirm. Proposal: for the IT asset manager, confirm who holds the devices marked, then correct the register.
- `ARR-8704`: The stock, where a buyer signed in to a spare laptop on 11 days: confirm who holds it. Proposal: for the IT asset manager, confirm who holds the devices marked, then correct the register.
- `ARR-8705`: Quality, where the service saw a phone an inspector enrolled as a personal device: rules silent. Proposal: for the IT manager, the rules do not cover a device.
- `ARR-8799`: the system holds no such reconciliation run. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The IT asset manager decides which records are added and changed, and confirms a holder with the holder's line manager before a record is changed. The IT manager decides where the register rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
