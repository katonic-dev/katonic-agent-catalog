# Benefit Eligibility Assessment

Checks a hardship assistance application against the authority's eligibility rules EL-1 to EL-9, one row for each rule, so that the benefits officer sees at once where the application stands: the months in the city, the income against the threshold for the household, the savings, earlier payments of the same kind, the cap for the kind of help, the age of the evidence, a guardian for an applicant under 18 and the decision date, each with the benefits system's measure. It keeps the amount applied for apart from any amount awarded, names a household member the registry flags as vulnerable in a row of their own, and turns missing evidence into numbered questions for the applicant. It awards nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A hardship assistance application being submitted, or handed to the desk |
| How people meet it | An application: the Citizen service desk. Staff can also start it from Work Room, Automations with the form |
| Reads from | The authority's benefits system: the application with the household, income, savings and evidence, the applicant and each household member from the registry with any vulnerability flag, the assistance already paid and the system's measure of each rule, in one read |
| Changes | Saves a draft assessment. The draft awards nothing and leaves the application, its status and the amount awarded as they were |

## What it does

- Reads the application, every time. One read gives the application as received (the applicant, the household, the income, the savings, the kind and the reason, the amount applied for, the evidence and the guardian) and what the system worked out: the applicant from the registry with the date since which they live in the city and their age, each household member with any vulnerability flag, the assistance already paid to the household, each evidence's age, a standing and a sentence for each rule, the evidence needed and the decision due date.
- Writes a first row with the amount applied for and "Amount awarded: none; the benefits officer decides", then one row for each rule with the system's sentence and its standing as the mark: met, not met, missing, disagree, rules silent or does not apply. It judges no rule again and works out no figure.
- Marks income exactly on the threshold, and exactly 6 whole months in the city, as met, with the system's sentence that says so. A payment of another kind does not count against the rule on earlier payments.
- Where the registry and the application give different dates of residence, shows both and chooses neither.
- Where the rules give no cap for the kind of help asked for, marks the rule rules silent and guesses no cap.
- Names a household member with the registry's vulnerability flag in a row of their own, with the registry's reason. The row changes no mark and no proposal.
- Turns evidence that is missing or out of date into numbered questions for the applicant.
- Names the applicant by the resident's id only.
- Saves the assessment as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the rules are met; back to the applicant for evidence; a rule is not met; the records disagree; or the rules do not cover it.

## What it does not do

- Award, refuse or pay assistance, or set an amount.
- Change the application or its status, or write to the applicant.
- Work out a month, a difference, a threshold, an age or a date of its own, or mark a rule by its own reading.
- Choose between the registry and the application where they disagree, or take a cap from another kind of help.

## What you set up

- No model: the workflow has no model step.
- The authority's benefits system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The assessment's read already gives the applicant and the household from the registry, the payments and the rules' measures, so the workflow reads neither the registry, the payments nor the rules apart.
- A tool approval policy that auto-approves `save_eligibility_assessment`, which only writes a draft.
- The Citizen service desk, which sends the application's id, if you want to meet the agent through a screen.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Benefit Eligibility Assessment". One field, "Assistance application": the application's id.
- **What else starts it.** A webhook. When an application is submitted, the arrival `assistance-application` calls the workflow's webhook with the application's id. On the simulated authority, `POST /admin/simulate/assistance-application` makes one arrive, numbered from `HAA-7170`. Help with utility bills meets every rule; food, with an income over the threshold, fails EL-2; household goods, with savings of USD 3,000.00 exactly, fail EL-3.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.
- **The reply.** It keeps the shape the desk reads, which [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft eligibility assessment. For the benefits officer. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Rule cell gives the rule's id and title) with the amount row first, a row of its own for each vulnerable household member and one row for each rule, the heading "Questions for the applicant" only where evidence is missing, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences; no model writes it.
- **A case the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `HAA-7101`: help with utility bills for a household of 3. Income USD 2,050.00, exactly on the threshold, is met; an earlier payment for food is another kind and does not count. Every rule met; decision due 18 Dec 2026.
- `HAA-7102`: food and essential items. The bank statement is 110 days old and no tenancy evidence is held: two questions for the applicant. `RES-3184` in the household has the registry's vulnerability flag, a registered disability, so the decision is due on the fast track, 7 Dec 2026. Proposal: back to the applicant.
- `HAA-7103`: rent arrears, with a rent arrears payment of USD 700.00 on 3 Mar 2026, inside the 12 months. EL-4 not met. Proposal: a rule is not met.
- `HAA-7104`: funeral costs, a kind the rules give no cap for: EL-5 rules silent. The applicant has lived in the city exactly 6 whole months, which is met. Proposal: the rules do not cover it, for the team leader.
- `HAA-7105`: an applicant aged 17 with a guardian who signed. The registry gives 5 whole months in the city and the application, with a school enrolment letter, 22: disagree. Proposal: the records disagree.
- `HAA-7199`: the system holds no such application. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The benefits officer decides the application and any amount, and settles a disagreement between the registry and the application. Where the rules do not cover the kind of help, the team leader decides how the application is dealt with. The agent decides nothing, judges no one and changes nothing.
