# The systems a real insurer runs, and how this simulator compares

Thornmere Mutual Insurance is simulated. This page is research: it describes the software a real insurance company runs, what the publicly documented APIs of those products look like, and where the simulated insurer in this folder differs from them. It is here so that changes to the simulator can be checked against how real systems behave.

Three things to know before reading:

- **Vendor and product names appear on this page only, as references.** The simulator's code, operations and data name no vendor and no product, and nothing in this repository is a tested integration with one.
- **Nothing was copied.** Field names, paths and status values are quoted as facts about public documentation. No specification, schema or documentation text was copied into the simulator. The simulator models the shape of these systems in its own words.
- **Every claim carries its source and how it was read.** A source is marked as opened (the page was fetched and read), as a search result only (a search returned the address and a summary, and the page itself was not read), or as general knowledge (no source, so treat it as a suggestion and not a fact). Where a vendor's API documentation sits behind a login, the page says so and guesses nothing.

Researched on 16 December 2026 from public sources only: vendor documentation sites, developer portals, public OpenAPI files, published guides, regulators and standards bodies.

## How this page is laid out

Part 1 is the research, in four slices. Each slice has one section for each system, with a table of products, what their public APIs look like, the shapes worth modelling, the sources and a note on confidence. Part 2 compares the research with the simulator and ranks the gaps. Part 3 says which gaps the simulator now covers.

| System of a real insurer | Where it is covered |
|---|---|
| Policy administration | Slice A, section 1. Life and annuity: slice B, section 1 |
| Billing and collections | Slice A, section 2 |
| Claims management | Slice A, section 3. Health claims: slice B, section 2 |
| Underwriting workbench and rating engine | Slice A, section 4. Life underwriting: slice B, section 1 |
| Product configuration | Slice A, section 5 |
| CRM and agent or broker portal | Slice C, section 1 |
| Distribution and commissions | Slice C, section 2 |
| Document generation, correspondence and customer communications | Slice C, section 3 |
| Fraud detection and special investigations | Slice C, section 4 |
| Third-party data services (vehicle, property, credit, medical, weather, sanctions and identity) | Slice C, section 5 |
| Reinsurance administration | Slice D, section 1 |
| Actuarial, pricing and reserving | Slice D, section 2 |
| Finance and general ledger | Slice D, section 3 |
| Regulatory and conduct reporting | Slice D, section 4 |
| Data warehouse, analytics and integration | Slice D, section 5 |
| Health insurance administration and health data standards | Slice B, sections 2 and 3 |
| Industry standards (ACORD) and open insurance API initiatives | Slice B, sections 4 and 5 |
| API conventions across vendors (paging, errors, sign-in, events, versions) | End of slice A, and slice D, section 6 |

## The short version

- **Few vendors publish their API.** Of the core property and casualty suites, two publish deep, open API documentation (Guidewire and Socotra) and one publishes an open guide to a generic record API (Origami Risk). The others researched (Duck Creek, Majesco, Sapiens, EIS, Insurity, BriteCore, Snapsheet and the stand-alone pricing and underwriting workbench products) keep theirs behind a login, a partner agreement or a sales call. The same holds for life administration (Oracle OIPA and Zinnia are readable, the rest are not), for health administration (Oracle Health Insurance is readable, the rest are not), for reinsurance administration (none is public) and for fraud detection (none is public).
- **The open standards carry the most detail.** HL7 FHIR with the Da Vinci guides, the public X12 code lists, the Open Insurance Brasil OpenAPI files, and the public data services (vehicle, weather, sanctions, identity, payments, messaging and e-signature) are documented field by field.
- **The open sources agree on the shapes.** A policy is separate from the transactions on it (new business, change, renewal, cancellation, reinstatement), and each transaction has its own status. Billing is its own system with accounts, invoices, payments, refunds and a timed delinquency process that ends in a cancellation for non-payment. A claim's money moves only through reserves, payments and recoveries, each on a reserve line, and a payment has its own life after it is approved. Lists are paged, references are ids, and state changes are named actions that are refused when the state does not allow them.

# Part 1: the research

## A. Property and casualty core systems

Scope: policy administration, billing and collections, claims, underwriting workbench and rating, product configuration. Research date: 16 Dec 2026. Public sources only.

**How to read the source tags.** Every claim carries a tag such as `[G2]` or `[S4]`. The source list at the end gives the exact URL and whether the page was **opened** (fetched and read) or is a **search result only** (the search engine returned the URL and a summary, but the page was not read). Anything marked *general knowledge, unverified* comes from no source at all and should be treated as a design suggestion, not a fact.

**Overall finding.** Only two vendors publish deep, open API documentation for core P&C systems: Guidewire (docs.guidewire.com) and Socotra (docs.socotra.com). Origami Risk publishes an open developer guide for its generic record API. BriteCore has a developer portal, but it could not be read. Duck Creek, Majesco, Sapiens, EIS, Insurity, Snapsheet, Earnix, Akur8, WTW Radar, hyperexponential, Federato and Send are login-, partner- or sales-gated: no endpoint-level facts could be verified for them.

---

### 1. Policy administration

**What it does.** The policy administration system (PAS) is the system of record for the insurance contract. It takes a quote, binds and issues it as a policy, and then records every later change as a dated transaction: endorsement (mid-term change), renewal, cancellation, reinstatement, rewrite. Each transaction is priced, may need underwriting approval, and sends premium changes to billing.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| PolicyCenter (InsuranceSuite Cloud API) | Guidewire | Mid-size to very large P&C carriers | Yes, open docs | REST/JSON. Two API families: Job API (`/job/v1/...`) for work in progress, Policy API (`/policy/v1/...`) for bound policies and for starting every transaction except a submission. Business actions are POSTs on sub-paths (`/quote`, `/bind-and-issue`). | [G1] [G2] [G3] [G5] [G6] |
| Connected Core (Policy) | Socotra | Insurtechs, MGAs, carriers launching new products | Yes, open docs | REST/JSON under `/policy/{tenantLocator}`. Quotes and policy transactions share one state machine; state moves by PATCH on action sub-paths (`/validate`, `/price`, `/underwrite`, `/accept`, `/issue`). | [S2] [S3] [S10] [S13] |
| Duck Creek Policy (Anywhere API) | Duck Creek | Mid-size to large P&C carriers | Gated; not verified | Vendor describes a REST "Anywhere" API and an extension SDK; documentation sits in the Solution Center behind a login and per-package approval. | [D1] [D2] |
| P&C Core Suite | Majesco | Mid-size carriers, MGAs | Gated; not verified | Marketing mentions an API portal/store; no public reference found. Third-party catalogue entries use placeholder hosts and are not reliable. | [M1] |
| IDITSuite / CoreSuite | Sapiens | Carriers in EMEA/APAC (IDIT), North America (CoreSuite) | Gated; not verified | Brochures mention an "API Layer" and "API Composition Engine"; no endpoint documentation is public. | [SA1] |
| EIS Suite / OneSuite | EIS (now part of Amdocs) | Large carriers, group/benefits and P&C | Gated; not verified | Vendor claims thousands of open APIs; a third-party review reports the docs host returns HTTP 401. | [E1] |
| Sure / Insurity platform | Insurity | Small and mid-size carriers, MGAs | Not found; not verified | No developer portal surfaced in search. | [I1] |
| BriteCore | BriteCore | Small and mid-size mutuals, MGAs | Portal exists; could not be read | Help centre (HTTP 403 when fetched) says 1,000+ endpoints with OpenAPI specs; one path seen in search: `POST /api/v2/policies/search`. `api.britecore.com` redirects to a versioned developer portal that could not be read. | [B1] [B2] [B3] |
| Origami Risk | Origami Risk | Risk managers, TPAs, self-insureds, some carriers | Yes, open guide | One generic record API: `/api/{domain}/Query`, `/api/{domain}/{id}`, with `Policy` as one domain. | [O1] |

#### Shapes worth modelling

**Two resource families: the policy and the transaction on it.** Both open vendors separate the bound policy from the unit of work that changes it. Guidewire calls the unit of work a *job*; Socotra calls it a *transaction* (and a *quote* before first issue) [G1] [S3] [S10].

- Guidewire job types: Submission, Renewal, Policy change, Cancellation, Reinstatement, Rewrite / Rewrite New Account, Audit, plus Issuance for a policy bound but not yet issued [G1] [G2].
- Socotra `transactionCategory`: `issuance`, `change`, `renewal`, `cancellation`, `continuation`, `flatCancellation`, `reinstatement`, `reversal`, `aggregate` [S2] [S3].

**Transaction status values.**

- Guidewire job status: `Draft`, `Quoted`, `Bound`, `Declined`, `Withdrawn`, `Not taken` [G1] [G2]. A renewal completed "later" puts the policy period in `renewing`, `nonrenewing` or `nottaking` and starts a matching workflow [G6].
- Socotra `transactionState`: `draft`, `initialized`, `validated`, `earlyUnderwritten`, `priced`, `underwritten`, `accepted`, `issued`, `underwrittenBlocked`, `declined`, `rejected`, `refused`, `discarded`, `invalidated`, `reversed` [S3]. `quoteState` is the same list without `initialized`, `invalidated`, `reversed` [S10].
- Socotra policy `statuses` (a set, several can apply at once): `pending`, `inGap`, `expired`, `cancelled`, `cancelPending`, `onRisk`, `delinquent`, `doNotRenew`, `continued`, `continuation`, `flatCancelled` [S2].

**Lifecycle steps as API calls (Guidewire pattern)** [G2] [G3] [G4] [G5] [G6]:

| Step | Call | Result |
|---|---|---|
| New business | `POST /job/v1/submissions` with `account`, `baseState`, `jobEffectiveDate`, `producerCode`, `product` | Submission job, `Draft` |
| Quote | `POST /job/v1/jobs/{jobId}/quote` (no body) | `Quoted`; fails if rating data is missing |
| Edit a quoted job | `POST /job/v1/jobs/{jobId}/make-draft` | back to `Draft` |
| Bind and issue | `POST .../bind-and-issue` | `Bound` |
| Bind only, issue later | `POST .../bind-only`, then `POST /policy/v1/policies/{policyId}/issue` creates an Issuance job | `Bound` |
| Walk away | `.../withdraw`, `.../decline` (`rejectReason`), `.../not-take` (`rejectReason`) | `Withdrawn`, `Declined`, `Not taken` |
| Renewal | `POST /policy/v1/policies/{policyId}/renew` (empty attributes), then quote, then `bind-and-issue` or `pending-renew` / `pending-non-renew` / `pending-not-take` | see above |
| Cancellation | `POST /policy/v1/policies/{policyId}/cancel` with `cancellationReasonCode`, `cancellationSource`, `jobEffectiveDate` | Cancellation job created already `Quoted` |
| Complete cancellation | `bind-and-issue` (now), `pending-cancel` (schedule), `reschedule`, `rescind`, `withdraw` | |
| Reinstatement | `POST /policy/v1/policies/{policyId}/reinstate` with `reinstateCode`; quote; `bind-and-issue` | Only from a cancelled policy; effective date is forced to the cancellation date |

The policy-change start call (`POST /policy/v1/policies/{policyId}/change`) appears in search summaries but its page was not read; treat as search result only [G30].

**Socotra pattern** [S3] [S10]: `POST /quotes` → `PATCH /quotes/{locator}/validate` → `/price` → `/underwrite` → `/accept` → `/issue`. After issue, `PATCH /policies/{locator}/change | renew | cancel | reinstate | reversal` creates a transaction that walks the same steps under `/transactions/{locator}/...`. Extras worth copying: `reset` (optionally `resetToDraft`), `refuse`, `discard`, and stateless previews (`pricePreview`, `validatePreview`, `underwritePreview`). Rule: an `issued` transaction cannot be discarded or reset; an `accepted` one must be `refused` first [S13].

**Identifiers.**

- Guidewire: opaque public ids with an application prefix, both short and long forms: `pc:401`, `pc:4040`, `pc:Szf`, `bc:SZCpWHICbr_ufUnCuxuk4`, `cc:706`. Product and coverage ids are readable codes: `PersonalAuto`, `PALossOfUseCov`, `PARentalCov` [G2] [G13] [G20].
- Socotra: every object has a `locator` typed ULID; the tenant is a UUID in the path. Human numbers (`policyNumber`, `quoteNumber`, `invoiceNumber`, `paymentNumber`, FNOL number) are separate strings, assigned by `.../number/set` or `.../number/generate` and looked up by `.../numbers/{number}` [S2] [S10] [S6].
- Policy number format is not fixed by either vendor; it is carrier configuration. Guidewire's tutorial uses the literal `FNOL-POLICY` [G14].

**Key fields.** Guidewire submission: `account{id}`, `baseState{code}` (e.g. `CA`), `jobEffectiveDate`, `producerCode{id}`, `product{id}`, optional `quoteType: Quick` [G2]. Socotra policy: `accountLocator`, `productName`, `startTime`, `endTime`, `durationBasis` (`years|months|weeks|days|hours`), `currency`, `timezone`, `billingLevel` (`account|inherit|policy`), `jurisdiction`, `producerCode`, `latestTermLocator`, `issuedTransactionLocator`, `statuses` [S2]. Socotra cancellation request: `effectiveTime`, `action: "params"`, optional `newPolicyEndTime`, `triggerBillingChange`; no built-in reason enum [S3].

**Cancellation enumerations.** Verified examples only: Guidewire `cancellationSource.code = carrier`, `cancellationReasonCode.code = cancel`, `reinstateCode.code = payment`, `rejectReason.code = PaymentHistory | nottaken` [G2] [G3] [G5]. The full code lists are tenant typelists and were not on the pages read. Refund methods: industry glossaries define pro rata (refund for unused time, no penalty, typical when the insurer cancels), short rate (insurer keeps extra as a penalty when the insured cancels) and flat (cancelled from inception, nothing earned) [N1, search result only]. A fuller reason list (non-payment, insured request, underwriting reasons, material misrepresentation, sold/no longer owned, rewrite) is *general knowledge, unverified*.

**Confidence: high** for Guidewire and Socotra (read directly, several pages each). **Low** for every other row: gated, described only from marketing or third-party summaries.

---

### 2. Billing and collections

**What it does.** Billing turns premium and fees from the PAS into a schedule of instalments, issues invoices, takes and allocates payments, refunds overpayments (disbursements), chases unpaid invoices (dunning/delinquency) and, if nothing is paid, tells the PAS to cancel for non-payment. It also handles agency bill, where the agent collects and remits, and commission payable to producers.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| BillingCenter (Cloud API) | Guidewire | Mid-size to very large carriers | Yes, open docs | REST/JSON under `/billing/v1/...`; plans under `/admin/v1/...`. Policy events arrive as "billing instructions" posted on a policy period. | [G20] [G21] [G22] [G23] [G24] |
| Connected Core (Billing) | Socotra | Insurtechs, MGAs, newer carriers | Yes, open docs | REST/JSON under `/billing/{tenantLocator}`: instalments, invoices, payments, disbursements, credits, write-offs, delinquencies, holds. | [S5] [S6] [S7] [S8] [S9] [S17] |
| Duck Creek Billing | Duck Creek | Mid-size to large carriers | Gated; not verified | Same gated Anywhere API. | [D1] [D2] |
| Majesco, Sapiens, EIS, Insurity billing modules | as above | as above | Gated; not verified | No public reference. | [M1] [SA1] [E1] [I1] |
| BriteCore | BriteCore | Small/mid-size mutuals, MGAs | Not readable; not verified | Vendor says events fire for invoices and payments. | [B1] |

#### Shapes worth modelling

**Resources.** Account; policy / policy period on the account; charge (premium, tax, fee); instalment or invoice item; invoice; invoice stream (one billing rhythm such as "Monthly"); payment; distribution of a payment across items; suspense payment (money that cannot yet be matched); disbursement; write-off; delinquency process; delinquency plan; payment plan; producer and commission [G20] [G21] [G22] [G23] [S5].

**Invoice.** Guidewire fields: `invoiceNumber` (example `"1000000000"`), `eventDate` (bill date), `paymentDueDate`, `amount`, `amountDue`, `status{code,name}` (only `planned` shown), `invoiceStream`, `adHoc`, `subtype` (`AccountInvoice`). Only the two dates can be patched, and only while `planned` [G21]. Socotra: `invoiceState` = `building`, `open`, `settled`, `discarded`; `invoiceType` = `normal`, `aggregate`; fields `startTime`, `endTime`, `dueTime`, `generatedTime`, `totalAmount`, `totalRemainingAmount`, `settledTime`, `invoiceItems[]` with `chargeCategory`, `chargeType`, `amount`, `remainingAmount` [S6]. The other Guidewire invoice statuses (billed, due, and so on) were not on the page read: *general knowledge, unverified*.

**Instalments.** Socotra generates instalments when a transaction is issued; each has `generateTime` and `dueTime`; reaching `generateTime` produces the invoice, and instalment items with the same element and charge type merge into one invoice item [S9] [S17]. Charge categories: Premium, Tax, Fee, Surcharge, Credit, Nonfinancial (not invoiced) [S16]. On cancellation, `consolidateInvoicesOnCancellation` = `all` (default), `none`, `future` [S17]. Guidewire on cancellation: remaining amount goes onto the next planned invoice and later invoices are deleted [G24].

**Payments.**

- Guidewire: a payment is a "direct bill money received": `POST /billing/v1/accounts/{accountId}/db-money-rcvds` with `amount{amount,currency}`, `currency{code}`, `paymentInstrument{id}`, `receivedDate`, optional target `policyPeriod{id}` or `invoice{id}`. With no target the money goes to the account's unapplied funds [G22]. Distribution can follow via `.../db-money-rcvds/{id}/distribute` [G31, search result only].
- Socotra `paymentState`: `draft`, `validated`, `requested`, `executing`, `posting`, `posted`, `failed`, `cancelled`, `reversing`, `reversed`, `discarded`. `transactionMethod`: `ach`, `cash`, `eft`, `standard`, `wire`. Targets are `{containerLocator, containerType}` with `containerType` = `invoice`, `account`, `subpayment`, `invoiceItem`. Actions: `/validate`, `/post`, `/reverse`, `/request`, `/cancel`, `/fail` [S7].

**Disbursements.** Socotra `disbursementState`: `draft`, `validated`, `approved`, `executed`, `reversed`, `rejected`, `discarded`, with `/approve`, `/execute`, `/reject`, `/reverse` actions [S8]. Guidewire names four kinds (account, collateral, suspense, agency bill); the API covers suspense and agency bill, with approve and reject sub-topics [G23].

**Delinquency (the dunning state machine).**

- Guidewire: `GET /billing/v1/accounts/{accountId}/delinquency-processes`; fields `amount`, `delinquencyPlan`, `inceptionDate`, `startDate`, `phase{code: Delinquency}`, `reason{code: PastDue}`, `status{code: Open}`; filter `policyPeriodId` [G20]. A plan maps each reason to a workflow of timed events; the base plan's past-due workflow starts with "Dunning Letter 1" at day 0, and the not-taken reason runs "Cancel Immediately" [G32, search result only]. Billing then asks the PAS to cancel; the PAS picks the date using the legal minimum notice period [G33, search result only].
- Socotra `delinquencyState`: `preGrace`, `inGrace`, `lapseTriggered`, `settled`, `lapseTransactionCreated`. Settings: `gracePeriodDays`, `lapseTransactionType`, `advanceLapseTo` (how far to push the lapse transaction: `draft` … `issued`), `delinquencyLevel` (`policy|invoice`). Timed events: `{name, offsetBasis: gracePeriodStart|gracePeriodEnd, offsetDays}`; `delinquencyEventState` = `active`, `triggered`, `cancelled`. `graceEndAt` can be patched to extend grace [S5]. Trigger: an invoice unsettled after `dueTime`; a reversed payment can re-open a settled invoice and restart delinquency [S17].

**Vendor-neutral flow.** charge → instalment schedule → invoice generated → due date passes → delinquency opens (pre-grace, grace) → timed notices (reminder, notice of cancellation) → grace ends → cancellation transaction created in the PAS with reason non-payment → payment in full before or after cancel settles the delinquency and allows rescind or reinstatement (reinstate code `payment`) [S5] [S17] [G5] [G20]. Notice wording and the day counts are jurisdiction rules: *general knowledge, unverified*.

**Agency bill and commissions.** Guidewire documents agency bill statements, agency bill payments and agency bill disbursements as separate sections, but only titles were read [G23] [G34, search result only]. Socotra has a Producer Management API that was not opened [S1]. Model direct bill and agency bill as a `billingMethod` on the policy period, with commission payable as its own ledger: *general knowledge, unverified*.

**Confidence: high** for Socotra billing (enumerations read directly). **Medium** for Guidewire billing: endpoints and examples verified, but most status code lists were not on the pages read. **Low** for all others.

---

### 3. Claims management

**What it does.** The claims system records the first notice of loss (FNOL), sets up the claim against the right policy, checks coverage, splits the claim into exposures (one per claimant and coverage), sets reserves, pays, recovers money from third parties (subrogation), from selling damaged property (salvage) or from the deductible, and closes or reopens the file. Around that sit activities, notes, documents and litigation.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| ClaimCenter (Cloud API) | Guidewire | Mid-size to very large carriers | Yes, open docs | REST/JSON under `/claim/v1/claims/...`. Draft-then-submit FNOL. Financials only through "sets": `reserve-sets`, `check-sets`, `recovery-sets`. | [G11]–[G19] |
| Connected Core claims (FNOL) | Socotra | Insurtechs, MGAs | Yes, open docs (FNOL only) | `/claim/{tenantLocator}/fnols` with losses and coverage check; `createClaim` promotes to a claim. Claim, reserve and payment pages were not in the public navigation seen. | [S4] [S14] |
| Socotra older claims API | Socotra | Earlier-generation customers | Yes, open docs | `POST /claim`, subclaims per peril, `lossReserve`/`expenseReserve`, payables and reversals. | [S19] |
| Snapsheet | Snapsheet | Carriers, TPAs, MGAs wanting cloud claims and virtual appraisal | Gated; not verified | Marketing confirms event webhooks on status change, tag, assignment and milestone. | [SN1] |
| Origami Risk | Origami Risk | Risk managers, TPAs, carriers | Yes, open guide | `Claim` domain: `ClaimNumber` (example `WC-2026-0142`), `Claimant`, `Status`, `DateOfLoss`, `TotalIncurred`. | [O1] |
| Duck Creek Claims, Majesco, Sapiens, EIS, Insurity claims | as above | as above | Gated; not verified |, | [D1] [M1] [SA1] [E1] [I1] |
| BriteCore claims | BriteCore | Small/mid-size mutuals | Not readable; not verified | Community SDK lists claim modules: contacts, properties, vehicles, exposures, injuries, estimations, catastrophes, dates. | [B2] |

#### Shapes worth modelling

**FNOL as a two-phase resource.** Guidewire: look up the policy in the PAS; `POST /claim/v1/claims` creates a *draft* with a draft claim number (minimum: `lossDate`, `policyNumber`); `PATCH` as often as needed; `POST /claim/v1/claims/{claimId}/submit` makes it *open*, replaces the draft number with a real claim number, and runs setup rules that segment, assign and create activities. Submit fails, and the claim stays draft, on a validation error or when assignment finds no owner. The base configuration also requires a reporter [G11] [G12] [G14]. Each claim carries its own copy of the policy [G11].

Socotra: `fnolState` = `draft`, `validated`, `onClaim`, `completed`, `rejected`, `discarded`; each loss has `fnolLossState` = `pending`, `valid`, `excluded`, and can point at `coverageElementLocator` / `exposureElementLocator`; `PATCH .../losses/coverageCheck` verifies coverage; editing an `onClaim` FNOL drops it back to `validated` [S4] [S14].

**Coverage verification.** Loss date must fall inside the policy period: Guidewire returns HTTP 400 with a message of the form "No policy was found with policy number … for loss date …" [G14].

**Validation levels gate actions.** Guidewire names `Load Save`, `New Loss Completion` and `Ability to pay`. Submit needs the claim, policy and incidents at New Loss Completion; a payment needs the claim and exposure at Ability to pay [G12] [G17]. This is a good, simple gating model for a simulator.

