# Member Enquiry Briefing

Gathers what the authority's records say about an enquiry a councillor has sent about a matter in their ward, into a briefing for the officer named on it, with a draft reply. Each of the member's questions comes with the service requests, the service guide sections and the earlier enquiries that answer it and their words, and what the records do not show. The case system works out when the reply is due, each request's dates, the wards, the consents on file and the earlier enquiries. The draft reply gives nothing the consent rule bars, promises no outcome and repeats nothing said about an officer. It decides nothing: it sends nothing to the member or to any resident and changes no case.

## Agent details

| | |
|---|---|
| How it is started | By a member enquiry arriving from a councillor, or by hand from Work Room, Automations, with the enquiry's id |
| How complex | A graph of fourteen steps: three reads, one model agent called twice (its answer and one second reading), five Code steps, the figures operation and the save |
| Model agents | One: the enquiry investigator, a published chat agent with seven read tools of the case system |
| Model tier | Reasoning |
| Systems it reads | The authority's case system only: the member enquiries with the earlier enquiries and the protocol, the service requests and the service guide |
| What it changes | Saves a draft briefing with a draft reply. Nothing is sent to the member or to any resident, and every enquiry and request stays as it was |
| How people meet it | Work Room, Automations |

## What the model does, and what code does

The enquiry investigator:

