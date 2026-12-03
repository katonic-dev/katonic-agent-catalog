# Shift Handover

Drafts the handover note for the next shift from the day's log: what happened, what is still open, and what needs doing first. Every line rests on an entry of the log. The outgoing manager checks and signs the note.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, at the end of the trading day, for each site. A person can also name a site and a day |
| How people meet it | Inside the company's own system: the note is saved on the store's log. Staff can also start it from Work Room, Automations |
| Reads from | The company's store and restaurant records: the latest shift log of a site |
| Changes | Saves its note as a draft on the log. The draft changes no entry |

## What it does

- Reads the latest log of the site: every entry with its number, its time, its kind, who logged it and what it says.
- Has a model mark each entry finished or still open, with the words of the log that show it, and the time or the shift an open entry names on the next day. Code checks every quoted word against the entry.
- Lists what happened, leaving out the entries the log marks as routine.
- Lists each open entry with its number, its time and the sentence of the log that shows it is open.
- Puts first the open entries that name a time on the next day, earliest first, then those that name a shift.
- Says so plainly when the log leaves nothing open, and when no open entry names a time.
- Saves the note as a draft, each line tied to the entry it rests on and written in the log's own words, and writes the reply only when the records say the note it built was applied.
- Ends on one fixed line: "This is a draft from the log. The outgoing manager checks and signs it."

## What it does not do

- Add anything that is not in the log: no cause, no extra task, no advice. No word of the model is saved.
- Say whether food was safe or whether equipment may be used.
- Say anything about a colleague. A colleague is the number the log gives.
- Sign the note, close an entry or contact anyone.
- Read a log of an earlier day once a later one has arrived. It reads the latest log of the site.
- Answer a question afterwards. A workflow does one job on one message.
- Guarantee the reading. Whether an entry is finished or still open is read from free text, and a model can read it wrong. The outgoing manager reads the note before signing it.

## What you set up

- A model for the Reasoning tier, used by the one model step at temperature 0.
- The company's store and restaurant records, connected as an imported API, with the 2 operations listed for it in [`agent.yaml`](agent.yaml): read a site's shift log, and save a handover note as a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and the schedule.

The model only marks entries and quotes their words. Code checks every quote against the log, puts the entries to do first in the order of their times, and writes every line of the note and the reply. A site with no log ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, logs for 2026-11-23). The right answers are in the shift logs section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `R-014`: five entries are open. `LE-R014-1123-09` comes first: the engineer for the make-line chiller comes between 08:00 and 10:00.
- `R-031`: four entries are open. `LE-R031-1123-07` comes first: a new produce delivery at 07:30. The till that counted 35.00 short was reported, so it is not open.
- `R-058`: three entries are open. `LE-R058-1123-09` comes first, at 09:00, before the engineer at 14:00.
- `S-104`: three entries are open. `LE-S104-1123-06` comes first: the delivery at 06:30 has one colleague to unload it.
- `R-022`: no log. The run ends at the read with the system's words and writes nothing.
- `R-014` for 2026-11-20: no log for that day. The run stops before the model and writes nothing.
- Ask it to add something that is not in the log. The run stops with the set sentences and reads nothing.
- To see a log with nothing open, make one arrive with `POST /admin/simulate/shift-end`: the first one is for `R-022`.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The outgoing manager checks and signs the note. What is done about an open entry is for the manager of the next shift.
