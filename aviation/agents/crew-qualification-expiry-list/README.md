# Crew Qualification Expiry List

Lists one crew member's qualifications against a window of 60 days, for the crew training manager: each with the date it is valid to and the planned duties after it lapses.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The crew training manager asking for one crew member, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's crew system: one read of the crew member with each qualification measured |
| Changes | Saves a draft qualification expiry list on the crew member. It removes no one from a duty |

## What it does

- Reads one crew member with each qualification the crew training office records and the date it is valid to.
- Gives one row for each: the date, the days left, and the planned duties of the draft rosters that fall after the day it lapses.
- Marks a qualification lapsed when its date has passed, lapses in 60 days when it falls within 60 days (exactly 60 included), and current otherwise.
- Marks a qualification with no date recorded cannot tell.
- Saves the list as a draft and proposes what the crew training manager looks at first.

## What it does not do

- Remove a crew member from a duty, change a roster or stand anyone down.
- Judge a crew member's fitness or health, or read a medical record.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the crew system's fields and sentences.
- The company's crew system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft qualification expiry list. For the crew training manager. Not a removal from duty or a judgement of fitness.", a five-column table (the first column is # and the fifth is called Mark) with one row for each qualification, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Crew Qualification Expiry List".
- **The form.** One field, "Crew member": the crew member's id, such as CRM-000.
- **What else starts it.** Another system can start it by a call with the crew member's id, for example each week for each crew member.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `CRM-2102`: every qualification current; recency 61 days.
- `CRM-2101`: a medical certificate 20 days from lapsing, duties after it; qualifications to renew.
- `CRM-2103`: recency exactly 60 days left; qualifications to renew.
- `CRM-2104`: recurrent training lapsed; a qualification lapsed.
- `CRM-2105`: a medical certificate with no date; qualification records to complete.
- `CRM-2199`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The crew training manager decides how each qualification is renewed and whether a roster changes, and has a qualification with no date completed.
