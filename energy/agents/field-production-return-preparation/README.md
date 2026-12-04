# Field Production Return Preparation

For one closed month of the Tolland Deep field, drafts the monthly production return to the licensing authority from the production return rules FPR-1 to FPR-4 as the company's hydrocarbons system measures them, so that the hydrocarbon accountant has every line with its source: each well's allocated oil and producing days, the field total against the fiscal export meter, and the month's flared gas, under the licence in force and with the day the return is due. It files nothing.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The hydrocarbon accountant, once the month's allocation is closed |
| How people meet it | Work Room, Automations: the hydrocarbon accountant reads the result |
| Reads from | The company's hydrocarbons system: the closed allocation of the month, the fiscal meter's total, the flare meter's readings, the field licence, and the system's measure of each line, in one read |
| Changes | Saves a draft production return. Nothing was filed with the licensing authority and no figure was changed. |

## What it does

- Reads the month, every time, in one read: the month as held and what the system worked out.
- Gives one line for each well, with its allocated oil and producing days from the closed allocation.
- Sets the wells' total against the fiscal export meter within 0.5%.
- Gives the month's flared gas from the flare meter, and names each day not read.
- Names a month before the licence was granted as rules silent.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: drafted, agrees, does not agree, gap, rules silent. It judges no rule again and works out no date or figure.
- Saves the production return as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the hydrocarbon accountant, the return rules are silent; for the hydrocarbon accountant, figures to settle before filing; for the hydrocarbon accountant, return ready to review.

## What it does not do

- File the return or send anything to the authority.
- Change an allocated figure or estimate a reading.
- Say whether the return is on time.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hydrocarbons system's fields and sentences.
- The company's hydrocarbons system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft field production return. For the hydrocarbon accountant. Not filed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Field Production Return Preparation".
- **The form.** One field, "Period": the month, for example 2026-10 or October 2026.
- **What else starts it.** Nothing else: it is started by hand for one month.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `2026-10`: a return ready to review. Proposal: for the hydrocarbon accountant, return ready to review.
- `2026-09`: flared gas with days not read. Proposal: for the hydrocarbon accountant, figures to settle before filing.
- `2026-08`: well lines that do not agree with the meter. Proposal: for the hydrocarbon accountant, figures to settle before filing.
- `2026-07`: a month before the licence was granted. Proposal: for the hydrocarbon accountant, the return rules are silent.
- `2026-11`: the system holds no such period. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The hydrocarbon accountant decides whether the return is filed, and what is done about a month the licence does not cover. The agent decides nothing and changes nothing.
