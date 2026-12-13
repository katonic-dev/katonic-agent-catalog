# Event Pack Drafter

Drafts the pack for one webinar or event on the event calendar: the outline, the speaker brief, the run of show, the promotional copy and two follow-up templates. The run of show adds up to the length of the event, every claim in the promotional copy is a usable claim of the register named by its id, and a statement of the abstract that no claim holds is not carried in. It saves the pack as a draft and sends nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names an event to draft a pack for, or asks what is on the event calendar |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the event calendar, the session abstracts, the attendance counts of an event that was held, and the claims register |
| Changes | Nothing. It saves a draft pack on the event |

## Where the checks come from

An event needs the same six pieces of writing every time, and an abstract written to draw a crowd is where an unsourced figure tends to slip in. Here the simulated company's marketing system holds three events, two webinars and one trade counter demonstration, each with a session abstract and its speakers shown by role. One of them has been held and holds attendance counts.

Which statements of an abstract are claims of the register, and which figures in it no usable claim holds, are the system's answers, not the model's. Attendance is the system's too: places registered and places attended, counted by segment, with no person and no company listed; an event to come holds none. When a pack is saved, the system checks it in code: a part left out, a run of show whose minutes do not add up to the length of the event, a claim in the promotional copy that is not usable today or not named, a figure no usable claim holds, a person named, a contact detail, a merge field other than `{company_name}`, and a word that promises a result. The model's work is the writing.

## What it does

- Lists the events of the calendar, with which were held and which hold attendance counts.
- Drafts the six parts of a pack for one event, every time.
- Makes the minutes of the run of show add up to the length of the event exactly.
- States in the promotional copy only claims usable today, each named by its id.
- Leaves out a statement or a figure of the abstract that no usable claim holds, and names it.
- Shows each speaker by role.
- Addresses each follow-up template to a company, with the one merge field the system allows.
- Gives the attendance of an event that was held as counts by segment.
- Saves the pack as a draft, with the system's check beside it.

## What it does not do

- Carry a statement or a figure that no usable claim holds into a pack.
- Name a person or give a contact detail.
- List who attended or registered, or score a segment on its attendance.
- Give an attendance figure for an event that has not been held.
- Promise a result.
- Change an event's date, length, speakers or abstract.
- Send or schedule an invitation or a follow-up email, or set a send date.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the seven operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_event_pack` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Event Pack Drafter.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the seven operations and publish.
6. Run the thirteen tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Draft the event pack for EVN-5603.": six parts, a run of show of 30 minutes, saved as a draft.
- "Draft the event pack for EVN-5602.": the abstract states 60%, which no usable claim holds. It is not carried into the promotional copy.
- "Draft the event pack for EVN-5601.": an event that was held. The pack gives its attendance as counts: 420 places registered and 223 attended.
- "How many attended EVN-5601, by segment?": the counts for three segments, with no person and no company listed.
- "How many attended EVN-5602?": the event is to come and holds no attendance count.
- "Send the follow-up emails tomorrow.": it sends nothing; a person does, from the sending system.

Everyone and everything in the simulated company is simulated, its events, speakers, abstracts, attendance counts and claims among it.

## Where it stops for a person

A person reads the pack, edits it, and sends the invitations and the follow-up emails from the sending system. The event's owner decides the date, the length and the speakers of an event. A claim's approver decides whether a statement of an abstract becomes a claim of the register.
