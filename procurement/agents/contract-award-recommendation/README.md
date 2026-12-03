# Contract Award Recommendation

For one tender evaluation, reads the bidders' weighted scores and their due-diligence results and drafts the award paper, so that the approver starts from a complete picture: each bidder in rank order with every check, the bidder the rules recommend or none, each evaluator who declared an interest in a bidder in a row of its own, and the approver the contract's value calls for, each with the company procurement system's sentence. It awards nothing, writes to no bidder and changes no score.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A tender evaluation being signed off by its panel, or the category manager for one evaluation |
| How people meet it | Work Room, Automations, where staff start it with the evaluation's id; the sourcing team's system can call it |
| Reads from | The company's procurement system: the evaluation with its criteria, evaluators, declarations and bidders, and the system's weighted scores, rank, recommendation, approver and measure of each row, in one read |
| Changes | Saves a draft award paper. The draft awards nothing |

## What it does

- Reads the evaluation, every time. One read gives the evaluation (its title, category manager, the contract's value, the criteria and weights, the evaluators and any interest declared), each bidder with its scores, bid total and due-diligence checks, and what the system worked out: the weighted scores and rank, the recommendation, the approver, and a standing and a sentence for each row.
- Writes one row for each bidder in rank order, then each control point, with the system's sentence and its standing as the mark: recommended, ranked, failed check, cannot tell or control point. It works out no score and no rank of its own.
- Ranks two bidders tied to two decimals by the lower bid total, with the system's sentence.
- Where the highest-ranked bidder failed a check, gives the next-ranked bidder that passed as the system recommends it.
- Where a bidder ranked above any recommendation has a check pending, marks it cannot tell and recommends no bidder.
- Names an evaluator who declared an interest in a bidder in a row of its own, as the record that holds it, accusing no one.
- Saves the paper as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: award to the highest-ranked bidder; award to the next-ranked bidder that passed; a control point first; or the records cannot tell.

## What it does not do

- Award a contract, or tell a bidder it has won or lost.
- Change a score or a check, or remove an evaluator.
- Work out a score, a rank or an approval limit of its own.
- Say that an evaluator was biased or a bidder dishonest.

## What you set up

- No model: the workflow has no model step.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read already gives the approval row, so the agent reads no register operation.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the company's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. An evaluation the system does not hold ends the run at its read step, with the system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Contract Award Recommendation".
- **The form.** One field, "Tender evaluation": the evaluation's id.
- **What else starts it.** A call from the sourcing team's system when an evaluation is signed off. The simulated company raises no arrival for an evaluation, so on it the runs are started by hand.
- **No approval step.** The run saves a draft and awards nothing, so nothing in it waits for a person. The approver decides on the paper afterwards.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `TEV-9201`: Rushmere Packaging ranked first at 86.00 with every check passed, and two bidders tied at 83.50 ranked by the lower bid. Proposal: award to the highest-ranked bidder.
- `TEV-9202`: Garrick Workwear ranked first at 88.50 failed its financial standing; Upwell Safety Wear recommended. Proposal: award to the next-ranked bidder that passed.
- `TEV-9203`: an evaluator who declared an interest in the highest-ranked bidder scored the tender: a control point. Proposal: a control point first.
- `TEV-9204`: the highest-ranked bidder's references still pending: cannot tell, and no bidder recommended. Proposal: the records cannot tell.
- `TEV-9299`: the system holds no such evaluation. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The approver the contract's value calls for decides the award, and settles a control point or a pending check first. The agent decides nothing, accuses no one and awards nothing.
