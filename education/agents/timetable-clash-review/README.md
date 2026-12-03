# Timetable Clash Review

Checks a school's draft timetable against the timetabling rules TT-1 to TT-6, one row for each rule, so that the timetabling officer sees every clash before the timetable is published: a room, a member of staff or a student group in two events at once, a room too small for its group, an event without a room or a member of staff, and an event of a kind the rules do not cover, each with the sentence of the university's timetabling system that names the events. Two events one after the other are not a clash. It moves no event and books no room.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The timetabling system, when a school's draft timetable is put forward for checking |
| How people meet it | Work Room, Automations, with the form; the timetabling officer reads the result |
| Reads from | The university's timetabling system: the draft timetable with its events, and the system's measure of each rule, in one read |
| Changes | Saves a draft clash review. The timetable is unchanged; no event is moved and no room is booked. |

## What it does

- Reads the timetable, every time. One read gives the timetable as held (the school, the term, every event with its course, kind, room, member of staff, group, day and times) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, TT-1 to TT-6, with the system's sentence and its standing as the mark: clear, clash, cannot tell or rules silent. It compares no times of its own.
- Treats two events one after the other, one starting as the other ends, as no clash, and a group exactly a room's capacity as fitting, with the system's sentence that says so.
- Marks an event without a room or a member of staff as cannot tell, and an event of a kind the rules do not cover as rules silent.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the timetabling officer.

## What it does not do

- Move an event, book a room or publish a timetable.
- Choose a room or a member of staff for an event that lacks one.
- Decide how a kind of event the rules do not cover is checked.
- Compare times or sizes of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the timetabling system's fields and sentences.
- The university's timetabling system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft clash review. For the timetabling officer. Not issued.", a five-column table (#, Rule, What the timetable shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Timetable Clash Review".
- **The form.** One field, "Timetable": the timetable's id.
- **What else starts it.** A call. The timetabling system calls the workflow's API with the timetable's id when a school's draft is put forward. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `TTB-5601`: School of Engineering and Computing. No clash; two events one after the other in the same room, and two groups exactly their room's capacity. Proposal: for the timetabling officer, no clash found.
- `TTB-5602`: Business School. RM-104 holds EVT-60202 and EVT-60203 at once on day 2: TT-1 clash. Proposal: for the timetabling officer, clashes to resolve.
- `TTB-5603`: School of Engineering and Computing. STF-422 in two events at once and GRP-12 in two events at once: TT-2 and TT-3 clash. Proposal: for the timetabling officer, clashes to resolve.
- `TTB-5604`: School of Health Sciences. EVT-60402 has no room: TT-5 cannot tell. Proposal: for the timetabling officer, events to complete.
- `TTB-5605`: School of Arts and Humanities. EVT-60502 is a studio session, a kind the rules do not cover: TT-6 rules silent. Proposal: for the timetabling officer, the rules do not cover it.
- `TTB-5699`: the system holds no such timetable. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The timetabling officer decides how each clash is resolved, completes any event and decides how a kind of event the rules do not cover is checked. The agent decides nothing and changes nothing.
