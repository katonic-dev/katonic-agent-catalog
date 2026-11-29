# Reliability Return Preparation

Prepares the quarterly reliability return to the regulator from the outage records, line by line in the regulator's format, so that the regulatory manager has the whole return to check: every figure as the utility's outage system sums it, SAIDI, SAIFI and CAIDI included, the interruptions left out of the indices with the reason, and what the records do not hold. It files nothing and signs nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock at the start of each quarter, or the regulatory manager |
| How people meet it | An application: the Assets and compliance desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's outage system: the reliability return with every interruption of the quarter and every line of the format worked out, in one read, which carries the customers served from the network model; and the list of returns, to find the latest quarter's return awaiting preparation |
| Changes | Saves a draft of the return. The draft files nothing and leaves the status of the return and every outage as they were |
| State | Written. Not yet built on a cluster |

## What it does

- Given no return's id, as on a run by the clock, lists the returns awaiting preparation and prepares the one the system marks as the latest quarter's. It never takes an earlier quarter's return in its place.
- Reads the return, every time. One read gives the period and the due date, the customers served, every electricity interruption whose start falls in the quarter with its standing (counted, planned, momentary or cannot be counted) and a sentence, the water and gas outages kept apart, the sums, the three indices, the 12 lines of the regulator's format each with its figure, source, standing and sentence, and the records missing.
- Writes one row for each of the 12 lines, in order, with the system's figure digit for digit, its source and its sentence. The mark is the system's standing: from the records, excluded, missing or not stated.
- Gives each interruption left out of the indices, planned or momentary, with the system's reason.
- Lists an interruption that cannot be counted as missing, with the system's sentence, and gives the indices as the system works them out without it.
- Names an interruption that sits exactly on a limit, such as one of exactly 3 minutes, which counts.
- Keeps water and gas outages off the return.
- Works out no figure again: CAIDI is the system's, never SAIDI over SAIFI from the two rounded figures.
- Saves the return as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the regulatory manager to check and file; or records are missing.

## What it does not do

- File, submit or sign the return, or change its status.
- Put in a customer count, a device, an end time or a signatory that the records do not hold.
- Move an interruption from one standing to another, or put a left-out or missing interruption back into the indices.
- Name a cause of an interruption that the records do not show.
- Guarantee the same words on every run. The return is a draft for the regulatory manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The utility's outage system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The return's read already gives every interruption, the customers served and the format, so the agent reads no outage apart and no part of the network system. The list of returns is used only when a message names no return.
- The Assets and compliance desk, which sends the return's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_reliability_return` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft reliability return. For the regulatory manager. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each line of the format, and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Reliability Return Preparation (automation)".
- **The form.** One field, "Reliability return": the return's id, or empty for the latest quarter's return awaiting preparation.
- **What a run does.** One work step hands the agent the message "Prepare reliability return" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, at 06:00 on the first day of February, May, August and November, the first day after a quarter ends. The schedule leaves the field empty, so the message is "Prepare reliability return ." and the agent lists the returns and prepares the latest quarter's return. One test sends exactly that message.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the utility holds after each, and one real start by the clock.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `REL-301`, the quarter 1 Aug 2026 to 31 Oct 2026, due 15 Dec 2026. Five interruptions counted: SAIDI 36.39, SAIFI 0.72, CAIDI 50.69 over 1,177 customers served. The planned `OUT-7016` and the momentary `OUT-7015` (2 minutes) are left out with the reason; `OUT-7014`, exactly 3 minutes, counts; the water outage `OUT-7011` is not part of the return. Line 12, the signatory, is not stated. Proposal: for the regulatory manager to check and file.
- `REL-302`, the quarter 1 May 2026 to 31 Jul 2026, 77 days past its due date. `OUT-7021` holds no customer count and names no device: listed as missing, and the indices (SAIDI 19.32, SAIFI 0.25, CAIDI 76.82) are worked out without it. Proposal: for the regulatory manager, records are missing.
- The message with no id: the agent lists the returns and prepares `REL-301`, the latest quarter's, not `REL-302`.
- `REL-309`: the system holds no such return. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented, the regulator included.

## Where it stops for a person

The regulatory manager checks the return, signs it and files it with the regulator, and settles any record that is missing. The agent decides nothing and changes nothing.
