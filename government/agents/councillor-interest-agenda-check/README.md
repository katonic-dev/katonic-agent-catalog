# Councillor Interest Agenda Check

For the agenda of a meeting to come, reads every item against the register of members' interests of the members who sit on the committee, and lists each register entry that names a business or a premises an item concerns, or a district it covers, with the members who have no register entry, so that the monitoring officer checks each one with the member before the meeting. It makes no finding about any councillor.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The monitoring officer asking for the interest check of an agenda |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's council system: an agenda read against the register of members' interests, in one read |
| Changes | Saves a draft check draft. No finding is made about any member and the agenda is unchanged. |

## What it does

- Reads the agenda against the register, every time, in one read.
- Writes one row for the meeting, one for each entry that touches an item (or the item with none found), and one for each member with no register entry, with the system's sentence and standing.
- Keeps an entry in the area (a home in a district the item covers) apart from a possible interest.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the monitoring officer.

## What it does not do

- Make a finding about any member.
- Tell a member to leave the meeting or not to vote.
- Change the register or the agenda.

## What you set up

- No model: the workflow has no model step.
- The authority's council system, connected as an imported API, with the 2 operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_agenda_interest_check`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Councillor Interest Agenda Check". One field, "Agenda": the agenda's id, such as AGD-4701.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft interest check. For the monitoring officer. No finding is made about any member.", a five-column table (the first column is # and the second is called Meeting, item or member) with one row for each part, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences; no model writes it.
- **A agenda the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `AGD-4701`: no register entry of the six members touches either item.
- `AGD-4702`: a trustee of the youth club a grant is for, and a member who owns the land an item is about.
- `AGD-4703`: a member's home is in the district a conservation area appraisal covers.
- `AGD-4704`: a member of the committee has no entry in the register.
- `AGD-4799`: the system holds no such agenda. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The monitoring officer obtains any missing register entry, checks each listed entry with the member, and decides what is raised before the meeting. The agent decides nothing and changes nothing.
