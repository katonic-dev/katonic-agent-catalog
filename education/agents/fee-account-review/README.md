# Student Fee Account Review

Reads a student's fee account for the year against the fee schedule and the fee rules FE-1 to FE-6, one row for each rule, so that the student finance officer sees every difference at once: the tuition fee charged against the schedule, the fee status billed against the register, the awards notified against the credits, the bank's payments against those posted, the balance shown against the one worked out, and any change of mode partway through the year, each with the sentence of the university's finance system and every amount. It charges, credits, refunds and posts nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The student portal, when a student queries their fee account, or the student finance office |
| How people meet it | Work Room, Automations, with the form; the student finance officer reads the result |
| Reads from | The university's finance system: the fee account as held, the student as the register holds them, and the system's measure of each rule, in one read |
| Changes | Saves a draft fee account review. The fee account is unchanged; nothing is charged, credited, refunded or posted. |

## What it does

- Reads the fee account, every time. One read gives the account as held (the tuition charged, the credits, the awards notified, the payments posted, the bank lines, the balance shown) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, FE-1 to FE-6, with the system's sentence and its standing as the mark: agrees, differs, records disagree, rules silent or does not apply. It adds up no amount of its own.
- Marks an account and a register that disagree as records disagree, and never chooses which is right.
- Marks a change of mode partway through the year, which the schedule says nothing of, as rules silent.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the student finance officer.

## What it does not do

- Charge, credit, refund or post anything, or change a balance.
- Choose between the account and the register where they disagree.
- Set a fee for a case the schedule says nothing of.
- Add up or work out an amount of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the finance system's fields and sentences.
- The university's finance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft fee account review. For the student finance officer. Not issued.", a five-column table (#, Rule, What the account shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Student Fee Account Review".
- **The form.** One field, "Fee account": the fee account's id.
- **What else starts it.** A call. The student portal calls the workflow's API with the fee account's id when a student queries their account. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `FEE-5701`: Home, full-time: the fee, the payment and the balance agree. Proposal: for the student finance officer, the account agrees.
- `FEE-5702`: A hardship bursary of USD 1,500.00 credited at USD 1,000.00: FE-3 differs, USD 500.00 short. Proposal: for the student finance officer, a difference to correct.
- `FEE-5703`: A bank payment, BNK-90032 for USD 2,000.00, not posted: FE-4 differs. Proposal: for the student finance officer, a difference to correct.
- `FEE-5704`: Billed on the home fee status; the register gives international: FE-2 records disagree. Proposal: for the student finance officer, the records disagree.
- `FEE-5705`: A change from full-time to part-time partway through the year: FE-6 rules silent. Proposal: for the student finance officer, the rules do not cover it.
- `FEE-5799`: the system holds no such fee account. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The student finance officer decides every correction, finds out which record is right where they disagree and sets the fee for a case the schedule says nothing of. The agent decides nothing, moves no money and writes to no one.
