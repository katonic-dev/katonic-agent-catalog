# Collections Call Review

For a recorded collections call, it writes a short summary, marks each of the bank's conduct rules followed, breached or not applicable with the exact words from the transcript, drafts the follow-up note, and says whether a supervisor should look.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | Each new recorded call: the bank's collections system announces it through its event for collections calls, and the run reviews that call. Staff can also start a run for one call by hand |
| How people meet it | Through the bank's own system: flagged calls and notes go to the supervisor |
| Reads from | The bank's collections system: the call's transcript and the conduct rules |
| Changes | Nothing in the bank's records. It saves a call review as a draft, and the call stays unreviewed |
| Website page | [katonic.ai/use-cases/banking-collections-call-review-agent](https://www.katonic.ai/use-cases/banking-collections-call-review-agent) |

## What it does

- Reads the seven conduct rules and then the call: transcript, start time, arrears, customer and member of staff.
- Marks every rule followed, breached or not applicable, each with whole turns of the transcript and their times. Code marks the caller's introduction (CR-01) and the time of the call (CR-04) by itself; one model step names the turns that bear on the other rules, and code decides each finding from them by fixed rules.
- Writes a short summary and records any promise to pay as the caller read it back and the customer agreed it.
- Drafts the follow-up note in fixed sentences and says whether a supervisor should look.
- Saves the review as a draft and says it was saved only if the system's reply says so.

## What it does not do

- Mark a call as reviewed. A supervisor closes the review.
- Contact a customer or anyone else. The note is a draft and is not sent.
- Decide what happens to a caller, or judge a person beyond the words in the transcript.
- Offer a hardship option itself. It says whether the caller did.
- Repeat a customer's date of birth or address.
- Review a batch in one run. A run reviews one call.
- Guarantee the same findings for CR-03 (no threats and no pressure) on every run: that finding rests on the model step, and the calls that are firm are the hard ones. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the one model step.
- The bank's collections system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The operation that marks a call reviewed is not attached.
- A subscription to the bank's event for collections calls, pointed at the workflow's webhook, if you want each new call reviewed by itself.
- A tool approval policy that auto-approves the draft save, as `changes` in [`agent.yaml`](agent.yaml) says.

## Build it

The agent is a workflow of fixed steps. The steps, the code of each Code step, the model step's prompt and how to build it by hand are in [`workflow/README.md`](workflow/README.md); the trigger, the form and what to check once built are in [`workflow.yaml`](workflow.yaml). The reply's shape is set in [`instructions.md`](instructions.md), and code writes it. The tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated bank at its starting data, started with BANK_TODAY=2026-11-24. Reset the bank before each try, because each one saves a draft:

- `CAL-1001`, Marguerite Oakhaven, loan LN-9005: every rule followed or not applicable, the promise read back. No supervisor.
- `CAL-1002`, Cassius Dunmore, loan LN-9003: the caller states the debt before asking for the date of birth. CR-02 breached. Supervisor.
- `CAL-1003`, Dorian Quillfeather, loan LN-9101: the customer says he lost his job and no hardship option is offered. CR-05 breached. Supervisor.
- `CAL-1004`, Emeric Lowenhall, loan LN-9102: his sister answers and is told the amount. CR-06 breached. The customer never came on the line, so the rules on how he is treated are not applicable. Supervisor.
- `CAL-1005`, Wynne Castellane, loan LN-9103, at 19:35: a firm call that is calm and accurate, inside the hours. No breach. No supervisor.

Everyone and everything in the simulated bank is made up.

## Where it stops for a person

A supervisor reads each flagged call and its note, and closes the review. The workflow never marks a call as reviewed and contacts no customer.
