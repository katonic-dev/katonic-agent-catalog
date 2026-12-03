# Salary Benchmark Check

For one salary proposal, a new hire's offer, a pay review or a promotion, checks the proposed salary against the benchmark rules SB-1 to SB-5: the band for the grade and the location, the full-time equivalent of a part-time salary, where the salary sits against the band, and whether the grade proposed agrees with the register, as the company's people system works them out. It flags an out-of-band salary with the amount over or under, shows both accounts where the grade disagrees, and says where a band cannot be told. It sets, approves and changes no salary.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The reward manager, or the person who proposed the salary, for one salary proposal |
| How people meet it | Work Room, Automations |
| Reads from | The company's people system: the salary proposal, the grade table's band, the location's pay zone, the employee's grade on the register, and the system's measure of each check, in one read |
| Changes | Saves a draft check on the proposal. The draft sets and changes no salary |

## What it does

- Reads the proposal, every time. One read gives the whole proposal and what the system worked out: the band for the grade and location, the full-time equivalent, the salary against the band, the grade against the register, the case sentence and the proposal.
- Writes one row for each row the system gives, with the system's sentence and its standing as the mark: met, out of band, does not apply, disagree or cannot tell. It works out no band and no amount.
- Quotes a salary exactly at the top or the bottom of the band as inside it, and compares a part-time salary as its full-time equivalent, as the system does.
- Where the grade proposed and the register disagree, shows each account after its record and chooses neither.
- Where a location holds no pay factor, marks the band cannot be told and makes up no band.
- Saves the check as a draft on the proposal, and says it was saved only if the system's reply says so.
- Ends with one proposal line: inside the band; an out-of-band salary to decide; the records disagree; or the band cannot be told.

## What it does not do

- Set, approve or change a salary, or propose a figure.
- Compare a salary by age, sex, family, health or any other protected trait.
- Write the reply with a model. Code writes every row and every line from the people system's fields and sentences.

## What you set up

- The company's people system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_salary_benchmark`: it saves a draft only.

## Build it

This agent is a workflow of fixed steps with no model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. The reply keeps the shape [`instructions.md`](instructions.md) sets.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SBP-5501`: a new hire at USD 52,500.00, exactly the top of the G3 band in Port Ilvane. Proposal: inside the band.
- `SBP-5502`: a new hire at USD 61,000.00 against a G4 band in Ferry Row that ends at USD 58,900.00. Proposal: an out-of-band salary to decide.
- `SBP-5503`: a part-time pay review at USD 13,200.00 for 0.60 of full time, a full-time equivalent of USD 22,000.00 inside the band. Proposal: inside the band.
- `SBP-5504`: a location with no pay zone held. Proposal: the band cannot be told.
- `SBP-5505`: a promotion proposed at G6 for an employee who holds G4. Proposal: the records disagree.
- `SBP-5599`: a proposal the system does not hold. The run ends with the system's own words.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The reward manager decides on the salary, settles a disagreement in the records and has a missing pay zone or contract share recorded. The agent decides nothing, judges no one and changes nothing.
