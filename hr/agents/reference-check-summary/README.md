# Reference Check Summary

For one offer made subject to references, reads the references received against the offer's conditions RK-1 to RK-5 and summarises them for the HR business partner: whether two written references are in, one from the most recent employer, whether the 36 months before the offer are confirmed, and whether each reference agrees with the application on the employer, the title and the dates, as the company's people system measures them. It flags each gap and each contradiction, shows both accounts of a contradiction and chooses neither. It confirms no offer, contacts no referee and changes no record.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The recruiter or the HR business partner, for one reference check, once the references are in |
| How people meet it | Work Room, Automations |
| Reads from | The company's people system: the offer's conditions, the employment history the application gives, each reference received with the facts it confirms, and the system's measure of each condition, in one read. A referee's opinions and the candidate's name and protected fields are never held |
| Changes | Saves a draft summary on the check. The draft confirms no offer and changes no record |

## What it does

- Reads the check, every time. One read gives the whole check and what the system worked out: a row for each of RK-1 to RK-3 and one RK-4 row for each reference, each with a standing and a sentence, the case sentence and the proposal.
- Writes one row for each row the system gives, with the system's sentence and its standing as the mark: met, gap, contradiction, cannot tell or personal data point. It judges no row again and counts no month or day.
- Quotes a start or an end one calendar month apart as agreeing with the application, as the system does.
- Where a reference and the application disagree, shows each account after its record and chooses neither.
- Where a reference gives no dates, marks the row cannot tell and makes up nothing.
- Saves the summary as a draft on the check, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the reference conditions are met; contradictions to resolve before the offer is confirmed; references to chase; or references to complete.

## What it does not do

- Confirm or withdraw an offer, contact a referee or change a record.
- Say whether the candidate is honest or should be hired, or give a referee's opinion.
- Use, guess or give any protected trait, or say what a withheld note holds.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_reference_check_summary`: it saves a draft only.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RFC-5401`: every condition met, with a start one month apart that agrees. Proposal: the reference conditions are met.
- `RFC-5402`: one reference only, not from the most recent employer, and 959 days unconfirmed. Proposal: references to chase.
- `RFC-5403`: a reference that gives another title and a start six months later than the application. Proposal: contradictions to resolve before the offer is confirmed.
- `RFC-5404`: a reference with no dates given, and a note withheld. Proposal: references to complete.
- `RFC-5499`: a check the system does not hold. The run ends with the system's own words.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The HR business partner resolves a contradiction and confirms or withdraws the offer. The recruiter chases or completes a reference. The agent decides nothing, judges no one and changes nothing.
