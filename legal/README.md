# AI agents for legal: 18 examples with tests

Eighteen AI agent examples for a legal department: NDA review, contract markup, obligation registers, contract expiry and notice, data subject requests (DSAR), outside counsel invoices, litigation holds, privilege review and more.

A department starter pack: an in-house legal team can build them on the Katonic platform, whatever the company's industry, and the three desks people use them through. They are specified against the same simulated company as the finance, HR and procurement packs, Tarnwell Group: three legal entities in the simulated country Meridia, about 1,200 staff, and a small in-house legal team in the executive office that serves all three.

The simulated company's systems run with their tests in [demo-company](../demo-company/README.md). [OPEN-SOURCE-REVIEW.md](OPEN-SOURCE-REVIEW.md) says what was read before the design was written.

Every agent follows one rule: it prepares the work, and a named lawyer decides. No agent gives legal advice to the business as final, accepts a term or agrees a redline with a counterparty, signs or sends a contract, releases a document, answers a person's request for their data, renews a right, or approves or pays a law firm's invoice.

## Four things to know before you read the tables

- **A department pack.** Eighteen agents, one proven example of each kind of work an in-house legal team does, for a customer in any industry.
- **A workflow agent is a workflow of fixed steps.** Tools read the case, one model step gives only the judgement, and code checks that answer against what was read, saves the draft and writes the reply. Staff start it from Work Room, Automations with a form, and a clock or an event can start it. Its `workflow/` folder holds the steps and the code.
- **The system does the sums.** Playbook positions by figure, liability caps in percent, signing limits, due dates and days, working-day targets, rate overcharges, hours over the daily limit, fees against a cap, budget shares and renewal dates come from the company's systems as figures. The agent's work is the reading.
- **A control point stands on its own row.** A counterparty on the other side of an open matter, a change the counterparty did not mark, a signatory who also approved the version, a privileged memo sent to the other side, an entry billed twice, a record under a legal hold, a domain name held by a person: each is given as the record that holds it, in a row of its own, and no one is accused.

## Beside the procurement pack

Procurement already holds Contract Clause Check (a draft supplier contract against the standard clause library) and Contract Renewal Watch (notice dates of supplier contracts). This pack does not repeat them: its contract agents work on NDAs, the counterparty's markup of the company's customer terms, the packet that goes for signature, and the company's obligations under a signed contract. Obligation Register reads the same supplier contracts and leaves their renewal and notice dates to the renewal watch. The website's Contract Review agent is not one of the twelve for the same reason.

## The agents

The names of agents 1 to 12 are those of the Legal page of the Katonic website, without the word "Agent". Agents 13 to 18 add the governance work of the same team: notices, holds, board decisions, rule changes, powers of attorney and vendors' data terms; each is on records of its own in the simulated company.

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Contracts** | | | |
| 1 | [NDA Review](agents/nda-review/) | Sets out an NDA received against the playbook's positions, names a counterparty in an open matter, and drafts the reply's standard wording | Workflow, event-triggered | Legal contracts desk |
| 2 | [Contract Markup](agents/contract-markup/) | Lists a counterparty's changes to the company's terms, each against its playbook position, an unmarked change as a control point, and the reply's standard wording | Workflow, event-triggered | Legal contracts desk |
| 3 | [Signature Packet Check](agents/signature-packet-check/) | Compares the final version with the approved one and the signatory with the signing authority | Workflow, event-triggered | Legal contracts desk |
| 4 | [Obligation Register](agents/obligation-register/) | What the company must do under each signed contract, with the due dates the system works out | Workflow, scheduled | Legal contracts desk |
| | **Matters** | | | |
| 5 | [Dispute File Summary](agents/dispute-file-summary/) | Sets out a dispute's claim, issues, deadlines, next hearing and open points from its file | Workflow, event-triggered | Matters desk |
| 6 | [Privilege Review Check](agents/privilege-review-check/) | Flags the documents of a review batch a lawyer should review for privilege, with reasons; decides nothing | Workflow, event-triggered | Matters desk |
| 7 | [Outside Counsel Invoice Review](agents/outside-counsel-invoice-review/) | Checks a law firm's invoice against the engagement's rates, cap and billing guidelines; the responsible lawyer approves before it is recorded | Workflow, event-triggered, with an approval | Matters desk |
| 8 | [Matter Budget Report](agents/matter-budget-report/) | For a matter and a month, the spend by phase against its budget | Workflow, scheduled | Matters desk |
| | **The front door** | | | |
| 9 | [Legal Request Triage](agents/legal-request-triage/) | Classifies a request to legal, lists what is missing, proposes an owner and the response target | Workflow, event-triggered | Legal front door desk |
| 10 | [Data Subject Request Preparation](agents/data-subject-request-preparation/) | Sets out a request for personal data: identity, due date, records in scope, possible withholdings, legal holds | Workflow, event-triggered | Legal front door desk |
| 11 | [IP Renewal Check](agents/ip-renewal-check/) | Trade marks, patents, designs and domain names with renewals due, in grace or held by a person | Workflow, scheduled | Legal front door desk |
| 12 | [Legal Policy Q&A](agents/legal-policy-qa/) | Answers a question from the numbered sections of the legal policy, with the section cited | Conversational, answering | Chat |
| | **Governance** | | | |
| 13 | [Contract Expiry and Notice Watch](agents/contract-expiry-and-notice-watch/) | Lists the term contracts whose notice is due, whose last day to give notice has passed, or that expire, with the last day the system works out | Workflow, scheduled | Legal contracts desk |
| 14 | [Litigation Hold Check](agents/litigation-hold-check/) | Checks that every custodian on a matter's custodian list was sent the hold notice and has acknowledged it | Workflow, started by hand | Matters desk |
| 15 | [Board Resolution Preparation](agents/board-resolution-preparation/) | Places a decision requested against the delegation of authority, drafts the resolution on the company's form where the board must decide, and names the directors who sign and any director with a declared interest | Workflow, started by hand | Legal front door desk |
| 16 | [Regulatory Change Impact Note](agents/regulatory-change-impact-note/) | Maps a rule change, section by section, to the company's policies it touches, names any section no policy covers, and gives when it comes into force | Workflow, started by hand | Legal front door desk |
| 17 | [Power of Attorney Check](agents/power-of-attorney-check/) | Checks a power of attorney presented for an act against the register of powers: whether it is on the register, in force on the date of the act and covers the act | Workflow, started by hand | Legal contracts desk |
| 18 | [Vendor Data Processing Agreement Check](agents/vendor-data-processing-agreement-check/) | Checks a vendor's data processing terms against the company's required data clauses, clause by clause: as required, altered or missing | Workflow, started by hand | Legal contracts desk |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## Simulated data

Tarnwell Group does not exist. Every entity, employee, lawyer, law firm, counterparty, court, tribunal, matter, contract and record of it in this repository is simulated. No law, court, regulator, standard body or product in this pack is real.
