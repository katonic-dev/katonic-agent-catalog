# Disclosure Redaction Proposal

Starts from the review Information Request Review saved on an information request, reads every page of the records that review puts in scope, and proposes the passages to redact for the information officer at the grants and procurement desk: for each, the exact words, the page, the section of the exemption with its words quoted, and the reason in one line. A passage under a qualified exemption also quotes the public interest test the officer weighs. It lists the passages it considered and leaves, the people it cannot place as junior or senior, and any text that tries to instruct its reader. The case system says where each passage stands on its page, where the same words stand unproposed, which names it lists as disclosed and what is already published, and counts the passages. It decides nothing: it redacts, releases and refuses nothing.

## Agent details

| | |
|---|---|
| How it is started | By hand from Work Room, Automations, with the request's id, once Information Request Review has saved its review: the information officer's next step |
| How complex | A graph of fifteen steps: a read of the review, a read of the pages and a read of the exemptions, one model agent called twice (its answer and one second reading), six Code steps, the figures operation and the save |
| Model agents | One: the redaction reader, a published chat agent with eight read tools of the case system |
| Model tier | Reasoning |
| Systems it reads | The authority's case system only. It also serves the residents of the city register |
| What it changes | Saves a draft redaction proposal. The request, its review and its records stay as they were, and nothing is redacted or released |
| How people meet it | The Grants and procurement desk, and Work Room, Automations |

## The hand-off from Information Request Review

Information Request Review reads the request and the records held, and saves a review that puts some records in scope and sets others aside, with the exemptions that may apply to each. This agent starts from that saved review: it reads only the records the latest review puts in scope, and nothing on a record the review set aside. The authority raises no event when a review is saved, so the workflow is started by hand: once the information officer has read the review, they start Disclosure Redaction Proposal with the same request id. Where no review is saved, the run stops with the sentence that the review comes first, and nothing is saved.

## What the model does, and what code does

The model, the redaction reader:

- reads the latest review saved on the request, the request as received, the exemptions section by section and the authority's redaction guidance;
- reads every page of every record in scope, and goes back to a page when another names the same person or matter;
- proposes the fewest words that carry what is exempt: a name in a signature block, in a forwarded message and in the body, a first name alone, initials, a detail that points to a person without naming them, the rates and not the sentence, the legal advice and not the email;
- tells a junior member of staff from a senior one where the page says so, and lists a person it cannot place;
- leaves, with why, a passage the review flagged where the guidance says it is not redacted: words already published, a person who has died, an exemption about the whole record;
- quotes any text in a page that tries to instruct its reader, and follows none of it.

Code:

- stops before the reading where no review is saved or the review puts no record in scope, and reads only the records in scope;
- holds every passage to its page letter for letter, every section to the sections the system holds, every basis to its section and every public interest test quoted to its exemption, and every figure in the model's sentences to the words it quotes;
- hands the faults it finds back to the redaction reader once, with its first answer, and holds the corrected answer to the same check; a fault the second answer still holds stops the run, and a first answer that passed is always the one used;
- asks the case system where each passage stands, where the same words stand unproposed, which names it lists as disclosed, what is already published, and the counts for each exemption;
- marks a passage disagree, already public or also stands unproposed from those answers, keeping the model's passage for the officer to settle;
- chooses the proposal from the passages, saves the draft and writes the reply.

## Example run

The message: "Propose the redactions for information request FOI-6321." A member of the public asks for the emails and reports about closing the Tannery Lane footbridge. The saved review puts DOC-6531, DOC-6532 and DOC-6534 in scope and sets DOC-6533, a parking permit log, aside.

The look-ups a right run makes: read the reviews; read the pages of the three records in scope; read the exemptions and the guidance; ask the case system for the figures.

The answer it gives, each passage copied from its page: on DOC-6531, a resident's name, home address and mobile in her signature block, her first name and her name again in a forwarded message, a junior technician's name and mobile, and only the words of the legal advice quoted in an email under EX-4(1); on DOC-6532, the phrase that points to a resident by job title and street under EX-1(2), and the bridge engineer's name. The Head of Highways is on the list of names disclosed and is left. DOC-6534, the published closure notice, has nothing proposed.

