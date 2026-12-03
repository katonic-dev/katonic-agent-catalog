# Promotion Case Preparation

For one promotion nomination, reads the employee's records against the promotion criteria PM-1 to PM-6 and drafts the case for the promotion panel, with what is met and what is not: the grade step, the time in grade, the two latest yearly ratings, the mandatory training on the day of the nomination, any live formal warning and who nominated, as the company's people system measures them. Where the nomination and the grade history disagree it shows both and chooses neither, and where a record is missing it says so. It promotes no one, recommends no outcome and changes no record.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The line manager or the HR business partner, for one nomination |
| How people meet it | Work Room, Automations |
| Reads from | The company's people system: the nomination, the employee from the register, the grade history, the yearly ratings, the mandatory training records, the count of formal warnings live (never their detail), and the system's measure of each criterion, in one read |
| Changes | Saves a draft case on the nomination. The draft promotes no one and changes no record |

## What it does

- Reads the nomination, every time. One read gives the whole case and what the system worked out: one row per criterion with a standing and a sentence, the case sentence and the proposal.
- Writes one row for each row the system gives, with the system's sentence and its standing as the mark: met, not met, disagree, cannot tell or personal data point. It judges no row again and works out no figure.
- Quotes exactly 18 months in grade as meeting the rule, and reads the mandatory training as at the day of the nomination, as the system does.
- Where the nomination states another time in grade than the grade history, shows each account after its record and chooses neither.
- Where a rating or a training record is missing, marks the row cannot tell and makes up nothing.
- Says a formal warning is live without its detail, and names a withheld note in a row of its own.
- Saves the case as a draft on the nomination, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every criterion met; a criterion not met; the records disagree; or records to complete before the panel.

## What it does not do

- Promote anyone, change a grade or change a record.
- Recommend an outcome or weigh one criterion against another.
- Give a warning's detail, say what a withheld note holds, or use, guess or give any protected trait.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_promotion_case`: it saves a draft only.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `PRN-5601`: every criterion met, with exactly 18 months in grade. Proposal: every criterion met.
- `PRN-5602`: a grade skipped and a nomination by someone other than the line manager. Proposal: a criterion not met.
- `PRN-5603`: the nomination says 30 months in grade, the grade history 14. Proposal: the records disagree.
- `PRN-5604`: a rating not recorded and a training record that cannot be told, with a note withheld. Proposal: records to complete before the panel.
- `PRN-5605`: a live formal warning and a course overdue on the day of the nomination. Proposal: a criterion not met.
- `PRN-5699`: a nomination the system does not hold. The run ends with the system's own words.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The promotion panel decides on the promotion. The line manager settles a disagreement in the records, and the HR business partner completes a missing record. The agent decides nothing, judges no one and changes nothing.