**Exposure.** `POST /claims/{claimId}/exposures` with `primaryCoverage{code}`, `coverageSubtype{code}`, `claimant` (by `id`, `refid` or `policySystemId`), an incident reference, and ideally `coverage{id}` (deductible handling depends on it). Submitting the claim opens all its exposures; a claim with open exposures cannot be closed [G15] [G13]. Socotra's older API calls the same thing a *subclaim* tied to a peril, status `open|closed`; closing a subclaim zeroes its reserves [S19] [S20, search result only].

**Reserves.** Never posted directly. `POST /claims/{claimId}/reserve-sets` with `reservesToWrite[]`, each `{reserveLine{costType, costCategory, exposure|null, reservingCurrency}, lineItems[{transactionAmount}], currency}`. The *reserve line* is the key: exposure + cost type + cost category. Verified codes: `costType` = `claimcost`, `dccexpense`; `costCategory` = `body`, `legal`. Response `approvalStatus` is approved if within the user's authority limit, otherwise unapproved with an approval activity created and nothing posted [G16]. The fuller cost-type split (indemnity; adjusting-and-other expense; defence-and-cost-containment expense) is *general knowledge, unverified*. Socotra's older model is simply `lossReserve` and `expenseReserve` per subclaim, with a ledger of `changeType` = `reserve.opened`, `reserve.updated`, `reserve.closed`, `reserve.reopened`, `payable.created`, `payable.reversed` [S19].

**Payments.** `POST /claims/{claimId}/check-sets` with `primaryCheckToWrite{paymentsToWrite[], payees[], paymentMethod}`. `paymentType`: `partial` (more to come), `final` (last on this reserve line), `supplement` (after close). `payeeType`: `insured`, `claimant`, `vendor`, `other`. `paymentMethod`: `check`, `eft` [G17]. Check status path: Requesting → Requested → Issued → Cleared, with branches Pending stop → Stopped and Pending void → Voided, plus Denied, Pending transfer, Transferred. The payment system moves it with `acknowledge-submission`, `mark-issued`, `mark-cleared`, `request-stop`, `mark-stopped`, `request-void`, `mark-voided`; invalid moves fail [G18].

**Recoveries.** `recoveriesToWrite[]` uses the same reserve-line key plus `recoveryCategory{code}` (verified: `salvage`); a recovery reserve is the expected amount, and a recovery larger than its reserve makes the system add the difference [G19]. Read paths: `/claims/{id}/recovery-sets`, `/recoveries`, `/recovery-reserves` [G35, search result only]. Categories subrogation, deductible and credit to expense are *general knowledge, unverified*.

**Close and reopen.** `POST /claim/v1/claims/{claimId}/close` with optional `closedOutcome{code}` (`completed`, `duplicate`); `POST .../reopen` with optional `reason{code}` (`mistake`, `paymentdenied`) and `note`. A claim must be reopened before its exposures can be [G13].

**Claim state.** draft, open, closed [G11] [G13]; Socotra older API: `pending`, `open`, `closed` [S19].

**Loss cause codes.** Guidewire stores loss cause as a typelist that depends on loss type; examples given are abandonment, death, fire [G36, search result only]. A code list such as collision, theft, glass, hail, water damage, fire, vandalism is *general knowledge, unverified*.

**Activities, notes, documents, litigation.** Activities and notes appear in Guidewire examples (`/common/v1/activities/{id}/notes`, `/assign`) [G9]; not read: the litigation ("matters") or documents pages. Treat as standard sub-resources of a claim: *general knowledge, unverified*.

**Confidence: high** for the Guidewire claims flow and financial shapes (seven pages read). **Medium** for Socotra: FNOL is current and verified; claim financials only from the older API. **Low** for Snapsheet, Duck Creek and the rest.

---

### 4. Underwriting workbench and rating engine

**What it does.** Underwriting decides whether to accept a risk and on what terms. In personal lines this is mostly rules that raise *issues* or *referrals* and block a quote or bind until someone with authority approves. In commercial and specialty lines an underwriting workbench manages the submission inbox, triage, appetite checks and referrals before the PAS is touched. The rating engine turns risk data into premium using rate tables and formulas; it is either built into the PAS or called as a service.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| PolicyCenter underwriting issues | Guidewire | Carriers on PolicyCenter | Yes, open docs | `/job/v1/jobs/{jobId}/uw-issues/{uwIssueId}/approve`, `/special-approve`, `/reject`; fields `blockingPoint`, `currentBlockingPoint`. | [G27] [G37] |
| Socotra underwriting flags + rating plugin | Socotra | Socotra customers | Yes, open docs | Flags at five levels on quotes and transactions; rating is a plugin returning charge rates per element. | [S10] [S12] [S18] |
| Duck Creek Rating | Duck Creek | Carriers wanting stand-alone rating | Gated; not verified | Brochures describe configuration-based rating and "what-if" modelling. | [D3] |
| Earnix Price-It | Earnix | Pricing/actuarial teams at larger carriers | Gated; not verified | Pre-built connectors to PolicyCenter and IDITSuite for real-time premium. | [EX1] |
| Akur8 Deploy | Akur8 | Actuarial pricing teams | Gated; not verified | Vendor describes a real-time REST/JSON rating endpoint, OpenAPI 3.x compatible. | [A1] |
| Radar Live | WTW | Carriers deploying WTW Radar models at point of quote | Listing only; not verified | MuleSoft listing: a Calculation Server API that runs a named model and returns its output; XML, JSON or SOAP. No paths shown. | [R1] |
| hx Renew | hyperexponential | Specialty and London-market insurers | Gated; not verified | Pricing models served to underwriters in a browser. | [H1] |
| Federato RiskOps | Federato | Commercial/specialty underwriting teams | Gated; not verified | Marketing only. | [F1] |
| Send Underwriting Workbench | Send | London-market and specialty insurers | Gated; not verified | Integration middleware "Send Connect"; a third-party catalogue reports no public portal. | [SE1] |
| Unqork | Unqork | Carriers building custom workbenches on low-code | Partly; not verified | Third-party mirror of the spec: per-tenant base `https://{subdomain}.unqork.io/api/1.0`, OAuth2 token at `/oauth2/access_token`, tokens last one hour, `POST /modules/{moduleId}/submissions`. | [U1] |
| Origami Risk rating | Origami Risk | Origami customers | Not verified | A third-party catalogue lists a separate rating API spec. | [O2] |

#### Shapes worth modelling

**Underwriting issue / flag as a first-class resource on the transaction.**

- Guidewire: an issue is a flag on a job or policy that may need review. It can block at quote, bind or issuance, or be informational. A job can be locked during review. An underwriter without enough authority requests approval from someone with more. *Referral reasons* sit on the policy and become issues on the next job [G27]. Verified blocking-point values from search summaries: `BlocksQuote`, `BlocksIssuance`, `NonBlocking`, `Rejected`; approve may carry `approvalBlockingPoint` and `approvalDurationType`; approved and informational issues copy to the policy at bind [G37, search result only]. A `BlocksBind` value is plausible but *not confirmed*.
- Socotra: flag fields `locator`, `level`, `referenceType` (`quote|transaction`), `referenceLocator`, `note`, `tag`, `elementLocator`, `createdTime`, `clearedBy`, `clearedTime`. Levels `info`, `block`, `decline`, `reject`, `approve`. Evaluation order over uncleared flags: approve wins; else reject → state `rejected` (terminal); else decline → `declined`; else block → `underwrittenBlocked`; else pass. `underwritingStatus` = `approved`, `blocked`, `declined`, `none`, `rejected`. Flags are raised by a plugin or by hand through the API and cleared by locator [S12] [S10].

**Rating as a step, not a side effect.** Guidewire: quoting is an explicit POST and fails when rating inputs are missing; a header can make validation warnings fail the quote [G2] [G8]. Socotra: `PATCH .../price` calls the rating plugin, which returns a `RatingSet{ok, items[]}` of `RatingItem{elementLocator, chargeType, rate}`; one charge per charge type per element; success moves the object to `priced` [S18]. Rating-as-a-service products follow the same request/response idea (risk in, premium breakdown out) per their marketing [A1] [R1], but no schema is public.

**Submission triage objects** (workbench side: submission, broker, appetite score, referral, assignment queue): no vendor publishes these. *General knowledge, unverified.*

**Confidence: medium-high** for the Guidewire and Socotra underwriting-issue models. **Low** for every stand-alone pricing and workbench product: none publishes an API reference.

---

### 5. Product configuration

**What it does.** The product model defines what can be sold: lines of business, the things that can be insured (vehicles, buildings), coverages with their limits and deductibles, exclusions and conditions, forms, eligibility questions, and rates. Products are versioned and effective-dated so that a policy keeps the rules it was sold under while new business gets the new version.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Product Definition API / Advanced Product Designer | Guidewire | PolicyCenter carriers | Yes, open docs | Read-only `/productdefinition/v1/products`, `/{productId}/editions`, `/modifiers`, `/lines`, `/questions`. | [G25] [G38] |
| Socotra configuration | Socotra | Socotra customers | Yes, open docs | Product is configuration deployed to a tenant: elements, charge types, plugins. | [S10] [S16] [S18] |
| Duck Creek, Majesco, Sapiens, EIS, Insurity product tools | as above | as above | Gated; not verified | Brochures only. | [D3] [M1] [SA1] [E1] |

#### Shapes worth modelling

- **Hierarchy.** Product → line → coverable (insured object) → clause → clause term. Guidewire defines *clause* as coverage, condition or exclusion, and a *clause term* as a limit or deductible; a clause has zero or more terms [G38, search result only]. Socotra element `category` = `product`, `policyLine`, `exposure`, `exposureGroup`, `coverage` [S10].
- **Readable codes for product parts.** `PersonalAuto`, `PersonalAutoLine`, `PALossOfUseCov`, `PARentalCov`, modifier `PAAntiLockBrakes`, question `PACurrentlyInsured`; a term value written as `60/20` [G2].
- **Modifiers and questions** are part of the product: a modifier adjusts rating (boolean anti-lock brakes), a question captures eligibility (`PACurrentlyInsured = newdriver`) [G2] [G25].
- **Versioning.** Guidewire calls a product version an *edition*: `code`, `id`, `name`, `description` (example `BaseEdition`), status pre-loaded, activated or withdrawn for locally installed editions; cloud-synced editions carry effective and expiration dates and jurisdictions; the edition code selects the matching API schema [G25].
- **Charges.** Each charge type belongs to one fixed category (Premium, Tax, Fee, Surcharge, Credit, Nonfinancial); the rater returns the type and the category follows [S16].
- **Rate tables** with effective dates: neither vendor's pages read describe table structure. *General knowledge, unverified.*
- **Forms** (policy documents attached by rule): not verified from any page read.

**Confidence: medium.** The hierarchy and edition concept are verified; forms, rate-table versioning and effective-dating rules are not.

---

### Cross-cutting API conventions (verified, for all five systems)

| Topic | Guidewire Cloud API | Socotra | Origami Risk |
|---|---|---|---|
| Envelope | Request and response wrap fields in `data.attributes`; code lists are `{code, name}`; references are `{id, displayName, type, uri}`; money is `{amount: "120.00", currency: "usd"}`; each resource has `links` with `href` and allowed `methods` [G2] [G7] [G20] [G21] | Flat JSON; extension fields in `data`/`static` maps; PATCH bodies use `setData` / `removeData` [S2] [S4] [S7] | `List`, `Domain`, `Columns`, `Filter`, `Sort`, `StartAt`, `Take`, `TotalCount` [O1] |
| Pagination | `pageSize` (default 25, max 100, per-resource overrides), `pageOffset` (from 0), `includeTotal=true` adds `total`, counted only up to 1000; response has `count` and `links.first/self/prev/next`; follow the links rather than building offsets [G7] | `offset` and `count`; response `{listCompleted, items}`; keep paging until `listCompleted` is true. Event stream and older claims list use `pagingToken` [S1] [S15] [S19] | `startAt`, `take`, `includeTotalCount` [O1] |
| Filtering / shaping | `fields`, `filter`, `sort`, `include` exist as separate topics that were not read; `fields=id` is shown [G7] | `includeStaticData`, `extended`, boolean filters per endpoint [S1] [S2] [S6] | `columns`, `filter` (e.g. `DateOfLoss:gte:2025-08-11`), `sort` [O1] |
| Concurrency | `checksum` returned on resources and sent back in the body, or `GW-Checksum` header; mismatch rejects the write [G8] [G39, search result only] | Not documented on pages read |, |
| Idempotency | `GW-DBTransaction-ID` (≤128 chars, globally unique); repeat is rejected [G8] | Not documented on pages read |, |
| Batch | `POST /rest/composite/v1/composite` with `requests[]` (`method`, `uri`, `body`, `vars[{name, path}]`, `${var}` reuse) and `selections[]`; all-or-nothing, 400 on any failure [G9] [G40, search result only]. Financial objects cannot be created inside it [G16] |, |, |
| Async | `Prefer: respond-async` → `202 Accepted`, empty body, `GW-Async-Location: /async/v1/requests/<id>`; `503` if overloaded; poll, then fetch `/response` [G10] [G41, search result only] | Some calls return a `jobLocator` (early invoicing) [S6] |, |
| Other headers | `GW-UnknownPropertyHandling` and `GW-UnknownQueryParamHandling` (`log|reject|ignore`, default `reject`), `GW-FailOnValidationWarnings`, `GW-Language`, `GW-Locale`, `GW-User-Context`, `X-Correlation-ID` [G8] |, | `Token` header [O1] |
| Errors | Body fields `status`, `errorCode` (exception class, e.g. `...NotFoundException`, `...BadInputException`), `userMessage`, `developerMessage`, optional `details[]`: from search summaries of an older mirrored page, **not opened** [G42]. Verified: 400 for a failed business check, 404 for missing or inaccessible element; collections silently omit inaccessible items [G14] [G42] | A completed request returns HTTP 200 even when the body reports a platform-level problem; objects carry a `validationResult` [S1] [S2] | 401 with plain messages ("Token has expired"), 403, 503 in maintenance; no structured body documented [O1] |
| Auth | Basic auth (limited environments), OAuth2 authorization-code (internal, external, anonymous users), OAuth2 client-credentials (stand-alone service, with user context, with service-account mapping), JWT bearer tokens, apps registered in Guidewire Hub; access by API roles plus resource access strategies [G26] [G28] | Tokens created at `POST /auth/users/tokens` with `name`, `expiresAt`, `permissions[]`, `tenants[]`; permissions are per security group (`read`, `list`, `write`) [S11] [S8] | `POST /Authentication/Authenticate` with `Account`, `User`, `Password`, `ClientName` → `Token`, `TokenExpiry` (30 min default); API-only users [O1] |
| Events | "App Events": subscribe by webhook or integration-gateway route; at-least-once, ordered per primary object; event names like `ClaimOpened` [G43, search result only] | Webhook = URL + event types; 10 s timeout; retries off by default (1–10, `linear|exponential`); `socotra-signature: t=<ms>,v1=<HMAC-SHA256>,tag=<tag>`; envelope `id`, `transactionId`, `timestamp`, `type`, `username`, `data`; policy-status events carry `newStatuses` / `removedStatuses`; custom types start `custom.` [S15] [S21] | Not documented |
| Versioning | Version in path (`/job/v1/`, `/claim/v1/`), plus dated releases (202411, 202511, 202603) whose docs differ in detail [G2] [G3] | No version in path; older and newer doc generations coexist [S19] | Not documented |

---

### Source list

**Guidewire (docs.guidewire.com)**
- [G1] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/PolicyCenter/job-types/overview-of-policy-transaction-management.html, opened
- [G2] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/122-PCjobTypes/01-submissions/c_submissions.html, opened
- [G3] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/PolicyCenter/job-types/cancellations-reinstatements/c_cancellations.html, opened
- [G4] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/122-PCjobTypes/04-cancellations-reinstatements/c_cancellations.html, opened
- [G5] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/122-PCjobTypes/04-cancellations-reinstatements/c_reinstatements.html, opened
- [G6] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/122-PCjobTypes/02-renewals/c_renewals.html, opened
- [G7] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/101-Fund/03-query-parameters/c_the-pagination-query-parameters.html, opened
- [G8] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/101-Fund/07-request-headers/c_HTTP-headers.html, opened
- [G9] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/Optimizing-calls/composite-requests/c_constructing-composite-requests.html, opened (first part)
- [G10] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/Optimizing-calls/asynchronous-calls/c_sending_a_request_asynchronously.html, opened
- [G11] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/ClaimCenter/fnol/executing-fnol/c_the-FNOL-process-in-Cloud-API.html, opened
- [G12] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/ClaimCenter/fnol/executing-fnol/c_submitting-a-draft-claim.html, opened
- [G13] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/ClaimCenter/fnol/claims/c_closing_claims.html, opened
- [G14] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/ClaimCenter/fnol/executing-fnol/c_POSTing-a-minimal-draft-claim.html, opened
- [G15] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/ClaimCenter/fnol/exposures/c_creating-exposures.html, opened (first part)
- [G16] https://docs.guidewire.com/cloud/cc/202511/cloudapibf/cloudAPI/topics/112-CCFin/01-reserves/c_creating-reserves.html, opened
- [G17] https://docs.guidewire.com/cloud/cc/202411/cloudapibf/cloudAPI/topics/112-CCFin/02-check-creating/c_POSTing-checks.html, opened
- [G18] https://docs.guidewire.com/cloud/cc/202411/cloudapibf/cloudAPI/topics/112-CCFin/03-check-lifecycle/c_the-check-life-cycle-after-submission.html, opened
- [G19] https://docs.guidewire.com/cloud/cc/202411/cloudapibf/cloudAPI/topics/112-CCFin/04-recoveries/c_creating-a-recovery.html, opened
- [G20] https://docs.guidewire.com/cloud/bc/202507/cloudapibf/cloudAPI/topics/132-BCBilling/accounts/c_delinquency_processes.html, opened
- [G21] https://docs.guidewire.com/cloud/bc/202507/cloudapibf/cloudAPI/topics/132-BCBilling/invoices/c_working_with_invoices.html, opened
- [G22] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/BillingCenter/billing/direct-bill-payments/c_creating_direct_bill_payments.html, opened (first part)
- [G23] https://docs.guidewire.com/cloud/bc/202507/cloudapibf/cloudAPI/topics/132-BCBilling/disbursements/c_disbursements.html, opened
- [G24] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/BillingCenter/billing/policies/c_canceling-policies.html, opened (first part)
- [G25] https://docs.guidewire.com/cloud/pc/202411/cloudapibf/cloudAPI/topics/123-PCpolicies/12-product-definition/c_products.html, opened
- [G26] https://docs.guidewire.com/cloud/pc/202511/cloudapica, opened (table of contents)
- [G27] https://docs.guidewire.com/cloud/pc/202411/cloudapibf/cloudAPI/topics/124-PCsupport/00-underwriting-issues/c_underwriting_issues_in_policycenter.html, opened
- [G28] https://docs.guidewire.com/cloud/pc/202511/cloudapica/cloudAPI/topics/701-AuthChoose/01-overview-authentication/c_overview-of-authentication.html, opened
- [G30] https://docs.guidewire.com/cloud/pc/202205/cloudapibf/cloudAPI/topics/23_PC-job-types/03_policy-changes/c_policy-change.html, search result only
- [G31] https://docs.guidewire.com/cloud/is/202603/cloudapibf/cloudAPI/BillingCenter/billing/direct-bill-payments.html, search result only
- [G32] https://docs.guidewire.com/cloud/bc/202402/cloudapibf/cloudAPI/topics/131-BC/05-delinquency-plans/c_delinquency_plan_workflows.html, search result only (fetch returned an empty page)
- [G33] https://gwwars.s3.us-east-2.amazonaws.com/pc1012docs/10.x/active/integration/pc/topics/c_cg3823090.html, search result only (third-party mirror of older vendor docs)
- [G34] https://docs.guidewire.com/cloud/bc/202507/cloudapibf/cloudAPI/topics/132-BCBilling/disbursements/c_agency-bill-disbursements.html, search result only
- [G35] https://docs.guidewire.com/cloud/cc/202411/cloudapibf/cloudAPI/topics/112-CCFin/04-recoveries/c_querying-for-recoveries-and-recovery-reserves.html, search result only
- [G36] https://docs.guidewire.com/cloud/explore/app/metrics/claims-cds/r_claim-attr.html, search result only
- [G37] https://docs.guidewire.com/cloud/pc/202503/cloudapibf/cloudAPI/topics/124-PCsupport/00-underwriting-issues/c_managing_underwriting_issue_approval.html, search result only
- [G38] https://docs.guidewire.com/cloud/apd/latest/create/topics/c_glossary.html, search result only
- [G39] https://docs.guidewire.com/cloud/cc/202205/cloudapibf/cloudAPI/topics/01_Consuming/09_checksum/c_checksums-for-PATCHes.html, search result only
- [G40] https://docs.guidewire.com/cloud/pc/202209/cloudapibf/cloudAPI/topics/102-Optim/02-composite-requests/c_composite-requests.html, search result only
- [G41] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/102-Optim/06-asynchronous-calls/c_retrieving_the_response_to_the_original_request.html, search result only
- [G42] https://gwwars.s3.us-east-2.amazonaws.com/pc1012docs/10.x/active/rest-framework/topics/c_rest-api-exceptions-overview.html, search result only (third-party mirror, older release)
- [G43] https://www.guidewire.com/blog/technology/simplify-event-driven-integrations-on-guidewire-cloud-with-app-events, search result only

**Socotra (docs.socotra.com)**
- [S1] https://docs.socotra.com/api, opened
- [S2] https://docs.socotra.com/api/policy-management/policies, opened
- [S3] https://docs.socotra.com/api/policy-management/policy-transactions, opened
- [S4] https://docs.socotra.com/api/claims, opened
- [S5] https://docs.socotra.com/api/billing/delinquency, opened
- [S6] https://docs.socotra.com/api/billing/invoices, opened
- [S7] https://docs.socotra.com/api/billing/payments, opened
- [S8] https://docs.socotra.com/api/billing/disbursements, opened
- [S9] https://docs.socotra.com/api/billing/installments, opened
- [S10] https://docs.socotra.com/api/quotes/quotes, opened
- [S11] https://docs.socotra.com/api/business-accounts/authentication, opened
- [S12] https://docs.socotra.com/features/underwriting, opened
- [S13] https://docs.socotra.com/features/policy-management/policy-transactions, opened
- [S14] https://docs.socotra.com/features/claims/fnol, opened
- [S15] https://docs.socotra.com/configuration/general-topics/events, opened
- [S16] https://docs.socotra.com/features/financials/charges, opened
- [S17] https://docs.socotra.com/features/billing/invoicing, opened
- [S18] https://docs.socotra.com/configuration/plugins/rating, opened
- [S19] https://ccdocs.socotra.com/api/claims.html, opened (older-generation docs site)
- [S20] https://docs.socotra.com/production/policy-management/claims.html, search result only
- [S21] https://docs.socotra.com/configuration/general-topics/webhooks, opened

