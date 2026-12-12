# AI agents for banking: 31 examples with tests

Thirty-one AI agent examples for a bank: customer onboarding and KYC, sanctions alert review, AML investigation, credit analysis and loan documents, payment investigation and repair, reconciliation breaks, complaints, regulatory monitoring and more.

A bank can build them on the Katonic platform, and the applications people use them through.

Every agent ships with its tests. Run them on your own model before you rely on an agent.

Every agent follows one rule: it prepares the work, and a person makes the decision. Approval for a tool that changes something is set by a rule in Control Room, Policies. Each agent's page lists the tools that need one.

## The agents

Each agent has a page on the Katonic website that explains it for a buyer. The link is in the agent's own README, under Website page. All thirty are listed at [katonic.ai/solutions/banking](https://www.katonic.ai/solutions/banking).

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Financial crime** | | | |
| 1 | [Sanctions Alert Review](agents/sanctions-alert-review/README.md) | Reads the alert, the list entry and the notes around them, quotes what bears on the match, and recommends clear or escalate by the bank's rule | Model-led workflow, event-triggered | Sanctions desk |
| 2 | [AML Investigation](agents/aml-investigation/README.md) | Builds the case file for a transaction-monitoring alert and drafts the narrative. The system does the sums and the save checks every amount and quoted note | Autonomous | Investigations desk |
| 3 | [Adverse Media Screening](agents/adverse-media-screening/README.md) | Searches the sources the bank names and summarises what it finds. The save checks every quote and refuses a match that rests on the name alone | Autonomous | Returns its summary to whoever asked |
| 4 | [Fraud Case Summary](agents/fraud-case-summary/README.md) | Reads a fraud case, the notes and the payments, chooses follow-up reads where they conflict, and drafts the case account, each point with its record. Code chooses the recommendation by the bank's rule | Model-led workflow, event-triggered | Fraud desk |
| | **Onboarding and know your customer** | | | |
| 5 | [Customer Onboarding](agents/customer-onboarding/README.md) | Reads an applicant's identity document and proof of address as documents, screens every name the applicant has used, says whether occupation and source of funds fit the product, and prepares the account opening file | Model-led workflow, event-triggered | Onboarding and review desk |
| 6 | [Business Onboarding](agents/business-onboarding/README.md) | A registry reader, an ownership chain drafter and a screening specialist read a company's documents, follow the ownership to the persons behind it and weigh each screening hit. The onboarding system adds the shares | Model-led workflow, event-triggered | Onboarding and review desk |
| 7 | [Periodic Review](agents/periodic-review/README.md) | Reads a customer's fresh documents against the profile the bank holds, chooses whom to screen, weighs each hit and the account activity, and drafts the refreshed profile. Code applies the rating rule | Model-led workflow, scheduled | Onboarding and review desk |
| | **Lending** | | | |
| 8 | [Loan Application Intake](agents/loan-application-intake/README.md) | Reads each document of an application pack in its own words, scan notes too. Code decides what is missing and what differs, with the words each finding rests on | Model-led workflow, event-triggered | Lending desk |
| 9 | [Credit Analysis](agents/credit-analysis/README.md) | Reads the application's documents, the notes to the accounts too, and writes the points of the credit memo, each with its source. The lending system works out every ratio | Model-led workflow, API | Lending desk |
| 10 | [Loan Document Verification](agents/loan-document-verification/README.md) | Reads every document of an approved loan against the approved terms and writes each difference with its clause and its words. The lending system does the sums | Model-led workflow, API | Lending desk |
| 11 | [Collections Call Review](agents/collections-call-review/README.md) | Reads a collections call against the conduct rules, the arrears, earlier calls and earlier promises, and writes each finding with its turns and records | Model-led workflow, scheduled | Sent to the supervisor |
| | **Customer service** | | | |
| 12 | [Banking Support](agents/banking-support/README.md) | Drafts the reply to a customer's question from the bank's documents and the customer's own records. Fee sums come from the bank and every cited passage is checked | Conversational, acting | Chat |
| 13 | [Card Servicing](agents/card-servicing/README.md) | For a member of staff on a call: card status, recent transactions and open disputes, and the block, replacement or dispute request prepared | Conversational, acting | Card servicing screen |
| 14 | [Complaint Handling](agents/complaint-handling/README.md) | Reads a complaint as it was received, checks each matter against the customer's records, and drafts the response sentence by sentence, each with its source. A third agent checks every sentence | Model-led workflow, event-triggered | Complaints desk |
| | **Payments operations** | | | |
| 15 | [Payment Investigation](agents/payment-investigation/README.md) | Reads the query in the sender's own words, traces the payment and its messages, says which bank rule applies, and drafts the reply, each sentence with its source | Model-led workflow, event-triggered | Payments desk |
| 16 | [Payment Exception Repair](agents/payment-exception-repair/README.md) | Reads a held payment, the customer's instruction and the rule that stopped it, chooses how to find the corrected value, and proposes the repair with the record the value came from | Model-led workflow, event-triggered | Payments desk |
| 17 | [Reconciliation Break](agents/reconciliation-break/README.md) | Gathers both sides of an unmatched item, tests the candidates against the matching rules, and reads the narratives the rules do not read. Proposes the match, the adjusting entry or a referral with the evidence | Model-led workflow, scheduled | Reconciliation desk |
| | **Compliance and audit** | | | |
| 18 | [Regulatory Monitoring](agents/regulatory-monitoring/README.md) | Reads the regulators' publication feeds on a clock, reads each new publication in full against the bank's policy library, and gives a verdict on each with both texts quoted | Model-led workflow, scheduled | Regulatory change desk |
| 19 | [Policy and Procedures Assistant](agents/policy-and-procedures-assistant/README.md) | Answers staff questions from the bank's own policies and procedures, citing the document | Conversational, answering | Chat |
| 20 | [Audit Evidence](agents/audit-evidence/README.md) | Reads a control test's plan in the auditor's words, chooses which records to pull, reads each one and says what it shows. Code keeps found and missing | Model-led workflow, scheduled | Sent to the auditor |
| 27 | [Third-Party Risk Assessment](agents/third-party-risk-assessment/README.md) | Reads each supplier document against the requirements of its tier, with the words each mark rests on. Code holds every quote and date and proposes by the bank's rule | Model-led workflow, event-triggered | Third-party risk desk |
| | **Finance and relationship management** | | | |
| 21 | [Management Reporting](agents/management-reporting/README.md) | Answers questions on the finance warehouse in plain language, shows the query it ran, and drafts the commentary | Conversational, answering | Chat |
| 22 | [Client Meeting Brief](agents/client-meeting-brief/README.md) | Reads the meeting, the client's records and the press, chooses which articles to read and whether to search under another name, and writes the news and the care points, each with its sentence. The system gives the figures | Model-led workflow, scheduled | Sent to the relationship manager |
| | **Technology** | | | |
| 23 | [Incident Response](agents/incident-response/README.md) | Gathers the dashboards, metrics and recent changes for an incident and drafts the first assessment. The save checks every id, figure and quote | Multi-agent, manager | Posted on the incident ticket |
| 24 | [Legacy System Explainer](agents/legacy-system-explainer/README.md) | Explains the tables, keys and stored procedures of an old system and drafts the documentation nobody wrote. Every quoted line is checked against the source | Conversational, answering | Chat |
| 28 | [Post-Incident Review](agents/post-incident-review/README.md) | Investigates a closed incident across the connected systems and drafts the root cause and the review. Durations come from the system and the save checks times and quotes | Autonomous | Deployed app |
| 29 | [Mainframe Modernisation](agents/mainframe-modernisation/README.md) | A rule reader, a test writer and a converter turn one legacy program into Python, and the legacy system runs the code against the tests and the recorded job runs | Model-led workflow, pipeline | Deployed app |
| | **Pensions and funds** | | | |
| 25 | [Member Fund Assistant](agents/member-fund-assistant/README.md) | Answers a member's questions about funds and their own holdings, with every figure taken from the fund fact sheets | Conversational, answering | Chat |
| 26 | [Contribution and Transfer Processing](agents/contribution-and-transfer-processing/README.md) | Code applies the batch rules. A reader reads a transfer form or a batch's covering note, chooses the member look-ups and says what needs a person | Model-led workflow, event-triggered | Batch report, failed forms to a person |
| | **Capital markets** | | | |
| 30 | [Equity Research Report](agents/equity-research-report/README.md) | Reads filings and market data and drafts an equity research report for an analyst. Ratios come from the research system and the save checks every figure and quote | Autonomous | Research desk |
| 31 | [Central Bank Decision Brief](agents/central-bank-decision-brief/README.md) | Reads a rate decision's statement beside the one before it and the press conference, against the treasury's rate view on file. The research system compares the statements and works out every figure, and code checks every quote | Model-led workflow, event-triggered | Sent to the treasury analyst |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## The desks

