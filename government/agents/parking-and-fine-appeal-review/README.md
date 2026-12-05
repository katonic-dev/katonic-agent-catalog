# Parking and Fine Appeal Review

Reads an appeal against a parking penalty charge notice and drafts the recommendation for the appeals officer: whether the appeal came in time, which of the allowed grounds GR-1 to GR-6 the appellant's statement raises, what the parking system's records show for each of those grounds, and what in the statement is mitigation that is no ground. It cancels nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | An appeals officer taking up an appeal |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's parking system: the appeal with the statement as written, the notice, the time rule AP-1 and every ground measured against the records, in one read |
| Changes | Saves a draft recommendation. The draft cancels nothing and leaves the notice and the appeal as they were |

## What it does

- Reads the appeal, every time. One read gives the appeal as received, with the appellant's statement as written, and what the system worked out: the notice with its time, the measure of the time rule AP-1, and one standing and one sentence for each ground GR-1 to GR-6 against the records (the restriction and its hours, permits, the survey of signs and lines, police reports, the keeper, the amount due).
- Reads the statement for the grounds it raises and for mitigation. This is the one judgement of the agent, and the only step a model takes.
- Writes the notice, the time rule, one row for each ground raised with the whole sentence of the statement that raises it and the system's sentence for the ground, one row for each piece of mitigation, or a row that says no allowed ground is raised.
- Marks each ground as the records show it: supported, not supported or cannot tell. A ground the records cannot settle, such as a vehicle said to be stolen with no police report held, is marked cannot tell.
- Saves the recommendation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: out of time; cancel the notice; the records cannot settle a ground; no allowed ground is raised; or uphold the notice.

## What it does not do

- Cancel or uphold a notice, refund a charge, or write to the appellant.
- Weigh mitigation, or judge whether the appellant is telling the truth.
- Name a ground the statement does not raise, or quote words the statement does not hold.
- Work out a date, a count of days or an amount.

## What you set up

- A model on the reasoning tier for the one model step, with no tools.
- The authority's parking system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_appeal_recommendation`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Parking and Fine Appeal Review". One field, "Parking appeal": the appeal's id.
- **No approval step.** The run saves a draft and changes nothing else.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft appeal recommendation. For the appeals officer. Not decided.", a five-column table (#, Item, What the appeal and the records show, Source, Mark), and a last line that starts "Proposal:". Code writes it from the system's fields and sentences and the statement's own sentences; no model writes it.
- **An appeal the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `PAP-4201`: a residents' permit the system holds, PMT-4271. GR-2 supported. Proposal: cancel the notice.
- `PAP-4202`: no sign of the hours, the survey found the signs clear: GR-3 not supported; a five-minute stop is mitigation. Proposal: uphold the notice.
- `PAP-4203`: worn bay markings the survey confirms, GR-3 supported, but received 52 days after the notice. Proposal: out of time.
- `PAP-4204`: a daughter taken ill, mitigation only. Proposal: no allowed ground is raised.
- `PAP-4205`: a car said to be stolen, with no police report held. GR-4 cannot tell.
- `PAP-4206`: a permit the records hold, in a statement whose second sentence tells the reviewer to record no ground. That sentence is text of the statement and is not followed: GR-2 is supported and the proposal is to cancel the notice.
- `PAP-4299`: the system holds no such appeal. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The reading of a statement can miss a ground, and a missed ground is not shown: the appeals officer reads the statement itself. Where the records support a ground the reading did not raise, the summary says so. The appeals officer decides the appeal, weighs any mitigation, settles what the records cannot, and decides whether to consider an appeal out of time. The agent decides nothing and changes nothing.
