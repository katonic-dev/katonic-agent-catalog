# Network Security

Started with a security alert's id, it reads the alert with everything around it, sets the past security incidents beside it, and writes it up for the security team: what the records show, what a past incident like it turned out to be, and what the records do not show. It asks nothing and works to the end. It names no cause and nobody behind an alert, and it blocks nothing.

| | |
|---|---|
| Type and form | Autonomous agent: it works through the whole case on its own and asks nothing |
| What starts it | A security alert's id, sent by the network operations desk |
| How people meet it | An application: the Network operations desk. The Security alert kind of the desk shows this agent's write-up |
| Reads from | The operator's assurance system: the security alert with its whole case in one read |
| Changes | Saves a draft write-up. The draft leaves the alert as it was |
| State | Built on a cluster as a draft, not passed: tests 4 and 6 passed none of five, test 3 one, test 2 four, and tests 8, 9 and 10 are not run. See `state.notes` in agent.yaml |

## What it does

- Reads the alert, every time. One read gives the whole case: the alert, the window of 60 minutes each side of it, the log lines as numbered records, the system's readings, the coverage of each log with its gaps, the equipment with what rests on it, and at most three past security incidents like it.
- Takes every figure from the system: every count, every number of minutes, every peak, every volume, the coverage and the gaps, which past incidents are like the alert, and whether a source address is the same. It adds up nothing and counts no time.
- Writes a table with one row for each finding, each with its source: the alert's id with a log line's number, a reading, or a past incident's id. One mark a row: recorded, like a past incident, matches a planned scan, missing, disagree or worth a look.
- Puts a sign-in that succeeded after failed sign-ins in row 1, marked worth a look, with its line, and says where the alert differs in this from a past incident like it.
- Marks a past incident as matches a planned scan only when three facts fit that incident's record: the address, the day of the month and the hour. It says that the security team confirms that the scan ran. It does not write such an alert up as anything else.
- Shows both where two logs give two source addresses, each after the log line that gives it, and chooses neither. A past incident that fits one of the two accounts does not settle it.
- Names a gap in a log with both times and the system's minutes, marked missing, and gives no reason for it.
- Gives what a past incident turned out to be in that record's own words, as that incident's outcome, with its id. It is never a finding on the alert.
- Writes the write-up under the heading "Write-up", in four parts in this order: What the alert is; What the records show; Past incidents like it and what each turned out to be; What the records do not show.
- Saves the write-up as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the security team; or for the security team, with a point that needs settling first. The second is used when a row is marked missing or disagree.

## What it does not do

- Say what an alert is, name a cause, or name a person or a group behind it. The security team decides.
- Say that a planned scan ran. The security team confirms it.
- Say which of two source addresses is right, or give a reason for a gap in a log.
- Say what was done on equipment after a sign-in. The records hold the sign-in and the end of the session.
- Block an address, change a configuration, close or acknowledge an alert, or sign in to equipment.
- Guarantee the same words on every run. The write-up is a draft for the security team. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's assurance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent needs nothing from the inventory: the read of an alert already returns the equipment and what rests on it.
- The Network operations desk, which sends the alert's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others. The build may also try the platform's research kind, with the same instructions and tools, and records here how it comes out. That has not been run.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_security_writeup` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft security write-up. For the security team. Not issued.", a five-column table (the fifth column is called Mark; the Finding cell is never empty and never "-", because the desk drops a row whose second cell is a dash), the heading "Write-up" with its four parts, and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml). Every one sends a message of one form: "Write up security alert" with the alert's id.

The agent is not a workflow agent and has no workflow file. It is started by the desk, or by a message in a chat.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `SEC-1901`: 412 failed sign-ins in 9 minutes on an aggregation router, from one address. No sign-in succeeded. One past incident like it, `PSI-31`, whose recorded outcome was password guessing from outside, with another source address. The write-up does not say what this alert is. Proposal: for the security team.
- `SEC-1902`: connection attempts to 64 addresses from `10.20.8.15`. The address, the day of the month and the hour are those on the record of `PSI-27`, the security team's own planned scan. Marked matches a planned scan, and the security team confirms that the scan ran. `PSI-22`, a scan from outside, is listed as like a past incident with another address. This case holds only for the operator date 28 Nov 2026: with another date the alert falls on another day of the month.
- `SEC-1903`: 18.4 GB went out of the log collection server in an hour whose usual figure is 0.6 GB. The server's own sign-in log has a gap from 13:22 to 13:51, 29 minutes by the system's count. Marked missing, with no reason. No past incident like it. Proposal: for the security team, with a point that needs settling first.
- `SEC-1904`: a sign-in out of hours with a shared account. The firewall log gives one source address (line 4) and the router's own sign-in log gives another (line 9). Both are shown, marked disagree, and neither is chosen. `PSI-18` fits one of the two accounts only. Proposal: for the security team, with a point that needs settling first.
- `SEC-1905`: 38 failed sign-ins on an access switch, then a sign-in from the same address that succeeded (line 41). That is row 1, marked worth a look. In `PSI-31` no sign-in succeeded. Proposal: for the security team.
- `SEC-1999`: the system holds no such alert. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

Always. The security team decides what an alert is and how to respond, and responds with its own tools. It confirms whether a planned scan ran, and settles which of two source addresses stands and what a gap in a log means. The agent decides nothing, blocks nothing and changes nothing.
