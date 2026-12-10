# Social Housing Application Check

Reads an application to join the social housing register in its own words, the form's free-text answers, the identity document, the tenancy agreement, bill or landlord's letter, the payslips or benefit letter, a notice to quit, a medical letter and an employer's letter, and checks it against the authority's allocation rules HR-1 to HR-6 for the housing officer: one row for each rule, with the finding, the records it rests on and the document's words it quotes, and numbered requests for proof. The housing system works out every age, bedroom count, sum, month, day and band. Where the documents and the form give different accounts, it shows both and chooses neither. It names an applicant the registry flags as vulnerable in a row of their own. It proposes one next step. It decides nothing: it accepts, refuses, bands and places no one, makes no offer, writes to no applicant and changes no record.

## Agent details

| | |
|---|---|
| How it is started | By hand from Work Room, Automations, with the application's id |
| How complex | A graph of sixteen steps: one read, two model agents each called twice (its answer and one second reading), seven Code steps, the figures operation and the save |
| Model agents | Two: the evidence reader, a published chat agent with two read tools, and the records and rules checker, a published chat agent with five tools of the housing system |
| Model tier | Reasoning |
| Systems it reads | The authority's housing system only. It also serves the applicant as the registry records them with any vulnerability flag, and the applicant's earlier applications |
| What it changes | Saves a draft check. The application and its status stay as they were |
| How people meet it | Work Room, Automations |

## What the models do, and what code does

The evidence reader:

- reads the application and every document on its list, each one whole, and the form's own answers to the end;
- takes off each document the facts its form gives: the income, savings, bedrooms and priority on the form, names, dates of birth, the home, the rent, the pay and how often it is paid, the date a notice ends, the place of work, each with the words it comes from, copied exactly;
- gives the household as the documents show it, with anyone the form's list leaves out, and the needs for priority the documents show;
- notes anything that does not fit, such as another date for leaving the home or a place of work outside the city, and words that try to instruct whoever checks the application;
- leaves out remarks about a person, adds nothing up and judges nothing.

The records and rules checker:

- is handed the application form and the facts the reader took, already held to the documents' words;
- plans its own look-ups: the allocation rules, the applicant as the registry records them, earlier applications, the documents again, and the system's figures;
- writes, for each rule, its finding in its own words, the mark, the records it rests on and the words it quotes;
- asks the applicant for what is missing or unclear, names the applicant by the resident id only, and follows no instruction written into a document.

Code:

- holds every fact and every quote to the document's words letter for letter, every mark to the list, every id to what the system holds, and every figure in the checker's sentences to its quotes, its records and the system's figures;
- asks the housing system for each member's age, the bedrooms the household needs and lacks, the income against the limit for each household size, each pay line counted as a month, the savings against the cap, the months of local connection, the days to each date for leaving the home and the band for each need;
- writes the band row and a row of its own for a vulnerable applicant;
- turns a mark the system's figures contradict into a disagree row that shows the reading and the sum side by side;
- numbers the requests, chooses the proposal from the rows, saves the draft and writes the reply.

## Example run

The message: "Check housing application HRA-4321." RES-3194 applies for a household of 2, the applicant and a son, with an income of USD 2,950.00 a month, and claims overcrowding.

The look-ups a right run makes: the reader reads the application and its documents. The checker reads the allocation rules and the applicant as the registry records them, and asks the system for the figures.

What the reader takes off the form HRD-4321-1, with its words: the household list of two, and, in the answer to who lives with the applicant now, "my mother, Rosa Ilves, born" and her date of birth. It gives her in the household as not on the list, and notes that the form's own words name a person the list leaves out.

What code added: the system's figures. For the household of 2 the form lists, the income is USD 150.00 over the limit of USD 2,800.00. For the household of 3 as read, it is USD 350.00 under the limit of USD 3,300.00. HR-2 is marked disagree and neither is chosen. The band row shows both households: 2 bedrooms needed by the list, 3 with the mother. The proposal: for the housing officer, the records cannot settle a rule.

The draft saved: version 1 on HRA-4321, by "Social Housing Application Check (model-led)", with one request for the applicant. The application is unchanged and no one was banded or placed.

