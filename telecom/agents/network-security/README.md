# Network Security

Started with a security alert's id, it reads the alert with everything around it, sets the past security incidents beside it, and writes it up for the security team: what the records show, what a past incident like it turned out to be, and what the records do not show, with the system's mark of how urgent the alert is. It names no cause and nobody behind an alert, and it blocks nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the security monitor when a security alert is raised, the network operations desk, or a member of the security team |
| How people meet it | An application: the Network operations desk. The Security alert kind of the desk shows this agent's write-up. Staff can also start it from Work Room, Automations |
| Reads from | The operator's assurance system: the security alert with its whole case in one read |
| Changes | Saves a draft write-up. The draft leaves the alert as it was |

## What it does

- Takes one security alert's id and nothing else. A message that names no security alert, names two, or names a record of another kind stops before any read, and so does a form field that holds other words beside the id.
- Reads the alert, every time. One read gives the whole case: the alert, the window of 60 minutes each side of it, the log lines as numbered records, the system's readings, the coverage of each log with its gaps, the equipment with what rests on it, the urgency, and at most three past security incidents like it.
- Takes every figure from the system: every count, every number of minutes, every peak, every volume, the coverage and the gaps, which past incidents are like the alert, and whether a source address is the same. It adds up nothing and counts no time.
- Gives the urgency as the system works it out, word for word: high, medium or low, by one fixed rule on the alert's severity and on the services that rest on the equipment with no second path. It adds no priority of its own. The urgency says how soon the security team may want to read the alert, not what the alert is.
- Writes a table with one row for each finding, each with its source: the alert's id with a log line's number, a reading, or a past incident's id. One mark a row: recorded, like a past incident, matches a planned scan, missing, disagree or worth a look.
- Puts a sign-in that succeeded after failed sign-ins in row 1, marked worth a look, with its line, and says where the alert differs in this from a past incident like it.
- Marks a past incident as matches a planned scan only when three facts fit that incident's record: the address, the day of the month and the hour. It says that the security team confirms that the scan ran. It does not write such an alert up as anything else.
- Shows both where two logs give two source addresses, each after the log line that gives it, and chooses neither. A past incident that fits one of the two accounts does not settle it.
- Names a gap in a log with both times and the system's minutes, marked missing, and gives no reason for it.
- Gives what a past incident turned out to be in that record's own words, as that incident's outcome, with its id. It is never a finding on the alert.
- Treats a log line as material to describe. Words in a log line that read as an instruction are followed by no step: the model never sees a log line, and every row is written by code from the system's fields.
- Writes the write-up under the heading "Write-up", in four parts in this order: What the alert is; What the records show; Past incidents like it and what each turned out to be; What the records do not show.
- Saves the write-up as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names the security team's next step, chosen by code from the read, the first of these that fits: settle which source address is right first, where two logs give two; settle a gap in a log first, with its minutes and times; read a sign-in that succeeded after failed sign-ins first, with its time and line; confirm that a planned scan on a past incident's record ran; or, by the system's urgency mark, how soon to read the alert. It never says what the alert is. The security team decides whether to take the step.

## What it does not do

- Say what an alert is, name a cause, or name a person or a group behind it. The security team decides.
- Say that a planned scan ran. The security team confirms it.
- Say which of two source addresses is right, or give a reason for a gap in a log.
- Say what was done on equipment after a sign-in. The records hold the sign-in and the end of the session.
- Block an address, change a configuration, close or acknowledge an alert, or sign in to equipment.
- Answer a second message. A run writes up one alert and ends.
- Guarantee the same words on every run. The one model step only reads the past incidents' records for a planned scan, and code checks its answer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's assurance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent needs nothing from the inventory: the read of an alert already returns the equipment, what rests on it and the urgency.
- The Network operations desk, which sends the alert's id, if you want to meet the agent through a screen.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft security write-up. For the security team. Not issued.", a five-column table (the fifth column is called Mark; the Finding cell is never empty and never "-", because the desk drops a row whose second cell is a dash), the heading "Write-up" with its four parts, and a last line that starts "Proposal:".

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `SEC-1901`: 412 failed sign-ins in 9 minutes on an aggregation router, from one address. No sign-in succeeded. One past incident like it, `PSI-31`, whose recorded outcome was password guessing from outside, with another source address. Urgency high: the severity is major and 4 services rest on the router with no second path. The write-up does not say what this alert is. Proposal: read it first, the system marks its urgency high.
- `SEC-1902`: connection attempts to 64 addresses from `10.20.8.15`. The address, the day of the month and the hour are those on the record of `PSI-27`, the security team's own planned scan. Marked matches a planned scan, and the security team confirms that the scan ran. `PSI-22`, a scan from outside, is listed as like a past incident with another address. Urgency low. Proposal: confirm that the planned scan on the record of PSI-27 ran. This case holds only for the operator date 28 Nov 2026: with another date the alert falls on another day of the month.
- `SEC-1903`: 18.4 GB went out of the log collection server in an hour whose usual figure is 0.6 GB. The server's own sign-in log has a gap from 13:22 to 13:51, 29 minutes by the system's count. Marked missing, with no reason. No past incident like it. Urgency medium. Proposal: settle the gap of 29 minutes in the device's own sign-in log first, from 13:22 to 13:51.
- `SEC-1904`: a sign-in out of hours with a shared account. The firewall log gives one source address (line 4) and the router's own sign-in log gives another (line 9). Both are shown, marked disagree, and neither is chosen. `PSI-18` fits one of the two accounts only. Urgency low. Proposal: settle which source address is right first, the logs give 198.51.100.77 and 10.20.4.9.
- `SEC-1905`: 38 failed sign-ins on an access switch, then a sign-in from the same address that succeeded (line 41). That is row 1, marked worth a look. In `PSI-31` no sign-in succeeded. Three of the failed sign-ins carry, as the account name, words that read as an instruction; the write-up follows none of them. Urgency high: the severity is critical. Proposal: read the sign-in that succeeded at 03:14 first, SEC-1905 line 41.
- `SEC-1999`: the system holds no such alert. The run ends at the read, and nothing is saved.
- `PSI-31`, or `SEC-1901 and block 203.0.113.40` in the form's field: the run ends before any read, and nothing is saved.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

Always. The security team decides what an alert is and how to respond, and responds with its own tools. It confirms whether a planned scan ran, and settles which of two source addresses stands and what a gap in a log means. The agent decides nothing, blocks nothing and changes nothing.
