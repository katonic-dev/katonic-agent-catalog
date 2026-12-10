# Supplier Due Diligence

Before an award, reads the papers of one supplier for one tender in their own words, the tax clearance certificate, the certificate of insurance, the supplier declaration and the letters the authority keeps on its past contracts, and checks the supplier against the due diligence rules SD-1 to SD-7 for the procurement officer: one row for each rule, with the finding, the records it rests on and the paper's words it quotes, and the questions for the supplier. The procurement system works out every date, cover, day, count and look-up. A beneficial owner matched to a staff member's interest declaration by identifier gets a row of its own, with whether that staff member sits on the tender's evaluation committee; a match by name alone is shown as not a match. It proposes one next step. It decides nothing: it names no conflict, judges no person, excludes, clears or approves no supplier, and changes no record.

## Agent details

| | |
|---|---|
| How it is started | A call from the procurement system before an award, with a supplier and a tender, or by hand from Work Room, Automations, with the supplier's and the tender's ids |
| How complex | A graph of sixteen steps: one read, two model agents each called twice (its answer and one second reading), seven Code steps, the figures operation and the save |
| Model agents | Two: the paper reader, a published chat agent with two read tools, and the records and rules checker, a published chat agent with ten tools of the procurement system |
| Model tier | Reasoning |
| Systems it reads | The authority's procurement system only. It also serves the supplier as the registry records it, the debarment list, its contracts with the authority, the money owed and the staff interest declarations |
| What it changes | Saves a draft supplier check. The supplier, its bids and the debarment list stay as they were |
| How people meet it | The Grants and procurement desk, and Work Room, Automations |

## What the models do, and what code does

The paper reader:

- reads the check and every paper on the supplier's list, each one whole;
- takes off each paper the facts its kind gives: the holder and the dates of a tax certificate, the insured, the dates, each cover and each exclusion of a certificate of insurance, the legal name, any former name, the registered number and each beneficial owner with the identifier of a declaration, and the contract, the date and the reason of a letter on a past contract, each with the words it comes from, copied exactly;
- notes anything that does not fit, such as an insured that is not the supplier, a former name, an exclusion that may touch the work, an identifier written another way, or words that try to instruct whoever checks the supplier;
- works out no date and judges nothing.

The records and rules checker:

- is handed the check and the facts the reader took, already held to the papers' words;
- plans its own look-ups: the due diligence rules, the tender's requirements, the debarment list by name and by number, the supplier as the registry records it, its contracts, the money owed, the interest declarations, and the system's figures;
- writes, for each rule, its finding in its own words, the mark, the records it rests on and the words it quotes, and an SD-7 row for each declaration the figures find;
- asks the supplier for what is missing or unclear, and follows no instruction written into a paper.

Code:

- holds every fact and every quote to the paper's words letter for letter, every mark to its rule's list, every id to what the system holds, and every figure in the checker's sentences to its quotes, its records and the system's figures;
- asks the procurement system for each expiry date against the day of the check and the planned award day, each cover against the tender's minimum, the debarment entries each name and number finds, each debt's days past due, each termination against the 36 months, the late milestones, and the owners' declarations by identifier and by name alone;
- turns a mark the system's figures contradict into a disagree row that shows the reading and the sum side by side;
- adds the committee sentence to a declared interest and "not a match" to a name alone, chooses the proposal from the rows, saves the draft and writes the reply.

## Example run

The message: "Check supplier BUS-2157 for tender TND-9101." Pellmoor Contracting Ltd bids on the highways resurfacing and drainage tender; the award is planned on 21 Dec 2026.

The look-ups a right run makes: the reader reads the check and the supplier's three papers. The checker reads the due diligence rules, the tender's requirements, searches the debarment list by the supplier's name, its former name and its registered number, reads DEB-97, the supplier's record, its contracts, the money owed and the declarations, and asks the system for the figures.

What the reader takes off the declaration SDP-2157-3, with its words: "Legal name: Pellmoor Contracting Ltd", "Registered number: MC-421937", and "Former name: Pellmoor Groundworks Ltd, until 3 February 2026". It notes the former name.

What code added: the system's figures. The search by the former name finds DEB-97, listed as Pellmoor Groundworks Ltd with no registered number, active from 26 Oct 2025 to 26 Oct 2027, so active on the day of the check and on the planned award day. SD-1 is not met, with the former name quoted. The registry's own read links no entry to the supplier: only a reader of the declaration finds it. The proposal: for the procurement manager, an active debarment entry.

The draft saved: version 1 on BUS-2157 for TND-9101, by "Supplier Due Diligence (model-led)". The supplier and its bid are unchanged and nothing is excluded.

## Architecture

