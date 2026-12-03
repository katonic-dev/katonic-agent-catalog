# Roster Check

Checks a draft roster against the working time rules and the company's own staffing rules, and lists each breach with the rule, the colleague and the shift. The manager who owns the roster changes it.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the rostering tool with a roster number. Staff can also start it from Work Room, Automations with a roster or a site |
| How people meet it | Inside the company's own system: the rostering tool calls it and shows the list |
| Reads from | The company's rostering records: the list of rosters, the draft roster with its colleagues and shifts, and the working time and staffing rules |
| Changes | Saves its check as a draft on the roster. The draft changes no shift |

## What it does

- Reads the rules, each with its number, its title and its limit, and then the roster.
- Goes through the roster rule by rule, in code: shift length, rest between shifts, weekly hours, breaks, the limits for young workers, the weekly rest day, a shift manager at every trading time, two people to open and to close, and a first aider at every trading time.
- Lists each breach with the rule number and title, the colleague's number, the shift's number, the day and the figures the roster shows, in the order of the rules.
- Treats a figure exactly on a limit as keeping the rule, and does not list it.
- Says so plainly when the roster keeps every rule.
- Saves the check as a draft and writes the reply only when the records say the check it built was applied.
- Ends on one fixed line: "This check lists breaches. The manager who owns the roster changes it."

## What it does not do

- Allocate, move, swap or shorten a shift, or say who should cover. A message that asks for any of these stops before any roster is read.
- Propose a change to the roster.
- Rate a colleague, or say anything about one. A colleague is a number and a role.
- Publish a roster. It is not given the operation that does.
- Use a rule of its own, or the working time rules of any country. The records give the rules.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's rostering records, connected as an imported API, with the 4 operations listed for it in [`agent.yaml`](agent.yaml): list the rosters, read one roster, read the rules, and save a check as a draft.
- Your own rules. The simulated company's rules are in [`../../policy-library/working-time-and-staffing-rules-v1.2.md`](../../policy-library/working-time-and-staffing-rules-v1.2.md). Its working time rules are the company's statement of the rules of a simulated country: put your own in their place.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

Every breach is worked out by code from the shift times and the limits the rules give, and code writes the reply. A roster the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. To let the rostering tool call it, publish the workflow and call it through the platform's public API with the roster number. The key and the workflow id go in the tool's settings, never in a file.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, roster week 2026-11-30 to 2026-12-06). The right answers are in the draft rosters section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `RS-261130-R014`: two breaches. `C-01407` has 10 hours 30 minutes of rest before shift `SH-R014-19` (WT-2), and shift `SH-R014-39` of `C-01409` is 7 hours with no break (WT-4).
- `RS-261130-R047`: two breaches. Shift `SH-R047-46` of the young worker `C-04712` ends at 23:00 (WT-7), and on Sunday no shift manager is on shift from 16:00 to 17:00 (SR-1).
- `RS-261130-S103`: two breaches. `C-10306` is rostered for 49 hours (WT-3), and on Thursday only `C-10301` is on shift at the opening time (SR-2).
- `RS-261130-R022`: no breach.
- `RS-261130-R063` and `RS-261130-S106`: no breach. Each sits exactly on a limit in three places: 11 hours of rest, a shift that ends at 22:00, a week of 48 hours.
- `R-031`: the records hold no roster for that site, and nothing is saved.
- Ask it to move a shift or to publish the roster. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The manager who owns the roster changes it and publishes it. The agent lists breaches and proposes nothing.
