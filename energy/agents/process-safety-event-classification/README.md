# Process Safety Event Classification

For one release record, sets out the release against the process safety event rules PST-1 to PST-5 as the company's HSE system measures them, so that the process safety lead sees the quantity released in the worst hour against the tier thresholds of its material, the consequences recorded, and the tier each figure meets. It confirms nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The process safety lead, when a release is recorded |
| How people meet it | Work Room, Automations: the process safety lead reads the result |
| Reads from | The company's HSE system: the release record with its material, quantity, duration and consequences, the tier thresholds, and the system's measure of each figure, in one read |
| Changes | Saves a draft event classification. No tier was confirmed and nothing was reported. |

## What it does

- Reads the release record, every time, in one read: the release record as held and what the system worked out.
- Gives one row for the quantity in the worst hour and one for the consequences.
- Names the threshold or consequence each figure meets.
- Marks a quantity of exactly a threshold as meeting it, with the system's sentence that says so.
- Names a material the thresholds do not cover as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: tier 1, tier 2, below tier 2, rules silent. It judges no rule again and works out no date or figure.
- Saves the event classification as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the process safety lead, the event rules are silent; for the process safety lead, a proposed tier 1 event to confirm; for the process safety lead, a proposed tier 2 event to confirm; for the process safety lead, below tier 2, to confirm.

## What it does not do

- Confirm a tier or report an event.
- Change a release record or estimate a quantity.
- Say what caused a release.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the HSE system's fields and sentences.
- The company's HSE system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft process safety event classification. For the process safety lead. The tier is not confirmed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Process Safety Event Classification".
- **The form.** One field, "Release record": the release record's id, for example PSR-2201.
- **What else starts it.** Nothing else: it is started by hand for one release record.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `PSR-2201`: a gas release over the tier 2 threshold. Proposal: for the process safety lead, a proposed tier 2 event to confirm.
- `PSR-2202`: a liquid release of exactly the tier 1 threshold. Proposal: for the process safety lead, a proposed tier 1 event to confirm.
- `PSR-2203`: a small release with a lost-time injury. Proposal: for the process safety lead, a proposed tier 1 event to confirm.
- `PSR-2204`: a toxic gas release below tier 2. Proposal: for the process safety lead, below tier 2, to confirm.
- `PSR-2205`: a material the thresholds do not cover. Proposal: for the process safety lead, the event rules are silent.
- `PSR-2299`: the system holds no such release record. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The process safety lead confirms the tier, and decides what is done about a material the thresholds do not cover. The agent decides nothing and changes nothing.
