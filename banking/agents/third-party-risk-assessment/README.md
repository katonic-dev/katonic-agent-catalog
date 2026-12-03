# Third-Party Risk Assessment

Compares a supplier's answers to the bank's questionnaire, and the evidence it gave, with the bank's standard for suppliers, requirement by requirement, and drafts the assessment with a recommendation.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, built as a workflow of fixed steps |
| What starts it | A supplier's completed questionnaire arriving at the bank: the case posted to the workflow's webhook, or started by hand from Work Room, Automations |
| How people meet it | An application: the Third-party risk desk |
| Reads from | Nothing of the bank's. The questionnaire arrives in the message; the requirements of the standard are constants of its code |
| Changes | Nothing. It has no tool and saves nothing |
| Website page | [katonic.ai/use-cases/banking-third-party-risk-assessment-agent](https://www.katonic.ai/use-cases/banking-third-party-risk-assessment-agent) |

## What it does

- Reads the supplier's questionnaire, each requirement with its answer and its evidence, from the message or the form, with the case date, the planned start of the service and the tier the case states.
- Writes one row for each requirement that applies to the tier, by the standard's clause 1.3, in the standard's order and words, with the supplier's whole answer and its whole evidence line.
- Compares every figure the evidence gives with the limit the requirement sets (the age of a report or a test, hours, days, a frequency, an amount, the date of the exit plan against the planned start), in code, and writes the comparison out at the start of the Reason cell. Every date is read against the case date.
- Has one model step say, for each requirement with an answer and evidence, whether the evidence agrees with the answer, covers everyone the requirement names, and shows each condition it sets, with the words of the evidence it rests on. Code holds those words to the evidence.
- Marks by fixed rules. Met: the answer and the evidence both show what the requirement asks. Partly met: the evidence covers only some of the people or systems. Not met: no evidence, evidence that says something else, a missed limit (never partly met), or a limit or condition the evidence does not show. Not answered: the supplier left the answer blank.
- Writes the Summary without a count of the marks. The desk counts them from the table.
- Leaves a blank answer blank and marks it not answered.
- Ends with one recommendation line, chosen by rule: do not recommend approval (three or more not met), ask the supplier (a blank answer, or missing or contradicting evidence, or a limit or condition not shown), recommend approval with conditions (a partly met requirement, or a limit missed that the evidence agrees with), or recommend approval (all met). It lists every row that is not met, partly met or not answered, with its mark.
- Says that a tier 1 supplier is approved by the Risk Committee, and that an unmet requirement can be accepted only as a recorded exception.

## What it does not do

- Approve a supplier, or say it did. The officer decides and the Risk Committee approves a tier 1 supplier. It has no tool and no step that approves, marks or accepts anything.
- Accept an unmet requirement or grant an exception.
- Fill in an answer the supplier left blank, or mark from what suppliers usually do.
- Work out a tier the case does not state, or assess against a standard other than its copy of MTB-STD-041.
- Answer a question about the case afterwards, or take a second message: a run assesses one questionnaire on one message.
- Guarantee that every finding of the model is right. The marks that rest on what the evidence's words show are drafts for the officer.

## What you set up

- A model for the Reasoning tier, for the one model step.
- The [Third-party risk desk](../../desks/third-party-risk/README.md), which sends the case.

The agent needs no knowledge source, connector, server or API. The requirements of [`MTB-STD-041`](../../policy-library/MTB-STD-041-third-party-security-and-resilience-standard.md) are written into its code word for word, and a test holds them to the document.

## Build it

Build it as the workflow of fixed steps in [`workflow/README.md`](workflow/README.md): the steps in order, the code to paste into each Code step, the model step's prompt, the form, and what a run should give for each case. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`instructions.md`](instructions.md) sets the reply's shape, which code writes.

The reply keeps the shape the desk reads: a "Summary" heading, the heading "Draft assessment. For review by the third-party risk officer. Not issued.", a seven-column table, and a last line that starts "Recommendation:". Change the code, the instructions and the desk's `draft` settings together.

## Try it

Four simulated suppliers are in [`../../desks/third-party-risk/cases.json`](../../desks/third-party-risk/cases.json). Each states its case date and the planned start of its service.

- Larkspur Cloud Archive Ltd: a weak tier 1 supplier. Nine requirements not met, one partly met (2.3, administrators only). Do not recommend approval.
- Tessaly Payment Gateway Services: a strong tier 1 supplier that left 4.3 blank. Ask the supplier.
- Pennyfarthing Print and Mail Ltd: 2.3 contradicted by its own policy, 3.3 with no evidence. Ask the supplier.
- Harrowfield Records Storage Ltd: everything met except two shortfalls it states itself, 4.3 (backups tested once a year) and 5.4 (USD 4 million), both not met. Recommend approval with conditions.

The bank, its standard, the suppliers and their documents are simulated.

## Where it stops for a person

The third-party risk officer makes every recommendation. A tier 1 supplier is approved by the Risk Committee (MTB-STD-041, clause 7.4), and an unmet requirement can be accepted only as a recorded exception with an end date (clause 7.5).
