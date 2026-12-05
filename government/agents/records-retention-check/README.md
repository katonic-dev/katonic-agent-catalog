# Records Retention Check

Reads one file series against the authority's retention schedule and lists, file by file, what is due on the day of the check, so that the records manager sees at once which files are due for disposal, which for review, which are not yet due, which are on hold, and which the schedule cannot settle. Every date is the records system's. It destroys, transfers and reviews nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The records manager taking up a file series |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's records system: the series with its class of the schedule and what is due for each file, in one read |
| Changes | Saves a draft check. The draft leaves the series and its files as they were |

## What it does

- Reads the series, every time. One read gives the series as kept (its class of the retention schedule and each file with the day it was closed and any legal hold) and what the system worked out: a sentence on the series and its class, and for each file the day it falls due and a standing with a sentence.
- Writes a first row for the series, then one row for each file with the system's sentence and its standing as the mark: due for disposal, due for review, not yet due, on hold or cannot tell.
- Sets out a file under a legal hold with the hold's reason, and never calls it due for disposal.
- Sets out a file past its day that an open information request or ombudsman enquiry names as on hold, with the request or the enquiry. Once that is answered, the file is due again.
- Where the series has no class of the schedule, says the schedule cannot settle its files and gives no date.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing is due; files are due for disposal; files are due for review; or the schedule cannot settle a file.

## What it does not do

- Destroy, transfer or review a record, or lift a legal hold.
- Work out a date of its own, or take a class from another series.

## What you set up

- No model: the workflow has no model step.
- The authority's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_retention_check`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Records Retention Check". One field, "File series": the series' id.
- **No approval step.** The run saves a draft and changes nothing else.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft retention check. For the records manager. Nothing destroyed.", a five-column table (#, File, What the schedule says, Source, Mark) with the series row first, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences.
- **A series the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `FSR-4601`: complaint files kept 6 years; every file closed within the 6 years or still open. Nothing is due.
- `FSR-4602`: older complaint files: two past their 6 years and one that falls due on the day of the check, all due for disposal.
- `FSR-4603`: contract files: one due for review, one past its day but held for a claim that is not settled.
- `FSR-4604`: market trader files, a series with no class of the schedule. Cannot tell.
- `FSR-4605`: complaint files past their 6 years: one named in an open information request and one in an open ombudsman enquiry, both on hold; one named in a request already answered, due for disposal.
- `FSR-4699`: the system holds no such series. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The records manager decides whether a file due for disposal is destroyed, reviews each file due for review, decides about a legal hold, and settles the class of a series the schedule does not cover. The agent decides nothing and changes nothing.
