# Code Enforcement Case File

For a reported violation, prepares the case file: the violation as reported, the premises and the business the registry holds there, the earlier violations of the same kind at the premises in the 24 months before, the inspections, the enforcement steps taken, the money the business and its owner owe and the options the enforcement policy lists for the next step, so that the licensing manager sees the whole case at once. It serves no notice, sets no fine and decides no outcome.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A violation report recorded in the licensing system, or a member of the licensing team |
| How people meet it | A violation report starts it. Staff can also start it from Work Room, Automations, with the form |
| Reads from | The authority's licensing system: the violation report with each part of its case file worked out, in one read |
| Changes | Saves a draft case file. No notice was served, no fine set and the case is still open. |

## What it does

- Reads the violation report as its case file, every time, in one read.
- Writes one row for each part of the file with the system's sentence and standing: the violation reported, the premises and the business, earlier violations here, inspections here, enforcement steps taken, money owed and the options under the enforcement policy.
- Shows an earlier violation one day before the window of 24 months, which makes no repeat.
- Where the report names another business than the one the registry holds at the premises, shows both and chooses neither, and gives no option until the licensing manager settles it.
- Where the enforcement policy does not cover the kind of violation, says so and lists no option.
- Saves the case file as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the licensing manager.

## What it does not do

- Serve or draft a notice, set a fine, close the case or choose the next step.
- Count a window of its own or list an option the policy does not give.
- Say a breach happened beyond what the report records, or who is to blame.

## What you set up

- No model: the workflow has no model step.
- The authority's licensing system, connected as an imported API, with the 2 operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_enforcement_case_file`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Code Enforcement Case File". One field, "Violation report": the violation report's id.
- **What else starts it.** A webhook. When a violation is reported, the arrival `violation-report` calls the workflow's webhook with the report's id. On the simulated authority, `POST /admin/simulate/violation-report` makes one arrive, numbered from `ENF-5651`. Each of the three that arrive in turn is a repeat breach, so EP-2 gives the options.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft enforcement case file. For the licensing manager. Not issued.", a five-column table (the first column is # and the second is called Part of the file) with one row for each part, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences; no model writes it.
- **A violation report the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `ENF-5601`: a first breach: the earlier violation ENF-5582 is one day before the window of 24 months, so EP-1 gives advice or a warning letter.
- `ENF-5602`: a repeat breach: ENF-5581 is inside the window and a warning letter has been sent, so EP-2 applies; the fine OWE-1505 is unpaid past its due date and is set out apart.
- `ENF-5603`: a formal notice served on 21 Oct 2026 to comply by 18 Nov 2026, and a visit on 25 Nov 2026 found it not complied with: EP-3 lists works in default or a referral for a prosecution.
- `ENF-5604`: the report names BUS-2136 at PRM-1107 and the registry holds BUS-2104 there: the records disagree, and no option is given until the licensing manager settles it.
- `ENF-5605`: amplified music in the street is not a kind the policy covers: EP-6 lists no option and the case goes to the licensing manager.
- `ENF-5699`: the system holds no such violation report. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The licensing manager chooses the next step from the options and decides the outcome: only the manager has a notice served, a fine set or the case closed, and settles a business the records disagree on. The agent decides nothing and changes nothing.