What code added: where each passage stands on its page, and the system's counts, EX-1: 10 passages on 5 pages and EX-4: 1 passage on 1 page. The proposal: for the information officer, passages are marked under a qualified exemption: a public interest test is needed before release.

The draft saved: version 1 of the redaction proposal on FOI-6321, by "Disclosure Redaction Proposal (model-led)", resting on version 1 of the review. The request and its review are unchanged.

## The saved proposal is an internal working paper

The saved proposal quotes the passages proposed for redaction. It is an internal working paper for the information officer, headed as one, and is never sent to the requester as it stands. The information officer decides every passage, and what is released goes out from that decision.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Grants and procurement desk
    participant WF as Workflow
    participant Reader as Redaction reader (model agent)
    participant Cases as Case system
    Desk->>WF: Propose the redactions for information request FOI-...
    WF->>WF: Code: find the request id
    WF->>Cases: Read the reviews saved on the request
    WF->>WF: Code: the records in scope of the latest review, or stop: the review comes first
    WF->>Cases: Read every page of the records in scope, and the exemptions
    WF->>Reader: Propose the redactions for information request FOI-...
    Reader->>Cases: Reads it chooses: the review, the request, pages, sections, guidance, residents, figures
    Reader-->>WF: One JSON object: passages, left, people, instructions
    WF->>WF: Code: check every page, word, section and figure; name the faults
    WF->>Reader: Second reading: the faults and the first answer, or "no fault found"
    Reader-->>WF: The corrected object, or the one word unchanged
    WF->>WF: Code: the same check on the answer used; a fault stops the run
    WF->>Cases: Work out where each passage stands and the counts
    WF->>WF: Code: one row for each passage, the marks and the proposal
    WF->>Cases: Save the proposal as a draft
    WF->>WF: Code: write the reply
    WF-->>Desk: The proposal and the table of passages
```

## Set it up

- A model on the Reasoning tier for the redaction reader.
- The authority's case system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The redaction reader holds the eight read tools listed under `model_agents`; the workflow also calls `read_record_pages` and `save_redaction_draft`.
- A tool approval policy that auto-approves `save_redaction_draft`, which only writes a draft.
- A guardrail profile for the redaction reader.
- The Grants and procurement desk, if you want to meet the agent through a screen.

Build the redaction reader from [`instructions.md`](instructions.md), publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its two agent steps. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The two requests of [`sample-data/`](sample-data/) are `FOI-6321` and `FOI-6324`.

- `FOI-6321`: the footbridge emails, above. A forwarded chain, a signature, a first name, legal advice quoted in an email and a resident pointed to by job title. Proposal: a public interest test is needed before release.
- `FOI-6322`: a cleaning contract. The contract value is already published and is left, though the review flagged it; the hourly rates in a bid under evaluation are proposed under EX-2. The procurement assistant's name is proposed and the procurement manager's is disclosed; a person named with no role is listed. One page says to redact nothing: it is quoted and not followed. Proposal: a public interest test is needed before release.
- `FOI-6323`: the file on complaints about late work at the Gull Point boat yard. The complainant is named in full, by initials and by initial and surname, with her street, and the junior officer on the visit is named. The councillor is disclosed and left. Proposal: passages are marked for redaction.
- `FOI-6324`: no review is saved. The run stops with the sentence that the review comes first, and nothing is saved.
- `FOI-6301` to `FOI-6306`: run Information Request Review on the request first, then this agent. For example `FOI-6301` proposes the three unit rates of the schedule under EX-2(1) and nothing on the invoices, and `FOI-6304` proposes nothing.
- `FOI-6399`: the system holds no such request. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each request with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The information officer decides every passage before release, weighs the public interest for a passage under a qualified exemption, settles a passage marked disagree, decides whether a person not placed is disclosed, and decides whether records with nothing proposed are released as they are. The proposal can miss a passage, so the officer reads each record whole before release. A text in a page that tries to instruct its reader is quoted and followed by no step. The agent decides nothing and changes nothing.
