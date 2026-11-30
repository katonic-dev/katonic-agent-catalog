# Berth and Yard Plan Review

For a day's berth and yard plan, sets out each berth's calls and their windows with any overlap, the crane split against the terminal's 10 quay cranes, the yard blocks at or above the occupancy threshold, the reefer plugs against the reefer containers on plug and due, and the distances between dangerous goods containers in the dangerous goods blocks, one row for each finding, each with the sentence of the operator's terminal system. Every dangerous goods pair the system measures as short or exactly on the table's distance is named in a row of its own. It changes no berth, moves no container and assigns no crane.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each day at 06:00, for that day's plan, or the terminal planning manager |
| How people meet it | A day's plan: the Port and terminal desk. The terminal planning manager can also start it from Work Room, Automations |
| Reads from | The operator's terminal system: the plan as built at 05:30 with the calls, windows and cranes, the TEU in each block, the reefers on plug and due, the dangerous goods containers in the yard, the engineering records of the date, and the system's measure of each row, in one read |
| Changes | Saves a draft plan review. The draft changes no berth, moves no container, assigns no crane and leaves the plan as it was |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the day's plan, every time. One read gives the plan as built (each call with its berth, window and cranes, the TEU held in each block, the reefers, the dangerous goods containers) and what the system worked out: each berth's overlaps, the crane periods with the peak, each block's occupancy, the reefer plugs needed against the plugs in service by each record, the dangerous goods pairs with their distances, and a standing and a sentence for each row.
- Writes one row for each berth, a quiet berth included, the crane split, each block at or above 85.0%, the reefer plugs, each dangerous goods pair the system gives a row and each container of a class the table does not hold, with the system's sentence and its standing as the mark: clear, conflict, at or above threshold, short, safety point, disagree or rules silent. It works out no overlap, occupancy, plug count or distance.
- Marks a call that starts the hour another ends, exactly 10 cranes, a pair exactly at the table's distance as clear, and names a block at exactly 85.0%, with the system's sentence.
- Gives no row to a block under the threshold, and gives the system's sentence on the blocks, which names the highest block under it, in the summary.
- Where the plan and an engineering record give different plugs in service, shows both and chooses neither.
- Where the class table holds nothing for a container's class, marks the row rules silent.
- Names every dangerous goods pair the system gives a row in a row of its own, and in the summary.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing to act on; yard findings to act on; a berth or crane conflict; a dangerous goods point first; or a record to settle first.

## What it does not do

- Change the berth plan, move a call to another berth or window, or move or place a container.
- Assign a crane or take one off, or change a plug or a block.
- Work out an overlap, an occupancy, a plug count or a distance of its own, or mark a row by its own reading.
- Judge a person, or name a cause or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for the terminal planning manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's terminal system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The plan read already gives the berths, the blocks and the cranes from the register and the engineering records of the date, so the agent reads neither the plan rules nor the register apart.
- The Port and terminal desk, which sends the plan's date, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_berth_and_yard_plan_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft berth and yard plan review. For the terminal planning manager. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Item cell is never a dash, and a quiet berth's row says no call in the 48 hours) with one row for each measure the system gives, and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Berth and Yard Plan Review (automation)".
- **The form.** One field, "Plan date (leave empty for today)": the plan's date as day, short month and year.
- **What a run does.** One work step hands the agent the message "Review the berth and yard plan for" with that date. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, each day at 06:00, half an hour after the terminal builds the day's plan. The clock leaves the date empty, and the agent asks the terminal system for the plan of the operator's day. The terminal system reads it as the operator's date and names the plan it read.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each date test, the draft the operator holds after each, and one real start by the clock.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `30 Nov 2026`: `VC-5121` starts on BER-31 the hour `VC-5120` ends (clear); 5 hours of overlap on BER-32; 11 cranes for two hours; BLK-A1 at 88.0% and BLK-A2 exactly at 85.0%, BLK-B1 at 84.5% not named; the plan and an engineering record disagree on the reefer plugs; a K2 and a K5 container 8.0 m apart against 12 m; a K8 container the class table does not hold. Proposal: a record to settle first.
- `29 Nov 2026`: a K3 and a K4 container 4.5 m apart against 6 m. Proposal: a dangerous goods point first.
- `28 Nov 2026`: 3 hours of overlap on BER-33; the cranes peak at exactly 10. Proposal: a berth or crane conflict.
- `27 Nov 2026`: the empty container block at 90.0%. Proposal: yard findings to act on.
- `26 Nov 2026`: every row clear. Proposal: nothing to act on.
- `1 Dec 2026`: no plan is held. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The terminal planning manager changes the berth plan, the crane split and the yard, and settles a disagreement between two records. The agent decides nothing, judges no one and changes nothing.
