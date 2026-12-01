# Legal contracts desk

The settings folder that turns the Katonic case desk into the legal contracts desk of a company's in-house legal team. Four kinds of case sit in one queue: an NDA received, a customer's markup of the company's terms, a signature packet, and the obligations register of a signed contract or of today. Each kind goes to its own agent. Commercial counsel decides, and the general counsel a position beyond the playbook's fallback. Nothing on this desk is legal advice.

Tarnwell Group (an invented company), its counterparties, customers, suppliers, contracts and staff are invented, and no law named here is a real one.

## The four kinds of case

| Kind | Agent | What the agent does | Who decides |
|---|---|---|---|
| NDA | [NDA Review](../../agents/nda-review/README.md) | Each required term present or missing, each term against the playbook, clauses outside it, the open matters check, and a draft reply (NR-1 to NR-9) | Commercial counsel; the general counsel beyond the fallback |
| Markup | [Contract Markup](../../agents/contract-markup/README.md) | Each clause unchanged, changed, deleted or added, each change against the playbook, unmarked changes, and a draft reply (MK-1 to MK-9) | Commercial counsel; the general counsel beyond the fallback |
| Signature packet | [Signature Packet Check](../../agents/signature-packet-check/README.md) | The final against the approved version, the signatory's authority, the entity in the signature block, the signatory against the approver (SA-1 to SA-5, SG-1 to SG-7) | Commercial counsel |
| Obligations | [Obligation Register](../../agents/obligation-register/README.md) | Each obligation with its due date and standing, for one contract or for today (OG-1 to OG-9) | Commercial counsel, with each obligation's owner |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request in a few lines and then repeats, word for word, the "How to work", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`. The case carries the message the agent's own tests send ("Review NDA NDA-9601.", "Review the markup MKP-9701.", "Check signature packet SIG-9801." or "Prepare the obligation register for AGR-9761."), and names no other id of its own kind, so each agent's workflow form finds the one id in what the desk sends; the case for today names no contract.

## What the desk does not do

A decision records what commercial counsel or the general counsel decided, and nothing more. The desk accepts no term, agrees no redline, signs, releases and sends nothing, marks no obligation done and calls no change operation of the company. The person who entered a case cannot decide it.

## Decisions

| Kind | Decisions, in order | What the proposal marks |
|---|---|---|
| NDA | Accept the review; To the general counsel; Settle a record first; Send back to the agent | Follows the playbook, fallback positions and required terms missing mark Accept the review; beyond the fallback marks To the general counsel; a control point and records that disagree mark Settle a record first; the playbook does not cover it marks none |
| Markup | Accept the review; To the general counsel; Settle a record first; Send back to the agent | As for an NDA |
| Signature packet | Release for signature; Back to commercial counsel for the final version; Back to the requester for a signatory; Settle a record first; Send back to the agent | Each proposal marks its own button; the rules do not cover it marks none |
| Obligations | Accept the register; Settle a record first; Send back to the agent | Nothing due, due soon and overdue mark Accept the register; a control point and records that disagree mark Settle a record first; the rules do not cover it marks none |

## Marks

Quiet, grey with a tick: present, standard, unchanged, same, within authority, met, not due, done. Quiet, grey with a dash: nothing found, waiting. Amber with an exclamation mark: fallback, wording changed, due soon, done late. Red with a cross (the engine's sign for the tone): missing, beyond the fallback, differs, no authority, overdue. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.

## The thirty-two demo cases

In the order of the queue (`cases.json` is written last to first): NDA-9601, NDA-9602, NDA-9603, NDA-9607, NDA-9604 (control point), NDA-9605 (records disagree), NDA-9606 (rules silent), NDA-9699 (not held); MKP-9701 to MKP-9703, MKP-9704 (control point), MKP-9705 (records disagree), MKP-9706 (rules silent), MKP-9749 (not held); SIG-9801 to SIG-9803, SIG-9804 (control point), SIG-9805 (records disagree), SIG-9806 (rules silent), SIG-9807 (no approved version), SIG-9849 (not held); AGR-9761, CTR-8603, AGR-9762 (control point), AGR-9763 (records disagree), CTR-8605 (rules silent), AGR-9764, the run for today (control point), CTR-8650 (a draft), AGR-9799 (not held). Every right answer is the one `demo-company/SCENARIOS.md` gives for the company's date of 30 Nov 2026.

## Which engine it needs

[katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk) at its `main` of 26 November 2026 or later (commit 4510e5e), the engine the procurement and sales desks name. The five-column tables are read by their own header row. The engine marks the decision of the desk's whole list whose prefix is the longest the proposal starts with, so the NDA and the markup share one "Accept the review".

## Run it

In the engine's folder, with `DESK_CONFIG=../katonic-agent-catalog/legal/desks/contracts/desk.config.json`, `KATONIC_BASE_URL`, `KATONIC_API_KEY`, and the agent ids in `NDA_REVIEW_AGENT_ID`, `CONTRACT_MARKUP_AGENT_ID`, `SIGNATURE_PACKET_CHECK_AGENT_ID` and `OBLIGATION_REGISTER_AGENT_ID`, then `SEED_DEMO=true npm start`. Without a platform, start the engine's stand-in with the same `DESK_CONFIG` (`node demo/fake-platform.js`) and point `KATONIC_BASE_URL` at it.

## Without a platform

The stand-in answers from `demo-replies.json`, keyed by the start of the case title. Each full reply is what the agent's workflow form, its `workflow/step.py`, writes from the invented company's own read and its answer to the save, built by a script; the Saved line says it comes from the stand-in and that nothing was saved or changed. A case not held gets two sentences; a packet with no approved version and a contract not signed get the system's set reply.

## How it was tested

`demo-company/tests/test_desk_legal_contracts.py` holds the settings to the workflow forms and the company on a laptop: one canned reply for each case and the queue in the design's order; each case carrying its agent's test message, with the workflow's first step finding the case's own id in the instruction and the case together; each canned reply equal, line for line, to the reply `step.py` writes against the service (with the stand-in's Saved line); each case's chip fields matching the marks of its reply; each instruction repeating the agent's four sections word for word; each proposal marking exactly one button of its kind by the engine's longest-prefix rule, or none where the rules are silent; and every mark known to the desk.

Not yet run: the desk against the engine's stand-in through its API (the engine's own functions and its HTTP routes), a browser look, and a run against real agents on a platform. A person has not yet looked at the desk.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the four instructions |
| `cases.json` | The thirty-two demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