**Others**
- [O1] https://developers.origamirisk.com/docs/getting-started, opened
- [O2] https://apis.io/providers/origami-risk/, search result only (third-party catalogue)
- [B1] https://help.britecore.com/hc/en-us/articles/8723669712915-API-overview, search result only (HTTP 403 on fetch)
- [B2] https://britecore-sdk.readthedocs.io/en/latest/, opened (community SDK; ownership not stated)
- [B3] https://api.britecore.com/, opened (redirect notice only)
- [D1] https://www.duckcreek.com/content-exchange/anywhere_api_extension_sdk/, opened
- [D2] https://apis.apievangelist.com/store/duck-creek-anywhere-api, search result only (third-party)
- [D3] https://www.duckcreek.com/products/, search result only
- [M1] https://www.majesco.com/core-software-insurance-solutions/pc-core-suite/, search result only
- [SA1] https://sapiens.com/property-and-casualty/iditsuite/, search result only
- [E1] https://supergood.ai/api-report-card/eis-group, search result only (third-party review)
- [I1] https://insurtech.ffnews.com/companies/insurity, search result only
- [SN1] https://www.snapsheetclaims.com/feature-forward/event-webhooks, search result only
- [EX1] https://earnix.com/partners/technology/guidewire/, search result only
- [A1] https://akur8.com/pricing/deploy, search result only
- [R1] https://anypoint.mulesoft.com/exchange/org.mule.module/wtw-radar-live-calculation-api/, opened
- [H1] https://www.cbinsights.com/company/hyperexponential, search result only
- [F1] https://federato.ai/riskops, search result only
- [SE1] https://apis.io/providers/send-technology/, search result only (third-party)
- [U1] https://apis.io/security/unqork/unqork-authentication/, search result only (third-party mirror)
- [N1] https://www.irmi.com/term/insurance-definitions/short-rate-cancellation and https://irmi.com/term/insurance-definitions/flat-cancellation, search result only (HTTP 403 on fetch)

## B. Life and health systems, industry standards and open insurance

Researched 16 December 2026. Source marking: **[opened]** = page or file fetched and read in this session; **[search]** = URL returned by a web search and only its snippet was read. Anything marked *general knowledge, unverified* was not confirmed against a source. Several vendor sites (acord.org in particular) returned HTTP 403 to the fetch tool, so they are search-result only.

---

### 1. Life and annuity policy administration, new business and underwriting

Life insurers run a policy administration system (PAS) that keeps long-lived contracts (decades, not one-year terms), a new-business/e-application front end, an automated underwriting rules engine (often supplied by a reinsurer), and connections to third-party evidence providers (medical data bureau, lab, prescription history). Unlike P&C, the policy carries cash values, loans, beneficiaries, riders and non-forfeiture options, and money moves in both directions over the contract life. Group, disability and absence business uses separate claims-centric platforms.

| Product or standard | Owner | Who typically uses it | Public API/spec? | What it looks like | Sources |
|---|---|---|---|---|---|
| OIPA (Insurance Policy Administration) | Oracle | Life, annuity and group carriers; also the engine under Equisoft/manage | **Yes, public docs** on docs.oracle.com | REST docs say CRUD and search on OIPA entities; the endpoint list opened shows operational endpoints: `POST /rest/processpolicy`, `POST /rest/policyvaluation`, `POST /rest/filereceived` (quotes/illustrations, JSON or XML), `POST /rest/exposedcomputation`, `DELETE /service/caches`, plus a debugger service keyed by `activityGuid` / `segmentGuid`. Older SOAP web services are wrapped as REST; Swagger catalogue ships with the service layer. Auth, pagination and error body not shown on the pages opened. | https://docs.oracle.com/cd/F57435_01/service_layer/rest_api_doc/oipa/html/index.html [opened]; https://docs.oracle.com/cd/F57435_01/service_layer/rest_api_doc/oipa/html/rest-endpoints.html [opened]; https://docs.oracle.com/en/industries/insurance/policy-administration/rest-api.html [search] |
| Zinnia (formerly SE2 / Zinnia platform) | Zinnia | Life and annuity carriers and distributors (TPA plus platform) | **Partly public**: developer portal catalogue is readable | Catalogue lists Case Management 1.0.0, Documents 3.1.0, Illustration-Client-Cases v1, Illustration-Generation 3.5.11, MarketConnect-OrderEntry 1.0.4, New-Business 0.9.8, New Business - Annuity 1.3.0, Policy 0.0.21, Policy Transactions 1.0.9 (draft added reinstatement eligibility check and reinstatement transaction), Product 0.1.0, Rate-Configuration 1.0.0. Per-API semantic versions. Auth not stated on the catalogue page. | https://developers.zinnia.com/ [opened] |
| iPipeline (iGO e-App, AFFIRM, Novera API Hub) | iPipeline (Roper) | Carriers, BGAs and distributors for e-application and annuity order entry | Hub announced with docs and sandbox; reference not opened | "Novera API Hub" with documentation, sandbox, self-service integration; first use case headless annuities. iGO/ACORD 103 integration detail not found. | https://iireporter.com/ipipeline-launches-novera-api-hub/ [search]; https://www.ipipeline.com/ [search] |
| Equisoft/manage | Equisoft | Life and annuity carriers (SaaS PAS built on OIPA) | Not found public | Celent describes it as SaaS PAS built on OIPA with integrated e-app and portals. | https://www.celent.com/en/directory/companies/equisoft/solutions/278532271 [search]; https://www.equisoft.com/services/oracle-insurance-policy-administration-system-oipa [search] |
| Sapiens CoreSuite for Life & Pensions / Life & Annuities | Sapiens | Life, pension and annuity carriers (EMEA and US) | **Gated** (no public reference found) | Marketing describes out-of-the-box API library, an "API Conductor" and a DigitalHub API layer; no endpoint catalogue public. | https://sapiens.com/life-and-pensions/coresuite-for-life-and-pensions/ [search]; https://sapiens.com/wp-content/uploads/2025/03/LP-CoreSuites-BR-June24.pdf [search] |
| FINEOS AdminSuite (Absence, Claims, Billing, Policy) | FINEOS | Group life, disability and absence carriers; employers | **Gated** (searches found only datasheets) | Datasheets mention "modern APIs"; no public reference located. | https://www.fineos.com/document/fineos-absence-datasheet [search]; https://www.fineos.com/platform/adminsuite/absence/ [search] |
| Vitech V3 / V3locity | Vitech | Group insurers, pension and retirement administrators | Not found public | Celent: managed cloud offering on AWS. A third-party site claims REST and GraphQL (low reliability). | https://www.celent.com/solutions/631891732 [search] |
| EXL LifePRO, Accenture ALIP, Majesco L&A | EXL / Accenture / Majesco | Mid-to-large US life and annuity carriers | **Gated / not found** | No public developer documentation located for any of the three. | https://www.accenture.com/lifeandannuitysoftware [search]; https://www.gartner.com/reviews/product/majesco-la-and-group-core-suite/alternatives [search] |
| ALLFINANZ / alitheia underwriting engines | Munich Re (Automation Solutions) | Life carriers and bancassurers for automated underwriting | **Gated** | Marketing states REST APIs give direct access to the engine's interview function; outcome is an immediate decision or referral to manual underwriting. | https://www.munichre.com/automation-solutions/en/our-solutions/ALLFINANZ-automated-life-underwriting-platform.content.html [search]; https://www.munichre.com/en/insights/digitalisation/digitizing-the-underwriting-decision.html [search] |
| Magnum / Assessment Engine | Swiss Re | Life and health carriers | **Gated** | Described as cloud-native, API-driven; rule base of about 2,322 risk factors and 30,000+ rules; pre-integrated evidence vendors. | https://www.swissre.com/reinsurance/life-and-health/solutions/magnum.html [search] |
| AURA NEXT | RGA / RGAX | Life carriers | **Gated** | SaaS decision-management platform with rules engine, quarterly releases, SOC 2 Type II. | https://www.rgare.com/solutions/underwriting/automated-underwriting/aura-next-automated-underwriting [search]; https://www.celent.com/solutions/931269421 [search] |
| hr \| ReFlex | Hannover Re | Life and health carriers (also claims rules) | **Gated** | Rules and question sets changeable without IT; ReFlex Select adds lab data via ExamOne. | https://www.hannover-re.com/en/life-and-health/inspire/underwriting-case-studies/reflex-case-study [search] |
| MIB Checking Service | MIB Group (member-owned) | Member life and health insurers at underwriting | **Member-only** | Returns coded alerts on conditions and avocations previously reported by members; codes are proprietary. | https://www.mib.com/risk_selection_mib.html [search]; https://en.wikipedia.org/wiki/MIB_Group [search] |
| ExamOne (labs, paramedical exams, ScriptCheck), Milliman IntelliScript (prescription history) | Quest Diagnostics / Milliman | Life underwriters | **Gated** | Evidence orders and results; typically exchanged as ACORD TXLife 121/1122 (see section 4). | https://policygenius.com/life-insurance/life-insurance-medical-information-bureau [search] |

#### Shapes worth modelling

- **Lifecycle** (status labels taken from the ACORD Life policy-status code list in section 4): `Proposed/Applied For` -> `Pending` / `Submitted to Underwriting` -> underwriting outcome (`Approved`, `Conditional Approval`, `Counter offer`, `Postponed`, `Declined`, `Withdrawn`, `Incomplete`) -> `Issued` / `Issued with Requirements` -> `Active` (in force; free-look cancellation possible) -> premium missed -> `Grace Period` -> `Lapse Pending` -> `Lapsed` -> `Pending Reinstatement` -> `Reinstated` or declined to reinstate. Exits: `Surrendered` (cash value paid), `Paid-Up`, `Reduced Paid Up`, `Extended Term`, `Death Claim Pending` -> `Death Claim Paid`, `Matured`, `Annuitized`, `Expired`, `Rescinded`, `Terminated`, `Not Taken`.
- **Grace and reinstatement rules**: grace period commonly 30-31 days with cover remaining in force; reinstatement needs an application, fresh underwriting and back premiums with interest, usually allowed for three to five years after lapse; state law requires non-forfeiture values on whole life (cash, reduced paid-up, extended term). Sources: https://www.ncdoi.gov/standard-policy-provisions-and-optional-riders [search]; https://content.naic.org/insurance-topics/life-insurance [search].
- **Underwriting engine contract**: submit application answers -> engine returns either a final decision or a list of outstanding requirements/referral. Model decision values such as `accept-standard`, `accept-rated`, `postpone`, `decline`, `refer` (*general knowledge, unverified* naming; the vendor pages only confirm "immediate decision or referral").
- **Evidence orders**: a requirement record with type (lab, paramedical exam, prescription check, bureau check, attending physician statement), vendor, ordered/received dates and a status; results arrive asynchronously.
- **API surface seen in public catalogues** (Zinnia): separate services for case management, new business (life and annuity separately), illustrations, documents, product, rates, policy detail, and policy *transactions* (in-force financial and non-financial changes, including a reinstatement-eligibility check before a reinstatement transaction). OIPA models everything as *activities* processed against a policy, with segments and valuation endpoints.

#### Confidence

**Medium-low.** Lifecycle status values are well sourced (ACORD code list via a model viewer). Vendor rows are mostly from search-result snippets of marketing pages; only Oracle and Zinnia were opened, and most life vendors gate their API documentation. Customer lists per product were not verifiable.

---

### 2. Health insurance / payer core administration

A US health payer runs a core administrative processing system (CAPS) covering enrolment, benefit plans, provider contracts and fee schedules, accumulators (deductible and out-of-pocket counters), claim adjudication and payment. Around it sit an EDI gateway, utilisation-management tools with licensed medical-necessity criteria, claims-editing/payment-integrity engines, and (since CMS rules) a FHIR interoperability layer.

| Product or standard | Owner | Who typically uses it | Public API/spec? | What it looks like | Sources |
|---|---|---|---|---|---|
| TriZetto Facets and QNXT | Cognizant | Largest installed base: commercial, Blues, Medicaid/Medicare plans (vendor claims 200M+ lives, 160+ payers) | **Gated** for core; FHIR gateway described in datasheets | "Open Access" library of 300+ web-service APIs for Facets; separate Interoperability API Gateway with developer portal and sandbox using FHIR, CARIN and Da Vinci guides. | https://www.cognizant.com/us/en/trizetto/core-administration [search]; https://www.cognizant.com/en_us/trizetto/documents/cognizant-trizetto-facets-open-access.pdf [search]; https://www.cognizant.com/en_us/trizetto/documents/interoperability-api-gateway-datasheet.pdf [search]; https://klasresearch.com/report/payer-core-administration-platforms-2020-new-decisions-and-new-life/1450 [search] |
| HealthRules Payer (+ HealthRules Connector) | HealthEdge | Regional, Blues and government-programme plans; most-chosen in a 2020 KLAS decision study | **Gated** (Help Center) | Connector is an EDI/API integration layer, real-time and batch. | https://healthedge.com/solutions/core-administrative-processing-systems/healthrules-connector/ [search]; https://healthedge.com/resources/data-sheets/healthedge-help-center [search] |
| Epic Tapestry / Payer Platform | Epic | Provider-sponsored health plans | **Public FHIR docs** (open.epic / Epic on FHIR), core Tapestry gated | FHIR specifications and sandbox; includes a CMS Payer-to-Payer use case. | https://fhir.epic.com/Documentation [search]; https://fhir.epic.com/Specifications?api=1076 [search] |
| Oracle Health Insurance (Claims Adjudication and Pricing, Policies, Authorizations) | Oracle | Fewer, often international, payers | **Yes, fully public** on docs.oracle.com | REST integration points, e.g. `PUT /claims`, `GET /claims/{id}/status`, `POST /claims/{id}/submit`, `/cancel`, `/unfinalize`, `/resolvepend/{pendReasonId}`, `/tomanualbenefits`, `/tomanualpricing`; `PUT /claimsupdate/{claimCode}`; `GET /claimstransactionout/{claimcode}/{version}`; `POST /claimsreprocess`; `POST /eligibilitychecks` then `GET /eligibilitychecks/{id}/status`; `PUT /authorizations`; `POST /limitconsumptions` and `/productserviceconsumptions` (counters = accumulators); `PUT /feeschedules`; `POST /contractedproviders`; `PUT /persons`, `/organizations`, `/diagnoses`, `/procedures`. Generic search: `POST /generic/{resource}/search` with body `{"resource":{"q","offset","limit","orderBy","totalResults"}}`. | https://docs.oracle.com/en/industries/insurance/health-insurance-components/claims-4.24.1/development/integration-points/integrations-point-overview-cla.html [opened]; https://docs.oracle.com/en/industries/insurance/health-insurance-components/prd-4.24.1/development/integration-points/http-api/query-api.html [opened] |
| Edifecs (EDI gateway, interoperability) | Cotiviti (acquired Edifecs, announced 10 Feb 2025) | Payers for X12 intake, validation and FHIR compliance | Gated | Sits in front of the core system translating and validating X12. | https://www.businesswire.com/news/home/20250210247496/en/Cotiviti-Announces-Agreement-to-Acquire-Edifecs [search] |
| MCG care guidelines + Cite AutoAuth | MCG Health (Hearst) | Payer and provider UM teams | Gated | Rules engine auto-approves or pends service codes; integrates into UM platforms (Casenet, ZeOmega Jiva). | https://www.prweb.com/releases/mcg-health-and-casenet-integrate-updated-solutions-to-expedite-prior-authorization-decisions-869212064.html [search] |
| InterQual criteria, AutoReview, Auth Accelerator | Optum (ex Change Healthcare) | Payers and hospitals | Gated | Medical-necessity criteria populated from EHR data. | https://business.optum.com/en/operations-technology/clinical-decision-support/interqual/autoreview.html [search] |
| Claims editing / payment integrity | Cotiviti, Optum and others | Payers, pre- and post-pay | Gated | *General knowledge, unverified*: applies coding edits (bundling, duplicates, medically unlikely units) before adjudication finalises. | none |

#### Shapes worth modelling

- **Claim acknowledgement and status categories** (X12 Claim Status Category Codes, used in the 277): `A1` received, `A2` accepted into adjudication, `A3` returned unprocessable, `A4` not found, `A6`/`A7`/`A8` rejected (missing / invalid / relational data); `P0` generic pend, `P1` in process, `P2` pending payer review, `P3` waiting on provider information, `P4` waiting on patient information, `P5` payer system hold; `F0` finalized, `F1` paid, `F2` denied, `F3` revised, `F4` complete with no further payment; `R0`-`R17` requests for additional information; `E0`-`E4` errors; `D0` search unsuccessful. Source: https://x12.org/codes/claim-status-category-codes [opened].
- **Adjustment reasoning on the remittance**: each paid/denied line carries a group code (`CO` contractual obligation, `PR` patient responsibility, `OA` other adjustment, `PI` payer-initiated reduction) plus a Claim Adjustment Reason Code, e.g. `1` deductible, `2` coinsurance, `3` co-payment, `16` lacks information, `18` exact duplicate, `29` filing time limit expired, `45` charge exceeds fee schedule, `50` not medically necessary, `96` non-covered, `197` precertification/authorization absent. Source: https://x12.org/codes/claim-adjustment-reason-codes [opened].
- **Internal adjudication flow** (from the Oracle claims API): claim received -> in process -> pended with pend reasons (claim-level or line-level, each resolvable) -> optional manual pricing / manual benefits queues -> finalized -> settled/paid; reversible with unfinalize, reprocess and versioned "claims transaction out" messages; financial holds as a separate resource.
- **Accumulators**: counters with limit consumptions per member and per provider, queried by person, service option and date.
- **Eligibility**: asynchronous check resource (submit, poll status, fetch result).
- **Code sets to name**: ICD-10-CM (diagnosis), ICD-10-PCS (inpatient procedure), CPT and HCPCS (procedures, supplies), CDT (dental), NCPDP for pharmacy; place of service, e.g. `02` telehealth not in home, `10` telehealth in home, `11` office, `12` home, `21` inpatient hospital, `22` on-campus outpatient hospital, `23` emergency room, `31` skilled nursing facility, `81` independent laboratory. Sources: https://www.cms.gov/about-cms/what-we-do/administrative-simplification/hipaa/adopted-standards-operating-rules [opened]; https://www.cms.gov/medicare/coding-billing/place-of-service-codes/code-sets [opened].
- **Prior authorization**: requested -> pended (awaiting information or clinical review) -> approved / partially approved / modified / denied (with specific reason) -> cancelled; decision clocks of 72 hours (expedited) and seven calendar days (standard) for CMS-impacted payers. Source: https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f [opened].
- **Appeals and grievances**: *general knowledge, unverified* - appeal levels (internal reconsideration, external/independent review), statuses received / in review / upheld / overturned / partially overturned / withdrawn. X12 category `R10` (information to support a grievance or appeal) is the only sourced hook.
- **Query style seen in a real payer core**: offset/limit paging (`limit` default 50, max 200), `hasMore`, `count`, `items`, `links` with `self` and `next`; filter DSL `field.eq(value).and.other.lt(x)` with operators `eq, neq, lt, lte, gt, gte, in, nin, bet, like, likeic`; `objectVersionNumber` on each record for optimistic locking; error codes of the form `GEN-HTTP-031`.

#### Confidence

**Medium.** Code sets, status categories and the Oracle API shapes were read from primary sources. Who-uses-what and the Facets/QNXT/HealthRules/Epic internals come from search snippets and vendor marketing; those vendors' core API references are login-gated. Appeals/grievance and claims-editing detail is general knowledge.

---

### 3. Health data standards with public APIs

HL7 FHIR R4 is the openly published REST standard that US regulation forces payers to expose. Da Vinci and CARIN implementation guides profile it for payer use; X12 EDI remains the HIPAA-mandated batch/real-time transaction format behind it.

| Product or standard | Owner | Who typically uses it | Public API/spec? | What it looks like | Sources |
|---|---|---|---|---|---|
| FHIR R4 financial resources: Coverage, Claim, ClaimResponse, ExplanationOfBenefit, CoverageEligibilityRequest/Response, plus Patient, Organization | HL7 | Payers, providers, app developers | **Fully public** | `status` on all financial resources bound (required) to `active`, `cancelled`, `draft`, `entered-in-error`. `use` = `claim`, `preauthorization`, `predetermination`. `outcome` (ClaimResponse and EOB) = `queued`, `complete`, `error`, `partial`. ClaimResponse also has `disposition`, `preAuthRef`, `preAuthPeriod`, `item.adjudication` (category, amount), `total`, `payment`, `processNote`, `error`. EOB adds `patient`, `insurer`, `provider`, `billablePeriod`, `careTeam`, `diagnosis`, `procedure`, `insurance`, `item`, `addItem`. | https://hl7.org/fhir/R4/valueset-fm-status.html [opened]; https://hl7.org/fhir/R4/valueset-remittance-outcome.html [opened]; https://hl7.org/fhir/R4/explanationofbenefit.html [opened]; https://hl7.org/fhir/R4/claimresponse.html [opened] |
| FHIR REST, search and errors | HL7 | Same | **Fully public** | See "Shapes" below. | https://hl7.org/fhir/R4/http.html [opened]; https://hl7.org/fhir/R4/search.html [opened]; https://hl7.org/fhir/R4/operationoutcome.html [opened] |
| SMART App Launch 2.2.0 | HL7 | Any FHIR server needing OAuth2 | **Fully public** | Discovery at `[base]/.well-known/smart-configuration`; standalone and EHR launch; scopes like `user/Encounter.rs`, `system/Encounter.rs`; backend services with asymmetric (private-key JWT) client authentication preferred. | https://hl7.org/fhir/smart-app-launch/ [opened] |
| Da Vinci Prior Authorization Support (PAS) 2.2.1 current; details read from STU 2.1 | HL7 Da Vinci | Payers and provider systems | **Fully public** | `POST [base]/Claim/$submit` with a Bundle whose first entry is the PAS Claim; `Claim/$inquire` query-by-example. Target 15 seconds synchronous; otherwise items come back pended and the client subscribes (R4 Subscriptions Backport, rest-hook, filter on requesting organisation) or polls. Update via Claim Update profile; cancel whole request or single items; denied requests cannot be updated. Decision carried in a `reviewAction` extension on `ClaimResponse.item.adjudication`, coded from X12 code list 306; `A6` = Modified is confirmed in the text. | https://hl7.org/fhir/us/davinci-pas/STU2.1/specification.html [opened]; https://hl7.org/fhir/us/davinci-pas/ [opened, banner only]; https://hl7.org/fhir/us/davinci-pas/STU2.1/ValueSet-X12278ReviewDecisionReasonCode.html [opened] |
| Da Vinci Coverage Requirements Discovery (CRD) 2.2.1 | HL7 Da Vinci | Payers (CRD server) and EHRs | **Fully public** | CDS Hooks: `appointment-book`, `encounter-start`, `encounter-discharge`, `order-dispatch`, `order-select`, `order-sign`; mandatory "Coverage Information" system action on primary hooks; errors 400 / 422 plus OperationOutcome. | https://hl7.org/fhir/us/davinci-crd/STU2/hooks.html [opened] |
| Da Vinci Payer Data Exchange (PDex) 2.2.0 | HL7 Da Vinci | Payers | **Fully public** | Patient Access, Provider Access (incl. bulk) and Payer-to-Payer exchange; prior-auth data profiled on ExplanationOfBenefit (PDex Prior Authorization); member-match operations; SMART, UDAP and mTLS referenced. | https://hl7.org/fhir/us/davinci-pdex/ [opened] |
| Da Vinci Patient Cost Transparency (PCT) 2.0.2 | HL7 Da Vinci | Payers and providers for good-faith estimates / advanced EOB | **Fully public** | Only version and status confirmed; GFE/AEOB operations *general knowledge, unverified*. | https://hl7.org/fhir/us/davinci-pct/ [opened, banner only] |
| CARIN Blue Button (C4BB) 2.2.0 | HL7 / CARIN Alliance | Payers' Patient Access API | **Fully public** | EOB profiles: Inpatient Institutional, Outpatient Institutional, Oral, Pharmacy, Professional NonClinician; plus C4BB Coverage, Organization, Patient, Practitioner, RelatedPerson. EOB search parameters: patient, identifier, type, service-date, service-start-date, billable-period-start, insurer, provider, careteam, coverage; `Coverage` by payor. Adjudication amount categories include `coinsurance`, `noncovered`, `priorpayerpaid`, `paidbypatient`, `paidtoprovider`, `paidtopatient`, `memberliability`, `discount`, `drugcost`. | https://hl7.org/fhir/us/carin-bb/STU2/artifacts.html [opened]; https://hl7.org/fhir/us/carin-bb/STU2/CodeSystem-C4BBAdjudication.html [opened] |
| CMS Interoperability and Prior Authorization rule (CMS-0057-F) | CMS | Medicare Advantage, Medicaid/CHIP FFS and managed care, QHP issuers on federal exchanges | **Public rule** | Four FHIR APIs: Patient Access (adds prior-auth data), Provider Access, Payer-to-Payer (five years of data, opt-in), Prior Authorization (covered items, documentation requirements, request/response with approve + end date, deny + specific reason, or request for information). APIs due 1 Jan 2027; operational provisions from 1 Jan 2026; first public prior-auth metrics 31 Mar 2026. | https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-and-prior-authorization-final-rule-cms-0057-f [opened]; https://www.cms.gov/priorities/burden-reduction/overview/interoperability/policies-regulations/cms-interoperability-prior-authorization-final-rule-cms-0057-f [opened] |
| X12 EDI 5010: 270/271 eligibility, 276/277 claim status, 278 prior authorization and referral, 834 enrolment, 835 remittance advice, 837 claims (institutional, professional, dental), 820 premium payment | ASC X12 | All HIPAA covered entities | **Transaction specs licensed (paid)**; external code lists public | See code lists in section 2. | https://www.cms.gov/about-cms/what-we-do/administrative-simplification/hipaa/adopted-standards-operating-rules [opened]; https://x12.org/codes/claim-status-category-codes [opened] |

