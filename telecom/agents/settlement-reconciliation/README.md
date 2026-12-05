# Settlement Reconciliation

Sets a partner operator's monthly settlement statement beside the operator's own records of the same traffic, row by row, and prepares the differences for the settlement analyst, each with the likely cause the records point to. It raises no dispute, pays nothing and writes nothing to the partner.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A partner's settlement statement arriving. Staff can also start it by hand with the statement's id |
| How people meet it | An application: the Revenue assurance desk, as its second kind of work. Staff can also start it from Work Room, Automations |
| Reads from | The operator's wholesale system: the settlement statement, and the system's measure of it against the operator's own records |
| Changes | Saves the differences as a draft. The draft raises no dispute and changes no status |

## What it does

- Reads the statement, then has the wholesale system measure it against the operator's own records, every time. The measure is a look-up: it saves nothing. It sets each row beside the operator's own records and gives every figure and every match: both sides, the difference with its percentage and working, whether the row is within tolerance, the agreement's rates in the period, the days at the edges of the period, a row declared twice, a route the operator holds no record of, and the totals.
- Writes one row for each row of the statement, and one for the totals, with the system's figures and sentences in full. It adds up nothing.
- Marks each row as the system measures it: agrees, within tolerance, differs, declared twice or no own record. A row exactly on the tolerance is within, as the system says. The totals are marked agrees or disagree.
- Gives each row with a difference to decide one likely cause, and only one the system's facts point to: the earlier rate used after the rate changed, a day counted in both periods, declared twice, the operator holds no record of the route. Where the records show none, it says so and guesses none.
- Puts a row within tolerance down to a currency rounding only where the partner's cover note says the amounts were converted from another currency, and quotes the note's words.
- Where the partner's stated total and its rows do not add up to the same, gives both and chooses neither.
- Saves the differences as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names the settlement analyst's next step, the first of five that fits, with the row numbers and figures of the system's measure: settle the stated total first, where the rows do not add up to it; ask the partner for the records behind a row the operator holds no record of; look into a row that differs with no cause in the records; read the rows that differ or are declared twice and decide what is disputed; or nothing to act on, where every row agrees or is within tolerance and the totals agree. The proposal decides nothing.

## What it does not do

- Raise a dispute, settle a statement, pay or hold back a payment, or write to the partner. The settlement analyst decides, and a named analyst raises a dispute.
- Say that a cause was found, that a partner made a mistake, or which amount is the right one to pay. A cause is likely, never found.
- Work out a figure of its own where the system gives one, or add up rows.
- Guess a cause the system's facts do not give.
- Guarantee the same words on every run of a chat form. The workflow's reply is written by code from the system's measure; only the reading of the cover note rests on a model. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the one model step.
- The operator's wholesale system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The measure is sent as a POST and only reads: auto-approve it, and the draft save, before the first publish.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies, and is what the desk's instruction for the kind follows. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `STM-5401`: Halden Telecom, October 2026, six rows. Row 2 uses the rate of the first half of the month for the whole of it (USD 320.00, 15.38 percent); row 3 is exactly on the tolerance of 1.0 percent and so within it; row 4 holds a day of the month before, which `STM-5405` already carried; row 5 is a route the operator holds no record of; row 6 repeats row 3. The rows less the operator's own: USD 1,530.00. Proposal: ask the partner for the records behind row 5 before deciding it, the operator holds none for its route.
- `STM-5402`: Skerry Mobile, roaming. Two rows differ by a cent or two, within tolerance, and the cover note says the amounts were converted from the partner's currency. Proposal: nothing to act on, every row agrees or is within tolerance and the totals agree.
- `STM-5403`: Quillhaven Telecom. Row 2 differs by 6,000 minutes and USD 90.00 and the records show no cause. The partner states USD 3,490.00 and its rows add up to USD 3,440.00: both given, marked disagree. Proposal: settle the stated total first, the rows add up to USD 3,440.00 and the statement states USD 3,490.00.
- `STM-5499`: the system holds no such statement. Nothing is saved.

Everyone and everything in the simulated operator is simulated, the partner operators included.

## Where it stops for a person

The settlement analyst reads the differences and decides what is disputed and what is accepted. A named analyst raises a dispute with the partner. Where the records show no cause, the analyst looks. The agent decides nothing and changes nothing.
