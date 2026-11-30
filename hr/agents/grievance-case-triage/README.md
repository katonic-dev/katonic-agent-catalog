# Grievance Case Triage

Sets out a grievance when it is raised, from the records and the grievance rules GR-1 to GR-7, one row for each point, so that the employee relations lead decides the route and the hearer from a complete picture: the informal or formal stage, the last dates to acknowledge, to meet or hear and to decide, each met, due, overdue or late as the system works it out in working days, the hearer the rules give and whether that person or the next manager up has a conflict of interest, the specialist route by the category alone, and the other grievances of the last 12 months that name the same people. A note withheld as holding personal details is a personal data point in a row of its own. It weighs no fact, says nothing on who is right, appoints no hearer and changes no status.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A grievance being raised, or the grievance handed to the desk |
| How people meet it | A grievance: the Employee relations desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: the grievance with the raiser and the people it is about, the records of receipt, the steps recorded or booked, the line manager's own manager, the related grievances and the system's measure of each point, in one read |
| Changes | Saves a draft grievance triage. The draft changes no status and appoints no hearer |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the grievance, every time. One read gives the grievance as held (the raiser, the category, the people it is about, whether the formal stage was asked for in writing, each record of receipt, the summary line, the acknowledgement, any meeting or hearing, the status) and what the system worked out: the stage, each last date with its standing, the hearer and the next manager up with any conflict, the specialist route, each related grievance, and a standing and a sentence for each.
- Writes one row for each point the system measures, with the system's sentence and its standing as the mark. It judges no row again and counts no working day.
- Marks a step recorded or booked on its last date as met and in time.
- Where the hearer the rules give, or the next manager up, has a conflict of interest, names the record that makes it in a row of its own, and names no one in that person's place.
- Routes a grievance to the equality case specialist by its category alone, and never names, guesses or asks for a protected characteristic.
- Lists each related grievance of the last 12 months with its id, status, category and the person in common, counted when open or investigated, and never gives its raiser.
- Where two records of receipt give different dates, shows each last date after its record and chooses neither.
- Where the rules hold nothing for the case, such as a grievance raised by a person who has already left, marks the rows rules silent and works out no stage, last date or hearer from a guess.
- Names a note withheld as holding personal details in a row of its own, marked personal data point, without saying or guessing what it holds.
- Saves the triage as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the informal stage as routed; the formal stage as routed; a hearer to appoint; to the equality case specialist; the records disagree; or the rules do not cover it.

## What it does not do

- Weigh a fact, say who is right, name a motive, judge credibility or guess the outcome.
- Appoint a hearer, close a grievance, record an outcome or change a status.
- Read or ask for the raiser's statement, the evidence, a witness account or a withheld note.
- Use, guess or give a protected trait, or name the raiser of a related grievance.
- Guarantee the same words on every run. The triage is a draft for the employee relations lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The triage read already gives the raiser, the people named, the line managers and the related grievances, so the agent does not list grievances. Do not attach the grievance list: it gives every grievance with its raiser, and the agent must not name the raiser of a related grievance.
- The Employee relations desk, which sends the grievance's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_grievance_triage` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft grievance triage. For the employee relations lead. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Point cell is never a dash) with one row for each point, and a last line that starts "Proposal:".
5. The fifteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Grievance Case Triage (automation)".
- **The form.** One field, "Grievance": the grievance's id.
- **What a run does.** One work step hands the agent the message "Triage grievance case" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a grievance is raised, the arrival `grievance-raised` calls the workflow's webhook with the grievance's id. On the invented company, `POST /admin/simulate/grievance-raised` makes one arrive, numbered from `GRV-5870`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `GRV-5801`: the informal stage, the meeting booked on its last date (in time), a resolved grievance of the same raiser listed and not counted. Proposal: the informal stage as routed.
- `GRV-5802`: a grievance about the raiser's line manager, whose own manager is in conflict too. Proposal: a hearer to appoint.
- `GRV-5803`: the harassment or discrimination category, routed to the equality case specialist by the category alone; an open grievance about the same person counted; a note withheld. Proposal: to the equality case specialist.
- `GRV-5804`: the form handed to the line manager and the HR team's log give different dates of receipt; every last date in disagreement. Proposal: the records disagree.
- `GRV-5805`: raised by a person who has already left, on which the rules say nothing. Proposal: the rules do not cover it.
- `GRV-5806`: the formal stage with Charter Day left out of every count, and the hearing overdue. Proposal: the formal stage as routed.
- `GRV-5899`: the system holds no such grievance. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The employee relations lead reads the triage, decides the route, appoints the hearer and settles a disagreement between two records of receipt. The hearer decides the grievance. The agent decides nothing, weighs nothing, judges no one and changes nothing.