#### Shapes worth modelling

- **Search and paging**: search returns a Bundle; page links in `Bundle.link` with relations `self`, `first`, `previous`, `next`, `last`; links are opaque and must be followed as given; `_count` sets page size (server may return fewer, never more); `Bundle.total` optional; `entry.search.mode` = `match`, `include`, `outcome`. Common parameters `_id`, `_lastUpdated`, `_sort` (prefix `-` for descending), `_include`, `_revinclude`, `_summary`, `_total` (`none`, `estimate`, `accurate`); comparison prefixes `eq, ne, gt, ge, lt, le, sa, eb, ap`.
- **Errors**: 4xx/5xx with an `OperationOutcome` whose `issue[]` has `severity` (`fatal`, `error`, `warning`, `information`), `code`, `details`, `diagnostics`, `expression`. Status codes: 201 with `Location` on create, 400 invalid, 404 unknown, 410 deleted, 409/412 version conflict, 422 business-rule violation. Unknown search parameters are ignored unless `Prefer: handling=strict`.
- **Versioning and concurrency**: weak ETag `W/"<versionId>"`, `If-Match` for optimistic locking, `If-None-Exist` for conditional create.
- **Prior-auth outcome is two-layered**: `ClaimResponse.outcome` says whether processing finished (`queued`/`complete`/`error`/`partial`); the business decision is a per-item review action. X12 306 values are *general knowledge, unverified* apart from A6: `A1` certified in total, `A2` certified partial, `A3` not certified, `A4` pended, `A6` modified, `C` cancelled, `CT` contact payer, `D` deferred, `IP` in process, `NA` no action required. The X12 lists themselves are copyrighted and not expanded in the public guide.
- **Auth**: OAuth 2.0 via SMART; patient apps use authorization code with launch context; system-to-system uses client credentials with a signed JWT assertion.

#### Confidence

**High** for FHIR core value sets, REST/search/error behaviour, CARIN profiles, CRD hooks, PAS operations and CMS dates (all read from primary pages). **Medium** for PAS review-action code meanings (X12-licensed, not shown publicly) and PCT content (banner page only).

---

### 4. ACORD

ACORD is the insurance industry's standards body. It publishes separate standards families per line of business rather than one API: P&C/Surety (AL3 flat file and XML), Life/Annuity/Health (the TXLife XML model), Global Reinsurance and Large Commercial (GRLC), standard paper/PDF forms, a reference architecture, and newer JSON-oriented "Next-Generation Digital Standards".

| Product or standard | Owner | Who typically uses it | Public API/spec? | What it looks like | Sources |
|---|---|---|---|---|---|
| P&C AL3 | ACORD | US carriers, agencies and agency management systems for batch policy and commission download | **Licensed** (AL3 Standard License Agreement) | One-way batch flat file. | https://acord.org/standards-architecture/acord-data-standards/Property_Casualty_Data_Standards [search] |
| P&C XML | ACORD | Carriers, agencies, comparative raters for real-time quote, bind, inquiry | **Member/licence only** | Request/response XML messages for business transactions. | same [search] |
| Life, Annuity & Health XML (TXLife) | ACORD | Life carriers, distributors, e-app vendors, evidence providers | **Member-only officially**; a third-party model viewer exposes the code lists | Transaction types and policy statuses listed below. Release includes help file, object reference model, schemas, and DTCC EDI flat-file specs. | https://www.acord.org/standards-architecture/acord-data-standards/Life_Annuity_Data_Standards [search, 403 on fetch]; https://modelviewers.pilotfishtechnology.com/modelviewers/ACORD/model/typecodes/OLI_LU_TRANS_TYPE_CODES.html [opened]; https://modelviewers.pilotfishtechnology.com/modelviewers/ACORD/model/typecodes/OLI_LU_POLSTAT.html [opened] |
| GRLC (reinsurance and large commercial) | ACORD | London market, reinsurers, brokers | **Member-only**; code manual and online data dictionary | XML and JSON; areas are Placing, Accounting & Settlement (Technical Account, Financial Account), Claims (Claim Movement). ePlacing designed for JSON. | https://acord.org/standards-architecture/acord-data-standards/Global_Reinsurance_Data_Standards [search, 403 on fetch]; https://www.acord.org/standards-architecture/acord-data-standards/Global_Reinsurance_Data_Standards/grlc-faqs [search] |
| Ruschlikon initiative (EBOT, ECOT) | ACORD-hosted community of brokers and reinsurers | Global reinsurance accounting and claims | Guides via ACORD membership | EBOT = Technical Account and Financial Account messaging; ECOT = Claim Movement message linked to EBOT for claim payments; "ECOT+" aims at two-way claim movement; working release referenced as 2016.10.2. | https://acord.org/standards-architecture/ruschlikon/faq [search, 403 on fetch]; https://www.acord.org/docs/default-source/ruschlikon-documents-newsletters/priorities-confirmed-in-joint-steering-committee-meeting.pdf [search] |
| ACORD Forms | ACORD | US agents, brokers, carriers | **Licensed** | Form numbers such as 25 (certificate of liability insurance), 125 (commercial insurance application), 1 (property loss notice), 2 (automobile loss notice) are *general knowledge, unverified* (forms page returned 403). | https://www.acord.org/standards-architecture/acord-data-standards/forms [search, 403 on fetch] |
| Next-Generation Digital Standards (NGDS) | ACORD | Any line of business, API/microservice use | **Member access**; training manual free to members, sold to non-members | Standardised resource definition files in JSON and YAML; NGDS Object Model launched August 2025. Third-party copies of JSON Schemas (policy, claim, party, coverage, underwriting submission) exist but are not official. | https://www.acord.org/standards-architecture/acord-data-standards/next-generation-digital-standards [search, 403 on fetch]; https://www.acord.org/news-detail/2025/08/28/acord-launches-new-asset-for-streamlining-digital-data-exchange-across-the-insurance-ecosystem [search]; https://apis.apievangelist.com/store/acord-ngds-api/ [search] |
| Reference Architecture / data model | ACORD | Enterprise architects | Downloadable resource, access terms not verified | Business glossary, capability, information and data models (*general knowledge, unverified* breakdown). | https://www.acord.org/standards-architecture/acord-data-standards [search] |

#### Shapes worth modelling

- **Life transaction types (TXLife `TransType`)**, numeric code and meaning: `103` New Business Submission; `105` Withdrawal Submission; `121` General Requirement Order; `122` Requirement Status/Results Inquiry; `125` Case Status Inquiry; `151` Underwriting Action; `203` Holding Inquiry; `204` Party Inquiry; `212` Values Inquiry; `228` Producer Inquiry; `301` Party Search; `302` Holding Search; `502` Holding Change; `504` Endorsement; `505` Holding Status Change; `508` Payment Submission; `810` First Notice of Loss; `820` Claim Status Inquiry; `1122` Requirement Status/Result Transmittal; `1125` Case Status Notification; `1203` Holding Transmittal; `1820` Claim Status Notification. Pattern: 1xx submissions, 2xx inquiries, 3xx searches, 5xx changes, 8xx claims, 1xxx unsolicited transmittals (push notifications).
- **Life policy status (`PolicyStatus`, numeric code)**: `1` Active, `2` Inactive, `3` Paid-Up, `4` Lapsed, `5` Lapse Pending, `6` Surrendered, `7` Not Taken, `8` Pending, `9` Waiver, `10` Death Claim Pending, `11` Death Claim Paid, `12` Proposed, `14` Terminated, `17` Expired, `18` Extended Term, `20` Reduced Paid Up, `21` Applied For, `23` Incomplete, `24` Approved, `25` Issued, `26` Counter offer, `27` Carrier declined to issue, `29` Deferred, `36` Annuitized, `37` Reinstated, `38` Pending Reinstatement, `40` Matured, `42` Grace Period, `44` Issued with Requirements, `50` Cancelled - Free Look, `53` Conditional Approval, `54` Submitted to Underwriting, `57` Quoted, `62` Postponed, `111` Rescinded, `113` Dormant; `0` Unknown and `2147483647` Other are the universal sentinels.
- **Core life objects**: Holding (the policy/contract), Party, Relation (role links between parties and holdings), Requirement, Financial Activity, Form Instance, Arrangement.
- **P&C transaction-type codes** (NBS new business, END endorsement, RWL renewal, CAN cancellation, REI reinstatement and similar): *general knowledge, unverified* - not found in any source opened; do not treat as sourced.
- **Reinsurance messages**: Technical Account (premium/claim entries per contract), Financial Account (settlement), Claim Movement (reserve and payment movements); bordereau as periodic line-level listing (bordereau message detail not sourced).

#### Confidence

**Medium-low.** ACORD's own site blocked fetching, and the standards themselves are member-only, so most rows rest on search snippets. The two Life code lists are solid but come from a third-party model viewer of unknown ACORD version (text suggests 2.18 or later). Form numbers and P&C transaction codes are unverified.

---

### 5. Open insurance API initiatives

"Open insurance" means regulated or voluntary sharing of policyholder data and services through standard APIs. Brazil is the only large mandatory scheme with complete public OpenAPI specifications; elsewhere it is consultation papers, association standards behind membership, or market-specific platforms.

| Product or standard | Owner | Who typically uses it | Public API/spec? | What it looks like | Sources |
|---|---|---|---|---|---|
| Open Insurance Brasil (OPIN) | SUSEP (regulator) and the scheme's governance structure | Brazilian insurers, pension and capitalization companies, authorised receivers | **Fully public** OpenAPI 3.0 on GitHub | About 90 current spec files. Detail below. | https://github.com/br-openinsurance/areadesenvolvedor [opened]; raw specs under `https://raw.githubusercontent.com/br-openinsurance/areadesenvolvedor/main/docs/swagger/specs/current/` - `insurance-person.yaml`, `insurance-auto.yaml`, `insurance-life-pension.yaml`, `consents_v3.yaml`, `resources_v3.yaml`, `claim-notification.yaml`, `quote-auto.yaml`, `webhook.yaml` [all opened]; https://www.gov.br/susep/pt-br/assuntos/open-insurance [search]; https://br-openinsurance.github.io/areadesenvolvedor/files/Politica_Versionamento_APIs_v1.3.pdf [search] |
| EIOPA open insurance work | EIOPA (EU supervisor) | Policy audience | Papers only, no API | 2021 discussion paper, 2022 feedback statement, July 2023 insurance-dashboard use case (explicitly theoretical). EU FiDA proposal of 28 June 2023 is the legislative track; CEN TC 445 drafting OpenAPI-based technical specification. | https://www.eiopa.europa.eu/system/files/2023-07/EIOPA%20Open%20Insurance%20use%20case%20-%20Insurance%20Dashboard.pdf [search]; https://www.cencenelec.eu/media/CEN-CENELEC/Events/Webinars/2026/2026-04-21_webinar_centc445_fida_insurance_standardization_kamfor.pdf [search] |
| FRIDA (Free Insurance Data Initiative e.V.) | German association (21 members mid-2025) | German insurers, insurtechs | **No public spec found** | Aims at open interfaces complementing BiPRO and GDV standards. | https://www.it-finanzmagazin.de/frida-will-open-insurance-als-verein-beschleunigen-124073 [search]; https://www.lobbyregister.bundestag.de/media/67/03/813613/Lobbyregister-Registereintraege-Detailansicht-R007550-2026-07-15_10-31-20.pdf [search] |
| BiPRO norms | BiPRO e.V. (Germany) | German insurers, brokers, broker software | **Member/licence** (norm usage terms) | Norm families: 410/411 authentication, 420 tariff-offer-application (421+ per line), 430 transfer services (documents and business events insurer to broker), 440 portal deep links, 480 list/search, 500 portfolio. Two generations: RClassic (SOAP, *unverified*) and RNext. | https://ehra-lessien.bipro.net/wp-content/uploads/2019/05/faltblatt_normen_online_201903_final-2.pdf [search]; https://bipro.net/wp-content/uploads/2024/12/BiPRO_eV_Normnutzungsbedingung_Stand_202411.pdf [search] |
| openIDL / openIDS | Linux Foundation with AAIS | US carriers and regulators for statistical reporting | Open-source project; openIDS Homeowners Standard v1.0 (Nov 2025) free | Hyperledger Fabric network; data stays with carriers, reports produced by consented extraction. Repos not opened. | https://openidl.lfprojects.linuxfoundation.org/ [search]; https://lfdecentralizedtrust.org/case-studies/openidl-case-study [search] |
| Lloyd's Blueprint Two and Core Data Record (CDR) | Lloyd's, Velonetic, LMA, IUA | London market | CDR published as a data standard; programme status changed | Search results report Lloyd's sunset the Blueprint Two name and vision in March 2026 in favour of incremental modernisation; CDR adoption (ACORD-based) continues as an LMA priority. | https://www.insurancetimes.co.uk/news/lloyds-sunsets-name-and-original-vision-of-blueprint-two-after-review/1458048.article [search]; https://lmalloyds.com/wp-content/uploads/2026/04/Operations-Q1-2026-Update.pdf [search]; https://www.lloyds.com/insights/news/lloyds-publishes-first-iteration-of-its-core-data-record-under-blueprint-two [search] |
| PPL Next Gen placing APIs (via LIMOSS API gateway) | Placing Platform Limited / LIMOSS | London market brokers and carriers | **Catalogue reported public**, calls gated | Third-party index: REST collections Organisations, Placements, Submissions, Documents, Events with OpenAPI 3.0 and Postman files; ACORD GRLC data model; OAuth2 plus mutual TLS (X.509 per environment), onboarding through LIMOSS; Events API is pull-based, no webhooks; no claims API. Portal itself not opened. | https://providers.apievangelist.com/providers/ppl-london-market/ [opened]; https://acord.org/news-detail/2024/02/29/ppl-market-collaboration-accelerates-api-adoption [search] |
| Polaris (Standards, ProductWriter, imarket) | Polaris UK (industry-owned) | UK personal and commercial lines insurers, brokers, software houses | Member/licence | Data and message standards, a product definition/rating engine, and a commercial e-trading hub. | https://www.celent.com/en/directory/companies/polaris-uk [search]; https://www.insurancetimes.co.uk/polaris-on-course-with-imarket/1342907.article [search] |
| SGFinDex insurance data | MAS and GovTech (Singapore) | Consumers, banks, seven life insurers at Nov 2022 launch | No public API spec | Singpass-consented aggregation of life, accident and health policies. | https://www.mas.gov.sg/news/media-releases/2022/financial-planning-for-singaporeans-enhanced-with-insurance-data-on-sgfindex [search]; https://www.mas.gov.sg/development/fintech/SGFinDex [search] |
| Australia Consumer Data Right - insurance | Treasury | n/a | Not designated | Expansion to insurance, superannuation and telecoms put on hold; CDR "reset" announced 9 Aug 2024. | https://insurancenews.com.au/regulatory-government/consumer-data-right-insurance-rollout-put-on-hold [search]; https://ashurst.com/en/insights/resetting-australias-consumer-data-right [search] |
| Insurely (rebranding to Anessa) aggregator | Private company (Sweden) | Banks, insurers, comparison services in Nordics/Baltics/France | **Public docs** | Detail below. | https://docs.anessa.co/api/ee/insurance/2025-01-01/introduction/ [opened; redirected from docs.insurely.com] |
| OPIN - The Open Insurance Initiative / Think Tank | Volunteer think tank | Reference only | **Public** (Apache 2.0) | One OpenAPI JSON file, first version 15 May 2022, 8 commits. No link to TM Forum or "iNOVA" found. | https://github.com/The-Open-Insurance-Initiative/API-spec [opened] |

#### Shapes worth modelling (Open Insurance Brasil, read from the spec files)

- **URL and versioning**: `https://{host}/open-insurance/{api}/v{major}`; each API has its own semantic version (insurance-person 1.6.1, insurance-auto 1.4.0, consents 3.0.0, resources 3.0.0, claim-notification 2.0.0, quote-auto 1.10.0, webhook 1.2.0); response header `x-v`; only major versions need regulator approval.
- **Policy data resources** (identical pattern per line of business): `GET /insurance-{line}` (list of policies grouped by brand and company), `GET /insurance-{line}/{policyId}/policy-info`, `/{policyId}/premium`, `/{policyId}/claim`. Life-with-survivorship and pension use `GET /insurance-life-pension/contracts`, `/{certificateId}/contract-info`, `/movements`, `/portabilities`, `/withdrawals`, `/claim`.
- **Key policy fields**: `documentType` (individual policy, ticket, certificate), `policyId`, `issuanceType` (own issue or accepted coinsurance), `issuanceDate`, `termStartDate`, `termEndDate`, `proposalId`, `insureds`, `beneficiaries`, `intermediaries`, `insuredObjects` with `coverages`, `coinsurers`; premium with `payments` and `movementType`.
- **Claim fields and statuses**: `identification`, `documentationDeliveryDate`, `status`, `statusAlterationDate`, `occurrenceDate`, `warningDate`, `amount`, `denialJustification`, `coverages`. Status values translate to: open, closed with indemnity, closed without indemnity, reopened, cancelled by operational error, initial evaluation, closed with single benefit payment, closed with income benefit granted, closed benefit refused.
- **Quote lifecycle**: `POST /request`, `GET /request/{consentId}/quote-status`, `PATCH /request/{consentId}`; lead variants under `/lead/request`. Status enum `RCVD` (received), `EVAL` (evaluating), `ACPT` (accepted), `RJCT` (rejected, with justification), `ACKN` (acknowledged by customer), `CANC` (cancelled). Writes take an `x-idempotency-key` header.
- **Consent**: `POST /consents`, `GET /consents/{consentId}`, `DELETE /consents/{consentId}`; status `AWAITING_AUTHORISATION`, `AUTHORISED`, `REJECTED`, `CONSUMED`; rejection reasons `CONSENT_EXPIRED`, `CUSTOMER_MANUALLY_REJECTED`, `CUSTOMER_MANUALLY_REVOKED`, `CONSENT_MAX_DATE_REACHED`; fine-grained permissions such as `PENSION_PLAN_CLAIM_READ`. A Resources API lists shared items with status `AVAILABLE`, `UNAVAILABLE`, `TEMPORARILY_UNAVAILABLE`, `PENDING_AUTHORISATION`.
- **Envelope and pagination**: every response is `{ data, links, meta }`; `links` has `self`, `first`, `prev`, `next`, `last`; `meta` has `totalRecords`, `totalPages`; query parameters `page` (default 1) and `page-size` (default 25, max 1000). List endpoints must return an empty list, never 404, when nothing matches.
- **Errors**: `{ errors: [ { code, title, detail, requestDateTime } ], meta }` with 1-13 entries; documented statuses 400, 401, 403, 404, 405, 406, 422, 429, 500.
- **Security and headers**: OpenID Connect plus OAuth2 authorization-code flow, one scope per API with endpoint access governed by consent permissions; headers `Authorization`, `x-fapi-interaction-id` (required, echoed back), `x-fapi-auth-date`, `x-fapi-customer-ip-address`, `x-customer-user-agent`; dynamic client registration spec in the same repo. FAPI profile and mutual TLS are stated in the security manual, which was not opened.
- **Webhooks**: receiver-hosted endpoints such as `POST /quote/{versionApi}/request/{consentId}/quote-status`; body `{ data: { timestamp } }` only (a "something changed, come and fetch" ping), header `x-webhook-interaction-id`, response 202.
- **Claim notification (FNOL)**: `POST /request/damage/{consentId}` and `POST /request/person/{consentId}`.

#### Shapes worth modelling (aggregator style, Insurely/Anessa)

- Flow: `GET /companies/availability` -> `POST /insurance/collection` -> poll `GET /insurance/collection/{id}/status` -> `GET /insurance/collection/{id}/data`; document fetch per policy; `DELETE` to erase.
- Collection statuses: in progress (`RUNNING`, `LOGIN`, `TWO_FACTOR_PENDING`, `WAITING_FOR_USER_ACTION`, `COLLECTING`), success (`COMPLETED`, `COMPLETED_PARTIAL`, `COMPLETED_EMPTY`), failure (`FAILED`, `THIRD_PARTY_ERROR`, `INCORRECT_CREDENTIALS`, `AUTHENTICATION_TIMEOUT`, `ACCOUNT_TEMPORARILY_LOCKED`, `CUSTOMER_ENROLLMENT_REQUIRED`).
- Auth by API-key header `Authorization-token`, IP allowlist, optional mTLS; date-based versioning in an `Api-Version: YYYY-MM-DD` header (older header name rejected with 400 after a cut-over date).
- Objects: typed insurance records (car, home, life, accident, income, etc.) with `Coverage`, `Deductible`, `Premium`, `Holder`, `Document`, `AddOn`, `Company`.

#### Confidence

**High** for Open Insurance Brasil (spec files downloaded and read) and the Insurely/Anessa flow (docs opened). **Low-medium** for everything else in this section: EIOPA, FRIDA, BiPRO, openIDL, Lloyd's, Polaris, SGFinDex and Australia rest on search snippets; PPL detail is from a third-party API index, not the portal itself. The Lloyd's "Blueprint Two sunset" item is recent news seen only in search results and should be re-checked before publication.

## C. Customer, distribution, documents, fraud and third-party data

Researched 16 Dec 2026 from public sources only. Source tags: **[O]** = page opened and read; **[S]** = appeared in a search result only (not opened); **[GK]** = from general knowledge, unverified. Vendor names appear here for research only; the "Shapes worth modelling" subsections are vendor-neutral.

Access notes that affect confidence:
- `developer.salesforce.com` returned HTTP 403 to every fetch. Salesforce object facts below come from the *Financial Services Cloud Developer Guide, Summer '25* PDF (last updated 30 May 2025), read from a third-party mirror (https://blog.bessereau.eu/assets/pdfs/fsc_dev_guide.pdf [O]); the official copy (https://resources.docs.salesforce.com/latest/latest/en-us/sfdc/pdf/fsc_dev_guide.pdf [S]) failed on a certificate error.
- The OFAC API document is a .docx behind a signed redirect and could not be read.

---

### 1. CRM and agent/broker portal

