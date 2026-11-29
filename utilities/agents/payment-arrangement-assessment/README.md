# Payment Arrangement Assessment

For a customer's request to pay a debt in instalments, checks the account against the utility's arrangement policy, one row for each rule with the system's own measure, and sets out the instalment options the system works out. The care agent starts with the whole picture and the options ready to offer. It agrees no arrangement, waives no fee and never proposes a disconnection.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A payment arrangement request being logged by care, or handed to the desk |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's customer system: one request with the account measured against the policy, in one read |
| Changes | Saves a draft assessment with the options. The request stays being considered: nothing is agreed, no fee is waived and no one is disconnected |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the request, every time. One read gives the request as logged, the account and the customer, the balance with each bill owed and the days past due, the payments, missed payments and broken arrangements of the last 12 months, the hardship register and any note on hardship, the usage points registered for life support, each policy rule PA-1 to PA-6 with its text, a standing and a sentence, and the instalment options.
- Gives one row for each policy rule, with the system's sentence and its standing as the mark, and the balance and the missed payments beside the rules they bear on.
- Counts no broken arrangement itself: one broken before the 12 months stays out of the count, as the system says.
- Where a note on the account says the customer is on the hardship programme and the register holds no entry, shows both and chooses neither.
- Names each usage point registered for life support in its own row, under the rule that no one registered for life support is disconnected. A life-support customer is no reason on its own to take a request outside the policy.
- Gives the system's options word for word: 6, 12 and 26 fortnightly instalments, with the fee added to the first instalment where it applies. Where the request goes to the team leader, it says the options wait on that decision.
- Saves the assessment as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the care agent to offer; for the team leader, outside the policy; or for the care agent, no arrangement needed.

## What it does not do

- Agree, refuse or change an arrangement, or choose an option for the customer. The care agent does that.
- Waive or add a fee, change a bill or put a customer on the hardship register.
- Propose a disconnection, or say one may go ahead.
- Work out a balance, an instalment, a count or a date. Every figure is the system's.
- Guarantee the same words on every run. The assessment is a draft for the care agent. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The utility's customer system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent needs no read of the policy, the account or the bills: the request's read gives them.
- The Customer care desk, which sends the request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_arrangement_assessment` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft arrangement assessment. For the care agent. Not issued.", a five-column table that starts with the # column and ends with the Mark column, the heading "Options to offer" with the options, and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Payment Arrangement Assessment (automation)".
- **The form.** One field, "Payment arrangement request": the request's id.
- **What a run does.** One work step hands the agent the message "Assess payment arrangement request" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When care logs a request, the arrival `arrangement-request` calls the workflow's webhook with the new request's id. On the invented utility, `POST /admin/simulate/arrangement-request` adds one, numbered from `PAR-7151`: in turn a balance of exactly USD 50.00, a request with no first payment date, and a request for monthly instalments, on which the policy is silent.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The care agent agrees an arrangement outside the workflow.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the utility holds after each, and one real start by the arrival.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `PAR-7101`: USD 642.10 owed. Every rule is met. The customer is on the hardship register (`HR-01`), so the customer is referred to the hardship programme and the options carry no fee. `UP-4105` is registered for life support, in a row of its own. Proposal: to offer.
- `PAR-7102`: two broken arrangements in the last 12 months; a third is older and not counted. A disconnection warning does not go ahead while the request is considered. Proposal: for the team leader.
- `PAR-7103`: USD 38.20 owed, below USD 50.00. No arrangement is needed, and there are no options. Proposal: no arrangement needed.
- `PAR-7104`: a note on the account says the customer is on the hardship programme; the register holds no entry. Both stand, and the options are shown without the fee. Proposal: for the team leader.
- `PAR-7199`: the system holds no such request. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The care agent offers the options and agrees an arrangement. A team leader decides a request outside the policy and settles a hardship standing the records disagree on. No one registered for life support is disconnected, and no one is disconnected while a request is being considered. The agent decides nothing and changes nothing.
