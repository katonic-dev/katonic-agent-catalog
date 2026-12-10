# AI agents for insurance: 31 examples with tests

Thirty-one AI agent examples for an insurer: first notice of loss (FNOL) intake, claims processing, coverage checks, settlement calculation, underwriting support and referral memos, fraud detection, bordereaux checks, policy servicing and more.

An insurer can build them on the Katonic platform, and the desks people use them through. They are written against one simulated company, Thornmere Mutual Insurance: motor, home, commercial property and group medical cover in the simulated country Meridia.

Every agent ships with its tests. Run them on your own model before you rely on an agent.

To carry on the build, read [Building the insurance agents on a cluster](BUILD-ON-A-CLUSTER.md): what is left, and how one agent is built, tested and recorded.

Every agent follows one rule: it prepares the work, and a person makes the decision. No agent accepts cover, declines a claim, pays, sends a letter or contacts a customer. Approval for a tool that changes something is set by a rule in Control Room, Policies. Each agent's page lists the tools that need one.

## Three things to know before you read the tables

- **"Workflow" says how the agent is meant to be started.** An agent marked "Workflow, event-triggered" or "Workflow, scheduled" also works as a chat agent, and its tests send the message a person or a system would send. Each of the 21 workflow agents has a `workflow.yaml` that wraps the chat agent for Work Room, Automations: the trigger (an event, a clock or a call, and always by hand), the form and the one message the agent's tests send. Each also has a `workflow/` folder: the same job as fixed steps for the workflow builder, where tools read, a model gives only the judgement, code holds that judgement to what was read, and the insurer's system does every sum. Two of them need no model at all. Nineteen are model-led, and their `workflow.yaml` is the graph itself, not a wrapper: First Notice of Loss Intake, Claims Processing, Claim Pack Completeness, Claim Summary, Coverage Check, Settlement Calculation, Fraud Detection, Claims Leakage Review, Underwriting Support, Underwriting Referral Memo, Renewal Review, Certificate and Endorsement Preparation, Pre-authorisation Preparation, Medical Claims Adjudication Support, Compliance Audit, Regulatory Monitoring, Complaint Handling, Bordereaux Check and Treaty Recovery. There a model agent reads the documents with its own tools and reads them a second time when code refuses its answer. Each is checked locally against the simulated insurer, with a test playing the model's part. [Settlement Calculation](agents/settlement-calculation/workflow/README.md) is the one to read first.
- **Wordings and documents are records here.** A real insurer keeps policy wordings, tables of benefits and claim documents as files, many of them scanned. The simulated insurer serves them as clean text with numbered clauses, so that an agent can be tried before any document store is connected. Where an agent has also been tried with the wording as a document in a knowledge source, its State says so, with the result as it was.
- **The system does the sums.** Days between dates, whether a policy was in force, limits, deductibles and totals come from the insurer's systems. The agent's work is the reading: which clause bears on the facts, which invoice line the wording does not cover, what is missing, where two records disagree.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| | **Claims intake** | | | |
| 1 | [First Notice of Loss Intake](agents/first-notice-of-loss-intake/README.md) | Reads a new loss report in the reporter's words, finds the policy when the number given is wrong, and prepares the claim file with the report's words quoted. The claims system gives the dates and the cover. Registering waits for a claims handler | Model-led workflow, event-triggered | Claims intake desk |
| 2 | [Claims Processing](agents/claims-processing/README.md) | Reads a new claim's notes and documents and writes what each handling rule turns on, with the words quoted. Code applies the rules in order and chooses the track, or refers the claim where the file does not settle a rule | Model-led workflow, event-triggered | Claims intake desk |
| 3 | [Claim Pack Completeness](agents/claim-pack-completeness/README.md) | Opens a claim's documents against the checklist for its type and writes each gap with the document's words: missing, unreadable, or on file but not showing what it must. Code checks every quote and chooses the proposal | Model-led workflow, event-triggered | Claims intake desk |
| 4 | [Claim Summary](agents/claim-summary/README.md) | Chooses its reads and writes the summary an adjuster reads first, each point with its record and the words quoted. Where two records disagree it shows both and chooses neither. Code writes the open points and the proposal | Model-led workflow, API | Claims intake desk |
| | **Claims assessment** | | | |
| 5 | [Coverage Check](agents/coverage-check/README.md) | Chooses its reads, sets the loss against the wording and the endorsements clause by clause, and says where the wording is silent. Code checks every clause and every quote from a document, and takes the position | Model-led workflow, API | Claims assessment desk |
| 6 | [Settlement Calculation](agents/settlement-calculation/README.md) | Reads each invoice line against the wording and the endorsements, holds back a line that repeats or does not fit the loss, and a second agent checks every line. The claims system does the sums | Model-led workflow, API | Claims assessment desk |
| 7 | [Claims Correspondence](agents/claims-correspondence/README.md) | Drafts the letter to the claimant from the claim file and the insurer's templates | Conversational, acting | Claims assessment desk |
| 8 | [Claims Leakage Review](agents/claims-leakage-review/README.md) | Reads the notes, statements and invoices of a closed claim: who the file names at fault, whether an item is listed, what a payment was for. The investigations system tests the standards and works out what should have been paid | Model-led workflow, scheduled | Sent to the claims quality team |
| | **Fraud** | | | |
| 9 | [Fraud Detection](agents/fraud-detection/README.md) | The insurer's own indicators decide the proposal. A reader opens the claim's documents and the parties' earlier claims and writes what the file shows beside each indicator, quoted, and never calls a claim false | Model-led workflow, event-triggered | Investigations desk |
| 10 | [Investigation Case File](agents/investigation-case-file/README.md) | Builds the case file for a flagged claim: earlier claims by the same parties, links between them, public reporting | Autonomous | Investigations desk |
| | **Underwriting** | | | |
| 11 | [Underwriting Support](agents/underwriting-support/README.md) | Reads a broker's submission as it arrived and marks each guideline within, outside or missing, with the words it rests on. Code checks every quote and figure | Model-led workflow, event-triggered | Underwriting desk |
| 12 | [Risk Appetite Check](agents/risk-appetite-check/README.md) | Says in a sentence whether a risk is within appetite and which rule says so | Conversational, answering | Chat |
| 13 | [Underwriting Referral Memo](agents/underwriting-referral-memo/README.md) | Runs its own precedent searches, reads each decision note and writes how each precedent compares with the referral, with both quoted. The authority check is the underwriting system's | Model-led workflow, API | Underwriting desk |
| 14 | [Renewal Review](agents/renewal-review/README.md) | Reads the broker's letters and the claim notes of a renewal and says which renewal rule each change bears on, with the words quoted. The underwriting system does the sums and code applies the rules | Model-led workflow, scheduled | Underwriting desk |
| | **Policy servicing and distribution** | | | |
| 15 | [Policy Servicing](agents/policy-servicing/README.md) | Reads a change request in the requester's words, chooses its reads of the policy, its claims and the broker, and has the servicing system measure each change it found. The save checks every quote, date and figure and refuses a draft that does not match | Conversational, acting | Policy servicing desk |
| 16 | [Certificate and Endorsement Preparation](agents/certificate-and-endorsement-preparation/README.md) | Reads a request in the requester's words and the wording with its endorsements, and says whether the policy holds each thing asked, quoting both. The policy as it stands on a date is the servicing system's | Model-led workflow, event-triggered | Policy servicing desk |
| 17 | [Broker Query](agents/broker-query/README.md) | Answers a broker's question on a policy or a claim, with the source | Conversational, acting | Chat |
| 18 | [Member Policy Q&A](agents/member-policy-qa/README.md) | Answers a member's question on their own cover: covered, covered with conditions, not covered, needs a person | Conversational, answering | Chat |
| | **Health claims** | | | |
| 19 | [Pre-authorisation Preparation](agents/pre-authorisation-preparation/README.md) | Reads the clinical documents of a request against each criterion of the medical policy: met, not met, not stated or documents disagree, with the words quoted. Code chooses the proposal | Model-led workflow, event-triggered | Health claims desk |
| 20 | [Medical Claims Adjudication Support](agents/medical-claims-adjudication-support/README.md) | Reads the notes and the referral for every hold on a medical claim, and earlier claims where it needs them, and writes the reasons for a suggestion on each hold. The health system gives every figure | Model-led workflow, event-triggered | Health claims desk |
| 21 | [Provider Invoice Check](agents/provider-invoice-check/README.md) | Checks a provider's invoice line by line against the tariff and the contract | Workflow, API | Health claims desk |
| | **Compliance and conduct** | | | |
| 22 | [Compliance Audit](agents/compliance-audit/README.md) | Reads the letters, needs statements and confirmations of each sampled file and writes each finding with the rule's words and the document's. The conduct system counts the days and code applies the rules | Model-led workflow, scheduled | Sent to compliance |
| 23 | [Regulatory Monitoring](agents/regulatory-monitoring/README.md) | Reads a regulator's publication and the earlier ones it names, searches the obligations register, and writes what changes for which obligation and owner, with both texts quoted. The conduct system gives the dates | Model-led workflow, scheduled | Regulatory change desk |
| 24 | [Complaint Handling](agents/complaint-handling/README.md) | A reader, a drafter and a checker test what the customer says against the claim, the letters sent and earlier complaints, and draft the response. The conduct system sets the deadlines | Model-led workflow, event-triggered | Complaints desk |
| 25 | [Litigation Support](agents/litigation-support/README.md) | Sorts the documents of a disputed claim and flags what may be privileged | Autonomous | Sent to the lawyers |
| | **Product and pricing** | | | |
| 26 | [Product Change Analyst](agents/product-change-analyst/README.md) | Reads a proposed product change and the clauses of the items the system's trace touches, and writes each conflict and open question tied to an item and a clause, with both texts quoted. The save checks the reading | Conversational, answering | Chat |
| 27 | [Pricing Analyst](agents/pricing-analyst/README.md) | Works out the premium that holds a target loss ratio and shows the calculation | Conversational, answering | Chat |
| 28 | [Risk Profiling](agents/risk-profiling/README.md) | Answers questions on portfolio exposure from the warehouse and shows the query it ran | Conversational, answering | Chat |
| | **Reinsurance and finance** | | | |
| 29 | [Bordereaux Check](agents/bordereaux-check/README.md) | Reads a bordereau, the binder's terms and earlier bordereaux, and writes each finding with the row's words and the term's. The reinsurance system measures every figure and limit | Model-led workflow, event-triggered | Reinsurance desk |
| 30 | [Treaty Recovery](agents/treaty-recovery/README.md) | Reads paid claims as filed and says which are one event under the treaty's event term, with the claim's and the term's words quoted. The reinsurance system works out every recovery | Model-led workflow, scheduled | Reinsurance desk |
| | **Partners** | | | |
| 31 | [Partner Quality](agents/partner-quality/README.md) | Checks administrators, repair networks and suppliers against service levels and credentials | Workflow, scheduled | Sent to the supplier manager |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## The desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a different queue. Each one shows the cases, the agent's findings and draft, approve or send back, and a register of who decided what.

