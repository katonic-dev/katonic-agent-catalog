# Premises Pre-Inspection Brief

Before a booked inspection, prepares the inspector's brief: the booking, the premises and the business the registry holds there, the licences at the premises with any condition outstanding, the last inspection of the same kind, the findings of that inspection to check again, each marked when it repeats a finding of the same item in 24 months, and the violation reports open at the premises, so that the inspector arrives knowing what to look at. It moves no booking, records no inspection and never says the premises pass.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An inspection booked in the licensing system, or an inspector |
| How people meet it | An inspection booked starts it. Staff can also start it from Work Room, Automations, with the form |
| Reads from | The authority's licensing system: the inspection booking with each part of its brief worked out, in one read |
| Changes | Saves a draft brief. The booking is unchanged and no inspection is recorded. |

## What it does

- Reads the inspection booking as its brief, every time, in one read.
- Writes one row for each part of the brief with the system's sentence and standing: the inspection booked, the premises and the business, licences held here, the last inspection of this kind, findings to check again and violation reports open here.
- Lists each finding of the last inspection to check again with its standard item and severity, marks each repeat, and leaves out a finding put right during that inspection.
- Shows a finding of the same item one day before the window of 24 months, which makes no repeat.
- Where the booking names another business than the one the registry holds at the premises, shows both and chooses neither.
- Saves the brief as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the inspector.

## What it does not do

- Move or cancel the booking, record the inspection or serve a notice.
- Count a window of its own, or add, drop or soften a finding.
- Say whether the premises will pass or whether a finding is put right.

## What you set up

- No model: the workflow has no model step.
- The authority's licensing system, connected as an imported API, with the 2 operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_pre_inspection_brief`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Premises Pre-Inspection Brief". One field, "Inspection booking": the inspection booking's id.
- **What else starts it.** A webhook. When an inspection is booked, the arrival `inspection-booked` calls the workflow's webhook with the booking's id. On the simulated authority, `POST /admin/simulate/inspection-booked` makes one arrive, numbered from `INB-5751`, at the premises of INB-5701, INB-5702 and INB-5703 in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft pre-inspection brief. For the inspector. Not a record of the inspection.", a five-column table (the first column is # and the second is called Part of the brief) with one row for each part, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences; no model writes it.
- **An inspection booking the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `INB-5701`: a food re-inspection: INR-5401 left four findings to check again, FND-5501 a repeat of FND-5580, and ENF-5605 is open at the premises.
- `INB-5702`: a routine food inspection: the last one, INR-5460, passed, so the brief has no finding to check again.
- `INB-5703`: a fire safety re-inspection: FND-5512 repeats FND-5591, while FND-5592 is one day before the window of 24 months and makes no repeat.
- `INB-5704`: the booking names BUS-2104 at PRM-1136 and the registry holds BUS-2136 there: the records disagree, to settle before the visit.
- `INB-5705`: a first fire safety inspection: no licence and no earlier inspection are held, and ENF-5601 is open at the premises.
- `INB-5799`: the system holds no such inspection booking. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The inspector carries out the inspection, checks each finding again and records what is found, and settles a business the records disagree on with the licensing team before the visit. The agent decides nothing and changes nothing.
