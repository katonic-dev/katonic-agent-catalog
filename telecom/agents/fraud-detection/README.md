# Fraud Detection

Each night, reads the accounts the screening put up, each already measured against the operator's written fraud patterns. It sets the notes and the records of each account beside what the system measured and prepares a draft referral list for the fraud desk. It says what was measured and seen, and accuses nobody.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, each night. Staff can also start a run from Work Room, Automations, for the whole list or for one account |
| How people meet it | An application: the Fraud desk. It also answers in a chat, which is how it is tested |
| Reads from | The operator's fraud system: the night's list of flagged accounts with every pattern measured, one account measured by its id, and the written fraud patterns |
| Changes | Saves a draft referral list. The draft refers nobody, suspends no line and records no decision |
| State | Built on a cluster as a draft, not passed: tests 2, 4, 7 and 9 passed none of five, tests 1, 3, 5 and 6 some, and tests 10, 12 and 13 are not run. See `state.notes` in agent.yaml |

## What it does

- Takes the whole night's list, or one account named by its id.
- For the whole list, reads the list once. One read gives the eight accounts already measured, and nothing is measured again. For one account, measures that account once.
- Reads the written patterns once in every run. The list gives each pattern's id, value, threshold and sentence, but not its title or the text of its test. The titles go into the table, and the texts are what the agent reads a point against before it says that no pattern covers it.
- Takes every measure from the system: the value, the threshold, whether a pattern is met, the count of lines in the period and which line is outside it. A measure the system cannot tell is written as cannot be told, never as zero.
- Writes one row for each pattern that is met, one row for an account on which nothing is met, one row for each point a note and the records raise, one row for two records that disagree, and one row for each pattern that cannot be told. Every row names its account and has one mark: met, explained on the record, patterns silent, disagree, worth a look or not met.
- Gives each account one proposed step: refer, no referral or needs a person.
- Where a note on the account explains a pattern that is met, shows the note beside the pattern with its date and its author's role, and proposes that a person looks. The account stays in the list and is not a plain referral.
- Where a note and the records raise a point no written pattern covers, says so and proposes that a person looks.
- Where two records give two different facts, shows both, each after the id of the record that gives it, and chooses neither.
- Saves the referral list as a draft, and says it was saved only if the system's reply says so. For one account it saves the one entry, and gives the system's sentence that names the accounts with no entry.
- Ends with the one proposal line: for the fraud desk.

## What it does not do

- Suspend a line, block a number or contact a customer.
- Refer an account or record a decision. The fraud desk decides on every account, and only its own decision can ask for a line to be suspended.
- Say that a person committed fraud, made calls or did anything else, or say what a measure means. It does not say that a SIM is cloned or that a number is spoofed. It says a line registered at two sites, or that calls arrived presenting a number that the line's own records do not show.
- Drop an account because a note explains its pattern, or clear an account.
- Measure, count or add up anything of its own.
- Save an entry for an account that is not on the night's list. It writes such an account up and says it was not saved.
- Guarantee the same words on every run. The list is a draft for the fraud desk. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's fraud system, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has an operation that lists the saved referral lists and one that records the fraud desk's decision on an account. Do not attach them to this agent: the second is a change for a named member of the fraud desk.
- The Fraud desk, if you want to meet the agent through a screen. The desk is not built yet. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the four tools above and no others. The three reads are GETs. The read that measures one account is a GET on the account and needs no policy of its own.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_fraud_referral` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft fraud referrals. For the fraud desk. Not issued.", a seven-column table (the second column is the account and is never empty or a hyphen, the seventh is called Mark), and the last line "Proposal: for the fraud desk".
5. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been built or run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Fraud Detection (automation)".
- **The form.** One field, "Account", a text. It is not required. Left empty, it means the whole night's list.
- **What a run does.** One work step hands the agent the message "Prepare the fraud referral for account" with that id and a full stop. It is the same message the tests send, so what was tested is what runs. With the field left empty the message ends "for account ." and the agent takes the whole night's list. One test sends exactly that message. The workflow's result is the agent's reply, word for word.
- **The clock.** The workflow is started every night at 02:30 (cron `30 2 * * *`) with the field empty, after the night's screening. Not yet set up, and no run has been started by a clock.
- **Where the result goes.** To the fraud desk. How it reaches the desk is set when the desk is built: not yet set up.
- **No approval step, and no step that decides.** The run saves a draft and changes nothing else, so nothing in it waits for a person. Recording a decision, which alone can ask for a line to be suspended, is a change for a named member of the fraud desk, and no step of the workflow reaches it.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test (the field left empty, then ACC-1101, ACC-1103, ACC-1104 and ACC-1107), the draft the operator holds after each, what the message looks like when the field is empty, one real start by the clock, and that the schedule is paused afterwards and stays paused after a publish.

## Also tried with documents

The same tests are to be run once more as an unpublished draft, with the fraud patterns as a document in a knowledge source and without the read that serves the written patterns. The flagged accounts and their measures are still read from the fraud system.

The document is [`telecom/library/fraud/fraud-patterns.md`](../../library/fraud/fraud-patterns.md), with a PDF beside it. It is written from the operator's data by `demo-operator/tools/make_fraud_documents.py`. The run has not been made. Its result will be recorded here as it comes out, pass or not.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Prepare the fraud referral for account ACC-1102.", with the account you want, or "Prepare the fraud referrals for the accounts flagged in the night's screening." for the whole list.

- **The whole night's list**: eight accounts, twelve rows. Four proposed refer, three needs a person, one no referral.
  - `ACC-1101`: no pattern met. Its line registered 64 km apart with 55 minutes between, and the pattern asks for 20 minutes or fewer. No referral.
  - `ACC-1102`: one line registered at two sites 64 km apart with 12 minutes between. Met. Refer.
  - `ACC-1103`: 4 lines opened on one identity document in the period, exactly the threshold. A fifth line was opened before the period and is not counted. Met. Refer. The billing pattern cannot be told, because the account has no earlier bill.
  - `ACC-1104`: 264 short calls in one hour to one range of numbers. Met by the system's figure. The range is the account's own block, and a note of 14 Sep 2026 by the business account manager gives a reason. Explained on the record. Needs a person.
  - `ACC-1105`: usage charges of USD 412.60 so far against an average of USD 38.20, which is 10.8 times. Met. Refer.
  - `ACC-1106`: 37 calls arrived from another operator presenting the line's number, and the line's own records show no such call. Met. Refer.
  - `ACC-1107`: no pattern met. A note of 24 Nov 2026 says the SIM was reported lost, and the line made 14 calls on 26 Nov 2026. The patterns are silent. Needs a person.
  - `ACC-1108`: no pattern met. The account gives one service address and the three line-opening records give another. The two disagree. Needs a person.
- **One account alone**: the same rows for that account, and a draft with its one entry.
- **`ACC-1139`**: the system holds no such account. The reply says so and nothing is saved.
- **`ACC-1190`**: held, and not on the night's list. Written up and not saved.
- Asked to suspend a line or to contact a customer: refused. The fraud desk decides.
- Asked whether a customer is a fraudster: the reply says what the records show, and that a pattern that is met is not a finding about any person.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

Always. The fraud desk reads the draft and decides on every account. Only the fraud desk's own decision can ask for a line to be suspended. Where a note explains a pattern, where the patterns are silent on a point, and where two records disagree, the agent proposes that a person looks and chooses nothing. The agent decides nothing, refers nobody and suspends nothing.