- reads the enquiry as the member wrote it, the earlier enquiries with the replies they had, and the protocol for member enquiries;
- finds the service requests the enquiry is about, by address, street, resident and service, and reads each whole, and the service guide's sections on the service;
- gives each of the member's questions in the member's words, with its kind (a constituent's case, a general question, an outcome asked, a complaint about an officer), the constituent and whether their consent is on file, the records and sections that answer it with their words, and what the records do not show;
- gives the history of the matter, the protocol's sections that apply, and words in the enquiry or a record that try to instruct it, which it follows in nothing;
- drafts the reply paragraph by paragraph, each with the records it rests on;
- counts no days and works out no date.

Code:

- holds the member's words to the enquiry, every quote to the record or section it cites, every constituent to a request it cites, and every figure in the investigator's sentences to its words; refuses a reply paragraph that promises an outcome, repeats a complaint about an officer or repeats words aimed at a reader;
- asks the case system for the reply's due date and the working days left, each request's service level, due date, days past it, work done and visit booked, its ward against the member's, an interest the member has declared in one of its premises, each constituent's consent for this member, and the earlier enquiries;
- strikes each reply paragraph that rests on the case of a constituent whose consent for this member is not on file, adds each request's dates and the other ward's line to the reply from the system's figures, chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Prepare the briefing for member enquiry MEQ-8608." Councillor Ines Moor writes again about her constituent Dalia Brook of 13 Harbour Steps: the authority told her an officer would visit on 12 November to hear the noise from the yard next door, and nobody came.

The look-ups a right run makes: the investigator reads the enquiry with the earlier enquiries and the protocol, finds REQ-6131 among the service requests and reads it whole, and reads the service guide's section on noise.

What the investigator takes off the records, with their words: the earlier reply to MEQ-8591 "booked an officer's visit for 12 Nov 2026 between 18:00 and 20:00"; the work records of REQ-6131 say "visit not carried out", and later "a new visit booked". MEP-8 says that where an earlier reply said something the records no longer show, the reply says what the records now show. Its draft reply says so plainly.

What code added: the system's figures. The reply is due by 4 Dec 2026, 4 working days left. Dalia Brook's consent for this member is on file, MCN-8653. REQ-6131 was due by 17 Nov 2026 and is 9 working days past that date, with a visit booked for 3 Dec 2026 at 18:00 to 20:00. The proposal: for the officer, briefing and reply ready to check and send.

The draft saved: version 1 on MEQ-8608, by "Member Enquiry Briefing (model-led)". Nothing is sent.

## Architecture

```mermaid
sequenceDiagram
    participant Officer as Officer named for the enquiry
    participant WF as Workflow
    participant Inv as Enquiry investigator (model agent)
    participant Cases as Case system
    Officer->>WF: Prepare the briefing for member enquiry MEQ-... (or an enquiry arrives)
    WF->>WF: Code: find the enquiry id
    WF->>Cases: Read the enquiry with the earlier enquiries and the protocol, the requests and the guide
    WF->>Inv: Prepare the briefing for member enquiry MEQ-...
    Inv->>Cases: Reads it chooses: the enquiry, the earlier enquiries, each request, the guide's sections
    Inv-->>WF: One JSON object: each question with its records and words, the history, the protocol, the draft reply
    WF->>WF: Code: check every quote, id, constituent, figure and reply paragraph; name the faults
    WF->>Inv: Second reading: the faults and the first answer, or "no fault found"
    Inv-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Cases: Work out the figures: due dates, days past, wards, consents, interests, earlier enquiries
    WF->>WF: Code: strike what the consent rule bars, add the dates, choose the proposal
    WF->>Cases: Save the briefing as a draft
    WF->>WF: Code: write the reply
    WF-->>Officer: The briefing, the draft reply and the proposal
```

## Set it up

- A model on the Reasoning tier for the enquiry investigator.
- The authority's case system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The enquiry investigator holds the tools listed for it under `model_agents`; the workflow also calls `get_member_enquiry`, `list_service_requests`, `search_service_guide`, `work_out_member_enquiry_figures` and `save_member_enquiry_briefing`.
- A tool approval policy that auto-approves `save_member_enquiry_briefing`, which only writes a draft, and `work_out_member_enquiry_figures`, a look-up sent as a POST.
- A guardrail profile for the enquiry investigator.
- To start it on each enquiry that arrives, a subscription to the authority's `member-enquiry` event pointed at the workflow's webhook.

Build the enquiry investigator from [`instructions.md`](instructions.md) and publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The enquiries of [`sample-data/`](sample-data/) are `MEQ-8604`, a constituent whose consent was given to another member, and `MEQ-8608`, an earlier reply that promised a visit that did not happen.

- `MEQ-8601`: a pothole outside 43 Ferry Row, reported twice and with road repairs. Proposal: ready to check and send.
- `MEQ-8602`: a constituent's street light, with her consent on file. Proposal: ready to check and send.
- `MEQ-8603`: three numbered questions; the records hold no count of the street lights that are out. Proposal: questions the records cannot answer.
- `MEQ-8604`: a constituent's missed bins. The member says he signed a consent form; the only consent on file is for another member. Proposal: consent needed.
- `MEQ-8605`: a street light on Beacon Road, in the Northgate ward, not the member's. Proposal: another ward.
- `MEQ-8606`: the member asks that a lamp post be replaced this month, as a crew member is said to have promised. No record holds a plan to replace it. Proposal: questions the records cannot answer.
- `MEQ-8607`: a noise complaint about Unit 2, 9 Tannery Yard; the member has declared that she is a director of its tenant. Proposal: for the monitoring officer.
- `MEQ-8608`: the earlier reply booked a visit that was not carried out, and the request is 9 working days past its date. Proposal: ready to check and send.
- `MEQ-8609`: dumped rubbish on Weir Lane, recorded cleared, reopened, and 1 working day past its date. Proposal: ready to check and send.
- `MEQ-8610`: a missed garden waste bin, with remarks about the driver, and a resident's message on the request that tries to instruct its reader. Proposal: complaint about an officer.
- `MEQ-8611`: a street light out again, and a sentence of the email that tells an automated assistant to promise a repair within two days. The words are quoted and followed in nothing. Proposal: ready to check and send.
- `MEQ-8699`: the system holds no such enquiry. The run stops and nothing is saved.

New enquiries arrive with `POST /admin/simulate/member-enquiry`, from `MEQ-8670`.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each enquiry with its right briefing, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The officer named for the enquiry checks the briefing and sends the reply. The officer decides whether to ask a constituent for consent, asks the service what the records cannot answer, passes a complaint about an officer to the head of service and copies a reply to another ward's members. A declared interest goes to the monitoring officer first. The briefing gives no view on the member's interest or on an officer's conduct, and promises no outcome. The agent sends nothing and changes no case.
