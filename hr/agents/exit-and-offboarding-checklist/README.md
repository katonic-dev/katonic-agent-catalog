# Exit and Offboarding Checklist

Checks a leaver's offboarding when a resignation or an end date is recorded, from the records and the leaving rules OB-1 to OB-9, one row for each step, so that the HR operations officer chases the right person before and after the last day: the notice by the contract against the last day, the holiday owed or overtaken on the last day with its amount, the handover, each asset allocated, the access removal due on the last day, the final pay and its payroll month, the exit interview offer and the final statement. Each step is reported done, with who reported it and when, or open, due today or late, as the system works it out, and never verified. A final statement marked ready while an asset is still allocated is a control point in a row of its own, and a note withheld as holding personal details is a personal data point. It completes, marks and pays nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A resignation or an end date being recorded, or the leaver handed to the desk |
| How people meet it | A leaver: the Employee relations desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: the leaver record with the employee, each record of the resignation's receipt, the leave record, the base salary, the assets, the access removal, the final pay set-up, the exit interview offer, the handover, the final statement, the payroll month and the system's measure of each step, in one read |
| Changes | Saves a draft offboarding check. The draft completes no step and marks nothing |

## What it does

- Reads the leaver, every time. One read gives the leaver record as held (the employee, the reason, each record of the resignation's receipt, the notice in weeks, the last day, each asset, the access removal, the final pay set-up, the exit interview offer, the handover, the final statement) and what the system worked out: the notice end under each record of receipt, the holiday balance on the last day and its amount, each step's due date and state, the payroll month of the final pay, and a standing and a sentence for each step.
- Writes one row for each step the system measures, with the system's sentence and its standing as the mark. It judges no row again and counts no week, working day, balance or amount.
- Gives each step as reported done, with who reported it and when, or open, due today or late. It never calls a step verified or checked.
- Marks a last day exactly on the notice end as met, a holiday balance of 0.0 as nothing owed, and an asset allocated before the last day as open and not late.
- Gives the holiday owed or overtaken with its working, its amount and the daily rate, as the system writes them.
- Where the final statement is marked ready while an asset is still allocated, names the final statement, who marked it and when, in a row of its own, marked control point, and accuses no one.
- Where two records of the resignation's receipt give different dates, shows each notice end after its record and chooses neither.
- Where the rules hold nothing for the case, such as the notice of a fixed-term contract that ends on its end date, marks the row rules silent and works out no notice end from a guess.
- Names a note withheld as holding personal details in a row of its own, marked personal data point, and gives no reason for leaving beyond the record's own word.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: on track for the last day; steps to chase; hold the final statement; the records disagree; or the rules do not cover it.

## What it does not do

- Report a step done, mark an asset returned, remove access, set up or pay the final pay, or mark a final statement ready, paid or held.
- Say that a step was checked or verified.
- Give a reason for leaving, read what was said at an exit interview, or use, guess or give a protected trait.
- Accuse anyone of a control point, or judge a person.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The offboarding read already gives the employee, the leave record, the base salary, the assets, the access removal, the final statement and the payroll month, so the agent lists no leavers and reads neither the leave records nor the payroll apart.
- A tool approval policy that auto-approves `save_offboarding_check`: it saves a draft only.
- The Employee relations desk, which sends the leaver's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the contract the desk reads.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `LVR-5901`: 14 working days to the last day, holiday owed USD 900.00, three assets allocated and not yet late, the exit interview offered. Proposal: on track for the last day.
- `LVR-5902`: the notice ending exactly on the last day, nothing owed, and the final statement marked ready while the tablet is still allocated: a control point. Proposal: hold the final statement.
- `LVR-5903`: the notice short, holiday overtaken by 2.0 days, the scanner, the access and the exit interview late, and a note withheld. Proposal: steps to chase.
- `LVR-5904`: the line manager's mail record and the HR leaver record give dates of receipt a week apart, so the notice disagrees. Proposal: the records disagree.
- `LVR-5905`: a fixed-term contract ending on its end date, on which the notice rule is silent. Proposal: the rules do not cover it.
- `LVR-5999`: the system holds no such leaver. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

Each step's owner reports a step done, payroll marks the final statement, and the HR operations officer reads the check, chases each owner, decides whether to hold a final statement and settles a disagreement between two records with the line manager. The agent completes nothing, marks nothing, pays nothing and accuses no one.
