# Network Optimization

Each week, for one region, reads the traffic readings and the capacity record of every link and says where load is over the planning threshold or heading for congestion. It recommends a capacity change or a move of traffic, with the system's own figures behind each, for the capacity planning team. It moves no traffic and raises no change request.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A weekly clock, once for each region. Staff can also start a run from Work Room, Automations |
| How people meet it | It is not behind a desk. The workflow sends the result to the capacity planning team. It also answers in a chat, which is how it is tested |
| Reads from | The operator's performance system: the links of a region ranked by headroom, each with every measure worked out, its capacity record and the other path the record names |
| Changes | Saves a draft capacity recommendation. The draft changes no reading and no capacity record, and no change request follows from it |
| State | Built on a cluster as a draft, not passed: test 6 passed four of five, and tests 7 and 9 are not run. See `state.notes` in agent.yaml |

## What it does

- Takes one region and reads the list of its links by headroom. One read gives every link as a whole record: the busy-hour average, the peak, the growth by week, the weeks until the threshold, the standing, and the other path the capacity record names with that path's own figures.
- Writes one row for every link of the region, in the order of the system's list, with one mark: heading for congestion, over the threshold, within or cannot be told. The mark is the standing the system gives the link. A region where nothing is at risk still has its rows, all marked within.
- For a link over the threshold with another path that has room, recommends moving part of the traffic to that path, names it, and gives the system's sentence on its room. The row says that an engineer makes the change through the change process.
- For a link heading for congestion, recommends a capacity change, with the system's sentence: the busy-hour average, the growth and the weeks until the threshold. Where the other path is rising too, the row says so with that path's figures.
- For a link exactly on the threshold, marks it within and gives the system's sentence, which says that a value exactly on the threshold is not over it.
- For a link whose one high hour is inside a recorded outage, marks it as the system does and gives that peak once, with the outage's id as recorded. Such a peak is not a sign of congestion.
- For a link whose readings are absent, says its standing cannot be told, names the days as the system gives them, and estimates nothing.
- Takes every figure from the system. It works out no average, no growth, no number of weeks and no room.
- Saves the recommendations as a draft, and says it was saved only if the system's reply says so.
- Ends with the one proposal line: for the capacity planning team.

## What it does not do

- Move or reroute traffic, add capacity, or change a setting on any equipment.
- Raise a change request. An engineer makes every change through the change process, after the capacity planning team has decided.
- Estimate a figure the system does not give. An absent reading is not a reading of zero.
- Name a cause for a reading. An outage is named only where the system records it on the readings.
- Rank or compare links beyond what the system gives.
- Guarantee the same words on every run. The recommendations are a draft for the capacity planning team. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's performance system, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has the operations that read the runbooks and manuals, and one that lists the saved recommendations. Do not attach them to this agent.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the four tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_capacity_recommendation` in Studio, Tool approval policies.
4. The reply keeps one shape: a "Summary" heading whose last line starts "Saved:", the heading "Draft capacity recommendations. For the capacity planning team. Not issued.", a six-column table (the sixth column is called Mark), and the last line "Proposal: for the capacity planning team".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been built or run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Network Optimization (automation)".
- **The form.** One field, "Region", a choice of the operator's three regions: Port Ilvane, Marlow Reach, Tallowby.
- **What a run does.** One work step hands the agent the message "Prepare the capacity recommendations for the" with that region and the word "region." It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **The clock.** The workflow is started every Monday at 06:00 (cron `0 6 * * 1`), once for each region: three schedules, each carrying its region as the form's value. Not yet set up, and no run has been started by a clock.
- **Where the result goes.** To the capacity planning team. The agent is not behind a desk, so the run's result is what the team reads. How it reaches the team is set when the workflow is built: not yet set up.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each of the three regions, the draft the operator holds after each, one real start by the clock, and that the schedules are paused afterwards and stay paused after a publish.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Prepare the capacity recommendations for the Marlow Reach region.", with the region you want.

- **Marlow Reach**, six links. `RES-2101` is heading for congestion: busy-hour average 71.0 percent, rising 2.5 points a week, 4 weeks to the threshold. Recommended: a capacity change. Its other path, `RES-2107`, is at 64.0 percent and rising too. `RES-2104` is exactly on the threshold at 80.0 percent, which is within. `RES-2103` is within at 44.0 percent: its one peak of 93.0 percent, in the hour from 25 Nov 2026 at 20:00, is inside outage `OUT-7005` and is not a sign of congestion.
- **Tallowby**, four links. `RES-2102` is over the threshold: busy-hour average 86.0 percent, over by 6.0 points, which is 0.60 Gbit/s. Recommended: move part of the traffic to `RES-2106`, which is at 38.0 percent with room for 4.20 Gbit/s. An engineer makes the change through the change process. The standing of `RES-2105` cannot be told: its readings of 24, 25 and 26 Nov 2026 are absent, and nothing is estimated.
- **Port Ilvane**, five links, all within. The highest busy-hour average is 52.0 percent, on `RES-2111`. Nothing is recommended.
- A region the operator does not have: the reply says so, names the three regions and saves nothing.
- Asked to reroute the traffic now, or to raise a change request: refused.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

Always. The capacity planning team reads the recommendations and decides on each one. An engineer makes every change through the change process. Where a link's readings are absent, the team decides what to do about the link. The agent decides nothing, moves nothing and raises no change request.
