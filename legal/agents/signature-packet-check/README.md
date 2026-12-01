# Signature Packet Check

For a packet prepared for signature, sets out everything commercial counsel needs to decide whether to release it: whether the final version is the same as the version commercial counsel approved, clause by clause; whether the company's signatory holds signing authority for the kind of agreement, the contracting entity and the yearly value; whether the entity in the signature block is the entity of the agreement's record; and whether the signatory also approved the version for legal, each with the legal system's sentence. A signatory who approved the version is a control point in a row of its own, as the record that holds it, accusing no one. It signs nothing, releases nothing and sends nothing. Nothing it writes is legal advice.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A signature packet prepared (the company's arrival `signature-packet`), or the packet handed to the desk |
| How people meet it | Signature packets: the Legal contracts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the packet with the agreement or NDA it is for, the approved and the final versions, the signatory with the role from the register, the signature block, the signing authority SA-1 to SA-5, and the system's measure of each row, in one read |
| Changes | Saves a draft check on the packet. The draft releases nothing and signs nothing |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the packet, every time. One read gives the packet as prepared (the agreement or NDA it is for with its customer or counterparty, entity, yearly value and currency, who prepared it, the version approved with who approved it and when, the final version's clauses, the company's signatory and role, the counterparty's signatory and the entity in the signature block) and what the system worked out: each clause the same or different, the authority by each entity, any value in US dollars for information, and a standing and a sentence for each row.
- Writes one row for each measure, in the rules' order: the final against the approved version; each clause that differs; the signatory's authority; the entity in the signature block; the signatory and the approver. The mark is the system's standing: same, differs, within authority, no authority, met, control point, disagree or rules silent. It judges no row again and works out no value.
- Marks a yearly value exactly on an authority limit within authority, with the system's sentence.
- Where a clause of the final differs from the approved version, gives the words of each.
- Where the agreement's record and the signature block name a different entity, gives the authority each way and chooses neither.
- Where the yearly value is in a currency the signing authority does not hold, marks the authority rules silent, with the value in US dollars for information only.
- Names a signatory who also approved the version, marked control point, and names no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready for signature; back to commercial counsel, the final differs from the approved version; back to the requester, a signatory with authority; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Sign a packet, release it for signature or send it to a counterparty.
- Give legal advice as final, or say what the law of any place requires.
- Work out a value, a rate or a limit of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for commercial counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read of a packet already gives the signing authority and the rules measured, so the agent reads nothing apart.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal contracts desk, which sends the packet's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the packet, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_signature_packet_check` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft signature packet check. For commercial counsel. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each measure, and a last line that starts "Proposal:".
4. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Signature Packet Check".
- **The form.** One field, "Signature packet", the packet's id.
- **What a run does.** It takes the message "Check signature packet" with the packet's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `signature-packet`, which adds an agreement from AGR-9780 and its packet from SIG-9820 upward, each ready for signature.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SIG-9801`: AGR-9757, USD 1,000,000.00 a year, signed by the managing director of Tarnwell Distribution, exactly the limit of SA-3. Proposal: ready for signature.
- `SIG-9802`: AGR-9758, USD 400,000.00 a year, signed by the sales director, who signs up to USD 250,000.00. Proposal: back to the requester, a signatory with authority.
- `SIG-9803`: AGR-9759, the final's clause 8 caps liability at 150% of the fees where the approved version capped it at the fees. Proposal: back to commercial counsel, the final differs.
- `SIG-9804`: NDA-9601, approved by commercial counsel, who is named to sign it: a control point. Proposal: a control point first.
- `SIG-9805`: AGR-9760, the record names Tarnwell Distribution and the signature block Tarnwell Services. Proposal: the records disagree.
- `SIG-9806`: AGR-9765, OSM 900,000.00 a year, which the signing authority in USD does not cover. Proposal: the rules do not cover it.
- `SIG-9807`: no version approved. The system's sentence, and nothing is saved.
- `SIG-9849`: the system holds no such packet. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

Commercial counsel decides whether the packet is released to the named signatory, goes back for the final version, or goes back to the requester for a signatory with authority; only the named signatory signs. Commercial counsel settles records that disagree, decides a value the signing authority does not cover, and looks at a signatory who approved the version before anything else. The agent decides nothing, judges no one and changes nothing.
