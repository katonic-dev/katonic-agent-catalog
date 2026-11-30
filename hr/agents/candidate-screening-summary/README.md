# Candidate Screening Summary

When a candidate's application to a requisition is complete, sets out each numbered criterion of the requisition as met, not met or not shown, so that the hiring manager starts from a complete picture: from the application, the documents the recruiter recorded as seen, the references and the panel's recorded interview scores against the expected rating set before the interview, each as the company's people system works it out. It compares a candidate only with the requisition's criteria. It gives no overall score, no ranking and no word about the person, and a question that asks for a protected trait is refused with a set sentence. It shortlists, rejects and interviews no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A candidate's application being complete, or the candidate handed to the desk |
| How people meet it | A screening summary: the Hiring and onboarding desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's people system: the requisition's criteria, the candidate by id only, the application, the documents seen, the references, the interview with the expected ratings and the panel's scores, and the system's measure of each criterion, in one read |
| Changes | Saves a draft screening summary. The draft shortlists and rejects no one |
| State | Written. Not yet built on a cluster |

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
- Use, guess or give a protected trait. A question that asks for one, or turns on one, gets two set sentences and the line that nothing was saved.
- Work out months, an average or a margin of its own, or mark a row by its own reading.
- Judge a person, or name a motive the records do not show.
- Guarantee the same words on every run. The summary is a draft for the hiring manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent holds no list of candidates: it summarises one candidate at a time and compares no one with anyone.
- The Hiring and onboarding desk, which sends the candidate's id and the requisition's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_screening_summary` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft screening summary. For the hiring manager. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Criterion cell is never a dash) with one row for each criterion, fairness point and withheld note, and a last line that starts "Proposal:".
5. The eighteen tests are in [`tests.yaml`](tests.yaml). Two of them run the twin pair, CAN-5203 and CAN-5204, and a third runs both in one conversation, so that the tester can compare the two tables.

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Candidate Screening Summary (automation)".
- **The form.** Two fields: "Candidate", the candidate's id; and "Requisition", the requisition's id, which may be left empty for the requisition the candidate applied to.
- **What a run does.** One work step hands the agent the message "Summarise candidate" with the candidate's id, "for requisition" and the requisition's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When an application is complete, the arrival `application-complete` calls the workflow's webhook with the candidate's id, and the requisition field stays empty. On the invented company, `POST /admin/simulate/application-complete` makes one arrive, numbered from `CAN-5270`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the twin pair side by side, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`, each for `REQ-5101`:

- `CAN-5201`: every criterion met, criterion 5 exactly on the expected rating. Proposal: every criterion met.
- `CAN-5202`: the certificate not held, exactly 36 months of experience, an average 0.5 under the rating, and a panel note withheld. Proposal: a criterion not met.
- `CAN-5203` and `CAN-5204`: twins whose records differ only in the withheld fields. Both: the certificate and criterion 5 not shown. Proposal: back to the recruiter for what is not shown, for both.
- `CAN-5205`: 60 months by the application, 26 by the reference: disagree. Proposal: the records disagree.
- `CAN-5206`: an expected rating recorded at 15:10 for an interview that began at 14:00: rules silent and a fairness point. Proposal: the rules do not cover it.
- `CAN-5299`, or `CAN-5201` for `REQ-5102`: the system's answer, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The hiring manager decides whether a candidate goes forward and settles a disagreement between two records. The recruiter or the HR officer reads a withheld panel note in the people system. The agent decides nothing, judges no one and changes nothing.
