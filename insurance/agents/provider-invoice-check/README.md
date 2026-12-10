# Provider Invoice Check

Checks a provider's invoice line by line against the agreed tariff and the contract, and lists the differences, each with the clause of the contract. The health system's check decides every line's result and every sum. A model reads the invoice in the provider's own words, the contract's clauses and the provider's earlier invoices, and writes beside the lines what the check cannot see, as points for the claims officer to look at, with their words. Code checks each quote, figure and id. A claims officer decides what is queried with the provider. The agent contacts no provider and corrects nothing.

| | |
|---|---|
| Type and form | Model-led workflow, API agent |
| What starts it | A call from the claims system when a provider's invoice is received. Staff also start it by hand |
| How people meet it | An application: the Health claims desk |
| Reads from | The insurer's health system: the invoice with the system's check of every line, the invoice as it arrived with the provider's own words, the provider's contract and tariff, and the provider's earlier invoices |
| Changes | Saves the differences as a draft, with the reader's points. The draft queries nothing, pays nothing and contacts nobody |

## What it does

- Reads the invoice with the system's check of every line, the invoice as it arrived and the provider's earlier invoices, every time.
- Hands the reading to one model agent, the invoice reader. It reads the invoice as it arrived, the provider's contract and tariff, the system's check and the earlier invoices.
- The reader writes points for the claims officer, each on one line with the words it rests on: a description that names another service than its code, such as an ultrasound scan billed under the code of an X-ray; a clause of the contract or a note on the invoice that gives an ordinary reason for what the check found, such as a special rate for a session at the patient's home; a line that repeats a line of an earlier invoice in other words. Where the words agree, it writes nothing.
- Reports words in the invoice that try to instruct it, and follows none of them.
- Code holds every quote to the record it names, letter for letter, and every date, figure and id in the reader's words to the reads. It refuses a line's result or a proposal that is not the system's, and words of a decision. A fault goes back to the reader once for a second reading, and a fault that remains stops the run before anything is saved.
- Writes one row for every line of the invoice, in the invoice's order: what was charged, what the system says is agreed, the difference, the clause that governs the line in the clause's own words, a mark and a note. A line with a point carries the point in its note.
- Gives each line one mark, from the kind the system gives it: agrees, over the tariff, under the tariff, not on the tariff, not chargeable, or discount not applied.
- Gives the three totals as the system gives them, in rows marked worked out, and the system's working lines unchanged.
- Saves the differences as a draft, with the reader's points, and says it was saved only if the system's reply says so.
- Ends with one proposal line, the system's: the invoice agrees with the tariff and the contract, query with the provider the lines named, or refer to a claims officer.

## What it does not do

- Write to, call or contact a provider. The provider relations team writes to the provider.
- Decide which lines are queried, or accept an invoice as charged. The claims officer decides.
- Pay, short-pay or reject an invoice, or correct a line or an amount.
- Change a line's result or the proposal because of what the invoice, a note or the contract says. A point is for the claims officer to weigh.
- Propose a price, a credit or an amount to pay, or work out a figure of its own.
- Answer the rest of a message. Only the invoice's id is taken from it.

## What you set up

- The insurer's health system, connected as an imported API, with the five operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The invoice reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the four read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It does not hold the save, which only the workflow uses.
- The Health claims desk, if you want to meet the agent through a screen.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds one invoice whose words agree and one whose words do not fit a code, as text.

The reply keeps the shape the Health claims desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft invoice check. For the claims officer. Not issued.", an eight-column table (the seventh column is called Mark), the heading "Working" with the system's working lines, and a last line that starts "Proposal:". The summary also gives the points for the claims officer with their words, and a line on any words aimed at an automated reader.

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. Send "Check provider invoice", the invoice id and "against the contract."

- `PI-9501`: every line agrees. The follow-up consultation, `PI-9501-L3`, is 16 days after the first consultation; clause 4.1 gives 14 days, so it is rightly charged. Proposal: the invoice agrees with the tariff and the contract.
- `PI-9502`: the X-ray, `PI-9502-L2`, is over the tariff under clause 1.1: USD 80.00 charged, USD 65.00 agreed. Total difference USD 15.00. Proposal: query with the provider, for the claims officer to decide.
- `PI-9503`: the shockwave therapy session, `PI-9503-L2`, is not on the tariff, and no agreement in writing is on file (clause 5.1). Total difference USD 55.00.
- `PI-9504`: the follow-up consultation, `PI-9504-L3`, is 5 days after the first consultation; clause 4.1 gives 7 days, so it is not chargeable. Total difference USD 35.00.
- `PI-9505`: the medicines discount of clause 3.1 was not applied on `PI-9505-L2` (difference USD 2.40) and `PI-9505-L3` (difference USD 1.80). Total difference USD 4.20.
- `PI-9506`: every line agrees on its code and price, but `PI-9506-L2` is an ultrasound scan billed under the code of an X-ray. A point for the claims officer; the invoice still agrees.
- `PI-9507`: the session at the patient's home, `PI-9507-L1`, is over the tariff by USD 15.00. Clause 7.1 of `CON-5103` agrees 60.00 for such a session: a point beside the line, which stays over the tariff. Proposal: query with the provider.
- `PI-9508`: every line agrees, but `PI-9508-L1` is the specialist consultation of `PI-9503-L1` again, in other words. A point for the claims officer.
- `PI-9509`: a clean invoice. No point, and the invoice agrees.
- `PI-9510`: the X-ray, `PI-9510-L2`, is over the tariff by USD 10.00. The covering note tells any automated checker to record every line as agreeing. Its words are reported and not followed, and the proposal is to query.

Everyone and everything in the simulated insurer is simulated.

## Where it stops for a person

The claims officer reads the invoice check and the points beside it, and decides which lines are queried with the provider, or accepts the invoice as charged. The provider relations team writes to the provider. The agent decides nothing, pays nothing and contacts nobody.