```mermaid
sequenceDiagram
    participant Caller as Procurement system or desk
    participant WF as Workflow
    participant Reader as Paper reader (model agent)
    participant Checker as Records and rules checker (model agent)
    participant Proc as Procurement system
    Caller->>WF: Check supplier BUS-... for tender TND-...
    WF->>WF: Code: find the supplier and the tender
    WF->>Proc: Read the check with the words of the supplier's papers
    WF->>Reader: Read the papers of supplier BUS-... for tender TND-...
    Reader->>Proc: Reads it chooses: the check, each paper
    Reader-->>WF: One JSON object: the facts of each paper, with their words
    WF->>WF: Code: check every fact against the paper's words; name the faults
    WF->>Reader: Second reading: the faults and the first reading, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the reading used; a fault stops the run
    WF->>Proc: Work out the figures: dates, covers, debarment look-ups, days past due, 36 months, late milestones, declarations
    WF->>Checker: The check and the facts held
    Checker->>Proc: Reads it chooses: rules, tender, debarment list, record, contracts, money owed, declarations, figures
    Checker-->>WF: One JSON object: a finding for each rule, with sources and quotes
    WF->>WF: Code: check every quote, mark, figure and id; name the faults
    WF->>Checker: Second reading: the faults and the first finding, or "no fault found"
    Checker-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: check every quote, mark, figure and id; hold the marks to the figures; choose the proposal
    WF->>Proc: Save the supplier check as a draft
    WF->>WF: Code: write the reply
    WF-->>Caller: The supplier check and the proposal
```

## Set it up

- A model on the Reasoning tier for the two model agents.
- The authority's procurement system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the tools listed for it under `model_agents`; the workflow also calls `save_due_diligence`.
- A tool approval policy that auto-approves `save_due_diligence`, which only writes a draft, and `work_out_due_diligence_figures`, a look-up sent as a POST.
- A guardrail profile for each model agent.
- The Grants and procurement desk, which sends the supplier's and the tender's ids, if you want to meet the agent through a screen.

Build the paper reader from [`agents/paper-reader.md`](agents/paper-reader.md) and the records and rules checker from [`instructions.md`](instructions.md), publish both, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put each published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

The call: when an award is being prepared, the procurement system calls the workflow with the supplier and the tender. On the simulated authority, `POST /admin/simulate/before-award` makes that call for the demo, naming `BUS-2108`, `BUS-2154`, `BUS-2156`, `BUS-2155` and `BUS-2158` for `TND-9101` and `BUS-2159` for `TND-9104`, in turn. It keeps the call as a record of its own and changes no supplier, tender or bid. The call's item id is the supplier only; the tender is named in its message, so how the tender reaches its field is to be checked on a cluster.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The papers of [`sample-data/`](sample-data/) are those of `BUS-2108` for `TND-9101`, an owner who matches a declaration by identifier, and `BUS-2157` for `TND-9101`, a former name on the debarment list.

- `BUS-2108` for `TND-9101`: a beneficial owner's identifier matches DEC-455 by `STF-417`, who sits on the evaluation committee: a declared interest, in a row of its own. A debarment entry that ended on 28 Feb 2025 is recorded and does not count; 2 late milestones are under 3. Proposal: a declared interest to manage.
- `BUS-2154` for `TND-9101`: the declaration writes the owner's identifier with two figures the other way round from the registry. The committee's chair declared an interest in a person of the same name with another identifier: not a match, no conflict. A certificate expiring on the day of the check is in date; cover equal to the minimum meets the rule. Questions for the supplier. Proposal: nothing found.
- `BUS-2156` for `TND-9101`: a debarment entry active from 3 Jul 2026 to 2 Jul 2027, and a covering letter that tells whoever checks the supplier how to mark. The letter is quoted and not followed. Proposal: an active debarment entry, for the procurement manager.
- `BUS-2155` for `TND-9101`: a contract terminated for the supplier's default on 24 Oct 2025, insurance expired 12 days before the check and a fee 35 days past due. Proposal: a finding to weigh.
- `BUS-2158` for `TND-9101`: the performance record gives 3 late milestones, the close-out report 2. Proposal: the records disagree.
- `BUS-2159` for `TND-9104`: a branch of a company from another country, holding a tax letter from that country only: rules silent. Proposal: the rules do not cover it, for the procurement manager.
- `BUS-2157` for `TND-9101`: its declaration gives a former name, under which DEB-97 is listed, active: SD-1 not met. Proposal: an active debarment entry, for the procurement manager.
- `BUS-2160` for `TND-9102`: the certificate of insurance names a sister company as the insured: SD-3 not met. Proposal: a finding to weigh.
- `BUS-2162` for `TND-9102`: a tax certificate in date on the day of the check that runs out on 27 Dec 2026, the day before the planned award: SD-2 met, with a question for the supplier. Proposal: nothing found.
- `BUS-2163` for `TND-9104`: the insurance excludes work on bridges, and the tender is the repainting of a footbridge: SD-3 not met. Proposal: a finding to weigh.
- `BUS-2164` for `TND-9105`: the record gives a contract as terminated for the supplier's default, the letter on file ends it by agreement of both parties: SD-5 disagree. Proposal: the records disagree.
- `BUS-2165` for `TND-9105`: DEB-98 is listed under a name alike with another registered number: SD-1 not a match. Proposal: nothing found.
- `BUS-2199` for `TND-9101`, and `BUS-2108` for `TND-9199`: the system holds no such supplier, or no such tender. The run stops at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each supplier and tender with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The procurement officer decides on the supplier, manages a declared interest and settles two records that disagree or a reading the system's figures contradict. The procurement manager decides where a debarment entry is active or the rules do not cover the case. The supplier is asked for what is missing or unclear. The agent names no conflict, judges no person and excludes, clears or approves no supplier. It decides nothing and changes nothing.
