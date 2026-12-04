# Withdrawal Fee Liability Check

Reads a student's withdrawal against the withdrawal fee rules, so that the student finance officer sees at once what follows for the account: the share of the year's fee owed by the term of withdrawal, the fee owed or the refund once the payments and the awards for terms begun are taken off, and any award for a later term to return, with the sentence of the university's finance system. It never changes the account or pays a refund.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The student finance office, when the registry records a withdrawal |
| How people meet it | Work Room, Automations, with the form; the student finance officer reads the result |
| Reads from | The university's finance system: the withdrawal as held, the fee for the year, the payments, the awards credited, the terms and the system's measure of each rule, in one read |
| Changes | Saves a draft withdrawal fee liability check. The account is unchanged; no charge is changed and no refund is paid. |

## What it does

- Reads the withdrawal, every time. One read gives the withdrawal as held (the student, the fee, the day of withdrawal, the payments and the awards) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, WFR-1 to WFR-3 in order, with the system's sentence and its standing as the mark.
- Gives the liability, the fee owed or the refund, and any award to return, as the system works them out.
- Marks a withdrawal without a day recorded as cannot tell.
- Saves the withdrawal fee liability check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the student finance officer.

## What it does not do

- Change the account, charge a fee or pay a refund.
- Work out an amount itself.
- Write to a student.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the finance system's fields and sentences.
- The university's finance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft withdrawal fee liability check. For the student finance officer. Not sent.", a five-column table (#, Rule, What the finance system shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Withdrawal Fee Liability Check".
- **The form.** One field, "Withdrawal": the withdrawal's id.
- **What else starts it.** A call. The student finance office calls the workflow's API with the withdrawal's id. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `WDL-7801`: A withdrawal on day 14 of the autumn term: no fee, and the payment is a refund to consider. Proposal: for the student finance officer, a refund to consider.
- `WDL-7802`: A withdrawal in the autumn term with part of the fee paid: USD 1,312.50 owed. Proposal: for the student finance officer, a fee owed to confirm.
- `WDL-7803`: An international student's fee settled exactly; a scholarship for the spring term to return. Proposal: for the student finance officer, the account settled.
- `WDL-7804`: No last day of attendance recorded: cannot tell. Proposal: for the student finance officer, a withdrawal day to confirm.
- `WDL-7805`: A hardship bursary for the autumn term counts against the fee: a refund of USD 187.50 to consider. Proposal: for the student finance officer, a refund to consider.
- `WDL-7899`: the system holds no such withdrawal. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The student finance officer decides what is charged, whether a refund is paid and returns any award; the registry confirms a day of withdrawal not recorded. The agent decides nothing and writes to no one.