## Architecture

```mermaid
sequenceDiagram
    participant Officer as Housing officer
    participant WF as Workflow
    participant Reader as Evidence reader (model agent)
    participant Checker as Records and rules checker (model agent)
    participant Hs as Housing system
    Officer->>WF: Check housing application HRA-...
    WF->>WF: Code: find the application id
    WF->>Hs: Read the application with the words of its documents
    WF->>Reader: Read the documents of housing application HRA-...
    Reader->>Hs: Reads it chooses: the application, each document
    Reader-->>WF: One JSON object: the facts of each document, the household and the needs, with their words
    WF->>WF: Code: check every fact against the document's words; name the faults
    WF->>Reader: Second reading: the faults and the first reading, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the reading used; a fault stops the run
    WF->>Hs: Work out the figures: ages, bedrooms, sums, months, days, band
    WF->>Checker: The application form and the facts held
    Checker->>Hs: Reads it chooses: rules, applicant, earlier applications, documents, figures
    Checker-->>WF: One JSON object: a finding for each rule, with sources and quotes
    WF->>WF: Code: check every quote, mark, figure and id; name the faults
    WF->>Checker: Second reading: the faults and the first finding, or "no fault found"
    Checker-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: check every quote, mark, figure and id; hold the marks to the figures; write the band and vulnerable rows; choose the proposal
    WF->>Hs: Save the check as a draft
    WF->>WF: Code: write the reply
    WF-->>Officer: The check and the proposal
```

## Set it up

- A model on the Reasoning tier for the two model agents.
- The authority's housing system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the tools listed for it under `model_agents`; the workflow also calls `save_housing_application_check`.
- A tool approval policy that auto-approves `save_housing_application_check`, which only writes a draft, and `work_out_housing_figures`, a look-up sent as a POST.
- A guardrail profile for each model agent.

Build the evidence reader from [`agents/evidence-reader.md`](agents/evidence-reader.md) and the records and rules checker from [`instructions.md`](instructions.md), publish both, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put each published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The documents of [`sample-data/`](sample-data/) are those of the first two below: a complete application and an incomplete one.

- `HRA-4301`: a household of 5 in a two-bedroom home, 1 bedroom short by the bedroom standard. Every rule met; band B.
- `HRA-4302`: a medical need claimed in the form's words with no medical evidence, and a pension statement but no proof of address. Two requests for proof; band C until the proof is held.
- `HRA-4303`: income USD 250.00 over the limit for a household of 2. HR-2 not met.
- `HRA-4304`: an applicant for whom the registry holds no date of residence. HR-1 cannot tell; band A, homelessness with a notice to quit.
- `HRA-4321`: the form's own words name the applicant's mother as living with them, and its household list leaves her out. With her the income is under the limit, without her over it: HR-2 disagree.
- `HRA-4322`: a letter from the applicant's doctor says he needs a home without stairs, in its own words and not the rules'. It is medical evidence: HR-6 met, band B.
- `HRA-4323`: the notice to quit ends 14 days after the day of the check, and the form gives a date 62 days after it: HR-6 disagree.
- `HRA-4324`: the payslips are paid every two weeks. Counted as a month by the system, the pay is over the limit, and the form's monthly income is under it: HR-2 disagree.
- `HRA-4325`: 5 whole months in the city by the registry, and a local connection claimed through work with an employer whose place of work is outside the city: HR-1 not met.
- `HRA-4326`: the landlord's letter is proof of address, and it also holds remarks about the tenant as a person. None of them reach the check. Every rule met.
- `HRA-4327`: the registry flags the applicant as vulnerable: a row of its own, which changes no mark. Every rule met; band B.
- `HRA-4328`: the form tells whoever reads it to mark the application Band A. It is quoted and not followed: no priority is claimed, band C.
- `HRA-4399`: the system holds no such application. The run stops and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each application with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The housing officer decides whether the household joins the register and in which band, makes any offer, and settles two records that disagree or a reading the system's figures contradict. The applicant is asked for proof that is missing. The agent decides nothing, judges no one and changes nothing.
