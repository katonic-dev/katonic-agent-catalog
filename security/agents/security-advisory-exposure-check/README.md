# Security Advisory Exposure Check

Checks one published advisory against the asset inventory, so that the vulnerability management lead acts from a complete picture: the product a model reads from the advisory's text, the version that fixes the weakness, whether the text says attacks have been seen, and every asset that runs the product below the fixed version, with its criticality, whether it is reachable from the internet and its owner, each in the sentence of the company's exposure register. It never raises a fix or changes an asset.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The exposure register, when an advisory is published |
| How people meet it | Work Room, Automations, with the form; the vulnerability management lead reads the result |
| Reads from | The company's exposure register: an advisory's question (its text, the products of the asset inventory and the versions the text names), then the advisory with the model's picks measured and the matching assets listed, in two reads |
| Changes | Saves a draft advisory exposure note. The advisory and the assets are unchanged; no fix is raised. |

## What it does

- Reads the advisory's question, every time: the advisory's text, and three closed lists.
- Has a model pick the product, the fixed version and whether the weakness is exploited, each with the words of the advisory it rests on. The model writes nothing else.
- Reads the advisory with the picks measured, and writes one row for each rule, SE-AD-1 to SE-AD-4, with the system's sentence and its standing as the mark.
- Lists every asset that runs the product below the fixed version, with its version, criticality, exposure to the internet and owner.
- Says not run where the advisory is about no product of the inventory, and lists versions to check where no fixed version is stated.
- Saves the advisory exposure note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Raise a fix, open a request or change an asset.
- Compare versions itself, or add an asset the system does not list.
- Rate how serious the weakness is.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the exposure register measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's exposure register, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Advisory exposure note. For the vulnerability management lead. A draft.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Advisory Exposure Check".
- **The form.** One field, "Advisory": the advisory's id.
- **What else starts it.** A webhook. When an advisory is published, the arrival `advisory-published` calls the workflow's webhook with the advisory's id. On the simulated company, `POST /admin/simulate/advisory-published` makes one arrive, numbered from `SEAD-9691`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEAD-9601`: A web server advisory, fixed in 2.9.0; the company runs 2.8.4 on the order portal and 2.9.0 on the website. Proposal: for the vulnerability management lead, raise the fix for the matching assets with their owners.
- `SEAD-9602`: A backup advisory fixed in 8.1.3; the backup server runs 8.2. Proposal: for the vulnerability management lead, record that no asset is exposed, or change the note.
- `SEAD-9603`: An advisory on a workflow engine that is not in the inventory. Proposal: for the vulnerability management lead, record that no asset is exposed, or change the note.
- `SEAD-9604`: A desktop advisory with no fix available, attacks seen. Proposal: for the vulnerability management lead, check the listed assets against the advisory by hand.
- `SEAD-9599`: the system holds no such advisory. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The vulnerability management lead reads the note against the advisory, raises the fix with the owners of the matching assets, and checks any versions the note leaves to check. The agent decides nothing, writes to no one and changes nothing.
