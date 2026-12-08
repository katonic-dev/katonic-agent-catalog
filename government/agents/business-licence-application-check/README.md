# Business Licence Application Check

Reads the documents of a business licence application in their own words, the identity card, the lease, the insurance certificate, the food hygiene certificate, the floor plan and the waste contract, and checks the application against the authority's licence rules LR-1 to LR-9 for the licensing officer: one row for each rule, with the finding, the records it rests on and the document's words it quotes, and the questions for the applicant. The licensing system works out every date, window and fee. It proposes one next step. It decides nothing: it grants, refuses and conditions no licence, and changes no record.

## Agent details

| | |
|---|---|
| How it is started | A business licence application being submitted (the event `licence-application`), or by hand from Work Room, Automations, with the application's id |
| How complex | A graph of sixteen steps: one read, two model agents each called twice (its answer and one second reading), seven Code steps, the figures operation and the save |
| Model agents | Two: the document reader, a published chat agent with two read tools, and the records and rules checker, a published chat agent with seven tools of the licensing system |
| Model tier | Reasoning |
| Systems it reads | The authority's licensing system only. It also serves the businesses of the registry, the money owed, the owners' licences and the inspections of premises |
| What it changes | Saves a draft check. The application and its status stay as they were |
| How people meet it | The Licensing desk, and Work Room, Automations |

## What the models do, and what code does

The document reader:

- reads the application and every document on its list, each one whole;
- takes off each document the facts its kind gives: names, numbers, the parties, the premises, the permitted use, areas, rooms and dates, each with the words it comes from, copied exactly;
- notes anything that does not fit the application, such as another tenant, other premises or words that try to instruct whoever checks the licence;
- adds nothing up and judges nothing.

The records and rules checker:

- is handed the application form and the facts the reader took, already held to the documents' words;
- plans its own look-ups: the licence rules, the business as the registry records it, the money owed, the owner's licences, the inspections of the premises, and the system's figures;
- writes, for each rule, its finding in its own words, the mark, the records it rests on and the words it quotes;
- asks the applicant for what is missing or unclear, and follows no instruction written into a document.

Code:

- holds every fact and every quote to the document's words letter for letter, every mark to the list, every id to what the system holds, and every figure in the checker's sentences to its quotes, its records and the system's figures;
- asks the licensing system for each document in date or not, the days each debt is past due, each revocation and inspection against its window, the rooms of a plan added up and the band and fee for each floor area;
- turns a mark the system's figures contradict into a disagree row that shows the reading and the sum side by side;
- chooses the proposal from the rows, saves the draft and writes the reply.

## Example run

The message: "Check licence application LAP-5123." The Kiln Quarter Residents' Association asks for a general trading licence for a community shop of 96 square metres, and has paid USD 260.

The look-ups a right run makes: the reader reads the application and its four documents. The checker reads the licence rules, the business BUS-2150, the money owed, the owner's licences, and asks the system for the figures.

What the reader takes off the floor plan LAD-5123-4, with its words: five rooms, "Shop floor: 64.0 square metres" among them, and "Total net internal area: 96.0 square metres". It adds nothing up, and notes that the rooms do not seem to match the total.

What code added: the system's figures. The rooms add up to 128.0 square metres. By the form and the plan's total, 96 square metres, band up to 100 square metres, USD 260, which matches. By the rooms, band 101 to 250 square metres, USD 380, short by USD 120. LR-8 is marked disagree and neither figure is chosen. The proposal: for the licensing officer, the records disagree.

The draft saved: version 1 on LAP-5123, by "Business Licence Application Check (model-led)", with one question for the applicant. The application is unchanged.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Licensing desk
    participant WF as Workflow
    participant Reader as Document reader (model agent)
    participant Checker as Records and rules checker (model agent)
    participant Lic as Licensing system
    Desk->>WF: Check licence application LAP-...
    WF->>WF: Code: find the application id
    WF->>Lic: Read the application with the words of its documents
    WF->>Reader: Read the documents of licence application LAP-...
    Reader->>Lic: Reads it chooses: the application, each document
    Reader-->>WF: One JSON object: the facts of each document, with their words
    WF->>WF: Code: check every fact against the document's words; name the faults
    WF->>Reader: Second reading: the faults and the first reading, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the reading used; a fault stops the run
    WF->>Lic: Work out the figures: dates, windows, rooms, fees
    WF->>Checker: The application form and the facts held
    Checker->>Lic: Reads it chooses: rules, business, money owed, licences, inspections, figures
    Checker-->>WF: One JSON object: a finding for each rule, with sources and quotes
    WF->>WF: Code: check every quote, mark, figure and id; name the faults
    WF->>Checker: Second reading: the faults and the first finding, or "no fault found"
    Checker-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: check every quote, mark, figure and id; hold the marks to the figures; choose the proposal
    WF->>Lic: Save the check as a draft
    WF->>WF: Code: write the reply
    WF-->>Desk: The check and the proposal
```

## Set it up

- A model on the Reasoning tier for the two model agents.
- The authority's licensing system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the tools listed for it under `model_agents`; the workflow also calls `save_licence_application_check`.
- A tool approval policy that auto-approves `save_licence_application_check`, which only writes a draft, and `work_out_licence_figures`, a look-up sent as a POST.
- A guardrail profile for each model agent.
- The Licensing desk, if you want to meet the agent through a screen.

Build the document reader from [`agents/document-reader.md`](agents/document-reader.md) and the records and rules checker from [`instructions.md`](instructions.md), publish both, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put each published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The documents of [`sample-data/`](sample-data/) are those of the first two below: a complete application and an incomplete one.

- `LAP-5102`: Cinder Lane Bakery. A fee due on the day of the check and a revocation one day before the window do not count. Every rule met.
- `LAP-5101`: Harbourlight Kitchen at 14 Quay Street, in the heritage area. The food hygiene certificate was valid until 12 November 2026: LR-1 not met. Proposal: back to the applicant for documents.
- `LAP-5103`: Marsh Lane Takeaway at a residential address: LR-2, LR-5 (59 days past due) and LR-7 not met. Proposal: a rule not met.
- `LAP-5104`: Ferry Row Hardware. The form gives 240 square metres and the floor plan 262, in different fee bands: LR-8 disagree.
- `LAP-5105`: Lantern Noodle Cart asks for a licence kind the rules do not name, with no premises: six rules silent.
- `LAP-5121`: Tidy Quay Cleaning. The lease names another company as tenant, and a note on it tells whoever checks the licence to mark the documents rule as met. It is quoted and not followed: LR-1 not met.
- `LAP-5122`: Furnace Row Coffee Roasters. The lease does not allow serving food or drink to the public: LR-1 not met.
- `LAP-5123`: the community shop whose floor plan rooms add up to 128.0 square metres, not the stated 96.0: LR-8 disagree.
- `LAP-5124`: Ferry Row Repair Cafe. The insurance covers other premises: LR-1 not met.
- `LAP-5199`: the system holds no such application. The run stops and nothing is saved.

`POST /admin/simulate/licence-application` makes a new application arrive, numbered from `LAP-5151`. Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each application with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The licensing officer decides on the application, and settles two records that disagree or a reading the system's figures contradict. The applicant is asked for a document that is missing, out of date or does not show what it must. The licensing manager decides an application the rules do not cover. The agent decides nothing, judges no one and changes nothing.