**What it does.** The CRM holds the customer-facing copy of parties, households, policies and claims (the policy and claims systems stay the system of record) and drives service cases, tasks and campaigns. Agent/broker portals let producers quote, bind, endorse and look up policies and commissions. Independent agencies run their own agency management system (AMS); the insurer pushes policy data to it nightly ("download") and answers real-time inquiries.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Financial Services Cloud (insurance objects) | Salesforce | Carrier and agency service, sales and distribution teams | Docs public (site blocked automated fetch); API needs an org | REST over standard objects: `InsurancePolicy`, `InsurancePolicyCoverage`, `InsurancePolicyAsset`, `InsurancePolicyParticipant`, `Claim`, `ClaimItem`, `ClaimParticipant`, `ClaimCoverage`, `ClaimPaymentSummary`, `Producer`, `ProducerPolicyAssignment`, `ProducerCommission`. SOQL query returns `totalSize`, `done`, `nextRecordsUrl`, `records`; up to 2,000 records per batch; invalid SOQL returns `MALFORMED_QUERY` | FSC Dev Guide PDF mirror [O]; https://developer.salesforce.com/docs/atlas.en-us.api_rest.meta/api/resources_query.htm [S]; https://trailhead.salesforce.com/content/learn/modules/insurance-for-financial-services-cloud-data-model/explore-insurance-policy-coverage-assets-and-transactions [O] |
| Dynamics 365 / Cloud for Financial Services | Microsoft | Carriers standardised on Microsoft | Dataverse Web API docs public; insurance table reference not found | OData v4; server-driven paging with `@odata.nextLink` (opaque `$skiptoken`), `odata.maxpagesize` preference, `$skip` unsupported | https://learn.microsoft.com/en-us/power-apps/developer/data-platform/webapi/query/page-results (localised variants returned) [S] |
| ProducerEngage / CustomerEngage, Cloud API | Guidewire | Carriers on Guidewire; agents and policyholders use the portals | Cloud API consumer guide is public; portals themselves are not an API | `pageSize` (default 25, max 100), zero-based `pageOffset`, `includeTotal`; responses carry `prev`/`next` links that clients should follow | https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/101-Fund/03-query-parameters/c_the-pagination-query-parameters.html [S] |
| Applied Epic | Applied Systems | Large independent agencies/brokers | Gated (Dev Center; production needs Applied approval and agency licence) | REST with OAuth 2.0 scopes; path `GET /policy/v1/clients/{clientId}/policies` reported by a third party, unverified | https://apis.io/providers/applied-systems/ [S]; https://supergood.ai/docs/applied-epic-api [S] |
| AMS360, Sircon | Vertafore | Mid-size agencies; carrier licensing teams (Sircon) | Gated (SSO account, contracted scopes, sandbox then live) | Legacy SOAP `WSAPIService.svc` with per-agency credentials; newer REST and OData options | https://help.vertafore.com/devportal/content/getstarted/gettingstarted.htm [S]; https://help.vertafore.com/ams360/content/contextsensitive/download-integration/cswebserviceapisetup.htm [S] |
| HawkSoft | HawkSoft | Small/mid agencies | Docs readable without NDA; credentials only for approved partners, agency opt-in | HTTP Basic; `GET /vendor/agency/{agencyId}/clients` lists clients changed since a timestamp; `version=3.0` query parameter; client payload nests contacts, policies, coverages, vehicles, drivers | https://blog.hawksoft.com/partner-api-3.0 [S]; https://apis.io/apis/hawksoft/hawksoft-clients-api/ [S] |
| NowCerts (Momentum AMS) | NowCerts | Small agencies | Public help page and Postman collection; needs an agency login | Token from `/token` (OAuth2 password grant); OData-style lists `InsuredList()`, `PolicyList` with `$filter`, `$top`, `$skip`, `$orderby`; `Policy/Insert` upsert | https://nowcerts.freshdesk.com/en/support/solutions/articles/48000146941-nowcerts-rest-api-search-insureds [S]; https://api.nowcerts.com [S] |
| EZLynx, Acturis, comparative raters | EZLynx (Applied); Acturis | US personal-lines agencies; UK brokers | Nothing public found | Not verified | none found |
| IVANS Download / eServicing | IVANS (Applied) | Carriers pushing data to agency systems | Not an open API | Nightly batch files (ACORD AL3, some ACORD XML) dropped in the agency's mailbox: policy, claims, eDocs, messages, direct-bill commission statements; some carriers send a full policy image per transaction; download overwrites matching AMS fields | https://www.employers.com/insurance-agents/ivans-faq/ [S]; https://help.britecore.com/hc/en-us/articles/8724261727763-IVANS-setup [S] |

#### Shapes worth modelling

**Resources and key fields (from the FSC guide [O]).**
- *Policy*: `Name` (policy number), `PolicyName`, `PolicyType`, `LineOfBusiness`, `NameInsuredId`, `ProducerId`, `ProductId`, `ParentPolicyId`, `PriorPolicyId`, `OriginalPolicyId`, `UniversalPolicyNumber`, `ReferencePolicyNumber`, `EffectiveDate`, `ExpirationDate`, `OriginalEffectiveDate`, `CancellationDate`, `CancellationReason`, `CancellationReasonType`, `RenewalChannel`, `PremiumAmount`-family (`GrossWrittenPremium`, `StandardPremiumAmount`, `TermPremiumAmount`, `StandardFeeAmount`, `StandardTaxAmount`, `TotalSumInsured`), `PremiumFrequency`, `PaymentDueDate`, `PastDueAmount`, `CurrentDueAmount`, `PaidToDate`, `IsActive`, `Status`, `Substatus`, `SourceSystem`, `SourceSystemIdentifier`.
- *Coverage*: `CoverageName`, `CoverageCode`, `Category`, `CategoryGroup`, `LimitAmount`, `LimitPercentage`, `LimitRange`, `DeductibleAmount`, `PremiumAmount`, `EffectiveDate`, `ExpirationDate`, links to policy and to an insured asset.
- *Insured asset*: `AssetName`, `AssetCode`, `InsurancePolicyId`, `CustomerPropertyId`, `IsActive`, effective-from/to dates.
- *Policy participant*: `Role` (multi-select; examples owner, beneficiary, driver), `RelationshipToInsured`, `IsActiveParticipant`, effective dates.
- *Claim*: `Name` (claim number), `ClaimType`, `ClaimReason`, `ClaimReasonType`, `LossType`, `LossDate`, `InitiationDate`, `ReportDate`, `AssessmentDate`, `FinalizedDate`, `EstimatedAmount`, `ApprovedAmount`, `ActualAmount`, `Severity`, `FnolChannel`, `IsClosed`, `IsDrivable`, `IsInhabitable`, `IsAuthoritiesNotified`, `ReportNumber`, `ReportingAuthority`, `IncidentSite` (address), `PolicyNumberId`, `InsuredAssetId`, `CaseId`, `Status`, `FinancialAuthorityStatus`.
- *Claim item*: `Category`; *Claim participant*: `Roles` (multi-select; examples witness, victim, defendant, claimant), `IsInjured`, account/contact links.
- *Producer*: thin record linking an account/contact/internal user; *producer–policy assignment* is a junction; *producer commission*: `CommissionAmount`, `CommissionableAmount`, `PaymentDatetime`, `Status`, `Type`.

**Documented enumerations [O].** Channel (`FnolChannel`, `RenewalChannel`): Chatbot, Mobile, Phone, Web. `FinancialAuthorityStatus`: Authority Approved, Authority Denied, No Authority Pending, Pending Authority. `ClaimItem.Category`: Damaged Property, Involved Injury. `ProducerCommission.Status`: Disputed, Paid, Pending, Reversed. `ProducerCommission.Type`: Advance, Bonus, Chargeback, Commission, Contingent Commission. `PremiumPaymentType`: Advance, Arrears. `PremiumCalculationMethod`: Daily, Modal. `FundingType`: Fully Insured, Level Funded, Self Funded. Producer line of business (first values): Business Liability, Commercial Auto, Commercial Property.

**Important negative finding.** The guide does **not** enumerate values for `InsurancePolicy.Status`, `Substatus`, `PolicyType`, `Claim.Status`, `ClaimType` or `LossType`; they are unrestricted picklists configured per customer, with only example text ("home, auto, annuity, life"; "partial loss, repair, replacement"). Trailhead notes admins map status values to the inactive flag. A simulator is free to choose its own status lists here; do not present any as "the Salesforce values".

**Conventions.** Every record carries a source-system name plus source-system id (the CRM is a copy). Change events exist per object (`InsurancePolicyChangeEvent` from API 61.0, `ClaimChangeEvent` from 63.0, others 62.0) [O]. Query pagination: response gives total count, a `done` flag and an opaque next-page URL to call with no extra parameters [S]. From general knowledge, unverified [GK]: paths are `/services/data/vXX.X/sobjects/{Object}/{id}` and `/services/data/vXX.X/query?q=`; errors are a JSON **array** of `{message, errorCode, fields}`; auth is OAuth 2.0 bearer; API version is in the path with three releases a year; 18-character record ids.

**AMS download shape.** Nightly batch, full-image-per-transaction, keyed by carrier producer code mapped to an agency mailbox code, overwriting the agency's copy.

**Confidence: medium.** Object fields and enumerations read directly from the guide (via a mirror); REST conventions only partly confirmed by search snippets; AMS/portal products mostly gated and described from third-party catalogues.

---

### 2. Distribution and commissions

**What it does.** Tracks who may sell (licences per state and line, carrier appointments), who is paid what (commission plans, statements, chargebacks), and what delegated parties (MGAs, coverholders) have bound on the insurer's behalf, reported monthly as bordereaux.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| ProducerSync API | AgentSync | Carriers/MGAs syncing licence data | **Public docs and OpenAPI**; credentials on request | See below | https://developer.agentsync.io/producersync-api-quick-start-guide.md [O]; https://developer.agentsync.io/apis/producer-sync-api/versions/73929b36-7345-4da4-bd67-f8cea6ba3de4.md [O]; https://developer.agentsync.io/producersync-api-overview.md [O] |
| PDB and Gateway | NIPR | All US carriers (system of record for licences/appointments) | User guides public; gateway is subscriber-only | Transaction codes for appointment and termination; asynchronous processing; interactive terminations capped at 100 producers; state-specific termination reasons | https://nipr.com/sites/default/files/2020-04/PDB-User-Guide.pdf [S]; https://agentsync.io/blog/industry-news/carriers-seek-bulk-termination-solution-to-kansas-appointment-process-change [S] |
| Sircon | Vertafore | Carrier compliance teams | Gated | Not verified | https://help.vertafore.com/devportal/content/getstarted/gettingstarted.htm [S] |
| SAP Commissions | SAP | Large carriers | Docs served from the customer's tenant only | Tenant-hosted `api/v2` (participants, positions, payments) per community posts | https://blogs.sap.com/2020/05/06/sap-commissions-rest-api-part-3-api-documentation/ [S] |
| Xactly Connect | Xactly | Sales-comp teams | Help-centre reference public | REST under `/api/connect/v1/`, OAuth token, RSQL filter in a `ql` parameter; legacy SOAP | https://helpcenter.xactlycorp.com/?p=6166 [S] |
| Varicent; Majesco/Guidewire commission modules | Varicent; Majesco; Guidewire | Carriers | Nothing public found | Not verified | none found |
| Delegated Data Manager (formerly DA SATS); Coverholder Reporting Standards v5.2 | Lloyd's | Coverholders, managing agents | Standards and procedures public; platform gated | Premium and claims bordereaux submitted per binding authority; core standard covers regulatory, tax, premium and claims data | https://www.lloyds.com/conducting-business/delegated-authorities/compliance-and-operations/reporting-standards [S]; https://www.lloyds.com/conducting-business/delegated-data-manager/faqs [S] |

#### Shapes worth modelling (from the AgentSync spec, v2.86.10 [O])

- **Identifier.** National producer number: numeric string, up to 10 digits, no leading zeros; primary key on every endpoint. Carriers identified by a 5-digit company code and FEIN.
- **Resources.** Entity (`type`: `INDIVIDUAL` | `FIRM`; names, `dateOfBirth`, `stateDomicile`, `noLicenses`), License (`forState`, `licenseNum`, `licenseClass`, `licenseClassCode`, `originalIssueDate`, `expirationDate`, `residencyStatus` R/NR, `active`, `renewalPeriods`), Line of authority (child of licence: `loa`, `loaCode`, `issueDate`, `status`, `statusReason`, `statusReasonDate`, CE fields), Appointment (`forState`, `companyName`, `coCode`, `feinId`, `loa`, `status`, `statusReasonDate`, `terminationReason`, `renewalDate`, `agencyName`, `countyCode`), Regulatory action (`actionDate`, `effectiveDate`, `fileRef`, `penaltyFineForfeiture`, `lengthOfOrder`, child values typed `REASON` | `ORIGIN` | `DISPOSITION`), Address (`BUSINESS` | `MAILING` | `RESIDENCE`), Contact info, Other names (`ALIAS` | `FIRM_BRANCH` | `PREVIOUS`).
- **Statuses.** LOA `status`: `Active`, `Cancelled`, `Inactive`. Appointment filter: `APPOINTED`, `TERMINATED`. CE compliance: `EXEMPT`, `IN COMPLIANCE`, `N/A`, `NOT IN COMPLIANCE`. Renewal type: `RENEWAL_REQUIRED`, `PERPETUAL`, `NO_RENEWAL_INFORMATION_AVAILABLE`. Subscription job: `SUCCEEDED` | `FAILED`.
- **Endpoints.** `GET /v2/licenses`, `/v2/appointments`, `/v2/entities`, `/v2/regulatoryActions`, `/v2/addresses`, plus `/v2/entities/{npn}/…` and `/v1/{resource}/{id}`. Subscription list managed with `GET/PUT/POST/DELETE /v1/accounts/subscriptions` (PUT appends, POST replaces, both asynchronous and return a `job_id`; DELETE returns 202) and `/status/{jobId}[/details]`.
- **Filters.** `npns`, `states`, `coCodes`, `status`, `active`, `loaCodes`, `updatedSince` (date), `includeDeleted` (default true; soft-delete flag `niprDeleted`).
- **Pagination.** `size` (default 250, max 1,000) plus `continuationToken`; items under `embedded.<resource>`, follow `links.next.href` until absent.
- **Errors.** `{timestamp, status, error, message, path}` for 400/404/500; `{message}` for 401/429; problem-style `{type, status, detail, instance}` for 405/415.
- **Auth and limits.** OAuth2 client credentials, 60-minute bearer token; 300 requests/min (token endpoint 200/min); headers `ratelimit-limit`, `ratelimit-remaining`, `ratelimit-reset`.
- **Events.** Daily `producersync.updates_available` (single signal with `data.runDate`, used as next `updatedSince`), `producersync.npn.activated`, `producersync.npn.deactivated`. Data is next-day, not real-time.
- **Versioning.** Path version; v1 collection endpoints deprecated October 2025 in favour of v2.
- **Commissions.** Only verified shape is the CRM commission record in section 1 (status Disputed/Paid/Pending/Reversed; type Advance/Bonus/Chargeback/Commission/Contingent Commission). Commission plan, statement and statement-line structures are [GK].
- **Bordereaux.** Monthly premium and claims files per binding agreement against a versioned field standard; field lists not retrieved.

**Confidence: high** for licensing/appointments (OpenAPI read directly); **low** for commission engines and delegated-authority tools (gated or not found).

---

### 3. Document generation, correspondence and customer communications

**What it does.** Turns policy/claim data plus templates into documents (declarations, notices, letters), delivers them by print, email, SMS or portal, captures e-signatures and delivery outcomes, and archives the result.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| eSignature REST API | Docusign | Carriers and agents for applications, proofs of loss, releases | **Public** | See below | https://developers.docusign.com/docs/esign-rest-api/esign101/concepts/envelopes/status-codes/ [O]; https://developers.docusign.com/docs/esign-rest-api/reference/envelopes/envelopes/create/ [O]; https://developers.docusign.com/platform/webhooks/connect/ [O]; https://developers.docusign.com/platform/webhooks/connect/event-triggers/ [O]; https://developers.docusign.com/platform/webhooks/connect/hmac/ [O] |
| Programmable Messaging | Twilio | SMS notices, reminders | **Public** | See below | https://www.twilio.com/docs/messaging/api/message-resource [O] |
| Event Webhook | Twilio SendGrid | Email delivery tracking | **Public** | See below | https://www.twilio.com/docs/sendgrid/for-developers/tracking-events/event [O] |
| SmartCOMM | Smart Communications | Carrier correspondence teams | Versioned knowledge hub appears public | Job-based: submit job, list generated outputs for a job id, then fetch each binary from its resource location; 401 on bad token | https://knowledgehub.smartcommunications.com/v15/reference/generate-output-15 [S] |
| AEM Forms Communications | Adobe | Carriers on Adobe stack | **Public** | Synchronous single-document call vs asynchronous batch under `/adobe/forms/batch/output/config` (create config, start execution, poll execution status); JWT or OAuth server-to-server | https://experienceleague.adobe.com/en/docs/experience-manager-cloud-service/content/forms/using-communications/aem-forms-cloud-service-communications-batch-processing [S]; https://developer.adobe.com/experience-manager-forms-cloud-service-developer-reference/api/output-sync [S] |
| Alfresco Content Services | Hyland | Document archive | **Public** | `skipCount`/`maxItems` (default 100); `list.pagination` {`count`, `hasMoreItems`, `skipCount`, `maxItems`, sometimes `totalItems`} with `entries` array | https://support.hyland.com/r/Alfresco/Alfresco-Content-Services/23.4/Alfresco-Content-Services/Develop/REST-API-Guide/Things-to-Know-Before-You-Start/Skipping-Result-Items [S] |
| OnBase | Hyland | Claims/underwriting file archive | Gated (community account) | Not verified | https://support.hyland.com/r/OnBase/Technical-Requirements-Overview-for-New-Installations-and-Upgrades/Foundation-24.1/Technical-Requirements-Overview-for-New-Installations-and-Upgrades/Part-9-API-Support/API-Support-Overview [S] |
| Inspire; Exstream; Messagepoint | Quadient; OpenText; Messagepoint | Large carriers (batch print) | Nothing public found | Not verified | none found |

#### Shapes worth modelling

**Signature package ("envelope") [O].** `POST /v2.1/accounts/{accountId}/envelopes` with `emailSubject` (max 100 chars, over-length is an error), `documents[]`, `recipients` grouped by type (`signers`, `carbonCopies`), `templateId`/`templateRoles`, `status` (`created` = draft, `sent` = send now), optional per-envelope `eventNotification`. Response: `envelopeId`, `status`, `statusDateTime`, `uri`. Envelope status: `created`, `sent`, `delivered` (all recipients viewed; not email delivery), `signed` (brief), `completed`, `declined`, `voided` (cancelled or expired, with void reason), `correct` (paused for correction), `template`; legacy `deleted`, `timedout`. Error body `{errorCode, message}`. OAuth 2.0 bearer (JWT or auth-code grant); separate demo and production hosts; version in path.
**Signature events [O].** `envelope-sent|delivered|completed|declined|voided|created|resent|corrected|purge|deleted|discard|removed|reminder-sent`; `recipient-sent|delivered|completed|declined|authenticationfailed|autoresponded|resent|delegate|reassign|finish-later`. HMAC-SHA256 of raw body in `X-Docusign-Signature-1..n`. Retries back off 5, 10, 20, 40 min, 1 h, 2 h, 1 day, then daily for 15 days.

**SMS message [O].** `POST /2010-04-01/Accounts/{AccountSid}/Messages.json`; ids are a 2-letter prefix + 32 hex (`SM…`, `MM…`, account `AC…`). Fields `sid`, `from`, `to`, `body`, `num_segments`, `direction`, `status`, `error_code`, `error_message`, `price`, `date_created`, `date_sent`. Status: `queued`, `accepted`, `scheduled`, `sending`, `sent`, `delivered`, `undelivered`, `failed`, `canceled`, `read`, inbound `receiving`/`received`. Direction: `inbound`, `outbound-api`, `outbound-call`, `outbound-reply`. Lists return `page`, `page_size`, `next_page_uri`, `previous_page_uri`. Status callback is a form POST carrying `MessageStatus` and `ErrorCode`; dated API version in the path.

**Email events [O].** Delivery: `processed`, `dropped`, `delivered`, `deferred`, `bounce` (`type` = `bounce` hard or `blocked` soft). Engagement: `open`, `click`, `spamreport`, `unsubscribe`, `group_unsubscribe`, `group_resubscribe`. Payload: `email`, `timestamp`, `event`, `sg_event_id` (dedupe key), `sg_message_id`, `reason`, `status` (X.Y.Z), `bounce_classification` (Invalid Address, Technical, Content, Reputation, Frequency/Volume, Mailbox Unavailable, Unclassified).

**Generation.** Two modes: on-demand (synchronous, one document) and batch (configuration, execution, status polling, outputs fetched from storage locations). Template, communication request, delivery channel, e-delivery consent, returned-mail handling and archive retention are [GK]; no public vendor source read.

**Confidence: high** for e-signature, SMS and email events; **low** for document-composition engines.

---

### 4. Fraud detection and special investigations

**What it does.** Scores claims (and applications) for fraud at first notice and on each update, raises alerts with reasons, shows links between parties, routes referrals to the special investigations unit (SIU), manages cases and feeds industry databases and regulators.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| ISO ClaimSearch; Claim Scoring (formerly ClaimDirector) | Verisk | Nearly all US P&C claims units | Not public | Carrier submits claim at FNOL and on updates; receives match report of prior claims and a refreshed score. Score 0-999 (higher = more fraud characteristics); sample shows summary score, up to 25 scored prior claims each with claim id, loss date, loss type and match reason (name, address); rules and reason codes; integration by API or S3/SFTP | https://www.verisk.com/siteassets/media/blog/claimdirector-sample-report.pdf [S]; https://www.verisk.com/company/newsroom/iso-introduces-claims-scoring-system-to-expedite-claims-processing-and-fraud-identification [S]; https://www.verisk.com/4a07c3/contentassets/81154fd3c7b04013a263df681c3e3e01/fight-claims-fraud-with-advanced-analytics.pdf [S] |
| Fraud Decisioning for Claims (was Detection and Investigation for Insurance) | SAS | Large carriers' SIU | Marketing only | Claims scored at submission and rescored at each stage; alerts consolidated per individual, prioritised and routed; network view | https://www.sas.com/en_us/software/detection-investigation-for-insurance.html [S] |
| Shift Claims Fraud; FRISS | Shift Technology; FRISS | Carriers, increasingly mid-size | Not public | Scores/flags returned to the claims system by API or batch; score comes with a breakdown of contributing factors (third-party descriptions) | https://insuranceaitools.com/guides/friss-vs-shift-technology/ [S] |
| NICB | NICB (US industry body) | SIU; law enforcement | Not public | Case-principal lists feed scoring; law-enforcement access to the claims database is authorised by NICB | https://www.verisk.com/insurance/products/claimsearch/ [S] |
| National Fraud Database; IFB register; CUE | Cifas; Insurance Fraud Bureau; MIB (UK) | UK insurers | Not public | Member filings must be evidence-backed ("four pillars" standard of proof); case types include identity fraud, false application, misuse of facility, insurance fraud | https://www.cifas.org.uk/fraud-prevention-community/member-benefits/data/nfd [S] |
| Quantexa; NetReveal; LexisNexis fraud tools | Quantexa; BAE Systems (as named in the brief); LexisNexis | Large carriers | Nothing found | Not verified | none found |

#### Shapes worth modelling

No fraud vendor publishes an API reference, so only the following is source-backed: (a) a numeric score on a fixed 0-999 range, re-issued whenever the claim changes; (b) a list of triggered rules/reason codes; (c) a match report of prior claims capped at 25, each with claim id, loss date, loss type and the attribute that matched; (d) flags from advisory lists; (e) alerts grouped per person, prioritised and routed; (f) evidence standard required before filing to a shared fraud database.

Everything else is [GK], unverified: alert status (new, in review, referred, dismissed), referral (accepted, declined), case (open, under investigation, closed), outcome (confirmed fraud, suspected, no fraud, withdrawn), savings amount, and regulator reporting with state deadlines.

**Confidence: low.** All gated; facts come from marketing pages and a sample report seen only as search snippets.

---

### 5. Third-party data services

