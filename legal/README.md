# Legal department pack

A department starter pack: twelve agents an in-house legal team can build on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against the same invented company as the finance, HR and procurement packs, Tarnwell Group: three legal entities in the invented country Meridia, about 1,200 staff, and a small in-house legal team in the executive office that serves all three.

**Status: the design is written ([spec](spec/00-company-and-rules.md), and the [open-source review](OPEN-SOURCE-REVIEW.md)); the legal system of the invented company, its documents, all twelve agent folders and the three desks ([legal contracts](desks/contracts/), [matters](desks/matters/), [front door](desks/front-door/)) are written. The desks are tested against the engine's stand-in agent; no person has looked at them yet. No agent is built on a cluster yet.**

- To read the design, start at [the shared company file](../finance/spec/00-company-and-rules.md), then [legal's own frame](spec/00-company-and-rules.md). The files `01` to `03` give one group each, and `04` gives the desks.
- To do the build, read [BUILD-PLAN.md](BUILD-PLAN.md).

Every agent follows one rule: it prepares the work, and a named lawyer decides. No agent gives legal advice to the business as final, accepts a term or agrees a redline with a counterparty, signs or sends a contract, releases a document, answers a person's request for their data, renews a right, or approves or pays a law firm's invoice.

## Four things to know before you read the tables

- **A department pack.** Twelve agents, one proven example of each kind of work an in-house legal team does, for a customer in any industry.
- **A workflow agent is built once, as a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations, a clock or an arriving record starts it, and a desk shows its result.
- **The system does the sums.** Playbook positions by figure, liability caps in percent, signing limits, due dates and days, working-day targets, rate overcharges, hours over the daily limit, fees against a cap, budget shares and renewal dates come from the company's systems as figures. The agent's work is the reading.
- **A control point stands on its own row.** A counterparty on the other side of an open matter, a change the counterparty did not mark, a signatory who also approved the version, a privileged memo sent to the other side, an entry billed twice, a record under a legal hold, a domain name held by a person: each is given as the record that holds it, in a row of its own, and no one is accused.

## Beside the procurement pack

Procurement already holds Contract Clause Check (a draft supplier contract against the standard clause library) and Contract Renewal Watch (notice dates of supplier contracts). This pack does not repeat them: its contract agents work on NDAs, the counterparty's markup of the company's customer terms, the packet that goes for signature, and the company's obligations under a signed contract. Obligation Register reads the same supplier contracts and leaves their renewal and notice dates to the renewal watch. The website's Contract Review agent is not one of the twelve for the same reason.

## The agents

The names are those of the Legal page of the Katonic website, without the word "Agent".

| # | Agent | What it does | Type and form | How people meet it | State |
|---|---|---|---|---|---|
| | **Contracts** ([spec](spec/01-contracts.md)) | | | | |
| 1 | [NDA Review](agents/nda-review/) | Sets out an NDA received against the playbook's positions, names a counterparty in an open matter, and drafts the reply's standard wording | Workflow, event-triggered | Legal contracts desk | Written. Not yet built on a cluster |
| 2 | [Contract Markup](agents/contract-markup/) | Lists a counterparty's changes to the company's terms, each against its playbook position, an unmarked change as a control point, and the reply's standard wording | Workflow, event-triggered | Legal contracts desk | Written. Not yet built on a cluster |
| 3 | [Signature Packet Check](agents/signature-packet-check/) | Compares the final version with the approved one and the signatory with the signing authority | Workflow, event-triggered | Legal contracts desk | Written. Not yet built on a cluster |
| 4 | [Obligation Register](agents/obligation-register/) | What the company must do under each signed contract, with the due dates the system works out | Workflow, scheduled | Legal contracts desk | Written. Not yet built on a cluster |
| | **Matters** ([spec](spec/02-matters.md)) | | | | |
| 5 | [Dispute File Summary](agents/dispute-file-summary/) | Sets out a dispute's claim, issues, deadlines, next hearing and open points from its file | Workflow, event-triggered | Matters desk | Written. Not yet built on a cluster |
| 6 | [Privilege Review Check](agents/privilege-review-check/) | Flags the documents of a review batch a lawyer should review for privilege, with reasons; decides nothing | Workflow, event-triggered | Matters desk | Written. Not yet built on a cluster |
| 7 | [Outside Counsel Invoice Review](agents/outside-counsel-invoice-review/) | Checks a law firm's invoice against the engagement's rates, cap and billing guidelines; the responsible lawyer approves before it is recorded | Workflow, event-triggered, with an approval | Matters desk | Written. Not yet built on a cluster |
| 8 | [Matter Budget Report](agents/matter-budget-report/) | For a matter and a month, the spend by phase against its budget | Workflow, scheduled | Matters desk | Written. Not yet built on a cluster |
| | **The front door** ([spec](spec/03-front-door.md)) | | | | |
| 9 | [Legal Request Triage](agents/legal-request-triage/) | Classifies a request to legal, lists what is missing, proposes an owner and the response target | Workflow, event-triggered | Legal front door desk | Written. Not yet built on a cluster |
| 10 | [Data Subject Request Preparation](agents/data-subject-request-preparation/) | Sets out a request for personal data: identity, due date, records in scope, possible withholdings, legal holds | Workflow, event-triggered | Legal front door desk | Written. Not yet built on a cluster |
| 11 | [IP Renewal Check](agents/ip-renewal-check/) | Trade marks, patents, designs and domain names with renewals due, in grace or held by a person | Workflow, scheduled | Legal front door desk | Written. Not yet built on a cluster |
| 12 | [Legal Policy Q&A](agents/legal-policy-qa/) | Answers a question from the numbered sections of the legal policy, with the section cited | Conversational, answering | Chat | Written. Not yet built on a cluster |

## Invented data

Tarnwell Group does not exist. Every entity, employee, lawyer, law firm, counterparty, court, tribunal, matter, contract and record of it in this repository is invented. No law, court, regulator, standard body or product in this pack is real.
