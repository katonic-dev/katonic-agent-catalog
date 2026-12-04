# Register of Information Preparation

Reads a batch of the company's ICT service contracts and prepares the rows of the register of information, so that the third-party risk analyst clears the gaps before the register goes to the regulator: one row for each contract with its draft register row and any data-quality exception, each with the sentence of the company's third-party risk system, and the concentration view of the providers that support more than one critical function. Every regulator and rule here is simulated. It never submits the register.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The third-party risk system, when a batch of the register of information is opened |
| How people meet it | Work Room, Automations, with the form; the third-party risk analyst reads the result |
| Reads from | The company's third-party risk system: the batch as opened, the ICT service contracts, the vendor master, the entity identifiers and the function map, in one read |
| Changes | Saves a draft register of information batch. The contracts, the vendor master and the function map are unchanged; the register is not submitted. |

## What it does

- Reads the batch, every time. One read gives the batch as opened (the day, the contracts) and what the system worked out: one standing and one sentence for each contract, and the concentration view.
- Writes one row for each contract, with the system's sentence and its standing as the mark: not in the vendor master, missing identifier, unmapped function or ready.
- Gives the draft register row of each contract.
- Lists the data-quality exceptions, each with the rule it breaks.
- Gives the concentration view of the whole register by provider.
- Saves the register of information batch as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Submit the register.
- Change a contract, map a function or fill in an identifier.
- Write to a provider.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the third-party risk system's fields and sentences.
- The company's third-party risk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft register of information batch. For the third-party risk analyst. Not submitted.", a five-column table (#, Contract, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Register of Information Preparation".
- **The form.** One field, "Register batch": the register batch's id.
- **What else starts it.** A webhook. When a batch of the register of information is opened, the arrival `register-batch` calls the workflow's webhook with the register batch's id. On the simulated company, `POST /admin/simulate/register-batch` makes one arrive, numbered from `RXRI-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXRI-8101`: Two hosting contracts from the same data centre: both rows ready, and the data centre in the concentration view. Proposal: for the third-party risk analyst, every row of the batch is ready: check the rows and the concentration view.
- `RXRI-8102`: The payroll bureau's contract has no entity identifier on file. Proposal: for the third-party risk analyst, ask the provider for its entity identifier.
- `RXRI-8103`: The hosted email contract is with a provider the vendor master does not hold. Proposal: for the third-party risk analyst, a provider is not in the vendor master: have it onboarded or the contract corrected before the row is used.
- `RXRI-8104`: The offsite backup contract supports no function on the map yet. Proposal: for the third-party risk analyst, map the contract to a function with its owner.
- `RXRI-8105`: Vehicle tracking and warehouse hosting: both rows complete. Proposal: for the third-party risk analyst, every row of the batch is ready: check the rows and the concentration view.
- `RXRI-8199`: the system holds no such register batch. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The third-party risk analyst clears each exception with the provider or the function's owner and decides when the register is submitted. The agent decides nothing, writes to no one and changes nothing.
