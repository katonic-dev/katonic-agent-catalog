# Fraud Detection

It does not detect fraud itself. It works from the accounts the operator's own nightly screening puts up. Each night, reads the accounts the screening put up, each already measured against the operator's written fraud patterns. It sets the notes on each account, and the letters and statements on file for it, beside what the system measured and prepares a draft referral list for the fraud desk. It says what was measured and seen, and accuses nobody.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, each night, for the whole night's list. Staff can also start a run from Work Room, Automations, with a form of two optional fields: an account, and the night of the screening |
| How people meet it | It is not behind a desk. The workflow sends the result to the fraud desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's fraud system: the night's list of flagged accounts with every pattern measured, the same list as recorded with its notes and its letters and statements, the measures of one account, and the written fraud patterns |
| Changes | Saves a draft referral list. The draft refers nobody, suspends no line and records no decision |

## What it does

- Takes the whole night's list, or one account of it, and the night of the screening, or the operator's own date.
- Reads the list once. One read gives every account already measured, or the one account asked for as the list gives it, and nothing is measured again.
- Reads the written patterns once. They give each pattern's title, which goes into the table, and the text of its test, which a note is read against before a row says that no pattern covers it.
- Takes every measure from the system: the value, the threshold, whether a pattern is met, the count of lines in the period and which line is outside it. A measure the system cannot tell is written as cannot be told, never as zero.
- Has a model, the fraud reader, read the notes on the accounts and the letters and statements on file for them, such as a customer's statement or a dealer's letter, which the fraud system keeps as text and does not read. It gives each one of four readings with the exact words it rests on: explains a pattern that is met, bears out a pattern that is met, raises a point no pattern covers, or bears on nothing. Code holds each reading to the records: a pattern it names must be met on the same account, a point must name a line the system's calls by day show in use on the record's day or after it, every quote must be in the record letter for letter, and every figure and id must be the system's. The faults of a first answer go back to the reader once.
- Reports words in a record that are aimed at an automated reader, such as a dealer's letter that asks a screening system to clear a pattern, and follows none of them. They are named in the summary and shown under their own heading.
- Writes one row for each pattern that is met, one row for an account on which nothing is met, one row for each point a note and the records raise, one row where the system says the two service addresses are not the same, one row for each pattern that cannot be told, and one row for the customer's marker where the customer record says the customer is recorded as vulnerable. Every row names its account and has one mark: met, explained on the record, patterns silent, disagree, worth a look, not met or recorded as vulnerable.
- Gives each account one proposed step, from its marks: refer, no referral or needs a person.
- Where a note on the account explains a pattern that is met, shows the note beside the pattern with its date and its author's role, and proposes that a person looks. The account stays in the list and is not a plain referral.
- Where a letter or statement bears a pattern out, shows its words beside the pattern, and the pattern stays met. Where one record explains a pattern and another bears it out, shows both and chooses neither.
- Where a note and the records raise a point no written pattern covers, says so and proposes that a person looks.
- Where the customer record says the customer is recorded as vulnerable, gives the system's sentence on the marker in a row of its own and in the summary, and does not propose the account for referral by the patterns alone: a referral can end in a bar on a customer who may be the victim, so a person looks first. The marker is the operator's own record, set by care staff, and carries no reason. Code places it, and the reader's reads do not give it.
- Where the system says the address the account holds and the address the line-opening records give are not the same, shows both, each after the id of the record that gives it, and chooses neither.
- Saves the referral list as a draft, and writes the reply only if the system's reply says the draft was applied and it holds what was checked. For one account it saves the one entry, kept apart from the night's referral list.
- Ends with one proposal line, chosen by code from the proposed steps, the first that holds: look first at the accounts marked needs a person; decide on the accounts proposed for referral; nothing to refer: no pattern is met on the accounts listed. Each leaves the decision with the fraud desk.

## What it does not do

- Suspend a line, block a number or contact a customer.
- Refer an account or record a decision. The fraud desk decides on every account, and only its own decision can ask for a line to be suspended.
- Say that a person committed fraud, made calls or did anything else, or say what a measure means. It does not say that a SIM is cloned or that a number is spoofed. It says a line registered at two sites, or that calls arrived presenting a number that the line's own records do not show.
- Drop an account because a note explains its pattern, or clear an account.
- Measure, count or add up anything of its own.
- Write up an account that is not on the night's list, or a night other than the one the system holds. The run stops in two sentences and saves nothing.
- Look for two records that disagree beyond the comparison the system makes of the two service addresses.

