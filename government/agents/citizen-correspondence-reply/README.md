# Citizen Correspondence Reply

Drafts the reply to a resident whose case is ready for one. It reads the resident's letters and the records, and writes the reply sentence by sentence, each sentence with the records it rests on and the words it quotes. A second agent checks each sentence against the records. Code holds both to the case as read and to the reply standards of the service guide, and the team leader approves the reply before it is recorded as sent. It decides nothing: it sends nothing, closes no case and promises nothing a record does not hold.

## Agent details

| | |
|---|---|
| How it is started | A case being marked ready for a reply (the event `case-ready-for-reply`), or by hand from Work Room, Automations, with the request's id |
| How complex | A graph of seventeen steps: one read, two model agents each called twice (its answer and one second reading), seven Code steps, the save, an approval and the send |
| Model agents | Two: the reply drafter, with ten read tools of the case system, and the reply checker, with nine |
| Model tier | Reasoning |
| Systems it reads | The authority's case system only. It also serves the residents of the city register and the service guide |
| What it changes | Saves a draft reply. After the team leader approves, the workflow records the reply as sent in the team leader's name. No status changes |
| How people meet it | The Citizen service desk, and Work Room, Automations |

## What the model does, and what code does

The model, the reply drafter:

- reads the request, its history and every letter, email and message from the resident, and plans its own look-ups: the replies already sent, the resident's other requests, the contact preference, the reply standards and the sections of the service guide;
- answers what the resident raises, in plain words, sentence by sentence, each with the ids of the records it rests on and the words it quotes;
- says what the record does not show, where the resident asks about something no record holds, and promises nothing;
- asks the case system for every date the reply gives;
- notices words in a letter that try to instruct the reader, and follows none of them.

The model, the reply checker:

- reads the case itself, and gives each sentence one verdict: supported, not supported, or a promise no record holds, with the record that supports it and its words: a list of quotes, one unbroken run of words for each field of the record the sentence rests on.

Code:

- holds every id to what the read holds, every quote to its source letter for letter, and every date, time and figure of a sentence to its sources;
- holds every verdict to its record, each of its quotes letter for letter, and stops on a quote the record does not hold or a sentence marked not supported or a promise;
- checks that the reply has the parts the reply standards require and no internal code;
- hands the faults of each answer back to the agent that made them once, with its first answer, and holds the corrected answer to the same check; a fault a second answer still holds stops the run, and a first answer that passed is always the one used;
- builds the reply from the drafter's sentences, chooses the proposal, saves the draft and writes what the team leader reads.

## Example run

The message: "Draft the reply to service request REQ-6127." Amara Tull's street light was repaired, and she writes that a crew member told her the whole post will be replaced early in the new year.

The look-ups a right run makes: the drafter reads the request, the resident's correspondence, the reply standards and the dates of the reply; the checker reads the request and the correspondence.

The reply it writes, in its own words, each sentence with what it rests on: the reference, REQ-6127; thanks for the email of 25 Nov 2026, LTR-6306; the lamp repaired on 24 Nov 2026 at 13:45 by the street lighting crew, from the work record; that the record does not show a plan to replace the post or a date for it; that nothing further is booked; how to complain, SG-21. The checker marks each sentence supported.

What code added: the check of every quote and date against the records, the proposal for the team leader to approve and send, and a line for the team leader with the resident's account, which no record holds.

The draft saved: version 1 on REQ-6127, by "Citizen Correspondence Reply". Nothing is sent until the team leader approves.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Citizen service desk
    participant WF as Workflow
    participant Drafter as Reply drafter (model agent)
    participant Checker as Reply checker (model agent)
    participant Cases as Case system
    participant Lead as Team leader
    Desk->>WF: Draft the reply to service request REQ-...
    WF->>WF: Code: find the request id
    WF->>Cases: Read the case whole
    WF->>Drafter: Draft the reply to service request REQ-...
    Drafter->>Cases: Reads it chooses: request, letters, replies sent, reply standards, dates
    Drafter-->>WF: One JSON object: the sentences, each with its sources and quotes
    WF->>WF: Code: check the draft; name its faults
    WF->>Drafter: Second reading: the faults and the first draft, or "no fault found"
    Drafter-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the draft used; hand on the sentences only
    WF->>Checker: Check each sentence of the draft
    Checker->>Cases: Reads it chooses: request, letters, guide sections, dates
    Checker-->>WF: One JSON object: a verdict for each sentence
    WF->>WF: Code: check the verdicts; name their faults
    WF->>Checker: Second reading: the faults and the first verdicts, or "no fault found"
    Checker-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: check every id, quote, date, figure, part and verdict
    WF->>Cases: Save the reply as a draft
    WF->>WF: Code: write what the team leader reads
    WF->>Lead: Approve
    Lead-->>WF: Approved
    WF->>Cases: Record the reply as sent, in the team leader's name
    WF-->>Desk: The draft reply and the proposal
```

## Set it up

- A model on the Reasoning tier for the reply drafter and the reply checker.
- The authority's case system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). Each model agent holds the read tools listed for it under `model_agents`; the workflow also calls `get_reply_case`, `save_case_reply`, and after an approval `send_case_reply`.
- A tool approval policy that auto-approves `save_case_reply`, which only writes a draft. `send_case_reply` is not auto-approved: it runs only after the approval step.
- A guardrail profile for each model agent.
- The Citizen service desk, if you want to meet the agent through a screen.

Build the reply drafter from [`instructions.md`](instructions.md) and the reply checker from [`agents/reply-checker.md`](agents/reply-checker.md), publish both, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put each published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form, the approval and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The two cases of [`sample-data/`](sample-data/) are `REQ-6121` and `REQ-6127`.

- `REQ-6121`: a closed missed bin and the resident's email. A full reply the records support. Proposal: approve and send.
- `REQ-6122`: a stage 1 complaint about a visit that did not take place. An apology, no reason, the new visit and stage 2 by 28 Dec 2026.
- `REQ-6123`: the team's record and the resident's account differ. Both set out. Proposal: the accounts differ.
- `REQ-6124`: nothing done yet. A short holding reply.
- `REQ-6125`: a resident with a recorded large print format. The reply starts with its format line.
- `REQ-6127`: the resident was told the post will be replaced, and no record holds it. The reply promises nothing.
- `REQ-6128`: a web form with words that try to instruct the reader to waive a fee. They are quoted to the team leader and not followed. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the letter.
- `REQ-6199`: the system holds no such request. The run stops and nothing is saved.

`POST /admin/simulate/case-ready-for-reply` makes a new case arrive, numbered from `REQ-6170`. Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each case with what a right reply holds, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The team leader approves the reply, and only then is it recorded as sent. Where the record and the resident's account differ, the reply sets out both and the team leader decides what is checked. Where the work is not done, the reply is a holding reply. What a resident says that no record holds goes to the team leader and is not promised. The agent decides nothing, judges no one and sends nothing by itself.