A desk is the shared case desk with a different queue. Each one shows the cases, the agent's findings and draft, approve or send back, and a register of who decided what.

| Desk | Agents behind it |
|---|---|
| Regulatory change desk | Regulatory Monitoring |
| [Sanctions desk](desks/sanctions/README.md) | Sanctions Alert Review |
| [Investigations desk](desks/investigations/README.md) | AML Investigation, Adverse Media Screening |
| [Fraud desk](desks/fraud/README.md) | Fraud Case Summary |
| [Onboarding and review desk](desks/onboarding-and-review/README.md) | Customer Onboarding, Business Onboarding, Periodic Review |
| [Lending desk](desks/lending/README.md) | Loan Application Intake, Credit Analysis, Loan Document Verification |
| [Complaints desk](desks/complaints/README.md) | Complaint Handling |
| [Payments desk](desks/payments/README.md) | Payment Investigation, Payment Exception Repair |
| [Reconciliation desk](desks/reconciliation/README.md) | Reconciliation Break |
| [Card servicing screen](desks/card-servicing/README.md) | Card Servicing |
| [Third-party risk desk](desks/third-party-risk/README.md) | Third-Party Risk Assessment |
| [Research desk](desks/research/README.md) | Equity Research Report |

## How an agent reaches a bank's systems

1. **An imported API.** The bank gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the bank's own cluster.
3. **A knowledge source.** Policies, procedures and product documents, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, run the simulated bank in [`demo-bank/`](../demo-bank/README.md). It offers the first two routes, and [its scenario list](../demo-bank/SCENARIOS.md) gives the right answer for every case. [The install guide](../demo-bank/docs/install-on-katonic.md) shows each step on the platform, with screens.