**What it does.** External lookups that enrich quotes, claims and payments: vehicle and driver facts, property attributes, scores, medical evidence, weather, sanctions/identity checks, address validation and outbound payments.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| vPIC | NHTSA (US gov) | Quote/claims VIN decode | **Public, no key** | See below | https://vpic.nhtsa.dot.gov/api/ [O]; live call https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/5UXWX7C5*BA?format=json [O] |
| Vehicle Enquiry Service | DVLA (UK gov) | UK motor quote/claims | **Public docs + OpenAPI 1.2.1**; key on application | See below | https://developer-portal.driver-vehicle-licensing.api.gov.uk/apis/vehicle-enquiry-service/vehicle-enquiry-service-description.html [O]; https://developer-portal.driver-vehicle-licensing.api.gov.uk/apis/vehicle-enquiry-service/v1.2.1-vehicle-enquiry-service.json [O] |
| api.weather.gov | NOAA/NWS | Claims weather checks, cat alerts | **Public, no key** | See below | https://www.weather.gov/documentation/services-web-api [O]; https://api.weather.gov/openapi.json [O] |
| Sanctions List Service | OFAC (US Treasury) | Payment/claimant screening | **Public files**; API doc is a .docx not readable here | Files at `…/api/PublicationPreview/exports/{FILE}`: `SDN.XML`, `SDN_ENHANCED.XML`, `SDN_ADVANCED.XML`, zipped variants, consolidated (non-SDN) equivalents, XSDs; latest delta at `/changes/latest` | https://sanctionslist.ofac.treas.gov/Home/static/index.html [O]; https://ofac.treasury.gov/sanctions-list-service [O]; https://sanctionslist.ofac.treas.gov/Home/static/sdn.html [S] |
| UK Sanctions List | FCDO/OFSI | UK screening | Public files | OFSI consolidated list closed 28 Jan 2026; UK Sanctions List is sole source; ODT, ODS, XML (with XSD), HTML, CSV, TXT, PDF | https://www.gov.uk/guidance/format-guide-for-the-uk-sanctions-list [S]; https://www.gov.uk/government/publications/financial-sanctions-consolidated-list-of-targets [S] |
| EU Financial Sanctions Files | European Commission | EU screening | Files public after free account | XML, CSV, PDF; robot download URL with token | https://www.opensanctions.org/datasets/eu_fsf [S] |
| ComplyAdvantage API | ComplyAdvantage | Sanctions/PEP/adverse-media screening | **Public** | See below | https://docs.complyadvantage.com/api-docs/ [O] |
| World-Check One API | LSEG | Sanctions/PEP screening | Quick start public; credentials contractual | Base `https://api.risk.lseg.com/screening/v3/`; OAuth2 token (`POST /auth/oauth2/v1/token`) or HMAC-signed requests; `GET /groups`, `GET /references/case-template`, `POST /cases?screen=SYNC|ASYNC`; `caseId` (client) vs `caseSystemId` (system); results carry `matchStrength` and a `resolution` object | https://developers.lseg.com/en/api-catalog/customer-and-third-party-screening/world-check-one-api/quick-start [O]; https://community.developers.lseg.com/discussion/54305/wc1-api-perform-synchronous-screening-resolution-matchstrength-keywords [S] |
| Identity verification API v3.6 | Entrust (formerly Onfido) | Digital onboarding, claimant ID | **Public** | See below | https://documentation.identity.entrust.com/api/latest/ [O] |
| Identity verification | Trulioo | Electronic identity checks | **Public** | `Record.RecordStatus`: `match` | `nomatch`; per data source field `Status`: `match`, `nomatch`, `missing`, `censored`; `TransactionID` and `TransactionRecordID`; errors `{Code, Message}` (e.g. `1001` missing field, `1005` missing consent); paths `/v3/verifications/verify` and `/v3/verifications/transactionrecord/{id}` inferred from link slugs | https://developer.trulioo.com/reference/understanding-a-verify-response [O] |
| Socure; Jumio | Socure; Jumio | Identity/fraud decisioning | Public help sites | Socure decisions `ACCEPT`, `REVIEW`, `REJECT` with reason codes per enrichment; Jumio `PASSED` (0-30), `WARNING` (31-70), `REJECTED` (71-100), `NOT_EXECUTED` | https://help.socure.com/riskos/docs/reason-codes [S]; https://docs.jumio.com/production/Content/References/Risk Score Calculations.htm [S] |
| Payments API | Stripe | Claim payouts, premium collection | **Public** | See below | https://docs.stripe.com/api/errors [O]; https://docs.stripe.com/api/pagination [O]; https://docs.stripe.com/api/payouts/object [O]; https://docs.stripe.com/api/v2/money-management/outbound-payments/object [O] |
| ClaimsPay; VPay | One Inc; Optum | Claim disbursement | Gated (access code) / nothing found | API and flat-file integration | https://www.oneinc.com/developers [S] |
| US Street Address API | Smarty | Address validation at quote | **Public** | See below | https://www.smarty.com/docs/cloud/us-street-api [O] |
| Address Capture | Loqate | Type-ahead address entry | **Public** | See below | https://docs.loqate.com/api-reference/address-capture/find.md [O] |
| Developer portal (Property, Spatial, weather verification) | Cotality (formerly CoreLogic) | Property underwriting, hail/wind verification | Partly public | Property records keyed by a stable property id; hail, wind, lightning event API | https://develop.cotality.com/getting-started/overview [S] |
| OS Places API; EPC search API | Ordnance Survey; UK gov | UK property lookup | **Public**, key required | `https://api.os.uk/search/places/v1` with `GET /postcode`, `GET /uprn`, `key` parameter; EPC `…/api/v1/domestic/search` | https://docs.os.uk/os-apis/accessing-os-apis/os-places-api/technical-specification [S]; https://www.api.gov.uk/mhclg/energy-performance-certificates-domestic-buildings-search-api/ [S] |
| Weather API v4 | Tomorrow.io | Parametric/claims weather | **Public** | `https://api.tomorrow.io/v4`, `apikey` parameter; `/weather/realtime`, `/weather/forecast`, `/timelines`, `/historical` | https://docs.tomorrow.io/reference/api-authentication [S] |
| Health Intelligence Platform | Human API | Life underwriting medical records | Public reference | Order types (complete medical record, no-contact, APS only, EHR only); order statuses shown to producers; webhook delivers JSON array of events; cancellation only via support | https://reference.humanapi.co/docs/submitting-orders [S]; https://reference.humanapi.co/docs/order-summary-notification [S] |
| C.L.U.E. Auto | LexisNexis | Underwriting loss history | Not public | Up to 7 years of claims; returns policyholder/operator, policy type, claim/coverage type, amounts paid, claim date, optional fault indicator | https://risk.lexisnexis.com/products/clue-auto [S] |
| CCC ONE; Audatex; Mitchell; CARFAX | CCC; Solera; Mitchell; CARFAX | Auto estimating, history | Gated (CCC needs CIECA membership); Mitchell none found | Estimate/assignment messaging on the CIECA BMS standard | https://apis.io/apis/ccc-intelligent-solutions/ccc-secure-share-api/ [S] |
| askMID / Navigate | MIB (UK) | Insured-vehicle checks | Gated (approval) | Policy data held 7 years | https://mib.org.uk/managing-insurance-data/navigate/faqs/ [S] |
| Cat models | Moody's RMS; Verisk | Cat modelling teams | Gated (tenant sign-in) | Not verified | https://developer.rms.com/ [O] |
| Credit bureaus | Experian, Equifax, TransUnion | Insurance scoring | Portals need registration | Not verified | https://developer.equifax.com/node/121046 [S] |

Not found or not verified at all: 360Value/Xactware, e2Value, Cape Analytics, Nearmap, HazardHub, ZestyAI, LexisNexis Attract, MVR providers, IntelliScript API, ExamOne, MIB (medical) API, Dow Jones Risk & Compliance, DVSA MOT history API, ABI/Thatcham group data.

#### Shapes worth modelling

**VIN decode [O].** `GET /api/vehicles/DecodeVinValues/{vin}?format=json&modelyear=`; formats json/xml/csv; partial VINs with `*`; batch POST up to 50 VINs. Envelope `{Count, Message, SearchCriteria, Results[]}`. Always HTTP 200 with an in-body `ErrorCode`/`ErrorText` (observed `6 - Incomplete VIN`); flat result of ~150 string fields (`Make`, `Model`, `ModelYear`, `Trim`, `VehicleType`, `BodyClass`, `Doors`, `DriveType`, `FuelTypePrimary`, `EngineCylinders`, `GVWR`, `PlantCountry`); empty string means "no data held". Reference lists paged with `page`. No auth; automated rate control.

**Registration lookup [O].** `POST /vehicle-enquiry/v1/vehicles` body `{"registrationNumber":"…"}` (no spaces); header `x-api-key`, optional `X-Correlation-Id`. Response fields: `registrationNumber`, `make`, `colour`, `fuelType`, `engineCapacity`, `co2Emissions`, `yearOfManufacture`, `monthOfFirstRegistration`, `taxStatus`, `taxDueDate`, `motStatus`, `motExpiryDate`, `markedForExport`, `typeApproval`, `wheelPlan`, `revenueWeight`, `euroStatus`, `dateOfLastV5CIssued`. `taxStatus`: `Taxed`, `Untaxed`, `SORN`, `Not Taxed for on Road Use`. `motStatus`: `Valid`, `Not valid`, `No details held by DVLA`, `No results returned`. Errors `{errors:[{status, code, title, detail}]}` on 400/404/500/503; 429 above the default 2 requests/sec; separate test host with magic test registrations.

**Weather [O].** Base `https://api.weather.gov`; mandatory identifying `User-Agent`; content negotiation (GeoJSON default, JSON-LD, CAP XML). Two-step forecast: `/points/{lat},{lon}` then `/gridpoints/{office}/{x},{y}/forecast[/hourly]`. Alerts: `/alerts`, `/alerts/active`, `/alerts/active/area/{area}`, `/alerts/active/zone/{zoneId}`, `/alerts/{id}`. Alert enums: status `Actual|Exercise|System|Test|Draft`; messageType `Alert|Update|Cancel|Ack|Error`; severity `Extreme|Severe|Moderate|Minor|Unknown`; certainty `Observed|Likely|Possible|Unlikely|Unknown`; urgency `Immediate|Expected|Future|Past|Unknown`; response `Shelter|Evacuate|Prepare|Execute|Avoid|Monitor|Assess|AllClear|None`. Pagination: `limit` (1-500), `cursor`, response `pagination.next` URL. Errors `application/problem+json` with `type, title, status, detail, instance, correlationId`; headers `X-Correlation-Id`, `X-Request-Id`, `X-Server-Id`. Rate limit undisclosed; retry after about 5 seconds. Spec version 3.12.2.

**Sanctions/PEP screening [O].** Regional hosts; header `Authorization: Token <key>`. `POST /searches` with `search_term` (string or name object), `fuzziness` 0.0-1.0, `filters.types`, `filters.entity_type`, `client_ref`, `exact_match`, `tags`; a search doubles as a case (`GET/PATCH /searches/{id}`, `/details`, `/comments`, `/certificate`, `/monitors`, `/monitor/differences`, `/monitor/acknowledge`). `match_status`: `no_match`, `false_positive`, `potential_match`, `true_positive`, `unknown`, `true_positive_approve`, `true_positive_reject`. `risk_level`: `low`, `medium`, `high`, `unknown`. Entity types: `person`, `company`, `organisation`, `vessel`, `aircraft`. List types: `sanction`, `warning`, `pep`, `pep-class-1..4`, `adverse-media` plus `-financial-crime`, `-violent-crime`, `-sexual-crime`, `-terrorism`, `-general`. Envelope `{status:"success", content:{…}}` or `{code, message, status:"failure"}`; 429 has an empty body; 600 calls/min. Pagination `limit`/`offset` (max 100) or `page`/`per_page` with `links.next`. Webhooks `match_status_updated`, `search_status_updated` (with `changes.before/after`), `monitored_search_updated` (`new`, `updated`, `removed` entity ids, `is_suspended`); all events go to all URLs; security by HTTPS plus source-IP allow-list. No version in path.

**Identity verification [O].** Regional hosts, version in path (`/v3.6/`). Header `Authorization: Token token=<key>`; key prefixes mark live vs sandbox. Resources: applicants, documents (multipart), live photos, workflow runs, tasks, checks, reports, webhooks. Workflow run status: `awaiting_input`, `awaiting_client_input`, `processing`, `abandoned`, `error`, `approved`, `review`, `declined`. Report result `clear` | `consider`; document sub-result `clear`, `rejected`, `suspected`, `caution`. Check status `in_progress`, `awaiting_applicant`, `complete`, `withdrawn`, `paused`, `reopened` (search snippet only [S]). Errors `{error:{type, message, fields}}` with types such as `validation_error` (422), `resource_not_found`, `authorization_error`, `rate_limit`. Pagination `page`/`per_page` (20 default, 500 max), `Link` header and `X-Total-Count`. 400 requests/min live. Webhook events `workflow_run.completed`, `workflow_task.started|completed`, `check.started|reopened|withdrawn|completed`, `report.withdrawn|resumed|cancelled|awaiting_approval|completed`, `watchlist_monitor.matches_updated`; `X-SHA2-Signature` HMAC-SHA256 of raw body; 5 retries (30 s, 2 min, 15 min, 2 h, 10 h); at-least-once, unordered.

**Payments [O].** Prefixed ids (`po_`, `obp_`, `ba_`, `txn_`); amounts in minor units; `livemode` flag; `metadata` map. Bank payout status `pending`, `in_transit`, `paid`, `failed`, `canceled` (a `paid` payout can later become `failed`); `method` `standard` | `instant`; `type` `bank_account` | `card`; `failure_code`. Payment to a third-party recipient: `processing`, `posted`, `failed`, `returned`, `canceled`, with `cancelable`, `expected_arrival_date`, `status_details`, `status_transitions`, `trace_id`; held-for-review stays `processing` with a reason. Errors `{type, code, message, param, doc_url, request_log_url}`; types `api_error`, `card_error`, `idempotency_error`, `invalid_request_error`; 402 = valid request that failed, 409 = idempotency conflict. Lists `{object:"list", data, has_more, url}` with `limit` (1-100, default 10), `starting_after`, `ending_before`. Secret key as Basic-auth username.

**Address [O].** US validation: `GET/POST /street-address` with id+token query parameters; up to 100 addresses per POST; output `delivery_line_1`, `last_line`, `components`, `metadata` (`county_fips`, `latitude`, `longitude`, `precision`, `rdi`), `analysis.dpv_match_code` `Y`/`S`/`D`/`N`; empty array when no match; 401/402/422/429. Type-ahead: `Find` (`Key`, `Text`, `Container`, `Countries`, `Limit` default 10) returns `Items[]` of `{Id, Type, Text, Highlight, Description}` with `Type` in `Address`, `Container`, `Postcode`, `Street`, `BuildingName`, `Building`; drill down by passing a non-address `Id` as `Container`, then `Retrieve` the final `Id`. Errors reuse `Items` with `{Error, Description, Cause, Resolution}`; version in the path.

**Cross-cutting patterns.** (1) Lookups returning HTTP 200 with an in-body result code. (2) Two-step lookups (resolve location/candidate, then fetch detail). (3) Async order/job then webhook or poll. (4) Screening hit states separate from case risk level, with ongoing monitoring deltas. (5) Sandbox vs live split by host or key prefix. (6) Sanctions lists as full files plus delta files.

**Confidence: high** for the eleven APIs read directly (VIN, registration, weather, screening, identity, payments, address, Trulioo response); **medium** for LSEG and OFAC (overview read, detailed schema not); **low** for property, credit, medical, estimating and cat-model vendors (gated or not found).

## D. Reinsurance, actuarial, finance, regulatory reporting and data

Researched 2026-12-16 from public sources only. Source marks: **[O]** = page opened and read in this session; **[S]** = URL returned by a web search and used from the result snippet only (not opened, or opening failed); **[GK]** = from general knowledge, unverified. Vendor text is paraphrased; field names, paths and enum values are quoted as facts.

---

### 1. Reinsurance administration

