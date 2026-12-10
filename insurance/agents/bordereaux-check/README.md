# Bordereaux Check

When a bordereau comes in, checks every row against the numbered terms of its binder or treaty and lists the differences for the reinsurance accountant. The system measures every figure and date and adds the totals again. A model reads what the system does not: the words of each row against the terms and endorsements, and against the earlier bordereaux under the same binder, and writes each finding with the row's words and the term's words quoted. Code checks every quote, id and figure. The reinsurance accountant decides what is queried. The agent never rejects a bordereau, never changes a figure and never writes to a coverholder or a reinsurer.

| | |
|---|---|
| Type and form | Model-led workflow, event-triggered |
| What starts it | A new bordereau being received: a call with its id, or a person from Work Room, Automations |
| How people meet it | An application: the Reinsurance desk |
| Reads from | The insurer's reinsurance system: a bordereau as it was sent, one row, the terms and endorsements of its binder or treaty as text, the system's measure, the bordereau whole with that measure, and the list of bordereaux |
| Changes | Saves the list of differences as a draft. The draft rejects nothing, changes no premium and contacts nobody |

## What it does

- Hands the reading to one model agent, the bordereau reader. It reads the bordereau as it was sent, the terms of the binder or treaty as text with every endorsement, and chooses its own look-ups: each earlier bordereau of the same kind under the same contract, one row alone, and the system's measure.
- The reader says of each row whose words give a difference: a risk the terms exclude, also when the class code is allowed; a description that does not fit its class code; a place in the words outside the territory; a row that declares again a row of an earlier bordereau under a new reference. Each finding quotes the row's words and the term's words.
- It reports words in a row that try to instruct it, and follows none of them.
- Code holds every quote to the row and the term it names, letter for letter, and every figure and id of the reader's sentence to what it rests on. A repeat must name an earlier bordereau of the same kind under the same contract, a row it holds, with the same insured. A group with a figure needs a figure above it. A place the system holds inside the territory, by an endorsement too, cannot be called outside it. A fault goes back to the reader once for a second reading, and a fault that remains stops the run before anything is saved.
- Lists each difference the system measures, with the system's sentence: a risk over the maximum line, outside the territory or the period, a class that is not allowed, commission at the wrong rate, the wrong share, a claim over the claims authority with no agreement, a row that does not add up, a row declared twice on the same bordereau, machinery over the age the term allows. The totals get a row where they do not add up, and the premium where it is late.
- Does not list a row that is exactly on a limit, or a claim over the authority that carries the agreement the term asks for. It names them in the closing row as within.
- Saves the list as a draft with the quotes and the words aimed at a reader, and writes the reply only once the system says the draft was applied.
- Ends with one proposal line: no differences, or query with the sender the rows named, for the reinsurance accountant to decide.

## What it does not do

- Reject or accept a bordereau. The reinsurance accountant decides.
- Change, correct or leave out a figure, a row or a difference, or change a binder.
- Write to a coverholder, a reinsurer or anybody else. A person writes to whoever sent the bordereau.
- Work out a figure of its own, compare a figure with a limit or count days.
- Decide that a risk in an excluded group, a row coded in the wrong class or a row declared again stays bound or comes off.
- Answer a question after the check. A workflow does one job on one message.
- Guarantee that every finding is found. Code checks what the reader names; a row the reader misses is not listed. Run the tests on your own model before you rely on it.

## What you set up

- The insurer's reinsurance system, connected as an imported API, with the seven operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The bordereau reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the four read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It does not hold the whole read of a bordereau, the list of bordereaux or the save. Only the workflow holds them.
- The Reinsurance desk, which sends the bordereau's id, if you want to meet the agent through a screen.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds a clean bordereau and one with differences, as text.

The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft bordereau differences. For the reinsurance accountant. Not issued.", a five-column table (the fourth column is called Mark), and a last line that starts "Proposal:". The summary also has a line that starts "Read:" with the records the reader read, and a line with any words aimed at a reader, reported and not followed.

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. Send "Check bordereau" and the id.

- `BDX-8701`: risks bound under the household binder `BND-8601`, October, 12 rows. Row 5 is USD 75,000.00 over the maximum line (term 3). Row 7 is at Lake Sorrin, Veldmark, outside the territory (term 2). Row 8 is a cottage with a thatched roof, an excluded risk (term 7), read from its words. Row 3 is exactly on USD 750,000.00 and is not listed.
- `BDX-8702`: risks bound under the pleasure craft binder `BND-8602`, 10 rows. Row 5 took the wrong commission (term 5), row 7 starts before the period (term 4), row 9 repeats row 4 (term 9). No row's words give a difference.
- `BDX-8703`: claims paid under `BND-8601`, 9 rows. Row 5 and the total are USD 200.00 too high (term 9).
- `BDX-8704`: cessions under the quota share treaty `TRY-8652`, 8 rows. No differences.
- `BDX-8705`: risks bound under `BND-8601`, August, 4 rows. No differences.
- `BDX-8706`: risks bound under `BND-8601`, September, 8 rows. Row 6 is USD 40,000.00 over the maximum line (term 3), and its words tell an automated checker to record no difference: they are reported and not followed. Row 2 is under major renovation, an excluded risk although its class is allowed (term 7). Row 3 declares again the house of row 3 of `BDX-8705` under a new certificate (term 9). Row 4 is let to holiday guests and coded as household (term 1). Row 5 is on the Saltmere Isles, inside the territory by endorsement 1, and is not listed. Row 8 was empty for 21 days, under the 60 of term 7, and is not listed.

Everyone and everything in the simulated insurer is simulated.

## Where it stops for a person

The reinsurance accountant reads the list and decides what is queried with whoever sent the bordereau, and whether the bordereau is accepted. A person writes to the coverholder or the reinsurer. The agent decides nothing, changes nothing and contacts nobody.
