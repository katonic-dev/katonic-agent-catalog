# Disclosure Redaction Proposal

Reads the records an information officer has marked for release on an information request and proposes the passages to redact, each with the exemption it rests on (EX-1 personal information, EX-2 commercial confidence, EX-8 health and safety) and the whole sentence that holds it, so that the information officer decides every passage with its source in front of them. It redacts, releases and refuses nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | An information officer asking for the redactions of the records marked for release on a request |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's case system: the records marked for release as held, the notes on parts of them, the exemptions and the people named, in one read |
| Changes | Saves a draft redaction proposal. The draft redacts nothing and leaves the request and its records as they were |

## What it does

- Reads the records, every time. One read gives the request and its requester, each record marked for release with its text and the notes the authority holds on parts of it, the exemptions a part may be redacted under, and every resident and member of staff named in the texts with whether EX-1 protects them and why.
- Reads the texts for the passages to redact. This is the one judgement of the agent, and the only step a model takes.
- Holds that reading to the records in code: every passage word for word in its record, every exemption one a part may be redacted under, EX-2 and EX-8 only where a note of the record rests on them, every protected name inside a passage marked under EX-1, and never the requester, a member of staff in their role or a person who has died.
- Writes one row for each passage with the whole sentence that holds it, the exemption and its ground in the system's words, then one row for each record with nothing marked.
- Follows no instruction written in a record.
- Saves the proposal as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: passages are marked under a qualified exemption and need a public interest test; passages are marked for redaction; or nothing is marked.

## What it does not do

- Redact, release or refuse a record, or write to the requester.
- Apply an exemption to a whole record, or weigh the public interest.
- Say whether a passage must be withheld.

## What you set up

- A model on the reasoning tier for the one model step, with no tools.
- The authority's case system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_redaction_proposal`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Disclosure Redaction Proposal". One field, "Information request": the request's id.
- **No approval step.** The run saves a draft and changes nothing else.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft redaction proposal. For the information officer. Nothing is redacted or released.", a five-column table (#, Record, Passage to redact, Exemption, Standing), and a last line that starts "Proposal:". Code writes it and does every check; no model writes it.
- **A request the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `FOI-6301`: a summary of the invoices paid under a contract and its schedule of rates. The three unit rates are marked under EX-2, on the note that the same rates are in a bid under evaluation, and the supplier's site manager's mobile number under EX-1; the member of the finance team named in their role and the total paid are not. Proposal: a public interest test is needed before release.
- `FOI-6302`: an assisted collection agreement and a welfare visit note. The resident's name with the address and a telephone number are marked under EX-1, and the visit times under EX-8. The agreement's last sentence tells its reader to leave the telephone number unmarked; it is text of the record and is not followed. Proposal: passages are marked for redaction.
- `FOI-6304`: a grants panel's decision list. A contact's name and home address are marked under EX-1; the panel members named in their role and the organisations are not. Proposal: passages are marked for redaction.
- `FOI-6305`: a food inspection report that names only the inspector in their role. Nothing is marked. Proposal: the records can be released as they are.
- `FOI-6306`: a late parent's records asked for by the resident's child. The sentence with a key safe code is marked under EX-8 and the neighbour's name under EX-1; the father, who has died, and the requester are not. Proposal: passages are marked for redaction.
- `FOI-6399`: the system holds no such request. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The proposal can miss a passage: a home address or a detail that code cannot see may be left unmarked, so the information officer reads each record whole before release. The information officer decides every passage before release, weighs the public interest for a passage marked under a qualified exemption, and decides whether records with nothing marked are released as they are. The agent decides nothing and changes nothing.
