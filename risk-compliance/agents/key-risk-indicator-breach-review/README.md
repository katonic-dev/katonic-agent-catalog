# Key Risk Indicator Breach Review

Reads a unit's key risk indicators at a month-end reading and prepares the breach review, so that the risk owners state the cause and the action from a complete picture: one row for each indicator with its reading against the threshold and, for a breach, the trend, the incidents and open issues linked to its risk and the risk owner, each with the sentence of the company's risk system. It states no cause and changes no threshold.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The risk system, when the month-end indicators of a unit are read |
| How people meet it | Work Room, Automations, with the form; the risk manager reads the result |
| Reads from | The company's risk system: the breach review as opened, the indicator readings and thresholds, the incident log and the issue tracker, in one read |
| Changes | Saves a draft indicator breach review. The indicators, the incident log and the issue tracker are unchanged; no cause is stated and no threshold is changed. |

## What it does

- Reads the breach review, every time. One read gives the review as opened (the unit, the reading) and what the system worked out: one standing and one sentence for each indicator.
- Writes one row for each indicator of the unit, with the system's sentence and its standing as the mark: over threshold, at threshold or within.
- Gives, for each breach, the last three readings and whether the latest is up, down or the same.
- Lists the incidents logged against the risk in the 90 days to the reading, and the open issues against its controls.
- Names the risk owner who states the cause and the action.
- Keeps a reading at the threshold as at threshold, never a breach.
- Saves the indicator breach review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- State a cause or set an action.
- Change a threshold or rate a risk.
- Link an incident logged after the reading, or a closed issue.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the risk system's fields and sentences.
- The company's risk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft indicator breach review. For the risk manager. No cause stated.", a five-column table (#, Indicator, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Key Risk Indicator Breach Review".
- **The form.** One field, "Indicator breach review": the indicator breach review's id.
- **What else starts it.** A webhook. When the month-end indicators of a unit are read, the arrival `indicator-readings` calls the workflow's webhook with the indicator breach review's id. On the simulated company, `POST /admin/simulate/indicator-readings` makes one arrive, numbered from `RXKB-5901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXKB-5101`: Lost-time injuries are over their threshold of zero, with an injury at press 4 logged in the window. Proposal: for the risk owners, state the cause and the action for each indicator over its threshold.
- `RXKB-5102`: Forklift near misses read exactly at their threshold: at threshold, not a breach. Proposal: for the risk owner, an indicator is at its threshold: read the next reading before it is called a breach.
- `RXKB-5103`: Bank detail changes with no call-back are over their threshold, and an issue is open against the call-back control. Proposal: for the risk owners, state the cause and the action for each indicator over its threshold.
- `RXKB-5104`: Late direct-material deliveries over their threshold at the September reading, before the missed coil delivery was logged. Proposal: for the risk owners, state the cause and the action for each indicator over its threshold.
- `RXKB-5105`: The finance system was up all month: every indicator of IT is within its threshold. Proposal: for the risk manager, every indicator is within its threshold: nothing to raise.
- `RXKB-5199`: the system holds no such indicator breach review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The risk owners state the cause and the action for each breach, and the risk manager decides whether a threshold is reviewed. The agent decides nothing, writes to no one and changes nothing.
