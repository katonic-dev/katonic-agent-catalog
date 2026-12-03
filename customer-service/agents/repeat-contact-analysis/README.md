# Repeat Contact Analysis

For one month that has ended, reads every contact the service desk logged, so that the service quality lead starts from a complete picture: the customers who came back on the same matter within 7 days, with each contact, the days between and the reason the adviser recorded, and the month's repeat rate against its target, each with the support system's sentence. A contact with no matter cannot be told. It writes to no customer and no adviser.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The service quality lead, with the month to analyse |
| How people meet it | Work Room, Automations |
| Reads from | The company's support system: the month's contact log with every repeat contact rule worked out, in one read |
| Changes | Saves a draft repeat contact analysis. The draft sends nothing and changes no contact |

## What it does

- Reads the month's contacts, every time. One read gives what the support system worked out: the repeat rate, each customer and matter with a repeat and each contact with no matter, each with a standing and a sentence.
- Writes one row for each finding, with the system's sentence and its standing as the mark: within target, above target, repeat or cannot tell. It works out no count, no count of days and no percentage of its own.
- Counts a contact on the same matter exactly 7 days after the one before as a repeat, and one 8 days after as not a repeat.
- Gives a repeat rate exactly at the target of 10.0% as within it.
- Gives the reason the adviser recorded on each repeat contact, and says so where none was recorded.
- Says a contact with no matter cannot be told, and matches it to no other contact.
- Saves the analysis as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no repeat contact in the month; the repeat contacts to review; the repeat rate above target first; or the contacts with no matter first.

## What it does not do

- Write to a customer or an adviser.
- Change a contact or its matter.
- Work out a count, a count of days or a rate of its own, or give a reason the records do not hold.
- Judge an adviser or a customer.

## What you set up

- No model: the workflow has no model step.
- The company's support system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the support system's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A month the support system holds no log for, or a month not ended, ends the run at its read step, with the support system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Repeat Contact Analysis".
- **The form.** One field, "Month": the month whose contacts are analysed.
- **What else starts it.** Nothing else: the service quality lead starts it once a month has ended.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- July 2026: 8 contacts and no repeat; CLG-4804 came 8 days after CLG-4801 on the same matter, which is not a repeat. Proposal: no repeat contact in the month.
- August 2026: CLG-4816 came exactly 7 days after CLG-4813 on CMR-4813, a repeat; 1 of 10 contacts, 10.0%, exactly the target. Proposal: the repeat contacts to review.
- September 2026: three repeats on CMR-4821 and CMR-4825, one with no reason recorded; 30.0%, above the target. Proposal: the repeat rate above target first.
- October 2026: CLG-4833 holds no matter, so it cannot be told. Proposal: the contacts with no matter first.
- June 2026: the support system holds no contact log for that month. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The service quality lead decides what to follow up for each customer who came back and for a rate above its target, and has a matter recorded where a contact has none. The agent decides nothing, judges no one and changes nothing.