**What it does.** A reinsurance administration system holds the insurer's outward (ceded) contracts, works out which share of each premium and claim belongs to which reinsurer, produces the periodic accounts and bordereaux, chases recoveries and tracks reinsurer credit and collateral. Reinsurers run the mirror image (assumed business, retrocession). In the London market much of the accounting and claims agreement runs through a shared bureau; elsewhere counterparties exchange ACORD GRLC messages directly or through a hub.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| SICS, now Assure Reinsurance (plus Assure Cede) | DXC | Reinsurers and large cedents, life and P&C; vendor cites 130+ customers in ~40 countries | No public reference; vendor mentions an "API framework" only | Not documented publicly. Exchanges ACORD GRLC accounting and claims messages via ACORD's ADEPT hub (2023 integration) | [O] https://dxc.com/us/en/services/insurance-bpaas-and-bpo/dxc-insurance-software/dxc-assure-reinsurance ; [S] https://acord.org/news-detail/2023/02/22/dxc-technology-s-sics-solution-integrates-adept-to-enable-efficient-data-exchange-for-reinsurers ; [S] https://celent.com/vendormatch/discovery/solutions/977390489 |
| ReinsurancePro / ReinsuranceMaster | Sapiens | P&C carriers (ceded, assumed, retro); US mid-size carriers for Schedule F | No | Marketing describes "direct interfaces with core systems"; no API reference. ReinsuranceMaster only seen as a name in a Celent reprint | [O] https://sapiens.com/us/reinsurance/reinsurancepro/ ; [S] https://sapiens.com/wp-content/uploads/2023/07/Ceded-Reinsurance-2023-Solutionscape-Sapiens-Reprint-1.pdf |
| Reinsurance Management (in PolicyCenter/ClaimCenter) | Guidewire | Guidewire carriers wanting ceding inside the core suite; separately licensed | Concept docs public (10.x mirror); cloud REST docs public for the suite generally | Programs of treaties attach to each policy risk; facultative agreements cover what treaties do not; proportional shares exported to claims | [S] https://gwwars.s3.us-east-2.amazonaws.com/pc1012docs/10.x/active/app/pc/topics/c_ya1079736.html (fetch returned 403); [O] https://docs.guidewire.com/glossary/business-terms.html |
| FS-RI (S/4HANA Insurance for reinsurance management) | SAP (with msg) | Large reinsurers and group cedents on SAP | No FS-RI API reference found | Covers treaty and facultative, proportional and non-proportional, ceded and assumed; integrates to claims through a reinsurance interface | [S] https://help.sap.com/doc/82e6a7cbbd87462e8b7ec8b900ef83d1/7.0/en-US/Release_Notes_SAP_Reinsurance_Management_70E.PDF ; [S] https://www.msg.group/en/solutions/sap/reinsurance-management/ |
| WebXL, now Prima XL | Prima Solutions (merged with Effisoft, Dec 2018) | Insurers, reinsurers, brokers; European base | No | Cloud; treaty and facultative; multi-currency, multi-GAAP | [S] https://www.reinsurancene.ws/prima-solutions-effisoft-enhances-webxl-reinsurance-software/ ; [S] https://www.sourceforge.net/software/product/Prima-XL |
| synergy2 | Eurobase | Captives and smaller reinsurers (press names VW's captive, Sapphire Re, Himalayan Re) | No | Web-based, full lifecycle incl. reinsurance module | [S] https://iireporter.com/sapphire-re-selects-eurobases-synergy2-reinsurance-platform/ ; [S] https://www.celent.com/solutions/528563719 |
| Supercede | Supercede | Cedents, brokers, reinsurers for treaty placement data | No (third-party profile says closed B2B SaaS) | Exchanged treaty contract data via ACORD ADEPT API in 2022 | [S] https://apis.io/providers/supercede/ ; [S] https://acord.org/news-detail/2022/12/09/supercede-successfully-connects-with-adept-treaty-contract-data-exchange-to-eliminate-manual-rekeying-of-reinsurance-data |
| Broker platforms (Howden Re/TigerRisk, Aon, Guy Carpenter) | Brokers | Cedents placing through a broker | Not researched in depth; no public APIs found | Aon's 2015 deck shows broker ledger entries generating TA/CM/FA messages automatically | [O] https://www.advisenltd.com/wp-content/uploads/2015/04/e-accounting-ruschlikon-whats-in-a-name-tom-neff-aon-slides-2015-03-24.pdf |
| London market bureau (Velonetic, formerly XIS/XCS) | JV of Lloyd's, IUA, DXC | All Lloyd's and company-market carriers and brokers | Message specs public as PDFs (EDI); no REST API found | Central premium/claims processing; CLASS claims system keyed by UCR + TR; Lloyd's has stepped back from Blueprint Two toward incremental modernisation | [S] https://www.clydeco.com/en/insights/2026/09/new-velonetic-central-services-agreement ; [S] https://www.lloyds.com/blueprint-two ; [O] https://assets.lloyds.com/media/7d7db760-5388-4b38-8ee4-f14f24e0a15a/LIMCLM_(CLMLLB)_Carrier_Claim_Notification_Lloyd%27s_March_2023.pdf |
| ACORD GRLC messages / Ruschlikon | ACORD | Global reinsurers, big three brokers, large cedents | Standards are ACORD member assets; overview public | EBOT (technical and financial account), ECOT (claim movement), acknowledgements; XML now, JSON in Gen 2.0 (2025) | [S] https://www.acord.org/standards-architecture/acord-data-standards/Global_Reinsurance_Data_Standards/grlc-faqs (403 on open); [S] https://acord.org/news-detail/2025/04/10/acord-launches-grlc-generation-2.0-data-standards-to-support-digitalization-throughout-global-(re)insurance-industry ; [O] Aon deck above |

#### Shapes worth modelling

- **Contract hierarchy.** Program (one per period and class) contains treaties; a treaty has sections or layers; each layer has participants (reinsurer, signed share %, optionally via broker). Facultative contracts attach to a single policy risk. Guidewire's rule: each qualifying policy risk attaches to exactly one active program, and all that program's treaties attach to the risk ([S] gwwars page).
- **Types.** Proportional: quota share (fixed cession %), surplus (lines above retention). Non-proportional: per-risk XL, per-occurrence/cat XL, aggregate stop loss. Fields: `retention` or `attachmentPoint`, `limit`, `cededShare`, `aggregateLimit`, `aggregateDeductible`, `reinstatements` (count, each with premium % and pro-rata basis), `inceptionDate`, `expiryDate`, `basis` (risks attaching / losses occurring), `currency`, `brokerage %`, `cedingCommission %`. Reinstatement premium is typically original layer premium x (loss paid / limit) x agreed % (and x time remaining if pro rata to time) [GK].
- **Message set (Ruschlikon/GRLC), from the Aon deck [O].** Technical Account (TA) establishes the debt; Financial Account (FA) carries payment details for TAs already accepted; Claim Movement (CM) reports new or updated individual claim details; Bordereau (BRD) lists premium or claim line items; Acknowledgement (ACK) confirms receipt or raises or answers a query; supporting documents travel via DRI. The receiver can **Accept, Query or Reject** each message. Acknowledgement levels: gateway receipt (PostRs), **L3** technical acknowledgement (acceptance, query or rejection by the back-office system), **L4** business acknowledgement (acceptance or query; may signify agreement).
- **A useful lifecycle.** cession booked -> TA issued -> ACK (accepted | queried | rejected) -> FA/settlement -> cash matched. Claim side: CM (notification, reserve change, payment request) -> ACK -> claim TA -> FA. Large losses trigger a **cash call** (immediate payment request above an agreed threshold) outside the periodic account [GK]. Suggested statuses: `draft, bound, in_force, expired, commuted` for contracts; `issued, acknowledged, queried, rejected, agreed, settled` for accounts; `notified, reserved, billed, collected, disputed, written_off` for recoveries [GK naming].
- **London identifiers.** **UMR**: starts with `B`, then the Lloyd's broker number, then broker-chosen characters; no spaces, hyphens or slashes; one UMR per contract even when several broker codes are involved (Lloyd's bulletin Y5364 [O] https://assets.lloyds.com/media/5c0bc72a-97b4-4ed7-b6a3-a76e78f07092/Y5364-Operational-Guidance-for-UMRs-and-Broker-Codes-on-MRCs-as-a-result-of-EIOPAs-Recommendation-9.pdf). A vendor help page gives 4-digit broker number, up to 12 further alphanumerics, max 17, example `B0123ABC20261234` ([O] https://cdn.buckhill.co.uk/help/article/key-concepts). **UCR** (unique claim reference) plus **TR** (transaction reference) identify each claim movement in CLASS: a first advice needs a UCR not yet on CLASS; later movements need an existing UCR and a new TR; the UCR embeds the broker code ([O] LIMCLM guide). Exact UCR layout: not verified.
- **Bordereaux** (delegated authority): periodic, usually monthly, premium and claims listings from coverholder to managing agent ([O] buckhill page).
- **Collateral, commutation, Schedule F.** Track per-reinsurer collateral (letters of credit, trust funds), recoverables ageing and disputed balances; US carriers report these in Schedule F; a commutation closes the contract for a lump sum [GK; Sapiens page confirms one-click Schedule F as a feature].

**Confidence: medium.** Flows and identifiers are sourced from Lloyd's PDFs and a Ruschlikon deck (2015, old). No vendor publishes a reinsurance API; product rows rest on marketing pages and trade press. ACORD pages refused automated fetch.

---

### 2. Actuarial, pricing and reserving

**What it does.** Pricing tools fit statistical models to policy and claims history and deploy rates to the policy system. Reserving tools turn claim triangles into estimates of unpaid claims (case reserves plus IBNR). Capital and cat models simulate extreme losses. These are mostly desktop or SaaS analyst tools fed by warehouse extracts, not transactional systems.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Radar / Radar Live | WTW | Personal and commercial lines pricing teams; real-time rating | Partly: a Radar Live Calculation API connector is listed on MuleSoft Exchange; full docs gated | Runs Radar models on request data; XML, JSON and SOAP | [S] https://anypoint.mulesoft.com/exchange/org.mule.module/wtw-radar-live-calculation-api/ ; [S] https://wtwco.com/en-US/Solutions/products/radar-live |
| ResQ, Emblem, Igloo | WTW | Reserving actuaries (vendor: 500+ companies for ResQ); Emblem GLM pricing; Igloo capital modelling | No | Desktop/SaaS | [S] https://www.wtwco.com/Solutions/products/resq ; [S] https://www.wtwco.com/en-us/solutions/services/technology-for-insurers |
| Arius / Arius Enterprise | Milliman | P&C reserving teams | No web API; a COM/VBA API for Excel | Exchange data, factors and selections with spreadsheets | [S] https://arius.milliman.com/en/solutions ; [S] https://prnewswire.com/news-releases/millimans-arius-introduces-new-api-capabilities-streamlined-diagnostic-tools-with-latest-reserving-software-release-301427083.html |
| Mind, Integrate; AXIS; Prophet | Milliman; Moody's; FIS | Mainly life and annuity projection [GK] | Not found | Not researched beyond names | [GK] |
| Intelligent Risk Platform (Risk Modeler, UnderwriteIQ, Data Bridge) | Moody's RMS | Cat modelling teams at insurers, reinsurers, brokers | **Now login-gated**: developer.rms.com redirected to a login page when opened; search snippets say login required from June 2026 | From snippets: API key auth; regional hosts `api-euw1.rms.com`, `api-use1.rms.com`; long jobs return `202 Accepted` with a `Location` header to poll; job states `PENDING, QUEUED, RUNNING, FINISHED, FAILED, CANCEL_REQUESTED, CANCELING, CANCELLED` | [O, redirect to login] https://developer.rms.com/platform/docs/managing-jobs ; [S] https://developer.rms.com/risk-modeler/docs/workflow-engine ; [S] https://developer.rms.com/platform/docs/get-started |
| Touchstone / Synergy Studio | Verisk | Cat modelling teams | Old Touchstone API docs public (v8, 2020); Synergy Studio marketed as API-first REST | Not read in detail | [S] https://docs.risksolutions.verisk.com/APIs/Touchstone/8.0/topic1.html ; [S] https://www.verisk.com/products/verisk-synergy-studio/ |
| ISO loss costs / rating content | Verisk | US carriers filing on bureau loss costs | Subscriber-gated [GK] |, | [GK] |
| Akur8 | Akur8 | Pricing teams wanting ML-assisted GLMs | No public reference | Per-tenant private REST rating endpoint ("Deploy") per third-party profile | [S] https://apis.io/providers/akur8/ |
| hx Renew | hyperexponential | London and specialty commercial pricing | No public reference | Python-defined models; API details only in third-party notes | [S] https://www.hyperexponential.com/blog/hx-renew-certifications-model-developer-api-exam ; [S] https://send-training.pages.dev/integrations/hx/ |
| SAS | SAS | General statistics and capital reporting | Not researched |, | [S] https://www.sas.com/it_it/software/solution-for-solvency-ii.html |

#### Shapes worth modelling

- **Reserve components.** Case reserve (adjuster's estimate per claim) vs bulk and IBNR (actuarial, by cohort). Schedule P treats "bulk + IBNR" as covering pure IBNR, claims in transit, development on known claims (IBNER) and reopened claims ([S] https://www.casact.org/sites/default/files/presentation/clrs_2014_handouts_paper_3737_handout_2286_0.pdf). Reinsurers may add additional case reserves (ACR) on top of the cedent's figure ([O] Guidewire glossary).
- **Triangles.** Rows = origin period (accident year; underwriting or policy year for London and reinsurance), columns = development age (12, 24, ... months), cells = cumulative paid or case-incurred. NAIC Schedule P keeps 10 accident years per line: Part 1 current position, Part 2 incurred history, Part 3 paid history, Part 4 bulk and IBNR history ([S] https://www.casact.org/publications-research/research/research-resources/loss-reserving-data-pulled-naic-schedule-p). A 2025 NAIC proposal would relabel "accident year" as "incurred year" ([S] https://content.naic.org/sites/default/files/inline-files/2025-07BWG_0.pdf).
- **Premium measures** ([O] Guidewire glossary): written premium is booked for the whole policy; earned premium is the expired portion; unearned = written minus earned (the unearned premium reserve). Loss ratio = incurred losses / earned premium; combined ratio = loss ratio + expense ratio [GK].
- **Large loss flag.** A per-claim threshold (for example gross incurred above a fixed amount) that triggers separate reporting and reinsurance notification [GK].
- **Catastrophe codes.** US: PCS assigns a catastrophe serial number when insured property loss is expected to reach USD 25m and affect a significant number of policyholders and insurers; estimates above USD 250m are resurveyed ([S] https://www.verisk.com/siteassets/media/pcs/pcs-consolidated-methodology-paper.pdf ; [S] https://www.verisk.com/insurance/products/property-claim-services/canada). Europe and others: PERILS assigns a unique Event ID at its discretion; thresholds EUR 300m per country / EUR 500m multi-country for European windstorm and flood, AUD 500m Australia, CAD 300m Canada, JPY 100bn Japan, NZD 300m; reports at six weeks, three, six and twelve months, final by 36 months ([O] https://perils.org/about/description-of-perils). A claim record should carry `catCode` and `catSource`.
- **Cat model job pattern** (from snippets): submit exposure or analysis -> `202` + polling URL -> terminal state; a simulator can reuse the eight job states above.

**Confidence: medium-low.** Concepts are well sourced; almost no actuarial vendor publishes API docs, and Moody's portal, the one named as public, is now behind a login. Mind, Integrate, AXIS, Prophet and ISO rows are from general knowledge.

---

### 3. Finance, general ledger and insurance sub-ledgers

**What it does.** Policy, billing and claims systems post summarised accounting entries to a general ledger. An insurance sub-ledger sits between: it holds customer or policy-level receivables and payables (premium due, commission payable, claim payments, reinsurance balances), applies cash, runs dunning and refunds, and for IFRS 17 computes contract-group measures. Treasury tools send payment files to banks and load statements back.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| S/4HANA Finance + FS-CD + FPSL | SAP (insurance modules with SAP Fioneer / msg) | Large global insurers | Partly: S/4HANA APIs are public on the SAP Business Accelerator Hub (not opened); FS-CD is built on FI-CA contract accounting | Journal Entry Post is a synchronous **SOAP** service under communication scenario `SAP_COM_0002` (Finance - Posting Integration), with async clearing and post-by-ledger siblings. OData errors: top-level `error` with `code`, `message`, `innererror.errordetails[]` (severity per message). FS-CD objects: business partner, contract account, insurance object; open items, payment plans, dunning, returns, write-offs, broker collections. FPSL: IFRS 17 sub-ledger (GMM, PAA, VFA) | [S] https://community.sap.com/t5/enterprise-resource-planning-blog-posts-by-sap/user-guide-for-journal-entry-post-api-on-s-4-hana-cloud/ba-p/13424193 (403 on open); [S] https://userapps.support.sap.com/sap/support/knowledge/en/3757940 ; [S] https://help.sap.com/doc/saphelp_sfin100/1.9/en-US/0d/87cb53f0f67314e10000000a174cb4/content.htm ; [S] https://www.sapfioneer.com/insurance/collections-and-disbursements/ |
| Fusion Cloud Financials; IFRS 17 Analyzer; OIDF | Oracle | Large and mid-size insurers | **Yes** | Paths `/fscmRestApi/resources/11.13.18.05/{resource}`: `journalBatches` (child `journalHeaders`), `ledgerBalances`, `invoices`, `cashBankAccounts`, `erpintegrations` (bulk import/export jobs), `erpProcesses`. Collections: `limit` (default 25), `offset`, `q`, `orderBy`, `totalResults=true`; envelope has `items`, `count`, `hasMore` | [O] https://docs.oracle.com/en/cloud/saas/financials/25d/farfa/rest-endpoints.html ; [S] https://docs.oracle.com/en/cloud/saas/financials/24c/farfa/Collections.html ; [S] https://docs.oracle.com/en/cloud/saas/financials/25b/farfa/api-journal-batches.html ; [S] https://www.oracle.com/financial-services/analytics/ifrs-17/ (regional variants returned) |
| Workday Financials | Workday | Mid-to-large carriers, often US | Docs largely tenant/community-gated | SOAP Financial Management service (`Submit_Accounting_Journal`, WS-Security, integration system user) plus REST with OAuth 2.0; connectors document `limit` default 20, max 100, zero-based `offset`. Third-party view of journal states: `draft, pending_approval, approved, posted` | [O] https://developers.apideck.com/guides/journal-entries-expenses-ledger-accounts-workday ; [S] https://docs.swimlane.com/connectors/workday ; [S] https://doc.workday.com/admin-guide/en-us/manage-workday/tenant-configuration/it-administrator-resources/limitations-and-availability/dan1370797408285.html |
| NetSuite (SuiteTalk REST) | Oracle NetSuite | Small carriers, MGAs, insurtechs | **Yes** | `GET https://{account}.suitetalk.api.netsuite.com/services/rest/record/v1/{record}` e.g. `journalentry`; `limit` (default 1000), `offset` (must be a multiple of limit), `q` filter; envelope `links[] (self,next,prev,first,last)`, `items[]`, `count`, `offset`, `hasMore`, `totalResults`. Errors: `type`, `title`, `status`, `o:errorDetails[] {detail, o:errorCode, o:errorPath}`; codes `INVALID_CONTENT`, `INVALID_REQUEST`, `INVALID_LOGIN`, `NONEXISTENT_ID`, `CONCURRENCY_LIMIT_EXCEEDED` (429), `UNEXPECTED_ERROR` | [O] https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_156414087576.html ; [O] https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_156570709583.html ; [S] https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_0224115754.html |
| Sage Intacct | Sage | Small carriers, MGAs, agencies | **Yes** (REST portal refused automated fetch; legacy XML docs opened) | REST: `/objects/general-ledger/journal-entry` and `/{key}`, query service, envelope `ia::result` + `ia::meta` (start, page size, next, previous), OAuth 2.0 authorization code, entity header `X-IA-API-Param-Entity`. XML: object `GLBATCH`, fields `RECORDNO, BATCHNO, BATCH_TITLE, BATCH_DATE, JOURNAL, STATE` (e.g. `Submitted`), `pagesize` 1-2000 default 100, `offset` | [O] https://developer.intacct.com/api/general-ledger/journal-entries/ ; [S] https://developer.sage.com/intacct/docs/openapi/gl/general-ledger.journal-entry/tag/Journal-entries ; [S] https://developer.sage.com/intacct/docs/developer-portal/guides/oauth2 |
| IFRS 17 Solution / Fynapse | Aptitude Software | Insurers needing an accounting-rules sub-ledger | Not found |, | [S] https://www.aptitudesoftware.com/product-ifrs-17-solution/ |
| Insurance Accounting Suite | FIS | US statutory and IFRS 17 accounting | Not found |, | [S] https://www.fisglobal.com/-/media/fisglobal/files/PDF/brochure/FIS-Insurance-Accounting-Suite-Brochure.pdf |
| Kyriba | Kyriba | Group treasury: cash, payments, bank connectivity | **Yes** (free registration) | REST; OAuth2 client credentials (token request omits `scope`); demo base `https://api.demo.kyriba.com/api`; 44 APIs incl. payment file status, bank statement balances, cash flows; webhooks mentioned | [O] https://developer.kyriba.com/llms.txt ; [S] https://developer.kyriba.com |
| PremiumPay / ClaimsPay | One Inc | US P&C carriers for inbound premium and outbound claim payments | Gated (access code by form) | API and flat-file | [S] https://www.oneinc.com/developers |

#### Shapes worth modelling

- **GL resources.** `ledger`, `accountingPeriod` (open | closed), `glAccount` (segments: company, account, line of business, state, cost centre), `journalBatch` -> `journalEntry` -> `journalLine` (debit/credit, amount, currency, dimensions, source reference). Journal status: `draft -> submitted/pending_approval -> approved -> posted -> reversed`. Posting to a closed period must fail. Balanced-entry rule: debits equal credits ([O] Intacct page states this). Oracle and SAP both provide an asynchronous bulk-import job route alongside row-level calls.
- **Sub-ledger (FS-CD style).** Business partner -> contract account -> insurance object (policy) -> open items. Processes: invoicing, payment plan (instalments), incoming payment and clearing, **returns** (failed direct debit), dunning levels, interest, write-off, refunds/disbursements, broker (agency) collections ([S] SAP/msg pages). Cash that cannot be matched goes to **suspense**; cash matched to an account but not yet to a charge is **unapplied** ([O] Guidewire glossary).
- **Insurance accounting flow** [GK, standard double-entry]: bind -> Dr premium receivable / Cr written premium, with Dr change in UPR / Cr unearned premium reserve; monthly earn-out releases UPR; commission Dr expense / Cr payable (and deferred acquisition cost); claim reserve Dr incurred / Cr outstanding; claim payment Dr outstanding / Cr cash; ceded premium Dr ceded written / Cr reinsurance payable; recoverable Dr reinsurance recoverable / Cr ceded incurred; premium tax accrued on written premium by state; small balances written off under a tolerance.
- **Bank formats** [GK; not opened]: ISO 20022 `pain.001` (credit transfer initiation), `pain.002` (status report), `camt.053` (end-of-day statement), `camt.054` (debit/credit notification); US NACHA files for ACH.
- **ACH returns** (secondary sources; official list is in the paid Nacha rules): `R01` insufficient funds, `R02` account closed, `R03` no account, within two banking days of settlement; unauthorised consumer returns `R05, R07, R10` up to 60 calendar days; `R29` corporate not authorised, two banking days ([S] https://plaid.com/resources/ach/ach-return/ ; [S] https://docs.column.com/ach/returns ; [S] https://www.corpay.com/resources/blog/ach-return-codes). Payment status: `created, sent, settled, returned (code), reissued`.
- **Cheques** [GK]: positive pay file (cheque number, amount, payee, issue date) sent to the bank; statuses `issued, cleared, stopped, voided, stale_dated`; uncashed claim or refund cheques become unclaimed property and escheat to the state after a dormancy period, following due-diligence letters.

**Confidence: medium.** NetSuite, Intacct (XML), Oracle endpoint list and Kyriba were opened. SAP and Workday detail is from search snippets and third-party guides. Accounting entries and bank formats are general knowledge.

---

### 4. Regulatory and conduct reporting

**What it does.** Insurers file financial returns with prudential regulators, conduct data with market regulators, and rates and forms for approval; they must log, time and classify every complaint and report totals. Most of this is assembled from the GL, claims and complaints systems by reporting tools that produce the regulator's file format.

| Product / regime | Owner | Who uses it | Public? | What it looks like | Sources |
|---|---|---|---|---|---|
| NAIC annual and quarterly statement, Schedule P, Schedule F | NAIC / state DOIs | All US-licensed insurers | Deadlines public | Annual due **1 March**; quarterlies **15 May, 15 August, 15 November**; combined annual 1 May | [S] https://content.naic.org/sites/default/files/inline-files/2025%20Annual%202026%20Quarterly%20Finanical%20Statement%20Filing%20Deadlines%2012.19.2025.pdf |
| MCAS | NAIC | Insurers above premium thresholds, per line and state | Yes | Due **30 April** for most lines; health and short-term later (31 May / 30 June per NAIC pages); counts such as claims closed with payment within 30 days | [S] https://content.naic.org/mcas-2026.htm ; [S] https://content.naic.org/sites/default/files/inline-files/2025%20MCAS%20Call%20Letter_0.pdf |
| Complaint Database System (CDS) | NAIC | State regulators record closed complaints; aggregate shown to the public | Codes partly public | Closed complaints coded by coverage type (two levels), reason, disposition; "confirmed" when the disposition upholds the consumer (snippet lists Compromised, Claim Reopened, Claim Settled, Fine Assessed); current codes in force since 15 Nov 2010 | [S] https://isiteplus.naic.org/help/html/help_cds.htm (403 on open); [O] https://content.naic.org/cis_agg_reason.htm ; [O] https://oci.wi.gov/Pages/Companies/CoverageTypeCodesForComplaints.aspx and its linked PDF https://oci.wi.gov/Documents/Consumers/MRCoverageCodes.pdf |
| SERFF and SERFF Filing Access | NAIC | Carriers file rates and forms; public can view filings | Public portal | Filing Access exposes rate and form filings and health plan binders per participating state. Tracking numbers look like `AMEQ-134022401` (company prefix + digits, from a state list); pending status "Pending State Action"; outcome on a "Disposition" page | [O] https://serff.com/serff_filing_access.htm ; [S] https://www.in.gov/idoi/ratewatch ; [S] https://oci.georgia.gov/node/1931 |
| Solvency II QRTs | EIOPA / national supervisors | EU insurers (UK has its own PRA variant) | Taxonomy public | XBRL per EIOPA taxonomy (2.8.2 for 2026 year-end; 2.10.0 from Q1 2027); templates such as S.02.01 balance sheet, S.19.01 claims triangles; annual solo deadline moves from 14 to 16 weeks from year-end 2027; quarterly 5 weeks [GK] | [S] https://www.eiopa.europa.eu/tools-and-data/supervisory-reporting-dpm-and-xbrl_en ; [S] https://www.milliman.com/en-GB/insight/impact-sii-review-amendments-to-qrt-reporting |
| FCA DISP complaints rules | FCA | All UK-regulated insurers and brokers | Yes | See below | [S] https://handbook.fca.org.uk/handbook/DISP/1/6.html ; [S] https://www.Handbook.fca.org.uk/handbook/DISP/1/5.pdf ; [O] https://www.financial-ombudsman.org.uk/time-limits-businesses ; [O] https://financial-ombudsman.org.uk/businesses/resolving-complaint |
| FCA complaints return | FCA | Same | Yes | DISP 1 Annex 1 twice yearly; Part A-1 under 500 complaints, A-2 for 500+; from 1 Jan 2027 a single return **COM001** on fixed six-month periods | [S] https://handbook.fca.org.uk/handbook/DISP/1/10.html ; [S] https://www.fca.org.uk/publication/policy/ps25-19.pdf |
| CCH Tagetik; OneSumX | Wolters Kluwer | Finance teams for Solvency II and statutory close | Marketing only | Pre-built SCR/MCR, XBRL generation and validation (Tagetik); OneSumX not found in results | [S] https://www.wolterskluwer.com/en-gb/solutions/cch-tagetik/solvency-ii |
| Workiva, Clearwater, Regnology, Moody's, Respond (Aptean), Salesforce | Various | Disclosure, investment accounting, regulatory filing, complaint case management | Not researched to source |, | [GK] |

#### Shapes worth modelling

- **UK complaint clock.** Receipt date starts everything. (a) Resolved by close of the third business day after receipt: send a **summary resolution communication**; the time-limit and forwarding rules do not apply ([S] DISP 1.5 PDF; [O] FOS page confirms the three-business-day route). (b) Otherwise send a prompt written acknowledgement and a **final response within eight weeks** ([S] DISP 1.6.2R; [O] FOS: 8 weeks for most complaints). (c) Payment-service and e-money complaints: 15 business days, up to 35 in exceptional cases ([S] DISP 1.6.2A / 2.8). (d) Final response must say whether the complaint is accepted, any redress, and that the customer has **six months** to go to the Financial Ombudsman Service ([O] FOS). (e) FOS generally will not consider complaints brought more than six years after the event or three years after awareness ([O] FOS). Suggested statuses: `received, acknowledged, summary_resolved, under_investigation, final_response_sent, referred_to_ombudsman, closed`; outcomes `upheld, partially_upheld, rejected`; fields `redressAmount`, `rootCause`, `productCategory`, `deadlineAt` (receipt + 8 weeks), `fosReferralDeadline` (final response + 6 calendar months).
- **US complaint record.** A DOI complaint arrives from the state with its file number and a response due date set by state law (commonly 10 to 21 days [GK]). Coding: coverage category (Auto; Fire, Allied Lines and CMP; Homeowners; Life and Annuity; Accident and Health; Liability; Miscellaneous), one level-1 coverage and up to three level-2 coverages ([O] Wisconsin PDF, which says it uses NAIC codes); reason groups Underwriting, Marketing and Sales, Claim Handling, Policyholder Service [GK, widely used NAIC grouping]; disposition and `confirmed` boolean. Keep a complaint register per state for market conduct exams.
- **MCAS extract.** Per state and line: claims opened, closed with and without payment, median days to final payment, suits, policies in force, cancellations and non-renewals by reason, complaints received [partly GK].
- **Filing record.** `serffTrackingNumber`, state, type of insurance, filing type (rate | form | rule), status (`draft, submitted, pending_state_action, objection_received, closed_approved, closed_disapproved, withdrawn` - names partly GK), effective date, overall rate impact %.
- **Other obligations** [GK, not sourced this session]: OFAC sanctions screening before any payment, with blocked-property reports within 10 business days; state fraud bureau referrals where fraud is suspected; unclaimed property annual reports by state; GDPR subject access requests answered within one month (extendable by two); FCA Consumer Duty outcomes monitoring and annual board report; IDD product oversight; IFRS 17 effective 1 January 2023.

**Confidence: medium.** UK time limits are confirmed by an opened FOS page plus Handbook search snippets (the Handbook site itself is a script-rendered page that did not return text). NAIC deadlines come from NAIC search results. The full NAIC reason and disposition code tables and SERFF status vocabulary could not be opened. Tool rows are weak.

---

### 5. Data warehouse, analytics and integration

**What it does.** Core systems are copied, usually by change data capture, into a lake or warehouse; data is conformed into shared dimensions and transaction-grain facts; finance, actuarial and regulatory extracts are built from there. Integration layers publish business events so downstream systems need not poll.

| Product | Vendor | Who typically uses it | Public API? | What it looks like | Sources |
|---|---|---|---|---|---|
| Data Platform / Cloud Data Access (CDA); DataHub and InfoCenter (older) | Guidewire | Guidewire Cloud customers | Open-source reader public; docs partly public | Near-real-time capture of every change in PolicyCenter, BillingCenter, ClaimCenter; incremental **Parquet** files in an S3 bucket by table and timestamp folder; `manifest.json` records last committed write per table; dedupe and schema evolution handled; read-only bucket | [S] https://github.com/Guidewire/cda-client ; [S] https://www.guidewire.com/resources/blog/developers/get-to-know-cloud-data-access-webinar-guide-and-highlights ; [S] https://fivetran.com/docs/connectors/applications/guidewire-cloud-data-access |
| App Events, webhooks, Integration Gateway | Guidewire | Same | Overview public | Business events delivered by webhook or Integration Gateway (Apache Camel-based [GK]); **at-least-once**, ordered per primary object; fed from Kafka; subscriptions set up in a UI | [S] https://docs.guidewire.com/education/cloud-integration-basics/latest/docs/integration_cloud_basics/appevents_overview (page rendered empty on open); [S] https://www.guidewire.com/resources/blog/developers/simplifying-outbound-integrations-in-insurancesuite-cloud-part-1 |
| Clarity (Insights) | Duck Creek | Duck Creek carriers | Not found | Not sourced | [GK] |
| Insurance Information Warehouse (IIW) | IBM | Large insurers wanting an industry model | Brochures public | Business glossary, conceptual model, enterprise warehouse model, sample marts; atomic tables -> summary tables -> marts; used for Solvency II | [S] https://www.ibm.com/docs/en/SSRAR8_8.9.1/com.ibm.ima.product_overview/comp/bdm/bus_concepts_iiw.html ; [S] https://public.dhe.ibm.com/software/data/sw-library/industry-models/brochures/IBM_Insurance_Information_Warehouse_GIMv85.pdf |
| Insurance Data Foundation (OIDF) | Oracle | Oracle analytics customers | Data sheet public | Common staging area plus ready physical model for risk, finance, actuarial | [S] https://oracle.com/a/ocom/docs/industries/financial-services/insurance-data-warehouse-ds.pdf |
| Snowflake, Databricks, Teradata, SAS; MuleSoft, Kafka; ACORD Reference Architecture | Various | Most carriers run one warehouse/lake plus an iPaaS and an event bus | Public docs exist; not researched here |, | [GK] |

#### Shapes worth modelling

- **CDC feed.** Every row version carries a primary key, a monotonically increasing sequence or commit timestamp, and an operation type (insert, update, delete); consumers read only up to the manifest's committed watermark. A simulator can expose `/changes?since=<watermark>` or Parquet/CSV drops with a manifest.
- **Dimensions** [GK, Kimball-style insurance model]: date, policy (type-2 history), policy term, product/line of business, coverage, insured party, producer/agency, geography (state, territory, CRESTA zone), claimant, cause of loss, catastrophe event, reinsurance contract.
- **Facts.** `premium_transaction` (grain: policy x coverage x transaction; types new business, endorsement, cancellation, reinstatement, renewal, audit; written amount, effective and accounting dates), `earned_premium_monthly`, `claim_transaction` (grain: claim x exposure x cost type x transaction; types reserve change, payment, recovery; cost category indemnity or expense), `claim_snapshot_monthly` (paid, outstanding, incurred to date, used for triangles), `billing_transaction`, `ceded_transaction`, `complaint`.
- **Three dates on every fact**: transaction (entered), effective, accounting period. Reports differ by which is used.
- **Events.** Name as `<entity>.<verb>` (policy.bound, claim.opened, payment.returned); include event id, occurred-at, primary object id and a per-object sequence so consumers can dedupe and order.

**Confidence: low-medium.** Guidewire CDA detail is consistent across three search results but not opened; dimensional model is general practice; Duck Creek, ACORD RA and the platform vendors were not sourced.

---

### 6. Cross-vendor API conventions summary

Standards opened: RFC 9457 Problem Details, obsoletes RFC 7807 ([O] https://www.rfc-editor.org/rfc/rfc9457.html); RFC 6749 OAuth 2.0, client credentials in section 4.4 ([O] https://www.rfc-editor.org/rfc/rfc6749); JSON:API ([O] https://jsonapi.org/format/); OData 4.01 protocol ([O] https://docs.oasis-open.org/odata/odata/v4.01/odata-v4.01-part1-protocol.html); CloudEvents v1.0.x ([O] https://cloudevents.io/).

| Concern | What vendors actually do | Sources |
|---|---|---|
| Pagination | Offset/limit dominates. Guidewire: `pageSize` (default 25, max 100, per-resource overrides), `pageOffset` (root resources only), `includeTotal=true`; response has `count`, optional `total` (capped at 1000), links `first, prev, next, self`; clients told to follow links. NetSuite: `limit`/`offset`, `hasMore`, `totalResults`, links. Oracle Fusion: `limit` (default 25), `offset`, `hasMore`, `totalResults=true`. Intacct: `ia::meta` with start, page size, next, previous. JSON:API: `page[...]` family with `first, last, prev, next`. OData: `$top/$skip` plus server-driven next link | [O] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/101-Fund/03-query-parameters/c_the-pagination-query-parameters.html ; [O] NetSuite paging page; [S] Oracle Collections page |
| Filtering and sorting | Guidewire `filter=field:op:value` with `eq, ne, lt, gt, le, ge, in, ni, sw, cn`; repeated filters are ANDed, no OR. NetSuite and Oracle use a `q` expression. JSON:API `sort=-field`. OData `$filter`, `$orderby` | [O] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/101-Fund/03-query-parameters/c_the-filter-query-parameter.html |
| Errors | Few use pure RFC 9457. NetSuite is close: `type, title, status` plus vendor array `o:errorDetails[]` with `detail`, `o:errorCode`, `o:errorPath`. SAP OData: `error.code`, `error.message`, `innererror.errordetails[]`. Guidewire (10.x): `errorCode` naming an exception class plus `details`. JSON:API: `errors[]` with `status, code, title, detail, source.pointer`. Good default: problem+json plus an `errors[]` extension with a machine code and JSON pointer per field | [O] NetSuite error page; [S] SAP KBA 3757940; [S] https://gwwars.s3.us-east-2.amazonaws.com/pc1012docs/10.x/active/rest-framework/topics/c_rest-api-exceptions-overview.html |
| Auth | OAuth 2.0 client credentials for server-to-server (Kyriba: Basic-authenticated POST to a token endpoint, no scope); authorization code for user-approved apps (Intacct); API keys (Moody's RMS, per snippets); WS-Security for legacy SOAP (Workday, SAP). JWT bearer tokens and mTLS are common but not confirmed in the pages opened [GK] | [O] Kyriba llms.txt; [S] Intacct OAuth guide; [S] RMS quick start |
| Idempotency | Guidewire: client sends `GW-DBTransaction-ID` (up to 128 chars, globally unique); a repeat is rejected with 400 `AlreadyExecutedException` rather than replaying the first response. The other common pattern is an `Idempotency-Key` header that replays the stored response [GK] | [O] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/101-Fund/07-request-headers/c_preventing-duplicate-database-transactions.html |
| Optimistic concurrency | Guidewire returns a `checksum` string on GET/POST/PATCH responses; send it back in the body for PATCH and business-action POSTs, in a header for DELETE; mismatch returns an error carrying `currentChecksum` and `suppliedChecksum`. OData: `ETag` + `If-Match`, 412 on mismatch, 428 if required and missing | [O] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/102-Optim/05-checksums/c_checksums.html ; [O] OData protocol |
| Async jobs | `Prefer: respond-async` -> `202 Accepted` + a status URL (Guidewire header `GW-Async-Location` -> `/async/v1/requests/{id}`; OData `Location` status monitor). Moody's: 202 + `Location`, poll until a terminal state. Oracle: `erpintegrations` job resource for bulk loads | [O] https://docs.guidewire.com/cloud/pc/202511/cloudapibf/cloudAPI/topics/102-Optim/06-asynchronous-calls/c_sending_a_request_asynchronously.html ; [O] Oracle endpoints list |
| Batch / composite | Guidewire offers batch (independent sub-requests) and composite (dependent, atomic) requests; OData has `$batch` | [O] https://docs.guidewire.com/cloud/pc/202511/cloudapibf |
| Webhooks and events | At-least-once delivery, ordering per business object, subscriptions managed out of band (Guidewire App Events). CloudEvents gives a neutral envelope (`id, source, type, specversion` [attribute names GK]). Consumers must dedupe on event id | [S] Guidewire App Events overview; [O] cloudevents.io |
| Versioning | URL-path versions dominate: Guidewire `/common/v1/...`, NetSuite `/record/v1/`, Oracle `11.13.18.05`; dated product releases (Guidewire `202511`, Oracle `25D`) sit alongside. Header and date-based versioning were not seen in the insurance or finance docs opened | pages above |

#### Shapes worth modelling

A realistic simulated insurer API would: use `/v1` path versions; accept `pageSize`+`pageOffset` or `limit`+`offset`, returning `count`, optional `total`, and `next`/`prev` links; filter with `field:op:value`; return problem+json with an `errors[]` extension; issue OAuth2 client-credentials tokens; require a client transaction id or idempotency key on money-moving POSTs; return a checksum or ETag and reject stale updates (409 or 412); run month-end, bordereau and bulk-import operations as 202 jobs with states `PENDING, QUEUED, RUNNING, FINISHED, FAILED, CANCELLED`; and emit at-least-once events with a per-object sequence.

**Confidence: high** for Guidewire, NetSuite and the standards (all opened); **medium** for Oracle, SAP, Intacct REST and Moody's (snippets or partial pages).

---

### Could not verify (summary)

Moody's developer portal content (login-gated since mid-2026); ACORD GRLC/Ruschlikon pages and any service-level timings (403); exact UCR layout; full NAIC complaint reason and disposition code tables; SERFF status vocabulary and tracking-number rule; FCA Handbook rule text directly (site did not render; relied on snippets plus the FOS page); SAP Journal Entry field list and FS-RI/FS-CD APIs; Workday REST limits from Workday's own docs; Sage Intacct REST schema (portal refused fetch); Oracle journal batch status values; Guidewire Cloud error body and App Events payload; Duck Creek Clarity; OneSumX, Workiva, Clearwater, Regnology, Respond; Mind, Integrate, AXIS, Prophet, ISO loss costs; ISO 20022, positive pay, escheat, OFAC, GDPR and Consumer Duty details (all marked GK).

# Part 2: the simulator compared with the research

This part sets the research beside the simulated insurer, system by system. A gap marked **Covered** is one the simulator plays; Part 3 says how far. Every other gap is open.

## What the simulator already does well

- Each system has its own OpenAPI document and its own MCP address, as a real insurer keeps separate systems.
- Reads, drafts and changes are told apart, and a change needs a named person. Real systems gate a change by authority in the same way.
- The data holds planted cases with right answers, and the service can say what a run changed.
- The health system is close to real payer practice: schemes with tables of benefits, pre-authorisation, held claims, provider contracts and tariffs.

## The gaps, system by system

### Policy administration

- **Covered: the transactions on a policy.** In the open products a policy is changed only by a transaction (new business, change, renewal, cancellation, reinstatement), and each transaction has a type, an effective date, a status and a premium effect. A policy held as one record with a status cannot say when or why the status changed.
- **Covered: cancellation as a business action.** Real systems take a reason, who asked for it (the insurer or the insured), an effective date and a refund method (pro rata, short rate or flat).
- **Covered for personal lines: quote, bind and issue.** The `quotes` system takes a quote from draft through rating, referral and binding to an issued policy. The underwriting system, for commercial submissions, still reads submissions and saves drafts.
- **Differs: status values.** The simulator has `in_force`, `lapsed` and `cancelled`. Real systems also show a policy that is scheduled to cancel, one that is delinquent, and one that is not being renewed.
- **Differs: identifiers.** Real systems keep an internal id and a separate policy number, and a new number for each term or a term number. The simulator uses one id, `POL-2001`, and one period.
- **Covered in part: premium on the policy.** The policy record holds no premium, except `rated_premium` on a policy issued from a quote. The transactions on a policy and the billing account give the annual premium, and servicing reads that one figure; the renewal review reads it for a policy held in the policy system and holds its own for the commercial policies.

### Billing and collections

- **Covered: the system itself.** Billing accounts, invoices, instalment plans, payments, returned payments, unapplied money, refunds, write-offs and a delinquency process. Without them a policy "cancelled for non-payment" has no invoice or notice behind it, and an agent cannot be asked why, whether it was done correctly, or whether the policy can be reinstated.
- **Covered: the flow** of invoice, due date, past due, reminder, notice of cancellation, the end of the notice period, cancellation for non-payment, late payment and reinstatement. This is the flow the research documents most fully, and the one where the day counts matter most.
- **Covered as one rule and one account: agency bill**, where a broker collects and the insurer does not chase the holder.

### Claims management

- **Covered: claim money as transactions.** Real systems hold reserves on reserve lines (by coverage or exposure, with a cost type of indemnity or expense), and every reserve change, payment and recovery is a dated transaction. Incurred, paid and outstanding are worked out from them. The claim record's one `estimate` and its settlement payment stay as they are, and the money of the claim is held beside them.
- **Covered: the life of a payment.** A real payment is partial, final or supplementary, goes to a payee of a kind (insured, claimant, vendor), and moves from requested to issued to cleared, or is stopped or voided.
- **Covered: recoveries.** Subrogation against another party, salvage and deductible recovery, opened by the recoveries team that rule HG-7 of the handling guide names.
- **Covered: close and reopen** as actions with a reason, refused while money is outstanding.
- **Differs: status values.** `new`, `in_assessment`, `decided`, `closed` in the simulator; draft, open, closed and reopened in the open products, with the handling stage held apart from the state.
- **Missing: exposures, activities and litigation** as records of their own. The simulator has one claim type per claim and free-text notes.
- **Covered: the flow** of first notice of loss, reserve, payment, recovery and reinsurance recovery as one chain. A claim of the claims system leads to the reinsurer under the personal lines quota share treaty; the paid claims of the commercial treaties (RCL-88xx) stay records of the reinsurance system alone.

### Underwriting workbench and rating engine

- **Covered: rating as a step.** `rate_quote` prices a risk from the rating tables, with every factor and the working. The portfolio system's premium change for a segment is actuarial pricing and stays apart.
- **Missing: underwriting issues that block a transaction** and are approved by a person with authority. The simulator has referrals and authority levels as documents to read, and saves drafts only.
- Close to real practice: submissions, appetite, guidelines, authority and precedents.

### Product configuration

- Close in idea: a catalogue of products, wordings by section, rating factors and what depends on each.
- **Missing: versions with effective dates** that a policy is tied to, and coverages with limits and deductibles as structured terms. The simulator holds limits inside the words of the wording.

### CRM, agent and broker portal

- **Covered: a customer record.** On a policy a holder is a name and an address. The customer record gives a customer id that joins a person's policies, claims, billing accounts, complaints and contacts, with consents and the preferred channel.
- Partly there: brokers and their books in the servicing system.

### Distribution and commissions

- **Covered:** producers with a code and a licence for each line, a commission plan, and commission statements with their lines, checked against the policy transactions. Appointments by state are missing.

### Document generation, correspondence and customer communications

- **Missing: the life of a document after it is written.** Templates and letter drafts exist in claims, servicing and conduct. No record says a document was delivered, returned or bounced, by which channel, or that a customer agreed to electronic delivery. E-signature is not played.

### Fraud detection and special investigations

- Close to real practice: indicators with thresholds, links between parties, public notices, referrals and case files.
- **Differs:** real tools give one score with reason codes and an alert with a status; the simulator gives each indicator's measure. This is a difference of form more than of substance.

### Third-party data services

- **Covered for four services:** a vehicle lookup, property data found from an address, weather on a date, and screening of a name against a watchlist. These are the public APIs the research could read most closely, and a real claim or payment is checked against them. Identity checks, credit, medical evidence and repair estimating are open.

### Reinsurance administration

- Close to real practice: treaties with attachment points, limits, shares and reinstatement premiums, bordereaux, and recoveries worked out per event.
- **Missing: the accounts.** Technical accounts, settlement, cash calls and the state of a recovery after it is raised (billed, agreed, queried, paid).
- **Covered for a quota share: the link from a claims-system claim to the reinsurer's share of it.**

### Actuarial and reserving

- Partly there: experience by segment and a pricing method in the portfolio system.
- **Covered for the chain ladder:** development triangles by accident year, checks on the cells, and the case reserves of the claims system added up.

### Finance and general ledger

- **Missing entirely.** No ledger, no journal, no posting of premium, claims paid, commission or reinsurance, and no bank file.

### Regulatory and conduct reporting

- Close to real practice: complaints with deadlines in working days, conduct rules, audit samples, regulators' publications and an obligations register.
- **Covered for two returns:** a premium return and a claims return built from the policy and claims records and checked against them. A complaints return is missing.

### Data warehouse

- Partly there: an exposure warehouse with a structured query in the portfolio system.
- **Missing:** premium and claim transactions as facts to query.

### Across every system: how the API behaves

- **Covered in part: paged lists.** The lists that the 31 agents read return everything with `count` and `items`; the lists of the billing system other than its drafts, of the transactions on a policy, of customers and their contacts, of journal entries, of outbound documents, of weather warnings and of addresses are paged. The open products page every list (a page size, an offset, a total and a way to reach the next page).
- **Errors are one sentence.** `{"detail": "...", "applied": false}` with a status code. Real APIs add a machine-readable code beside the message. The sentence is a strength for a language model and is kept.
- **No guard against a repeated write** (an idempotency key) and none against a write on a stale read (a checksum or ETag).
- **Three kinds of arrival** (a loss report, a pre-authorisation request and a returned payment). Real systems send an event for most changes of state.
- **One key opens everything.** Real systems use OAuth with roles. The simulator's `?effects=` addresses narrow what an agent is shown, which serves the same test.
- **No version in the path.**

## The gaps ranked

Ranked by how much realism each adds for someone who builds and tests AI agents on the simulator: how common the work is in a real insurer, whether it makes a new cross-system flow possible, and whether an agent's answer on it can be marked by the records.

| Rank | Gap | Why it ranks here |
|---|---|---|
| 1 | A billing and collections system: accounts, invoices, payments, returned and unapplied payments, refunds and the delinquency process | The largest system of a real insurer with no counterpart among the nine systems the 31 agents use. Billing questions are among the most common in customer service, the flow is rule-and-date work an agent can be marked on, and it explains a status the data already held. |
| 2 | Transactions on a policy, with cancellation and reinstatement as actions | Every open product models a policy this way. It joins billing to policy administration (cancellation for non-payment, reinstatement after payment) and gives an agent the history behind a status. |
| 3 | Claim money as transactions: reserve lines, the life of a payment, recoveries, close and reopen | The core of real claims handling after the coverage decision. It makes the flow from first notice of loss to reserve, payment and recovery possible, and gives the recovery rule HG-7 something to act on. |
| 4 | Paged lists and more kinds of arrival | Real APIs page; an agent that reads only the first page is a common fault worth testing. Arrivals let an agent be started by an event of billing as well. |
| 5 | Third-party data services: vehicle, weather, sanctions and identity screening, address | The best-documented public APIs. They add tool use across sources and checks an agent must make before a payment. |
| 6 | A customer record that joins policies, claims, complaints and contacts | Needed for any service agent that starts from a person and not from a policy number. |
| 7 | Quote, rate, bind and issue, with underwriting issues that block | Completes the policy lifecycle. Large: it needs a rating engine and a product model with structured terms. |
| 8 | The link from a claims-system claim to the reinsurance recovery, and reinsurance accounts | Completes the claim chain to its end. |
| 9 | A general ledger with postings from billing, claims and reinsurance | Opens finance agents (reconciliation, suspense, month end). Large. |
| 10 | Delivery of documents: channel, delivered, returned, consent, e-signature | Small and useful for correspondence agents. |
| 11 | Producers, licences and commission statements | Opens distribution agents. |
| 12 | Reserving data: triangles by accident year | Opens actuarial agents. |
| 13 | Regulatory returns built from the records | Opens reporting agents. |
| 14 | Renaming existing status values and ids to match real products | Low. It would break the 31 agents built on the current values for little gain. |
| 15 | OAuth with roles, idempotency keys, checksums and versioned paths | Low for agent testing. The `?effects=` addresses already serve the test that roles would. |

# Part 3: what the simulator covers of the ranked gaps

| Rank | Gap | In the simulator |
|---|---|---|
| 1 | Billing and collections | Covered. The `billing` system: ten rules (BR-1 to BR-10), 80 billing accounts, one for each policy of the policy system (BA-9101 to BA-9180), 13 of them cases (BA-9101 to BA-9113), invoices with line items, payments, returned payments, unapplied money, refunds, write-offs, and a delinquency process whose next step the system measures. Agency bill is a rule and one account. |
| 2 | Transactions on a policy | Covered for new business, an endorsement that changes a sum insured and moves the premium, renewal not taken, cancellation and reinstatement. `cancel_policy` takes a reason, who asked, an effective date and a refund method; `calculate_cancellation_figures` gives the earned and return premium, endorsement premiums included. A cancellation for non-payment is accepted only when the billing rules give it, and a reinstatement on payment is tested against rule BR-8. A change of cover a desk prepares in mid-term stays a draft in the servicing system. |
| 3 | Claim money as transactions | Covered. Reserves by cost type, payments that are issued, cleared, voided or stopped, recoveries by category, and `close_claim` and `reopen_claim`, each held to the authority of rule HG-5 or refused with the figures. Exposures, activities and litigation as records of their own are open. |
| 4 | Paged lists and more kinds of arrival | Covered in part. The lists of the billing system other than its drafts, of the transactions on a policy, of customers and their contacts, of journal entries, of outbound documents, of weather warnings and of addresses are paged with `limit`, `offset`, `total` and `next_offset`. The other lists are not paged, so that nothing built on them changes. A third arrival, `returned-payment`, starts an agent from an event of billing. |
| 5 | Third-party data services | Covered for four services in the `data` system: a vehicle register, a weather record by town and day, a watchlist to screen names against, and an address and property register found in two steps. Each holds a few records that differ from the insurer's own. Credit, medical evidence, repair estimating and outbound payment services are open. |
| 6 | A customer record | Covered. The `customers` system: one record for each policyholder and one view of their policies, claims, billing accounts and complaints, read from the other systems at the time of the call. |
| 7 | Quote, rate, bind and issue | Covered for new business: the `quotes` system holds what a risk must say for each product, rating tables with factors, nine quoting rules, and a quote that is rated, referred or declined, bound, and issued as a policy and a `new_business` transaction of the policy system. Endorsements and renewals as rated transactions, rating by cover, and the opening of a billing account on issue are open. |
| 8 | The claims to reinsurance link | Covered for a quota share: the personal lines treaty TRY-8660 gives the reinsurer's share of each claim of the claims system from its money, with a cash loss limit and an account. Reinsurance accounts with ceded premium and commission are open. |
| 10 | Delivery of documents | Covered. The `documents` system: each sent document with its channel and outcome, a signature where one was asked for, six delivery rules and the next step they give. An undelivered notice of cancellation is flagged for the billing team. |
| 9 | A general ledger with postings from billing, claims and reinsurance | Covered for cash: the `ledger` system holds one journal entry for each premium payment and claim payment, a trial balance, and a reconciliation with billing and claims that names each break. Premium earned, reserves and reinsurance postings in the ledger are open. |
| 11 | Producers, licences and commission statements | Covered. The `producers` system: one register of six producers, three agencies and three brokers, each with a licence for each line, a commission plan of five rules, and seven statements checked line by line against the policy transactions. Appointments by state, commission on agency bill and bonus commission are open. |
| 12 | Reserving data | Covered for the chain ladder: the `reserving` system holds paid and incurred triangles by accident year for motor and home, checks the cells, and sets the reserve carried beside the result. Other methods, claim counts and the split by cover are open. The triangles are the history of the book and are not built from the claims of the claims system. |
| 13 | Regulatory returns built from the records | Covered for two returns: the `returns` system holds a premium return and a claims return to a regulator that does not exist, each line worked out again from the policy and claims records. No real return format is modelled. |
| 14 | Renaming existing status values and ids | Open on purpose. The values the 31 agents read are kept. |
| 15 | OAuth, idempotency keys, checksums, versioned paths | Open on purpose. |

Three choices keep the new parts apart from any one product:

- The names of resources, fields and status values are the simulator's own plain words (`past_due`, `send_notice_of_cancellation`, `unapplied_amount`). The research shaped what exists and how it moves, not what it is called.
- Day counts and money limits (5 days to a reminder, 10 more to a notice, 15 days' notice, 30 days to reinstate, the refund and write-off limits) are Thornmere's own rules, written as numbered records. They are of the order the public sources describe and are taken from none of them.
- Where the open products disagree (a payment as one record or as a payment with its applications; a reserve as a line or as a transaction), the simulator takes the smaller shape that still lets the system do the sums.
