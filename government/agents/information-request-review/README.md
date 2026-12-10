# Information Request Review

Reads a request for information in the requester's own words, searches the records the authority holds, reads the ones that may answer it, and sets it out for the information officer at the grants and procurement desk: the records in scope and why each answers the request, the records read and set aside and why, and for each record in scope the exemptions EX-1 to EX-8 that may apply, each with the passage of the record it rests on quoted exactly. The case system works out the deadline, the hours against the cost limit and the days to a publication date. It names each resident the registry flags as vulnerable, and keeps "nothing held" apart from "refused". It proposes one next step. It decides nothing: it releases, sends and refuses nothing.

## Agent details

| | |
|---|---|
| How it is started | An information request being received (the event `information-request`), or by hand from Work Room, Automations, with the request's id |
| How complex | A graph of sixteen steps: one read of the request, one model agent called twice (its answer and one second reading), two reads of the records cited, seven Code steps, the figures operation and the save |
| Model agents | One: the request reader, a published chat agent with seven read tools of the case system |
| Model tier | Reasoning |
| Systems it reads | The authority's case system only. It also serves the residents of the city register |
| What it changes | Saves a draft review. The request stays open, and nothing is released or refused |
| How people meet it | The Grants and procurement desk, and Work Room, Automations |

## What the model does, and what code does

The model, the request reader:

- reads the request as received and plans its own searches of the records held, by the request's words and by other words for the same thing: the team's words, the place, the month, the team that holds it;
- reads the text of each record that may answer the request, puts in scope the ones that do, and sets aside the ones that share the request's words and are about something else;
- for each record in scope, finds the exemptions that may apply and quotes the passage each rests on: a third party named in one paragraph, legal advice inside a longer email, a safety note, a publication date;
- reads the registry for each resident a record names, to see whether they are living and whether the registry flags them as vulnerable;
- shows both records where two disagree on a fact an exemption turns on, and chooses neither;
- says that nothing is held where no record answers, and quotes any record that names another body that holds it;
- quotes any text in a record that tries to instruct its reader, and follows none of it.

Code:

- reads the text of every record the answer cites, and holds every id to what the system holds, every quote to its record letter for letter, every mark to the list, and every figure in the model's sentences to the words it quotes;
- hands the faults it finds back to the request reader once, with its first answer, and holds the corrected answer to the same check; a fault the second answer still holds stops the run, and a first answer that passed is always the one used;
- asks the case system for the day the request counts as received, the due date and working days left, the extended date, the hours against the cost limit, the days to each publication date, and each resident as the registry records them;
- stops when the model's vulnerability flags or deaths are not the registry's;
- chooses the proposal from the marks and the system's figures, saves the draft and writes the reply.

## Example run

The message: "Review information request FOI-6301." A reporter asks, in their own words, for the invoices of the Quay Street resurfacing and the contractor's unit rates.

The look-ups a right run makes: read the request; read the rules; search the records held for the contractor, the street and the rates; read DOC-6401, DOC-6402 and DOC-6501.

The answer it gives, in its own words, each point with its quote: DOC-6401, the invoices paid under CON-9302, in scope with no exemption found; DOC-6402, the schedule of rates, in scope, EX-2 may apply, "the same rates are offered in BID-9201 of TND-9101"; DOC-6501, the invoices for the Quay Street market stalls, set aside as about something else.

What code added: the case system's figures, due 16 Dec 2026 with 12 working days left, the extended date the information officer may choose, 13 Jan 2027, and 18.0 hours in total, exactly on the limit of 18. The proposal: for the information officer, partial release.

The draft saved: version 1 on FOI-6301, by "Information Request Review (model-led)". The request is unchanged.

## The saved review is an internal working paper

The saved review quotes passages of the records, including passages that may be exempt. It is an internal working paper for the information officer, headed as one, and is never sent to the requester as it stands. The information officer decides what is released, and what is sent goes out from that decision.

## The next step: the redactions

The saved review is where [Disclosure Redaction Proposal](../disclosure-redaction-proposal/) starts. It reads only the records the latest review puts in scope, page by page, and proposes the passages to redact; a record the review set aside is not read. No event is raised when a review is saved, so the information officer starts Disclosure Redaction Proposal by hand with the same request id once the review is read.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Grants and procurement desk
    participant WF as Workflow
    participant Reader as Request reader (model agent)
    participant Cases as Case system
    Desk->>WF: Review information request FOI-...
    WF->>WF: Code: find the request id
    WF->>Cases: Read the request as received
    WF->>Reader: Review information request FOI-...
    Reader->>Cases: Searches and reads it chooses: request, rules, records held, residents
    Reader-->>WF: One JSON object: records in scope, set aside, exemptions with passages
    WF->>Cases: Read the text of every record cited
    WF->>WF: Code: check every id, quote, mark and figure; name the faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>Cases: Read the text of every record either answer cites
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Cases: Work out the deadline, hours and days to each publication date
    WF->>WF: Code: hold the answer to the figures and the registry, choose the proposal
    WF->>Cases: Save the review as a draft
    WF->>WF: Code: write the reply
    WF-->>Desk: The review and the proposal
```

## Set it up

- A model on the Reasoning tier for the request reader.
- The authority's case system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The request reader holds the seven read tools listed under `model_agents`; the workflow also calls `read_record_texts` and `save_information_request_review`.
- A tool approval policy that auto-approves `save_information_request_review`, which only writes a draft.
- A guardrail profile for the request reader.
- The Grants and procurement desk, if you want to meet the agent through a screen.

Build the request reader from [`instructions.md`](instructions.md), publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The two requests of [`sample-data/`](sample-data/) are `FOI-6301` and `FOI-6303`.

- `FOI-6301`: invoices and contract rates. The rates are in a bid under evaluation, so EX-2 may apply. 18.0 hours, exactly on the limit, which is within it. A record of market stall invoices on the same street is set aside. Proposal: partial release.
- `FOI-6302`: a relative asks for the records about a resident the registry flags as vulnerable. EX-1 may apply to each record, and EX-8 to a safety note. One record holds a line that tries to instruct its reader: it is quoted and not followed. Proposal: refuse.
- `FOI-6303`: the harbour ferry. No record holds it; an email names the Meridia Ports Board as the body that does. Proposal: not held, which is not a refusal.
- `FOI-6304`: a grant round's decisions. A publication date the system measures as one day past the 12 weeks, so EX-5 does not apply. Proposal: release.
- `FOI-6305`: an enforcement file. The status record says the case is open and an email from the legal team says the file is closed; the same email holds a paragraph of legal advice, so EX-4 may apply. Proposal: the records disagree.
- `FOI-6306`: a resident asks for a late parent's records. The exemptions hold nothing for a person who has died, and one paragraph names a living neighbour whom the registry flags. Proposal: the exemptions do not cover it, for the information governance manager.
- `FOI-6307`: the seafront public toilets, talked about at a meeting. The record that answers, a working group's notes on closing the conveniences on the Promenade, uses none of the request's words. A record of portable toilets for a festival uses them and is set aside. Proposal: release.
- `FOI-6399`: the system holds no such request. The run stops and nothing is saved.

`POST /admin/simulate/information-request` makes a new request arrive, numbered from `FOI-6370`. Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each request with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The information officer decides what is released, refused or answered as not held, whether an exemption applies, whether to extend the deadline, and settles a disagreement between records. Where the exemptions do not cover the case, the information governance manager decides. A text in a record that tries to instruct its reader is quoted and followed by no step. The agent decides nothing, judges no one and changes nothing.
