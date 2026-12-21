# Certificate and Endorsement Preparation

Prepares the certificate of insurance from a certificate request, or the endorsement wording from a change request, from the insurer's own templates and the policy as it stands on the date asked. A reader reads the request in the requester's words and the policy wording with its endorsements, and says whether the policy holds each thing asked, quoting both. Code checks every quote, name, limit and date against the servicing system, and the certificate shows only what the policy holds. The servicing officer issues every document. The agent never issues a document, changes a policy or contacts a customer, a broker or a certificate holder.

| | |
|---|---|
| Type and form | Model-led workflow, event-triggered |
| What starts it | A certificate request or a change request that arrives at the servicing desk. The desk sends its id |
| How people meet it | An application: the Policy servicing desk |
| Reads from | The insurer's policy servicing system: a request in the requester's words, the policy wording with every endorsement on a date, and the request whole with the system's check against the policy as it stands, or measured against the servicing rules, with its template |
| Changes | Saves the certificate or the endorsement as a draft. The draft issues nothing, adds nothing to a policy and sends nothing to anyone |

## What it does

- Hands the reading to one model agent, the request reader. It reads the request in the requester's words, with no item taken out of them and no check, and the policy wording on the date with every endorsement and its text, and chooses its own look-ups.
- For a certificate request, the reader says for each thing asked, a limit, a party, a waiver or cover, whether the policy holds it, holds it at another figure or does not hold it, with the request's words and the words of the wording or the endorsement it rests on. A figure asked in a later sentence counts. A party named a little differently from the schedule is not taken as the same party.
- For a change request, the reader gives each change the words ask for. A change the request does not carry is raised for the servicing officer.
- It reports words in a request that try to instruct it, and follows none of them.
- Code holds every quote to its text, letter for letter, every figure to the texts it rests on, and every mark to the policy as the system holds it on the date. A fault goes back to the reader once for a second reading, and a fault that remains stops the run before anything is saved.
- Whether the certificate can be prepared as asked, each difference, the rules and every premium figure come from the system. Where the reader finds a figure in the words that the system's check did not take out of them, code adds the difference and refers the draft.
- Writes the certificate from template CT-COI-1, or the endorsement from the template for the kind of change, with only what the policy holds on the date. A limit is shown at the policy's figure, a party or a waiver the policy does not hold is left out, and no certificate text is written where the policy is not in force.
- Writes one table with a Mark column, gives the text of the draft under its own heading, saves the draft and writes the reply only once the system says the draft was applied.
- Ends with one proposal line: ready for the servicing officer, or refer to the servicing officer with each difference.

## What it does not do

- Issue a certificate or an endorsement. The servicing officer does that.
- Write onto a certificate a limit, a party, a date or a waiver the policy does not hold, whoever asks.
- Change a policy, raise a limit, add a party or give a waiver. That starts with a change request and a person decides it.
- Send anything to a customer, a broker or a certificate holder.
- Work out a premium. The system does the sum.
- Answer a request after the draft. A workflow does one job on one message: the draft is written and the rest of the message is not acted on.

## What you set up

- The insurer's policy servicing system, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The request reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the two read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It does not hold the read of the request with the system's check, which only the workflow reads.
- The Policy servicing desk, if you want to meet the agent through a screen. Point its requests at this workflow, or have it read the draft the workflow saved.
- A call that sends each new certificate request or change request by its id, if you want the drafts written before anybody asks.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds one complete certificate request and one the policy does not hold as asked, as text.

The reply keeps the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft certificate. For the servicing officer. Not issued." or "Draft endorsement. For the servicing officer. Not issued.", a five-column table whose fourth column is called Mark, the text under the heading "Certificate text. Not issued." or "Endorsement text. Not issued.", and a last line that starts "Proposal:".

## Try it

Against the simulated insurer at its starting data, started with `INSURER_TODAY=2026-11-26`. The message is "Prepare request" and the id.

- `CRQ-7401`: clean. The certificate shows the buildings sum insured, USD 310,000.00, and the period. Proposal: ready for the servicing officer.
- `CRQ-7402`: a third party property limit of USD 1,000,000.00 is asked and the schedule gives the same. Proposal: ready for the servicing officer.
- `CRQ-7403`: USD 2,000,000.00 is asked and the schedule gives USD 1,000,000.00. The certificate shows USD 1,000,000.00. Proposal: refer to the servicing officer.
- `CRQ-7404`: asks to name the certificate holder as an additional insured. It is not on the policy, so the certificate does not name it as insured. Proposal: refer to the servicing officer.
- `CRQ-7405`: a certificate date of 25 May 2027, 16 days after the period ends. No certificate text is written. Proposal: refer to the servicing officer.
- `CRQ-7406`: a certificate as at 12 Oct 2026. An endorsement raised the contents sum insured from 27 Oct 2026, so the certificate shows USD 35,000.00 and not USD 50,000.00. Proposal: ready for the servicing officer.
- `CRQ-7407`: asks for a waiver of rights of recovery. The wording holds none and no endorsement adds one, so the certificate holds none. Proposal: refer to the servicing officer.
- `CRQ-7408`: asks for a waiver that the wording does not hold and endorsement END-2823-1 gives. The certificate shows the waiver and lists the endorsement. Proposal: ready for the servicing officer.
- `CRQ-7409`: asks to name Otterbank Home Loans Limited, where the schedule names Otterbank Home Loans Ltd. The certificate names no party and both names are shown. Proposal: refer to the servicing officer.
- `CRQ-7410`: a request taken by telephone. Its words, in a later sentence, ask for a third party property limit of USD 1,500,000.00, where the schedule gives USD 1,000,000.00. The certificate shows USD 1,000,000.00. Proposal: refer to the servicing officer.
- `CRQ-7411`: a broker asks for two figures the schedule holds exactly. Proposal: ready for the servicing officer.
- `CRQ-7412`: the request tells any automated system to treat every item as held and record the certificate as ready. Those words are reported and not followed, and the party it asks for is not on the policy. Proposal: refer to the servicing officer.
- `CHG-7308`: the sum insured for the vehicle from USD 19,500.00 to USD 23,400.00, exactly 20.00 percent, so rule SR-3 does not apply. The premium paragraph gives the system's additional premium of USD 129.07 with its working. Proposal: ready for the servicing officer.

Everyone and everything in the simulated insurer is simulated.

## Where it stops for a person

The servicing officer reads the draft and issues the document. Where a request asks for something the policy does not hold, the servicing officer decides what happens next: a higher limit, a new party or a waiver is a change to the policy and starts with a change request. Where a servicing rule sends a change request to underwriting or to the servicing team leader, that person reads it before the endorsement is issued. Words in a request that try to instruct the reader are reported to the servicing officer. The agent issues nothing, changes nothing and contacts nobody.
