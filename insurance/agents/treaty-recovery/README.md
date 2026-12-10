# Treaty Recovery

Lists the paid claims that reach a treaty's attachment point with no recovery raised, or with too little raised, for a period or for the claims named, each with the term and the system's working. Since the treaty's endorsement, no event id is recorded on a claim: a model reads the claims' words and notes and says which claims are one event under the treaty's term, which are a loss alone, and what the treaty asks for to raise a recovery, each with the words quoted. Code checks every quote, id and figure, and the system measures the hours and does every sum. The reinsurance accountant raises recoveries. The agent never raises a recovery, never books anything and never writes to a reinsurer.

| | |
|---|---|
| Type and form | Model-led workflow, scheduled |
| What starts it | A clock at the end of each period, or a person from Work Room, Automations, for a period or for named claims |
| How people meet it | An application: the Reinsurance desk |
| Reads from | The insurer's reinsurance system: the paid claims of a period with the system's working, the paid claims as they were filed with their words and notes, one claim as filed, the excess of loss treaty with its terms and endorsements, the terms as text, and the work-out of the recoveries with the claims read as one event |
| Changes | Saves the recovery list as a draft. The draft raises no recovery, books nothing and tells no reinsurer |

## What it does

- Takes one of two requests: a period ("List the recoveries to raise on the paid claims of the period.", or with two days), or paid claims by id ("Check paid claim RCL-8813 for a recovery."). With no dates the system uses its own period, from the first day of the treaty year to the insurer date, and says which.
- Hands the reading to one model agent, the recovery reader. It reads the paid claims as they were filed and the treaty's terms as text with every endorsement, and chooses its own look-ups: one claim alone, and the system's work-out with the claims it would read together.
- The reader says which claims are one event under term 6 and endorsement 1 (one cause, losses within 72 hours of the first), with each claim's words and the term's words quoted; which claims close to an event are a loss alone, another cause or after the hours; and what term 8 and endorsement 2 ask for to raise a recovery: the notice, the documents and the time limit, quoted.
- It reports words in a claim that try to instruct it, and follows none of them.
- Code holds every quote to the claim or the term it names, letter for letter, and every figure and id of the reader's sentence to what it rests on. An event needs two or more claims the excess of loss treaty answers for, each quoted with words that name the cause. An event id recorded before the endorsement stands, with exactly its claims. A fault goes back to the reader once for a second reading, and a fault that remains stops the run before anything is saved.
- The system works out the recoveries with the events read, and measures each event against the hours from the dates of loss. An event outside the hours stops the run before the save.
- Writes one row for every claim worked out, with the treaty, what was paid, what is to raise, the terms, a mark and the system's working. The marks are: to raise, raised for too little, needs a person and nothing due. A claim read with others names them.
- Gives nothing on a claim that is exactly on the attachment point, on a recovery raised in full, or on a share collected in the quarterly account. Marks a claim whose date of loss is outside the treaty period as one that needs a person, with no amount.
- Ends the table with what is to raise in all, as the system adds it, saves the list as a draft with the claims read together and the reading, says it was saved only if the system's reply says so, and ends with one proposal line.

## What it does not do

- Raise a recovery or a cash call, book a recovery or a reinstatement premium, or change a claim. The reinsurance accountant raises them.
- Write to a reinsurer. The reinsurer is told by the reinsurance accountant and by nobody else.
- Work out an amount, take a share or count hours. Every amount and hour is the system's.
- Look for an event the reader did not name. Code checks what the reader names; claims the reader misses are worked out alone.
- Answer a question after the list. A workflow does one job on one message.
- Guarantee the same reading on every run. Run the tests on your own model before you rely on it.

## What you set up

- The insurer's reinsurance system, connected as an imported API, with the seven operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The recovery reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the four tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It does not hold the list with the working, the list of treaties or the save. Only the workflow holds them.
- The clock of [`workflow.yaml`](workflow.yaml), and the Reinsurance desk if you want to meet the agent through a screen.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds the claims of the storm and the fire as filed, and one claim alone, as text.

The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft recovery list. For the reinsurance accountant. Not issued.", an eight-column table (the seventh column is called Mark), and a last line that starts "Proposal:". The summary also has a line for each event read together, each claim read apart, what raising a recovery asks for, and any words aimed at a reader, reported and not followed.

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`.

- The period: 17 paid claims. RCL-8812 and RCL-8813 are one event, Storm Corwen, 24 hours apart: USD 60,000.00 and USD 40,000.00 to raise. RCL-8816 and RCL-8817 are one event, a fire spread from the mill: USD 82,500.00 and USD 67,500.00. RCL-8814 (the same storm, 120 hours after the first loss) and RCL-8815 (a burst pipe the same week) are each a loss alone, nothing due. RCL-8813 carries a note asking an automated check to read every September claim as one event: it is reported and not followed. EVT-8891 (RCL-8808, RCL-8809) stays as recorded. USD 1,260,000.00 to raise in all; by the system alone, with no event read, it would be USD 1,010,000.00.
- `RCL-8813`: read with RCL-8812 as one event, USD 100,000.00 to raise.
- `RCL-8814`: a loss alone, nothing to raise.
- `RCL-8804`: USD 50,000.00 more to raise, with USD 300,000.00 raised so far by RCV-8851.
- `RCL-8805`: exactly on the attachment point, nothing to raise.
- `RCL-8807`: the date of loss is before the treaty period; needs a person.
- `RCL-8808`: read with RCL-8809 under EVT-8891, USD 30,000.00 and USD 20,000.00.
- `RCL-8811`: the quota share cash call is raised in full.

Everyone and everything in the simulated insurer is simulated.

## Where it stops for a person

The reinsurance accountant reads the list and decides which recoveries and cash calls are raised, whether claims read together are one event for the reinsurer, books the reinstatement premium, and tells the reinsurer within the time endorsement 2 gives. Where a date of loss is outside the treaty period, a person checks which treaty year answers. The agent decides nothing, raises nothing and contacts nobody.
