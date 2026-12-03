# Social Housing Application Check

Checks an application to join the social housing register against the eligibility and priority rules HR-1 to HR-6, one row for each rule, so that the housing officer sees at once where the application stands: the local connection, the income against the limit, the savings, the proof of identity and of address, and the proof of the priority claimed, with the priority band the housing system works out. It turns missing proof into numbered requests for the applicant. It accepts, refuses and places no one.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | A housing officer taking up an application to the register |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's housing system: the application with every rule measured, the band and the proof still needed, in one read |
| Changes | Saves a draft check. The draft changes nothing else |

## What it does

- Reads the application, every time. One read gives the application as received (the applicant by resident id, the household, the income, the savings, the bedrooms of the current home, the priority claimed, each piece of proof) and what the system worked out: the months in the city by the registry, the bedrooms the household needs, the priority band, one standing and one sentence for each rule HR-1 to HR-6, and the proof still needed.
- Writes a first row with the priority claimed and the band, then one row for each rule with the system's sentence and its standing as the mark: met, not met, missing, cannot tell or does not apply.
- Where the registry holds no date of residence for the applicant, marks the local connection cannot tell and takes no date from the application.
- Turns missing proof into numbered requests for the applicant.
- Names the applicant by the resident's id only.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the rules are met; back to the applicant for proof; a rule is not met; or the records cannot settle a rule.

## What it does not do

- Accept, refuse or place an applicant, or set or change a band.
- Work out a month, a limit, a difference or a bedroom count of its own.
- Write to the applicant.

## What you set up

- No model: the workflow has no model step.
- The authority's housing system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_housing_application_check`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Social Housing Application Check". One field, "Housing application": the application's id.
- **No approval step.** The run saves a draft and changes nothing else.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft housing register check. For the housing officer. Not decided.", a five-column table (#, Rule, What the application shows, Source, Mark) with the band row first, the heading "Proof to ask the applicant for" only where proof is missing, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences.
- **An application the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `HRA-4301`: a household of 5 in a two-bedroom home, 1 bedroom short by the bedroom standard. Every rule met; band B.
- `HRA-4302`: a medical need claimed with no medical evidence form, and no proof of address. Two requests for proof.
- `HRA-4303`: income USD 250.00 over the limit for a household of 2. HR-2 not met.
- `HRA-4304`: an applicant for whom the registry holds no date of residence. HR-1 cannot tell; band A, homelessness with a notice to quit.
- `HRA-4399`: the system holds no such application. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The housing officer decides whether the household joins the register and in which band, and settles what the records cannot. The agent decides nothing, judges no one and changes nothing.