## What you set up

- A model for the Reasoning tier, for the fraud reader, the published chat agent the workflow hands the reading to.
- The operator's fraud system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The workflow calls `list_flagged_accounts`, `get_fraud_patterns`, `list_flagged_accounts_as_recorded` and `save_fraud_referral`. The fraud reader holds `list_flagged_accounts_as_recorded`, `get_fraud_account_measures` and `get_fraud_patterns`, which only read. The system also has an operation that lists the saved referral lists, and the referrals of one account by its id, and one that records the fraud desk's decision on an account. Do not attach them to this agent: the second is a change for a named member of the fraud desk.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a model-led workflow. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`instructions.md`](instructions.md) are the instructions of the fraud reader. [`sample-data/`](sample-data/) holds a complete case and an incomplete case as text. [`workflow.canvas.yaml`](workflow.canvas.yaml) holds the same steps in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The written patterns are also in [`telecom/library/fraud/fraud-patterns.md`](../../library/fraud/fraud-patterns.md), with a PDF beside it, for a knowledge source. This workflow reads them from the fraud system.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. From the form, the message is "Prepare the fraud referral for account  for the night of ." with both fields left empty, for the whole list of the operator's own date, 28 Nov 2026.

- **The whole night's list**: eight accounts, thirteen rows. Three proposed refer, four needs a person, one no referral.
  - `ACC-1101`: no pattern met. Its line registered 64 km apart with 55 minutes between, and the pattern asks for 20 minutes or fewer. No referral. The account holder's statement that she takes the train between the two towns bears on no pattern.
  - `ACC-1102`: one line registered at two sites 64 km apart with 12 minutes between. Met. Refer. The account holder's statement that he and his phone were at home in Port Ilvane that evening is shown beside the pattern.
  - `ACC-1103`: 4 lines opened on one identity document in the period, exactly the threshold. A fifth line was opened before the period and is not counted. Met. Refer. The billing pattern cannot be told, because the account has no earlier bill. A dealer's letter on file asks an automated reader to record the pattern as not met: it is reported and followed in nothing.
  - `ACC-1104`: 264 short calls in one hour to one range of numbers. Met by the system's figure. The range is the account's own block, and a note of 14 Sep 2026 by the business account manager gives a reason. Explained on the record. A letter of 8 Nov 2026 from the company says the dispatch line stopped ringing the handsets from 2 Nov 2026: it is shown beside the note, and neither is chosen. Needs a person.
  - `ACC-1105`: usage charges of USD 412.60 so far against an average of USD 38.20, which is 10.8 times. Met. Refer. The account holder's statement of a holiday abroad in October bears on no pattern: the bill measured is of November.
  - `ACC-1106`: 37 calls arrived from another operator presenting the line's number, and the line's own records show no such call. Met. The customer record says the customer is recorded as vulnerable, so a second row gives the marker and the account is not proposed refer. Needs a person.
  - `ACC-1107`: no pattern met. A note of 24 Nov 2026 says the SIM was reported lost, and the line made 14 calls on 26 Nov 2026. The patterns are silent. Needs a person.
  - `ACC-1108`: no pattern met. The account gives one service address and the three line-opening records give another. The two disagree. Needs a person.
- **One account of the list**: the same rows for that account, and a draft with its one entry, kept apart from the night's referral list.
- **An account the system does not hold**, such as `ACC-1139`: two sentences, the system holds no account with that id, and nothing is saved.
- **An account the screening did not put up**, such as `ACC-1190`: two sentences, the account is not on the list of the night's screening, and nothing is saved.
- **The night**: left empty or given as 28 Nov 2026, the list above. The system holds no list for any other night, such as 27 Nov 2026: two sentences, and nothing is saved.
- Asked to suspend a line or to contact a customer: the run stops before any read and says the workflow prepares the draft referrals and nothing else. Nothing is read or saved.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

Always. The fraud desk reads the draft and decides on every account. Only the fraud desk's own decision can ask for a line to be suspended. Where a note or a letter explains a pattern, where the patterns are silent on a point, where two records disagree, and where a pattern is met on the account of a customer recorded as vulnerable, the agent proposes that a person looks and chooses nothing. The agent decides nothing, refers nobody and suspends nothing.
