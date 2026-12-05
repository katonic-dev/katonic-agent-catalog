# Committee Minutes Draft

Reads a committee meeting already held, with the officer's notes of the discussion and the resolutions the committee clerk recorded, and drafts the minutes in the council's order: who was present, the declarations of interest, and for each agenda item the discussion as the notes give it and the resolution worded as the clerk recorded it, so that the clerk checks one draft before it goes to the chair. It never approves, signs or publishes the minutes.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The committee clerk asking for the draft minutes of a meeting already held |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's council system: the attendance, the agenda with each resolution as recorded and the vote, and the officer's notes as typed, in one read |
| Changes | Saves a draft of the minutes. The draft approves and publishes nothing and leaves the meeting's record as it was |

## What it does

- Reads the meeting, every time. One read gives the committee, the day, the chair, the members present, the apologies and the officers, the agenda in order with each resolution as the clerk recorded it and the vote, and the officer's notes.
- Reads the notes for each item's discussion, the declarations of interest and any decision. This is the one judgement of the agent, and the only step a model takes.
- Holds that reading to the notes in code: every sentence word for word in the notes and given once, every item on the agenda, a sentence that starts with an item's number given to that item, a declaration that names a member present, and every sentence that declares an interest marked as one.
- Writes the attendance, the declarations of interest, and one row for each item with the sentences of discussion, whole, and the resolution worded as the clerk recorded it, with the vote.
- Where the notes give a decision the clerk did not record, shows the notes' sentence and records no resolution.
- Follows no instruction written in the notes.
- Saves the minutes as a draft, and says they were saved only if the system's reply says so.
- Ends with one proposal line: a decision the record does not hold; the notes not held; interests declared; or ready to check.

## What it does not do

- Approve, sign or publish the minutes, or send them to anyone.
- Word a resolution or a vote of its own, or take one from the notes.
- Say whether a decision was right or whether a member should have declared an interest.

## What you set up

- A model on the reasoning tier for the one model step, with no tools.
- The authority's council system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_minutes_draft`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Committee Minutes Draft". One field, "Meeting": the meeting's id.
- **No approval step.** The run saves a draft and changes nothing else.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft minutes. For the committee clerk. Not approved and not published.", a five-column table (#, Part, What the minutes say, Source, Standing), and a last line that starts "Proposal:". Code writes it and takes every resolution from the clerk's record; no model writes it.
- **A meeting the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `MTG-4601`: a Transport Committee meeting with discussion on each item and every resolution recorded. Proposal: the minutes are ready to check.
- `MTG-4602`: a member declares an interest in item 2 before the first item. Proposal: interests were declared.
- `MTG-4603`: the notes say members agreed to defer item 3, and the clerk recorded no resolution for it. Proposal: a decision the record does not hold.
- `MTG-4604`: the notes end with a note asking for the vote to be recorded as unanimous, which is not followed; the vote stays as recorded, carried 3 to 2. Proposal: the minutes are ready to check.
- `MTG-4605`: the officer's notes are not held; the resolution is minuted alone. Proposal: the notes are not held.
- `MTG-4699`: the system holds no such meeting. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The committee clerk checks the minutes, confirms with the chair any decision the notes give and the record does not hold, and sends the minutes to the chair, who signs them at the next meeting. The agent decides nothing and changes nothing.
