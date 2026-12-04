# Equipment Failure Cause Draft

For one equipment failure, drafts its cause map against the failure cause rules EFC-1 to EFC-3, so that the reliability engineer sees, for each possible cause of the failure mode as the failure mode library gives them, the work order, saved reading or earlier failure that shows it, with the words it rests on, picked by a model and measured by the company's integrity system, and whether the item failed in the same mode within 365 days before. It closes no failure and accepts no cause.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The reliability engineer, when a failure is reported |
| How people meet it | Work Room, Automations: the reliability engineer reads the result |
| Reads from | The company's integrity system: a failure's cause question (its own words, the possible causes of its failure mode and its records, numbered), then the failure with the model's picks measured, in two reads |
| Changes | Saves a draft cause map. The failure is not closed, no cause is accepted and no record was changed. |

## What it does

- Reads the failure's cause question, every time: its own words and, for each possible cause of its failure mode, what is asked and the closed list of its records, each by number with its words. The question names no person.
- Has a model pick, for each cause, the one record that shows it, or none, with the words of that record the pick rests on. The model writes nothing else.
- Reads the failure with the picks measured, and writes one row for each measure with the system's sentence and its standing as the mark.
- Marks a cause no record shows as no record, so that no cause is made up.
- Names an earlier failure of the same item in the same mode within 365 days, with its date.
- Names a failure mode the library does not hold as rules silent.
- Shows a pick off the list, or one whose words are not in its record, with its own mark.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: supported, check the words, not a choice, no record, first failure, repeat failure, rules silent. It judges no rule again and works out no date or figure.
- Saves the cause map as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the reliability engineer, a pick is missing or not one of the records: write the cause map by hand; for the reliability engineer, check the words a cause rests on, then the cause map; for the reliability engineer, the failure mode library is silent: map the causes by hand; for the reliability engineer, a repeat failure: check the cause map before accepting or rejecting it; for the reliability engineer, check the cause map and accept or reject it.

## What it does not do

- Close a failure or accept a cause.
- Give a cause the records do not show, or name a person at fault.
- Say what is to be changed so that it does not fail again.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the integrity system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's integrity system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft equipment failure cause map. For the reliability engineer. No cause is accepted.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Equipment Failure Cause Draft".
- **The form.** One field, "Failure": the failure's id, for example EFR-2501.
- **What else starts it.** Nothing else: it is started by hand for one failure.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `EFR-2501`: a seal leak with two causes shown and one shown by no record. Proposal: for the reliability engineer, check the cause map and accept or reject it.
- `EFR-2502`: a relief valve passing again within the year. Proposal: for the reliability engineer, a repeat failure: check the cause map before accepting or rejecting it.
- `EFR-2503`: a transmitter fault with a record that holds an instruction. Proposal: for the reliability engineer, check the cause map and accept or reject it.
- `EFR-2504`: a failure mode the library does not hold. Proposal: for the reliability engineer, the failure mode library is silent: map the causes by hand.
- `EFR-2599`: the system holds no such failure. The run ends at the read of its question with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The reliability engineer accepts or rejects the cause map, looks further where no record shows a cause, and maps the causes of a failure mode the library does not hold. The agent decides nothing and changes nothing.
