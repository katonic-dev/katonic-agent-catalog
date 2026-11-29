# Switching Plan and Permit Review

Sets a switching plan submitted for checking against the utility's switching rules, one row for each rule, so that the control engineer sees at once where the plan stands: what the plan and the system's measure of each rule show, and whether the rule is met. It approves nothing, issues no permit and operates nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A switching plan being submitted for checking, or handed to it |
| How people meet it | An application: the Outage and field desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's outage system: the switching plan with the system's measure of each of the eight switching rules, in one read |
| Changes | Saves a draft review. The draft leaves the status of the plan and the network model as they were |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the switching plan, every time. One read gives the plan as submitted (the work, the isolation points, the window, the planned outage, the steps in order, the permit and its holder, the customers the plan says are off, the life-support customers it names, the author and the checker) and the system's measure of each rule, with a standing and a sentence.
- Writes eight rows, SR-1 to SR-8, each with the system's sentence and its standing as the mark: met, not met, not stated, disagree or rules silent. It judges no rule again.
- Names the steps a rule turns on by the plan's id and the step's number.
- Where the plan's count of customers off supply and the network model's count differ, shows each figure after its source and chooses neither.
- Names every life-support customer off supply by id and premises, in the row of its rule and in the summary.
- Marks every rule rules silent for a plan on the gas or water network, and judges nothing in it against a rule.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the control engineer, complete; back to the planner; or for the control manager, the rules do not cover it.

## What it does not do

- Approve or reject a plan, issue or cancel a permit, or operate a device.
- Change a plan, its steps, or the network model.
- Mark a rule by its own count or its own reading.
- Fill in an earth, a permit, a checker or a backup arrangement the plan does not hold.
- Guarantee the same words on every run. The review is a draft for the control engineer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The utility's outage system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The plan's read already gives each rule's text and the skills of the permit holder's crew, so the agent reads neither the rules apart nor the assets system.
- The Outage and field desk, which sends the plan's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_switching_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft switching plan review. For the control engineer. Not issued.", a five-column table (the first column is # and the fifth is called Mark) with one row for each rule, and a last line that starts "Proposal:".
5. The eight tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Switching Plan and Permit Review (automation)".
- **The form.** One field, "Switching plan": the plan's id.
- **What a run does.** One work step hands the agent the message "Review switching plan" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a plan is submitted for checking at the utility, the arrival `switching-plan` calls the workflow's webhook with the plan's id. On the invented utility, `POST /admin/simulate/switching-plan` makes one arrive, numbered from `SWP-8051`. Such a plan names no planned outage yet, so its review marks SR-7 not met and goes back to the planner.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the utility holds after each, and one real start by the arrival.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `SWP-8001`: work on `TX-624` through `SEC-1214`. All eight rules met: earthed at step 3 before the permit at step 4, the plan and the model both give 88 customers. The customers behind the normally open tie switch `TS-701` are not counted. Proposal: for the control engineer, complete.
- `SWP-8002`: work on `TX-641`. SR-1 not met (`LV-6411` is not in the model), SR-2 not met (the earth is step 5, after the permit at step 4), SR-6 not met (`UP-4112`, on life support, is not named with a backup). Proposal: back to the planner.
- `SWP-8003`: maintenance of the gas governor `GOV-902`. The rules cover the electricity network only: every rule is marked rules silent. Proposal: for the control manager, the rules do not cover it.
- `SWP-8004`: the plan says 45 customers and the model gives 61, marked disagree with both figures; the plan was checked by its own author. Proposal: back to the planner.
- `SWP-8099`: the system holds no such plan. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The control engineer decides on the plan and issues the permit to work. Where two counts disagree, the planner settles it. A plan the rules do not cover goes to the control manager. The agent decides nothing and changes nothing.
