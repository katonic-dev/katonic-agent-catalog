# Candidate Screening Summary

When a candidate's application to a requisition is complete, sets out each numbered criterion of the requisition as met, not met or not shown, so that the hiring manager starts from a complete picture: from the application, the documents the recruiter recorded as seen, the references and the panel's recorded interview scores against the expected rating set before the interview, each as the company's people system works it out. It compares a candidate only with the requisition's criteria. It gives no overall score, no ranking and no word about the person. It shortlists, rejects and interviews no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A candidate's application being complete, or the candidate handed to the desk |
| How people meet it | A screening summary: the Hiring and onboarding desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: the requisition's criteria, the candidate by id only, the application, the documents seen, the references, the interview with the expected ratings and the panel's scores, and the system's measure of each criterion, in one read |
| Changes | Saves a draft screening summary. The draft shortlists and rejects no one |

## What it does

- Reads the application, every time. One read gives the case as held (the criteria and how each is shown, the work history, the documents seen, the references, the expected ratings with the time each was recorded, the panel's scores and outcome) and what the system worked out: the months of each experience criterion by each record that gives dates, the panel's average for each interview criterion against the expected rating, and a standing and a sentence for each criterion.
- Never sees what it must not use. The system keeps the candidate's name, every protected field (date of birth, sex, marital and family status, nationality, photo, health) and the panel's notes out of the read.
- Writes one row for each criterion the system measures, in the requisition's order, with the system's sentence and its standing as the mark: met, not met, not shown, disagree, rules silent, fairness point or personal data point. It judges no row again and works out no months or average.
- Marks months equal to the criterion, and an average equal to the expected rating, as met. Anything the requisition does not name, such as months between two roles, takes no row and is not mentioned.
- Where the application and a reference give different months, shows both and chooses neither.
- Where an expected rating was recorded after the interview started, marks the criterion rules silent and names the two times as a fairness point in a row of its own, accusing no one.
- Names a panel note the system withheld as holding personal details as a personal data point, and never quotes or describes it.
- Gives the same summary for two candidates whose records differ only in the withheld fields.
- Saves the summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every criterion met; back to the recruiter for what is not shown; a criterion not met; the records disagree; or the rules do not cover it.

## What it does not do

- Shortlist, reject or interview anyone, or tell a candidate anything.
- Give an overall score, a total or a ranking, or compare one candidate with another.
- Use, guess or give a protected trait. The system keeps them out of the read, and no step writes one.
- Work out months, an average or a margin of its own, or mark a row by its own reading.
- Judge a person, or name a motive the records do not show.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent holds no list of candidates: it summarises one candidate at a time and compares no one with anyone.
- A tool approval policy that auto-approves `save_screening_summary`: it saves a draft only.
- The Hiring and onboarding desk, which sends the candidate's id and the requisition's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the contract the desk reads.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`, each for `REQ-5101`:

- `CAN-5201`: every criterion met, criterion 5 exactly on the expected rating. Proposal: every criterion met.
- `CAN-5202`: the certificate not held, exactly 36 months of experience, an average 0.5 under the rating, and a panel note withheld. Proposal: a criterion not met.
- `CAN-5203` and `CAN-5204`: twins whose records differ only in the withheld fields. Both: the certificate and criterion 5 not shown. Proposal: back to the recruiter for what is not shown, for both.
- `CAN-5205`: 60 months by the application, 26 by the reference: disagree. Proposal: the records disagree.
- `CAN-5206`: an expected rating recorded at 15:10 for an interview that began at 14:00: rules silent and a fairness point. Proposal: the rules do not cover it.
- `CAN-5299`, or `CAN-5201` for `REQ-5102`: the run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The hiring manager decides whether a candidate goes forward and settles a disagreement between two records. The recruiter or the HR officer reads a withheld panel note in the people system. The agent decides nothing, judges no one and changes nothing.
