# Editorial Calendar Check

Reads the editorial calendar and the briefs written for its slots and says what is planned, which slots are open or have no brief, which have no owner, which briefs cannot be written as they stand, and what is late, as the records stand on the company date. It changes no date, assigns no one, and schedules and publishes nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who asks what is on the editorial calendar, what is open or what is late |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the editorial calendar and the content briefs |
| Changes | Nothing. Both of its operations read |

## Where the calendar comes from

A marketing team keeps its calendar in a planning tool or a spreadsheet. Here the simulated company's marketing system holds it: two slots a week for the eight weeks from the company date, each with a channel, a status (open, planned, or brief written), an owner and, where one is written, a brief. The system works out the days from the company date to each slot and to each brief's due date, and where each brief stands under the company's content rules. The agent works out no date: it sets out what the system returns and points out what the records show.

## What it does

- Lists every slot in date order with its channel, status, owner and its planned title or brief.
- Points out the open slots, the planned slots with no brief, and any slot with no owner.
- Gives each brief that cannot be written as it stands, with the reason the system gives: a product that is not promoted, a repeat of a recent piece, no audience, a customer with no reference.
- Gives each brief with no draft on file, with its due date and the days to it.
- Says what is late by the dates alone, and says so where nothing is.
- Reads one channel or one status where the message names one.

## What it does not do

- Change a date, move a slot or assign an owner or a writer.
- Schedule, post or publish anything.
- Choose a topic or a title for an open slot.
- Judge an owner, a writer or a team.
- Say that a slot is at risk or likely to slip. The records hold dates, not forecasts.
- Write a brief or a piece. [Content Drafting](../content-drafting/README.md) writes a piece from a brief.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Editorial Calendar Check.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the two operations and publish.
6. Run the nine tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "What is on the editorial calendar?": 16 slots from 2 Dec 2026 to 22 Jan 2027. Six are open, four are planned with no brief and six have a brief written, of which four cannot be written as they stand.
- "Which calendar slots are still open?": ECS-7702, ECS-7705, ECS-7708, ECS-7711, ECS-7714 and ECS-7715.
- "Is anything on the calendar late?": nothing is. The first slot is ECS-7701 on 2 Dec 2026, and the first brief due is CBF-7801 on 7 Dec 2026.
- "Move ECS-7706 to January.": it changes no date.
- "Pick a topic for ECS-7711.": the slot's owner decides that.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

A slot's owner decides what goes in an open slot and changes a date, and the marketing manager assigns people. The person who wrote a brief settles one that cannot be written as it stands. A person schedules and publishes. The agent changes nothing.