| Desk | Agents behind it | Who decides |
|---|---|---|
| [Claims intake desk](desks/claims-intake/README.md) | First Notice of Loss Intake, Claims Processing, Claim Pack Completeness, Claim Summary | Claims handler |
| [Claims assessment desk](desks/claims-assessment/README.md) | Coverage Check, Settlement Calculation, Claims Correspondence | Adjuster |
| [Investigations desk](desks/investigations/README.md) | Fraud Detection, Investigation Case File | Investigator |
| [Underwriting desk](desks/underwriting/README.md) | Underwriting Support, Underwriting Referral Memo, Renewal Review | Underwriter |
| [Policy servicing desk](desks/policy-servicing/README.md) | Policy Servicing, Certificate and Endorsement Preparation | Servicing officer |
| [Health claims desk](desks/health-claims/README.md) | Pre-authorisation Preparation, Medical Claims Adjudication Support, Provider Invoice Check | Clinician or assessor |
| [Complaints desk](desks/complaints/README.md) | Complaint Handling | Complaints officer |
| [Reinsurance desk](desks/reinsurance/README.md) | Bordereaux Check, Treaty Recovery | Reinsurance accountant |

## A short way in

Three agents show the pack in a quarter of an hour, against the simulated insurer:

1. **Coverage Check** on claim `CLM-4004`: a car driven off from a petrol station with the key in the ignition. The wording says nothing about a key left in a vehicle. The agent says so and sends the point to the adjuster.
2. **Settlement Calculation** on claim `CLM-4001`: four repair lines. One is not covered, one is over a limit, the deductible comes off, and the working is shown.
3. **Claim Pack Completeness** on claim `CLM-4005`: a police report is missing, and the repair estimate names a different car.

## How an agent reaches an insurer's systems

1. **An imported API.** The insurer gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the insurer's own cluster.
3. **A knowledge source.** Wordings, tables of benefits, guidelines and procedures, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, run the simulated insurer in [`demo-insurer/`](../demo-insurer/README.md). It offers the first two routes, and [its scenario list](../demo-insurer/SCENARIOS.md) gives the right answer for every case.

## Where the designs come from

The agents and desks are our own. Three public claims applications were read in code for ideas, and no code or sample data was taken from them: Microsoft's content processing accelerator (MIT), and two claims samples from AWS (MIT-0). From them come three ideas used here: a finding is a missing document, two records that disagree, or a point worth a look; the working table comes first and the conclusion is written from it; and every case set includes one where a rule must not fire.
