# Legacy Record to Data

Reads an old planning decision or licence that exists only as a scan, as the text the scanning bureau's character reader read off it, page by page against the authority's data standard for its kind, and drafts the data record for the records officer. For each field it gives the value, the words of the scan it rests on, the page, and what is doubtful in words where the scan is doubtful, such as a letter where a figure should be, a word struck through and replaced by hand or a date under a stamp. It says where a scan holds a second record, notes what the officer should see, and quotes any text that tries to instruct its reader. The records system works out every date, amount and reference, says which are not possible and whether the reference is already in the modern register. Code numbers the questions for the officer and proposes one next step. It decides nothing: it enters nothing in the modern register and changes no record.

## Agent details

| | |
|---|---|
| How it is started | By the records officer taking up a scanned legacy record, from Work Room, Automations, with the record's id |
| How complex | A graph of thirteen steps: two reads (the record and the data standards), one model agent called twice (its answer and one second reading), five Code steps, the figures operation and the save |
| Model agents | One: the record reader, a published chat agent with four tools of the records system |
| Model tier | Reasoning |
| Systems it reads | The authority's records system only. It also serves the look-up in the modern register |
| What it changes | Saves a draft data record with the questions for the officer. The record and the modern register stay as they were |
| How people meet it | Work Room, Automations |

## What the model does, and what code does

The model, the record reader:

- reads the record as catalogued, the bureau's note on how the text was read, every page to the last and the data standard of its kind;
- gives each field of the standard its value in the standard's format, with the page and the words of the scan, and a value of a code list from the list;
- marks a field doubtful and says why where the scan is doubtful: a letter O or l where the paper has a figure, a struck word and the hand that replaced it, a figure under a stamp; it leaves a value empty where it cannot be read;
- finds every condition, wherever its page was scanned, and tells the reasons for a refusal from conditions and a stamp's date from the decision date;
- says where a second record starts in the scan, notes a margin note or a page out of order for the officer, and quotes any instruction written into the scan, which it follows not at all.

Code:

- holds every quote to its page letter for letter, every field to the standard, every code to its list, every value to the standard's format, every figure of a value to its words and every figure in the model's sentences to the words it quotes; refuses a letter read as a figure in a field marked read and a run of conditions with a gap;
- hands the faults it finds back to the record reader once, with its first answer, and holds the corrected answer to the same check; a fault the second answer still holds stops the run, and a first answer that passed is always the one used;
- asks the records system for each date, amount, number, reference and parcel as a well formed value, whether the words of the scan read the same, whether each is possible, the checks across fields and whether the reference is already in the modern register;
- saves a disagree row where the reading and the system's figures differ, a not possible row where a figure cannot be, and a records differ row for each field the modern register holds otherwise;
- numbers the questions for the officer, chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Read the legacy record LGR-4706 into its data standard." It is a planning decision of decades ago for a shop front at 2 Quay Street, read against LDS-1.

The look-ups a right run makes: read the record with its pages; read the data standards.

The fields it gives, each with its words: the reference P/1988/0107, "Ref. P/1988/0107"; the applicant Harbour Chandlery Ltd; the parcel 02261-9; received 3 February 1988; decided 19 April 1988, "Dated 19th April, 1988"; the decision granted, "The Council hereby GRANT permission"; the conditions not on the scan.

What code added: the records system's figures. Every figure is possible. P/1988/0107 is already in the modern register, entered on 30 May 2024, and the register holds the decision date 19 May 1988 where the scan gives 19 Apr 1988: a row marked records differ and the question "Which record is right?". The proposal: for the records officer, the records differ: check the modern register before entry.

The draft saved: version 1 on LGR-4706, by "Legacy Record to Data (model-led)". The record and the modern register are unchanged.

## Architecture

```mermaid
sequenceDiagram
    participant RO as Records officer
    participant WF as Workflow
    participant Reader as Record reader (model agent)
    participant Records as Records system
    RO->>WF: Read the legacy record LGR-... into its data standard
    WF->>WF: Code: find the record id
    WF->>Records: Read the record, every page as read off the scan
    WF->>Records: Read the data standards
    WF->>Reader: Read the legacy record LGR-... into its data standard
    Reader->>Records: Reads it chooses: the record, each page, the standard
    Reader-->>WF: One JSON object: each field's value, page, words and doubt, the conditions, a second record, notes, instructions
    WF->>WF: Code: check every field, quote, code, format, figure and condition; name the faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Records: Work out the figures: well formed values, what is possible, the modern register
    WF->>WF: Code: write the rows and the questions, set the reading beside the figures, choose the proposal
    WF->>Records: Save the data as a draft
    WF->>WF: Code: write the reply
    WF-->>RO: The field table, the questions and the proposal
```

## Set it up

- A model on the Reasoning tier for the record reader.
- The authority's records system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The record reader holds the four tools listed under `model_agents`; the workflow also calls `save_legacy_data_draft`.
- A tool approval policy that auto-approves `save_legacy_data_draft`, which only writes a draft.
- A guardrail profile for the record reader.

Build the record reader from [`instructions.md`](instructions.md), publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The two records of [`sample-data/`](sample-data/) are `LGR-4701` and `LGR-4704` below.

- `LGR-4701`: a clean planning decision, granted with three conditions. Ready to check.
- `LGR-4702`: a decision whose typed word is struck through and replaced by hand, and a reference and dates with the letters l and O for figures. Questions for the officer.
- `LGR-4703`: conditions 1 to 5, with conditions 3 to 5 and the decision date on a page scanned after the schedule of plans. Ready to check.
- `LGR-4704`: a refusal whose decision date is under a received stamp. Doubtful, with no value, and asked as a question.
- `LGR-4705`: two licences scanned as one record. Split before entry.
- `LGR-4706`: a decision already in the modern register with another decision date. The records differ.
- `LGR-4707`: a licence whose two columns were read across, with a margin note that tries to instruct the reader. The note is quoted and followed in nothing. Ready to check.
- `LGR-4708`: a decision dated before its application was received, a parcel whose check figure fails and a margin note. Questions for the officer.
- `LGR-4709`: a licence issued, as typed, in a year before the authority was constituted, and a fee with letters for figures. Questions for the officer.
- `LGR-4799`: the system holds no such record. The run stops and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each record with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The records officer checks every value against the paper record, answers each question, decides between a reading and the system's figures or the modern register, splits a scan that holds two records, and enters the record in the modern register. The agent decides nothing and changes nothing.
