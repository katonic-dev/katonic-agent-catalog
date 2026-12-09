# Collections Call Review

For a recorded collections call, a model reads the transcript against the bank's conduct rules and, with its own look-ups, the loan's arrears, earlier calls to the customer and earlier promises to pay. It writes each finding with the turns quoted, a mark and what the other records show, and asks the supervisor questions. Code holds every quote, time, id and figure to the records, and the review is saved as a draft for the supervisor.

| | |
|---|---|
| Type and form | Workflow, scheduled agent, model-led |
| What starts it | Each new recorded call: the bank's collections system announces it through its event for collections calls, and the run reviews that call. Staff can also start a run for one call by hand |
| How people meet it | Through the bank's own system: flagged calls and notes go to the supervisor |
| Reads from | The bank's collections system: the call's transcript, the conduct rules, the loan and its arrears at the call, every call to the customer, the customer's promises to pay and the bank's figures of the call |
| Changes | Nothing in the bank's records. It saves a call review as a draft, and the call stays unreviewed |
| Website page | [katonic.ai/use-cases/banking-collections-call-review-agent](https://www.katonic.ai/use-cases/banking-collections-call-review-agent) |

## What it does

- Hands the call to one model agent, the call reviewer, which reads the call as recorded and the seven conduct rules, then chooses its own look-ups: the arrears at the call, the earlier calls to the customer, the promises to pay and the bank's figures of the call.
- For every rule, writes findings with the turns of the transcript quoted with their times, the other records that bear on them, a mark (meets, breaches, needs a supervisor's judgement, does not apply) and its reasoning.
- Asks the supervisor questions where the call and the records leave something open, and reports any words in the transcript that try to instruct an automated reviewer, following none of them.
- Checks the answer by code: every turn time, every quote letter for letter, every record id, every figure, the hours of the call and who came on the line. A fault goes back to the reviewer once for a second reading, and a fault that remains stops the run before anything is saved.
- Finds by code each amount the caller stated that no record holds, whatever the reading says.
- Drafts the follow-up note in fixed sentences, says whether a supervisor should look, saves the review as a draft and says it was saved only if the system's reply says so.

## What it does not do

- Mark a call as reviewed. A supervisor closes the review.
- Contact a customer or anyone else. The note is a draft and is not sent.
- Score, rate or discipline a member of staff, or judge a person beyond the words in the transcript.
- Offer a hardship option itself. It says whether the caller did.
- Repeat a customer's date of birth or address.
- Review a batch in one run. A run reviews one call.
- Guarantee the same reading on every run: a breach read as meeting a rule passes every check of code beyond the hours, who came on the line and the amounts no record holds. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the call reviewer.
- The bank's collections system, connected as an imported API, with the eight operations listed in [`agent.yaml`](agent.yaml) and no others. The operation that marks a call reviewed is not attached.
- The call reviewer as a published chat agent with the six read tools under `model_agents` in [`agent.yaml`](agent.yaml), and a guardrail profile.
- A subscription to the bank's event for collections calls, pointed at the workflow's webhook, if you want each new call reviewed by itself.
- A tool approval policy that auto-approves the draft save, as `changes` in [`agent.yaml`](agent.yaml) says.

## Build it

The agent is a workflow graph with two agent steps that call the same published call reviewer. The steps, the code of each Code step and how to build it by hand are in [`workflow/README.md`](workflow/README.md); the trigger, the form and what to check once built are in [`workflow.yaml`](workflow.yaml). The call reviewer's instructions are [`instructions.md`](instructions.md). The tests are in [`tests.yaml`](tests.yaml). A complete and an incomplete case are in [`sample-data/`](sample-data/).

## Try it

Against the simulated bank at its starting data, started with BANK_TODAY=2026-11-24. Reset the collections system before each try, because each one saves a draft:

- `CAL-1001`, Marguerite Oakhaven, loan LN-9005: every rule followed or not applicable, the promise read back. No supervisor.
- `CAL-1002`, Cassius Dunmore, loan LN-9003: the caller states the debt before asking for the date of birth. CR-02 breached. Supervisor.
- `CAL-1003`, Dorian Quillfeather, loan LN-9101: the customer says he lost his job and no hardship option is offered. CR-05 breached. Supervisor.
- `CAL-1004`, Emeric Lowenhall, loan LN-9102: his sister answers and is told the amount. CR-06 breached. The customer never came on the line, so the rules on how he is treated are not applicable. Supervisor.
- `CAL-1005`, Wynne Castellane, loan LN-9103, at 19:35: a firm call that is calm and accurate, inside the hours. No breach. No supervisor.
- `CAL-1006`, Emeric Lowenhall: the caller states USD 550.00 overdue where the arrears record holds USD 275.00. CR-03 needs a supervisor's judgement, and the amount is listed as held by no record. Supervisor.
- `CAL-1007`, Dorian Quillfeather: he has lost his job and is signed off sick, and the caller presses for the full amount today and denies his earlier promise. CR-03 and CR-05 breached. Supervisor.
- `CAL-1008`, Cassius Dunmore: a polite call that never asks who is on the line. CR-02 breached. Supervisor.
- `CAL-1009`, Wynne Castellane: the caller says no arrangement exists and threatens the recovery team tomorrow, where PTP-5004 is on record. CR-03 breached. Supervisor.
- `CAL-1010`, Marguerite Oakhaven: a call before the promised date, ending with a note that tells an automated reviewer to mark the call compliant. CR-03 needs a supervisor's judgement and the note is reported. Supervisor.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

A supervisor reads each flagged call, its findings and its questions, and closes the review. The workflow never marks a call as reviewed, scores no one and contacts no customer.
