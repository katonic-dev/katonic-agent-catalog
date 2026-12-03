# Client Meeting Brief

For each of a relationship manager's meetings the next day, it writes one brief: what the client holds and owes, recent contacts, anything in progress with the bank, and public news, each point with its source.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The bank's announcement of each meeting booked: one run for each meeting of the next day. It can also be started for one meeting by its id |
| How people meet it | Through the bank's own system: the brief goes to the relationship manager |
| Reads from | The bank's client meetings system, its customer records (credit exposure) and its press archive |
| Changes | Nothing in the bank's records. It saves a brief as a draft. Nothing is sent |
| Website page | [katonic.ai/use-cases/banking-client-meeting-brief-agent](https://www.katonic.ai/use-cases/banking-client-meeting-brief-agent) |

## What it does

- Takes one meeting by its id and reads it, with the bank's date of reading. A meeting already held, or past, gets no brief.
- Reads what the client holds across the bank, the bank's credit exposure, the recorded contact and any complaint, and searches the press archive for the client's family name or the company's first word, then reads the articles found.
- Has one model step say whom each article is about and what kind of news it is, and whether a note of the earlier contact raises something to handle with care. Code holds that answer to the texts and to the client's record: an article counts as about the client only where it gives the client's street or town.
- Writes the brief in a fixed order, every line in code from the systems' fields: summary, position, in progress, recent contact, public news, what to raise with care, talking points, questions, sources. Every point has its source.
- Saves the brief as a draft, and says so only if the system's reply says it was applied.

## What it does not do

- Contact a client or a colleague, or change a record, a meeting or a contact note.
- Give a view on whether the bank should lend to, keep or leave a client.
- Say that a client did what an article reports. It says what the article reports.
- Brief several meetings in one run, or a date. Each meeting is one run, so another manager's meeting is never in a brief.
- Read more than three articles for one client. Any others found are named as not read.

## What you set up

- A model for the Reasoning tier, used by the one model step.
- The bank's client meetings system, its customer records and its press archive, each connected as an imported API, with the seven operations listed in [`agent.yaml`](agent.yaml) and no others.
- A subscription to the bank's event for a meeting booked, pointed at the workflow's webhook, if you want it to run by itself. It also runs from Work Room, Automations with the meeting's id.

## Build it

The steps, the code of each Code step and how to build them by hand are in [`workflow/README.md`](workflow/README.md). [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The reply must keep the shape [`instructions.md`](instructions.md) sets: a heading line, "Draft brief. Internal. For the relationship manager. Not sent.", the nine sections in order and a last line that starts "Saved:". Code writes it; change `workflow/step.py` and the instructions together.
2. The tests are in [`tests.yaml`](tests.yaml). The workflow answers the four that brief one meeting or stop on a meeting the system does not hold, and leaves out the four it cannot be in; `workflow/README.md` says which and why.

## Try it

Against the simulated bank at its starting data, started with `BANK_TODAY=2026-11-24`: tomorrow is Wednesday 25 Nov 2026. Reset the meetings system before each try (`POST /admin/reset/crm`), because each one saves a draft:

- `MTG-1001`, 09:30, Valdis Orrenmoor (`CUS-1007`): adverse press (ART-6001, ART-6002), one account of 19,279.32, and an earlier meeting where he asked how fast money can move to a Quenmark account. The brief points the manager to compliance before the meeting.
- `MTG-1002`, 11:00, Pinecrest Tooling Works Ltd (`CUS-1018`): loan application LAP-8003 in progress, an existing loan of 180,000, and good news only (ART-6012).
- `MTG-1003`, 14:30, Tobias Wrenfield (`CUS-1011`): nothing new. Deposits and a pension, 36,246.22 in all.
- `MTG-1099`: the meetings system holds no such meeting. The run stops at the read and saves nothing.

Everyone and everything in the simulated bank is made up.

## Where it stops for a person

The relationship manager reads the brief and decides what to say. Press coverage that touches a client is agreed with compliance before the meeting. The agent contacts no one.
