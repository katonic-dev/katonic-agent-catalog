# The systems a real bank runs, and how this simulator compares

Meridian Trust Bank is simulated. This page is research: it describes the software a real bank runs, what the publicly documented APIs of those products and standards look like, and where the simulated bank in this folder differs from them. It is here so that changes to the simulator can be checked against how real systems behave.

Three things to know before reading:

- **Vendor, product and scheme names appear on this page only, as references.** The simulator's code, operations and data name no vendor, no product and no real payment or card scheme, and nothing in this repository is a tested integration with one. One vendor named on this page, MeridianLink, shares a word with the simulated bank's name by chance: the two have nothing to do with each other.
- **Nothing was copied.** Field names, paths and status values are quoted as facts about public documentation. No specification, schema or documentation text was copied into the simulator. The simulator models the shape of these systems in its own words.
- **Every claim carries its source and how it was read.** A source is marked as opened (the page was fetched and read), as a search result only (a search returned the address and a summary, and the page itself was not read), or as general knowledge (no source, so treat it as a suggestion and not a fact). Where a vendor's API documentation sits behind a login, the page says so and guesses nothing. Where nothing could be read on a system, its section says so.

Researched on 17 December 2026 from public sources only: vendor documentation sites, developer portals, public OpenAPI files, published guides, regulators, payment schemes and standards bodies.

## How this page is laid out

Part 1 is the research, in four slices. Each slice has one section for each system, with a table of products, what their public APIs look like, the shapes worth modelling, the sources and a note on confidence. Part 2 compares the research with the simulator and ranks the gaps. Part 3 says which gaps the simulator covers.

| System of a real bank | Where it is covered |
|---|---|
| Core banking: customers, deposit accounts, products, balances and transactions | Slice A, section 1 |
| Open banking: account information and payment initiation | Slice A, section 2 |
| The name check before a payment (confirmation of payee) | Slice A, section 3 |
| Dormancy and account closure | Slice A, section 4 |
| Payment hubs and payment operations | Slice B, section 1 |
| Payment messages, with their status and reason codes | Slice B, section 2 |
| Payment schemes: credit transfers, instant payments, bulk credits and wires | Slice B, section 3 |
| Direct debits and standing orders | Slice B, sections 4 and 5. As resources of an account: slice A, section 2 |
| Card issuer processing: authorisation, clearing, holds, card states and controls | Slice B, section 6 |
| Card disputes and chargebacks | Slice B, section 7 |
| Loan origination and credit decisioning | Slice C, section 1 |
| Loan servicing | Slice C, section 2 |
| Collections and recoveries | Slice C, section 3 |
| Credit bureau data and expected credit loss staging | Slice C, sections 4 and 5 |
| Customer onboarding and know your customer | Slice C, section 6 |
| Sanctions and politically exposed person screening | Slice C, section 7 |
| Transaction monitoring and suspicious activity reports | Slice C, section 8 |
| Fraud and the reimbursement of scams | Slice C, section 9 |
| General ledger and control accounts | Slice D, section 1 |
| Reconciliation and statement formats | Slice D, section 2 |
| Treasury and liquidity | Slice D, section 3 |
| Regulatory reporting and deposit guarantee files | Slice D, section 4 |
| Customer relationship management and complaints | Slice D, section 5 |
| IT service management and operational resilience | Slice D, section 6 |
| Documents and correspondence | Slice D, section 7 |
| API conventions across vendors (paging, errors, safe retries, versions) | Slice A, section 5 |

Source tags such as `[MB6]` are local to a slice: each slice ends with its own source list.

## The short version

- **Few vendors publish their API.** Of eleven core banking vendors checked, four publish documentation that can be read without signing in (Mambu, Apache Fineract, Jack Henry and Oracle). Of eight payment platforms, four are open (Form3, Modern Treasury, Stripe Treasury and Wise Platform). The four card issuer processors checked (Marqeta, Stripe Issuing, Adyen Issuing and Galileo) and the identity verification services are open. The rest is closed or could not be read: the other core vendors, the reconciliation, treasury and regulatory reporting products (one treasury product aside), collections platforms, the contents of credit bureau reports, most transaction monitoring suites and the bank fraud vendors.
- **The standards and the rule makers carry the most detail.** The open banking standards, the ISO 20022 message catalogue with its code sets, the SEPA rulebooks, one card scheme's published rules, the public formats of a suspicious activity report, and the regulators' own material (the liquidity ratios, the reporting package, the fields of a single customer view, the time limits for complaints) are documented field by field.
- **The open sources agree on the shapes.** An account has several balances at once, and a hold is a record of its own. A product is its own resource and the account points at it. A payment moves through statuses with a reason code for each rejection or return. A direct debit rests on a mandate, and the payer can have a collection back. A card payment is an authorisation followed by a clearing record, and a dispute is a staged process with a time limit for each side. A loan has a schedule, each repayment is split into its parts, and arrears are counted in days past due. Lists are paged, references are ids, and state changes are named actions that are refused when the state does not allow them.

# Part 1: the research

## A. Core banking and open banking

Scope: core banking for deposits and accounts (customers, deposit accounts, products, transactions, holds and blocks, interest, fees, overdrafts, account states), open banking standards for account information and payment initiation, confirmation of payee, and dormancy and closure rules. Research date: 17 Dec 2026. Public sources only.

**How to read the source tags.** Every claim carries a tag such as `[MB6]` or `[OB9]`. The source list at the end gives the exact URL and whether the page was **opened** (fetched and read) or is a **search result only** (the search engine returned the URL and a summary, but the page was not read). Where a fetch was refused, the list says so. Anything marked *general knowledge, unverified* comes from no source at all and should be treated as a design suggestion, not a fact. The "Who typically uses it" columns, and the product names in rows marked gated, are *general knowledge, unverified* throughout.

**Overall finding.** Eleven core banking vendors were checked. Four publish API documentation that can be read without signing in: Mambu (complete OpenAPI files), Apache Fineract (open source: documentation and code), Jack Henry (jackhenry.dev: a REST reference for its Digital Core and a SOAP reference for jXchange) and Oracle (docs.oracle.com: user manuals, a REST guide for FLEXCUBE and guides for its newer accounts service). Temenos publishes a readable catalogue and tutorials, but its per-service reference pages returned HTTP 403. Thought Machine and 10x redirect to a sign-in. Finastra, FIS, Fiserv and Infosys Finacle could not be read (script-only portal, HTTP 403, bot check, HTTP 403): no endpoint-level facts could be verified for them. The open banking standards are public field by field (UK Open Banking, Berlin Group NextGenPSD2, Australian Consumer Data Standards, the EPC Verification Of Payee API). FDX needs registration, so a public implementation profile was read in its place. The UK Confirmation of Payee scheme documents are not public: its reason codes were verified from two third-party API guides.

---

### 1. Core banking: customers, deposit accounts, products and transactions

**What it does.** The core banking system is the system of record for customers and their accounts. For deposits it holds the product definition (interest, fees, limits, overdraft), opens an account for a customer under a product, posts every money movement as a transaction, keeps several balances per account (booked, available, held), places holds and blocks, accrues and pays interest, charges fees, and moves the account through states from application to closure. Channels, payments and cards all post into it.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Mambu (API v2) | Mambu | Digital banks, lenders, fintechs | Yes, open docs and OpenAPI files | REST/JSON at `https://TENANT_NAME.mambu.com/api` (sandbox host `TENANT_NAME.sandbox.mambu.com`). Version chosen by `Accept: application/vnd.mambu.v2+json`. Basic auth, or an `apikey` header (early access). Business actions are POSTs on colon sub-paths (`/deposits/{depositAccountId}:changeState`). | [MB1] [MB2] [MB6] |
| Apache Fineract | Apache Software Foundation | Microfinance institutions, credit unions, fintechs building on open source | Yes, open docs and source code | REST/JSON at `https://DomainName/api/v1/`, tenant chosen by header `X-Mifos-Platform-TenantId`. State changes are commands: `POST /savingsaccounts/{id}?command=approve`. | [FN1] |
| Digital Core (Account Services) | Jack Henry | US community banks and credit unions | Yes, open reference | REST/JSON under `/a/api/acct-svcs/v1/{InstitutionUniversalId}/...`: accounts, products, transactions, holds, interest accrual, stop payments, dormancy and escheat settings. OpenID Connect with scopes such as `https://jackhenry.com/acct-svcs/accounts.read`. | [JH1] [JH2] |
| jXchange (SOAP, in front of SilverLake, CIF 20/20, Core Director) | Jack Henry | US community banks | Yes, open reference (SOAP). The REST pages list three providers only | One SOAP operation per verb: Account Inquiry (`AcctInq`), Account Search, Account History Search (`AcctHistSrch`), Account Add, Account Modification, Transfer Add, Stop Check Add, Customer Inquiry. The header carries `InstRtId` (routing number) and `InstEnv`. | [JH7] [JH9] |
| Banno Consumer API | Jack Henry | Digital banking front ends of the same institutions | Yes, open docs | `GET /a/consumer/api/{API_VERSION}/users/{user_id}/accounts` and `.../accounts/{account_id}/transactions`. OAuth 2.0 authorization code with OpenID Connect. | [JH8] |
| FLEXCUBE Universal Banking | Oracle | Mid-size and large retail and corporate banks | Partly: user manuals and a REST services guide are open | REST guide (release 12.4): GET and POST only, URLs such as `/AccountService/v12.3/accounts/casaBalance/{accountNumber}`, headers `userId`, `password`, `msgId`, `branch`, `source`. Each POST wraps an older service operation (`CreateAmtBlk`, `CreateContract`, `CreateSingleJrnl`, `CreateStopPayments`). | [OR1] |
| Oracle Banking Retail Accounts (Accounts Cloud Service) | Oracle | Banks moving current and savings accounts to Oracle's newer services | Partly: guides are open. Release notes point to a Swagger reference that was not found | Guides name an "Account Service API" and a "Deposit Account Service API" with PUT, POST and GET, and list the end-of-day batch jobs by name. No endpoint paths on the pages read. | [OR3] [OR5] |
| Transact (core banking) | Temenos | Banks of all sizes | Catalogue and tutorials open. Per-service reference returned HTTP 403 | Catalogue groups services as `holdings` (107), `order` (43), `party` (29), `product` (10), `reference` (64). A tutorial shows `https://api.temenos.com/api/v1.0.0/holdings/accounts/{accountId}` and a response split into `header` and `body`. | [TE1] [TE2] [TE3] |
| Vault Core | Thought Machine | Large banks and new digital banks | Gated; not verified | docs.thoughtmachine.net redirects to a sign-in. The public product page mentions smart contracts, one ledger and event streaming, with no API reference. A third-party index describes a Core API, a Postings API and a Kafka streaming API. | [TM1] [TM2] [TM3] |
| Essence, Phoenix and other cores (FusionFabric.cloud) | Finastra | Community banks and credit unions, mid-size banks | Catalogue not readable; not verified | The portal returned only a loading shell. An open platform page shows one example path, `https://api.fusionfabric.cloud/retail/v1/accounts`, semantic versioning, and maturity levels DRAFT, BETA, GA, DEPRECATED. Tutorials say the catalogue needs a sign-in. | [FA1] [FA2] [FA3] |
| IBS, Horizon, Modern Banking Platform (Code Connect) | FIS | US banks of all sizes | Gated; not verified | Portal returned HTTP 403. Its help pages say API groups are listed publicly but individual APIs need a registered account. | [FS1] [FS2] |
| Banking Hub (in front of several Fiserv cores) | Fiserv | US banks and credit unions | Could not be read; not verified | The product page came back empty and the docs URL redirected to a bot check. A third-party catalogue lists Accounts, Transactions and Transfers APIs. | [FV1] [FV2] |
| SuperCore | 10x Banking | Large banks building new propositions | Gated; not verified | docs.10xbanking.com redirects to a ReadMe sign-in. | [TX1] [TX2] |
| Finacle | Infosys (EdgeVerve) | Large banks in Asia, the Middle East and Africa | Gated; not verified | Product page returned HTTP 403. Search results describe an "API Connect" product with a developer portal for a bank's own partners, and no public reference. | [FC1] |

#### Shapes worth modelling

**Resource families.** Mambu's API v2 lists Clients, Groups, Deposits (products, accounts, transactions), Loans, Cards, Credit Arrangements, Journal Entries, General Ledger Accounts, Transaction Channels, Branches, Centres, Tasks, Users [MB1]. Fineract: `clients`, `savingsproducts`, `savingsaccounts`, `savingsaccounts/{id}/transactions`, `savingsaccounts/{id}/charges`, `fixeddepositproducts`, `fixeddepositaccounts`, `recurringdepositproducts`, `recurringdepositaccounts`, `accounttransfers`, `standinginstructions` [FN1]. Jack Henry Digital Core account services: accounts, products, transactions, holds, floats, interest-accrual, fee-assessment, stop-payments, end-of-period, state-dormancy-escheat, tax withholding settings, with transfers, ACH, wires, general ledger and entity management as separate sections [JH1] [JH2]. In all three the product is its own resource and the account points at it (`productTypeKey`, `productId`).

**Deposit account states.**

| Source | Field | Values |
|---|---|---|
| Mambu | `accountState` (read-only) | `PENDING_APPROVAL`, `APPROVED`, `ACTIVE`, `ACTIVE_IN_ARREARS`, `MATURED`, `LOCKED`, `DORMANT`, `CLOSED`, `CLOSED_WRITTEN_OFF`, `WITHDRAWN`, `CLOSED_REJECTED` [MB6] |
| Fineract | `status` (id, code, value) | 100 submitted and pending approval, 200 approved, 300 active, 303 transfer in progress, 304 transfer on hold, 400 withdrawn by applicant, 500 rejected, 600 closed, 700 premature closure, 800 matured [FN2] |
| Fineract | `subStatus` | 0 none, 100 inactive, 200 dormant, 300 escheat, 400 block, 500 blockCredit, 600 blockDebit [FN3] |
| Jack Henry Digital Core | `accountStatus` | `new`, `active`, `inactive`, `restricted`, `no_debits`, `no_credits`, `dormant`, `escheat`, `pending_close`, `closed`, `charged_off` [JH2] |
| Oracle FLEXCUBE | status flags (several can apply at once) | No Debits, No Credits, Debit Override, Credit Override, Stop Payments, Dormant, Frozen, Posting Allowed, Status Change Automatic [OR2] |
| Oracle Banking Retail Accounts | Account Status | Active, Inactive, Dormant [OR4] |
| Jack Henry jXchange | `AcctStat` with `AcctStatDesc` | Value lists differ by core (the page links to one list per core). Example in the docs: 4, "New Loan" [JH7] |

Two designs appear: one state field that mixes lifecycle and restriction (Mambu, Jack Henry), or a lifecycle status plus a separate restriction field (Fineract status and sub-status, FLEXCUBE flags). The second lets an account be active and debit-blocked, or active and dormant, at once.

**Lifecycle (Mambu, as documented)** [MB12] [MB6]:

| From | To | Trigger |
|---|---|---|
| (new application) | Pending Approval | account created |
| Pending Approval | Approved | action `APPROVE` (undo with `UNDO_APPROVE`) |
| Pending Approval | Closed (Rejected) or Closed (Withdrawn) | `CLOSE_REJECT`, `CLOSE_WITHDRAW` |
| Approved | Active | first deposit, withdrawal or transfer is posted. Can be undone only if no transactions exist |
| Active | Dormant | automatic, after the product's dormancy period with no deposits, withdrawals or transfers |
| Dormant | Active | a transaction posted by an authorised user |
| Active, Dormant or In Arrears | Locked | `LOCK`. `UNLOCK` returns it to Active |
| Active | In Arrears (`ACTIVE_IN_ARREARS`) | negative balance after the overdraft expiry date, or above a reduced limit. Clears automatically when covered |
| In Arrears | Closed (Written-Off) | `CLOSE_WRITE_OFF` |
| Active (fixed deposit, savings plan) | Matured | maturity date reached, after `:startMaturity` |
| Active or Matured | Closed | `CLOSE`, only with a zero balance. `:reopen` returns a closed account to Active |

**State changes as named actions.** Mambu: `POST /deposits/{depositAccountId}:changeState` with `action` = `APPROVE`, `UNDO_APPROVE`, `LOCK`, `UNLOCK`, `CLOSE`, `CLOSE_WITHDRAW`, `CLOSE_REJECT`, `CLOSE_WRITE_OFF` and `notes`. Separate POSTs: `:reopen`, `:startMaturity` (`maturityDate`), `:undoMaturity`, `:applyInterest`, `:changeInterestRate` (`interestRate`, `valueDate`), `:changeWithholdingTax`, `:transferOwnership` (`targetHolderKey`) [MB6]. Fineract: `POST /savingsaccounts/{id}?command=` with `approve`, `undoApproval`, `reject`, `withdrawnByApplicant`, `activate`, `close`, `calculateInterest`, `postInterest`, `block`, `unblock`, `blockCredit`, `unblockCredit`, `blockDebit`, `unblockDebit`, `updateWithHoldTax`, `assignSavingsOfficer`, `unassignSavingsOfficer` [FN1]. Digital Core: `PATCH .../accounts/{AccountId}` sets `accountStatus` to `active`, `inactive`, `restricted`, `no_debits`, `no_credits`, `dormant` or `escheat` with an optional `effectiveDate` (`new`, `pending_close`, `closed` and `charged_off` cannot be set this way), and `PATCH .../accounts/{AccountId}/dates` sets the dated fields [JH2].

**Account fields and identifiers.**

- Mambu `DepositAccount`: required `accountHolderKey`, `accountHolderType` (`CLIENT`, `GROUP`), `name`, `productTypeKey`. `accountType` = `CURRENT_ACCOUNT`, `REGULAR_SAVINGS`, `FIXED_DEPOSIT`, `SAVINGS_PLAN`, `INVESTOR_ACCOUNT`. Dates: `creationDate`, `approvedDate`, `activationDate`, `lockedDate`, `maturityDate`, `closedDate`, `lastInterestCalculationDate`, `lastSetToArrearsDate`. Nested: `balances`, `accruedAmounts`, `interestSettings`, `overdraftSettings` (`allowOverdraft`, `overdraftLimit`, `overdraftExpiryDate`), `overdraftInterestSettings`, `internalControls` (`maxDepositBalance`, `maxWithdrawalAmount`, `recommendedDepositAmount`, `targetAmount`), `linkedSettlementAccountKeys`, `ownershipHistory` [MB6]. Every object has two ids: a read-only `encodedKey` and a readable `id` whose format comes from the product (`newAccountSettings.idGeneratorType` = `INCREMENTAL_NUMBER` or `RANDOM_PATTERN`, with `idPattern`) [MB6] [MB8].
- Fineract: numeric `id`, `account_no` (20 characters), `external_id`, a dated column for each step (`submittedon_date`, `approvedon_date`, `activatedon_date`, `closedon_date`, `rejectedon_date`, `withdrawnon_date`), `lockedin_until_date_derived`, and a `version` column [FN5]. Every write carries `locale` and `dateFormat` [FN1].
- Digital Core: UUID `id`, `accountNumber` (6 to 34 characters), `accountType` (`checking`, `savings`), `productId`, `cycleDay` (1 to 31), `openedDate`, `closedDate`, `dormantDate`, `escheatDate`, `inactiveDate`, `chargedOffDate`, `chargedOffAmount`, `overdraftLimit`, `autoClose`, `regEOptIn` (`decline`, `accept`, `ineligible`), `waiveOdNsfFees`, `waiveServiceCharge`, `federalWithholdingFlag`, `stateWithholdingFlag`, `interestRate`. Create needs `accountNumber`, `productId`, `entityId`, `relationshipTypeId` [JH2].
- FLEXCUBE: the account number follows a bank-wide mask (account class, customer number, serial number, currency) and ends in a system-generated check digit. REST account fields: `custNo`, `custAcNo`, `ccy`, `accStatus`, `acStatCrOvd`, `acStatDrOvd`, `minReqdBal`, `ibanAcNo`, `acOpenDate`, `accountType`, `acStmtCycle`, `branchCode` [OR1] [OR2].

**Balances.** No open source keeps a single balance.

- Mambu `balances` (all read-only): `totalBalance`, `availableBalance`, `forwardAvailableBalance`, `holdBalance`, `blockedBalance`, `lockedBalance`, `feesDue`, `overdraftAmount`, `overdraftInterestDue`, `technicalOverdraftAmount`, `technicalOverdraftInterestDue`. `accruedAmounts`: `interestAccrued`, `negativeInterestAccrued`, `overdraftInterestAccrued`, `technicalOverdraftInterestAccrued` [MB6].
- Fineract: `accountBalance` and `availableBalance` in the summary, with derived totals stored per account: `total_deposits_derived`, `total_withdrawals_derived`, `total_interest_earned_derived`, `total_interest_posted_derived`, `total_fees_charge_derived`, `total_overdraft_interest_derived`, `total_withhold_tax_derived`, `on_hold_funds_derived`, `total_savings_amount_on_hold` [FN1] [FN5].
- FLEXCUBE CASA balance: `openingBalance`, `currentBalance`, `availableBalance`, `blockedAmount` [OR1].
- Temenos account detail: `lockedAmount`, `availableFunds`, `openActualBalance`, `openClearedBalance`, `onlineClearedBalance`, `totalPendingDepositAmount`, `totalPendingWithdrawalAmount`, `outstandingOverdraftLimit`, `totalCredits`, `totalDebits` [TE3].
- jXchange returns `AvlBal` with a `calculated` attribute that names its parts, for example "CurBal HoldAmt Float ProtAmt ODLmt ODPrvlgAmt" [JH7].

**Products.** Mambu `DepositProduct`: `type` (the five account types), `state` (`ACTIVE`, `INACTIVE`), `category` (`PERSONAL_DEPOSIT`, `BUSINESS_DEPOSIT`, `DAILY_BANKING_ACCOUNTS`, `BUSINESS_BANKING_ACCOUNTS`, `STORED_VALUE_ACCOUNTS`, four `SHARIAH_...` values, `UNCATEGORIZED`). `internalControls`: `dormancyPeriodDays`, `maxWithdrawalAmount`, `openingBalance` (min, max, default), `recommendedDepositAmount`. `overdraftSettings`: `allowOverdraft`, `allowTechnicalOverdraft`, `maxOverdraftLimit`. `interestSettings`: `interestCalculationBalance` (`MINIMUM`, `AVERAGE`, `END_OF_DAY`, `MINIMUM_TO_END_OF_DAY`, `FRENCH_INTEREST_ACCRUAL`), `daysInYear` (`ACTUAL_365_FIXED`, `ACTUAL_360`, `ACTUAL_ACTUAL_ISDA`, `E30_360`, `E30_42_365`, `BUS_252`), `interestPaymentPoint` (`FIRST_DAY_OF_MONTH`, `EVERY_WEEK`, `EVERY_OTHER_WEEK`, `EVERY_MONTH`, `EVERY_3_MONTHS`, `ON_FIXED_DATES`, `DAILY`, `ANNUALLY`, `BI_ANNUALLY`, `ON_ACCOUNT_MATURITY`), `interestRateTerms` (`FIXED`, `TIERED`, `TIERED_PERIOD`, `TIERED_BAND`), `interestRateSource` (`FIXED_INTEREST_RATE`, `INDEX_INTEREST_RATE`), `collectInterestWhenLocked`, `interestPaidIntoAccount`. `feesSettings.fees[]`: `trigger` (`MANUAL`, `MONTHLY_FEE`, `ARBITRARY`), `amountCalculationMethod` (`FLAT`, `MAMBU_FUNCTION`), `applyDateMethod` (`MONTHLY_FROM_ACTIVATION`, `FIRST_OF_EVERY_MONTH`), `feeApplication` (`REQUIRED`, `OPTIONAL`). `maturitySettings` (`maturityPeriod`, unit `DAYS`, `WEEKS`, `MONTHS`), `taxSettings.withholdingTaxEnabled` [MB8] [MB6]. Fineract product: `nominalAnnualInterestRate`, `interestCompoundingPeriodType` (1 daily, 4 monthly), `interestPostingPeriodType` (4 monthly, 5 quarterly, 7 annually), `interestCalculationType` (1 daily balance, 2 average daily balance), `interestCalculationDaysInYearType` (360, 365), `minRequiredOpeningBalance`, `lockinPeriodFrequency`, `allowOverdraft`, `overdraftLimit`, `minRequiredBalance`, `enforceMinRequiredBalance`, `minBalanceForInterestCalculation`, `withHoldTax`, `withdrawalFeeForTransfers`, `accountingRule` (1 none, 2 cash based). Stored columns add `nominal_annual_interest_rate_overdraft`, `min_overdraft_for_interest_calculation`, `is_lien_allowed`, `max_allowed_lien_limit` [FN1] [FN5].

**Transactions.**

- Mambu posts money through typed sub-resources: `POST /deposits/{depositAccountId}/deposit-transactions`, `/withdrawal-transactions`, `/transfer-transactions` (`transferDetails.linkedAccountType` = `LOAN`, `DEPOSIT`), `/fee-transactions`, `/seizure-transactions`. Asynchronous forms (`/transactions/deposits`, `/transactions/withdrawals`) return 202, and `POST /deposits/deposit-transactions:bulk` returns 202 with a `Location` header. History: `GET /deposits/{depositAccountId}/transactions` or `POST /deposits/transactions:search`. Corrections go through `POST /deposits/transactions/{depositTransactionId}:adjust` (required `notes`), and most posting types have a matching adjustment or reversal type [MB7].
- Mambu `DepositTransaction` fields: `id`, `encodedKey`, `externalId`, `paymentOrderId`, `type`, `amount`, `currencyCode`, `valueDate`, `bookingDate`, `creationDate`, `parentAccountKey`, `affectedAmounts` (`fundsAmount`, `interestAmount`, `feesAmount`, `overdraftAmount`, `overdraftInterestAmount`, `technicalOverdraftAmount`), `accountBalances.totalBalance`, `transactionDetails.transactionChannelId`, `transferDetails`, `paymentDetails` (debtor, creditor, their accounts and agents, remittance information), `cardTransaction`, `holdExternalReferenceId`, `blockId`, `taxes`, `fees`, `adjustmentTransactionKey`, `originalTransactionKey`, `notes` [MB7].
- Mambu `type` (51 values): money types `DEPOSIT`, `WITHDRAWAL`, `TRANSFER`, `FEE_APPLIED`, `INTEREST_APPLIED`, `WITHHOLDING_TAX`, `SEIZED_AMOUNT`, `WRITE_OFF`, `IMPORT`; adjustments `ADJUSTMENT`, `WITHDRAWAL_ADJUSTMENT`, `TRANSFER_ADJUSTMENT`, `FEE_ADJUSTED`, `INTEREST_APPLIED_ADJUSTMENT`, `CARD_TRANSACTION_REVERSAL`; `REVERSAL_...` forms; `TRANSFER_SENT`, `TRANSFER_RECEIVED`; and non-money audit types `INTEREST_RATE_CHANGED`, `OVERDRAFT_LIMIT_CHANGED`, `OVERDRAFT_LIMIT_EXPIRED`, `BRANCH_CHANGED`, `ACCOUNT_HOLDER_CHANGED` [MB7].
- Fineract transaction type: 1 deposit, 2 withdrawal, 3 interestPosting, 4 withdrawalFee, 5 annualFee, 6 waiveCharge, 7 payCharge, 8 dividendPayout, 12 initiateTransfer, 13 approveTransfer, 14 withdrawTransfer, 15 rejectTransfer, 16 writtenoff, 17 overdraftInterest, 18 withholdTax, 19 escheat, 20 onHold, 21 release [FN4]. Posting: `POST /savingsaccounts/{id}/transactions?command=deposit` (or `withdrawal`, `holdAmount`) with `transactionDate`, `transactionAmount`, `paymentTypeId`; `POST .../transactions/{transactionId}?command=modify`, `undo` or `releaseAmount` [FN1].
- Digital Core transaction: `id`, `journalEntryId`, `journal`, `lineItemId`, `accountId`, `operationalPeriod` (format YYYYMMDDXX), `postedDate`, `effectiveDate`, `amount` (`value` as a string, `currencyType`), `debitCredit` (`debit`, `credit`), `description`, `runningBalance`. Search is `POST .../transactions/search` with `accountId`, `amountMin`, `amountMax`, `debitCredit`, `description`, `startDate`, `endDate` [JH5].
- jXchange `AcctHistSrch`: filters `StartDt`, `EndDt`, `LowAmt`, `HighAmt`, `ChkNumStart`, `ChkNumEnd`, `TrnType` (`D` debit, `C` credit), `MemoPostInc` (`Excl` by default, `Only`). Memo-posted items exist only until end-of-day processing, may have no `SeqNum`, and their `HistRecId` can change when they become hard-posted. The page advises showing them as pending [JH7].
- FLEXCUBE: three fixed queries for the last 10 debit, credit or all transactions (`acEntrySrNo`, `trnRefNo`, `lcyAmount`, `acCcy`, `valueDt`, `txnInitDate`), and `POST /SingleJournalService/v12.3/singleJrnl/createContract` for one debit or credit (`transactionCode`, `debitOrCredit`, `valDate`, `batchNo`, `amount`) [OR1].

**Holds and blocks.** Mambu separates three things. (1) Authorization holds at `/deposits/{depositAccountId}/authorizationholds` and `/cards/{cardReferenceToken}/authorizationholds` (with `:increase` and `:decrease`): `externalReferenceId`, `amount`, `advice`, `partial`, `cardAcceptor` (`mcc`, `name`, `city`, `country`), `creditDebitIndicator` (`DBIT`, `CRDT`), `source` (`CARD`, `ACCOUNT`), `customExpirationPeriod`, `status` = `PENDING`, `REVERSED`, `SETTLED`, `EXPIRED`. The card settlement posts at `/cards/{cardReferenceToken}/financialtransactions` and quotes `externalAuthorizationReferenceId`. (2) Block funds at `/deposits/{depositAccountId}/blocks`: `externalReferenceId`, `amount`, `notes`, `seizedAmount`, `state` = `PENDING`, `SEIZED`, `REMOVED`, `PARTIALLY_SEIZED`, taken by `POST .../seizure-transactions` (`blockId`, `amount`, `transactionChannelId`). (3) The whole-account `LOCK` [MB6] [MB7] [MB10]. Fineract: `holdAmount` and `releaseAmount` transaction commands, plus whole-account `block`, `blockCredit`, `blockDebit` with a stored `reason_for_block` [FN1] [FN5]. Digital Core: `POST .../holds` (`accountId`, `amount`, `expirationDate`, `description`), `GET .../accounts/{AccountId}/holds` (adds `preAuth`, `postedDate`), `POST .../holds/release`. Every hold has an expiry date [JH4]. FLEXCUBE: `POST /AmountBlockService/v12.3/amountBlock/create` (`account`, `amount`, `effectiveDate`, `txnBranch`) returns `amountBlockNum` and `transactionStatus`. Escrow blocks are a named block type with an expiry date [OR1] [OR2]. Oracle Banking Retail Accounts runs start-of-day jobs `ReleaseLegalAmountBlocks`, `CloseGarnishment` and `ReleaseUncollected` [OR3]. Temenos lists a "Funds Authorization Management" service (an approval creates a hold on the account) and reference data named "Posting Restrictions" and "Reserve Funds Types" [TE1].

**Interest and fees.** Mambu: accrued amounts sit on the account; `POST /deposits/{depositAccountId}:applyInterest` pays them; `POST /accounting/interestaccrual:search` returns accrual entries (`accountId`, `amount`, `bookingDate`, `entryType`, `glAccountId`, `productType`, `transactionId`); dated rate changes live at `/deposits/{depositAccountId}/interest-availabilities` with `type` = `INTEREST`, `OVERDRAFT`, `TECHNICAL_OVERDRAFT`; a fee is `POST .../fee-transactions` (`predefinedFeeKey`, `amount`) [MB6] [MB7] [MB11]. Fineract: `calculateInterest` and `postInterest` commands, and charges at `/savingsaccounts/{id}/charges` with commands `paycharge`, `waive`, `inactivate` and amounts `amountPaid`, `amountWaived`, `amountWrittenOff`, `amountOutstanding` [FN1]. Digital Core interest summary: `interestAccruedNotPaid`, `lastInterestPaidAmount`, `lastInterestPaidDate`, `interestPaidCurrentYTD`, `apyEarnedCTD`, `accumulatedBalanceCTDAPY`, `daysCTDAPY`, `federalTaxWithheld`, `stateTaxWithheld` [JH6]. Oracle Banking Retail Accounts end-of-day jobs: `OBRACC-IC` (accrue and liquidate interest), `OBRACC-IC-APYE` (annual percentage yield earned), `AccountTODLimit` (temporary overdraft renewal), `CourtesypayEvaluation`, `RegdViolationEvaluation`, `AccountStatusChange`, `GLHandoff`, `Statement` [OR3].

**Customers.** Mambu `Client`: required `firstName`, `lastName`; `state` = `PENDING_APPROVAL`, `INACTIVE`, `ACTIVE`, `EXITED`, `BLACKLISTED`, `REJECTED`; `birthDate`, `gender`, `emailAddress`, `mobilePhone`, `addresses[]`, `idDocuments[]` (`documentType`, `documentId`, `issuingAuthority`, `validUntil`), `assignedBranchKey`, `groupKeys`. An account holder can also be a `GROUP` [MB9]. FLEXCUBE customer: `customerNo`, `firstName`, `lastName`, `dob`, `nationality`, `kyc`, `customerType`, `customerCategory`, `uniqueIdName`, `uniqueIdValue`, `branchCode`, found by number, email, national id or mobile number [OR1]. Temenos: `partyIds[].partyId` on the account with a `partyRole` (example `OWNER`), and operating modes "Single Account", "Jointly", "Jointly or Survivor", "Either or Survivor" [TE3] [TE4].

**Confidence: high** for Mambu (OpenAPI files read directly), Fineract (docs plus source enumerations, read at tag 1.8.4, so newer releases may add values) and Jack Henry Digital Core. **Medium** for Oracle (an old REST guide plus manuals; the newer Swagger reference was not found), jXchange (long pages read in part) and Temenos (catalogue text and one tutorial). **Low** for Thought Machine, Finastra, FIS, Fiserv, 10x and Finacle: gated or unreadable, nothing verified beyond the access behaviour.

---

### 2. Open banking: account information and payment initiation

**What it does.** An open banking standard defines how a bank exposes a customer's accounts, balances and transactions to a licensed third party after the customer consents (account information), and how a third party asks the bank to pay from the customer's account (payment initiation). These standards are the most detailed public description of what a retail bank's account data looks like from outside the bank.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Read/Write API v3.1.11 and v4.0 | Open Banking Limited (UK) | UK banks and regulated third parties | Yes, open | REST/JSON under `/open-banking/v4.0/aisp/...` (also `pisp`, `cbpii`). Envelope `Data`, `Links`, `Meta`. v3.1.x uses readable enumeration names. v4.0 moves most to ISO 20022 four-letter codes kept in external code lists. | [OB1] to [OB21] |
| NextGenPSD2 XS2A Framework 1.3.16 | The Berlin Group | Banks in the EU and EEA | Yes, open OpenAPI file | REST/JSON under `/v1/...`: `/v1/accounts`, `/v1/consents`, `/v1/{payment-service}/{payment-product}`, `/v1/funds-confirmations`. Lower camel case fields, `_links` for navigation, `X-Request-ID` on every call. | [BG1] [BG2] |
| FDX API 6.4 | Financial Data Exchange | US and Canadian banks and data aggregators | Registration needed; not verified directly | "Get the Spec" leads to an observer sign-up and the developer portal is members only. A public implementation profile of FDX 6.3 was read instead: paths under `/fdx/v6`, `GET /accounts`, `GET /accounts/{accountId}/transactions`. | [FX1] [FX2] [FX3] |
| Consumer Data Standards, Banking APIs 1.36.0 | Data Standards Body (Australia) | Australian banks and accredited data recipients | Yes, open OpenAPI file | REST/JSON under `/banking/...`. Version negotiated by headers `x-v` and `x-min-v`. Envelope `data`, `links`, `meta`. Read only: no payment initiation. | [CD1] |

#### Shapes worth modelling

**Accounts.**

- UK: `GET /accounts`, `GET /accounts/{AccountId}`. Fields: `AccountId` (max 40), `Status`, `StatusUpdateDateTime`, `Currency`, `AccountType` and `AccountSubType` (v3.1.11) or `AccountCategory` and `AccountTypeCode` (v4.0), `Description`, `Nickname`, `OpeningDate`, `MaturityDate`, `SwitchStatus`, `Account[]` (`SchemeName`, `Identification`, `Name`, `SecondaryIdentification`), `Servicer` [OB1] [OB8]. v3.1.11 values: `Status` = `Enabled`, `Disabled`, `Deleted`, `ProForma`, `Pending`; `AccountType` = `Business`, `Personal`; `AccountSubType` = `ChargeCard`, `CreditCard`, `CurrentAccount`, `EMoney`, `Loan`, `Mortgage`, `PrePaidCard`, `Savings`; `SwitchStatus` = `UK.CASS.NotSwitched`, `UK.CASS.SwitchCompleted` [OB8]. Account `SchemeName` = `UK.OBIE.SortCodeAccountNumber` (6 digit sort code plus 8 digit account number in one string), `UK.OBIE.IBAN`, `UK.OBIE.BBAN`, `UK.OBIE.PAN`, `UK.OBIE.Paym`, `UK.OBIE.Wallet` [OB21] [OB1]. v4.0 examples: `Status` "Enabled", `AccountCategory` "Personal", `AccountTypeCode` "CACC" [OB1]. Account identifiers and the servicer are returned only with the `ReadAccountsDetail` permission [OB1].
- Berlin Group `accountDetails`: `resourceId`, `iban`, `bban`, `msisdn`, `currency`, `ownerName`, `name`, `displayName`, `product`, `cashAccountType`, `status` (`enabled`, `deleted`, `blocked`), `bic`, `linkedAccounts`, `usage` (`PRIV`, `ORGA`), `balances` [BG2].
- CDR `BankingAccountV3`: `accountId`, `creationDate`, `displayName`, `nickname`, `openStatus` (`OPEN`, `CLOSED`), `isOwned`, `accountOwnership` (`UNKNOWN`, `ONE_PARTY`, `TWO_PARTY`, `MANY_PARTY`, `OTHER`), `maskedNumber`, `productCategory`, `productName`. Detail adds `bsb`, `accountNumber`, `specificAccountUType` (`termDeposit`, `creditCard`, `loan`), `depositRate`, `lendingRate`, `features`, `fees`, `addresses`. `productCategory` = `BUSINESS_LOANS`, `BUY_NOW_PAY_LATER`, `CRED_AND_CHRG_CARDS`, `LEASES`, `MARGIN_LOANS`, `OVERDRAFTS`, `PERS_LOANS`, `REGULATED_TRUST_ACCOUNTS`, `RESIDENTIAL_MORTGAGES`, `TERM_DEPOSITS`, `TRADE_FINANCE`, `TRANS_AND_SAVINGS_ACCOUNTS`, `TRAVEL_CARDS`. Term deposit: `lodgementDate`, `maturityDate`, `maturityAmount`, `maturityInstructions` = `HOLD_ON_MATURITY`, `PAID_OUT_AT_MATURITY`, `ROLLED_OVER` [CD1].
- FDX (profile of 6.3): deposit `accountType` = `CHECKING`, `SAVINGS`, `CD`, `ESCROW`, `MONEYMARKET`, `HIGHINTERESTSAVINGSACCOUNT`, `FIRSTHOMESAVINGSACCOUNT`, `OTHERDEPOSIT`; `status` = `OPEN`, `CLOSED`, `PENDINGOPEN`, `PENDINGCLOSE`, `RESTRICTED`, `DELINQUENT`, `NEGATIVECURRENTBALANCE`, `PAID` [FX2].

**Balances.**

| Standard | Balance types | Other fields |
|---|---|---|
| UK v3.1.11 | `ClosingAvailable`, `ClosingBooked`, `ClosingCleared`, `Expected`, `ForwardAvailable`, `Information`, `InterimAvailable`, `InterimBooked`, `InterimCleared`, `OpeningAvailable`, `OpeningBooked`, `OpeningCleared`, `PreviouslyClosedBooked` | `CreditDebitIndicator` (`Credit`, `Debit`), `DateTime`, `Amount` (`Amount`, `Currency`), `CreditLine[]` (`Included`, `Type` = `Available`, `Credit`, `Emergency`, `Pre-Agreed`, `Temporary`, `Amount`) [OB9] |
| UK v4.0 | ISO codes from an external list. Examples use `ITAV`, `ITBD`, `CLAV`. The transactions page prints `CLAV`, `CLBS`, `XPCH`, `FWAV`, `INFO`, `ITAV`, `ITBD`, `OPAV`, `OPBD`, `PRCD` | Same shape, plus `LocalAmount` and a `SubType` on amounts [OB2] [OB3] |
| Berlin Group | `closingBooked`, `expected`, `openingBooked`, `interimAvailable`, `interimBooked`, `forwardAvailable`, `nonInvoiced` | `balanceAmount`, `creditLimitIncluded`, `lastChangeDateTime`, `referenceDate`, `lastCommittedTransaction` [BG2] |
| CDR | No type field: one object with `currentBalance`, `availableBalance`, `creditLimit`, `amortisedLimit` | `currency` (default `AUD`), `purses[]` [CD1] |
| FDX (profile) | `currentBalance` (posted transactions only), `availableBalance` (adjusted for pending) | [FX2] |

In the UK standard a balance amount is unsigned and `CreditDebitIndicator` carries the sign: the overdrawn example shows "100.00" with "Debit", and a zero balance counts as credit [OB9]. The Berlin Group defines `expected` as booked entries plus known pending items, `interimAvailable` as the available balance during the business day, and `closingBooked` as the booked balance at the end of the reporting period [BG2]. The same account normally returns several types at once, for example `InterimBooked` and `InterimAvailable` [OB2].

**Transactions.**

- UK: `GET /accounts/{AccountId}/transactions?fromBookingDateTime=...&toBookingDateTime=...`. Fields: `TransactionId`, `TransactionReference`, `StatementReference[]`, `CreditDebitIndicator`, `Status`, `TransactionMutability`, `BookingDateTime` (required), `ValueDateTime`, `TransactionInformation`, `Amount`, `ChargeAmount`, `CurrencyExchange`, `BankTransactionCode` (`Code`, `SubCode`), `ProprietaryBankTransactionCode` (`Code`, `Issuer`), `Balance` (after the entry), `MerchantDetails` (`MerchantName`, `MerchantCategoryCode`), `CreditorAccount`, `DebtorAccount`, `CardInstrument` [OB3]. `Status` = `Booked`, `Pending`, `Rejected` in v3.1.11 and `BOOK`, `PDNG` in v4.0. `TransactionMutability` = `Mutable`, `Immutable`: a pending entry is mutable, a booked entry without the field is immutable, and `BookingDateTime` holds the expected date until the entry is booked [OB3] [OB10]. Code examples: `ReceivedCreditTransfer` with `DomesticCreditTransfer`, `IssuedCreditTransfer` with `AutomaticTransfer`; proprietary `Transfer` or `DirectDebit` with issuer `AlphaBank`. `CardSchemeName` = `AmericanExpress`, `Diners`, `Discover`, `MasterCard`, `VISA`; `AuthorisationType` = `ConsumerDevice`, `Contactless`, `None`, `PIN` [OB10]. Counterparty and free-text fields need `ReadTransactionsDetail` [OB3].
- Berlin Group: `GET /v1/accounts/{account-id}/transactions` with `dateFrom`, `dateTo`, `entryReferenceFrom`, `deltaList`, `withBalance` and a booking status of `booked`, `pending`, `both`, `information` or `all`. The `accountReport` holds separate `booked`, `pending` and `information` arrays. Entry fields: `transactionId`, `entryReference`, `endToEndId`, `mandateId`, `checkId`, `creditorId`, `bookingDate`, `valueDate`, `transactionAmount`, `currencyExchange`, `creditorName`, `creditorAccount`, `debtorName`, `debtorAccount`, `remittanceInformationUnstructured`, `remittanceInformationStructured`, `additionalInformation`, `purposeCode`, `bankTransactionCode`, `proprietaryBankTransactionCode`, `balanceAfterTransaction`. The same endpoint can return camt.052, camt.053, camt.054, MT940 or MT942 [BG2].
- CDR `BankingTransactionV2`: `type` = `DIRECT_DEBIT`, `FEE`, `INTEREST_CHARGED`, `INTEREST_PAID`, `OTHER`, `PAYMENT`, `TRANSFER_INCOMING`, `TRANSFER_OUTGOING`; `status` = `PENDING`, `POSTED`; `postingDateTime` (required once posted), `valueDateTime`, `executionDateTime`; a signed `amount` (negative is outgoing); `description`, `reference`, `merchantName`, `merchantCategoryCode`, `billerCode`, `billerName`, `crn`, `apcaNumber`. `isDetailAvailable` points to `extendedData` (`payer`, `payee`, `extensionUType` = `nppPayload`, `service` = `X2P1`, `IFTI`, `BSCT`, `CATSCT`). Query: `oldest-time` (default 90 days before `newest-time`), `newest-time`, `min-amount`, `max-amount`, `text` [CD1].
- FDX (profile): `transactionId` (the pending and posted versions must differ), `referenceTransactionId`, `postedTimestamp` (required when `POSTED`), `transactionTimestamp`, `description`, `debitCreditMemo` = `CREDIT`, `DEBIT`, `MEMO` (amount is absolute), `status` = `AUTHORIZATION`, `MEMO`, `PENDING`, `POSTED`, `payee`, `checkNumber`. Deposit transaction types: `ADJUSTMENT`, `ATMDEPOSIT`, `ATMWITHDRAWAL`, `BILLPAYMENT`, `CHECK`, `DEPOSIT`, `DIRECTDEPOSIT`, `FEE`, `INTEREST`, `POSCREDIT`, `POSDEBIT`, `TRANSFER`, `WITHDRAWAL` [FX2].

**Standing orders, direct debits, scheduled payments, beneficiaries.**

- UK standing order: `StandingOrderId`, `Frequency`, `Reference`, `FirstPaymentDateTime`, `NextPaymentDateTime`, `LastPaymentDateTime`, `FinalPaymentDateTime`, `NumberOfPayments`, `StandingOrderStatusCode` (`Active`, `Inactive`), first, next, last and final payment amounts, `CreditorAccount`. `Frequency` is a coded string: `EvryDay`, `EvryWorkgDay`, `IntrvlDay:NN`, `IntrvlWkDay:WW:DD`, `WkInMnthDay:WW:DD`, `IntrvlMnthDay:MM:DD`, `QtrDay:ENGLISH` (or `SCOTTISH`, `RECEIVED`), `NotKnown` [OB11].
- UK direct debit: `DirectDebitId`, `MandateIdentification`, `DirectDebitStatusCode` (`Active`, `Inactive`), `Name`, `PreviousPaymentDateTime`, `PreviousPaymentAmount`, `Frequency` = `UK.OBIE.Annual`, `UK.OBIE.Daily`, `UK.OBIE.Fortnightly`, `UK.OBIE.HalfYearly`, `UK.OBIE.Monthly`, `UK.OBIE.NotKnown`, `UK.OBIE.Quarterly`, `UK.OBIE.Weekly` [OB12] [OB21].
- UK scheduled payment: `ScheduledPaymentId`, `ScheduledPaymentDateTime`, `ScheduledType` (`Arrival`, `Execution`), `Reference`, `DebtorReference`, `InstructedAmount`, `CreditorAccount` [OB13]. Beneficiary: `BeneficiaryId`, `BeneficiaryType` (`Trusted`, `Ordinary`), `Reference`, `CreditorAccount` [OB14].
- CDR: direct debit authorisations (`authorisedEntity` with `description`, `financialInstitution`, `abn`, `acn`, `arbn`; `lastDebitDateTime`, `lastDebitAmount`), scheduled payments (`status` = `ACTIVE`, `INACTIVE`, `SKIP`; `recurrenceUType` = `onceOff`, `intervalSchedule`, `lastWeekDay`, `eventBased`; `nonBusinessDayTreatment` = `AFTER`, `BEFORE`, `ON`, `ONLY`), payees (`type` = `BILLER`, `DIGITAL_WALLET`, `DOMESTIC`, `INTERNATIONAL`) [CD1].
- Berlin Group periodic payment: `startDate`, `endDate`, `frequency`, `dayOfExecution`, `executionRule` (`following`, `preceding`), `monthsOfExecution` [BG2].

**Statements and products.** UK statement: `StatementId`, `Type` = `AccountClosure`, `AccountOpening`, `Annual`, `Interim`, `RegularPeriodic`; `StartDateTime`, `EndDateTime`, `CreationDateTime`; arrays `StatementFee`, `StatementInterest`, `StatementAmount`, `StatementDateTime`, `StatementRate`, `StatementValue`, each with a namespaced type such as `UK.OBIE.ClosingBalance`, `UK.OBIE.PreviousClosingBalance`, `UK.OBIE.AvailableBalance`, `UK.OBIE.CreditLimit`, `UK.OBIE.MinimumPaymentDue`, `UK.OBIE.PaymentDue`, `UK.OBIE.NextStatement`; the document itself at `/accounts/{AccountId}/statements/{StatementId}/file` [OB15] [OB21]. UK product: `ProductId`, `ProductName`, `ProductType` = `BusinessCurrentAccount`, `CommercialCreditCard`, `Other`, `PersonalCurrentAccount`, `SMELoan` [OB16].

**Consents.** UK: `POST /account-access-consents` with `Permissions[]` (21 codes, for example `ReadAccountsBasic`, `ReadAccountsDetail`, `ReadBalances`, `ReadTransactionsBasic`, `ReadTransactionsDetail`, `ReadTransactionsCredits`, `ReadTransactionsDebits`, `ReadStandingOrdersDetail`, `ReadDirectDebits`, `ReadStatementsDetail`, `ReadPAN`), `ExpirationDateTime`, `TransactionFromDateTime`, `TransactionToDateTime`. Status: `AwaitingAuthorisation`, `Authorised`, `Rejected`, `Revoked` (v3.1.11) or `AWAU`, `AUTH`, `RJCT`, `CANC`, `EXPD` (v4.0). `DELETE` removes the consent and returns 204 [OB17] [OB7]. Berlin Group `consentStatus`: `received`, `rejected`, `valid`, `revokedByPsu`, `expired`, `terminatedByTpp`, `partiallyAuthorised`; the consent body has `access`, `recurringIndicator`, `validUntil`, `frequencyPerDay`, `combinedServiceIndicator` [BG2].

**Payment initiation: consent, then payment, each with its own status.**

| Step | UK call | Status values |
|---|---|---|
| 1. Create consent | `POST /domestic-payment-consents` with `Initiation` and `Risk` | v3.1.11: `AwaitingAuthorisation`, `Authorised`, `Rejected`, `Consumed`. v4.0: `AWAU`, `AUTH`, `RJCT`, `COND` [OB5] [OB18] |
| 2. Optional funds check | `GET /domestic-payment-consents/{ConsentId}/funds-confirmation` (only while authorised) | returns `FundsAvailableResult` (`FundsAvailableDateTime`, `FundsAvailable`); does not change the consent [OB18] |
| 3. Create payment | `POST /domestic-payments` repeating the same `Initiation` and `Risk` (a mismatch is a 400) | v3.1.11: `Pending`, `Rejected`, `AcceptedSettlementInProcess`, `AcceptedSettlementCompleted`, `AcceptedWithoutPosting`, `AcceptedCreditSettlementCompleted`. v4.0: `RCVD`, `PDNG`, `ACTC`, `PATC`, `ACCP`, `ACFC`, `ACSP`, `ACWC`, `ACSC`, `ACWP`, `ACCC`, `BLCK`, `RJCT` [OB6] [OB19] |
| 4. Poll | `GET /domestic-payments/{DomesticPaymentId}` and optional `/payment-details` | `MultiAuthorisation.Status` = `AwaitingFurtherAuthorisation`, `Authorised`, `Rejected` (v4.0 `AWAF`, `AUTH`, `RJCT`) with `NumberRequired`, `NumberReceived`, `ExpirationDateTime` [OB6] [OB19] |

`Initiation` fields: `InstructionIdentification` and `EndToEndIdentification` (max 35 each; the page notes Faster Payments carries 31 of the latter), `LocalInstrument`, `InstructedAmount`, optional `DebtorAccount`, `CreditorAccount` (with a required `Name`), `RemittanceInformation` (`Unstructured` max 140, `Reference` max 35, of which Faster Payments accepts 18) [OB5] [OB18]. Local instruments: `UK.OBIE.FPS`, `UK.OBIE.BACS`, `UK.OBIE.CHAPS`, `UK.OBIE.SWIFT`, `UK.OBIE.SEPACreditTransfer`, `UK.OBIE.SEPAInstantCreditTransfer`, `UK.OBIE.BalanceTransfer`, `UK.OBIE.MoneyTransfer`, `UK.OBIE.Paym`, `UK.OBIE.Euro1`, `UK.OBIE.Link`, `UK.OBIE.Target2` [OB21]. The response adds `Charges[]` (`ChargeBearer`, `Type` such as `UK.OBIE.CHAPSOut`, `Amount`), `ExpectedExecutionDateTime`, `ExpectedSettlementDateTime`, `Refund`, and `StatusReason[]` (`StatusReasonCode`, `StatusReasonDescription`, `Path`) in v4.0 [OB5] [OB6].

Berlin Group: `POST /v1/{payment-service}/{payment-product}` with `payment-service` = `payments`, `bulk-payments`, `periodic-payments` and `payment-product` = `sepa-credit-transfers`, `instant-sepa-credit-transfers`, `target-2-payments`, `cross-border-credit-transfers` (plus `pain.001-...` XML forms). `GET .../{paymentId}/status`, `DELETE` to cancel, and authorisation sub-resources with `scaStatus` = `received`, `psuIdentified`, `psuAuthenticated`, `scaMethodSelected`, `started`, `unconfirmed`, `finalised`, `failed`, `exempted`. `transactionStatus` = `ACCC`, `ACCP`, `ACSC`, `ACSP`, `ACTC`, `ACWC`, `ACWP`, `RCVD`, `PDNG`, `RJCT`, `CANC`, `ACFC`, `PATC`, `PART` (1.3.16 adds `RVCM`, `RVNC`, `RCVC`). Funds check: `POST /v1/funds-confirmations` [BG2].

**Confidence: high** for UK Open Banking, Berlin Group and CDR (specification pages and OpenAPI files read directly; the Berlin Group file was read to character 600,000 of 709,000). **Medium** for FDX: values come from one implementer's public profile of FDX 6.3, not from the FDX specification, and the current FDX release is 6.4. The meaning of each ISO four-letter status code was not on the pages read.

---

### 3. Confirmation of Payee and name checking

**What it does.** Before a customer sends money to a new payee, the paying bank asks the payee's bank whether the name the customer typed matches the name on the destination account. The answer is a match, a close match (often with the real name), no match, or "could not check". The customer then decides whether to go ahead.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Confirmation of Payee (CoP) | Pay.UK | UK banks and payment firms, before Faster Payments and CHAPS payments | Scheme documents not public; codes verified from two third-party API guides | A peer-to-peer API between payment firms with no central infrastructure, plus a directory of participants. Checks the account name, with a personal or business account indicator. | [CP1] [CP2] [CP3] |
| Verification Of Payee API (EPC103-24 v1.1.1, effective 20 Sep 2026) | European Payments Council | Payment firms in SEPA, before SEPA credit transfers | Yes, open PDF | `POST /vop/v1/payee-verifications` with headers `X-Request-ID` (UUID) and `X-Request-Timestamp`. Request: `party`, `partyAccount` (IBAN), `partyAgent`, `unstructuredRemittanceInformation`. Response: `partyNameMatch` or `partyIdMatch`, and `matchedName`. Errors follow RFC 7807. | [CP4] |
| Party verification in NextGenPSD2 1.3.16 | The Berlin Group | Third parties calling a bank | Yes, open | `POST /v1/payee-verifications` (also `payer-verifications`, `party-verifications`, and bulk forms with a status of `recieved` (as spelt in the file), `pending`, `rejected`, `completed`). | [BG2] |

#### Shapes worth modelling

**Result codes.**

| Outcome | UK CoP reason code [CP2] [CP3] | EPC VOP code [CP4] |
|---|---|---|
| Match | none (the result is a plain match) | `MTCH` |
| Close match, real name returned | `MBAM` | `CMTC`, with `matchedName` (sent only for a close match) |
| Name matches, wrong account type | `BANM` (payer said personal, account is business), `PANM` (payer said business, account is personal) | no equivalent |
| Close match and wrong account type, real name returned | `BAMM` (account is business), `PAMM` (account is personal) | no equivalent |
| No match | `ANNM` | `NMTC` |
| Account not found | `AC01` | not on the pages read |
| Could not check | `IVCR` (secondary reference not found), `ACNS` (account type not supported), `OPTO` (payee opted out), `CASS` (account was switched), `SCNS` (sort code not supported) | `NOAP` (verification not possible, returned with HTTP 200) |

The EPC API can also check an identifier (such as an LEI or VAT number) against an IBAN in place of the name, with `partyIdMatch` = `MTCH`, `NMTC`, `NOAP` [CP4]. The Berlin Group file defines the same two code sets (`PartyNameMatchCode`, `PartyIdentificationMatchCode`) [BG2]. One UK guide shows the follow-up: after a close match the client resubmits with the suggested name accepted [CP3]. Showing a warning and recording the customer's decision to proceed after a no match is *general knowledge, unverified*.

**Confidence: high** for the EPC codes (specification read). **Medium** for the UK codes: two independent third-party guides agree, and one attributes the codes to the Pay.UK scheme, but the Pay.UK specification itself was not available.

---

### 4. Dormancy, inactivity and account closure

**What it does.** An account with no customer activity for a set time is marked inactive, then dormant, and in some jurisdictions the balance is finally handed to the state (escheatment, or unclaimed money). Dormant accounts are restricted and need a transaction or a manual step to wake them. Closure pays out interest, takes fees, empties the balance and leaves a closed record that can still be read.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Deposit products and accounts | Mambu | as section 1 | Yes | One day count on the product, an automatic `DORMANT` state, close actions on `:changeState`. | [MB6] [MB8] [MB12] |
| Savings products and accounts | Apache Fineract | as section 1 | Yes | Three day counts on the product, a sub-status on the account, a `close` command. | [FN1] [FN3] [FN5] |
| Digital Core state dormancy and escheat settings | Jack Henry | as section 1 | Yes | `/a/api/acct-svcs/v1/{InstitutionUniversalId}/state-dormancy-escheat`: create, list, get, update, delete one setting per US state. | [JH3] |
| FLEXCUBE and Oracle Banking Retail Accounts | Oracle | as section 1 | Manuals open | Dormancy days on the account class or state group, batch jobs, a manual status screen. | [OR2] [OR3] [OR4] |
| Open banking standards | as section 2 | as section 2 | Yes | Only the outcome is visible: an account status, an open or closed flag, a closure statement. | [OB8] [OB15] [BG2] [CD1] [FX2] |

#### Shapes worth modelling

| Source | Inactivity and dormancy | Closure |
|---|---|---|
| Mambu | Product `internalControls.dormancyPeriodDays`. The account becomes `DORMANT` automatically after that period with no deposits, withdrawals or transfers; interest and automated transactions stop. A transaction posted by an authorised user returns it to Active, and interest for the dormant period is then recalculated and applied [MB8] [MB12] | `CLOSE` needs a zero balance. `CLOSE_WITHDRAW` and `CLOSE_REJECT` end an application. `CLOSE_WRITE_OFF` closes an overdrawn account in arrears. `:reopen` reverses a closure. End states: `CLOSED`, `WITHDRAWN`, `CLOSED_REJECTED`, `CLOSED_WRITTEN_OFF` [MB6] [MB12] |
| Fineract | Product columns `is_dormancy_tracking_active`, `days_to_inactive`, `days_to_dormancy`, `days_to_escheat`. Sub-status 100 inactive, 200 dormant, 300 escheat. Transaction type 19 escheat [FN3] [FN4] [FN5] | `command=close` with `closedOnDate`, optional `withdrawBalance` (withdraw the running balance in the same step) and payment details; the result is status 600 closed. Fixed deposits: `prematureClose`, `calculatePrematureAmount`, and `onAccountClosureId` 100 withdraw deposit, 200 transfer to savings, 300 reinvest [FN1] |
| Jack Henry Digital Core | One setting per US state: `stateCode`, `inactiveDays`, `dormantDays`, `escheatDays` (each "the number of days before an account is" that status). The account carries `inactiveDate`, `dormantDate`, `escheatDate` and the statuses `inactive`, `dormant`, `escheat` [JH2] [JH3] | Statuses `pending_close`, `closed`, `charged_off`, an `autoClose` flag, `closedDate`. `POST .../accounts/{AccountId}/interest` posts unpaid accrued interest before the final funds transfer at closure; amounts under $0.01 are left to end-of-day processing [JH2] [JH6] |
| Oracle FLEXCUBE | The Dormant flag is set from the dormancy days on the account class. Reactivation rule per account: Debit, Credit, Any or Manual. Only transaction codes marked "Consider for Account Activity" count. Posting to a dormant account raises an override message [OR2] | Closing first asks to liquidate any pending interest products, then takes a close mode (with an offset account or an instrument to pay out the balance), books the withdrawal, deducts charges and marks the account closed. An "Account Auto Closed" flag exists [OR2] |
| Oracle Banking Retail Accounts | State group parameters by currency for inactive, dormancy and escheatment processing, chosen by the customer's residential state, with first and second notice days. Start-of-day jobs `Dormancy` and `Escheatment`. A manual screen moves an account between Active, Inactive and Dormant and shows "Dormant Since" or "Inactive Since"; the change goes for authorisation [OR3] [OR4] | Not on the pages read |
| UK Open Banking | No dormant value: `Status` is `Enabled`, `Disabled`, `Deleted`, `ProForma`, `Pending` [OB8] | Statement `Type` `AccountClosure`; a switched account shows `SwitchStatus` `UK.CASS.SwitchCompleted` [OB8] [OB15] |
| Berlin Group | account `status` `blocked` (for example for legal reasons) [BG2] | `deleted` (terminated) [BG2] |
| CDR | none | `openStatus` `CLOSED`, list filter `open-status` = `ALL`, `OPEN`, `CLOSED` [CD1] |
| FDX (profile) | `RESTRICTED` for a locked or limited account that is still open (returned with HTTP 200) [FX2] | `PENDINGCLOSE`, `CLOSED`; error code 705 "account is closed" with HTTP 409 [FX2] |
| Temenos | Tutorial text mentions a dashboard of inactive and dormant customers and posting restrictions; no fields were readable [TE4] | Catalogue text lists account closures under Account Management and a "Payoff calculation" service; no fields were readable [TE1] |

**Vendor-neutral flow.** last customer activity date -> inactive after N days -> dormant after M days (notices sent before each step) -> escheat after P days (balance moved to a holding ledger account, account closed) [JH3] [OR3] [OR4] [FN5]. Activity resets the clock: which transactions count is configuration (FLEXCUBE flags transaction codes; Mambu counts deposits, withdrawals and transfers) [OR2] [MB12]. Interest postings and fees not counting as customer activity, and the actual day counts per jurisdiction, are *general knowledge, unverified*. Closure order (stop new postings, pay accrued interest, take fees, pay out to zero, release holds, set closed with a date) is supported in parts by [JH6] [OR2] [MB12]; refusing closure while holds or blocks exist is *general knowledge, unverified*.

**Confidence: high** for the fields and state names (read directly). **Medium** for behaviour: only Mambu and FLEXCUBE describe what resets dormancy, and no source read gives the batch logic in full. **Low** for Temenos.

---

### 5. API conventions across the open sources

**What it does.** The same few conventions repeat: how lists are paged, what an error looks like, how a retried write is made safe, and how versions are chosen.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Mambu API v2 | Mambu | as section 1 | Yes | Offset paging with totals in headers; error list with numeric code and reason; `Idempotency-Key`. | [MB3] [MB4] [MB5] |
| Fineract | Apache | as section 1 | Yes | Offset paging with a wrapped page; error object with message keys. | [FN1] |
| Digital Core | Jack Henry | as section 1 | Yes | Offset paging with a `paging` object; `application/problem+json`. | [JH2] [JH5] |
| UK Read/Write API | Open Banking Limited | as section 2 | Yes | Link paging; error list with namespaced codes; `x-idempotency-key`. | [OB4] [OB20] [OB21] |
| NextGenPSD2 | Berlin Group | as section 2 | Yes | Link paging; `tppMessages`; `X-Request-ID`. | [BG2] |
| CDR Banking | Data Standards Body | as section 2 | Yes | Page number paging with totals; error list with `urn`. | [CD1] |

#### Shapes worth modelling

| Source | Paging | Error body | Safe retry and request ids |
|---|---|---|---|
| Mambu | `offset`, `limit` (default 50, max 1,000). `paginationDetails=ON` adds headers `items-limit`, `items-offset`, `items-total`. Search is `POST ...:search` with `filterCriteria[]` (`field`, `operator`, `value`, `secondValue`) and `sortingCriteria` (`field`, `order` = `ASC`, `DESC`). `detailsLevel` = `BASIC`, `FULL` [MB3] [MB6] | `errors[]` of `errorCode` (number), `errorReason`, `errorSource`. Reasons include `INVALID_PARAMETERS`, `INSUFFICIENT_BALANCE`, `ACCOUNT_IS_LOCKED`, `INVALID_DEPOSIT_ACCOUNT_STATE`, `INVALID_STATE_TRANSITION`, `MAXIMUM_WITHDRAWAL_AMOUNT_EXCEEDED`, `MAXIMUM_OVERDRAFT_LIMIT_EXCEEDED`, `EXTERNAL_ID_ALREADY_EXISTS`, `DUPLICATE_AUTHORIZATION_HOLD`, `BLOCK_FUND_DOES_NOT_EXIST` [MB5] [MB6] [MB7] | `Idempotency-Key` header, UUID v4, on POSTs. Kept six hours. A repeat returns the stored status and body. A repeat while the first is running returns 102 (moving to 409). Validation failures are not stored [MB4] |
| Fineract | `offset`, `limit` (default 200; zero or negative returns everything), `orderBy`, `sortOrder`. Page: `totalFilteredRecords`, `pageItems` [FN1] | `developerMessage`, `httpStatusCode`, `defaultUserMessage`, `userMessageGlobalisationCode`, `errors[]` (`parameterName`, `value`, `args`) [FN1] | An `Idempotency-Key` header is described on the project wiki [FN6, search result only] |
| Jack Henry Digital Core | `offset`, `count` (accounts: default and max 500; transactions: default 100), `sort=field:direction`. Response `paging` (`nextOffset`, `results`, `total`) [JH2] [JH5] | `application/problem+json`: `type` (for example `acct-svcs/bad-request`), `title`, `details[]`, `fieldDetails[]` (`field`, `detail`) [JH2] [JH4] | None on the pages read. Money is `{value, currencyType}` with `value` as a string [JH4] |
| Jack Henry jXchange | `SrchMsgRqHdr` with `MaxRec` and `Cursor` (send 0 first) [JH7] | not on the pages read | `jXLogTrackingId`, `BusCorrelId` in the header [JH7] |
| Oracle FLEXCUBE REST | None: fixed "last 10" queries [OR1] | A plain message such as "Invalid Account" or "Invalid Customer" [OR1] | `msgId` header, unique per request [OR1] |
| Temenos | Response `header` with `page_size`, `page_start`, `page_token`, `total_size` [TE3] | not on the pages read. A request can carry `override.overrideDetails[]` to accept warnings [TE3] | `header.id`, `status` ("success"), `transactionStatus` ("Live"), `audit` [TE3] |
| UK Open Banking | `Links` (`Self`, `First`, `Prev`, `Next`, `Last`) and `Meta` (`TotalPages`, `FirstAvailableDateTime`, `LastAvailableDateTime`). Suggested page size 25 to 1,000 [OB4] [OB20] | v3.1.11: `Code`, `Id`, `Message`, `Errors[]` (`ErrorCode`, `Message`, `Path`, `Url`), with 30 codes such as `UK.OBIE.Field.Missing`, `UK.OBIE.Resource.NotFound`, `UK.OBIE.Resource.InvalidConsentStatus`, `UK.OBIE.Rules.AfterCutOffDateTime`, `UK.OBIE.Unsupported.Scheme` (all 400), `UK.OBIE.Reauthenticate` (403), `UK.OBIE.Rules.ResourceAlreadyExists` (409). v4.0 uses short codes (`U003` bad date, `U009` consent not authorised) [OB20] [OB21] [OB4] | `x-idempotency-key`, max 40 characters, valid 24 hours; a repeat returns 201 with the current resource and the body must not change. `x-fapi-interaction-id` is echoed back. An unknown resource id is a 400, and no data is a 200 with an empty array [OB4] |
| Berlin Group | `_links` with `first`, `next`, `previous`, `last` [BG2] | `tppMessages[]` (`category` = `ERROR`, `WARNING`; `code`; `path`; `text`), or an RFC 7807 form (`type`, `title`, `detail`, `code`, `additionalErrors`). Codes include `FORMAT_ERROR`, `CONSENT_UNKNOWN`, `CONSENT_INVALID`, `CONSENT_EXPIRED`, `RESOURCE_UNKNOWN`, `RESOURCE_BLOCKED`, `PERIOD_INVALID`, `PAYMENT_FAILED`, `EXECUTION_DATE_INVALID`, `PRODUCT_INVALID`, `CANCELLATION_INVALID`, `STATUS_INVALID`, `ACCESS_EXCEEDED` (429), `FUNDS_NOT_AVAILABLE` [BG2] | `X-Request-ID` on every call [BG2] |
| CDR | `page`, `page-size` (default 25). `links` (`self`, `first`, `prev`, `next`, `last`), `meta` (`totalRecords`, `totalPages`) [CD1] | `errors[]` of `code`, `title`, `detail`, `meta.urn` [CD1] | `x-fapi-interaction-id`; version by `x-v` and `x-min-v` [CD1] |
| FDX (profile) | `limit` and an opaque `page.nextPageKey` (offset form deprecated) [FX2] | `code`, `message`, `debugMessage`. Codes 601, 602, 701 (account not found), 703, 704, 705 (account closed), 706, 500, 501, 503 [FX2] | not on the pages read |

**Confidence: high** for Mambu, UK Open Banking, Berlin Group and CDR. **Medium** for the rest (single pages or examples).

---

### Source list

**Mambu**
- [MB1] https://api.mambu.com/ (redirect notice), https://docs.mambu.com/api/ , https://docs.mambu.com/api/pages/api-v2/welcome/ , https://docs.mambu.com/llms.txt , https://docs.mambu.com/swagger_files/v2/index.json : opened
- [MB2] https://docs.mambu.com/api/pages/api-v2/base-urls/ , https://docs.mambu.com/api/pages/api-v2/versioning/ , https://docs.mambu.com/api/pages/api-v2/authentication/ : opened
- [MB3] https://docs.mambu.com/api/pages/api-v2/pagination/ : opened
- [MB4] https://docs.mambu.com/api/pages/api-v2/idempotency/ : opened
- [MB5] https://docs.mambu.com/api/pages/api-v2/responses/ : opened
- [MB6] https://docs.mambu.com/swagger_files/v2/deposits.json : opened (whole file, in parts)
- [MB7] https://docs.mambu.com/swagger_files/v2/deposits_transactions.json : opened (whole file, in parts)
- [MB8] https://docs.mambu.com/swagger_files/v2/depositproducts.json : opened (first 100,000 of 174,000 characters)
- [MB9] https://docs.mambu.com/swagger_files/v2/clients.json : opened (first 100,000 of 179,000 characters)
- [MB10] https://docs.mambu.com/swagger_files/v2/cards.json : opened (first 100,000 of 207,000 characters)
- [MB11] https://docs.mambu.com/swagger_files/v2/accounting_interestaccrual.json : opened (first 100,000 of 134,000 characters)
- [MB12] https://docs.mambu.com/md/docs/deposit-accounts-life-cycle-and-states.txt : opened

**Apache Fineract**
- [FN1] https://fineract.apache.org/docs/legacy/ : opened (characters 0 to 100,000 and 300,000 to 580,000 of 580,000)
- [FN2] https://raw.githubusercontent.com/apache/fineract/1.8.4/fineract-provider/src/main/java/org/apache/fineract/portfolio/savings/domain/SavingsAccountStatusType.java : opened
- [FN3] https://raw.githubusercontent.com/apache/fineract/1.8.4/fineract-provider/src/main/java/org/apache/fineract/portfolio/savings/domain/SavingsAccountSubStatusEnum.java : opened
- [FN4] https://raw.githubusercontent.com/apache/fineract/1.8.4/fineract-provider/src/main/java/org/apache/fineract/portfolio/savings/SavingsAccountTransactionType.java : opened
- [FN5] https://fineract.apache.org/docs/database/tables/m_savings_product.html , https://fineract.apache.org/docs/database/tables/m_savings_account.html : opened
- [FN6] https://cwiki.apache.org/confluence/display/FINERACT/Idempotency+-+API+Retry+Fault+Tolerance : search result only (two fetches timed out)

**Jack Henry**
- [JH1] https://jackhenry.dev/ , https://jackhenry.dev/digital-core-api-docs/ : opened
- [JH2] https://jackhenry.dev/digital-core-api-docs/account-services/api-reference/v1/accounts/ : opened (first 100,000 of 258,000 characters)
- [JH3] https://jackhenry.dev/digital-core-api-docs/account-services/api-reference/v1/state-dormancy-escheat/ : opened
- [JH4] https://jackhenry.dev/digital-core-api-docs/account-services/api-reference/v1/holds/ : opened
- [JH5] https://jackhenry.dev/digital-core-api-docs/account-services/api-reference/v1/transactions/ : opened
- [JH6] https://jackhenry.dev/digital-core-api-docs/account-services/api-reference/v1/interest-accrual/ : opened
- [JH7] https://jackhenry.dev/jxchange-soap/api-reference/core-services/ , https://jackhenry.dev/jxchange-soap/api-reference/core-services/acctinq/acctinq/ , https://jackhenry.dev/jxchange-soap/api-reference/core-services/accthistsrch/accthistsrch/ : opened (each in part)
- [JH8] https://jackhenry.dev/open-api-docs/consumer-api/getting-started/ , https://jackhenry.dev/open-api-docs/consumer-api/guides/accountsandtransactions/ : opened
- [JH9] https://jackhenry.dev/jxchange-rest/ , https://jackhenry.dev/jxchange-rest/providers/ , https://jackhenry.dev/jxchange-soap/ : opened

**Oracle**
- [OR1] https://docs.oracle.com/cd/E86273_01/PDF/RestService/Oracle_Flexcube_Restful_Services_Usage.pdf : opened (PDF text extracted and read in full)
- [OR2] https://docs.oracle.com/cd/E86273_01/html/CASA/CASA03_B_CustAccount.htm : opened (characters 0 to 100,000 and 200,000 to 300,000 of 308,000)
- [OR3] https://docs.oracle.com/en/industries/financial-services/banking-accounts-cloud-service/14.7.2.0.0/reodg/oracle-banking-retail-accounts-batch-jobs-and-apis.html : opened
- [OR4] https://docs.oracle.com/en/industries/financial-services/banking-branch-cloud-service/14.8.1.0.0/uraug/inactive-dormancy-processing-oracle-banking-retail-accounts.html , https://docs.oracle.com/en/industries/financial-services/banking-accounts-cloud-service/14.7.1.0.0/uraug/activate-inactive-dormant-account_cloud.html : opened
- [OR5] https://docs.oracle.com/cd/G55336_01/webservice.html , https://docs.oracle.com/en/industries/financial-services/banking-accounts-cloud-service/14.7.2.0.0/relno/api-enhancements-retail-accounts-service.html : opened

**Temenos**
- [TE1] https://developer.temenos.com/ , https://developer.temenos.com/all-product-apis , https://developer.temenos.com/transact-apis : opened (the last to character 100,000 of 108,000)
- [TE2] https://developer.temenos.com/service/account-arrangements , https://developer.temenos.com/service/account-management : not read (both fetches returned HTTP 403)
- [TE3] https://developer.temenos.com/article/create-account : opened
- [TE4] https://developer.temenos.com/article/end-end-account-services-workflow : opened
- [TE5] https://apis.io/apis/temenos-transact/temenos-transact-accounts-api/ : search result only (third-party mirror; not used for any claim above)

**Gated or unreadable vendors**
- [TM1] https://docs.thoughtmachine.net/ : opened (HTTP 302 to vault-portal.thoughtmachine.net, then HTTP 302 to a sign-in at auth.thoughtmachine.net)
- [TM2] https://www.thoughtmachine.net/vault-core : opened
- [TM3] https://apis.io/providers/thought-machine/ : search result only
- [FA1] https://developer.fusionfabric.cloud/ : opened (only a loading shell was returned)
- [FA2] https://developer.fusionfabric.cloud/docs/platform-deep-dive/api-lifecycle.html : opened
- [FA3] https://www.fusionfabric.cloud/documentation/creator-tutorials/get-started-apis.html : search result only
- [FS1] https://codeconnect.fisglobal.com/ : not read (HTTP 403)
- [FS2] https://codeconnect.fisglobal.com/app/livesupport : search result only
- [FV1] https://developer.fiserv.com/product/BankingHub (empty body), https://developer.fiserv.com/product/BankingHub/docs/?path=docs/get-started.md (redirected to a bot check) : not read
- [FV2] https://apis.io/apis/fiserv/fiserv-accounts-api/ : search result only
- [TX1] https://docs.10xbanking.com : opened (HTTP 302 to a sign-in at dash.readme.com/to/docs-10xbanking)
- [TX2] https://providers.apievangelist.com/providers/10x-banking-technology-services/ : search result only
- [FC1] https://www.finacle.com/solution/api-connect/ : search result only (the fetch returned HTTP 403)

**UK Open Banking** (base: https://openbankinguk.github.io/read-write-api-site3)
- [OB1] /v4.0/resources-and-data-models/aisp/Accounts.html : opened
- [OB2] /v4.0/resources-and-data-models/aisp/Balances.html : opened
- [OB3] /v4.0/resources-and-data-models/aisp/Transactions.html : opened
- [OB4] /v4.0/profiles/read-write-data-api-profile.html : opened (first 100,000 of 127,000 characters)
- [OB5] /v4.0/resources-and-data-models/pisp/domestic-payment-consents.html : opened
- [OB6] /v4.0/resources-and-data-models/pisp/domestic-payments.html : opened
- [OB7] /v4.0/resources-and-data-models/aisp/account-access-consents.html : opened
- [OB8] /v3.1.11/resources-and-data-models/aisp/Accounts.html : opened
- [OB9] /v3.1.11/resources-and-data-models/aisp/Balances.html : opened
- [OB10] /v3.1.11/resources-and-data-models/aisp/Transactions.html : opened
- [OB11] /v3.1.11/resources-and-data-models/aisp/standing-orders.html : opened
- [OB12] /v3.1.11/resources-and-data-models/aisp/direct-debits.html : opened
- [OB13] /v3.1.11/resources-and-data-models/aisp/scheduled-payments.html : opened
- [OB14] /v3.1.11/resources-and-data-models/aisp/Beneficiaries.html : opened
- [OB15] /v3.1.11/resources-and-data-models/aisp/Statements.html : opened
- [OB16] /v3.1.11/resources-and-data-models/aisp/Products.html : opened
- [OB17] /v3.1.11/resources-and-data-models/aisp/account-access-consents.html : opened
- [OB18] /v3.1.11/resources-and-data-models/pisp/domestic-payment-consents.html : opened
- [OB19] /v3.1.11/resources-and-data-models/pisp/domestic-payments.html : opened
- [OB20] /v3.1.11/profiles/read-write-data-api-profile.html : opened (from character 95,000 to the end)
- [OB21] /v3.1.11/references/namespaced-enumerations.html : opened

**Other open banking standards**
- [BG1] https://gitlab.com/api/v4/projects/the-berlin-group%2Fnextgenpsd2/repository/tree?per_page=100 (repository file listing) : opened
- [BG2] https://gitlab.com/the-berlin-group/nextgenpsd2/-/raw/main/Core%20PSD2%20Compliancy/psd2-api_v1.3.16-2025-11-27.openapi.yaml : opened (characters 0 to 600,000 of 709,000)
- [CD1] https://consumerdatastandardsaustralia.github.io/standards/includes/swagger/cds_banking.json : opened (whole file, in parts)
- [FX1] https://financialdataexchange.org/ : opened
- [FX2] https://plaid.com/core-exchange/docs/reference/6.3/ : opened (first 100,000 of 191,000 characters)
- [FX3] https://financialdataexchange.org/FDX/Membership/Participation-Options.aspx : search result only (the fetch returned HTTP 404)

**Confirmation of payee**
- [CP1] https://www.wearepay.uk/what-we-do/overlay-services/confirmation-of-payee/ : opened
- [CP2] https://docs.weavr.io/transactions/owt/cop/cop-codes/ : opened (third-party guide)
- [CP3] https://docs.redpincompany.com/api-guide/regulatory-guides/cop-guide : opened (third-party guide)
- [CP4] https://www.europeanpaymentscouncil.eu/sites/default/files/kb/file/2026-05/EPC103-24%20v1.1.1%20VOP%20API%20Specifications.pdf : opened (PDF text extracted; sections 4.1 to 4.3 read)

## B. Payments and cards

Scope: payment hubs and payment operations platforms, payment message standards (ISO 20022 pain, pacs and camt messages, status and reason codes, returns, recalls, investigations), schemes and rails (credit transfers, instant payments, bulk credits, wires), direct debit with its mandate life and R-transactions, standing orders, card issuer processing (authorisation, clearing, holds, reversals, card states and controls, tokens) and card disputes and chargebacks. Research date: 17 Dec 2026. Public sources only.

**How to read the source tags.** Every claim carries a tag such as `[FO3]` or `[EPC4]`. The source list at the end gives the exact URL and whether the page was **opened** (fetched and read) or is a **search result only** (the search engine returned the URL and a summary, but the page was not read). Where a fetch was refused, the list says so. Anything marked *general knowledge, unverified* comes from no source at all and should be treated as a design suggestion, not a fact. The "Who typically uses it" columns, and the product names in rows marked gated, are *general knowledge, unverified* throughout.

**Overall finding.** In payments the standards and scheme rules are more open than the vendor products. The ISO 20022 message catalogue and its external code sets (status, reason, return, cancellation and purpose codes) were read directly from iso20022.org. The EPC publishes the SEPA rulebooks and its reason code guidance as PDFs: the Credit Transfer, Instant Credit Transfer and Direct Debit Core rulebooks and both guidance documents were read. Visa publishes its full rules as one PDF (24 October 2026 edition), read here for dispute stages and time limits. The Federal Reserve publishes a FedNow readiness guide with the message set and timing rules. Several rule sets could not be read: Mastercard's Chargeback Guide (HTTP 403), the Swift developer portal and gpi page (HTTP 403), and no public copy was found of the Bacs scheme rules, the Faster Payments message specifications, the RTP technical specifications or the Nacha Operating Rules. For those, codes and time limits come from third-party guides that were opened (GoCardless, Form3, Cross River, Modern Treasury, J.P. Morgan, Marqeta, Adyen, Stripe) and are labelled as such. Eight payment platforms were checked: Form3, Modern Treasury, Stripe Treasury and Wise Platform publish open API documentation. ACI has a developer portal that was found in search but not opened. Volante, Bottomline and Finastra Global PAYplus have no public API reference that could be found: nothing is verified for them. All four card issuer processors checked (Marqeta, Stripe Issuing, Adyen Issuing, Galileo) publish open documentation.

---

### 1. Payment hubs and payment operations platforms

**What it does.** A payment hub sits between the bank's channels and core on one side and the clearing schemes on the other. It takes a payment instruction, validates it, applies limits and approvals, formats the scheme message, sends it, and tracks it to a final status. It also handles the exceptions (rejects, returns, recalls, reversals), receives inbound payments, and matches what arrives on the bank statement against what was expected.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Form3 Payments API | Form3 | Banks and fintechs that want scheme access without running their own gateway | Yes, open docs (script-rendered site, read through the site's own content file) | REST with a JSON:API style envelope at `https://api.lon.form3.tech/v1`. The client supplies a UUID `id` for every resource. A payment is created, then sent by creating a child `submissions` resource. Inbound payments arrive as a payment plus an `admissions` resource. Requests are signed (HTTP message signing with an RSA key, plus a SHA-256 `Digest` header). Schemes documented: Bacs, FPS Direct, SEPA Credit Transfer, SEPA Instant, SEPA Direct Debit, US Instant. | [FO1] [FO2] [FO3] |
| Modern Treasury | Modern Treasury | Corporates and fintechs that originate payments through their banks | Yes, open docs | REST/JSON. Resources: Payment Orders, Expected Payments, Incoming Payment Details, Returns, Reversals, Transactions. `Idempotency-Key` header, cursor paging, signed webhooks. | [MT1] [MT2] [MT10] [MT11] [MT14] |
| Stripe Treasury (the page read is marked as the legacy v1 integration) | Stripe | Platforms that offer accounts to their own customers | Yes, open docs | `POST /v1/treasury/outbound_payments` with a form-encoded body. Networks `ach`, `us_domestic_wire`, `stripe`. One `status` field with dated `status_transitions`. | [ST7] |
| Wise Platform | Wise | Banks and platforms that embed cross-border transfers | Yes, open docs | A transfer is a payment order to a recipient account based on a quote. `GET /transfers/{transferId}`, `PUT /transfers/{transferId}/cancel`, `POST /profiles/{profileId}/transfers/{transferId}/payments` (fund), `GET /transfers/{transferId}/payments`, `POST /transfer-requirements`, `POST /gpi-tracking`. | [WI1] [WI2] |
| ACI Connetic (account-to-account payments) | ACI Worldwide | Banks | Developer portal found in search; not opened | Search summaries describe APIs that conform to OpenAPI 3.0.3, OAuth 2.0 over TLS, and a "Bank Channel Instant API for Payment Initiation" with status requests and returns. None of this was read. | [AC1] |
| VolPay | Volante Technologies | Banks | Gated; not verified | No public developer portal or API reference was found. A directory listing claims "more than 300 API calls". | [VO1] |
| PTX and payments hub products | Bottomline | UK corporates, bureaux and banks | Gated; not verified | Procurement listings say API documentation exists in HTML with a sandbox. No public reference was found. | [BL1] |
| Global PAYplus | Finastra | Large banks | Gated; not verified | Marketing documents describe an "API-based" hub. No endpoint documentation was found in search. | [FI1] |

#### Shapes worth modelling

**A payment and each trip to the scheme are separate resources (Form3).** An outbound payment is a Payment plus a Payment Submission. An inbound payment is a Payment plus a Payment Admission. Returns, reversals, return reversals, recalls and recall decisions are child resources of the payment, and each has its own submissions and admissions [FO3] [FO5].

- Endpoints: `POST /v1/transaction/payments/`, `GET /v1/transaction/payments/{id}`, `POST /v1/transaction/payments/{id}/submissions`, `GET .../submissions/{id}`, `GET .../admissions/`, `POST /v1/transaction/payments/{payment_id}/returns`, `POST /v1/transaction/payments/{id}/recalls`, `POST .../recalls/{id}/decisions` [FO3] [FO5].
- Submission `status` (Faster Payments): `accepted`, `validation_pending`, `limit_check_pending`, `limit_check_failed`, `released_to_gateway`, `delivery_confirmed`, `delivery_failed` [FO3]. SEPA Credit Transfer adds `queued_for_delivery` and `submitted` [FO5].
- Admission `status`: `pending`, `confirmed`, `failed`. A failed admission carries a plain `status_reason` (`invalid_beneficiary_details`, `bankid_not_provisioned`, `unknown_accountnumber`, `account_closed`, `account_closed_beneficiary_deceased`) beside the scheme's own code in `scheme_status_code` (AC01, AC04, AC06, AG01, MD07) [FO3] [FO5].
- Both carry `status_reason`, `scheme_status_code`, `scheme_status_code_description`, `submission_datetime`, `transaction_start_datetime`, `settlement_cycle`, `settlement_date` and `route` (one value seen: `on_us`) [FO3].

**One order with a status and a separate reconciliation status (Modern Treasury)** [MT1] [MT15].

- Payment order `status`: `needs_approval`, `approved`, `denied`, `cancelled`, `processing` (no longer editable or cancellable), `sent`, `held`, `stopped` (cheques), `completed` (executed and posted, can still be returned), `returned`, `reversed`, `failed`.
- `reconciliation_status`: `unreconciled`, `tentatively_reconciled`, `reconciled`. A completed order is not necessarily reconciled.
- Events on a payment order: `created`, `updated`, `approved`, `denied`, `cancelled`, `begin_processing`, `finish_processing`, `acknowledged` (the bank accepted it, no status change), `confirmed`, `completed`, `failed`, `returned`, `reversed`, `redrafted`, `held`, `resolved`, `tentatively_reconciled`, `reconciled`, `unreconciled`, `receiving_account_reconciled`, `nsf_deferment`.

**Stripe Treasury OutboundPayment states** [ST7]:

| Status | Meaning | Can move to |
|---|---|---|
| `processing` | Starting state. Funds are held in a pending transaction. Can be cancelled while `cancelable` is true | `posted`, `canceled`, `failed` |
| `posted` | Funds have left the account | `returned` |
| `failed` (final) | Failed to confirm. The pending transaction is voided | none |
| `canceled` (final) | Cancelled by the user before posting | none |
| `returned` (final) | Did not arrive. Funds come back as a new transaction (`returned_details.transaction`) | none |

**Payment fields.**

- Form3 payment `attributes`: `amount` (a string), `currency`, `debtor_party` and `beneficiary_party` (`account_name`, `account_number`, `account_number_code` = `BBAN` or `IBAN`, `account_with.bank_id`, `account_with.bank_id_code` = `GBDSC` or `SWBIC`, `address`), `charges_information.bearer_code` (`CRED`, `DEBT`, `SHAR`, `SLEV`), `end_to_end_reference`, `numeric_reference`, `reference`, `remittance_information`, `payment_purpose`, `payment_scheme`, `scheme_payment_type`, `scheme_payment_sub_type` (`TelephoneBanking`, `InternetBanking`, `BranchInstruction`, `Letter`, `Email`, `MobilePaymentsService`, plus payment initiation and variable recurring payment variants), `processing_date`, `scheme_transaction_id`, `unique_scheme_id`, `fx`, `user_defined_data` [FO3].
- Modern Treasury payment order: `type` (`ach`, `wire`, `rtp` (also used for FedNow), `book`, `check`, `card`, `stablecoin`), `subtype` (ACH class: `CCD`, `PPD`, `CTX`, `WEB`, `TEL`), `direction` (`credit`, `debit`), `priority` (`normal`, `high`), `amount` (integer minor units), `currency`, `originating_account_id`, `receiving_account_id`, `receiving_account_type` (`external_account`, `internal_account`), `effective_date`, `process_after`, `statement_descriptor`, `remittance_information`, `purpose`, `counterparty_id`, `external_id`, `metadata`, `transaction_ids`, `current_return`, `current_hold`, `reference_numbers`, `nsf_protected`, `expires_at`, `ledger_transaction_id` [MT1].
- Stripe OutboundPayment: `amount`, `currency`, `financial_account`, `destination_payment_method` or `destination_payment_method_data`, `statement_descriptor` (10 characters for ACH, 140 for wires), `end_user_details` (`present`, `ip_address`), `expected_arrival_date`, `cancelable`, `tracking_details` (`ach.trace_id`, or `us_domestic_wire.imad` and `omad`), `purpose` = `payroll` for payroll credits [ST7].

**Returns and reversals are their own records.**

- Modern Treasury Return: `returnable_id`, `returnable_type` (a payment order, a reversal, an incoming payment detail or another return), `code` (for example `R01`), `reason`, `date_of_death` (for R14 and R15), `additional_information`, `status`, `type` (`ach`, `ach_noc`, `au_becs`, `bacs`, `book`, `check`, `cross_border`, `eft`, `manual`, `sepa`, `wire`), `amount`, `currency`, `role` (`originating`, `receiving`), `transaction_id`, `corrections`. Events `return.created`, `return.completed`, `payment_order.returned` [MT2] [MT9].
- Modern Treasury Reversal: `POST /payment_orders/{payment_order_id}/reversals` with `reason` = `duplicate`, `incorrect_amount`, `incorrect_receiving_account`, `date_earlier_than_intended`, `date_later_than_intended` [MT6] [MT7]. A search summary of the guide adds that an ACH reversal must reach the bank within 5 banking days of settlement [MT13].
- Stripe `returned_details.code`: `account_closed`, `account_frozen`, `bank_account_restricted`, `bank_ownership_changed`, `could_not_process`, `invalid_account_number`, `incorrect_account_holder_name`, `invalid_currency`, `no_account`, `declined` (the fallback) [ST7].

**Inbound payments and reconciliation (Modern Treasury).**

- Incoming Payment Detail (a payment where your bank is the receiving bank): `status` = `pending`, `completed`, `returned`, `held`, `failed`. `type` = `ach`, `wire`, `rtp`, `book`, `check`, `sepa`, `bacs`, `eft`, `neft`, `au_becs`, `nz_becs`, `stablecoin`. Fields `internal_account_id`, `virtual_account_id`, `as_of_date`, `originating_routing_number`, `originating_account_number_safe`, `transaction_id`, `data` [MT4].
- Expected Payment (what you think will arrive): `status` = `unreconciled`, `partially_reconciled`, `reconciled`, `archived`. `reconciliation_method` = `automatic`, `manual`. `amount_reconciled`, `amount_unreconciled`, and matching rules by `amount_lower_bound`, `amount_upper_bound`, `date_lower_bound`, `date_upper_bound`, `direction`, `currency`, `type`, `counterparty_id`, `custom_identifiers` [MT3].
- Transaction (one line of bank statement activity): `amount`, `direction`, `posted` (false means pending), `reconciled`, `as_of_date`, `vendor_code`, `vendor_code_type` (for example `bai2`, `iso20022`, `swift`), `vendor_description`, `type`, `details` [MT5].

**Idempotency and concurrency.**

- Form3: the client-chosen UUID makes creates idempotent. Repeat a POST with the same UUID and the answer is HTTP 409, which the docs say is safe to ignore. Updates are PATCH and must quote the current `version` of the resource: a stale version is also a 409 [FO1] [FO2].
- Modern Treasury: `Idempotency-Key` header, up to 180 characters, on POST and PATCH. Keys are kept for 24 hours, apply to successful requests only, and are scoped to the API key and not the endpoint. A second request sent while the first is still running gets HTTP 409 [MT11].
- Form3 is eventually consistent: a request can get HTTP 429 while state is still synchronising, as well as for rate limits. The docs show retry with exponential back-off [FO1] [FO2].

**Paging.**

- Form3: `GET /v1/transaction/payments?page[size]=&page[after]=&page[before]=` with `filter[...]` parameters (`organisation_id`, `debtor_party.account_number`, `beneficiary_party.account_number`, `end_to_end_reference`, `amount`, `scheme_transaction_id`, `processing_date_from`, `processing_date_to`, `unique_scheme_id`). `page[size]` defaults to 100, maximum 1000. The response has `links` (`self`, `first`, `last`, `next`, `prev`) [FO3] [FO1].
- Modern Treasury: `after_cursor` and `per_page` (default 25, maximum 100). The next cursor comes back in the `X-After-Cursor` header: keep going until it is absent [MT10].
- Stripe: `limit`, `starting_after`, `ending_before`, with filters `status`, `financial_account`, `customer` [ST7].

**Errors.**

- Form3 uses HTTP status codes 200, 201, 204, 400 (with `error_code` and `error_message`), 401, 403, 404, 405, 406, 409, 429, 500, 502, 503, 504 [FO2].
- Modern Treasury returns `errors` with `code`, `message`, `parameter`. Codes seen: `parameter_invalid`, `parameter_missing`, `resource_not_found` [MT12].
- Wise: cancelling a transfer that has moved on returns HTTP 409 with code `transfer.cancellation.not.allowed` [WI1].

**Events and webhooks.**

- Form3 subscriptions: `callback_transport` (`http`, `queue`, and private-link variants), `event_type` (`created`, `updated`, `deleted`, `processed`), `record_type` (for example `payments`, `payment_submissions`, `payment_admissions`, `returns`, `return_submissions`, `recalls`, `recall_decisions`, `direct_debits`, `mandates`, `claims`). The notification wraps the record: `id`, `organisation_id`, `event_type`, `record_type`, `action_time`, `actioned_by`, `data`. Notifications are signed, retried 8 times over about five minutes (1 second, 2, 4, 9, 18, 37, then 1 minute 15 and 2 minutes 30), and then the subscription is deactivated. At most 150 subscriptions [FO7].
- Modern Treasury: HTTPS POST with headers `X-Topic`, `X-Signature` (HMAC-SHA-256 of the body), `X-Webhook-ID`, `X-Event-ID`, `X-Delivery-ID`, `X-Live-Mode`. Body `{event, data}`. The receiver has 5 seconds. After 15 failed attempts (about a day and a half) the endpoint is paused. Topics include `payment_order`, `return`, `reversal`, `incoming_payment_detail`, `expected_payment`, `transaction`, `external_account`, `internal_account`, `balance_report` [MT14].
- Stripe: `treasury.outbound_payment.created`, `.posted`, `.failed`, `.canceled`, `.returned`, `.expected_arrival_date_updated`, `.tracking_details_updated` [ST7].

**Confidence: high** for Form3 and Modern Treasury (object pages read field by field) and for the Stripe Treasury outbound payment page. **Medium** for Wise Platform (endpoint list and four statuses only: `incoming_payment_waiting`, `incoming_payment_initiated`, `outgoing_payment_sent`, `funds_refunded`; the full status list was not on the page read [WI1]). **Low** for ACI, Volante, Bottomline and Finastra: nothing was read.

---

### 2. Payment message standards: ISO 20022

**What it does.** ISO 20022 defines the messages that customers, banks and clearing systems exchange about a payment: the instruction, the bank-to-bank transfer, status reports, returns, cancellation requests, investigations and account reporting. Each scheme (SEPA, FedNow, CHAPS, Swift cross-border) picks a subset of the messages and fields. The codes that travel inside the messages (statuses, reasons, purposes) are kept in separate "external code sets" so they can change without a new message version.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| ISO 20022 message definitions (pain, pacs, camt) | ISO (catalogue at iso20022.org) | Every bank and clearing system that has moved off older formats | Yes, open catalogue | XML messages named `area.number.variant.version`, for example `pacs.008.001.14`. The catalogue lists each message with its current version. The "Payments Initiation" and "Payments Clearing and Settlement" sets were last updated 19 March 2026. | [ISO3] |
| ISO 20022 external code sets | ISO (iso20022.org) | The same | Yes, open files | 164 code sets, published as XLSX, XSD and JSON on a quarterly cycle (end of February, May, August, November). | [ISO1] [ISO2] |
| Guidance on reason codes for SEPA R-transactions | European Payments Council | Banks in SEPA | Yes, open PDFs | Tables that say which ISO reason code is allowed for which kind of R-transaction. | [EPC1] [EPC2] |
| Swift gpi tracker | Swift | Banks sending cross-border payments | Developer portal and product page refused the fetch (HTTP 403). Statuses verified from a bank's public guide | One status and one reason code per update, keyed by the payment's UETR. | [SW1] [SW2] [WI2] |

#### Shapes worth modelling

**The messages in the life of a payment, with current versions** [ISO3]. Schemes pin their own, often older, versions (*general knowledge, unverified*).

| Step | Message | Name |
|---|---|---|
| Customer asks the bank to pay | `pain.001.001.13` | CustomerCreditTransferInitiation |
| Bank reports status to the customer | `pain.002.001.15` | CustomerPaymentStatusReport |
| Creditor asks the bank to collect | `pain.008.001.12` | CustomerDirectDebitInitiation |
| Customer asks for a reversal | `pain.007.001.13` | CustomerPaymentReversal |
| Mandates | `pain.009.001.08`, `pain.010.001.08`, `pain.011.001.08`, `pain.012.001.08` | MandateInitiationRequest, MandateAmendmentRequest, MandateCancellationRequest, MandateAcceptanceReport |
| Request to pay | `pain.013.001.12`, `pain.014.001.12` | CreditorPaymentActivationRequest and its status report |
| Bank to bank credit transfer | `pacs.008.001.14` (`pacs.009.001.13` for a bank's own transfer) | FIToFICustomerCreditTransfer |
| Bank to bank direct debit | `pacs.003.001.12` | FIToFICustomerDirectDebit |
| Status of a bank to bank payment | `pacs.002.001.16`, asked for with `pacs.028.001.07` | FIToFIPaymentStatusReport, FIToFIPaymentStatusRequest |
| Return of funds | `pacs.004.001.15` | PaymentReturn |
| Bank to bank reversal | `pacs.007.001.14` | FIToFIPaymentReversal |
| Cancellation or recall request | `camt.055.001.13` (customer), `camt.056.001.12` (bank to bank) | CustomerPaymentCancellationRequest, FIToFIPaymentCancellationRequest |
| Answer to a cancellation or an investigation | `camt.029.001.14` | ResolutionOfInvestigation |
| Investigations | `camt.026.001.10`, `camt.027.001.10`, `camt.087.001.09` | UnableToApply, ClaimNonReceipt, RequestToModifyPayment |
| Account reporting | `camt.052.001.14`, `camt.053.001.14`, `camt.054.001.14`, asked for with `camt.060.001.07` | BankToCustomerAccountReport, BankToCustomerStatement, BankToCustomerDebitCreditNotification, AccountReportingRequest |

**Transaction status codes** (`ExternalPaymentTransactionStatus1Code`, 25 codes) [ISO2]:

| Code | Meaning in the code set |
|---|---|
| `RCVD` | Received |
| `ACTC` | Authentication, syntax and semantic validation passed |
| `ACCP` | Technical validation and customer profile check passed |
| `ACFC` | As ACCP, and the automatic funds check was positive |
| `ACFW` | Funds check positive, but the initiating party must still confirm |
| `PATC` | Several authorisations are needed and only some are done |
| `PDNG` | Pending: more checks and a status update will follow |
| `ACSP` | All earlier checks passed, accepted for execution |
| `ACWC` | Accepted, but a change will be made (for example the date) |
| `ACPD` | Released by the debtor's bank and accepted by the clearing |
| `ACSC` | Settlement completed (reported by the market infrastructure or account servicer) |
| `ACWP` | Accepted without being posted to the creditor's account |
| `BLCK` | A payment that was ACWP is blocked: funds are neither posted nor returned |
| `ACCC` | Settlement on the creditor's account is completed |
| `ACIS` | Cheque issued, not yet deposited or cleared |
| `CPUC` | Cash picked up by the creditor |
| `PRES` | A request for payment has been presented to the debtor |
| `CANC` | The payment initiation was cancelled after a cancellation request |
| `RJCT` | Rejected |
| `RCVC`, `RVNA`, `RVNM`, `RVMC`, `RVNC`, `RVCM` | Verification of payee outcomes |

There is a second set for a whole file or batch (`ExternalPaymentGroupStatus1Code`, 13 codes) [ISO2].

**Status reason codes** (`ExternalStatusReason1Code`, 317 codes) come in families [ISO2]:

- Account: `AC01` account number invalid or missing, `AC02` debtor account invalid, `AC03` creditor account invalid, `AC04` closed account, `AC05` debtor account closed, `AC06` blocked account, `AC13` debtor account type invalid.
- Agent and operation: `AG01` transaction forbidden on this type of account, `AG02` bank operation code invalid, `AG03` transaction type not supported.
- Amount: `AM01` zero amount, `AM02` above the allowed maximum, `AM04` insufficient funds, `AM05` duplication, `AM09` wrong amount, `AM14` exceeds agreed limits.
- Party: `BE01` end customer inconsistent with the account number, `BE04` creditor address missing or incorrect, `BE05` initiating party not recognised.
- Mandate: `MD01` no mandate, `MD02` mandate information missing, `MD06` return of funds requested by the end customer, `MD07` end customer deceased.
- Unspecified: `MS02` reason not specified by the end customer, `MS03` reason not specified by the agent.
- Regulatory: `RR01` to `RR03` missing debtor account, debtor name or creditor name, `RR04` regulatory reason.
- Bank identifier, format, date, timing: `RC01` bank identifier in the wrong format, `FF01` file format invalid, `DT01` invalid date, `TM01` received after cut-off.
- Instant payment failures: `AB03` settlement aborted on timeout, `AB05` timeout at the creditor agent, `AB06` timeout at the instructed agent, `AB08` creditor agent offline, `AB09` and `AB10` error at the creditor or instructed agent, `ED05` settlement failed.
- Others: `CNOR` and `DNOR` creditor or debtor bank not registered with the clearing, `DUPL` duplicate, `FRAD` fraudulent origin, `CUST` cancellation requested by the debtor, `FOCR` return following a cancellation request, `NOAS` no response from the beneficiary, `UPAY` payment not justified, `SL01` specific service offered by the debtor agent, `NARR` narrative, `G004` (a gpi code: credit to the creditor's account is pending).

**Other code sets worth loading as reference data** [ISO2]:

- `ExternalReturnReason1Code` (104 codes, for `pacs.004`): shares most codes with the status reasons and adds `ARDT` (already returned) and `NOOR` (original never received). `FF01`, `FRAD`, `TECH` and `LEGL` are not in it.
- `ExternalCancellationReason1Code` (33 codes, for `camt.056`): `AC02`, `AC03`, `AGNT`, `AM09`, `BE16`, `COVR`, `CURR`, `CUST`, `CUTA`, `DS24`, `DT01`, `DUPL`, `FRAD`, `FRNA`, `FRTR`, `INDM`, `MODT`, `PAID`, `SVNR`, `SYAD`, `TECH`, `UPAY`, `ENUE`, `UAPA`, `NARR`, `INCR`, `BIAS`, `DRTP`, `WNTB`, `MD06`, `PPRC`, `ECAG`, `NFNA`.
- `ExternalPaymentCancellationRejection1Code` (27 codes, the reasons for saying no in `camt.029`): `AC04`, `ADAC`, `AGNT`, `AM04`, `ARDT`, `ARPL`, `CUST`, `LEGL`, `NARR`, `NOAS`, `NOOR`, `PTNA`, `RQDA`, `WSEQ`, `INDM`, `ACLR`, `AEXR`, `ARFR`, `ARJR`, `PATE`, `RR04`, `RCAR`, `RCNR`, `RCPR`, `URTP`, `AACR`, `ARJT`.
- `ExternalReversalReason1Code` (11 codes): `AC03`, `AC04`, `AG02`, `AM05`, `AM09`, `MD01`, `MD05`, `MS02`, `MS03`, `RC07`, `TM01`.
- `ExternalPurpose1Code` (366 codes, for example `SALA`, `PENS`, `SUPP`, `TAXS`, `RENT`, `LOAN`, `DIVD`, `INSU`, `UBIL`, `GOVT`, `SSBE`, `OTHR`) and `ExternalCategoryPurpose1Code` (52 codes, for example `SALA`, `SUPP`, `TAXS`, `CASH`, `CORT`, `INTC`, `TREA`, `PENS`, `SSBE`, `OTHR`).
- Sets that exist by name and were not read: `ExternalServiceLevel1Code`, `ExternalLocalInstrument1Code`, `ExternalMandateReason1Code`, `ExternalMandateStatus1Code`, `ExternalBankTransactionDomain1Code` with its family and sub-family sets, `ExternalEntryStatus1Code`, `ExternalBalanceType1Code`.

The code sets are not part of the message schemas. They are approved separately and republished every quarter, and change requests are due two months before each publication [ISO1].

**Recalls and investigations.** In FedNow a recall is a return request (`camt.056`) answered by a `camt.029`, and if the answer is yes the money comes back in a `pacs.004` [FED1]. In SEPA the recall reasons are `DUPL` (duplicate sending), `TECH` (technical problems) and `FRAD` (fraudulent origin). A request for recall by the originator uses `AC03` (wrong account), `AM09` (wrong amount) or `CUST` (no reason given). Negative answers use `AC04` (account closed), `AM04` (insufficient funds), `ARDT` (already returned), `CUST` (the beneficiary refuses), `LEGL` (legal reasons), `NOAS` (no response from the beneficiary) and `NOOR` (original never received). A positive answer is a return with `FOCR` [EPC2]. SEPA also has an inquiry procedure with two claims, non-receipt and value date correction, with answer codes such as `ACNR`, `ACVA`, `RJNR`, `RJVA`, `ARJT`, `CVAA`, `MODI`, `RNPR` [EPC2]. One US bank's FedNow guide lists the `camt.029` outcome codes `IPAY`, `RJCR`, `PDCR`, `PECR` for a return request and `CNCL` for a status confirmation, without defining them [CR1].

**Tracking a cross-border payment (Swift gpi).** Every update is a status plus a reason code, as one bank documents it [SW1]:

| Status and reason | Meaning |
|---|---|
| `ACCC` (or `ACSC`) | Credited to the beneficiary's account |
| `ACSP` with `G000` | Delivered to the next bank, which can update the tracker |
| `ACSP` with `G001` | Delivered to the next bank, which cannot update the tracker: tracking stops |
| `ACSP` with `G002` | Pending: credit may not happen the same day |
| `ACSP` with `G003` | Pending: waiting for documents from the beneficiary |
| `ACSP` with `G004` | Pending: waiting for funds (the cover payment) |
| `RJCT` with a reason code such as `AC01`, `BE01`, `DUPL`, `CUST` | Rejected before the beneficiary was credited |

The same bank shows its own internal statuses beside these: Processing by Bank, Pending Credit Decision, Future Value Date, Pending Client Review, Pending Compliance Review, Pending Fraud Review, Completed, Canceled, Rejected by Bank [SW1]. The payment is found by its UETR (a search summary of a Swift page describes it as a string of 36 characters carried in every payment instruction [SW2]). Wise exposes the same lookup as `POST /gpi-tracking` with `identifierType` and `identifier` (a UETR or a Wise transfer id) and returns the status, the status reason and a timeline of events with the bank identifier codes, amounts and charges at each step [WI2].

**Confidence: high** for the message list and versions and for every code and code-set size quoted (read from the ISO files) and for the SEPA usage of the codes (EPC guidance read). **Medium** for the gpi statuses (a bank's guide, not Swift's own documentation). **Low** for which message versions each scheme uses today: not checked.

---

### 3. Schemes and rails: credit transfers, instant payments, bulk credits and wires

**What it does.** A scheme is a rulebook plus a clearing and settlement arrangement that moves money between banks. Each scheme fixes how fast a payment must arrive, when it runs, the largest amount, when the payment is final, and which exceptions exist with which time limits. A bank's payment system has to know these rules per rail, because they decide what a status means and what can still be undone.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| SEPA Credit Transfer (SCT) | European Payments Council | Banks and payment institutions in SEPA, for single and bulk euro credits | Rulebook is a public PDF (a rulebook, not an API) | Datasets carried in ISO 20022 messages. Maximum execution time of one Banking Business Day. Exceptions: Reject, Return, Recall, Request for Recall by the Originator, Inquiry. Version 1.2 of the 2025 rulebook took effect 30 September 2026 and changed only the address elements. | [EPC5] [EPC6] [EPC2] |
| SEPA Instant Credit Transfer (SCT Inst) | European Payments Council | The same | Rulebook is a public PDF | Runs 24 hours a day on every calendar day. One transaction with a Time Stamp, answered by a positive or negative confirmation within seconds. | [EPC4] |
| Faster Payment System | Pay.UK | UK banks, building societies and payment firms | Overview pages are public. Message specifications were not found | Four payment types. The central infrastructure answers the sending bank within 15 seconds. Up to GBP 1 million per payment. | [UK4] [UK5] |
| FedNow Service | Federal Reserve Banks | US banks and credit unions | Readiness guide is a public PDF. The technical specifications were not read | ISO 20022 messages. A 20 second clock per payment. Accept, reject or accept without posting. | [FED1] [FED2] |
| RTP network | The Clearing House | US banks and credit unions | Overview pages are public. Technical specifications were not found. Codes verified from a participant bank's guide | Runs around the clock with final settlement. Up to USD 10 million per payment. | [TC1] [TC2] [TC3] [CR1] |
| ACH Network (credits and debits, in batches) | Nacha | US banks, for payroll, bill payments and collections | The rules themselves were not found in public. Two Nacha pages and a third-party code table were read | Batch entries with a three-letter class code. Exceptions are return entries (`R01` and up) and notifications of change (`C01` and up). | [NA1] [NA2] [MT8] [MT9] |
| Bulk credits in the UK: Bacs Direct Credit, and Direct Corporate Access to Faster Payments | Pay.UK | UK employers and billers | Not found | Direct Corporate Access sends bulk files straight to the Faster Payment System, 24 hours a day, for same-day payment, in the same file format as Bacs. The three-day Bacs cycle is *general knowledge, unverified*. | [UK5] |
| Swift cross-border payments (gpi) | Swift | Banks sending wires abroad | Fetch refused | See section 2 for the tracker statuses. | [SW1] [SW2] |

#### Shapes worth modelling

**SEPA Credit Transfer: time limits** [EPC5]. A Banking Business Day is a day on which the Eurosystem's settlement system (T2) is open.

| Event | Who starts it | Time limit |
|---|---|---|
| Execution | Originator's bank | The beneficiary's bank is credited within one Banking Business Day of receipt of the instruction |
| Reject | Originator's bank or the clearing mechanism, before settlement | The clearing mechanism sends the reject by the next Banking Business Day |
| Return | Beneficiary's bank, after settlement | Within three Banking Business Days after the settlement date, with the funds. The amount returned is the original amount |
| Recall | Originator's bank only, for three reasons only: duplicate sending, technical problems, fraud | Within 10 Banking Business Days of execution (duplicate, technical) or 13 months (fraud). One recall per payment |
| Answer to a recall | Beneficiary's bank | Within 15 Banking Business Days of receiving it. If the beneficiary does not reply, the bank answers no with the reason "no response from the beneficiary" |
| Request for Recall by the Originator | The payer, through its bank, with a reason | Within 13 months of the debit date. Answer within 15 Banking Business Days. The beneficiary decides |
| Inquiry (claim of non-receipt, claim for value date correction) | Originator's bank | Only for a payment debited in the last 13 months. Answer within 10 Banking Business Days. If none comes, the originator's bank may send a request for status update |

**SEPA Credit Transfer: which reason code goes with which exception** [EPC2]:

| Exception | Allowed codes |
|---|---|
| Reject | `AC01`, `AG02`, `AM05`, `CNOR`, `DNOR`, `ED05`, `FF01`, `MS03`, `RC01`, `RR01` to `RR04`, `TM01` |
| Return | `AC01`, `AC04`, `AC06`, `AG01`, `AG02`, `AM05`, `BE04`, `CNOR`, `MD07`, `MS02`, `MS03`, `RC01`, `RR01` to `RR04` |
| Recall | `DUPL`, `TECH`, `FRAD` |
| Request for Recall by the Originator | `AC03`, `AM09`, `CUST` |
| Yes to a recall | `FOCR` |
| No to a recall | `AC04`, `AM04`, `ARDT`, `CUST`, `LEGL`, `NOAS`, `NOOR` |

**SEPA Instant: the clock** [EPC4].

- The payer's bank reserves the amount on the payer's account, stamps the transaction (attribute AT-T056, to the millisecond at least) and sends it at once. The stamp starts the clock.
- Target: the payer's bank has a positive or negative confirmation within 5 seconds.
- Hard time-out: if the beneficiary bank's clearing mechanism has no confirmation 7 seconds after the stamp, it rejects with the reason "Time-out". Banks may agree a shorter time-out between themselves.
- The confirmation must reach the payer's bank within 2 more seconds, so by the 9th second. On a positive confirmation the bank debits the account for good. On a negative one it lifts the reservation and tells the payer.
- If nothing arrives within 10 seconds, the payer's bank must restore the payer's account at once and tell the payer, but keep its own funds reserved at the clearing mechanism until the confirmation does arrive. A late positive confirmation means the payment did happen, and the payer must be told so. The payer's bank cannot reject on its own after the time-out.
- Reject reasons differ by who rejects. Payer's bank: for example the amount exceeds the maximum authorised amount. Clearing mechanism: time-out, bank not registered, settlement limit exceeded. Beneficiary's bank: time-out, account blocked, closed or invalid, beneficiary deceased, by order of the beneficiary, not allowed on this account type, duplicate, regulatory reason.
- Recalls follow the SCT rules (10 Banking Business Days, or 13 months for fraud, and 15 Banking Business Days to answer). The amount returned may be lower because of a fee.
- The rulebook's change log says the amount limits were amended following Article 5a(6) of the amended SEPA Regulation. The current scheme maximum, if any, was not verified.

**FedNow: the clock and the three answers** [FED1].

- The clock is 20 seconds. It starts at the creation timestamp in the message header of the `pacs.008`, not when FedNow receives it. The receiving bank can reserve up to 5 seconds of it (settable down to 1 second): a message that arrives with less than the reserved time left is rejected.
- The receiving bank answers with a `pacs.002`: `ACTC` (accept), `RJCT` (reject) or `ACWP` (accept without posting).
- On `ACTC` FedNow settles between the two banks' accounts at the Federal Reserve and sends a `pacs.002` to both: an advice of credit to the receiver and an acknowledgement with `ACSC` to the sender. The receiver must make the funds available to its customer immediately.
- If the clock runs out, FedNow rejects and tells both banks. A bank that hears nothing sends a payment status request (`pacs.028`). The guide recommends waiting 25 seconds from the start of the clock first.
- `ACWP` is for a receiver that has reasonable cause to think the customer may not be entitled to the money (sanctions, suspected fraud). The payment still settles. The receiver must finish its investigation by midnight Eastern time of the next business day and then send a status update: posted (`ACCC`), blocked (`BLCK`: held under law, neither posted nor returned), rejected (the money goes back as a payment return) or still pending (`PDNG`).
- Payments are final and irrevocable. The sender can only ask: a return request (`camt.056`, for example for a duplicate or fraud), answered by a `camt.029`, followed by a payment return (`pacs.004`) if the receiver agrees.
- Controls a bank can set: a network transaction limit set by the Federal Reserve, a lower limit per participant, net send limits per respondent, lists of accounts it will not send to or receive from, and value and velocity thresholds per customer segment. Suspected fraud must be reported to the service.
- A press release title confirms the network limit rose to USD 10 million. Search summaries add that this took effect in November 2025, up from USD 1 million [FED2].

**FedNow message set** [FED1]: `pacs.008` customer credit transfer, `pacs.002` payment status, `pacs.028` payment status request, `camt.056` return request, `camt.029` return request response, `pacs.004` payment return, `pain.013` request for payment, `pain.014` request for payment response, `camt.055` request for payment cancellation, `camt.026` information request, `camt.028` additional payment information, `camt.060` account reporting request, `camt.052` account balance report and account activity reports, `camt.054` account debit and credit notification, `pacs.009` bank-to-bank liquidity transfer, and system messages `admi.002` message reject, `admi.007` receipt acknowledgement, `admi.004` broadcast, `admi.011` system response, `admi.006` retrieval request, `admi.998` participant file. Which messages a bank must support depends on its participation type: "Credit Transfer Receive", "Credit Transfer Send/Receive" or "Send/Receive with Receive RFP".

**Reject codes on the two US instant rails**, as one participant bank lists them [CR1]: `AC02`, `AC03`, `AC04`, `AC06`, `AC07` (closed creditor account), `AC14` (invalid creditor account type), `AG01`, `AG03`, `AM02`, `AM04`, `AM09`, `AM12` (invalid amount), `AM13` (amount exceeds the clearing system limit), `AM14`, `BE01`, `BE04`, `DS24` (waiting time expired), `DT04` (future date not supported), `DUPL`, `FF02` (syntax error), `FF03` (invalid payment type information), `MD07`, `NARR`, `RC01`, `RC04` (invalid creditor bank identifier), `SL03`, `TM01`. RTP adds numeric codes: `1100` any other reason, `9909` switch malfunction, `9910` processing error, `9912` receiving participant not available. The same guide lists the valid FedNow status codes as `ACTC`, `ACWP`, `ACCC`, `BLCK`, `PDNG`, `RJCT`.

**RTP network** [TC1] [TC2]: up to USD 10 million per payment since 9 February 2025 (USD 1 million from April 2022, USD 100,000 before). It runs every hour of every day, settlement is final, and any federally insured depository institution can take part. Search summaries of the operator's questions page and 2022 rules mention a request for return of funds message and a request for payment message, and say a sending bank may set lower limits for its own customers [TC3].

**Faster Payments (UK)** [UK4] [UK5].

| Payment type | What it is | Timing |
|---|---|---|
| Single immediate payment | A one-off payment, sent at any hour | Usually arrives almost at once, occasionally up to two hours. The central infrastructure answers the sending bank within 15 seconds, and a rejection carries a reason |
| Forward-dated payment | A one-off payment set up in advance for a chosen date | Sent on that date, at any hour |
| Standing order | A fixed amount to the same payee on a schedule | See section 5 |
| Direct corporate access | Bulk files sent by a business straight to the system | Same day, 24 hours a day |

All four types allow up to GBP 1 million per payment, and each bank sets its own lower limits. The system started in 2008, runs every day of the year, and carried 5.55 billion payments worth GBP 4.84 trillion in 2025 [UK4] [UK5]. Form3's Faster Payments API names the types `ImmediatePayment`, `ForwardDatedPayment` and `StandingOrder` in `scheme_payment_type`, and returns the scheme's own code in `scheme_status_code` [FO3].

**ACH returns and notifications of change.** The return code decides how long the receiving bank has [MT8] [MT9]:

| Code | Meaning | Time limit for the return |
|---|---|---|
| `R01` | Insufficient funds | 2 banking days |
| `R02` | Account closed | 2 banking days |
| `R03` | No account, or unable to locate the account | 2 banking days |
| `R04` | Invalid account number structure | 2 banking days |
| `R05` | Unauthorised debit to a consumer account using a corporate class code | 60 calendar days |
| `R06` | Returned at the originating bank's request | not defined |
| `R07` | Authorisation revoked by the customer | 60 calendar days |
| `R08` | Payment stopped | 2 banking days |
| `R09` | Uncollected funds | 2 banking days |
| `R10` | Customer says the originator is not known or not authorised | 60 calendar days |
| `R11` | Customer says the entry does not match the terms of the authorisation | 60 calendar days |
| `R14`, `R15` | Representative payee deceased, account holder deceased | 2 banking days |
| `R16` | Account frozen, or returned on sanctions grounds | 2 banking days |
| `R20` | Non-transaction account | 2 banking days |
| `R24` | Duplicate entry | 2 banking days |
| `R29` | Corporate customer says the entry is not authorised | 2 banking days |

- Other codes in the same table: `R12` account sold to another bank, `R13` invalid routing number, `R17` file edit criteria, `R23` credit refused by the receiver, `R31` permissible return of a corporate entry [MT8].
- Notifications of change tell the sender to fix stored details and do not return the money: `C01` incorrect account number, `C02` incorrect routing number, and `C03`, `C05`, `C06`, `C07`, `C08`, `C09`, `C13`, `C14`. Modern Treasury updates the stored external account automatically and raises an event [MT8].
- `R10` and `R11` were split on 1 April 2020. `R11` covers a wrong amount, a debit earlier than authorised and an incomplete transaction. The receiving bank must get a written statement of unauthorised debit from its customer. After an `R11` the originator may fix the error and send a new entry within 60 days of the return's settlement date without a new authorisation [NA1].
- Search summary only: originators are measured on return rates, with thresholds of 0.5% for unauthorised returns, 3.0% for administrative returns (`R02`, `R03`, `R04`) and 15.0% overall, and a returned entry may be sent again at most twice [NA2].
- Class codes seen on an ACH payment order: `CCD`, `PPD`, `CTX`, `WEB`, `TEL` [MT1].

**Wires.** Modern Treasury treats a wire as a payment order of `type` `wire` with the same status list as other rails [MT1]. Stripe's wire network is `us_domestic_wire`: it needs the recipient's name and full address, and the tracking details are two reference fields named `imad` and `omad` (an ACH payment has a `trace_id` instead) [ST7].

**Confidence: high** for the SEPA time limits and reason codes (rulebooks and guidance read) and for the FedNow clock and message set (readiness guide read). **Medium** for Faster Payments (overview pages only), for the US instant reject codes (one bank's guide), and for the ACH table (a third-party table, checked against Nacha for `R10` and `R11` only). **Low** for the FedNow limit date, the ACH return rate thresholds and the RTP message names (search summaries), and for Bacs Direct Credit (nothing read).

---

### 4. Direct debit: mandates and R-transactions

**What it does.** A direct debit is a pull payment. The creditor holds the payer's mandate and asks its own bank to collect from the payer's account. The payer does not approve each collection, so the scheme gives the payer refund rights and defines a set of exception flows with time limits. SEPA calls these R-transactions. The payer's bank needs the mandate data, the collection, and a clock for each exception.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| SEPA Direct Debit Core (and the business-to-business scheme) | European Payments Council | Billers and banks in SEPA | Rulebook is a public PDF | Every collection carries the mandate data. Exceptions: Reject, Refusal, Return, Refund, Reversal, all through the same clearing mechanism as the collection. | [EPC3] [EPC1] [EPC7] |
| Bacs Direct Debit | Bacs (Pay.UK) | UK billers and banks | Scheme rules were not found. Report codes verified from two third-party guides, the Guarantee from the scheme's consumer site | Daily reports with one-character reason codes: AUDDIS, ADDACS, ARUDD, DDICA. | [UK1] [UK2] [UK3] [FO6] |
| ACH debit entries | Nacha | US billers and banks | See section 3 | Returns by `R` code, with a 60 calendar day window for unauthorised consumer debits. | [MT8] [NA1] |
| Form3 SEPA Direct Debit and Bacs APIs | Form3 | Banks and fintechs | Yes, open docs | `POST /v1/transaction/directdebits`, `/v1/transaction/mandates`, `/v1/transaction/claims/`, each with child submissions and admissions. | [FO4] [FO6] |
| ISO 20022 mandate messages | ISO | Schemes that run mandates as messages | Yes, open catalogue | `pain.009` to `pain.012` (initiation, amendment, cancellation, acceptance report), `pain.017` and `pain.018` (copy and suspension). | [ISO3] |

#### Shapes worth modelling

**Mandate and collection fields (SEPA Core rulebook attribute numbers)** [EPC3].

- Mandate: unique mandate reference (AT-M001), type of mandate: paper or e-mandate (AT-M002), underlying contract identifier (AT-M003), date of signing (AT-M008), signature (AT-M009), signing date of the cancellation (AT-M011), creditor name (AT-E001), Creditor Identifier (AT-E005), creditor IBAN (AT-C001), debtor name (AT-P001), debtor address (AT-P005), debtor IBAN (AT-D001), debtor bank BIC (AT-D002).
- Collection: amount in euro (AT-T002), due date (AT-T013), settlement date (AT-T051), remittance information (AT-T012), purpose (AT-T007), category purpose (AT-T008), and the sequence type (AT-M006).
- Sequence type values: one-off, recurrent, first, last, reversal. Since November 2016 "first" is optional and a first collection can be sent as recurrent (`RCUR`). Form3 names them `DirectDebitFirst`, `DirectDebitRecurring`, `DirectDebitFinal`, `DirectDebitOneOff` in `scheme_payment_type` [EPC3] [FO4]. The four-letter ISO codes `FRST`, `OOFF` and `FNAL` for the other three are *general knowledge, unverified*.
- Amendment: a collection can flag that the mandate changed, with the reason (AT-M007): a new mandate reference (the original is kept in AT-M005), a new Creditor Identifier or creditor name, or a new debtor account. Form3: `mandate_amendment_indicator` [EPC3] [FO4].
- Exception message: type of R-message (AT-R001), who started it (AT-R002), reason code (AT-R004), refund compensation (AT-R006) [EPC3].

**Collection timeline (SEPA Core)** [EPC3].

- The creditor tells the payer about the collection at least 14 calendar days before the due date, unless they agreed otherwise.
- The collection reaches the payer's bank no earlier than 14 calendar days and no later than one Inter-PSP Business Day before the due date. The rule is the same for first, one-off and recurrent collections.
- Due date, settlement date and debit date are the same day. If the due date is not an Inter-PSP Business Day (the TARGET calendar), settlement moves to the next one.
- A mandate lapses when no collection has been presented for 36 months: the creditor must cancel it.

**R-transactions (SEPA Core)** [EPC3] [EPC1]:

| Type | Who starts it | When | Time limit | Reason codes |
|---|---|---|---|---|
| Reject | Creditor's bank, clearing mechanism or payer's bank | Before settlement | Before settlement | `AC01`, `AC04`, `AC06`, `AC13`, `AG01`, `AG02`, `AM04`, `AM05`, `BE05`, `CNOR`, `DNOR`, `ED05`, `FF01`, `MD01`, `MD02`, `MD07`, `MS02`, `MS03`, `RC01`, `RR01` to `RR04`, `SL01` |
| Refusal | The payer | Before settlement | Handled as a Reject, or as a Return if settlement has happened | `MS02` |
| Return | Payer's bank | After settlement | Settled at the latest 5 Inter-PSP Business Days after the settlement date | `AC01`, `AC04`, `AC06`, `AC13`, `AG01`, `AG02`, `AM04`, `AM05`, `MD01`, `MD07`, `MS02`, `MS03`, `RC01`, `RR01` to `RR04`, `SL01` |
| Reversal | The creditor or its bank | After settlement, for a collection that should not have been made | Within 5 Inter-PSP Business Days after the due date | `AM05`, `MS02`, `MS03` |
| Refund of an authorised collection | The payer, through its bank | No questions asked | Claimed within 8 weeks of the debit date. Settled at the latest 2 Inter-PSP Business Days after that | `MD06` |
| Refund of an unauthorised collection | The payer, through its bank | No valid mandate | Claimed within 13 months of the debit date | `MD01` |
| Revocation, request for cancellation | The creditor, its bank | Before settlement | Outside the scheme, agreed between the parties | none |

- Meanings specific to direct debit: `AC13` the debtor account is a consumer account (business scheme only), `AG02` wrong sequence type (for example a recurrent collection after a one-off), `BE05` Creditor Identifier incorrect, `MD02` mandate data missing or incorrect, `SL01` a service of the payer's bank such as blocking a creditor or limiting amount or frequency [EPC1].
- Both refund codes apply to the Core scheme only [EPC1].
- `MS03` (reason not specified) is for countries where the law forbids giving the real reason, for example in place of `AC04`, `AM04`, `MD07` or `RR01` to `RR04` [EPC1].
- A payer's bank that pays a refund has the right to a "refund compensation" for the interest it lost, recovered from the creditor's side [EPC3].

**Form3's direct debit resources** [FO4]: `POST /v1/transaction/directdebits` with children `/submissions`, `/admissions`, `/returns`, `/reversals`, `/decisions`, `/recalls`, and `POST /v1/transaction/mandates` with `PATCH /v1/transaction/mandates/{id}`.

- Fields: `payment_scheme` (`SEPADDCORE`, `SEPADDB2B`), `scheme_payment_type`, `mandate_amendment_indicator`, `mandate_signature_date`, `category_purpose_coded`, `payment_purpose_coded`, `instruction_id`, `structured_reference`, `ultimate_debtor`, `ultimate_beneficiary`.
- Submission `status`: `accepted`, `validation_pending`, `validation_passed`, `released_to_gateway`, `queued_for_delivery`, `pending` (waiting for settlement), `delivery_confirmed`, `delivery_failed`. Admission `status`: `pending`, `confirmed`, `failed`. Mandate submission `status`: `accepted`, `validation_pending`, `delivery_confirmed`, `delivery_failed`.
- A return has `return_code` and `return_initiator`: `BANK` for a return, `CUSTOMER` for a refund, with `compensation_amount`. A reversal has `reason_code` (`AM05`, `MS02`, `MS03`). A decision is `answer: rejected` with a `reason_code`. A recall has `reason_code` (`AGNT`, `DUPL`, `FRAD`, `CURR`, `CUST`, `CUTA`, `TECH`, `UPAY`).

**Bacs Direct Debit: the Guarantee** [UK3]. It is offered by every bank and building society that accepts Direct Debit instructions. The biller must give 10 working days' notice of a change to amount, date or frequency unless agreed otherwise. If the biller or the bank makes an error, the payer gets a full and immediate refund from the bank (and must pay it back if not entitled to it). The payer can cancel at any time by telling the bank. After refunding, the paying bank can recover the money from the biller through the indemnity claim process [UK2].

**Bacs Direct Debit: reports and codes** [UK1] [FO6]. Reports are available each working day at 6am. A successful collection produces no message.

| Report | What it reports | Codes |
|---|---|---|
| AUDDIS | Problems lodging an instruction, usually three working days after it was submitted | `1` cancelled by payer, `2` payer deceased, `3` account transferred, `5` no account, `6` no instruction, `B` account closed, `C` account transferred (new details supplied), `F` invalid account type, `G` bank will not accept Direct Debits on the account, `H` instruction has expired, `I` payer reference is not unique, `K` cancelled by paying bank, `L` incorrect payer's account details, `M` transaction code or user status incompatible, `N` transaction disallowed at payer's branch, `O` invalid reference, `P` payer's name not present, `Q` service user's name blank |
| ADDACS | Changes and cancellations made at the payer's bank | `0` cancelled, refer to payer, `1` cancelled by payer, `2` payer deceased, `3` account transferred to a new bank, `B` account closed, `C` account transferred to a different branch, `D` advance notice disputed, `E` instruction amended, `R` instruction reinstated |
| ARUDD | Collections returned unpaid | `0` refer to payer, `1` instruction cancelled, `2` payer deceased, `3` account transferred, `4` advance notice disputed, `5` no account, `6` no instruction, `7` amount differs, `8` amount not yet due, `9` presentation overdue, `A` service user differs, `B` account closed |
| DDICA | Indemnity claims raised against the biller | `1` amount or date differs from the advance notice, `2` no advance notice received, `3` instruction cancelled by paying bank, `4` payer cancelled directly with the biller, `5` no instruction held, `6` signature fraudulent, `7` claim raised at the biller's request, `8` biller name disputed (from Form3's claim `reason_code` list) |

- Form3 models a Bacs instruction as a mandate with `scheme_payment_type` `DirectDebitInstructionNew` or `DirectDebitInstructionCancel`, `payment_scheme: BACS` and a `frequency` (daily, weekly, fortnightly, monthly, bimonthly, quarterly, yearly). An indemnity claim is `POST /v1/transaction/claims/` with a submission `status` of `accepted`, `validation_pending`, `queued_for_delivery`, `delivery_confirmed` or `delivery_failed`. A claim can be reversed [FO6].
- How long a biller has to challenge an indemnity claim was not verified: search summaries give 14 working days, 9 days and 8 working days [UK6].

**Confidence: high** for SEPA Direct Debit (rulebook and guidance read) and for the Form3 shapes. **Medium** for the Bacs codes (two third-party sources that agree; the scheme's own documents were not read). **Low** for indemnity claim time limits.

---

### 5. Standing orders

**What it does.** A standing order is the payer's own instruction to its bank to pay a fixed amount to the same payee on a schedule. The bank stores the instruction, and on each due date its scheduler creates an ordinary credit transfer and sends it over a rail. It differs from a direct debit in who is in control: the payer sets it up and changes it, and the payee cannot change the amount or date (*general knowledge, unverified*).

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Standing order (one of four Faster Payments types) | Pay.UK | UK banks and their customers | Overview page is public | A fixed amount to the same recipient on a recurring schedule, sent on working days. | [UK5] |
| FPS Direct payments API | Form3 | Banks and fintechs | Yes, open docs | The same payment resource as any Faster Payment, with `scheme_payment_type` set to `StandingOrder`. | [FO3] |
| SEPA Credit Transfer | European Payments Council | Banks in SEPA | Rulebook is a public PDF | The rulebook text does not mention standing orders: a search of the extracted text for "standing order", "recurrent" and "periodic" found nothing. | [EPC5] |

#### Shapes worth modelling

**The instruction and each payment it produces are different things.** On the Faster Payments rail a standing order payment is an ordinary payment that carries a type code (`StandingOrder`, beside `ImmediatePayment` and `ForwardDatedPayment`) [FO3]. The schedule itself (amount, payee, frequency, first, next and final dates) stays inside the bank and never travels on the rail (*general knowledge, unverified*).

**Execution day rules (UK)** [UK5]:

- Standing orders are sent Monday to Friday, not on bank holidays.
- If the due date falls on a weekend or bank holiday, the payment moves to the next working day.
- The arrival time is not guaranteed. At least 90% are sent by 6 am.
- The limit is the scheme limit, up to GBP 1 million per payment.
- A forward-dated payment is the one-off version: set up in advance, sent once on the chosen date, at any hour.

**Future dating in a payment platform.** Modern Treasury has no standing order resource on the pages read. A payment order has `effective_date` and `process_after`, so a recurring schedule would be built by the caller [MT1].

**Confidence: medium** for the UK execution rules (one scheme overview page). **Low** for everything else: no public description of a bank's standing order record was read for this slice.

---

### 6. Card issuer processing

**What it does.** The issuer processor answers authorisation requests for the bank's cards in real time, keeps a hold on the account until the purchase clears, posts the cleared transaction, and reverses or expires holds that never clear. It also runs each card through its life (issue, activate, suspend, replace, terminate), enforces spending controls, and manages the PIN and the wallet tokens. It speaks ISO 8583 style messages to the card networks and an API or webhooks to the bank's ledger.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Marqeta Core API | Marqeta | Fintechs and banks running card programmes | Yes, open docs | REST/JSON: `/cards`, `/cardtransitions`, `/cardproducts`, `/velocitycontrols`, `/cases`. Every transaction event has a dotted `type` such as `authorization.clearing`. The customer's own ledger can decide each authorisation (Gateway JIT Funding). | [MQ1] [MQ3] [MQ4] [MQ5] [MQ6] [MQ8] [MQ9] |
| Stripe Issuing | Stripe | Platforms that issue cards to their users | Yes, open docs | Objects with prefixed ids: authorization `iauth_`, transaction `ipi_`, card `ic_`, cardholder `ich_`, dispute `idp_`. A synchronous webhook, `issuing_authorization.request`, asks for a decision. | [ST1] [ST2] [ST4] [ST6] |
| Adyen Issuing | Adyen | Platforms and marketplaces | Yes, open docs | Payment stages are reported by `balancePlatform.transfer.created` and `balancePlatform.transfer.updated` webhooks. A "relayed authorisation" webhook asks for a decision. | [AD1] [AD2] |
| Galileo Pro API (documentation now served from docs.tech.sofi.com) | Galileo (SoFi) | US fintechs and prepaid programmes | Yes, open docs | Cards have a one-letter status. A Modify Status call takes a numbered type. Responses carry a numeric status code. | [GA1] [GA2] [GA3] |
| ISO 8583 | ISO | Card networks, processors, ATM switches | The standard itself was not read. An encyclopedia summary was | A message type indicator of four digits, one or two bitmaps, then numbered data elements. | [I8] |
| EMV 3-D Secure | EMVCo | Issuers, acquirers, merchants | EMVCo says the specifications are free to download. Not read | Data exchange between merchant and issuer to authenticate the cardholder, with an optional challenge. | [EM1] |
| EMV Payment Tokenisation | EMVCo | Networks, wallets, issuers | EMVCo says the specification is free to download. Not read | A token stands in for the card number and is restricted to one merchant, device or scenario. | [EM2] |

#### Shapes worth modelling

**Card states.**

| Source | Field | Values |
|---|---|---|
| Marqeta | `state` | `UNACTIVATED`, `ACTIVE`, `SUSPENDED`, `TERMINATED`, `LIMITED`, `UNSUPPORTED` [MQ1] [MQ2] |
| Stripe | `status` | `inactive` (the default), `active`, `canceled` (permanent) [ST4] |
| Galileo | one-letter status | `W` waiting to be processed (default for a new physical card), `X` set to emboss, `Y` ready to activate, `N` normal and active, `D` disabled (can be reopened), `B` set automatically after too many failed PIN attempts, `L` lost, `S` stolen, `C` cancelled, `Z` cancelled without refund. `L`, `S`, `C` and `Z` are permanent [GA1] |

- Galileo approves a card transaction only when both the card and the account are `N`. Freezing a card does not change its status but blocks most authorisations [GA1].
- Marqeta fulfilment runs beside the state: `fulfillment_status` = `ISSUED`, `ORDERED`, `REORDERED`, `REJECTED`, `SHIPPED`, `DELIVERED`, `DIGITALLY_PRESENTED` [MQ1] [MQ2].
- Marqeta account holders have their own status: `unverified`, `limited`, `active`, `suspended`, `closed` [MQ4].

**A state change is its own record with a channel and a reason (Marqeta)** [MQ3]. `POST /cardtransitions` with `card_token`, `state` (`ACTIVE`, `SUSPENDED`, `TERMINATED`), `channel` (`API`, `IVR`, `FRAUD`, `ADMIN`, `SYSTEM`), `reason_code` and free-text `reason`. History: `GET /cardtransitions/card/{token}`.

- Reason codes: `00` activated for the first time, `01` requested by you, `02` inactivity, `03` address cannot accept mail, `04` negative account balance, `05` account under review, `06` suspicious activity, `07` activity outside programme parameters, `08` confirmed fraud, `09` sanctions list match, `10` card reported lost, `11` card cloned, `12` account or card information compromised, `13` temporary status change, `16` card expired, `17` failed identity checks, `21` initiated by a third party such as a digital wallet, `22` PIN retry limit reached, `23` card reported stolen, `86` notification of death.
- The response `type` names what happened: `state.activated`, `state.suspended`, `state.reinstated`, `state.terminated`, `state.limited`, or `fulfillment.issued`, `.ordered`, `.rejected`, `.shipped`, `.delivered`, `.digitally_presented`.
- Stripe records why on the card: `cancellation_reason` (`design_rejected`, `fulfillment_error`, `lost`, `stolen`), `replacement_reason` (`damaged`, `expired`, `fulfillment_error`, `lost`, `stolen`), with `replaced_by` and `replacement_for` linking old and new cards [ST4].

**Card fields.**

- Marqeta: `token`, `user_token`, `card_product_token`, `last_four`, `pan`, `expiration` (MMyy), `expiration_time`, `barcode`, `pin_is_set`, `state`, `state_reason`, `fulfillment_status`, `instrument_type` (`PHYSICAL_MSR`, `PHYSICAL_ICC`, `PHYSICAL_CONTACTLESS`, `PHYSICAL_COMBO`, `VIRTUAL_PAN`), `reissue_pan_from_card_token`, `new_pan_from_card_token`, `metadata`. Endpoints: `POST /cards`, `GET /cards/{token}`, `PUT /cards/{token}`, `GET /cards/user/{token}`, `GET /cards/{token}/showpan`, `POST /cards/getbypan`. Settings fall back from the card to the bulk order to the card product [MQ1] [MQ2] [MQ9].
- Stripe: `type` (`physical`, `virtual`), `brand`, `last4`, `exp_month`, `exp_year`, `cardholder`, `shipping` (`carrier`, `service`, `status`, `tracking_number`, `eta`), `wallets` (`apple_pay.eligible`, `google_pay.eligible`, `primary_account_identifier`), `spending_controls` [ST4].

**Authorisation, clearing and the hold.**

- Marqeta distinguishes dual-message transactions (an authorisation, then a clearing) from single-message ones (one message that both approves and posts, as with PIN debit). Transaction `state`: `PENDING`, `CLEARED`, `COMPLETION`, `DECLINED` [MQ5].
- Marqeta event types [MQ4]: `authorization`, `authorization.incremental`, `authorization.advice` (lowers an existing authorisation), `authorization.reversal`, `authorization.reversal.issuerexpiration` (the hold expired at the issuer), `authorization.clearing`, `authorization.account_verification`, `authorization.atm.withdrawal`, `authorization.cashback`, `authorization.quasi.cash`, `refund`, `refund.authorization`, `pindebit`, `pindebit.atm.withdrawal`, `pindebit.balanceinquiry`, `pindebit.cashback`, `pindebit.refund`, `pindebit.reversal`, `balanceinquiry`, `original.credit.authorization` (money pushed to the card), `fee.charge`, plus the chargeback types in section 7.
- Events are chained by `preceding_related_transaction_token`. A purchase can clear in parts: `is_final_clearing`, `amount_to_be_released`, `multi_clearing_sequence_number`, `multi_clearing_sequence_count`. Each partial clearing reduces the hold [MQ5].
- Stripe Authorization: `status` = `pending`, `closed`, `expired`, `reversed`, with `approved`, `amount`, `merchant_amount`, `merchant_currency`, `authorization_method` (`chip`, `contactless`, `keyed_in`, `online`, `swipe`), `card_presence`, `merchant_data` (`category`, `category_code`, `name`, `city`, `country`, `postal_code`, `network_id`), `verification_data` (`address_line1_check`, `address_postal_code_check`, `cvc_check`, `expiry_check`, each `match`, `mismatch` or `not_provided`), `request_history[]` (`amount`, `approved`, `reason`, `reason_message`), `transactions`, `wallet` [ST1].
- Stripe Transaction: `type` = `capture` or `refund`. A capture has a negative `amount`. It points at its `authorization`, but a capture can arrive with none (a forced capture) [ST2].
- Adyen stages: request received, then authorised (the amount is reserved, not deducted), then one of adjusted, expired, cancelled or changed by scheme advice, then captured (full, partial, several partial captures, overcapture, or a forced capture marked `authorisationType: syntheticAuthorisation`), then possibly refunded. A hold typically lasts 7 days, depending on the scheme and authorisation type [AD1].
- How long Marqeta keeps a hold was not stated on the pages read.

**Decline reasons.**

- Marqeta `response.code` (about 190 codes) [MQ5]: `0000` approved, `0002` partially approved, `1001` card expired, `1002` suspicious, `1003` card suspended, `1004` stolen, `1005` lost, `1011` card not found, `1016` insufficient funds, `1017` previously reversed, `1806` card not active, `1809` incorrect PIN, `1817` usage limit reached, `1821` invalid merchant, `1825` security code mismatch, `1826` address check failed, `1832` merchant category or merchant restriction, `1834` velocity limit, `1838` international transaction declined, `1841` over the maximum authorisation amount, `1846` ATM use not allowed, `1847` e-commerce not allowed, `1869` identity checks required.
- Stripe keeps the reason per attempt in `request_history[].reason`. Values seen: `verification_failed`, `webhook_timeout`, `webhook_error`, `network_fallback` [ST1] [ST6].
- ISO 8583 (1987) response codes in data element 39: `00` approved, `05` do not honor, `51` not sufficient funds, `54` expired card, `91` issuer or switch inoperative [I8].

**Asking the bank's own system in real time.** All three API processors can pass each authorisation to the customer for a decision.

| Processor | How it asks | How to answer | Time limit and fallback |
|---|---|---|---|
| Marqeta (Gateway JIT Funding) | POST to your endpoint with a `jit_funding` object: `token`, `method`, `user_token`, `amount`, `original_jit_funding_token`, `balances` | HTTP 200 approves. HTTP 402 declines, with a `decline_reason` (27 values, for example `INSUFFICIENT_FUNDS`, `AMOUNT_LIMIT_EXCEEDED`, `CARD_NOT_ACTIVE`, `SUSPECTED_FRAUD`, `STOP_PAYMENT`, `CLOSED_ACCOUNT`, `INVALID_MERCHANT`, `TRANSACTION_NOT_PERMITTED`) | Time limit not stated on the pages read. A stand-in mode approves by preset rules when the endpoint is down (`standin_approved_by` = `COMMANDO_AUTO` or `COMMANDO_MANUAL`) [MQ6] [MQ7] |
| Stripe | Webhook event `issuing_authorization.request`, with the amount in `pending_request` | HTTP 200 with JSON `approved` (true or false), and optionally a lower `amount` when `pending_request.is_amount_controllable` is true | 2 seconds, then the default set in the account's timeout settings applies. If the issuing balance is too low, the request is declined without calling the webhook [ST6] |
| Adyen (relayed authorisation) | Webhook POST with the transaction data and rule results | HTTP 200 with `status` = `Authorised` or `Refused` | 2000 milliseconds. Then the configured fallback applies (default approval or default refusal), set separately for connection errors and invalid responses [AD2] |

Marqeta's JIT `method` says which messages need an answer (`pgfs.authorization`, `pgfs.auth_plus_capture`, `pgfs.authorization.incremental`, `pgfs.balanceinquiry`) and which only inform the ledger (`pgfs.authorization.capture`, `pgfs.authorization.reversal`, `pgfs.refund`, `pgfs.force_capture`, `pgfs.adjustment.credit`, `pgfs.adjustment.debit`) [MQ6].

**Spending controls.**

- Marqeta velocity control: `usage_limit` (a count, -1 for unlimited), `amount_limit`, `velocity_window` (`DAY`, `WEEK`, `MONTH`, `QUARTER`, `YEAR`, `LIFETIME`, `TRANSACTION`), `currency_code`, `association` (a card product or a user), `merchant_scope` (`mid`, `mcc`, `mcc_group`), `approvals_only`, `include_purchases`, `include_withdrawals`, `include_transfers`, `include_cashback`, `include_credits`, `active`. `GET /velocitycontrols/user/{user_token}/available` returns what is left. At most 90 spend controls per programme [MQ8].
- Stripe `spending_controls`: `allowed_categories`, `blocked_categories`, `spending_limits[]` (`amount`, `categories`, `interval`, example `daily`), `spending_limits_currency` [ST4].

**ISO 8583 message type indicator** [I8]. Four digits: version (0 = 1987, 1 = 1993, 2 = 2003), class, function, origin.

| Digit | Values |
|---|---|
| Class | 1 authorisation, 2 financial, 3 file actions, 4 reversal and chargeback, 5 reconciliation, 6 administrative, 7 fee collection, 8 network management |
| Function | 0 request, 1 request response, 2 advice, 3 advice response, 4 notification, 5 notification acknowledgement |
| Origin | 0 acquirer, 1 acquirer repeat, 2 issuer, 3 issuer repeat |

- Examples: `0100` authorisation request, `0110` its response, `0120` authorisation advice, `0200` financial request, `0210` its response, `0220` financial advice, `0400` reversal request, `0420` reversal advice, `0430` its response, `0800` and `0810` network management.
- A primary bitmap flags data elements 1 to 64. Its first bit says a secondary bitmap (65 to 128) follows.
- Data elements worth keeping on a card transaction: 2 card number, 3 processing code, 4 amount, 7 transmission date and time, 11 system trace audit number, 12 and 13 local time and date, 14 expiry, 18 merchant category code, 22 point of service entry mode, 37 retrieval reference number, 38 authorisation code, 39 response code, 41 terminal id, 42 card acceptor id, 43 card acceptor name and location, 49 currency, 54 additional amounts, 55 chip data, 90 original data elements (on a reversal).

**Tokens and wallets.**

- EMVCo: a payment token replaces the card number with another value whose use is restricted, for example to one merchant, device or payment scenario. Token Service Providers are identified by codes that EMVCo assigns. A Payment Account Reference links transactions made with tokens to the card number behind them. The current framework is version 2.4, published 9 July 2026 [EM2].
- Marqeta raises digital wallet token events `fulfillment.requested`, `state.request_declined`, `state.activated`, `state.suspended`, `state.reinstated`, `state.terminated`, and a `token.activation-request` transaction type [MQ4].
- Stripe marks an authorisation's `wallet` as `apple_pay`, `google_pay` or `samsung_pay`, and both authorisations and transactions carry a `token` reference [ST1] [ST2].

**3-D Secure.** EMVCo describes it as an exchange of transaction, payment method and device data between merchant and issuer, after which the issuer may ask for a challenge (a one-time passcode, knowledge questions or biometrics) on higher-risk purchases. It recommends version 2.2 or higher, and lists a draft 2.4.0.0 [EM1]. Marqeta raises `threedstransition.initialization` and `threedstransition.completion` events [MQ4]. The protocol's message names and status values were not read.

**Galileo response codes** [GA2]: `0` success, `1` required parameters missing, `2` invalid parameter, `4` login failed, `12` invalid customer account, `24` duplicate transaction, `26` limit exceeded, `40` insufficient balance, `44` no records found, `55` transaction already being processed, and negative values for failures on Galileo's side (`-1` system failure, `-3` network or system failure). Search summaries add that Modify Status types are numbered (type 5 cancels a card) [GA3].

**Confidence: high** for Marqeta, Stripe Issuing and the Adyen pages read (reference pages read directly). **Medium** for Galileo (two pages) and for ISO 8583 (an encyclopedia summary, not the standard, and each network uses its own variant). **Low** for 3-D Secure and tokenisation details beyond the two EMVCo overview pages.

---

### 7. Card disputes and chargebacks

**What it does.** When a cardholder disputes a card transaction, the issuer raises a dispute through the card network against the merchant's bank (the acquirer). The network's rules fix which reasons are allowed, what each side must show, how many rounds there are and how many days each round lasts. The issuer's system has to carry a case from the cardholder's claim to a final outcome and move the money provisionally on the way.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Visa Core Rules and Visa Product and Service Rules, chapter 11 (Dispute Resolution) | Visa | Visa issuers and acquirers | Yes, one public PDF (edition of 24 October 2026) | Four dispute categories, each with numbered conditions, and a fixed sequence of stages with time limits. | [VI1] |
| Visa Dispute Management Guide for Merchants | Visa | Merchants | Yes, public PDF (October 2026) | One chapter per dispute condition, written for the merchant side. | [VI2] |
| Mastercard Chargeback Guide | Mastercard | Mastercard issuers and acquirers | Not read: every fetch of a Mastercard PDF returned HTTP 403. The public rules page lists "Mastercard Rules", "Transaction Processing Rules" and a "Chargebacks Made Simple Guide" | Stages and time limits below come from two processors' guides. | [MC1] [MQ10] [AD4] |
| Marqeta Disputes API (one version for Visa, one for Mastercard) | Marqeta | Card programmes on Marqeta | Yes, open docs | A dispute is a case: `/cases` with transitions, network dispute transitions, contents (documents), actions, events and milestones. | [MQ10] [MQ11] [MQ12] |
| Stripe Issuing disputes | Stripe | Platforms on Stripe Issuing | Yes, open docs | A dispute object with `evidence` shaped by its `reason`, and a five-value `status`. | [ST3] [ST5] |
| Adyen chargeback guidelines | Adyen | Merchants on Adyen (the acquiring side) | Yes, open docs | Stage names and the merchant's defence windows per network. | [AD3] [AD4] |

#### Shapes worth modelling

**Reason families (Visa)** [VI1] [VI2]:

| Category | Conditions |
|---|---|
| 10 Fraud | 10.1 EMV Liability Shift Counterfeit Fraud, 10.2 EMV Liability Shift Non-Counterfeit Fraud, 10.3 Other Fraud: Card-Present Environment, 10.4 Other Fraud: Card-Absent Environment, 10.5 Visa Monitoring Programs |
| 11 Authorization | 11.1 Card Recovery Bulletin, 11.2 Declined Authorization, 11.3 No Authorization / Late Presentment |
| 12 Processing Errors | 12.2 Incorrect Transaction Code, 12.3 Incorrect Currency, 12.4 Incorrect Account Number, 12.5 Incorrect Amount, 12.6 Duplicate Processing / Paid by Other Means, 12.7 Invalid Data |
| 13 Consumer Disputes | 13.1 Merchandise/Services Not Received, 13.2 Cancelled Recurring Transaction, 13.3 Not as Described or Defective Merchandise/Services, 13.4 Counterfeit Merchandise, 13.5 Misrepresentation, 13.6 Credit Not Processed, 13.7 Cancelled Merchandise/Services, 13.8 Original Credit Transaction Not Accepted, 13.9 Non-Receipt of Cash at an ATM |

This edition has no condition 12.1 [VI1].

**Stages and time limits (Visa)** [VI1]. There are two flows. Processors call the first "allocation" and the second "collaboration" [MQ11] [AD3].

| Stage | Categories 10 and 11 | Categories 12 and 13 |
|---|---|---|
| Dispute | Issuer, within the limit for the condition | Issuer, within the limit for the condition |
| Dispute response | Not a stage in this flow | Acquirer, 30 calendar days from the dispute processing date |
| Pre-arbitration attempt | Acquirer, 30 calendar days from the dispute processing date | Issuer, 30 calendar days from the dispute response processing date |
| Pre-arbitration response | Issuer, 30 calendar days from the processing date of the attempt | Acquirer, 30 calendar days from the processing date of the attempt |
| Arbitration (Visa decides) | The acquirer may file, 10 calendar days from the processing date of the pre-arbitration response | The issuer may file, 10 calendar days from the processing date of the pre-arbitration response |

Footnotes in the rules set shorter limits for domestic transactions in some countries.

**How long the issuer has to raise a dispute (Visa)** [VI1]:

- 10.1 to 10.4: 120 calendar days from the transaction processing date.
- 10.5: 120 calendar days from the date of the monitoring programme report.
- 11.1 to 11.3: 75 calendar days from the transaction processing date.
- 12.6: 120 calendar days from the transaction processing date.
- 13.1: the issuer must first wait 15 calendar days in listed cases (30 for travel agencies and ticket agencies when the provider cancelled). The dispute must be processed within 120 calendar days of the transaction processing date, or of the last date the cardholder expected the goods or services.
- 13.7: wait 15 calendar days from the return or cancellation, then 120 calendar days.

**Evidence rules that shape the data (Visa).**

- Before disputing, the issuer must account for credits the merchant already gave. For disputes processed on or after 24 April 2027 it must net all related credits and debits from the same merchant, from 120 calendar days before the transaction up to the dispute date, and dispute only the net amount [VI1].
- The acquirer may send "Compelling Evidence" with a pre-arbitration attempt. The issuer must then certify that it contacted the cardholder and explain why the cardholder still disputes [VI1].
- "Compelling Evidence 3.0" applies to condition 10.4 only: earlier undisputed transactions with the same cardholder, processed within 365 calendar days before the disputed one and more than 120 calendar days before the dispute [VI2].
- Rapid Dispute Resolution lets a merchant set rules in advance to accept certain disputes. An accepted request credits the cardholder automatically, and the later stages do not apply [VI2] [VI1].

**Mastercard stages, as two processors describe them.** These are not from Mastercard's own guide.

- Marqeta's guide lists the stages with service levels: presentment (the acquirer, 7 calendar days), initial chargeback (45 days), second presentment, also called representment (45 days), pre-arbitration (45 days), arbitration (30 days). A chargeback must be submitted within 120 days, or within 90 days of settlement for an ATM transaction [MQ10].
- Adyen's merchant view: notification of chargeback, chargeback, information supplied (the merchant's defence), chargeback reversed, pre-arbitration, second chargeback, scheme arbitration. The merchant has 40 days to defend. The issuer has 45 days from the defence to file pre-arbitration. Reason codes 4808, 4870 and 4871 skip pre-arbitration. The losing side pays an arbitration fee of up to USD 600 [AD4].
- Adyen gives its merchants 18 days to defend a Visa chargeback (9 days for US and Canada domestic payments from 21 July 2025), which is shorter than the network's 30 [AD3].
- The names of the Mastercard reason codes (for example 4837 no cardholder authorisation, 4853 cardholder dispute, 4834 point of interaction error, 4808 authorisation-related) are *general knowledge, unverified*.

**The issuer's case record (Marqeta)** [MQ12] [MQ11] [MQ10].

- Endpoints: `POST /cases`, `GET /cases`, `GET /cases/{token}`, `POST /cases/{token}/transitions` (case state), `POST /cases/{token}/disputetransitions` (network stage), `POST /cases/{token}/contents` with GET, PUT and DELETE (documents), `POST /cases/{token}/actions`, `POST /cases/{token}/events`, `GET /cases/{token}/milestones`. The Visa version adds `/cases/{token}/associated_transactions` so that related transactions are resolved before the case goes to the network.
- Case states: `OPEN`, `OPEN_WITH_ACTION_REQUIRED`, `READY`, `CHARGEBACK_INITIATED`, `CLOSED`. A `REVIEW` action moves a case to `READY`. A case can be withdrawn only before it goes to the network (`WITHDRAW_AND_CLOSE`, reason code 40).
- Visa reasons are grouped as `FRAUD`, `AUTH`, `PROCESSING`, `CONSUMER`, with short codes: `IAN` incorrect account number, `ITA` incorrect transaction amount, `IC` incorrect currency, `IT` incorrect transaction code, `LP` late presentment, `DP` duplicate or paid by other means, `CR` cancelled recurring transaction, `CS` cancelled merchandise or services, `CN` credit not processed, `DM` damaged or defective, `NR` not received, `ND` not as described, `CL` non-receipt of cash or load.
- Network stage events: `chargebacktransition.initiated`, `.representment`, `.prearbitration`, `.prearbitration.responded`, `.arbitration`, `.case.won`, `.case.lost`, `.network.rejected`, `.written.off.issuer`, `.written.off.program` [MQ4].
- Money events: `authorization.clearing.chargeback`, `.chargeback.completed`, `.chargeback.provisional.credit`, `.chargeback.provisional.debit`, `.chargeback.reversal`, `.chargeback.writeoff`, `authorization.clearing.representment`, with a `pindebit.` twin for each [MQ4] [MQ10].

**The issuer's dispute record (Stripe)** [ST3] [ST5].

- `status`: `unsubmitted` (evidence can still be edited), `submitted` (sent to the network, only `metadata` can change), then `won` or `lost`. `expired` if it was never submitted in time.
- A dispute can be submitted once. No evidence can be added afterwards. An authorisation cannot be disputed, only the captured transaction, and a refund cannot be disputed.
- Reasons in the guide: fraudulent, canceled, duplicate, not as described, not received, no valid authorization, other. The `evidence` object holds one sub-object matching the `reason`. Fraud means the cardholder denies taking part: a cardholder who was tricked into paying must use another reason. For a consumer dispute the cardholder must first try to resolve it with the merchant, and that attempt is part of the evidence.
- The amount can be partial, and must be reduced by any refund already given.
- Stripe's own windows for submitting: for Visa, 110 days from the transaction date for most fraud and processing error disputes, 65 days for authorisation disputes, and 110 days from the cancellation or expected delivery date for consumer disputes. For Mastercard the same, except 80 days for authorisation, incorrect amount and duplicate disputes. Each later round takes 30 days or less, and the whole process typically 30 to 90 days.
- `loss_reason` (22 values) records why a dispute was lost, for example `cardholder_authentication_issuer_liability`, `transaction_electronically_read`, `refund_issued`, `merchandise_delivered_or_shipped`, `transaction_authorized`, `submitted_beyond_allowable_time_limit`, `invalid_duplicate_dispute`, `invalid_incorrect_amount_dispute`, `invalid_no_authorization`, `excess_disputes_in_timeframe` (more than 35 disputes on the card in 120 calendar days).

**Provisional credit (United States).** Marqeta's guides say that under Regulation E a provisional credit for the disputed amount is typically due within 10 days of the customer's first contact, and that if the dispute is not resolved within 45 days the credit becomes permanent [MQ10] [MQ11]. Stripe says the investigation can take 45 or 90 days depending on the case, with the same rule that an unresolved provisional credit becomes permanent, and that a business card's liability for unauthorised use is generally capped at USD 50 under Regulation Z [ST5]. If a dispute is won the cardholder must be reimbursed. If it is lost the issuer chooses [ST5].

**Confidence: high** for the Visa categories, stages and time limits (the rules PDF was read directly) and for the Marqeta and Stripe record shapes. **Medium** for Mastercard stage lengths (two processors' guides that do not fully agree: 45 days against 40). **Low** for Mastercard reason code names and for anything in Mastercard's own guide, which could not be read.

---

### Source list

**ISO 20022**
- [ISO1] https://www.iso20022.org/catalogue-messages/additional-content-messages/external-code-sets : opened (in a browser; a plain fetch returned HTTP 403)
- [ISO2] https://www.iso20022.org/sites/default/files/media/file/ExternalCodeSets_JSON.zip : opened (the JSON file inside it, `3Q2026_externalcodesets_v1.json`, read in a browser; 164 code sets)
- [ISO3] https://www.iso20022.org/iso-20022-message-definitions (searched for pacs.002, pain.001, camt.05 and pain.01) : opened (in a browser)

**European Payments Council** (the PDF host is europeanpaymentscouncil.eu without "www"; pages on the "www" host returned HTTP 403 to a plain fetch)
- [EPC1] https://europeanpaymentscouncil.eu/sites/default/files/kb/file/2024-11/EPC173-14%20v8.0%20Guidance%20on%20Reason%20Codes%20for%20SDD%20R-transactions.pdf : opened (PDF text extracted and read in full)
- [EPC2] https://europeanpaymentscouncil.eu/sites/default/files/kb/file/2024-11/EPC135-18%20v6.0%20Guidance%20on%20Reason%20Codes%20for%20SCT%20R-transactions.pdf : opened (PDF text extracted and read in full)
- [EPC3] https://europeanpaymentscouncil.eu/sites/default/files/kb/file/2025-10/EPC016-06%202025%20SDD%20Core%20Rulebook%20version%201.1.pdf : opened (PDF text extracted; time cycle, R-transaction and attribute sections read)
- [EPC4] https://europeanpaymentscouncil.eu/sites/default/files/kb/file/2025-10/EPC004-16%202025%20SCT%20Instant%20Rulebook%20v1.1.pdf : opened (PDF text extracted; execution time, time-out, reject and recall sections read)
- [EPC5] https://europeanpaymentscouncil.eu/sites/default/files/kb/file/2026-09/EPC125-05%202025%20SCT%20Rulebook%20version%201.2.pdf : opened (PDF text extracted; sections 4.2 to 4.4 read, whole text searched)
- [EPC6] https://www.europeanpaymentscouncil.eu/document-library/rulebooks/2025-sepa-credit-transfer-rulebook-version-12 : opened (in a browser)
- [EPC7] https://www.europeanpaymentscouncil.eu/document-library/rulebooks/2025-sepa-direct-debit-core-rulebook-version-1-2 : search result only (fetch returned HTTP 403)

**UK schemes**
- [UK1] https://gocardless.com/direct-debit/receiving-messages/ : opened (third-party guide)
- [UK2] https://www.bacs.co.uk/operating/indemnity-claims : opened (overview only; the sub-page https://www.bacs.co.uk/operating/indemnity-claims/handling-indemnity-claims/ returned menus without content)
- [UK3] https://www.directdebit.co.uk/direct-debit-guarantee/ : opened
- [UK4] https://www.wearepay.uk/what-we-do/payment-systems/faster-payment-system/ : opened
- [UK5] https://www.wearepay.uk/what-we-do/payment-systems/faster-payment-system/types-of-faster-payment-transactions/ : opened
- [UK6] https://www.accesspaysuite.com/blog/direct-debit-indemnity-claims/ , https://gocardless.com/guides/posts/what-is-an-indemnity-claim , https://help.clubright.co.uk/en/articles/7891482 : search result only

**US rails**
- [NA1] https://www.nacha.org/rules/differentiating-unauthorized-return-reasons : opened
- [NA2] https://www.nacha.org/rules/ach-network-risk-and-enforcement-topics : search result only
- [FED1] https://explore.fednow.org/resources/customer-readiness-guide.pdf : opened (PDF text extracted, version dated 9/23/26; message tables, timeout clock and accept-without-posting sections read)
- [FED2] https://frbservices.org/news/press-releases/090525-fednow-transaction-limit-increase : opened (only the title was returned); https://www.frbservices.org/news/communications/111225-fednow-transaction-limit-increase : search result only (the fetch returned HTTP 404). Three direct fetches of the FedNow Service Operating Procedures PDF also returned HTTP 404
- [CR1] https://docs.crossriver.com/apis/payments/instant-payments/error-codes-instant-payments : opened (all 150,000 characters, in two parts; a participant bank's guide)
- [TC1] https://www.theclearinghouse.org/payment-systems/rtp/ : opened
- [TC2] https://www.theclearinghouse.org/payment-systems/Articles/2024/12/Higher_10_Million_RTP_Network_Transaction_Limit_Empowers_New_Uses_12-04-2024 : opened
- [TC3] https://www.theclearinghouse.org/-/media/new/tch/documents/payment-systems/rtp_operating_rules_effective_06-10-2022.pdf and the questions section of [TC1] : search result only

**Swift**
- [SW1] https://developer.payments.jpmorgan.com/docs/treasury/payment-status-track-n-trace-with-gpi/doc : opened (a bank's guide)
- [SW2] https://www.swift.com/products/swift-gpi , https://developer.swift.com/apis : not read (both returned HTTP 403); the UETR description is from a search result for a swift.com page

**Form3** (the documentation site is script-rendered; it was opened in a browser and its content file https://www.api-docs.form3.tech/2026-12-16T15:39:32/content/db-cbd5eea8.json was read)
- [FO1] https://www.api-docs.form3.tech/api/schemes/fps-direct/payments/overview and the introduction and basics pages of the same section : opened
- [FO2] https://www.api-docs.form3.tech/api/schemes/fps-direct/basics/errors-status-codes and .../basics/timeouts : opened
- [FO3] https://www.api-docs.form3.tech/api/schemes/fps-direct/payments/outbound-payments and the other payment pages of the section : opened
- [FO4] https://www.api-docs.form3.tech/api/schemes/sepa-direct-debit/ (section) : opened
- [FO5] https://www.api-docs.form3.tech/api/schemes/sepa-credit-transfer/ (section) : opened
- [FO6] https://www.api-docs.form3.tech/api/schemes/bacs/ (section) : opened
- [FO7] https://www.api-docs.form3.tech/api/schemes/fps-direct/event-notifications/ (section) : opened

**Modern Treasury** (base: https://docs.moderntreasury.com)
- [MT1] /platform/reference/payment-order-object : opened
- [MT2] /platform/reference/return-object : opened
- [MT3] /platform/reference/expected-payment-object : opened
- [MT4] /platform/reference/incoming-payment-detail-object : opened
- [MT5] /platform/reference/transaction-object : opened
- [MT6] /platform/reference/reversals : opened
- [MT7] /platform/reference/create-reversal : opened
- [MT8] /payments/docs/ach-return-codes : opened
- [MT9] /payments/docs/returns-overview : opened
- [MT10] /platform/reference/pagination : opened
- [MT11] /platform/reference/idempotent-requests : opened
- [MT12] /platform/reference/errors : opened
- [MT13] /docs/reversing-a-payment-order : search result only
- [MT14] /platform/reference/webhooks : opened
- [MT15] /platform/reference/payment-orders : opened

**Stripe** (pages fetched as markdown)
- [ST1] https://docs.stripe.com/api/issuing/authorizations/object : opened
- [ST2] https://docs.stripe.com/api/issuing/transactions/object : opened
- [ST3] https://docs.stripe.com/api/issuing/disputes/object : opened
- [ST4] https://docs.stripe.com/api/issuing/cards/object : opened
- [ST5] https://docs.stripe.com/issuing/purchases/disputes : opened
- [ST6] https://docs.stripe.com/issuing/controls/real-time-authorizations : opened
- [ST7] https://docs.stripe.com/treasury/moving-money/financial-accounts/out-of/outbound-payments : opened

**Wise**
- [WI1] https://docs.wise.com/api-reference/transfer : opened
- [WI2] https://docs.wise.com/api-reference/gpi-tracking : opened

**Gated or unread payment platforms**
- [AC1] https://aciconnetic.developers.aciworldwide.com/account-to-account , https://aciconnetic.developers.aciworldwide.com/referencedocs/connetic-reference-docs : search result only
- [VO1] https://www.celent.com/solutions/368570809 , https://www.volantetech.com/resources/volante-technologies-volpay-ecosystem-of-business-services/ : search result only (no developer portal was returned by the search)
- [BL1] https://www.applytosupply.digitalmarketplace.service.gov.uk/g-cloud/services/664691206365291 , https://www.bottomline.com/uk/products/ptx : search result only
- [FI1] https://www.finastra.com/sites/default/files/file/2025-04/resource-finastra-global-payplus-factsheet.pdf : search result only (the developer portal is covered in section A)

**Marqeta** (base: https://www.marqeta.com/docs)
- [MQ1] /core-api/cards : opened
- [MQ2] /core-api/cards/create-card.md : opened
- [MQ3] /core-api/card-transitions and /core-api/card-transitions/create-card-transition.md : opened
- [MQ4] /core-api/event-types : opened (all three parts of about 300,000 characters)
- [MQ5] /developer-guides/about-transactions.md : opened
- [MQ6] /core-api/gateway-jit-funding-messages : opened
- [MQ7] /developer-guides/about-jit-funding : opened
- [MQ8] /core-api/velocity-controls and /core-api/velocity-controls/create-velocity-control.md : opened
- [MQ9] /core-api/card-products : opened (endpoint list only)
- [MQ10] /developer-guides/managing-mastercard-disputes.md : opened
- [MQ11] /developer-guides/managing-visa-disputes.md : opened
- [MQ12] /core-api/disputes-visa , /core-api/disputes-mastercard : opened (endpoint lists)

**Adyen**
- [AD1] https://docs.adyen.com/issuing/payment-stages/ : opened
- [AD2] https://docs.adyen.com/issuing/authorisation/relayed-authorisation/ : opened
- [AD3] https://docs.adyen.com/risk-management/chargeback-guidelines/visa-chargebacks.md : opened
- [AD4] https://docs.adyen.com/risk-management/chargeback-guidelines/mastercard-chargebacks.md : opened

**Galileo** (docs.galileo-ft.com now redirects to docs.tech.sofi.com)
- [GA1] https://docs.tech.sofi.com/pro/docs/card-statuses : opened
- [GA2] https://docs.tech.sofi.com/pro/reference/api-reference-global-response-statuses : opened
- [GA3] https://docs.galileo-ft.com/pro/reference/api-reference-modify-status-types , https://docs.galileo-ft.com/pro/docs/post_modifystatus : search result only

**Card networks and card standards**
- [VI1] https://usa.visa.com/dam/VCOM/download/about-visa/visa-rules-public.pdf : opened (PDF text extracted, edition of 24 October 2026; chapter 11 process tables and time limit tables read)
- [VI2] https://usa.visa.com/dam/VCOM/global/support-legal/documents/merchants-dispute-management-guidelines.pdf : opened (PDF text extracted, October 2026; contents, life cycle and Compelling Evidence sections read)
- [MC1] https://www.mastercard.com/us/en/business/support/rules.html : opened (in a browser; the list of public documents only). The documents themselves were not read: https://www.mastercard.us/content/dam/public/mastercardcom/na/global-site/documents/chargeback-guide.pdf and https://www.mastercard.com/content/dam/mccom/shared/business/support/rules-pdfs/chargebacks-made-simple-guide.pdf returned HTTP 403
- [I8] https://en.wikipedia.org/wiki/ISO_8583 : opened (an encyclopedia summary, not the standard)
- [EM1] https://www.emvco.com/emv-technologies/3-d-secure/ : opened
- [EM2] https://www.emvco.com/emv-technologies/payment-tokenisation/ : opened

## C. Lending, onboarding and financial crime

Scope: loan origination and credit decisioning, loan servicing (repayment schedule, allocation of a repayment, arrears and days past due, payoff figure, restructures and payment arrangements, write-off), collections and recoveries, credit bureau data, expected credit loss staging under IFRS 9, customer onboarding and KYC (identity and document checks, company registry lookups, risk rating, periodic review), sanctions and politically exposed person (PEP) screening, transaction monitoring and suspicious activity report filing, and fraud (signals, scoring, authorised push payment reimbursement). Research date: 17 Dec 2026. Public sources only.

**How to read the source tags.** Every claim carries a tag such as `[MU2]` or `[SR1]`. The source list at the end gives the exact URL and whether the page was **opened** (fetched and read) or is a **search result only** (the search engine returned the URL and a summary, but the page was not read). Where a fetch was refused, the list says so. Anything marked *general knowledge, unverified* comes from no source at all and should be treated as a design suggestion, not a fact. The "Who typically uses it" columns, and the product names in rows marked gated, are *general knowledge, unverified* throughout. Tags are local to this section: they point at the source list at the end of section C.

**Overall finding.** About fifty products, standards and rules were checked. The open material is deepest in four places. (1) Loan servicing: Mambu (complete OpenAPI files), Apache Fineract (documentation and source code) and LoanPro publish loan states, schedules, repayment allocation, arrears fields, payoff previews, reschedules and write-offs field by field. (2) Identity verification: Entrust (formerly Onfido), Sumsub, Persona, Trulioo, Jumio and Alloy all publish references, and Companies House and GLEIF are open registries. (3) Name screening: ComplyAdvantage, OpenSanctions and the OFAC file specification. (4) Regulatory formats and rules: the FinCEN SAR XML guide, two national goAML guides, Metro 2 codes as restated by two vendors, Basel and EBA default definitions, Regulation F, Regulation E and the UK reimbursement rules for authorised push payment scams. Loan origination is public for US mortgages only (ICE Encompass, Blend, a MeridianLink operation list, MISMO). Nothing readable was found for collections platforms (FICO, C&R Software, Experian PowerCurve), bureau report contents (Experian and Equifax show a catalogue but keep each reference behind an account; TransUnion is gated), the large transaction monitoring suites other than Oracle and SAS (NICE Actimize, Napier, Feedzai; Unit21 now redirects to a login) or bank fraud vendors (Sardine, Featurespace, Feedzai, BioCatch). For fraud scoring the only open reference is Stripe Radar, a merchant product, used here as a stand-in for shape.

---

### 1. Loan origination and credit decisioning

**What it does.** The loan origination system takes an application (borrowers, income, assets, liabilities, the property or other collateral), orders checks (credit report, verification of income, valuation), runs pricing and a credit decision (automated underwriting first, then an underwriter who sets conditions), produces disclosures and closing documents, and hands the funded loan to servicing. Each stage is tracked as a milestone or status, and anything the underwriter still needs is tracked as a condition tied to a document.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Encompass (Developer Connect) | ICE Mortgage Technology | US mortgage lenders | Yes, open reference | REST/JSON. `POST /encompass/v3/loans` on `https://api.elliemae.com` (test host `https://concept.api.elliemae.com`) with a required `loanFolder` query parameter. The body is a `LoanContract` with `applications[]` holding `borrower`, `coborrower` and `property`. Returns `201`. Separate API families for milestones, enhanced conditions and eFolder documents. | [EN1] [EN2] [EN3] [EN4] |
| Blend (lending platform API) | Blend | US banks and credit unions: mortgage, consumer lending, account opening | Yes, open reference | REST/JSON at `https://api.blendlabs.com` (beta host `https://api.beta.blendlabs.com`). HTTP Basic or Bearer, headers `blend-target-instance` and `blend-api-version` (13.0.0 on the page read). Cursor paging. Event subscriptions delivered as webhooks. | [BL1] [BL2] [BL3] |
| nCino Mortgage API | nCino | US mortgage lenders | Guide index open. Endpoint reference not read | The portal lists guides: "Authentication", "Common Error Messages", "Webhooks", "Webhook Retry and Resend". A third-party catalogue describes OAuth 2.0 client credentials and loan milestone webhooks. No endpoint path was verified. | [NC1] [NC2] |
| nCino Bank Operating System (commercial lending) | nCino | Commercial and retail banks | Not found; not verified | No public endpoint documentation was found. | [NC2] |
| MeridianLink Mortgage web service | MeridianLink | US credit unions and community banks | Partly: a SOAP operation list is open. No REST portal was found | One SOAP service, `Loan.asmx`, lists 97 operations, among them `Create`, `CreateLead`, `ConvertLeadToLoan`, `Load`, `Save`, `AddBorrower`, `LockLoanProgram`, `SubmitToDesktopUnderwriter`, `RunInternalPricing`, `TaskEdit`, `GetAuditLog`. | [ML1] |
| FusionFabric.cloud lending APIs | Finastra | Commercial and consumer lenders | Not readable; not verified | Press material says an API catalogue exists. No endpoint-level lending documentation was found. | [FI1] |
| MISMO Reference Model (3.6.3 is current; 3.4 is the version in the files read) | MISMO, the US mortgage industry standards body | US mortgage lenders, investors and their vendors | Standard. Most files open after accepting a licence | XML. Container path `MESSAGE / DEAL_SETS / DEAL_SET / DEALS / DEAL`. A `DEAL` holds `LOANS`, `PARTIES`, `COLLATERALS`, `ASSETS`, `LIABILITIES`, `EXPENSES`, `SERVICES`, `RELATIONSHIPS`. | [MI1] [MI2] [MI3] |
| PowerCurve Customer Acquisition (decision engine) | Experian | Banks and lenders | Named in Experian's public catalogue. Reference needs an account; not verified | No fields read. | [EX1] |

#### Shapes worth modelling

**Application resource.** Encompass create-loan body: `LoanContract` with `applications[]`, each holding `borrower` and `coborrower` (examples `FirstName`, `LastName`, `TaxIdentificationIdentifier`) and `property` (`LoanPurposeType`, `StreetAddress`, `City`, `State`, `PostalCode`). Query parameters: `loanFolder` (required), `action` (value `tpoRegister`), `loId`, and template parameters (`templateType`, `templatePath`) [EN1]. Blend application list item: `id`, `status`, `applicationStatus`, `applicationExperienceType`, `losId`, `crmId`, `parties`, `loanPurposeType`, `solutionSubType`, `leadId` [BL1]. The Blend object carries two foreign ids, `losId` (the record in the back-office origination system) and `crmId`, with filters `losId-exists`, `losId-eq`, `crmId-eq`, `party-email-eq`, `exportable`, `archivedStatus` [BL1]: the customer-facing application and the back-office system are separate systems joined by an export.

**Statuses and milestones.**

| Source | Field | Values |
|---|---|---|
| Encompass | milestones (13 predefined; administrators can rename them and add their own) | "Started", "Qualification", "Processing", "Submittal", "Cond. Approval", "Resubmittal", "Approval", "Doc Preparation", "Docs Signing", "Funding", "Post Closing", "Shipping", "Completion" [EN2] |
| Blend | `status` (display text) | "Pending Email Invitation", "Email Invitation Sent", "Email Invitations Sent", "Application Ready to Start", "Application in Progress", "Application Completed", "DENIED", "Underwriting", "1/2 in Progress", "2/2 in Progress", "1/2 Submitted", "Closing", "Closed" [BL1] |
| Blend | `applicationStatus` | `LENDER_SETUP`, `IN_PROGRESS`, `SUBMITTED`, `FOLLOW_UP_ONLY`, `TAKEN_OVER`, `CLOSED`, `DENIED` [BL1] |
| Blend | party `status` | `CREATED`, `INVITED`, `IN_APPLICATION`, `SUBMITTED` [BL1] |
| Fineract (application held in the servicing system) | `status` | 100 submitted and pending approval, 200 approved, 400 withdrawn by applicant, 500 rejected [FL2] |
| Mambu (same) | `accountState` | `PARTIAL_APPLICATION`, `PENDING_APPROVAL`, `APPROVED`, `CLOSED_REJECTED` [MU2] |

Encompass milestone operations: retrieve one or all milestones of a loan, change the milestone schedule, check for past-due work, mark a milestone completed. Each milestone has a loan associate assigned, and some roles are "milestone-free" [EN2]. Path from a changelog (search result only): `GET /v3/loans/{loanId}/milestones` [EN5].

**Conditions.** Encompass has two models, chosen per loan by `loan.useEnhancedConditionIndicator` (field id `ENHANCEDCOND.X1`; true means enhanced conditions, false means standard). Settings APIs define what is allowed: condition types, statuses, sources, recipients and "Prior To" values, at `/encompass/v3/settings/loan/conditions/types`, `/set` and `/templates`. Loan-level operations add, update and remove conditions, add comments, and assign or unassign documents [EN3]. The value lists themselves were not on the page read. Search result only: `PATCH /v3/loans/{loanId}/conditions` [EN5]. Blend's equivalent is a follow-up ("List Follow-Ups for an Application") [BL2].

**Documents.** Encompass treats eFolder documents and eFolder attachments as separate resources [EN4]; search result only: `GET /encompass/v3/loans/{loanId}/documents`, `GET .../documents/{documentId}`, `PATCH .../documents` [EN5]. Blend groups: "Documents", "Packages" ("Post a package"), "Tax transcripts", "Incomes", "Assets" [BL2].

**Decisioning hand-offs.** MeridianLink's operation names show the usual outside calls from an origination system: `SubmitToDesktopUnderwriter`, `GetDesktopUnderwriterCasefileStatus` and `ImportFromFannieMae` (automated underwriting at Fannie Mae), `RunInternalPricing`, `LockLoanProgram` and `RegisterLoanProgram` (pricing and rate lock), `CreateConsumerDocumentRequest` (asking the borrower for a document), `TaskEdit`, `TaskResolve`, `GetAuditLog` [ML1]. In the lending cores the decision is a named command with a date: Fineract `approve` (`approvedOnDate`, `approvedLoanAmount`, `expectedDisbursementDate`), `reject` (`rejectedOnDate`), `withdrawnByApplicant` (`withdrawnOnDate`), `undoApproval` [FL1]; Mambu `REQUEST_APPROVAL`, `SET_INCOMPLETE`, `APPROVE`, `UNDO_APPROVE`, `REJECT`, `WITHDRAW` [MU2]. No credit decision engine's API (scorecards, policy rules, reason codes) could be read.

**Keeping systems in step.** Blend: `GET /home-lending/applications` returns active applications newest first, `limit` 1 to 100 (default 50), `cursor`, response `nextCursor` and `prevCursor`, plus `skippedApplicationIds` when `skip-invalid-loans` is set [BL1]. Operations "Export Application Data" and "Initiate Application Export", and events ("Get Events", "Get Event Description") [BL2]. A webhook listener must be HTTPS, validate inbound calls, keep an event history and accept a "Health Check event" before it is activated [BL3]. MeridianLink uses polling: `ListModifiedLoansByAppCode` (changes in the last 90 days), then `ClearModifiedLoanByNameByAppCode`; `LoadMismo23ByLoanName` exports MISMO 2.3.1 [ML1].

**MISMO container.** `DEAL` children: `ABOUT_VERSIONS`, `ASSETS`, `COLLATERALS`, `COMMUNICATION_EVENTS`, `DEAL_DETAIL`, `EXPENSES`, `EXTENSION`, `LIABILITIES`, `LITIGATIONS`, `LOANS`, `PARTIES`, `REFERENCE`, `RELATIONSHIPS`, `SERVICES`, `SUPPORTING_RECORD_SETS`. `RELATIONSHIPS` links parties, loans and roles by xlink [MI2]. Example path from an investor specification (search result only): `MESSAGE/DEAL_SETS/DEAL_SET/DEALS/DEAL/COLLATERALS/COLLATERAL/PROPERTIES/PROPERTY` [MI3]. Version 3.6.3 is dated June 2, 2026 [MI1].

**Confidence: high** for Blend statuses and Encompass milestones (read directly). **Medium** for Encompass create-loan and conditions (one page each; the error format was not seen), MeridianLink (operation names only) and MISMO (a third-party viewer of the 3.4 schema). **Low** for nCino, Finastra and credit decision engines: nothing verified.

---

### 2. Loan servicing

**What it does.** The servicing system holds the booked loan. It builds the repayment schedule, accrues interest, takes repayments and splits each one across principal, interest, fees and penalties, counts days past due, quotes a payoff figure, applies restructures and payment holidays, and writes off what will not be recovered. Statements, collections, credit bureau reporting and provisioning all read from it.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Mambu (API v2, loans) | Mambu | Digital lenders and banks | Yes, open docs and OpenAPI files | REST/JSON, media type `application/vnd.mambu.v2+json`. Actions are POSTs on colon sub-paths: `/loans/{loanAccountId}:changeState`, `:payOff`, `:previewPayOffAmounts`, `:writeOff`, `:reschedule`, `:refinance`. Money posts through typed sub-resources such as `/loans/{loanAccountId}/repayment-transactions`. | [MU1] [MU2] [MU5] |
| Apache Fineract (loans) | Apache Software Foundation | Microfinance institutions, credit unions, fintech lenders | Yes, open docs and source code | REST/JSON. Commands as query strings: `loans/{loanId}?command=approve`, `loans/{loanId}/transactions?command=repayment`. Reschedule requests are their own resource (`rescheduleloans`). Delinquency ranges and buckets under `/v1/delinquency`. | [FL1] [FL5] |
| LoanPro | LoanPro | US consumer and auto lenders | Yes, open reference | OData-style REST at `https://loanpro.simnang.com/api/public/api/1/odata.svc/`, for example `Loans({id})/StatusArchive`. Headers `Autopal-Instance-Id` and a bearer `Authorization`. Writes are `PUT` on the loan with nested `results[]` arrays. | [LP1] [LP2] [LP4] |
| Peach Finance | Peach | US fintech lenders | Could not be read; not verified | docs.peachfinance.com returned no text (the page is drawn by script). | [PF1] |
| Loan modules of the FIS and Fiserv cores | FIS, Fiserv | US banks | Gated or unreadable; not verified | A search found no public FIS reference. The Fiserv Banking Hub documentation URL redirected to a bot check. | [FG1] [FG2] |

#### Shapes worth modelling

**Loan states.**

| Source | Field | Values |
|---|---|---|
| Mambu | `accountState` | `PARTIAL_APPLICATION`, `PENDING_APPROVAL`, `APPROVED`, `ACTIVE`, `ACTIVE_IN_ARREARS`, `CLOSED`, `CLOSED_WRITTEN_OFF`, `CLOSED_REJECTED` [MU2] |
| Mambu | `accountSubState` | `PARTIALLY_DISBURSED`, `LOCKED`, `LOCKED_CAPPING`, `REFINANCED`, `RESCHEDULED`, `WITHDRAWN`, `REPAID`, `REJECTED`, `WRITTEN_OFF`, `TERMINATED`, `SUSPENDED` [MU2] |
| Fineract | `status` (id, code, value) | 100 `SUBMITTED_AND_PENDING_APPROVAL`, 200 `APPROVED`, 300 `ACTIVE`, 303 `TRANSFER_IN_PROGRESS`, 304 `TRANSFER_ON_HOLD`, 400 `WITHDRAWN_BY_CLIENT`, 500 `REJECTED`, 600 `CLOSED_OBLIGATIONS_MET`, 601 `CLOSED_WRITTEN_OFF`, 602 `CLOSED_RESCHEDULE_OUTSTANDING_AMOUNT`, 700 `OVERPAID` [FL2] |
| LoanPro | `loanStatusText` with `loanSubStatusText` | Example in the docs: "Collection Account" (id 5) with sub-status "Write-Off" (id 29). The full lists were not on the page read [LP1] |

Fineract returns the status as an object with boolean helpers: `pendingApproval`, `waitingForDisbursal`, `active`, `closedObligationsMet`, `closedWrittenOff`, `closedRescheduled`, `closed`, `overpaid` [FL1].

**Lifecycle (Mambu, as documented)** [MU1]:

| Action or event | Result |
|---|---|
| Request approval, on a Partial Application | Pending Approval. "Set Incomplete" sends it back to Partial Application |
| Approve | Approved (Undo Approve exists) |
| Reject, Withdraw | Closed (Rejected), Closed (Withdrawn) (Undo Reject and Undo Withdraw exist) |
| Disburse | Active (Undo Disburse exists) |
| A repayment becomes late (automatic) | Active (in Arrears). Returns to Active once all due repayments are made |
| Lock | Locked: interest, fees and penalties are suspended. Unlock applies the charges that accrued meanwhile |
| Terminate (some products only) | Terminated: the whole outstanding amount becomes due at once (Undo Terminate exists) |
| Pay-off, or all installments repaid | Closed (all obligations met) |
| Write off | Closed (Written Off) |
| Reschedule, Refinance | Closed (Rescheduled) or Closed (Refinanced), with a new linked loan account |

**State changes as named actions.** Mambu: `POST /loans/{loanAccountId}:changeState` with `action` = `REQUEST_APPROVAL`, `SET_INCOMPLETE`, `APPROVE`, `UNDO_APPROVE`, `REJECT`, `WITHDRAW`, `CLOSE`, `UNDO_REJECT`, `UNDO_WITHDRAW`, `UNDO_CLOSE`, `SUSPEND`, `UNSUSPEND`; it answers 102 when the same idempotent request is still being processed [MU2] [MU4]. Separate POSTs: `:payOff`, `:previewPayOffAmounts`, `:writeOff`, `:undoWriteOff`, `:reschedule`, `:undoReschedule`, `:refinance`, `:undoRefinance`, `:terminate`, `:applyInterest`, `:applyAccruedPenalty`, `:changeArrearsSettings`, `:changeDueDatesSettings`, `:changeInterestRate`, `:changeLoanTerm`, `:changePeriodicPayment`, `:changeRepaymentValue` [MU2]. Fineract: `loans/{loanId}?command=` with `approve`, `undoApproval`, `reject`, `withdrawnByApplicant`, `disburse`, `disburseToSavings`, `undoDisbursal`, `assignLoanOfficer`, `unassignLoanOfficer`, `recoverGuarantees`; and `loans/{loanId}/transactions?command=` with `repayment`, `waiveInterest`, `writeoff`, `undowriteoff`, `prepayLoan`, `recoverypayment`, `refundByCash`, `foreclosure` [FL1].

**Repayment schedule.**

- Mambu installment: `number`, `dueDate`, `lastPaidDate`, `repaidDate`, `lastPenaltyAppliedDate`, `isPaymentHoliday`, `state` = `PENDING`, `LATE`, `PAID`, `PARTIALLY_PAID`, `GRACE`. For each of `principal`, `interest`, `fee` and `penalty` there is an `amount` with `expected`, `paid` and `due` (interest and penalty also carry `tax`; fee adds `expectedUnapplied` and `feeDetails[]`). Also `expectedClosingBalance` and `interestAccrued`. `GET /installments` needs `dueFrom` and `dueTo` and covers loans in `ACTIVE` or `ACTIVE_IN_ARREARS` [MU3].
- Fineract schedule period (43 fields in source): `period`, `fromDate`, `dueDate`, `obligationsMetOnDate`, `complete`, `daysInPeriod`, `principalDue`, `principalPaid`, `principalWrittenOff`, `principalOutstanding`, `principalLoanBalanceOutstanding`, the same due, paid, waived, written-off and outstanding set for interest, fee charges and penalty charges, then `totalDueForPeriod`, `totalPaidForPeriod`, `totalPaidInAdvanceForPeriod`, `totalPaidLateForPeriod`, `totalOutstandingForPeriod`, `totalOverdue`, `downPaymentPeriod` [FL4]. A schedule can be previewed before booking with `loans?command=calculateLoanSchedule`, and read back with `associations=repaymentSchedule`, `originalSchedule` or `futureSchedule` [FL1].
- Terms that drive the schedule. Fineract: `principal`, `numberOfRepayments`, `repaymentEvery`, `repaymentFrequencyType`, `loanTermFrequency`, `loanTermFrequencyType` (0 days, 1 weeks, 2 months, 3 years), `interestRatePerPeriod`, `amortizationType` (0 equal principal payments, 1 equal installments), `interestType` (0 declining balance, 1 flat), `interestCalculationPeriodType`, `graceOnPrincipalPayment`, `fixedEmiAmount`, `daysInYearType` [FL1]. Mambu: `interestCalculationMethod` = `FLAT`, `DECLINING_BALANCE`, `DECLINING_BALANCE_DISCOUNTED`, `EQUAL_INSTALLMENTS`; `interestType` = `SIMPLE_INTEREST`, `CAPITALIZED_INTEREST`, `COMPOUNDING_INTEREST`; `interestChargeFrequency` = `ANNUALIZED`, `EVERY_MONTH`, `EVERY_FOUR_WEEKS`, `EVERY_WEEK`, `EVERY_DAY`, `EVERY_X_DAYS` [MU2].

**Allocation of a repayment.**

- Mambu: the product holds an allocation order that decides which component is paid first on prepayments, partial repayments and fee or penalty payments. The page's illustration is fees, then penalties, interest, principal (shown as an example, not stated as a default), and the order can be overridden for a single repayment through the API [MU6]. `paymentMethod` is `HORIZONTAL` or `VERTICAL` [MU2]. Search result only: horizontal matches a payment to installments by due date, vertical applies it across the account's balances by component in the product's order, and the product field is `repaymentAllocationOrder` [MU7].
- Mambu per-repayment override: `customPaymentAmounts[]`, each an `amount` and a `customPaymentAmountType` = `PRINCIPAL`, `INTEREST`, `MANUAL_FEE`, `UPFRONT_DISBURSEMENT_FEE`, `LATE_REPAYMENT_FEE`, `PAYMENT_DUE_FEE`, `PENALTY`, `INTEREST_FROM_ARREARS`, `NON_SCHEDULED_FEE`, `UNAPPLIED_FUNDS` and others. `installmentEncodedKey` aims the payment at one installment. Every posted transaction reports how it was split, in `affectedAmounts` (`principalAmount`, `interestAmount`, `interestFromArrearsAmount`, `feesAmount`, `penaltyAmount`, `deferredInterestAmount`, `paymentHolidaysInterestAmount`), and the balances after it, in `accountBalances` (`principalBalance`, `totalBalance`, `arrearsPosition`, `advancePosition`) [MU5].
- Fineract: the loan names its strategy in `transactionProcessingStrategyCode`. Options listed: 1 "Mifos style", 2 "Heavensfamily", 3 "Creocore", 4 "RBI (India)", 5 "Principal Interest Penalties Fees Order", 6 "Interest Principal Penalties Fees Order", 7 "Early Payment Strategy" [FL1].
- LoanPro: the waterfall belongs to the payment type. "Regular" pays fees, then interest, then principal; "IPF" pays interest, principal, then fees; a custom type can be forced by the user. Portions that can be ordered: due principal, due interest, due fees, payoff fees, principal balance, due discount, due escrow and single escrow buckets. Anything left over goes to principal by default [LP3].
- Early and over payments. Mambu `futurePaymentsAcceptance` = `NO_FUTURE_PAYMENTS`, `ACCEPT_FUTURE_PAYMENTS`, `ACCEPT_OVERPAYMENTS`; `prepaymentRecalculationMethod` = `NO_RECALCULATION`, `RESCHEDULE_REMAINING_REPAYMENTS`, `RECALCULATE_SCHEDULE_KEEP_SAME_NUMBER_OF_TERMS`, `RECALCULATE_SCHEDULE_KEEP_SAME_PRINCIPAL_AMOUNT`, `RECALCULATE_SCHEDULE_KEEP_SAME_TOTAL_REPAYMENT_AMOUNT`, `REDUCE_AMOUNT_PER_INSTALLMENT`, `REDUCE_NUMBER_OF_INSTALLMENTS`, `REDUCE_NUMBER_OF_INSTALLMENTS_NEW`; late payments: `latePaymentsRecalculationMethod` = `OVERDUE_INSTALLMENTS_INCREASE`, `LAST_INSTALLMENT_INCREASE`, `NO_RECALCULATION` [MU2] [MU5]. Fineract has a loan status 700 `OVERPAID` and a transaction type 20 `CREDIT_BALANCE_REFUND` [FL2] [FL3].

**Transactions.**

- Mambu typed posts under `/loans/{loanAccountId}`: `/repayment-transactions`, `/disbursement-transactions`, `/fee-transactions`, `/payment-made-transactions`, `/principal-overpayment-transactions`, `/redraw-repayment-transactions`, `/refund-transactions`, `/creditbalance-deposit-transactions`, `/withdrawal-transactions`, `/lock-transactions`, `/unlock-transactions`. History: `GET /loans/{loanAccountId}/transactions` or `POST /loans/transactions:search`. Correction: `POST /loans/transactions/{loanTransactionId}:adjust` (required `notes`). Repayment input: `amount` (required), `valueDate`, `bookingDate`, `externalId`, `notes`, `installmentEncodedKey`, `customPaymentAmounts[]`, `prepaymentRecalculationMethod`, `principalOverpaymentAmount`, `transactionDetails` [MU5].
- Mambu `type` has about 80 values, most posting types paired with an `..._ADJUSTMENT` reversal: `DISBURSEMENT`, `REPAYMENT`, `ADVANCE_REPAYMENT`, `PAYMENT_MADE`, `FEE_APPLIED`, `FEE_CHARGED`, `FEE_CAPITALISED`, `PENALTY_APPLIED`, `INTEREST_APPLIED`, `INTEREST_ACCRUED`, `WRITE_OFF`, `REFUND`, `PRINCIPAL_OVERPAYMENT`, `PAYMENT_HOLIDAYS_INTEREST_CAPITALISED`, and non-money audit types such as `INTEREST_RATE_CHANGED`, `TERMS_CHANGED`, `DUE_DATE_CHANGED`, `ACCOUNT_TERMINATED`, `INTEREST_LOCKED` [MU5].
- Fineract transaction types (52 in source): 1 `DISBURSEMENT`, 2 `REPAYMENT`, 3 `CONTRA`, 4 `WAIVE_INTEREST`, 5 `REPAYMENT_AT_DISBURSEMENT`, 6 `WRITEOFF`, 7 `MARKED_FOR_RESCHEDULING`, 8 `RECOVERY_REPAYMENT`, 9 `WAIVE_CHARGES`, 10 `ACCRUAL`, 16 `REFUND`, 17 `CHARGE_PAYMENT`, 20 `CREDIT_BALANCE_REFUND`, 21 `MERCHANT_ISSUED_REFUND`, 22 `PAYOUT_REFUND`, 23 `GOODWILL_CREDIT`, 24 `CHARGE_REFUND`, 25 `CHARGEBACK`, 26 `CHARGE_ADJUSTMENT`, 27 `CHARGE_OFF`, 28 `DOWN_PAYMENT`, 29 `REAGE`, 30 `REAMORTIZE`, 31 `INTEREST_PAYMENT_WAIVER`, 33 `INTEREST_REFUND`, 35 `CAPITALIZED_INCOME`, 38 `CONTRACT_TERMINATION` [FL3]. Repayment body: `transactionDate`, `transactionAmount`, `paymentTypeId`, `note`, and optional `accountNumber`, `checkNumber`, `routingCode`, `receiptNumber`, `bankNumber`. A posted transaction is corrected through `loans/{loanId}/transactions/{transactionId}` (adjust) [FL1].

**Arrears and days past due.**

- Mambu account fields: `daysInArrears`, `daysLate`, `lastSetToArrearsDate`, `arrearsTolerancePeriod`. `AccountArrearsSettings`: `dateCalculationMethod` = `ACCOUNT_FIRST_WENT_TO_ARREARS`, `LAST_LATE_REPAYMENT`, `ACCOUNT_FIRST_BREACHED_MATERIALITY_THRESHOLD`; `nonWorkingDaysMethod` = `INCLUDED`, `EXCLUDED`; `toleranceCalculationMethod` = `ARREARS_TOLERANCE_PERIOD`, `MONTHLY_ARREARS_TOLERANCE_DAY`; `tolerancePeriod`, `tolerancePercentageOfOutstandingPrincipal`, `toleranceFloorAmount`, `monthlyToleranceDay`. Penalties: `loanPenaltyCalculationMethod` = `NONE`, `OVERDUE_BALANCE`, `OVERDUE_BALANCE_AND_INTEREST`, `OVERDUE_BALANCE_INTEREST_AND_FEE`, `OUTSTANDING_PRINCIPAL`, with a `penaltyRate`. Interest charged on arrears is tracked apart from normal interest: `interestFromArrearsBalance`, `interestFromArrearsDue`, `interestFromArrearsPaid` [MU2].
- Fineract summary: `totalOverdue`, `principalOverdue`, `interestOverdue`, `overdueSinceDate`, with flags `inArrears` and `isNPA` [FL1]. Newer source adds a collection block: `pastDueDays`, `pastDueDate`, `delinquentDays`, `delinquentDate`, `delinquentAmount`, `delinquentPrincipal`, `delinquentInterest`, `delinquentFee`, `delinquentPenalty`, `nextPaymentDueDate`, `nextPaymentAmount`, `lastPaymentDate`, `lastPaymentAmount`, `delinquencyPausePeriods`, `installmentLevelDelinquency` [FL7]. Buckets are configuration: `/v1/delinquency/ranges` and `/v1/delinquency/buckets`, each with GET, POST, PUT and DELETE, plus `buckets/template` [FL5]. Search result only: a daily job re-evaluates each loan's bucket [FL6].
- LoanPro daily snapshot (`StatusArchive`): `daysPastDue`, `delinquentDays`, `delinquentBucket`, `delinquentBucketBalance`, `amountDue`, `amountPastDue30`, `dateLastCurrent`, `dateLastCurrent30`, `firstDelinquencyDate`, `uniqueDelinquencies`, `delinquencyPercent`, `stoplight` (example `stoplight.display.yellow`), `followUpDate`. The docs example shows `daysPastDue` 10 beside `delinquentDays` 28, so the two counters are not the same number. There is one row per loan per day: delinquency history is a time series, not one field [LP1].

**Payoff or settlement figure.** Mambu: `POST /loans/{loanAccountId}:previewPayOffAmounts` with a required `valueDate` returns `principalBalance`, `interestBalance`, `interestFromArrearsBalance`, `feeBalance`, `penaltyBalance`, `earlyRepaymentCharge` and `totalBalance`. `POST ...:payOff` takes `payOffAdjustableAmounts` (`interestPaid`, `feesPaid`, `penaltyPaid`, `interestFromArrearsPaid`, `nonScheduledFeeAmount`), `applyPaymentHolidayInterest`, `externalId`, `notes`, `transactionDetails` [MU2]. Fineract: transaction commands `prepayLoan` and `foreclosure`, and a template endpoint `loans/{loanId}/transactions/template` [FL1] (that the template returns the amounts due for a chosen date is *general knowledge, unverified*). LoanPro snapshot: `payoff`, `payoffFees`, `perdiem` (one day's interest), `principalBalance`, `nextPaymentDate`, `nextPaymentAmount` [LP1].

**Restructures and payment arrangements.**

- Fineract reschedule request: `POST rescheduleloans` with `loanId`, `rescheduleFromDate`, `graceOnPrincipal`, `graceOnInterest`, `extraTerms`, `recalculateInterest`, `newInterestRate`, `adjustedDueDate`, `rescheduleReasonId`, `rescheduleReasonComment`, `submittedOnDate`. Then `rescheduleloans/{requestId}?command=previewLoanReschedule`, `approve` (`approvedOnDate`) or `reject` (`rejectedOnDate`). The request has its own status (id 100 with flags `pendingApproval`, `approved`, `rejected`), and the result lists `loanTermVariationsData` (`termType`, `termVariationApplicableFrom`, `dateValue` or `decimalValue`) [FL1]. Source also has transaction types `REAGE` (29) and `REAMORTIZE` (30) [FL3].
- Mambu: `:reschedule` takes the new `loanAccount` terms, optional `writeOffAmounts` (`principal`, `interest`, `interestFromArrears`, `fee`, `penalty`) and `keepSameAccountId`. `:refinance` adds a required `topUpAmount`. Both have undo actions [MU2]. Payment holidays are marked on the installment (`isPaymentHoliday`), with the interest handled by transaction type `PAYMENT_HOLIDAYS_INTEREST_CAPITALISED` and by `applyPaymentHolidayInterest` at pay-off [MU3] [MU5] [MU2]. A lock suspends chosen operations: `lockedOperations` = `APPLY_INTEREST`, `APPLY_FEES`, `APPLY_PENALTIES` [MU5].
- Date and term changes as actions: Mambu `:changeDueDatesSettings`, `:changeLoanTerm`, `:changePeriodicPayment`, `:changeRepaymentValue` [MU2]; Fineract `/loans/{loanId}/schedule?command=addVariations` and `deleteVariations` [FL1].

**Write-off and charge-off.** Mambu `:writeOff` (body `notes`) moves the account to `CLOSED_WRITTEN_OFF` and posts a `WRITE_OFF` transaction; `:undoWriteOff` reverses it [MU2] [MU5]. Fineract `transactions?command=writeoff` (`transactionDate`, `note`) gives status 601, `undowriteoff` reverses it, and later receipts post with `recoverypayment` (type 8 `RECOVERY_REPAYMENT`); source also has a separate `CHARGE_OFF` type (27) [FL1] [FL3]. LoanPro logs a charge-off as a credit on the loan (`chargeOffFlag` 1, `amount`, `date`, `resetPastDue`, `paymentType`): it can be partial, the docs say it is not forgiveness of the debt, and `netChargeOff` appears in the daily snapshot [LP1] [LP2]. Balances keep their own written-off and waived totals: Fineract `principalWrittenOff`, `interestWrittenOff`, `totalWrittenOff`, `totalWaived` [FL1].

**Fees and balances.** Fineract loan charges: time types Disbursement (1), Specified due date (2), Instalment Fee (8), overdue fees (9); calculation Flat (1), % Amount (2), % Loan Amount + Interest (3), % Interest (4); per charge `amountPaid`, `amountWaived`, `amountWrittenOff`, `amountOutstanding`, `paid`, `waived` [FL1]. Mambu `balances`: `principalDue`, `principalPaid`, `principalBalance`, `interestDue`, `interestPaid`, `interestBalance`, `feesDue`, `feesPaid`, `feesBalance`, `penaltyDue`, `penaltyPaid`, `penaltyBalance`, `redrawBalance`, `holdBalance`, `creditBalance`, `unappliedFundsBalance` [MU2]: for every component the "due" amount (billed and not yet paid) is kept apart from the "balance" (everything still owed).

**Paging, idempotency and errors.**

| Source | Paging | Errors and retries |
|---|---|---|
| Mambu | `offset`, `limit`; `paginationDetails=ON` (default `OFF`) adds headers `Items-Limit`, `Items-Offset`, `Items-Total`; `detailsLevel` = `BASIC` or `FULL`; search by `POST /loans:search` with operators such as `EQUALS`, `BETWEEN`, `IN`, `LAST_DAYS`, `EMPTY` and sort `ASC` or `DESC` | `errors[]` of `errorCode` (integer), `errorReason` (for example `INVALID_PARAMETERS`, `OBJECT_NOT_FOUND`), `errorSource`. `Idempotency-Key` header (a UUID) on POSTs. PATCH bodies use `op` = `ADD`, `REPLACE`, `REMOVE`, `MOVE` with a `path` [MU2] |
| Fineract | `offset` (default 0), `limit` (default 200; a non-positive value returns everything), `orderBy`, `sortOrder`; filters `officeId`, `accountNo`, `externalId` | `developerMessage`, `httpStatusCode`, `defaultUserMessage`, `userMessageGlobalisationCode`, `errors[]` (`parameterName`, `value`, `args`). Dated requests carry `locale` and `dateFormat` [FL1] |
| LoanPro | results in `d.results[]`, paging in `d.summary` (`start`, `pageSize` 50, `total`); dates as `"/Date(1684713600)/"`; money as strings | 401 with an empty body; 409 with `{message, type: "Exception", code: 0}`, also returned for missing required fields [LP1] [LP2] [LP4] |

**Confidence: high** for Mambu and Fineract (OpenAPI files, docs and source read directly; the Fineract source was read on the develop branch, so released versions may lack the newest values). **Medium** for LoanPro (four pages). **Low** for Peach, FIS and Fiserv: nothing verified.

---

### 3. Collections and recoveries

**What it does.** The collections system takes past-due accounts from servicing, sorts them into queues by days past due, balance and risk, and drives contact (letters, calls, texts, emails), promises to pay, payment arrangements, hardship and forbearance treatment, placement with outside agencies, and recovery after charge-off. Conduct rules limit when and how often a customer may be contacted, so the contact history is itself regulated data.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| FICO Debt Manager | FICO | Large banks and card issuers | Not found; not verified | No public API documentation was found: analyst and review listings only. | [CV1] |
| Debt Manager | C&R Software | Banks, utilities, collection agencies | Not found; not verified | Same: listings only. | [CV1] |
| PowerCurve Collections | Experian | Banks and lenders | Named in Experian's public catalogue. Reference needs an account; not verified | The catalogue lists "Collections", "Collections, Tracing & Investigation Data Services" and "Health PowerCurve Collections Essentials". No fields read. | [EX1] |
| LoanPro (collections fields inside servicing) | LoanPro | US lenders | Yes, open reference | The daily loan snapshot carries the delinquency bucket, days past due, a follow-up date and a "Collection Account" status. | [LP1] |
| Regulation F (12 CFR 1006) | CFPB (US) | US debt collectors | Public rule text | Call frequency presumption, inconvenient times, stop requests, opt-out for electronic messages. | [RF1] [RF2] |
| CONC 7 (arrears, default and recovery) | FCA (UK) | UK consumer credit firms | Public rule, but the handbook pages returned no text | Forbearance and breathing-space rules, known here from search summaries only. | [CO1] |

#### Shapes worth modelling

**What the collections queue reads from servicing.** LoanPro: `daysPastDue`, `delinquentDays`, `delinquentBucket`, `delinquentBucketBalance`, `amountDue`, `amountPastDue30`, `firstDelinquencyDate`, `dateLastCurrent`, `uniqueDelinquencies`, `followUpDate`, and `loanStatusText` "Collection Account" [LP1]. Fineract: `delinquentDays`, `delinquentAmount`, `delinquencyPausePeriods`, `installmentLevelDelinquency`, with configurable ranges and buckets [FL5] [FL7]. Mambu: `ACTIVE_IN_ARREARS`, `daysInArrears`, `daysLate`, installment `state` = `LATE` [MU2] [MU3]. At the bureau, status `93` marks an account assigned to internal or external collections [M21].

**Contact rules (US, Regulation F).**

| Rule | Value | Source |
|---|---|---|
| Call frequency, presumed compliant | not more than seven calls about a particular debt within seven consecutive days | [RF1] |
| After a conversation | no call within seven consecutive days after a telephone conversation about that debt (the day of the conversation is day one) | [RF1] |
| Counting unit | per particular debt (student loans under one account number count as one debt) | [RF1] |
| Not counted | calls made with the person's prior consent given directly within the past seven days, calls that do not connect, calls to certain listed persons | [RF1] |
| Channels | ringless voicemail counts as a call; texts and emails are not counted by this limit | [RF1] |
| Inconvenient times | before 8:00 a.m. and after 9:00 p.m., local time where the consumer is, is presumed inconvenient | [RF2] |
| Stop request | stop communicating after written notice that the consumer refuses to pay or wants contact to cease, with listed exceptions | [RF2] |
| Electronic messages | each must offer a simple way to opt out (example wording "Reply STOP"); an email or text is timed by when it is sent | [RF2] |

A simulator can enforce these with one table of contact attempts (debt id, channel, time in the customer's time zone, connected or not, conversation or not, consent reference) and a check before each new attempt.

**Forbearance (UK, CONC 7.3): search summaries only** [CO1]. CONC 7.3.4R: treat customers in default or arrears difficulties with forbearance and due consideration. CONC 7.3.11R: suspend active pursuit of recovery for a reasonable period while a debt counsellor or the customer works out a repayment plan. CONC 7.3.12G: a reasonable period is generally 30 days, with a further 30 days in some cases. The list of forbearance examples in CONC 7.3.5G was not read: suspending, reducing or waiving interest and charges, deferring payment and accepting token payments are *general knowledge, unverified*.

**Case contents (general knowledge, unverified).** A collections case usually has a queue or strategy segment, contact attempts with outcomes, promises to pay (amount, date, kept or broken), a payment arrangement (a schedule of reduced payments), hardship flags, and agency placement with recall. No vendor document was read that names these fields.

**Confidence: high** for the Regulation F numbers (rule text read). **Low** for CONC 7 (search summaries only) and for every collections product (no public documentation found).

---

### 4. Credit bureau data

**What it does.** Credit bureaus hold each lender's monthly report on every account (balance, status, payment history) and sell back credit reports, scores and attributes for lending decisions, account reviews and collections. A bank is both a data furnisher (it sends a monthly file) and a user (it pulls reports). Newer services add bank transaction data, shared with the customer's consent, for affordability checks.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Experian API Developer Portal | Experian | Lenders in the US, UK and other regions | Catalogue open (116 products). Each reference needs an account | OAuth 2.0: `POST /oauth2/v1/token` with a JSON body of `username`, `password`, `client_id`, `client_secret`; the sample response shows `expires_in` "1800". Sandbox hosts by region, for example `sandbox-us-api.experian.com` and `sandbox-uk-api.experian.com`. Example path `/businessinformation/businesses/v1/search`. | [EX1] [EX2] |
| Equifax Developer Portal | Equifax | Lenders | Catalogue open. References need an account | Products include "OneView (Consumer Credit Report)", "Prequalification of One", "Scores and Attributes V1", "Portfolio Management". Search result only: a consumer credit JSON API under `api.equifax.com/business/consumer-credit/v1`, with a separate sandbox host. | [EQ1] [EQ2] |
| TransUnion (TruVision credit report, TUXML) | TransUnion | Lenders | Gated; not verified | Search summaries: access needs a business agreement; XML sample pages list service codes. | [TU1] |
| Metro 2 Format | Consumer Data Industry Association (US) | Every US data furnisher | The specification itself was not read. Two vendors restate its fields and codes openly | Fixed-width monthly file with a base segment per account (account status at positions 124 to 125, payment rating at 126, payment history profile at 127 to 150). | [M21] [M22] [M23] |
| Open banking affordability services | Experian, FICO and others | UK lenders | Marketing pages only; not verified | Income, expenditure and disposable income worked out from categorised current account transactions, up to 12 months of history. | [AF1] |

#### Shapes worth modelling

**Account status (Metro 2 base segment field 17A)** [M21]:

| Code | Meaning |
|---|---|
| `11` | active, under 30 days delinquent |
| `71`, `78`, `80`, `82`, `83` | 30 to under 60, 60 to under 90, 90 to under 120, 120 to under 150, 150 to under 180 days delinquent |
| `84` | over 180 days delinquent |
| `93` | assigned to internal or external collections (overrides the day-count codes) |
| `97` | unpaid balance reported as a loss (charge-off) |
| `95`, `96` | voluntary surrender; repossession (a balance may still be due) |
| `89` | deed in lieu of foreclosure |
| `13` | paid or closed, zero balance |
| `61`, `62`, `63`, `64` | paid in full, and was: a voluntary surrender, a collection account, a repossession, a charge-off |
| `DA`, `DF` | delete the entire account; delete the account because of confirmed fraud |

**Payment rating (field 17B)** [M23]: `0` current (0 to 29 days past the due date), `1` 30 to 59, `2` 60 to 89, `3` 90 to 119, `4` 120 to 149, `5` 150 to 179, `6` 180 or more, `G` collection, `L` charge-off. In the Oracle implementation read, the rating is derived only when the account status is `05`, `13`, `65`, `88`, `89`, `94` or `95`.

**Base segment fields and positions** [M22]: account status 124 to 125, payment rating 126, payment history profile 127 to 150 (24 positions), special comment 151 to 152, compliance condition code 153 to 154, current balance 155 to 163, amount past due 164 to 172, original charge-off amount 173 to 181, date of first delinquency 190 to 197, date closed 198 to 205, date of last payment 206 to 213, ECOA code 325. Compliance condition codes `XA`, `XB`, `XC`, `XD`, `XE`, `XF`, `XG`, `XH`, `XJ`, `XR` mark disputes and accounts closed at the consumer's request. Portfolio type: `C` line of credit, `I` installment, `M` mortgage, `O` open, `R` revolving.

**What the loan system must keep to build the file.** Date of first delinquency, amount past due, current balance, original charge-off amount, date of last payment, date closed, a 24-position payment history and the ECOA code [M22]. LoanPro's daily snapshot carries matching fields: `firstDelinquencyDate`, `creditStatus`, `calcedECOA` [LP1].

**Pulling a report.** Experian's documented flow: register on the portal, add an app under "My Apps" to get a Client ID and Client Secret, call `POST /oauth2/v1/token`, then call the product path on the regional host [EX2]. Product names worth knowing: Experian "Consumer Credit Profile", "Consumer Credit Report", "Connect API", "Business Profile", "Commercial Credit", "Delphi Select", "Bank Account Verification - Consumer"; Equifax "OneView (Consumer Credit Report)", "Prequalification of One", "Account Verification", "Scores and Attributes V1", "Portfolio Management" [EX1] [EQ1]. No report response schema was read for any bureau: tradeline, inquiry, public record and score field names are not verified.

**Confidence: high** for the Metro 2 status and rating codes as restated by Oracle. **Medium** for field positions (one processor's restatement; the CDIA specification was not read) and for the Experian access flow. **Low** for report contents at all three bureaus and for affordability services.

---

### 5. Expected credit loss staging (IFRS 9)

**What it does.** For accounting, each loan sits in one of three stages that set how much loss allowance is held and how interest income is recognised. For capital, each obligor is either in default or not. Both tests read days past due, forbearance and write-off facts from servicing, and both feed provisioning, regulatory reports and the general ledger. No vendor's impairment engine was read for this slice, so this section covers the public rules and the fields they need.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| IFRS 9 Financial Instruments (impairment) | IASB | Banks that report under IFRS | A standard, not an API. A public summary and one staff paper were read; the standard's full text was not | Three stages, with a 12-month or a lifetime expected credit loss. A rebuttable presumption at more than 30 days past due. | [BA3] [IF1] |
| Basel Framework, CRE36 (definition of default) | Basel Committee | Banks under Basel capital rules | Public text | Default at more than 90 days past due on a material obligation, or when the obligor is unlikely to pay. | [BA1] |
| Guidelines on the definition of default (EBA-GL-2016-07) and standards on the materiality threshold (EBA-RTS-2016-06) | European Banking Authority | EU banks | Public | Days-past-due counting, materiality thresholds, unlikeliness to pay, return to non-defaulted status. | [EB1] [EB2] [EB3] |
| Prudential treatment of problem assets: definitions of non-performing exposures and forbearance | Basel Committee | Supervisors and banks | Public. Only the landing page was read | Title and date (04 April 2017) only. | [BA2] |
| Impairment calculation engines | Several vendors | Finance and risk teams | Nothing read; not verified | No vendor product was examined. Anything said about one would be *general knowledge, unverified*. | none |

#### Shapes worth modelling

**Stages** [BA3]:

| Stage | Test | Allowance | Interest revenue |
|---|---|---|---|
| 1 | no significant increase in credit risk since the loan was first recognised | 12-month expected credit loss | on the gross carrying amount |
| 2 | significant increase in credit risk | lifetime expected credit loss | on the gross carrying amount |
| 3 | credit-impaired | lifetime expected credit loss | on amortised cost (gross amount less the allowance) |

**Days-past-due triggers.**

- Stage 2 backstop: IFRS 9 paragraph 5.5.11 sets a rebuttable presumption that credit risk has increased significantly when contractual payments are more than 30 days past due [IF1].
- Stage 3: a matching presumption that default happens no later than 90 days past due (often cited as paragraph B5.5.37) was not found in the pages read: *general knowledge, unverified*.
- Regulatory default (CRE36.68): the obligor is more than 90 days past due on any material credit obligation, or the bank considers the obligor unlikely to pay in full without actions such as realising security. Overdrafts count as past due once the customer has breached an advised limit. A footnote lets a supervisor use up to 180 days for retail and public sector exposures [BA1].
- Signs of unlikeliness to pay (CRE36.69): the loan is put on non-accrued status; a charge-off or account-specific provision is made; the loan is sold at a material credit-related loss; a distressed restructuring is agreed (material forgiveness or postponement of principal, interest or fees); the bank files for the obligor's bankruptcy; the obligor seeks or is placed in bankruptcy [BA1].
- EU counting rules: the Guidelines cover the days-past-due test, unlikeliness to pay, the return to non-defaulted status and retail treatment. The EBA recommended a relative materiality threshold of 1%. A May 2026 final report amends the Guidelines and confirms a 1% net present value threshold for debt restructuring [EB1] [EB2]. Search result only: an absolute threshold of EUR 100 for retail and EUR 500 for other exposures, a relative threshold of 1% (authorities may set up to 2.5%), and default after 90 consecutive days above both [EB3]. Probation periods before leaving default (three months, and one year after a distressed restructuring) are *general knowledge, unverified*.

**Fields to hold per loan (a design suggestion built from the rules above; the names are not from any source).** Days past due, past-due amount and whether it is material, stage (1, 2 or 3) with the reason and date it was set, default flag and default date, forborne flag and date, non-accrual flag, probation end date, 12-month and lifetime expected loss, and the basis for interest (gross or net). Two cores already expose matching inputs: Mambu's arrears setting `dateCalculationMethod` = `ACCOUNT_FIRST_BREACHED_MATERIALITY_THRESHOLD` with `tolerancePercentageOfOutstandingPrincipal` and `toleranceFloorAmount` [MU2], and Fineract's `isNPA` flag [FL1].

**Confidence: high** for the Basel default definition and the 30-day presumption (primary texts read). **Medium** for the stage table (a BIS summary, not the standard itself) and the EBA pages. **Low** for the EBA threshold amounts, the 90-day IFRS presumption and probation periods (not read), and for vendor engines (nothing read).

---

### 6. Customer onboarding and KYC

**What it does.** Onboarding identifies the customer (a person or a business), checks identity documents and data against independent sources, finds the beneficial owners and controllers of a business, screens everyone against sanctions and PEP lists, sets a risk rating, and decides: approve, send to manual review, or decline. The same checks run again at periodic review and when a trigger event happens.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Identity verification API v3.6 (formerly Onfido) | Entrust | Banks and fintechs | Yes, open reference | REST/JSON at `https://api.eu.onfido.com/v3.6/` (also `api.us` and `api.ca`). `Authorization: Token token=<API_TOKEN>`, or an OAuth bearer token valid 60 minutes. Token prefixes `api_live.` and `api_sandbox.`. Resources: applicants, documents, workflow runs, checks, reports, watchlist monitors, webhooks. | [ON1] |
| Sumsub | Sumsub | Fintechs, crypto firms, banks | Yes, open reference | REST/JSON at `https://api.sumsub.com`. Signed requests with headers `X-App-Token`, `X-App-Access-Sig`, `X-App-Access-Ts`. `POST /resources/applicants?levelName=<level>` and `GET /resources/applicants/{applicantId}/status`. | [SS1] [SS2] |
| Persona | Persona | Fintechs and marketplaces | Yes, open docs | Inquiry, verification and report objects with documented lifecycles and matching webhook events. The reference is versioned by date (2026-09-29 on the page read). Endpoint paths were not on the pages read. | [PE1] [PE3] |
| Trulioo (identity data verification) | Trulioo | Banks and payment firms | Yes, open reference | One verify call returns a `Record` with match results per data source and per field. The endpoint path was not on the page read. | [TR1] |
| Jumio | Jumio | Banks and fintechs | Yes, open docs | Each capability (Usability, Extraction, Image Checks, Data Checks, Liveness, Similarity, Authentication, AML Screening and others) returns a `decision` with a `type` and a `details.label`. | [JU1] |
| Alloy (identity decisioning) | Alloy | US banks and fintechs | Yes, open OpenAPI file | REST/JSON, sandbox `https://sandbox.alloy.co/v1`, OAuth2 or Basic (`token:secret`). `POST /evaluations`, `POST /entities/persons`, `POST /entities/businesses`, `GET /cases`, `POST /events/`, `POST /documents`, plus journeys that hold applications. | [AL1] [AL2] [AL3] |
| Companies House Public Data API | Companies House (UK) | Anyone checking a UK company | Yes, open reference | REST/JSON. `GET /company/{companyNumber}`, `/company/{company_number}/officers`, `/persons-with-significant-control`, `/filing-history`, `/charges`, `/insolvency`, `/search/companies`, `/search/officers`, `/search/disqualified-officers`. | [CH1] [CH6] |
| GLEIF API (Legal Entity Identifier) | GLEIF | Anyone identifying a legal entity | Yes, open (the call made needed no key) | JSON:API style. `GET https://api.gleif.org/api/v1/lei-records` returns `data[]` of `type: "lei-records"` with `attributes` and `relationships`. | [GL1] [GL2] |
| Customer due diligence rules | FinCEN (31 CFR 1010.230), EU (Directive 2015/849), FATF | Banks | Public rule texts. The FATF page refused the fetch | Beneficial ownership thresholds and the required steps. | [BO1] [AM1] [FT1] |

#### Shapes worth modelling

**Core objects.** Every vendor read uses the same chain: a subject, a run of checks on it, and a result. Entrust: applicant (`id`, `first_name`, `last_name`, `dob`, `email`, `address`, `id_numbers`, `phone_number`, `location`, `sandbox`, `delete_at`), document (`type`, `side`, `issuing_country`, `file_name`, `file_type`, `file_size`, `applicant_id`, `download_href`; `type` examples `passport`, `driving_licence`, `national_identity_card`, `voter_id`, `work_permit`, `unknown`), workflow run (`/v3.6/workflow_runs/`, with tasks), check, report [ON1]. Sumsub: applicant (`id`, `externalUserId`, `inspectionId`, `clientId`, `type` = `individual` or `company`, `fixedInfo` with `firstName`, `lastName`, `dob`, `country`, `placeOfBirth`, `addresses`), a verification level picked by `levelName`, and `requiredIdDocs.docSets[]` (`idDocSetType` such as `IDENTITY`, `SELFIE`, `PROOF_OF_RESIDENCE`; `types` such as `PASSPORT`, `ID_CARD`, `RESIDENCE_PERMIT`) [SS2]. Alloy: entity (`entity_token`; person or business, chosen by header `alloy-entity-type`), evaluation (`evaluation_token`), journey application (`application_token`), case, document [AL1] [AL2].

**Status and outcome lists.**

| Source | Field | Values |
|---|---|---|
| Entrust | workflow run `status` | `awaiting_input`, `awaiting_client_input`, `processing`, `abandoned`, `error`, `approved`, `review`, `declined` [ON1] |
| Entrust | report `result`; document report `sub_result` | `clear`, `consider`; `clear`, `rejected`, `suspected`, `caution` (search result only) [ON2]. Check status values were not on the page read |
| Sumsub | `reviewStatus` | `init`, `pending`, `prechecked`, `queued`, `completed`, `onHold`, `awaitingService`, `awaitingUser` (company applicants only) [SS1] |
| Sumsub | `reviewResult.reviewAnswer`; `reviewRejectType` | `GREEN`, `RED` (meaningful only once `completed`); `FINAL` (cannot resubmit), `RETRY` (resubmission requested). Example `rejectLabels`: `FORGERY`, `GRAPHIC_EDITOR`, `UNSATISFACTORY_PHOTOS` [SS1] |
| Persona | inquiry status | `created`, `pending`, `completed`, `failed`, `expired`, then optional `needs_review`, `approved`, `declined` [PE1] [PE3] |
| Persona | verification status | `initiated`, `submitted`, `passed`, `failed`, `requires_retry` (search result only) [PE2] |
| Trulioo | `RecordStatus`; field `Status` | `match`, `nomatch`; `match`, `nomatch`, `missing`, `censored` [TR1] |
| Jumio | `decision.type` | `PASSED` (label `OK` in the example), `REJECTED`, `NOT_EXECUTED`; a capability is skipped when one it depends on was `REJECTED` or `NOT_EXECUTED` [JU1]. Search result only: a `WARNING` type and default risk score bands 0 to 30, 31 to 70, 71 to 100 [JU2] |
| Alloy | outcome | "Approved", "Denied", "Manual Review" [AL2] [AL3] |

**Lifecycle (Persona inquiry, as documented)** [PE1] [PE3]: `created` (event `inquiry.created`); `pending` once the person submits a verification (`inquiry.started`); `completed` when all required verifications pass (`inquiry.completed`); `failed` when the allowed attempts run out (`inquiry.failed`); `expired` if not finished in time, 24 hours after creation by default (`inquiry.expired`). Then an optional decision step: `needs_review` (`inquiry.marked-for-review`), `approved` (`inquiry.approved`), `declined` (`inquiry.declined`). The point to copy: "the checks passed" and "the business accepted the customer" are two separate steps. Sumsub does the same with `reviewStatus` against `reviewAnswer` [SS1], and Entrust with the run status `review` [ON1].

**Data verification detail (Trulioo)** [TR1]: top level `TransactionID`, `UploadedDt`, `CompletedDt`, `CountryCode`, `ProductName`, `Record`, `Errors`. `Record` holds `TransactionRecordID`, `RecordStatus`, `DatasourceResults[]` (each `DatasourceName`, `DatasourceFields[]` of `FieldName` and `Status`, `AppendedFields`, `Errors`, `FieldGroups`) and a `Rule` (`RuleName`, `Note`) naming the match rule that gave the overall result. Error example: `{"Code": "1001", "Message": "Missing required field: FirstSurName"}`.

**Event-driven decisioning (Alloy)** [AL1] [AL2] [AL3]: `POST /events/` takes event types `person_created`, `person_updated`, `business_created`, `bank_account_created`, `external_account_created`, `transaction`, `login`, `credentials_updated`. A journey runs steps, some of them asynchronous (manual review, step-up verification), to a terminal status `completed` with an outcome, and sends a webhook on every status change. Webhook payload: `request_token`, `timestamp`, `type`, `description`, `data`, with `type` strings such as `create:evaluations:run_create`, `update:evaluations:async_update`, `create:reviews:is_entity`, `create:notes`.

**Webhooks and ongoing monitoring (Entrust)** [ON1]: events `check.started`, `check.completed`, `check.withdrawn`, `check.reopened`, `report.completed`, `report.awaiting_approval`, `report.withdrawn`, `report.resumed`, `report.cancelled`, `workflow_run.completed`, `workflow_task.started`, `workflow_task.completed`, `watchlist_monitor.matches_updated`, `audit_log.created`. A watchlist monitor (`/v3.6/watchlist_monitors/`) re-screens an applicant over time: create, list by `applicant_id`, delete, list matches, update a match's status, force a new report. Report names include `watchlist_standard`, `watchlist_aml`, `identity_enhanced`.

**Company registry lookup (Companies House).**

- Company profile: `company_number`, `company_name`, `company_status` (`active`, `dissolved`, `liquidation`, `receivership`, `administration`, `voluntary-arrangement`, `converted-closed`, `insolvency-proceedings`, `registered`, `removed`, `closed`, `open`), `company_status_detail` (for example `active-proposal-to-strike-off`), `type` (`ltd`, `plc`, `llp`, `private-unlimited`, `limited-partnership`, `registered-overseas-entity` and more), `jurisdiction`, `date_of_creation`, `date_of_cessation`, `registered_office_address`, `sic_codes`, `accounts.next_accounts.due_on` and `overdue`, `confirmation_statement.next_due` and `overdue`, `registered_office_is_in_dispute`, `undeliverable_registered_office_address`, `etag`, `links` [CH2].
- Officers: `name`, `officer_role` (`director`, `secretary`, `llp-member`, `llp-designated-member`, `corporate-director`, `corporate-secretary`, `nominee-director`, `managing-officer` and more), `appointed_on`, `resigned_on`, `date_of_birth` (month and year only), `nationality`, `occupation`, `country_of_residence`, `address`, and `identification` for corporate officers. The list also gives `active_count` and `resigned_count` [CH3].
- Persons with significant control (PSC): `kind` = `individual-person-with-significant-control` (other paths cover corporate entities, legal persons and "super secure" records), `name`, `name_elements`, `natures_of_control[]`, `notified_on`, `ceased_on`, `date_of_birth` (month and year), `nationality`, `country_of_residence`, `address` [CH1] [CH4].
- `natures_of_control` values come in bands: `ownership-of-shares-25-to-50-percent`, `ownership-of-shares-50-to-75-percent`, `ownership-of-shares-75-to-100-percent`, the same three for `voting-rights-`, plus `right-to-appoint-and-remove-directors` and `significant-influence-or-control`, each with `-as-trust` and `-as-firm` variants. Where no PSC is listed, a statement says why: `no-individual-or-entity-with-signficant-control` (spelled this way in the source), `psc-exists-but-not-identified`, `psc-details-not-confirmed`, `steps-to-find-psc-not-yet-completed`, `psc-contacted-but-no-response`, `restrictions-notice-issued-to-psc` [CH5].

**Legal Entity Identifier (GLEIF)** [GL1] [GL2]: a record has `attributes.lei`, `attributes.entity` (`legalName.name`, `otherNames`, `legalAddress`, `headquartersAddress`, `registeredAt`, `registeredAs`, `jurisdiction`, `category`, `legalForm.id`, `status` such as `ACTIVE`, `creationDate`), `attributes.registration` (`initialRegistrationDate`, `lastUpdateDate`, `nextRenewalDate`, `status` such as `ISSUED`, `managingLou`, `corroborationLevel`), `attributes.bic`, and `relationships` to `direct-parent` and `ultimate-parent` (either may carry a `reporting-exception` instead). About 3.5 million records at the time of the call. The API also offers full-text and fuzzy search and BIC and ISIN mappings.

**Beneficial ownership thresholds.**

| Rule | Threshold | Other points | Source |
|---|---|---|---|
| US, 31 CFR 1010.230 | each individual who owns, directly or indirectly, 25 percent or more of the equity interests | plus one individual with significant responsibility to control, manage or direct (the control prong). Identify at account opening, verify with risk-based procedures. Listed exclusions. Pooled investment vehicles and nonprofits need the control prong only. Keep identifying records five years after the account closes | [BO1] |
| EU, Directive 2015/849, Article 3(6) | a shareholding of 25 % plus one share, or an ownership interest of more than 25 %, is an indication of ownership, direct or through controlled entities. Member States may set a lower figure | if no one is found, the senior managing official. For trusts: settlor, trustees, protector, beneficiaries and anyone else with control | [AM1] |
| UK PSC register | bands that start at 25 percent, for shares and for voting rights | coded in `natures_of_control` | [CH5] |
| FATF guidance on beneficial ownership | not read (fetch refused) | | [FT1] |

The two texts differ at the edge: "25 percent or more" in the US rule against "more than 25 %" in the EU one, so a holder of exactly 25 percent is caught by the first and not by the second [BO1] [AM1]. The EU directive lists the due diligence steps in Article 13(1): identify and verify the customer; identify the beneficial owner and understand the ownership structure; establish the purpose and intended nature of the relationship; monitor on an ongoing basis [AM1].

**Risk rating and periodic review.** No vendor's customer risk rating model was read, and no regulator's text setting a review cycle was read. Search result only: regulators generally fix no cycle and expect a risk-based one; practice often cited is a review every year for high-risk customers, every 2 to 3 years for medium and every 3 to 5 years for low, plus a review on trigger events (the customer becomes a PEP, the countries dealt with change, doubts arise about earlier information) [PR1] [PR2]. Oracle publishes a "Periodic Rereview" page for its KYC product that was not opened [PR3]. A low, medium, high rating scale built from customer type, country, product and channel is *general knowledge, unverified*.

**Paging, limits and errors.**

| Source | Paging and limits | Errors |
|---|---|---|
| Entrust | `page`, `per_page` (default 20, maximum 500), a `Link` header (`first`, `prev`, `next`, `last`) and `X-Total-Count`. 400 requests a minute live, 120 in sandbox | `{"error": {"type", "message", "fields"}}` with types `validation_error`, `rate_limit`, `authorization_error`, `geoblocked_request`; HTTP 429 when over the limit [ON1] |
| Sumsub | sandbox limit of 500 applicant profiles per 24 hours | not on the pages read [SS2] |
| Companies House | `items_per_page`, `start_index`, `total_results`. 600 requests in a five-minute window | HTTP 429 `Too Many Requests` [CH3] [CH6] |
| GLEIF | `page[size]`, with `meta.pagination` (`currentPage`, `perPage`, `from`, `to`, `total`, `lastPage`) and `links` (`first`, `next`, `last`) | not on the page read [GL1] |
| Trulioo | not on the page read | `Errors[]` of `Code` and `Message`, at record level and per data source [TR1] |

**Confidence: high** for Entrust, Sumsub statuses, Companies House, GLEIF and the two legal texts (read directly). **Medium** for Persona, Trulioo, Jumio and Alloy (one to three pages each; Alloy's OpenAPI file was read for its first quarter only). **Low** for risk rating and periodic review (search summaries only) and for FATF (not read).

---

### 7. Sanctions and politically exposed person screening

**What it does.** Screening compares customers, related parties and payment parties with sanctions lists, lists of politically exposed persons (PEPs) and their relatives and close associates, and adverse media. It runs at onboarding, again whenever a list or the customer's data changes (ongoing monitoring), and on payments in real time. A fuzzy name match produces hits; an analyst marks each hit as a true or a false match; a true sanctions match leads to blocking and a report to the authority.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| ComplyAdvantage (searches API) | ComplyAdvantage | Banks and fintechs | Yes, open reference | REST/JSON at `https://api.complyadvantage.com/` (US and Asia-Pacific hosts as well), `Authorization: Token YOUR_API_KEY`. `POST /searches` creates a screening record; `PATCH /searches/{id}` and `PATCH /searches/{id}/entities` record the decision; monitors and webhooks cover ongoing screening. | [CA1] |
| OpenSanctions API (served by the open-source "yente" server) | OpenSanctions | Fintechs, researchers, banks | Yes, open OpenAPI file. An API key is required | `POST /match/{dataset}` (query by example), `GET /search/{dataset}`, `GET /entities/{entity_id}`, `GET /catalog`. | [OS1] [OS2] [OS3] |
| Specially Designated Nationals (SDN) list, Sanctions List Service | US Treasury, OFAC | Any firm dealing in US dollars | Yes: public files and a field specification | Delimited files `SDN.CSV`, `ADD.CSV`, `ALT.CSV`, `SDN_COMMENTS.CSV`; fixed-width `.FF` files; XML in three schemas (`SDN.XML`, `SDN_ADVANCED.XML`, `SDN_ENHANCED.XML`). | [OF1] [OF2] |
| UN Security Council Consolidated List | United Nations | Every bank | Public XML file. The UN pages could not be read; described from a third party | One XML file, updated daily. | [UN1] |
| EU Financial Sanctions Files | European Commission | EU banks | Public files; described from a third party | An XML full list, updated daily. | [EU1] |
| World-Check One API | LSEG | Large banks | Overview open. The reference needs a licence; not verified | REST/JSON with a Swagger 2.0 schema; needs a product licence and API keys. Synchronous and asynchronous screening, case results, client watchlists, ongoing screening, webhooks. | [WC1] [WC2] |
| Risk & Compliance APIs | Dow Jones | Large banks | Gated; not verified | A third-party catalogue describes a case-based screening and monitoring API and a risk profiles API behind an enterprise subscription. | [DJ1] |

#### Shapes worth modelling

**Screening request (ComplyAdvantage)** [CA1]: `search_term` (required, up to 255 characters), `client_ref` (the bank's own customer id), `fuzziness` (0.0 to 1.0), `exact_match`, `search_profile` (cannot be combined with `filters.types`), `filters` (`types`, `birth_year`, `remove_deceased`, `country_codes`, `entity_type`), `tags`, `share_url`, `limit` (default and maximum 100), `offset`. `entity_type` = `person`, `company`, `organisation`, `vessel`, `aircraft`. Filter `types`: `sanction`, `warning`, `fitness-probity`, `pep`, `pep-class-1` to `pep-class-4`, and `adverse-media` with sub-types such as `adverse-media-financial-crime`, `adverse-media-fraud`, `adverse-media-terrorism`.

**Screening result** [CA1]: `content.data` holds `id`, `ref`, `searcher_id`, `assignee_id`, `search_term`, `submitted_term`, `client_ref`, `filters`, `match_status`, `risk_level`, `total_hits`, `total_matches`, `created_at`, `updated_at`, `tags` and `hits[]`. Each hit: `doc` (`id`, `name`, `entity_type`, `aka`, `fields`, `sources`, `types`, `source_notes`, `media`, `last_updated_utc`), `match_types`, `match_types_details`, `score`, `match_status`, `is_whitelisted`, `risk_level`.

| Field | Values |
|---|---|
| `match_status` | `no_match`, `false_positive`, `potential_match`, `true_positive`, `unknown`, `true_positive_approve`, `true_positive_reject` |
| `risk_level` | `low`, `medium`, `high`, `unknown` |
| `match_types` | `name_exact`, `aka_exact`, `name_fuzzy`, `aka_fuzzy`, `phonetic_name`, `phonetic_aka`, `equivalent_name`, `equivalent_aka`, `year_of_birth`, `unknown` |

**Alert handling.** In ComplyAdvantage the search is the case. `PATCH /searches/{id}` sets `match_status`, `risk_level` and `assignee_id` for the whole search. `PATCH /searches/{id}/entities` sets `match_status`, `risk_level` and `is_whitelisted` for chosen hits (`entities[]`; whitelisting needs a client reference). `POST /searches/{id}/comments` adds notes, and `GET /searches/{id}/certificate` returns a PDF record of the search [CA1]. The search and each hit carry their own `match_status`, so a search can be worked hit by hit. World-Check One, from search summaries only: results sit under `cases/{case-system-id}/results`, each with a `resolution.statusId`; statuses are Positive, Possible, False and Unspecified; a result is resolved with status, risk and reason ids taken from the customer group's resolution toolkit [WC2]. Entrust's watchlist monitor works per applicant (list matches, update a match's status) [ON1].

**Ongoing monitoring.** ComplyAdvantage: `is_monitored` per search, `GET` and `PATCH /searches/{id}/monitors`, `POST /searches/{id}/monitor/acknowledge`. Webhook events: `match_status_updated` (`search_id`, `client_ref`, `entity_id`, `entity_match_status`, `is_whitelisted`, `tags`), `search_status_updated`, and `monitored_search_updated` (`search_id`, `updated`, `new`, `removed`, `is_suspended`); the envelope is `event` and `data` [CA1]. OpenSanctions supports re-screening only what changed, through `changed_since` and `exclude_entity_ids` on the match call [OS1].

**Query by example (OpenSanctions)** [OS1] [OS2]: `POST /match/default` with `queries` keyed by the caller's own id, each an entity with a `schema` (for example `Person`) and `properties` (`firstName`, `lastName`, `birthDate`, `nationality`). Parameters: `limit` (default 5, maximum 500), `threshold` (default 0.7), `algorithm` (default `best`), `include_dataset`, `exclude_dataset`, `exclude_schema`, `topics`. The answer is `responses` keyed by the same ids; each result has `id`, `caption`, `schema`, `properties`, `datasets`, `referents`, `target`, `first_seen`, `last_seen`, `last_change`, `score`, `match`, `explanations`. Text search (`GET /search/{dataset}`) returns `limit`, `offset`, `total` (`value`, `relation`), `results`, `facets`.

**Risk topics (OpenSanctions)** [OS3]: `sanction`, `sanction.linked`, `sanction.control` (owned or controlled by a sanctioned party, whatever the size of the stake), `sanction.counter`, `debarment`, `role.pep`, `role.rca` (relatives and close associates), `poi`, `reg.action`, `reg.warn`.

**OFAC SDN file layout** [OF1] [OF2]:

| File | Columns (maximum size) |
|---|---|
| `SDN.CSV` | `ent_num`, `SDN_Name` (350), `SDN_Type` (12), `Program` (200), `Title` (200), `Call_Sign` (8), `Vess_type` (25), `Tonnage` (14), `GRT` (8), `Vess_flag` (40), `Vess_owner` (150), `Remarks` (1000) |
| `ADD.CSV` | `Ent_num`, `Add_num`, `Address` (750), `City/State/Province/Postal Code` (116), `Country` (250), `Add_remarks` (200) |
| `ALT.CSV` | `ent_num`, `alt_num`, `alt_type` (`aka`, `fka`, `nka`), `alt_name` (350), `alt_remarks` (200) |

Comma-delimited, text in double quotes, no header row, `-0-` as the null marker, and remarks that do not fit overflow into `SDN_COMMENTS.CSV`. All three files carry `ent_num`. The specification does not list the values of `SDN_Type`: individual, entity, vessel and aircraft are *general knowledge, unverified*.

**Weak aliases** [OF3]: OFAC marks broad or generic aliases as weak because they are likely to cause false hits. They are shown in double quotes in the TXT and PDF lists and in the Remarks field of the CSV and fixed-width files, as `Type` "weak" or "strong" in the older XML, and as `LowQuality` true or false in the advanced XML. OFAC says it does not expect screening against weak aliases, and that there is generally no penalty where a weak alias was the only link and the firm runs a risk-based programme (FAQs 122 to 125).

**50 Percent Rule** [OF4] [OF5]: an entity owned 50 percent or more, directly or indirectly and in the aggregate, by one or more blocked persons is itself blocked, even if it is not named on the list. Indirect ownership counts only through intermediate entities that are themselves 50 percent or more owned. The rule is about ownership, not control: an entity that a blocked person controls but owns less than 50 percent of is not automatically blocked. So screening needs the ownership data from section 6 as well as names.

**Other lists** [UN1] [EU1]: the UN consolidated list is one XML file at `https://scsanctions.un.org/resources/xml/en/consolidated.xml`, updated daily, with about 1,000 targets (732 people and 270 legal entities when read). The EU Financial Sanctions Files are an XML full list, updated daily, with about 7,900 targets. UN reference number formats were not read.

**Limits and errors (ComplyAdvantage)** [CA1]: envelope `{"status": "success", "content": ...}` or `{"code", "message", "status": "failure"}`; 600 calls a minute (300 in sandbox), then HTTP 429 with an empty body.

**Confidence: high** for ComplyAdvantage, OpenSanctions and OFAC (read directly). **Medium** for the UN and EU lists (third-party descriptions). **Low** for World-Check One beyond its overview and for Dow Jones.

---

### 8. Transaction monitoring and suspicious activity reports

**What it does.** Transaction monitoring runs rules and models over posted transactions and customer profiles and raises alerts. Analysts sort the alerts, group them into cases, investigate, and close each case with a disposition. Where suspicion remains, the bank files a suspicious activity report (called a SAR or an STR) with the national financial intelligence unit, in that unit's own XML format, and keeps the filing reference.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Financial Crime and Compliance Management (Investigation Hub) | Oracle | Large banks | Yes, open docs | Case status feedback: `POST http://<hostname>:<port>/data-api-service/API/getData/cscasestatusfeedback` with a list of case ids returns a status and a status code for each. | [OI1] |
| SAS Visual Investigator (alert API) | SAS | Large banks | Yes, open REST reference | `POST https://{viya-host}/svi-alert/alerts/{alertId}/alertDecisions/{dispositionId}` applies a disposition to an alert. | [SA1] |
| Hawk | Hawk | Banks and payment firms | Yes, open docs (one page read) | A `/transaction-checks` request carrying `fundsOriginator` and `fundsBeneficiary`. HTTP 200 for a synchronous answer, HTTP 202 when processing carries on asynchronously; later case results arrive by callback. | [HK1] |
| Unit21 | Unit21 | Fintechs | Now redirects to a login; not verified | Search summaries: alerts and cases with a `status` of `OPEN` or `CLOSED`, dispositions, webhooks. | [U21] |
| NICE Actimize, Napier AI, Feedzai | NICE, Napier, Feedzai | Banks | Not found; not verified | No public developer documentation was found by search. | none |
| FinCEN SAR XML (BSA E-Filing batch) | FinCEN (US) | Every US bank | Yes: public user guide (version 1.6, August 2021) | XML batch, root `EFilingBatchXML`, one `Activity` per report, namespace prefix `fc2`, schema `EFL_FinCENSARXBatchSchema.xsd`. | [SR1] |
| goAML XML | UNODC software, run by national financial intelligence units | Banks in countries that use goAML | The UNODC schema document could not be opened. Two national guides were read | An XML report with `rentity_id`, `report_code`, `reason` and indicators, and transaction nodes with a from side and a to side. | [GA1] [GA2] [GA3] [GA4] |

#### Shapes worth modelling

**Alert and case status lists.**

| Source | Field | Values |
|---|---|---|
| Oracle Investigation Hub | `Case_Status_Code` with `Case_Status` | `NW` New, `INV` Investigation, `PNDR` Pending Review, `RNPR` Review in Progress, `CCFP` Closed False Positive, `CCTMEC` Closed True Match Exit Completed, `CCTMER` Closed True Match Exit Required, `CCTMM` Closed True Match Monitored, `CCTNM` Closed True Match Not Monitored, `CLS_AE` Closed Auto Eliminated [OI1] |
| SAS | alert decision | a disposition chosen by `dispositionId`, with a `dispositionReasonCode` and a `dispositionNote` of up to 16,000 characters. The list of dispositions was not on the page read [SA1] |
| Unit21 (search summaries only) | alert and case `status`; disposition | `OPEN`, `CLOSED`; a case opens with an empty disposition and closes with one; dispositions are free-text labels mapped to fixed categories (not verified) [U21] |
| goAML (Pakistan guide) | transaction status | `TSMAT` Attempted, `TSMCM` Completed, `TSMIN` Incomplete [GA3] |

Oracle's list shows a pattern worth copying: the closing status records both the finding (false positive or true match) and what happens to the customer next (exit completed, exit required, monitored, not monitored) [OI1].

**Disposition call (SAS)** [SA1]: body fields include `queueId`, `dispositionNote`, `dispositionReasonCode`, `activationTime`, `defaultSuppressTime`, `scenarioFiredEvents`. Response: `success`, `message`, `alertChanged`, `alertId`. HTTP 409 on a state conflict and 412 when the `If-Match` or `If-Unmodified-Since` header does not match, so two analysts cannot both close the same alert. Alerts belong to queues. That `defaultSuppressTime` and `activationTime` mean "silence repeats until" and "re-open at" is a reading of the field names, not verified.

**Case status feedback (Oracle)** [OI1]: request `{"caseId": ["CA120953", ...]}`; response `result[]` of `Case_Internal_Identifier`, `Case_Status`, `Case_Status_Code`; an error is HTTP 400 with `{"STATUS": "ERROR", "message": ...}`.

**Transaction check (Hawk)** [HK1]: both `fundsOriginator` and `fundsBeneficiary` must be sent. `accountHoldingParty` = `FUNDS_ORIGINATOR` or `FUNDS_BENEFICIARY`. An account is identified by the combination of `bankCountry`, `accountNumber`, `accountEmailId`, `accountId`, `bankIdentifier`, `last4Digits` and `expiry` (a valid IBAN in `accountNumber` is enough alone); `bankName`, `holder` and `productCode` are descriptive. Decision values and the callback payload were not on the page read.

**FinCEN SAR XML** [SR1]:

- Batch: root `EFilingBatchXML` with count attributes `ActivityCount`, `TotalAmount`, `PartyCount` (subjects only), `ActivityAttachmentCount`, `AttachmentCount`; then `FormTypeCode` and one `Activity` per report. A batch file may be at most 60MB. Every complex element carries a unique numeric `SeqNum`.
- `Activity`: `EFilingPriorDocumentNumber` (the 14-digit BSA ID of an earlier filing, or 14 zeros), `ActivityAssociation` (indicators `InitialReportIndicator`, `CorrectsAmendsPriorReportIndicator`, `ContinuingActivityReportIndicator`, `JointReportIndicator`, recorded as `Y`), `Party` (6 to 1203 of them), `SuspiciousActivity`, `ActivityIPAddress`, `CyberEventIndicators`, `Assets`, `ActivitySupportDocument`, and `ActivityNarrativeInformation` (1 to 5 blocks, each an `ActivityNarrativeSequenceNumber` and an `ActivityNarrativeText` of up to 4000 characters).
- Party roles, by `ActivityPartyTypeCode`: `35` Transmitter, `37` Transmitter Contact, `30` Filing Institution, `8` Contact Office, `18` Law Enforcement Contact Agency, `19` Law Enforcement Contact Name, `34` Financial Institution Where Activity Occurred, `46` Branch Where Activity Occurred, `33` Subject, `41` Financial Institution Where Account is Held. Party children: `PartyName`, `Address`, `PhoneNumber`, `PartyIdentification`, `OrganizationClassificationTypeSubtype`, `PrimaryRegulatorTypeCode`.
- `SuspiciousActivity`: `SuspiciousActivityFromDateText` and `SuspiciousActivityToDateText` (YYYYMMDD), `TotalSuspiciousAmountText`, `CumulativeTotalViolationAmountText`, `AmountUnknownIndicator`, `NoAmountInvolvedIndicator`, and 1 to 99 `SuspiciousActivityClassification` entries (`SuspiciousActivityTypeID`, `SuspiciousActivitySubtypeID`, `OtherSuspiciousActivityTypeText`).
- After acceptance, an acknowledgement file returns a `BSAID` for each activity (example `31000055053784`).

**Typology codes (FinCEN SAR)** [SR1]:

| Type id | Type | Subtype ids |
|---|---|---|
| `1` | Structuring | `111` alters or cancels transaction to avoid BSA recordkeeping requirement, `112` alters or cancels transaction to avoid CTR requirement, `106` suspicious inquiry by customer regarding BSA reporting or recordkeeping requirements (the pairing of these three codes follows the guide's listing order and was not verified line by line), `113` transaction(s) below BSA recordkeeping threshold, `114` transaction(s) below CTR threshold, `1999` other |
| `3` | Fraud | `320` ACH, `322` advance fee, `321` business loan, `301` check, `304` consumer loan, `305` credit or debit card, `308` mail, `309` mass-marketing, `324` Ponzi scheme, `310` pyramid scheme, `325` securities fraud, `312` wire transfer, `3999` other |
| `8` | Money laundering | `801` exchanges small bills for large bills or vice versa, `824` funnel account, `820` suspicious concerning the physical condition of funds, `821` suspicious concerning the source of funds, `804` suspicious designation of beneficiaries, assignees or joint owners, `805` suspicious EFT or wire transfers, `822` suspicious exchange of currencies, `806` suspicious receipt of government payments or benefits, `807` suspicious use of multiple accounts, `808` suspicious use of noncash monetary instruments, `809` suspicious use of third-party transactions (straw-man), `823` trade based money laundering or black market peso exchange, `812` transaction out of pattern for customer(s), `8999` other |
| `9` | Other suspicious activities | `920` account takeover, `921` elder financial exploitation, `905` identity theft, `903` embezzlement, `904` forgeries, `927` human trafficking, `925` transaction with no apparent economic, business, or lawful purpose, `911` two or more individuals working together, `913` unlicensed or unregistered MSB, `9999` other |
| `4`, `5`, `6`, `7`, `10`, `11`, `12` | Identification and documentation, insurance, securities and futures, terrorist financing, mortgage fraud, cyber event, gaming activities | each has its own subtype list ending in an "other" code (`4999`, `7999`, `10999`, `11999`) |

**goAML XML (from two national guides)** [GA2] [GA3] [GA4]:

- Report types, in Luxembourg's naming: with transactions `STR` (suspicious transaction report), `TFTR` (terrorist financing transaction report) and `RIRT` (reply to a request for information); without transactions `SAR`, `TFAR` and `RIRA`. The type goes in `report_code`, and one schema serves both shapes [GA2] [GA4].
- Report header: `rentity_id` (the reporting entity's id, which differs between the training and production environments), `entity_reference`, `fiu_ref_number`, `reason` (limited to 8,000 characters in the web form), `report_indicators` (at least one indicator unless the report is a `RIRA` or `RIRT`) [GA2].
- Transaction node (Pakistan guide): `transactionnumber` (mandatory, up to 50 characters), `internal_ref_number`, `transaction_location`, `transaction_description`, `date_transaction`, `teller`, `authorized`, `late_deposit`, `date_posting`, `value_date`, `transmode_code` (mandatory; the channel), `transmode_comment`, `amount_local` (mandatory decimal) [GA3].
- Two sides. Each side is either a "my client" node (`t_from_my_client`, `t_to_my_client`) or a plain one (`t_from`, `t_to`); `t_to_my_client` and `t_to` cannot both be present. The from side holds `from_funds_code`, `from_funds_comment`, `from_foreign_currency`, `from_account` (or `from_person` for cash) and `from_country`; the to side mirrors it with `to_` [GA2] [GA3].
- "My client" rule (Luxembourg): use the my-client node only when the account belongs to a client of the reporting entity who is also a suspect or an involved person. Then the holders must be given: an entity under `t_entity` and persons under `signatory` (`t_person`). For any other account give only `swift` or `institution_code`, `account`, `account_name` and `iban`, so that unrelated people do not enter the unit's database [GA2].
- Funds codes are national lists. Luxembourg: `Q` transfer (account to account), `H` cash withdrawal at the counter and `I` at an ATM (from account to person), `O` cash deposit at the counter and `P` at an ATM (from person to account), `G` card payment; the same code goes on both sides; bank fees and interest are not reported [GA2]. Pakistan: funds types such as `FTCAS` cash, `FTCHQ` cheque, `FTEFT` electronic funds transfer, `FTWRT` wire transfer, `FTTRA` transfer, `FTOTH` other; channels `TMATM`, `TMBRN` in-branch, `TMITB` internet banking, `TMMOB` mobile banking, `TMPOS` point of sale, `TMFTF` FI to FI; account status `ASACT` active, `ASBLK` blocked, `ASDOR` dormant, `ASFRZ` freeze, `ASINA` inactive, `ASCBC` closed by customer, `ASCBR` closed by reporting entity; account types such as `ATCUR` current, `ATSAV` savings, `ATLON` loan or mortgage, `ATJTA` joint account, `ATTMD` term deposit [GA3].
- Account node (`t_account_my_client` and `t_account` share one structure; more fields are mandatory for the bank's own client): `institution_code` or `swift`, `account`, `currency_code`, `account_name`, `iban`, `client_number`, `t_entity`, signatories (`is_primary`, `t_person`, `role`), `opened`, `closed`, `balance`, `date_balance`, `status_code`, `comments`. Person node: `gender`, `title`, `first_name`, `middle_name`, `last_name`, `birthdate`, `birth_place`, `country_of_birth`, `mothers_name`, `passport_number`, `passport_country`, `residence`, with phones, addresses and email [GA2] [GA3].
- Practice (Luxembourg): a report with more than 500 transactions follows a separate procedure; a transactions-only XML can be uploaded into a report created by hand; files are tested in a training environment before production; passing XSD validation is only the first check, and business rules can still reject a valid file [GA2].
- The UNODC schema document itself could not be opened, so the element lists above come from the two national guides and may differ elsewhere [GA1].

**Typologies and their signals.** Funnel account (FinCEN advisory FIN-2014-A005): an account in one area "receives multiple cash deposits", often below the cash reporting threshold, and the money is withdrawn in a different area shortly after. Red flags: deposits in several states away from where the account is held, cash deposits under $10,000, depositors who do not know the account holder's business, and business debits that do not fit the stated business. Filers were asked to write "Funnel Account" in the narrative [AD1]. The SAR subtype codes give a ready list of scenario names: `114` transactions below the CTR threshold (structuring), `824` funnel account, `812` transaction out of pattern for the customer, `807` suspicious use of multiple accounts, `805` suspicious EFT or wire transfers [SR1]. Rapid movement of funds as a named scenario, the FFIEC red flag appendix (fetch refused [FF1]) and the US filing deadline (30 calendar days from detection, 60 where no suspect is identified) were not read: *general knowledge, unverified*.

**Confidence: high** for the FinCEN SAR XML structure and codes and for the Oracle and SAS pages (read directly). **Medium** for goAML (two national guides, not the UNODC schema) and Hawk (one page). **Low** for Unit21 (search summaries only) and for NICE Actimize, Napier and Feedzai (nothing found).

---

### 9. Fraud and authorised push payment reimbursement

**What it does.** Fraud systems score events in real time (logins, new payees, payments, card authorisations) from device, behaviour and transaction-history signals, and answer allow, challenge, review or block before the money moves. Afterwards they take the customer's fraud report, run the claim (an unauthorised transaction, or an authorised push payment scam where the customer was tricked into paying) and decide reimbursement inside fixed time limits. Confirmed fraud feeds back into the models and block lists.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Stripe Radar | Stripe | Online merchants and platforms (not a bank product; the only open fraud scoring reference found) | Yes, open docs | A risk outcome on each charge (`outcome.risk_level`, `risk_score`, `type`), a review object (`prv_...`), early fraud warnings (`issfr_...`) and a rule language with documented attributes. | [ST1] [ST2] [ST3] [ST4] [ST5] |
| Sardine | Sardine | Fintechs and banks | Gated; not verified | The docs landing page asks for a login or an access request. | [SD1] |
| ARIC Risk Hub | Featurespace | Banks and card processors | Not found; not verified | Search summaries mention an "Event API" in a fact sheet. No reference was read. | [FE1] |
| Feedzai | Feedzai | Banks | Not found; not verified | No public developer documentation was found by search. | none |
| BioCatch (behavioural biometrics) | BioCatch | Banks | Gated; not verified | A third-party directory says the documentation sits behind a login. Alloy publishes a BioCatch integration guide, not opened. | [BC1] |
| Authorised push payment scam reimbursement (Specific Direction 20) | Payment Systems Regulator (UK) | UK payment firms that send Faster Payments | Public rule summary | Claim time limit, excess, maximum, exclusions. | [PS1] [FO1] [PS2] |
| Regulation E error resolution (12 CFR 1005.11) | CFPB (US) | US banks | Public rule text | Deadlines for investigating consumer claims about electronic transfers and for provisional credit. | [RE1] |

#### Shapes worth modelling

**Risk outcome (Stripe Radar)** [ST1]:

| Field | Values |
|---|---|
| `outcome.risk_level` | `normal`, `elevated`, `highest`, `not_assessed`, `unknown` |
| `outcome.risk_score` | 0 to 99; by default 65 and above is elevated and 75 and above is high |
| `outcome.type` | `authorized`, `manual_review`, `blocked` |
| `outcome.network_status` | `approved_by_network`, `not_sent_to_network` |
| `outcome.reason` | `highest_risk_level`, `elevated_risk_level`, `not_assessed_risk_level`, `unknown_risk_level`, or null |

Radar evaluates Charges, PaymentIntents and SetupIntents. Rule actions are: request 3D Secure, allow, block, review. High risk is blocked by default; elevated risk is allowed and can be queued for review [ST1].

**Review queue** [ST2] [ST3]: review id `prv_...`, `open`, `opened_reason` (`rule`, `manual`), `reason`, `closed_reason` (`approved`, `refunded`, `refunded_as_fraud`, `disputed`, `redacted`, `canceled`, `payment_never_settled`, `acknowledged`), `payment_intent`, `charge`, `ip_address`, `ip_address_location`, `billing_zip`, `session`. Analyst actions: approve, refund, refund and report fraud. A review closes by itself if the payment is disputed. Events `review.opened` and `review.closed`.

**Fraud reports from the card network** [ST4]: object `radar.early_fraud_warning` (id `issfr_...`) with `actionable`, `charge`, `payment_intent`, `created` and `fraud_type` = `card_never_received`, `fraudulent_card_application`, `made_with_counterfeit_card`, `made_with_lost_card`, `made_with_stolen_card`, `misc`, `unauthorized_use_of_card`.

**Feedback loop** [ST1]: marking a payment as fraud (a refund with `reason: 'fraudulent'`, or `fraud_details.user_report: 'fraudulent'`) adds the card fingerprint and the email to block lists.

**Signals and velocity counters (Stripe rule attributes)** [ST5]: `risk_level`, `risk_score`, `ip_country`, `is_anonymous_ip`, `ip_address_connection_type` (`cable/dsl`, `cellular`, `corporate`, `dialup`), `is_disposable_email`, `is_3d_secure`, `card_bin`, `card_funding`, `cvc_check`, `address_zip_check`, `digital_wallet`. Counters are named by what is counted, the key and the window: `card_count_for_ip_address_hourly`, `authorized_charges_per_card_number_hourly`, `declined_charges_per_email_all_time`, `blocked_transactions_per_customer_daily`, `total_charges_per_ip_address_weekly`, `hours_since_first_successful_auth_on_payment_instrument_fingerprint`. Window suffixes: `_hourly`, `_daily`, `_weekly`, `_yearly`, `_all_time`. Device and behavioural signals from bank fraud vendors could not be read: typing rhythm, mouse movement, remote-access tool detection, an active phone call during the session and device reputation are *general knowledge, unverified*.

**Authorised push payment scam reimbursement (UK)** [PS1] [FO1]:

| Rule | Value |
|---|---|
| Applies to | payments made on or after 7 October 2024 |
| Scope | Faster Payments sent to a UK account by consumers, microenterprises and charities. CHAPS is covered by separate Bank of England rules |
| Claim time limit | within 13 months of the final payment of the scam |
| Maximum | GBP 85,000 per claim |
| Excess | optional, up to GBP 100; not applied to vulnerable customers |
| Grounds to refuse | first party fraud, or gross negligence against the consumer standard of caution (heed warnings, report promptly, answer requests for information, report to the police or let the firm do so). The standard of caution does not apply to vulnerable customers |
| Excluded | international payments, other payment systems, cheques and cash, payments to an account the consumer controls, unauthorised payments, civil disputes, payments sent by credit unions and some savings banks |
| Time to pay | search result only: reimburse within five business days, with a stop-the-clock allowance; the cost is split 50:50 between the sending and the receiving firm [PS2] |
| Escalation | a complaint to the Financial Ombudsman Service |

**Unauthorised electronic transfers (US, Regulation E 1005.11)** [RE1]:

| Step | Limit |
|---|---|
| Consumer gives notice | within 60 days after the statement showing the error is sent |
| Written confirmation, if the bank asks for it | within 10 business days of an oral notice |
| Investigate | within 10 business days of the notice (20 for an account within 30 days of its first deposit) |
| Longer investigation | up to 45 days, if the bank provisionally credits the amount within 10 business days and tells the consumer within 2 business days (90 days for point-of-sale debit, transfers not initiated within a state, or new accounts) |
| Provisional credit | the bank may hold back up to $50 in some unauthorised transfer cases |
| Report the result | within 3 business days of finishing the investigation |
| Correct an error | within 1 business day of finding it |
| If no error is found | a written explanation, notice before the provisional credit is reversed, and items honoured for 5 business days after that notice |

**Claim lifecycle (a design suggestion built from the two rules; the names are not from any source).** Reported, acknowledged, provisional credit given (date and amount), investigating, information requested (clock stopped), decided (reimbursed in full, reimbursed less the excess, or refused with a reason), credit made final or reversed, escalated to the ombudsman.

**Confidence: high** for Stripe Radar, the UK reimbursement numbers and Regulation E (read directly). **Low** for every bank fraud vendor (Sardine, Featurespace, Feedzai, BioCatch): gated or not found, so device and behavioural signals are unverified.

---

### Source list

**Loan origination**
- [EN1] https://developer.icemortgagetechnology.com/developer-connect/reference/create-loan-1 : opened (first 100,000 of 1.9 million characters)
- [EN2] https://developer.icemortgagetechnology.com/developer-connect/reference/loan-associates-milestones : opened
- [EN3] https://developer.icemortgagetechnology.com/developer-connect/reference/loan-enhanced-conditions : opened
- [EN4] https://developer.icemortgagetechnology.com/developer-connect/docs/ucm-loan-manufacturing : opened
- [EN5] https://developer.icemortgagetechnology.com/developer-connect/changelog/241-major-release , https://developer.icemortgagetechnology.com/developer-connect/changelog/251-major-release : search result only
- [BL1] https://developers.blend.com/blend/reference/get-home-lending-applications : opened
- [BL2] https://developers.blend.com/blend/llms.txt : opened
- [BL3] https://developers.blend.com/blend/docs/getting-started : opened
- [NC1] https://developer.ncinomortgage.com/mortgage : opened (guide index only)
- [NC2] https://apis.io/apis/ncino/mortgage/ , https://apis.io/apis/ncino/mortgage-webhooks/ , https://apis.io/providers/ncino/ , https://developer.ncino.com/ : search result only
- [ML1] https://secure.mortgage.meridianlink.com/los/webservice/Loan.asmx : opened
- [FI1] https://www.finastra.com/news-events/press-releases/finastras-open-cloud-platform-drives-collaboration-and-innovation : search result only
- [MI1] https://www.mismo.org/standards-resources/mismo-product/mismo-version-3-6 : opened
- [MI2] https://modelviewers.pilotfishtechnology.com/modelviewers/MISMO/model/Format.MESSAGE.DEAL_SETS.DEAL_SET.DEALS.DEAL.html : opened (third-party viewer of the 3.4 schema)
- [MI3] https://mismo.org/standards-resources/mismo-product/mismo-version-3-4 , https://singlefamily.fanniemae.com/media/7571/display : search result only

**Loan servicing**
- [MU1] https://docs.mambu.com/docs/loan-account-life-cycle-and-states/ : opened
- [MU2] https://docs.mambu.com/swagger_files/v2/loans.json : opened (characters 0 to 400,000 of 540,000)
- [MU3] https://docs.mambu.com/swagger_files/v2/installments.json : opened
- [MU4] https://docs.mambu.com/api/api-v2/loans/change-state/ : opened
- [MU5] https://docs.mambu.com/swagger_files/v2/loans_transactions.json : opened (whole file, in three parts)
- [MU6] https://docs.mambu.com/docs/repayment-allocation-order/ : opened
- [MU7] https://docs.mambu.com/api/api-v2/loanproducts/schemas/paymentsettings/ , https://docs.mambu.com/docs/repayment-collection/ : search result only (a fetch of the first address returned the documentation home page instead)
- [FL1] https://fineract.apache.org/docs/legacy/ : opened (characters 0 to 400,000 of 580,000)
- [FL2] https://raw.githubusercontent.com/apache/fineract/develop/fineract-core/src/main/java/org/apache/fineract/portfolio/loanaccount/domain/LoanStatus.java : opened
- [FL3] https://raw.githubusercontent.com/apache/fineract/develop/fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/domain/LoanTransactionType.java : opened
- [FL4] https://raw.githubusercontent.com/apache/fineract/develop/fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/loanschedule/data/LoanSchedulePeriodData.java : opened
- [FL5] https://raw.githubusercontent.com/apache/fineract/develop/fineract-loan/src/main/java/org/apache/fineract/portfolio/delinquency/api/DelinquencyApiResource.java : opened
- [FL6] https://issues.apache.org/jira/browse/FINERACT-1721 : search result only
- [FL7] https://raw.githubusercontent.com/apache/fineract/develop/fineract-loan/src/main/java/org/apache/fineract/portfolio/loanaccount/data/CollectionData.java : opened
- [LP1] https://developers.loanpro.io/reference/get-current-loan-values : opened
- [LP2] https://developers.loanpro.io/reference/log-charge-off : opened
- [LP3] https://help.loanpro.io/payment-waterfall-application-loan : opened
- [LP4] https://developers.loanpro.io/reference/using-these-docs : opened
- [PF1] https://docs.peachfinance.com/ : not read (the fetch returned an empty page that is drawn by script)
- [FG1] https://apis.io/providers/fiserv/ , https://docs.fiserv.dev/public/reference : search result only (the same search returned nothing for FIS)
- [FG2] https://developer.fiserv.com/product/BankingHub/docs/?path=docs/get-started.md : fetch refused (redirected to a bot check, which was not followed)

**Collections**
- [CV1] https://celent.com/vendormatch/discovery/solutions/372424166 , https://www.g2.com/products/c-r-software-debt-manager/reviews : search result only
- [RF1] https://www.consumerfinance.gov/rules-policy/regulations/1006/14/ : opened
- [RF2] https://www.consumerfinance.gov/rules-policy/regulations/1006/6/ : opened
- [CO1] https://www.handbook.fca.org.uk/handbook/CONC/7/3.html : search result only (fetches of this page, of https://www.handbook.fca.org.uk/handbook/CONC/7/ and of the PDF versions returned only the page title)

**Credit bureau data**
- [EX1] https://developer.experian.com/products : opened
- [EX2] https://developer.experian.com/tutorials/quick-start-guide : opened
- [EQ1] https://developer.equifax.com/products/apiproducts : opened
- [EQ2] https://assets.equifax.com/acro-migration-kb/assets/consumer_credit_json_api_getting_started_guide.pdf : search result only
- [TU1] https://techservices.transunion.com/doc-repository/tuxmlCodeSamples , https://apis.io/providers/transunion/ : search result only
- [M21] https://docs.oracle.com/en/industries/financial-services/financial-lending-leasing/15.0.0.0.0/metii/appendix-handling-metro-ii-account-statuses.html : opened
- [M22] https://docs.tech.sofi.com/pro/page/metro-2-base-segment : opened (reached by redirect from docs.galileo-ft.com)
- [M23] https://docs.oracle.com/en/industries/financial-services/financial-lending-leasing/15.0.0.0.0/metii/appendix-payment-rating-code-derivation.html : opened
- [AF1] https://www.experian.co.uk/business-products/affordability-passport , https://marketplace.fico.com/atto-affordability-api : search result only

**Default and expected credit loss**
- [BA1] https://www.bis.org/basel_framework/chapter/CRE/36.htm?inforce=20230101&published=20221208 : opened (first 100,000 characters)
- [BA2] https://www.bis.org/bcbs/publ/d403.htm : opened (landing page only; the PDF was not read)
- [BA3] https://www.bis.org/fsi/fsisummaries/ifrs9.htm : opened
- [IF1] https://www.ifrs.org/content/dam/ifrs/meetings/2015/september/itg/impairment-of-financial-instruments/ap1-significant-increases-in-credit-risk.pdf : opened (PDF text extracted and searched)
- [EB1] https://www.eba.europa.eu/publications-and-media/press-releases/eba-harmonises-definition-default-across-eu : opened
- [EB2] https://www.eba.europa.eu/activities/single-rulebook/regulatory-activities/credit-risk/guidelines-application-definition-default : opened
- [EB3] https://www.eba.europa.eu/documents/10180/1597002/Final+draft+RTS+on+the+materiality+threshold+for+credit+obligations+%28EBA-RTS-2016-06%29.pdf/fe1db887-c6dc-4777-89c1-4f243584cafd : search result only

**Onboarding and KYC**
- [ON1] https://documentation.identity.entrust.com/api/latest/ : opened (whole page, in two parts; reached by redirect from documentation.onfido.com/api/latest/)
- [ON2] https://documentation.onfido.com/guide/document-report : search result only
- [SS1] https://docs.sumsub.com/reference/get-applicant-review-status : opened
- [SS2] https://docs.sumsub.com/reference/create-applicant : opened (first 100,000 characters)
- [PE1] https://docs.withpersona.com/docs/models-lifecycle : opened
- [PE2] https://docs.withpersona.com/docs/verification-lifecycle : search result only
- [PE3] https://docs.withpersona.com/api-reference/inquiries : opened
- [TR1] https://developer.trulioo.com/reference/understanding-a-verify-response : opened
- [JU1] https://documentation.jumio.ai/docs/references/capabilities/ : opened (docs.jumio.com now redirects here)
- [JU2] https://docs.jumio.com/production/Content/References/ (page "Transaction Decisions and Risk Scores"; the full address contained spaces and was not kept) : search result only
- [AL1] https://developer.alloy.com/public/openapi/alloy.yaml : opened (first 100,000 of 444,000 characters)
- [AL2] https://developer.alloy.com/public/docs/journeys-overview : opened
- [AL3] https://developer.alloy.com/public/docs/webhook-events : opened
- [CH1] https://developer-specs.company-information.service.gov.uk/companies-house-public-data-api/reference : opened
- [CH2] https://developer-specs.company-information.service.gov.uk/companies-house-public-data-api/resources/companyprofile?v=latest : opened
- [CH3] https://developer-specs.company-information.service.gov.uk/companies-house-public-data-api/resources/officerlist?v=latest : opened
- [CH4] https://developer-specs.company-information.service.gov.uk/companies-house-public-data-api/resources/individual?v=latest : opened
- [CH5] https://raw.githubusercontent.com/companieshouse/api-enumerations/master/psc_descriptions.yml : opened
- [CH6] https://developer-specs.company-information.service.gov.uk/guides/rateLimiting : opened
- [GL1] https://api.gleif.org/api/v1/lei-records?page[size]=1 : opened (live call to the public API)
- [GL2] https://www.gleif.org/en/lei-data/gleif-api : opened
- [BO1] https://www.law.cornell.edu/cfr/text/31/1010.230 : opened (the eCFR address redirected to an unblock page and was not read)
- [AM1] https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32015L0849 : opened (first 100,000 characters)
- [FT1] https://www.fatf-gafi.org/en/publications/Fatfrecommendations/Guidance-Beneficial-Ownership-Legal-Persons.html : fetch refused (HTTP 403)
- [PR1] https://ey.com/en_us/insights/financial-services/kyc-refresh-effective-risk-based-program : search result only
- [PR2] https://www.austrac.gov.au/industry-and-business/obligations-and-guidance/your-amlctf-program/customer-due-diligence/ongoing-customer-due-diligence/reviewing-and-updating-customers-mltf-risk-and-kyc-information : search result only (a fetch of the AUSTRAC guidance was refused with HTTP 403)
- [PR3] https://docs.oracle.com/en/industries/financial-services/ofs-analytical-applications/behavior-detection/8.1.2.10.0/kycrg/periodic-rereview.html : search result only

**Sanctions and PEP screening**
- [CA1] https://docs.complyadvantage.com/api-docs/ : opened (whole page, in parts)
- [OS1] https://api.opensanctions.org/openapi.json : opened
- [OS2] https://www.opensanctions.org/docs/api/matching/ : opened
- [OS3] https://www.opensanctions.org/docs/topics/ : opened
- [OF1] https://ofac.treasury.gov/media/29976/download : opened (the data specification)
- [OF2] https://sanctionslist.ofac.treas.gov/Home/static/sdn.html : opened
- [OF3] https://ofac.treasury.gov/faqs/topic/1646 : opened
- [OF4] https://ofac.treasury.gov/faqs/401 : opened
- [OF5] https://ofac.treasury.gov/faqs/398 : opened
- [UN1] https://www.opensanctions.org/datasets/un_sc_sanctions/ : opened (third-party description; https://main.un.org/securitycouncil/en/content/un-sc-consolidated-list returned an empty page and a www.un.org page was refused with HTTP 403)
- [EU1] https://www.opensanctions.org/datasets/eu_fsf/ : opened (third-party description)
- [WC1] https://developers.lseg.com/en/api-catalog/customer-and-third-party-screening/world-check-one-api : opened
- [WC2] https://community.developers.lseg.com/discussion/49513/how-can-i-determine-the-resolution-status-of-a-match-using-the-world-check-one-api , https://community.developers.lseg.com/discussion/60755/updating-case-results-back-to-wc1 : search result only (a fetch of a community thread was refused with HTTP 403)
- [DJ1] https://apis.io/providers/dow-jones/ , https://apis.io/apis/dow-jones/risk-profiles-api/ : search result only

**Transaction monitoring and reports**
- [OI1] https://docs.oracle.com/en/industries/financial-services/ofs-analytical-applications/investigation-hub-cloud/25.08.01/ihubp/using-ihub-case-status-feedback-request.html : opened
- [SA1] https://developer.sas.com/rest-apis/svi-alert/createPerformSimpleDispositionOnAlert : opened
- [HK1] https://docs.hawk.ai/apidocs/transaction-checks : opened (https://docs.hawk.ai/apidocs returned the same page)
- [U21] https://docs.unit21.ai/reference/alert-webhook-reference , https://docs.unit21.ai/reference/case-webhook-reference , https://docs.unit21.ai/docs/concept-dispositions : search result only (each fetch redirected to a login page)
- [SR1] https://bsaefiling.fincen.gov/docs/XMLUserGuide_FinCENSAR.pdf : opened (PDF text extracted; selected sections read)
- [GA1] https://crf.public.lu/en/comment/faq/tech/sujets-it.html , https://anklagemyndigheden.dk/sites/default/files/inline-files/goAML_Schema_v4_2020%20%28002%29.pdf : search result only (the schema PDF returned HTTP 404; another national copy failed with a certificate error)
- [GA2] https://crf.public.lu/dam-assets/faq/en-2022-10-31-developpements-xml-pour-str-et-sar-2.pdf : opened (PDF text extracted and read)
- [GA3] https://www.fmu.gov.pk/docs/2025/01-FMU-STR-Automation-Project-Schema-Guidelines-Version-2-FInal.pdf : opened (PDF text extracted; the transaction, account, entity, person and enumeration sections read)
- [GA4] https://crf.public.lu/en/comment/faq/declaration-type/declxml/exemples.html : opened
- [AD1] https://www.fincen.gov/resources/advisories/fincen-advisory-fin-2014-a005 : opened
- [FF1] https://bsaaml.ffiec.gov/manual/Appendices/07 : fetch refused (HTTP 403)

**Fraud**
- [ST1] https://docs.stripe.com/radar/risk-evaluation : opened
- [ST2] https://docs.stripe.com/radar/reviews : opened
- [ST3] https://docs.stripe.com/api/radar/reviews/object : opened
- [ST4] https://docs.stripe.com/api/radar/early_fraud_warnings/object : opened
- [ST5] https://docs.stripe.com/radar/rules/supported-attributes : opened (first 100,000 characters)
- [SD1] https://docs.sardine.ai/ : opened (landing page only: it asks for a login or an access request)
- [FE1] https://apis.io/providers/featurespace/ , https://featurespace.com/wp-content/uploads/2023/07/ARIC_Risk_Hub_SaaS_Fact_Sheet_Sep22.pdf : search result only
- [BC1] https://providers.apievangelist.com/providers/biocatch/ , https://developer.alloy.com/public/docs/biocatch-integration : search result only
- [PS1] https://www.psr.org.uk/media/x4tji2en/psr-app-scams-psp-information-sheet-v3.pdf : opened (PDF read in full)
- [FO1] https://www.financial-ombudsman.org.uk/businesses/complaints-deal/fraud-scams/app-fraud-scams-involving-authorised-payments : opened
- [PS2] https://www.psr.org.uk/media/iinpeh1d/psr-app-fraud-new-reimbursement-requirement-high-level-policy-overview-june-2023-1.pdf : search result only
- [RE1] https://www.consumerfinance.gov/rules-policy/regulations/1005/11/ : opened

## D. Finance, treasury, reporting and operations

Scope: the general ledger and the sub-ledger control accounts behind it; reconciliation (nostro and account reconciliation, match rules, break states, and the statement formats MT940, camt.053 and BAI2); treasury and liquidity (cash position, liquidity coverage ratio inputs); regulatory reporting (COREP and FINREP, US call reports, taxonomies and file formats, deposit guarantee single customer view files); customer relationship and case management (complaints stages and time limits); IT service management (incident and change records, incident reporting rules); and documents and correspondence (section 7, for which no source was read). Research date: 17 Dec 2026. Public sources only.

**How to read the source tags.** Every claim carries a tag such as `[GL2]` or `[RR7]`. The source list at the end gives the exact URL and whether the page was **opened** (fetched and read) or is a **search result only** (the search engine returned the URL and a summary, but the page was not read). Where a fetch was refused, the list says so. Anything marked *general knowledge, unverified* comes from no source at all and should be treated as a design suggestion, not a fact. The "Who typically uses it" columns, and the product names in rows marked gated, are *general knowledge, unverified* throughout.

**Overall finding.** This slice divides into vendors that publish little and rule makers that publish everything. Platforms with an API reference that can be read without signing in: Oracle Fusion Cloud Financials (ledger balances and journal batches), Workday (a SOAP operation directory), Mambu (accounting rules and journal entries), Kyriba (cash flows and bank balances), ServiceNow (Table API, incident and change state models), PagerDuty, Salesforce Financial Services Cloud (object reference, readable only in a browser) and Microsoft's Common Data Model for banking. Two public data services need no contract: the US CFPB complaint database API (no key) and the FFIEC Central Data Repository web service (free account). The reconciliation vendors are closed: no public API reference was found for Duco, SmartStream, Gresham or FIS; BlackLine's portal returned an empty page; Trintech's portal is open but the one readable file holds two reporting endpoints. SAP's API hub was not opened. No treasury or regulatory reporting vendor other than Kyriba could be verified (Murex, Calypso, Kondor, OneSumX, AxiomSL, Regnology). What makes the slice possible to model is public rule and format material: bank guides to MT940, camt.053 and BAI2, Oracle's manuals for match rules and the end of day cycle, the Basel Framework text for the liquidity ratios, the EBA reporting package, the UK single customer view field table, the FDIC Part 370 file layouts, the FCA complaint time limits and the EU incident reporting deadlines. One gap matters for design: no public source describes the daily check of product system totals against ledger control accounts as an API. Only the supervisory expectation is public.

---

### 1. General ledger and sub-ledger control accounts

**What it does.** The general ledger holds the bank's own books: every balance sheet and income account, by legal entity, currency and accounting period. The product systems (deposits, loans, cards, payments) are sub-ledgers: they hold one account per customer and hand the ledger summarised debit and credit entries, usually at end of day. For each product the ledger keeps a control account whose balance should equal the sum of the customer balances in the product system. Finance checks that every day, posts accruals and manual journals, closes periods and produces the trial balance.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Fusion Cloud Financials (General Ledger REST) | Oracle | Large banks and corporates | Yes, open docs | REST/JSON under `/fscmRestApi/resources/11.13.18.05/`. `ledgerBalances` is read only and queried by finder. `journalBatches` offers GET, a narrow PATCH and DELETE. Offset paging with `hasMore`. | [GL1] [GL2] |
| S/4HANA Cloud journal entry posting | SAP | Large banks and corporates | Not verified: api.sap.com was not opened and the SAP community guide returned HTTP 403 | A support note names two SOAP services, `JournalEntryCreateRequestConfirmation_In` and `JournalEntryBulkCreationRequest_In`, under communication scenario `SAP_COM_0002`. | [GL3] [GL4] |
| Financial Management web services (v44.0) | Workday | Banks and insurers that run finance on Workday | Yes, open SOAP directory | SOAP operation `Submit_Accounting_Journal`: one journal with lines, each line a debit or a credit, 1,000 lines at most. | [GL5] [GL6] |
| Accounting (journal entries, product links to GL accounts) | Mambu | Digital banks and lenders | Yes, open docs | Product transactions post journal entries by rule. `GET /gljournalentries` by date range, paging totals in headers. | [GL7] [GL8] [GL9] [GL10] |
| FLEXCUBE end of cycle operations | Oracle | Mid-size and large banks | Yes, open manual (no API on the page read) | Names the stages of the daily batch: `EOTI`, `EOFI`, `EOD`, `BOD`, `EOPD`. | [GL11] |

#### Shapes worth modelling

**Balances are queried by finder, not by account path (Oracle).** `GET /fscmRestApi/resources/11.13.18.05/ledgerBalances` takes a finder (`AccountBalanceFinder`, `AccountGroupBalanceFinder` or `PrimaryKey`). `AccountBalanceFinder` variables: `accountCombination` (the chart of accounts segments joined by hyphens, `%` as a wildcard for a segment, for example `3121-%-%-%-11010-%-%-%`), `accountingPeriod` (for example `Jan-16`), `currency`, `ledgerName` or `ledgerSetName`, `amountType` (`PTD`, `YTD`, `QTD`, `Base`), `currencyType` (`Entered`, `Total`), `mode` (`Summary`, `Detail`), `scenario` and `maxFetchLimit` (the page describes a 10,000 record guard). Each item has `LedgerName`, `PeriodName`, `Currency`, `DetailAccountCombination`, `BeginningBalance`, `PeriodActivity`, `EndingBalance`, `AmountType`, `CurrencyType`, `Scenario`, `ActualBalance`, `BudgetBalance` and `ErrorDetail` [GL1]. So an account is not one code. It is a combination of segments (eight in the example), and a balance exists per ledger, combination, period and currency.

**Journal batch, header and line (Oracle).** Three levels [GL2]:

- Batch: `JeBatchId`, `BatchName`, `BatchDescription`, `DefaultPeriodName`, `Status` with `StatusMeaning` (lookup `MJE_BATCH_STATUS`), `ApprovalStatusMeaning`, `FundsStatusMeaning`, `ActualFlagMeaning` (Actual or Encumbrance), `CompletionStatusMeaning` (Incomplete, Complete), `ControlTotal`, `RunningTotalDr`, `RunningTotalCr`, `RunningTotalAccountedDr`, `RunningTotalAccountedCr`, `PostedDate`, `PostingRunId`, `ErrorMessage`, `UserJeSourceName`, and the reversal fields `ReversalFlag`, `ReversalDate`, `ReversalPeriod`, `ReversalMethodMeaning` (Change sign, or Switch debit or credit).
- Header (`journalHeaders`): `JournalName`, `PeriodName`, `LedgerName`, `LegalEntityName`, `CurrencyCode`, `DefaultEffectiveDate` (the accounting date), `ExternalReference`, `UserJeCategoryName`, `AccrualReversalStatus` (Not reversed, Reversed), `AccrualReversalEffectiveDate`, `AccrualReversalPeriodName`, `JeFromSlaFlagMeaning` (whether the journal came from a subledger).
- Line (`journalLines`): `JeLineNumber`, `AccountCombination`, `EnteredDr`, `EnteredCr`, `AccountedDr`, `AccountedCr`, `Description` (240 characters), `CurrencyCode`, conversion date and rate, and the reconciliation fields `JgzzReconReference`, `JgzzReconDate`, `JgzzReconId`, `jgzzReconStatusMeaning`.
- Other children: `journalErrors` (`BatchName`, `HeaderName`, `JeLineNumber`, `ErrorMessage`, `ErrorNumber`), `journalActionLogs`, `batchAttachment`.
- Operations on the pages read: `GET /journalBatches`, and GET, PATCH and DELETE on `/journalBatches/{JeBatchId}`. PATCH changes only the completion status and the reversal fields, and no create operation appears on these pages. Finder `JournalsFinder` filters by `BatchName`, `AccountingPeriod`, `BatchSource`, `BatchStatus`, `JournalCategory`, `JournalName`. Example: `?finder=PrimaryKey;JeBatchId=12345&expand=journalHeaders.journalLines`.

**Paging and envelope (Oracle).** Query parameters `q`, `finder`, `fields`, `expand`, `limit`, `offset`, `orderBy`, `onlyData`, `totalResults`, `links`. Response: `items`, `count`, `hasMore`, `limit` (25 in the example), `offset`, `links` [GL1].

**Journal submission (Workday).** `Submit_Accounting_Journal_Request` has an `Add_Only` attribute, `Business_Process_Parameters` (`Auto_Complete`) and `Accounting_Journal_Data`: `Accounting_Journal_ID`, `Company_Reference`, `Currency_Reference`, `Ledger_Type_Reference`, `Accounting_Date`, `Journal_Source_Reference`, `Balancing_Worktag_Reference`, `Control_Total_Amount`, `Create_Reversal`, `Reversal_Date`, `Adjustment_Journal`, `Locked_in_Workday`, `Submit`, and lines in `Journal_Entry_Line_Replacement_Data` (`Line_Order`, `Ledger_Account_Reference`, `Debit_Amount`, `Credit_Amount` as decimal(26,6), `Ledger_Debit_Amount`, `Ledger_Credit_Amount`, `Memo`, `Worktags_Reference`). A line carries a debit or a credit, not both. The limit is 1,000 lines. The response returns `Accounting_Journal_Reference` and `Exceptions_Response_Data` [GL5]. A separate import operation handles high volumes, and a rule can post an unbalanced journal's difference to a suspense account [GL6, search result only].

**SAP.** The two SOAP services are a synchronous one (`JournalEntryCreateRequestConfirmation_In`) and an asynchronous bulk one (`JournalEntryBulkCreationRequest_In`), both under `SAP_COM_0002` [GL3]. A community guide adds item nodes for the GL item, `DebtorItem` and `CreditorItem`, more than 999 line items from release 1905, and an error raised when the debit or credit code does not fit the sign of the amount [GL4, search result only].

**Product event to ledger posting (Mambu).** Each product is linked to GL accounts by role, and a journal entry is then logged for every product transaction. Only `Detail` accounts can be linked (header accounts only total). Roles: Transaction Source, Portfolio Control, Savings Control, Interest Receivable, Interest Income, Fee Receivable, Fee Income, Penalty Receivable, Penalty Income, Taxes Payable, Taxes Receivable, Write-Off Expense, Interest Expense, Interest Payable, Overdraft Portfolio Control, Overdraft Write-Off Expense [GL8].

| Event | Debit | Credit |
|---|---|---|
| Loan disbursed | Portfolio Control | Transaction Source |
| Loan interest applied (accrual method) | Interest Receivable | Interest Income |
| Loan fee applied | Fee Receivable | Fee Income |
| Loan principal repaid | Transaction Source | Portfolio Control |
| Loan interest paid (accrual method) | Transaction Source | Interest Receivable |
| Loan interest paid (cash method) | Transaction Source | Interest Income |
| Loan written off | Write-Off Expense | Portfolio Control, or the receivable |
| Deposit made | Transaction Source | Savings Control |
| Withdrawal | Savings Control | Transaction Source |
| Deposit fee charged | Savings Control | Fee Income |
| Deposit interest applied (cash method) | Interest Expense | Savings Control |
| Deposit interest accrued (accrual method) | Interest Expense | Interest Payable |
| Withholding tax taken | Savings Control | Taxes Payable |
| Overdraft drawn | Overdraft Portfolio Control | Transaction Source |

All rows are from [GL8].

**Accrual.** Accounting methodology per product: `None`, `Cash`, `Accrual`. Interest accrual frequency: `Daily` (posted at 00:00:00 for the previous day), `Monthly` (last day of the month at 23:59:59) or `None`. For loans the accrual is one `Aggregated Amount` per product and branch, or a `Breakdown per Account` [GL9]. The daily accrual entry is logged at end of day for interest accrued and not yet applied, and the previous day's entry is reversed on the next run [GL8].

**Manual journals and reads (Mambu).** A manual entry needs a debit account, a credit account, a booking date and notes, with an optional branch. Total debits must equal total credits. Backdating is allowed. Only manual entries can be reversed directly: an automatic entry is corrected by reversing the customer transaction behind it [GL7]. `GET /gljournalentries` filters by date range with an optional GL account or branch and returns the headers `Items-Limit`, `Items-Offset`, `Items-Total`; errors are 400, 401, 403. A `POST /gljournalentries:search` form exists (search result only) [GL10].

**End of day stages (Oracle FLEXCUBE)** [GL11]:

| Stage | What happens |
|---|---|
| Transaction Input | Normal business during the day |
| End of Transaction Input (`EOTI`) | All transactions are entered and authorised. Dependent batches run, such as periodic accruals and automatic interest liquidation |
| End of Financial Input (`EOFI`) | No further accounting entries are accepted |
| End of Day (`EOD`) | The end of day run. The system date is then changed and the change authorised |
| Beginning of Day (`BOD`) | The new day opens |
| End of Previous Day (`EOPD`) | Deferred work such as GL statement generation, archival and purging, run in parallel with the new day's input |

Sub-stages named "Post End of Transaction Input 1, 2, 3" and so on set the order of batches across branches [GL11].

**Control accounts.** The FDIC examination manual states the expectation: subsidiary records for deposits, loans and securities should balance with the general ledger accounts, records are updated daily with each day kept separate, there is an audit trail, and duties are segregated [R17]. Mambu's role names show the pattern (Savings Control, Portfolio Control, Overdraft Portfolio Control) [GL8], and an Oracle journal header says whether the journal came from a subledger [GL2]. As record shapes, a daily control report (one row per control account: ledger balance, sum of product balances, difference, days outstanding) and a trial balance (every account with debit and credit totals that must be equal) are *general knowledge, unverified*.

**Confidence: high** for Oracle Fusion, Workday and Mambu (reference pages read). **Medium** for FLEXCUBE (one manual chapter, no API). **Low** for SAP (one support note and a search summary). The chart of accounts layout beyond Oracle's segment example, the trial balance and the control report are *general knowledge, unverified*.

---

### 2. Reconciliation: nostro and account reconciliation, statement formats

**What it does.** Reconciliation compares two records of the same money. The classic case is a nostro account: an account the bank holds at another bank, mirrored by an internal ledger account and checked against the statement the other bank sends. The same engine also checks product systems against the general ledger and clears suspense and clearing accounts. It loads both sides, matches items by rule, and leaves the rest as breaks for a person to investigate, age and close.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Duco | Duco | Banks and asset managers | No public API reference found | Third-party directories list the vendor with no readable reference. | [R13] |
| TLM, Smart Reconciliations | SmartStream | Large banks (nostro, cash, securities) | Gated; not verified | An API brochure sits behind a request form. | [R14] |
| IntelliMatch, now Data Integrity Manager | FIS | Large banks | No public API reference found | Product page only. | [R15] |
| Clareti | Gresham | Banks and brokers | Nothing found; not verified | No source. | none |
| Cadency (Match, Close) | Trintech | Finance close and reconciliation teams | Partly: open portal, one small OpenAPI file readable | Three REST APIs are listed. The readable file has `GET /reports/match-rates` and `GET /reports/match-rate-trends`, with OAuth2 client credentials. | [R11] |
| BlackLine | BlackLine | Finance close and account reconciliation teams | Portal exists; could not be read (empty page) | A third-party directory lists Period, User Management, Team Management, Reporting, Account Reconciliation, Journal Entry and Transaction Matching APIs with OAuth 2.0 client credentials. | [R12] |
| FLEXCUBE reconciliation; Oracle Banking nostro reconciliation | Oracle | Banks that run Oracle cores | Yes, open manuals (rules, not an API) | Match rule definition and a nostro reconciliation overview. | [R9] [R10] |
| MT940 and MT942 statements | SWIFT (read through bank format guides) | Every bank and corporate treasury | The standard itself was not read. Bank format guides are open | Tagged text: `:20:`, `:25:`, `:28C:`, `:60F:`, repeated `:61:` and `:86:`, `:62F:`, `:64:`, `:65:`. | [R1] [R2] [R3] |
| camt.052, camt.053, camt.054 | ISO 20022 (read through SIX, Westpac and Mambu Payments guides) | Banks moving off MT messages | Yes, open implementation guides. The iso20022.org code list page returned HTTP 403 | XML: `GrpHdr`, then `Stmt` with `Bal` and repeated `Ntry`. | [R4] [R5] [R6] [R16] |
| BAI2 balance reporting | BAI, now X9 (read through bank guides) | US banks and their corporate customers | Bank guides are open. The full code list is in the BAI manual, not read | Comma separated records `01`, `02`, `03`, `16`, `88`, `49`, `98`, `99`. | [R7] [R8] |

#### Shapes worth modelling

**MT940 statement, tag by tag.** `:20:` transaction reference (16 characters), `:25:` account identification (35 characters, an IBAN in the ING guide), `:28C:` statement number with an optional sequence number (`00001/001`; ING restarts the number at 1 each year), `:60F:` opening balance, then pairs of `:61:` statement line and optional `:86:` information, then `:62F:` closing balance, `:64:` closing available balance and `:65:` forward available balance [R1] [R2]. Oracle's guide also lists the intermediate forms `60M` and `62M`, and says fields 61 and 86 repeat but must come before field 62 [R3]. A balance is a credit or debit mark, a date (YYMMDD), a currency and an amount with a comma as the decimal mark: `:60F:C171120AUD98838,27` [R1], `:60F:C230428EUR17900,` [R2]. The MT942 intraday report adds `:34F:` (floor limit), `:13D:` (date and time), and `:90D:` and `:90C:` (number and sum of debit and credit entries) [R2].

**Statement line `:61:`.** Subfields as numbered in the ING guide [R2]: (1) value date YYMMDD, (2) entry date MMDD, (3) debit or credit mark, (5) amount of up to 15 digits with a comma, (6) transaction code of four characters, (7) reference for the account owner, 16 characters, (8) after `//`, the account servicing bank's reference, 16 characters, (9) optional supplementary details on a new line, 34 characters. Marks are `C` and `D`, plus `RC` and `RD` for the reversal of a credit or a debit [R3]. The transaction code is `N` plus a SWIFT type (`NTRF`, `NMSC`) or `F` plus a bank's own code (`F014`) [R1] [R2]. Examples: `:61:1507020702D115945,00F014NARRATIVE//0207150143062089` [R1], and `:61:1203230323C150,00NTRFEREF//ABCDE99999` followed by `/TRCD/00100/` [R2]. In the ING format subfield 7 holds a label that says which reference tag 86 carries (`EREF`, `CREF`, `PREF`, `IREF`, or `NONREF` when there is none), and the supplementary line carries `/TRCD/` (the bank's transaction code) and `/OCMT/` (original currency and amount) [R2].

**Information `:86:`.** Up to six lines of 65 characters, 390 in all [R2] [R3]. ING structures it with code words in a fixed order: `/RTRN/` return reason (four characters), `/CREF/` client reference, `/EREF/` end to end reference, `/PREF/` payment information id (the batch), `/IREF/` instruction id, `/MARF/` mandate reference, `/CSID/` creditor id, `/CNTP/` counterparty (account number, BIC, name, city), `/REMI/` remittance information (`/REMI/USTD//text/` unstructured, `/REMI/STRD/ISO/reference/` structured), `/PURP/` purpose, `/ULTC/` ultimate creditor, `/ULTD/` ultimate debtor, `/EXCH/` exchange rate, `/CHGS/` charges. Content beyond 390 characters is cut off [R2].

**camt.053 statement.** `GrpHdr` (`MsgId`, `CreDtTm`), then `Stmt` with `Id`, `ElctrncSeqNb` (goes up by one per statement [R5]), `CreDtTm`, `FrToDt`, `Acct`, one `Bal` per balance type, `TxsSummry` (`TtlNtries`, `TtlCdtNtries`, `TtlDbtNtries`, each with `NbOfNtries` and `Sum`), and `Ntry` zero or more times [R4] [R6]. Balance types: `OPBD` (opening booked) and `CLBD` (closing booked) are mandatory, `CLAV` (closing available), `ITBD` and `ITAV` (interim) optional. The amount is always positive and the sign is in `CdtDbtInd`. A reader can check that the opening balance plus credits minus debits equals the closing balance [R4] [R5]. The three messages differ by purpose: camt.052 is the intraday report, camt.053 the end of day statement, camt.054 a debit or credit notification that can also carry the detail of a batch booking [R6].

**Entry (`Ntry`).** `NtryRef` (35 characters at most), `Amt` with a `Ccy` attribute, `CdtDbtInd` (`CRDT`, `DBIT`), `RvslInd`, `Sts`, `BookgDt`, `ValDt`, `AcctSvcrRef`, `BkTxCd`, `AddtlNtryInf` (500 characters at most), and `NtryDtls/TxDtls` holding `Refs` (`MsgId`, `AcctSvcrRef`, `PmtInfId`, `InstrId`, `EndToEndId`, `TxId`, `UETR`), `AmtDtls`, `RltdPties`, `RmtInf` (`Ustrd` of 140 characters at most, or `Strd`), `RtrInf` and `AddtlTxInf` [R4] [R5]. One entry can stand for a batch: the amounts of its `TxDtls` add up to the entry amount [R5], or the detail arrives in a separate camt.054 that the entry points to [R6]. `UETR` is a version 4 UUID and is absent for entries that began as MT messages [R5]. Mambu Payments treats `NtryRef` as an idempotency key and discards a duplicate [R5].

**Status and reversal.** `Sts` is `BOOK` (booked) or `PDNG` (pending). A camt.053 carries only `BOOK`. A camt.052 or camt.054 may carry both [R6] [R5]. Version `.08` wraps the code (`Sts/Cd`) where `.02` had a plain `Sts` (search summary only, attached to [R5]). `RvslInd` set to true marks an entry that reverses an earlier booked entry: a credit entry with the flag reverses an original debit, and the other way round. SIX names three causes: a returned or refunded direct debit, a transfer that could not be credited, and a cancellation inside the bank [R6]. Booking date and value date differ: an entry booked on a Friday can carry Monday's value date, and interest follows the value date [R5].

**Bank transaction code.** Three levels in `BkTxCd/Domn`: `Cd` (domain), `Fmly/Cd` (family), `Fmly/SubFmlyCd` (sub-family), plus an optional bank code in `Prtry/Cd` with `Issr` [R4]. Codes seen in the Westpac guide: domains `PMNT`, `CAMT`, `ACMT`, `LDAS`, `SECU`; families `RCDT`, `ICDT`, `RDDT`, `IDDT`, `RRCT`, `IRCT`, `ICHQ`, `RCHQ`, `CNTR`, `MCRD`, `LBOX`, `ACCB`, `MCOP`, `MDOP`; sub-families `INTR`, `FEES`, `CHRG`, `ADJT`, `DMCT`, `ACDT`, `SDVA`, `RRTN`, `UPCQ`, `UPDD`, `ARET` [R4]. The full list is an ISO 20022 external code set of three code lists, updated quarterly (version 8.0, November 2025) [R16, search result only].

| Event | Domain / family / sub-family | Source |
|---|---|---|
| Account fee (debit) | `CAMT` / `ACCB` / `CHRG` | [R4] |
| Credit transfer received | `PMNT` / `RCDT` / `ACDT` | [R4] |
| SEPA credit transfer received (one bank's annex) | `PMNT` / `RCDT` / `ESCT` | [R16], search result only |
| Real time credit received | `PMNT` / `RRCT` / `SDVA` | [R4] |
| Real time payment returned | `PMNT` / `RRCT` / `RRTN` | [R4] |
| Cheque dishonoured | `PMNT` / `RCHQ` / `UPCQ` | [R4] |
| Direct debit returned | `PMNT` / `IDDT` / `UPDD` | [R4] |

**MT940 to camt mapping (SIX).** `ValDt` is field 61 subfield 1, `BookgDt` subfield 2, `CdtDbtInd` subfield 3, `Amt` subfield 5, `NtryRef` subfield 7 and `AcctSvcrRef` subfield 8 [R6]. One internal statement entry can therefore feed both formats.

**BAI2.** Records: `01` file header, `02` group header, `03` account identifier with summary balances, `16` transaction detail, `88` continuation, `49` account trailer, `98` group trailer, `99` file trailer. Fields are comma separated, a record ends with `/`, an empty optional field is two delimiters side by side, amounts have no decimal point, and the trailers carry control totals and record counts. Banks send a prior day file and current day files during the day [R7]. Examples: `03,123456789,USD,015,+219665604,1,,060,+2138587013,1,/`, `16,142,55000,,071000280772632,,TEXT/`, `49,4339291508,5/` [R7].

| Kind | Codes |
|---|---|
| Balance and summary codes | `010` opening ledger, `015` closing ledger, `040` opening available, `045` closing available, `072` one day available, `074` two or more days available, `100` total credits, `400` total debits [R7] [R8] |
| Credit detail codes | `142` ACH credit received, `158` real time payment credit, `168` ACH returned, `175` check deposit package, `195` incoming money transfer, `201` automatic transfer, `206` book transfer, `275` ZBA credit, `399` miscellaneous credit [R7] [R8] |
| Debit detail codes | `455` ACH received, `468` ACH returned, `475` check paid, `495` money transfer, `555` deposited item returned, `698` miscellaneous fees, `699` miscellaneous debit [R7] [R8] |

Westpac maps anything it cannot classify to `399` or `699` and uses funds type `Z` for unknown availability [R8]. East West Bank puts its own codes in the 900 range [R7].

**Match rules (Oracle FLEXCUBE)** [R9]:

- A rule has a code (15 characters, bank wide) and up to three criteria. Value date: identical, or within plus or minus a number of days. Reference: internal, external or both, compared whole or in part (start position and length). Amount: `Identical` or `Tolerance`, where the tolerance type is `Amount` or `Percentage` with a positive and a negative limit per currency.
- Match type is `Confirmed` or `Suggested`. A suggested match needs a person to confirm it. A rejected suggestion puts the items back in the pool.
- A rule can aggregate entries on the internal side, the external side or both when they share a value date and a reference. That gives one to many, many to one and many to many matches.
- When a confirmed match falls inside the tolerance, the system posts an adjustment entry for the difference.
- If several candidates fall inside the range, no match is made.
- The manual's example runs three rules in order: R1 exact, R2 within 100, R3 within 5 percent and suggested only.

**Nostro reconciliation (Oracle Banking).** Internal and external debit and credit entries are captured per nostro account, matched automatically and then by hand, with a tolerance per currency and reconciliation product types `Mirroring` and `Replication`. The worked example has a tolerance of 50 dollars: a 100 dollar service charge on one side fails the automatic match and waits for a person [R10].

**Match rate reporting (Trintech).** `GET /reports/match-rates` returns `totalCount`, `autoMatchedCount`, `manualMatchedCount`, `totalMatchedCount`, `unmatchedCount`, `matchRate`. `GET /reports/match-rate-trends` returns `year`, `month`, `manualCount`, `autoCount` [R11].

**Breaks, suspense and ageing.** The FDIC examination manual gives the control view: reconcilements of accounts with correspondent banks should be reviewed at least monthly by someone who does not do the reconciling, with attention to old or recurring items, and suspense accounts need review for stale items because they can hide shortages [R17]. Two neighbouring systems show where a matched flag lands: Kyriba marks a cash flow reconciled against the bank statement with `status` `ACTUAL` and `actualMode` `CASHREC` [T3], and Oracle journal lines carry a reconciliation reference, date, id and status [GL2]. Break types (in the ledger only, on the statement only, amount difference, duplicate, timing difference across a period end), break states (open, suggested, matched, written off) and ageing buckets by days outstanding are *general knowledge, unverified*: third-party glossaries describe them in these terms, and no vendor reference was read.

**Confidence: high** for the statement formats (three guides each for MT940 and camt, two for BAI2) and for the FLEXCUBE match rule model. **Medium** for Oracle Banking nostro reconciliation (overview page) and Trintech (one small file). **Low** for Duco, SmartStream, Gresham, FIS and BlackLine: gated or unreadable, nothing verified beyond that.

---

### 3. Treasury and liquidity

**What it does.** Treasury manages the bank's own money: the cash position by account and currency (what sits at each correspondent bank and at the central bank today, and what is expected in and out), funding and hedging deals, the stock of liquid assets, and the liquidity and interest rate risk measures that supervisors set. It takes balances and statements from the reconciliation layer and forecasts from the product systems, and it produces the inputs to the liquidity returns.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Kyriba | Kyriba | Corporate treasuries; some banks for their own cash management | Yes, open docs | REST/JSON under `/v1/`: `cash-flows`, `bank-balances`, `cash-balances`, payments, process templates, webhooks. Token from `/oauth/token` with Basic client credentials. | [T1] [T2] [T3] [T4] |
| MX.3 | Murex | Trading and treasury desks of large banks | Gated; not verified | A product page describes a developer portal with an API catalogue. A directory says it needs a sign-up. | [T5] |
| Calypso (Adenza, now Nasdaq) | Nasdaq | Treasury and capital markets desks | Nothing public found; not verified | No source. | none |
| Kondor | Finastra | Bank treasury front office | Not verified: a factsheet only | The factsheet claims a wide API set and OpenID Connect sign-in, with no reference. | [T6] |
| OneSumX ALM | Wolters Kluwer | Asset and liability management teams | Nothing public found; not verified | No source. | none |
| Basel Framework: LCR, NSFR, IRRBB | Basel Committee (BIS) | Every internationally active bank and its supervisor | Public rule text, not an API | Chapters `LCR20`, `LCR30`, `LCR40`, `NSF20`, `SRP31`, in numbered paragraphs. | [B1] [B2] [B3] [B4] [B5] |

#### Shapes worth modelling

**Bank balance (Kyriba).** `GET /v1/bank-balances/accounts/{ref}/balances` needs `date` (YYYY-MM-DD) and `type` (`END_OF_DAY`, `INTRADAY`). It returns `account` (`code`, `uuid`), `bankBalance` (`amount`, `currency.code`, `date`, `type`) and `lastKnownBalanceDate`: when the day asked for has no balance, the service looks back up to 31 days. Errors are 400, 403 and 404 [T2]. A separate family gives the treasury's own computed position: `GET /v1/cash-balances/accounts/{ref}/balances` and `POST /v1/cash-balances/aggregation` [T4, search result only].

**Cash flow (Kyriba).** `GET` and `POST /v1/cash-flows`, `PUT` and `DELETE /v1/cash-flows/{uuid}`, `POST /v1/cash-flows/aggregation`. Fields: `uuid`, `account`, `flowCode`, `budgetCode`, `status`, `date` (`transactionDate`, `valueDate`, `accountingDate`), `flowAmount` (`amount`, `currency.code`), `signedAmount`, `description`, `reference`, `origin`, `actualMode`. `status` is `ESTIMATED`, `CONFIRMED`, `ACTUAL` or `INTRADAY`. A flow reconciled against the bank statement is `ACTUAL` with `actualMode` `CASHREC`. Every list query must say which date it filters on: `dateType` is `TRANSACTION`, `VALUE`, `ACCOUNTING`, `UPDATE` or `CREATION`. Aggregation levels: `ACCOUNT`, `COMPANY`, `COMPANY_GROUP`, `CURRENCY`, `COUNTRY`, `COUNTRY_GROUP`. Statuses returned: 201, 400, 403, 409, 415 [T3].

**Conventions (Kyriba).** Paging by `page.limit`, with a response `metadata` object (`total`, `count`, `limit`, `offset`) [T3]. Date ranges are capped at 31 days. A bulk call can return HTTP 207 with one result per item. Long jobs (process templates) are started with a POST and polled until `Complete`, `Warning` or `Failed`. Payment batches move through Pending, Approved, Transmitted. Webhook events: Batch Status Changed, Document Approved, Document Cancelled, Entity Changed, Execution Finished, Routing Status Changed [T1]. A throttled call returns 429 with the header `Kyriba-Customer-Rate-Limit-Reset` [T2].

**Liquidity coverage ratio inputs (Basel).**

| Input | Rule | Source |
|---|---|---|
| The ratio | Stock of high quality liquid assets (HQLA) divided by total net cash outflows over the next 30 calendar days. At least 100 percent outside stress; the stock may be used in stress | [B1] LCR20.4, 20.5 |
| Reporting | At least monthly, with the capacity to report weekly or daily in stress. The time lag should ideally be no more than two weeks. The supervisor is told at once if the ratio falls below 100 percent | [B1] LCR20.7, 20.8 |
| Level 1 assets | Coins and banknotes, central bank reserves, sovereign securities with a 0 percent risk weight. No haircut and no cap | [B2] LCR30.40, 30.41 |
| Level 2A assets | 15 percent haircut | [B2] LCR30.43 |
| Level 2B assets | Residential mortgage backed securities 25 percent haircut, corporate debt 50 percent, common equity 50 percent | [B2] LCR30.44, 30.45 |
| Caps | Level 2 assets at most 40 percent of the stock after haircuts. Level 2B at most 15 percent | [B2] |
| Eligibility | Unencumbered, and under the control of the function that manages liquidity | [B2] LCR30.13 to 30.18 |
| Net outflows | Outflows minus inflows, with inflows capped at 75 percent of outflows | [B3] LCR40.1 |
| Retail deposit run-off | Stable deposits 5 percent (3 percent where the deposit insurance scheme meets extra criteria). Less stable deposits 10 percent or more. Small business customers with less than EUR 1 million are treated as retail | [B3] |
| Wholesale run-off | Operational deposits 25 percent. Non-financial corporates, sovereigns, central banks and public sector entities 40 percent (20 percent if fully insured). Financial institutions 100 percent | [B3] |

So each deposit balance needs four attributes before it can enter the calculation: the customer class, whether it is covered by deposit insurance, whether it counts as stable, and whether it is operational [B3]. Each security holding needs its HQLA level and whether it is encumbered [B2].

**Net stable funding ratio.** Available stable funding divided by required stable funding, at least 100 percent at all times, measured over a one year horizon and reported at least quarterly [B4].

**Interest rate risk in the banking book.** Two measures: the change in economic value of equity (EVE) and the change in net interest income (NII). The supervisory outlier test compares the largest fall in EVE under six prescribed rate shock scenarios with 15 percent of Tier 1 capital (SRP31.82) [B5]. The scenario names (parallel up, parallel down, steepener, flattener, short rates up, short rates down) are *general knowledge, unverified*: they were not on the part read.

**Confidence: high** for Kyriba (three reference pages read) and for the Basel text (read chapter by chapter). **Low** for Murex, Calypso, Kondor and OneSumX: nothing verified. No public source read gives a bank treasury system's deal or position API.

---

### 4. Regulatory reporting and deposit guarantee files

**What it does.** A regulatory reporting system takes balances and transactions from the ledger and the product systems, maps them to the data points a supervisor defines, validates them against the supervisor's rules and files the result in the required format on a fixed calendar. A second family of files exists for bank failure: the deposit guarantee scheme must pay depositors quickly, so the bank must be able to produce on demand one record per depositor with the total amount covered.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| EBA reporting framework (COREP, FINREP and other returns) | European Banking Authority | EU banks, through their national supervisor | Public package, not an API | Templates and instructions, validation rules, the data point model (DPM), an XBRL taxonomy, sample files and filing rules, released together for each framework version. | [RR1] [RR2] |
| CDR Public Web Service (Call Reports, UBPR) | FFIEC | US banks file; anyone can read | Yes, open: free account and token | REST at `https://ffieccdr.azure-api.us/public/<method>`. Every input is a request header. JSON out, or a PDF, XBRL or SDF copy of a filing. | [RR3] [RR4] |
| FR Y-9C | Federal Reserve | US holding companies with USD 3 billion or more of consolidated assets | Public form, not an API | Quarterly consolidated financial statements. | [RR5] |
| BEEDS and RegData portals | Bank of England and PRA; FCA | UK banks | Portals for firms only. The list of returns and the taxonomy are public | Returns such as `PRA110`, filed in XBRL against the Bank of England Banking taxonomy or the EBA taxonomy. | [RR6] |
| Single customer view (SCV) file | PRA rules; FSCS guide | UK deposit takers | Public specification, not an API | A delimited file of four tables: customer, contact, account, aggregate balance. | [RR7] [RR8] [RR9] |
| Part 370 output files | FDIC | US banks with 2 million or more deposit accounts | Public rule, not an API | Four files: customer, account, account participant, pending. | [RR10] [RR11] |
| BCBS 239 | Basel Committee | Large banks | Public principles | 14 principles on risk data aggregation and risk reporting. | [RR12] |
| AxiomSL ControllerView; Regnology; OneSumX regulatory reporting | Nasdaq; Regnology; Wolters Kluwer | Banks that buy the reporting layer | Gated; not verified | Only a training catalogue was found for AxiomSL, and nothing for the others. | [RR13] |

#### Shapes worth modelling

**EBA package.** Framework 4.0 holds: the implementing technical standards (templates and instructions), validation rules (ids such as `v6272_m`), DPM 4.0 (the DPM database in its 1.0 and 2.0 forms, the DPM dictionary, table layouts and data point categorisation), the EBA XBRL taxonomy v4.0 (architecture 2.0), sample files and Filing rules v5.5. It applies from March 2025. Template ids look like `C 120.02` [RR1]. The final technical package for framework 4.2 is dated 25 November 2025, and the file format is moving from xBRL-XML to xBRL-CSV (first planned for the 31 December 2025 reference date, reported as postponed to March 2026) [RR2, search result only]. That COREP templates start with `C` and FINREP templates with `F` is *general knowledge, unverified*. The useful model: a report is a set of templates, a template is a grid of data points, each data point has a stable id, and a validation rule is a named formula across data points.

**FFIEC CDR web service.** Inputs are headers, not query parameters: `UserID`, `Authentication: Bearer <token>` (the token must be renewed at least every 90 days), `dataSeries` (`Call`), `reportingPeriodEndDate` (MM/DD/YYYY), `fiIdType` (`ID_RSSD`, `FDICCertNumber`, `OCCChartNumber`, `OTSDockNumber`), `fiId`, `facsimileFormat` (`PDF`, `XBRL`, `SDF`), `lastUpdateDateTime`. Methods, all GET: `RetrieveReportingPeriods`, `RetrievePanelOfReporters`, `RetrieveFilersSinceDate`, `RetrieveFilersSubmissionDateTime`, `RetrieveFacsimile`, `RetrieveUBPRReportingPeriods`, `RetrieveUBPRXBRLFacsimile`. A reporter record has `ID_RSSD`, `FDICCertNumber`, `OCCChartNumber`, `OTSDockNumber`, `PrimaryABARoutNumber`, `Name`, `State`, `City`, `Address`, `ZIP`, `FilingType` (for example `051`, `041`) and `HasFiledForReportingPeriod`. A bad token returns 401 [RR4]. Accounts are free, allow about 2,500 downloads an hour and are removed after a year without use [RR3]. The model: a bank has several regulator ids at once, a filing type, and a yes or no per reporting period for whether it has filed.

**Holding company and UK returns.** The FR Y-9C is filed quarterly, as of the last calendar day of the quarter, by top-tier holding companies with USD 3 billion or more of consolidated assets (OMB number 7100-0128) [RR5]. UK return families on the Bank of England page: `PRA101` to `PRA103`, `PRA109`, `PRA110` (liquidity cash flow mismatch), `PRA111`, `PRA116`, `FSA047`, `FSA048`, `RFB001` to `RFB008`, `REP001`, `REP005`, `COR010`, `COR013`, Capital+, MLAR and the Branch Return. Capital requirements returns follow the EBA taxonomy (3.0 from 1 January 2022), and the Bank of England Banking XBRL taxonomy moves to v4.1.1 from 1 January 2027 [RR6].

**Single customer view (UK).** The firm must be able to give the scheme an SCV file and an exclusions view file within 24 hours of a request (rule 12.2) [RR7] [RR8]. The scheme's stated aim is to pay depositors within 7 days of a failure [RR8]. Field table from rule 12.9 [RR7]:

| Table | Fields (numbered as in the rule) |
|---|---|
| A. Customer (1 to 13) | 1 SCV record number (up to 200 characters), 2 title, 3 to 5 forenames, 6 surname or company name, 7 previous name, 8 National Insurance number, 9 passport number, 10 and 11 other national identifier type and number, 12 company number, 13 date of birth (DDMMYYYY) |
| B. Contact (14 to 26) | Address lines 1 to 6, postcode, country, email, three phone numbers |
| C. Account (27 to 47; 48 is deleted) | 28 account title, 29 account number, 30 BIC, 31 IBAN, 32 sort code, 33 product type (`IAA`, `ISA`, `NA`, `FD1`, `FD2`, `FD4`, `FP4P`, `Other`), 34 product name, 35 account holder indicator (`001`, and `002` for two joint owners), 36 account status code, 37 exclusion type (`BEN`, `LEGDOR`, `LEGDIS`, `HMTS`), 38 transactions in the last 24 months (Yes, No), 39 branch jurisdiction (`GBR`, `GIB`), 40 BRRD marking, 41 structured deposit, 42 balance in sterling including interest, 43 authorised negative balances, 44 currency, 45 balance in original currency, 46 exchange rate, 47 original balance before interest |
| D. Aggregate (49 to 51) | 50 aggregate balance in sterling (positive balances only), 51 compensatable amount after the limit check |

- Every table repeats the SCV record number (the SCV ID) so the four can be joined. Each holder of a joint account gets their own SCV ID, and the joint balance is split between the holders [RR8].
- Account status code: `FFSTP` (fit for straight through payout) or `NFFSTP` (not fit, for example a legally disputed account). If one account of a customer is `NFFSTP`, the customer's other accounts are marked the same way [RR8].
- Three file layouts: Format 1 (four files), Format 2 (tables A, B and D in one file and C in another), Format 3 (one file, one row per account). File name pattern `FRNxxx-YYYYMMDDHHMMSSSCVFormatW.yyy`, with `EXC` in place of `SCV` for the exclusions view. The delimiter is a pipe character or a comma [RR8].
- Limit: GBP 120,000 per depositor from 1 December 2025 (GBP 85,000 before), and GBP 1.4 million for temporary high balances (GBP 1 million before). SCV systems had to apply the new limit from that date [RR9]. The FSCS guide read is dated January 2021 and still shows the old figure [RR8].

**Part 370 (US).** A covered institution has 2 million or more deposit accounts. Its systems must work out the insured and uninsured amount of every account, by ownership right and capacity, within 24 hours after the FDIC is appointed receiver [RR11]. Appendix B defines four output files [RR10] (the page read showed underscores doubled; single underscores are assumed here):

| File | Fields | Codes |
|---|---|---|
| Customer | `CS_Unique_ID`, `CS_Govt_ID`, `CS_Govt_ID_Type`, `CS_Type`, names, address, `CS_Outstanding_Debt_Flag`, `CS_Security_Pledge_Flag` | Id type `SSN`, `TIN`, `DL`, `ML`, `PPT`, `AID`, `OTH`. Customer type `IND`, `BUS`, `TRT`, `NFP`, `GOV`, `OTH` |
| Account | `CS_Unique_ID`, `DP_Acct_Identifier`, `DP_Right_Capacity`, `DP_Prod_Cat`, `DP_Allocated_Amt`, `DP_Acc_Int`, `DP_Total_PI`, `DP_Hold_Amount`, `DP_Insured_Amount`, `DP_Uninsured_Amount`, `DP_Prepaid_Account_Flag`, `DP_PT_Account_Flag`, `DP_PT_Trans_Flag` | Product category `DDA`, `NOW`, `MMA`, `SAV`, `CDS`. Right and capacity `SGL`, `JNT`, `REV`, `IRR`, `CRA`, `EBP`, `BUS`, `GOV1`, `GOV2`, `GOV3`, `MSA`, `DIT`, `ANC`, `PBA`, `BIA`, `DOE` |
| Account participant | `AP_Participant_ID`, `AP_Participant_Type`, `AP_Allocated_Amount` and others | Participant type `OC`, `BEN`, `BHR`, `MOR`, `EPP` |
| Pending | `Pending_Reason`, `DP_Cur_Bal` and others | Reason `A`, `B`, `OI`, `RAC`, `ARB`, `ARBN`, `ARCRA`, `AREBP`, `ARM`, `ARO`, `ARTR` |

The annual certification and coverage summary report are waived through the end of 2027, and a proposal to replace the rule is pending [RR11]. Both schemes need the same thing from the core: every account must name its owners and the capacity in which each owns it, so balances can be summed per person before the limit is applied.

**Risk data principles (BCBS 239).** Fourteen principles in four groups. Governance and infrastructure: 1 Governance, 2 Data architecture and IT infrastructure. Risk data aggregation: 3 Accuracy and Integrity, 4 Completeness, 5 Timeliness, 6 Adaptability. Risk reporting: 7 Accuracy, 8 Comprehensiveness, 9 Clarity and usefulness, 10 Frequency, 11 Distribution. Supervisors: 12 Review, 13 Remedial actions and supervisory measures, 14 Home/host cooperation. Principle 7 expects reports to be reconciled and validated [RR12].

**Confidence: high** for the FFIEC web service, the SCV field table and file layouts, the Part 370 files and BCBS 239 (primary texts read). **Medium** for the EBA package (one overview page; the template, DPM and taxonomy files themselves were not opened) and for the UK return list. **Low** for AxiomSL, Regnology and OneSumX: gated. The EU (EUR 100,000) and US (USD 250,000) deposit protection limits are *general knowledge, unverified*: no source was read for them.

---

### 5. Customer relationship and case management (complaints)

**What it does.** The customer relationship system gives staff one view of a customer across products: who the person or business is, who they are related to (household, directors, signatories), which accounts they hold and in what role, and every contact with the bank. Case management sits on top of it: a complaint, dispute or service request is a case with an owner, a category, a clock and an outcome. For complaints the regulator sets the clock and the content of the outcome letter, and the counts are reported to it.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Financial Services Cloud | Salesforce | Retail, commercial and wealth banks | Yes, open object reference (script-rendered: a plain fetch returned HTTP 403, a browser read it) | Objects reached through the standard Salesforce APIs. Two generations: managed package objects named `FinServ__...__c`, and newer standard objects such as `FinancialAccount` (API version 61.0 and later). | [S1] to [S11] |
| Common Data Model: Banking Core Data Model (Dynamics 365, Dataverse) | Microsoft | Banks on Dynamics 365 | Yes, open entity definitions | Entity and attribute definitions, with Dataverse table names such as `msfsi_financialholding`. | [M1] [M2] |
| nCino | nCino | Commercial and retail lending, onboarding | Partly: the US mortgage API is public. Platform and consumer banking references need a login | The portal lists U.S. Mortgage API, Platform APIs, AI Platform, Consumer Banking APIs and E-Vault API. | [N1] |
| Respond | Aptean | Complaints teams in banks and insurers | No public API documentation found | Product pages only. Listing sites disagree on whether an API exists. | [C11] |
| Consumer Complaint Database API | CFPB (US) | Anyone: public data about complaints against financial firms | Yes, open: no key | REST/JSON at `https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/`. The response has the shape of a search index result. | [C5] [C6] [C7] |
| DISP complaint rules | FCA (UK) | Every UK regulated firm | Public rule text, not an API | Numbered rules such as DISP 1.6.2R. | [C1] [C2] [C3] [C4] |
| Complaints-handling guidelines JC 2018 35 | EBA, ESMA and EIOPA | EU firms | Public guidelines, not an API | Seven guidelines. | [C10] |

#### Shapes worth modelling

**Financial account (Salesforce).** Managed package object `FinServ__FinancialAccount__c`: `FinancialAccountNumber__c`, `Name`, `NickName__c`, `FinancialAccountType__c` (Checking, Savings, CD, Credit Card, Brokerage, Cash Management Account, IRA, Mutual Fund and others), `Status__c` (Open, Closed, On Hold, Pending), `Ownership__c` (Individual, Joint, Trust), `PrimaryOwner__c`, `JointOwner__c`, `Household__c`, `Balance__c`, `CurrentPostedBalance__c`, `AvailableCredit__c`, `AverageBalance__c`, `BalanceLastStatement__c`, `MinimumBalance__c`, `OpenDate__c`, `CloseDate__c`, `InterestRate__c`, `APY__c`, `AccruedInterest__c`, `AccrualFrequency__c` (Annual, Daily, Monthly, Quarterly), `OverDraftAllowed__c`, `OverdraftProtection__c`, `DailyWithdrawalLimit__c`, `LoanAmount__c`, `LoanTermMonths__c`, `PrincipalBalance__c`, `EscrowBalance__c`, `PaymentFrequency__c`, `StatementFrequency__c`, `TaxStatus__c`, `BranchCode__c`, `BranchName__c`, `HeldAway__c`, `FinancialAccountSource__c` (Integrator, Manual Entry, Pending), `SourceSystemId__c` [S1]. The newer standard object `FinancialAccount`: `FinancialAccountNumber`, `Type`, `Status` (Active, Closed, Delinquent, On Hold), `OpeningDate`, `ClosingDate`, `MaturityDate`, `RenewalDate`, `InterestRate`, `InterestType` (Fixed, Variable), `CreditLimit`, `PrincipalAmount`, `TotalOutstandingAmount`, `PaymentDueDate`, `Term`, `IsHeldAway`, `IsOverdraftAllowed`, `BankerId`, `BranchUnitId`, `ProductId`, `RelatedFinancialAccountId`, `SourceSystemIdentifier` [S9]. In both, the CRM copy points back to the system of record (`SourceSystemId__c`, `SourceSystemIdentifier`) and can describe an account held at another institution (`HeldAway__c`, `IsHeldAway`).

**Transactions as the CRM sees them.** `FinancialAccountTransaction`: `Amount`, `DebitCreditIndicator` (Credit, Debit), `TransactionDate`, `PostedDate`, `Status` (Booked, Pending), `Type`, `SubType`, `TransactionCode`, `TransactionIdentifier`, `FinancialAccountId`, `SourceSystemIdentifier` [S10].

**Parties and roles.** `FinServ__FinancialAccountRole__c`: `FinancialAccount__c`, `RelatedAccount__c`, `RelatedContact__c`, `Role__c` (Primary Owner, Joint Owner, Beneficiary, Authorized Signer, Power of Attorney, Trustee, Custodian, Guardian, Grantor, Beneficial Owner and more), `Active__c`, `StartDate__c`, `EndDate__c` [S2]. Standard object `FinancialAccountParty`: `FinancialAccountId`, `AccountId`, `ContactId`, `Role` (Owner, Beneficiary and others), `IsRoleActive`, `RoleStartDate`, `RoleEndDate` [S11].

**Households and business hierarchies.** A household is an account record. A person joins it through `AccountContactRelation`, with `Primary__c`, `PrimaryGroup__c`, `IncludeInGroup__c` and `Rollups__c` (All, Tasks, Events, Financial Accounts, Assets and Liabilities, Financial Goals), which says what rolls up to the household. For businesses the same object carries `IsShareholder`, `ShareholderHierarchyRole` (Domestic Ultimate Owner, Immediate Shareholder, Intermediate Shareholder, Ultimate Beneficial Owner), `TotalSharePercent` and `DecisionMakingAuthorityType` (Authorized Signatory, Board Member, Senior Managing Official) [S5].

**Holdings and goals.** `FinancialHolding`: `FinancialAccount__c`, `Securities__c`, `Symbol__c`, `Shares__c`, `Price__c`, `PurchasePrice__c`, `MarketValue__c`, `GainLoss__c`, `PercentChange__c`, `AssetClass__c` (Equities, Fixed Income, Cash Equivalents, Alternative Investments), `AssetCategory__c` [S3]. `FinancialGoal`: `TargetValue__c`, `TargetDate__c`, `ActualValue__c`, `InitialValue__c`, `CompletionDate__c`, `Status__c` (Not Started, In Progress, Completed), `Type__c` (Education, Home Purchase, Retirement, Other), `PrimaryOwner__c`, `Household__c` [S4].

**Interactions.** `Interaction` (API 51.0 and later): `AccountId`, `StartTime`, `EndTime`, `InteractionType` (Conference, Email, In Person, Phone Call), `Description`, `LocationId`, `ReferenceIdentifier`, `RelatedRecordId` [S7]. `InteractionSummary`: `InteractionId`, `AccountId`, `MeetingNotes`, `NextSteps`, `ConfidentialityType` (Confidential, Public), `InteractionPurpose` (Deal Execution, Meet and Greet, Quarterly Check-In), `Status` (Draft, Published) [S8].

**Other standard objects listed.** `FinancialAccountBalance`, `FinancialAccountFee`, `FinancialAccountStatement`, `FundTransferRequest`, `Dispute`, `DisputeItem`, `DisputeItemChargeback`, `IssuedCard`, `PaymentMandate`, `PaymentRequest`, `Banker`, `BranchUnit`, `BranchUnitCustomer`, `ApplicationForm`, `Applicant`, `LoanApplicant`, `IdentityDocument`, `PartyIdentityVerification`, `PartyScreeningSummary`, `PartyProfile`, `PartyProfileRisk`, `InteractionAttendee`, `PersonLifeEvent`, `FinancialPlan` [S6].

**Microsoft's model.** Entities: `Bank`, `Branch`, `Contact`, `Account`, `CustomerFinancialHolding`, `FinancialHolding`, `FHAccount`, `FHSaving`, `FHLoan`, `FHLineOfCredit`, `FHInvestment`, `FinancialHoldingInstrument`, `FICard`, `FIDirectDebit`, `FIStandingOrder`, `FIOverdraft`, `FIPosition`, `FinancialGoal`, `Group` (households), `GroupMember`, `GroupFinancialHolding`, `LifeEvent`, `Relationship` [M1]. `FinancialHolding` (Dataverse table `msfsi_financialholding`): `financialholdingId`, `statecode` (Active 0, Inactive 1), `statuscode`, `accountingClassification` (Asset 1, Liability 2), `financialHoldingCategory` (Lines of credit 104800000, Loans 104800001, Investments 104800002, Long-term savings 104800003, Accounts), `financialHoldingCode`, `details` with `detailsType` (a lookup to the subtype table), `integrationKey`, `validFrom` [M2]. Both vendors model one generic holding with a type-specific extension, a many to many link between customers and holdings that carries a role, and a household group that holdings roll up to.

**Complaint stages and time limits (UK, FCA DISP).**

| Stage | Time limit and content | Rule |
|---|---|---|
| Receipt | Acknowledge promptly in writing and keep the complainant informed of progress | DISP 1.6.1R [C1] |
| Early resolution | If the complaint is resolved by close of business on the third business day after the day it was received, the eight week rules do not apply. Resolved means the complainant has indicated acceptance, not necessarily in writing. The firm must promptly send a summary resolution communication: it says the complaint is considered resolved, explains the right to go to the ombudsman, and says whether the firm waives the time limits | DISP 1.5.1R, 1.5.2AR, 1.5.4R [C2] |
| Final response | By the end of eight weeks, one of two letters. A final response: accept the complaint and offer redress, or offer redress without accepting it, or reject it with reasons. Each form encloses the ombudsman's leaflet, gives its website, says the complainant may now refer the complaint, and says whether the firm waives the time limits. Or a written response that explains why the firm cannot yet give a final response and says the complainant may now refer the complaint | DISP 1.6.2R [C1] |
| Payment and e-money complaints | Final response by the end of 15 business days. In exceptional circumstances, a holding response by day 15 and the final response by the end of 35 business days | DISP 1.6.2AR [C1] |
| Referral to the Financial Ombudsman Service | Possible only after the final response or the summary resolution communication, or once eight weeks (15 or 35 business days for payment complaints) have passed. Too late if more than six months after the final response, or more than six years after the event or (if later) three years after the complainant became aware, with exceptions | DISP 2.8.1R, 2.8.2R [C3] [C4] |

The FCA expects almost all complaints to be dealt with inside eight weeks (DISP 1.6.7G) [C1].

**US complaint record (CFPB).** Fields: `complaint_id`, `date_received`, `date_sent_to_company`, `product`, `sub_product`, `issue`, `sub_issue`, `company`, `company_response`, `company_public_response`, `timely`, `submitted_via`, `state`, `zip_code`, `tags` [C6] [C7]. Values seen in live data [C6]:

- `company_response`: "Closed with explanation", "Closed with monetary relief", "Closed with non-monetary relief", "In progress", "Untimely response", and in older records "Closed", "Closed with relief", "Closed without relief".
- `submitted_via`: "Web", "Referral", "Phone", "Postal mail", "Fax", "Email". `timely`: "Yes", "No". `tags`: for example "Older American", "Servicemember" [C7].
- `product`: includes "Checking or savings account", "Credit card", "Mortgage", "Debt collection", "Money transfer, virtual currency, or money service", "Vehicle loan or lease", "Student loan", "Payday loan, title loan, personal loan, or advance loan", "Prepaid card", "Credit reporting or other personal consumer reports".

The company process: respond within 15 calendar days; if that response is not final, up to 60 calendar days for the final one. The complaint is published after the company responds or after 15 calendar days, whichever comes first, and the company may pick a public response from a set list [C8] [C9]. The ZIP code is shortened for privacy [C7].

**CFPB API shape.** `GET /` (search), `GET /{complaintId}`, `GET /_suggest_company`, `GET /_suggest_zip`. Parameters: `search_term`, `field`, `frm`, `size`, `sort` (`relevance_desc`, `relevance_asc`, `created_date_desc`, `created_date_asc`), `format`, `no_aggs`, `no_highlight`, `search_after`, and the filters `company`, `product`, `issue`, `state`, `zip_code`, `tags`, `timely`, `submitted_via`, `company_response`, `company_public_response`, `date_received_min`, `date_received_max`, `company_received_min`, `company_received_max` [C5]. The response keeps the search index envelope: `took`, `timed_out`, `_shards`, `hits`, `aggregations` [C6].

**EU.** The joint guidelines set seven duties: 1 complaints management policy, 2 complaints management function, 3 registration, 4 reporting, 5 internal follow-up of complaints handling, 6 provision of information, 7 procedures for responding to complaints. Guideline 7 asks for a response without unnecessary delay or within the national time limit, and for the complainant to be kept informed. The text read sets no EU-wide number of days [C10].

**A complaint case record.** Suggested fields, *general knowledge, unverified* except where they repeat the rules above: received date and channel, product and issue category, which clock applies (eight weeks, or 15 and 35 business days), acknowledgement date, summary resolution date, final response date and outcome (upheld, partly upheld, rejected), redress amount, the ombudsman referral deadline (final response date plus six months) and ombudsman status.

**Confidence: high** for the Salesforce and Microsoft object fields (reference pages read), the FCA time limits (rule text read at the version in force on 16 December 2026) and the CFPB fields and values (specification read and one live call made). **Medium** for the EU guidelines (headings and guideline 7 read). **Low** for Aptean Respond and for nCino's platform APIs: not verifiable. The FCA complaints return form could not be read (HTTP 404).

---

### 6. IT service management and operational resilience

**What it does.** The IT service management system is the bank's record of what is broken and what is being changed. An incident is an unplanned interruption, ranked by impact and urgency and worked until service is restored. A change request is a planned alteration to a production system that passes assessment and approval before a scheduled window. An on-call tool pages the right engineer. For a bank this record also feeds the regulator: major incidents must be classified and reported to a fixed timetable.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| ServiceNow (Table API, IT Service Management) | ServiceNow | Most large banks | Yes, open docs | REST/JSON: `/api/now/table/{tableName}` and `/api/now/table/{tableName}/{sys_id}`. One generic API over every table (incident, change request and the rest). | [SN1] [SN2] [SN3] [SN4] |
| PagerDuty | PagerDuty | Engineering and operations teams, on-call | Yes, open docs | REST/JSON at `api.pagerduty.com`: incidents, services, escalation policies, schedules, on-calls, priorities, change events, webhooks. | [PD1] [PD2] [PD3] [PD4] [PD5] |
| Major incident reporting under DORA | EU (delegated regulations 2024/1772 and 2025/301) | EU banks and their supervisors | Public law, not an API | Classification criteria, and three reports with deadlines. | [D1] [D2] |
| Operational resilience rules | FCA and PRA (UK) | UK banks | Public rules and guidance, not an API | Important business services, impact tolerances, mapping, testing, self-assessment. | [UK1] [UK2] |

#### Shapes worth modelling

**Table API (ServiceNow).** `GET /api/now/table/{tableName}` lists. `POST` creates and returns 201 with a `Location` header. `GET`, `PUT`, `PATCH` and `DELETE` work on `/api/now/table/{tableName}/{sys_id}` (delete returns 204). Query parameters: `sysparm_query` (an encoded query: operators `=`, `!=`, `LIKE`, `STARTSWITH`, `ENDSWITH`, conditions joined with `^` or `^OR`, ordering with `ORDERBY` and `ORDERBYDESC`), `sysparm_limit` (default 10000), `sysparm_offset` (default 0), `sysparm_fields`, `sysparm_display_value` (`true`, `false`, `all`), `sysparm_exclude_reference_link`, `sysparm_suppress_pagination_header`, `sysparm_view`, `sysparm_no_count`, `sysparm_input_display_value`. Paging is in response headers: `Link` with `rel` values `first`, `prev`, `next`, `last`, and `X-Total-Count`. A request header `X-no-response-body` suppresses the body. The version in the path is optional (`/api/now/v2/table/...`): version 1 returned 404 for an empty result, version 2 returns 200 with an empty array [SN1]. Every record is addressed by a `sys_id`, and a choice field has a stored value and a display label, which is what `sysparm_display_value` selects [SN1].

**Incident states.** New, In Progress, On Hold, Resolved, Closed, Canceled. On Hold needs a reason: Awaiting Caller, Awaiting Change, Awaiting Problem, Awaiting Vendor. An update from the caller returns the incident to In Progress. A resolved incident closes automatically after a set time [SN4]. The numeric state values (1, 2, 3, 6, 7, 8) and the field names of the incident table (number, short description, caller, assignment group) are *general knowledge, unverified*: they were not on the pages read.

**Priority from impact and urgency** [SN3]:

| Impact | Urgency 1 - High | Urgency 2 - Medium | Urgency 3 - Low |
|---|---|---|---|
| 1 - High | 1 - Critical | 2 - High | 3 - Moderate |
| 2 - Medium | 2 - High | 3 - Moderate | 4 - Low |
| 3 - Low | 3 - Moderate | 4 - Low | 4 - Low |

A fifth priority, `5 - Planning`, exists but the matrix never produces it [SN3].

**Change states and types** [SN2]:

| State | Stored value | Who skips it |
|---|---|---|
| New | -5 | none |
| Assess | -4 | standard and emergency changes |
| Authorize | -3 | standard changes (they are pre-authorised) |
| Scheduled | -2 | none |
| Implement | -1 | none |
| Review | 0 | none |
| Closed | 3 | none |
| Canceled | 4 | reachable from any state before Closed, except Review |

Normal changes pass through every state. Emergency changes skip Assess but must still be authorised [SN2].

**PagerDuty conventions.** Every request needs an `Authorization` header. `Accept` can select an API version. `Content-Type: application/json` is required on POST and PUT. A `From` header carries the email address of the acting user when an incident is created. Bodies are JSON only [PD5]. Classic paging: `limit` (default 25, at most 100) and `offset`, with `more` (true or false) and `total` (null unless `total=true` is sent) in the response. `offset` plus `limit` cannot go past 10,000 (400 if it does). Newer endpoints such as `/audit/records` take `cursor` and return `next_cursor`, null at the end [PD3]. Error body: `error` with `message`, a numeric `code` and an `errors` array of strings. Codes include 1001 "Incident Already Resolved", 1002 "Incident Already Acknowledged", 1004 "Invalid ID Provided", 2001 "Invalid Input Provided", 2003 "Missing Arguments", 2006 "Authentication failed", 2020 "Rate Limit Exceeded", 2100 "Not Found", 5001 "Incident Not Found". HTTP statuses: 200, 201, 204, 400, 401, 402 (the account lacks the feature), 403, 404, 408, 429, 500 [PD4]. Resources: Incidents, Services, Escalation Policies, Schedules, On-Calls, Users, Teams, Log Entries, Priorities, Incident Types, Incident Workflows, Maintenance Windows, Change Events, Webhooks, Status Pages, Business Services, Service Dependencies, Audit [PD1]. The incident status list (triggered, acknowledged, resolved) and the urgency values (high, low) are *general knowledge, unverified*: the error codes confirm only that acknowledging and resolving exist.

**Major incident classification (EU, Delegated Regulation 2024/1772)** [D2]:

- Criteria and thresholds: clients, counterparts and transactions (more than 10 percent of the clients using the service, or more than 100,000 clients; more than 30 percent of counterparts; more than 10 percent of the daily average number or value of transactions); reputational impact; duration longer than 24 hours, or downtime longer than 2 hours for a service that supports critical or important functions; two or more Member States affected; data losses; critical services affected; economic impact above EUR 100,000.
- An incident is major when critical services are affected and either there was a successful malicious unauthorised access that may lead to data loss, or two or more of the other thresholds are met (Article 8(1)).
- Incidents are recurring when they happen at least twice within 6 months with the same apparent root cause (Article 8(2)).

**Reporting deadlines (EU, Delegated Regulation 2025/301)** [D1]:

| Report | Deadline | Content |
|---|---|---|
| Initial notification | Within 4 hours of classifying the incident as major, and no later than 24 hours after becoming aware of it | Reference code, detection time, description, criteria met, Member States affected, origin, whether the continuity plan was activated (Article 2) |
| Intermediate report | Within 72 hours of the initial notification | Occurrence and recovery times, incident type, threats and techniques, affected functions, financial impact on clients, temporary measures (Article 3) |
| Final report | No later than one month after the latest intermediate report | Root causes, resolution times, costs and losses (Article 4) |

When a deadline falls on a weekend or bank holiday, the report may follow by noon of the next working day. That relief does not apply to credit institutions for the initial and intermediate reports (Article 5(4) and 5(5)) [D1]. So an incident record in a bank needs three more timestamps than a plain ticket: when the bank became aware, when it classified the incident as major, and when each report went out.

**UK.** A firm must identify its important business services, set an impact tolerance for each (mostly a maximum time), map the people, systems and third parties that deliver it, test against severe but plausible scenarios, and keep a self-assessment approved by the board (SYSC 15A). The transition period ended on 31 March 2025. Recovery time objectives should sit inside the tolerance [UK1]. The PRA's equivalent is supervisory statement SS1/21 [UK2, search result only].

**Confidence: high** for ServiceNow (four reference pages), PagerDuty's conventions and the two EU regulations (legal text read). **Medium** for the UK rules (one FCA page). The incident table's field names, ServiceNow's numeric incident states and PagerDuty's incident statuses were not on the pages read.

---

### 7. Documents and correspondence

**What it does.** A bank produces and keeps a large volume of documents: account statements, letters and notices that rules require, onboarding forms, signed agreements and scanned identity documents. Three kinds of system are involved: a composition system that merges data into templates and produces print, PDF, email and secure message output; a document store that keeps each item with index fields and a retention period; and an e-signature service for agreements. No source was read for this section. Everything in it is *general knowledge, unverified*, except the cross-references that carry a tag from another section.

| Product | Vendor | Who typically uses it | Public API? | What the API looks like | Sources |
|---|---|---|---|---|---|
| Exstream; Inspire; SmartCOMM (customer communications) | OpenText; Quadient; Smart Communications | Banks and insurers, for statements and letters | Not checked; not verified | Not read. | none |
| FileNet; Documentum; OnBase (document stores) | IBM; OpenText; Hyland | Large banks, for archives and case files | Not checked; not verified | Not read. | none |
| eSignature; Acrobat Sign | DocuSign; Adobe | Account opening and lending | Not checked; not verified | Not read. | none |
| E-Vault API | nCino | Lenders on nCino | Listed on the vendor portal; reference not read | Only the name appears on the portal page. | [N1] |

#### Shapes worth modelling

**What the sources read for other sections add.**

- Complaint letters have required content and deadlines: a prompt written acknowledgement, a summary resolution communication, and a final response that encloses the ombudsman's leaflet and states the right to refer [C1] [C2]. A letter record therefore needs a type, the case it belongs to, the date sent and the deadline it met.
- The statement already exists as data. camt.053 and MT940 carry a statement or sequence number, opening and closing balances, and the entries between them [R2] [R5] [R6]. A paper or PDF statement can be modelled as a rendering of that same statement record.
- Salesforce lists `FinancialAccountStatement` and `IdentityDocument` among its standard objects. Their fields were not read [S6].
- A rule change can force new documents: UK firms had to update depositor disclosure material for the new protection limit by 31 May 2026 [RR9].

**Suggested record shapes** (*general knowledge, unverified*):

- Document: id, type (statement, letter, notice, agreement, identity document), customer and account links, template id and version, created date, storage reference, retention date.
- Delivery: channel (post, email, secure message, in-app), status (queued, sent, delivered, bounced, returned mail), timestamps, and the customer's paperless consent with its date.
- Signature request: status (created, sent, viewed, signed, completed, declined, voided, expired), the signers in order, and the signed copy stored as a document.

**Confidence: low.** No source was read for this section. Only the four tagged cross-references are verified.

---

### Source list

Rows whose Sources column says "none" had no source: nothing was found or read for them. "PDF text extracted" means the PDF was fetched and its text read with a text extraction tool.

**General ledger and finance**
- [GL1] https://docs.oracle.com/en/cloud/saas/financials/25d/farfa/op-ledgerbalances-get.html : opened
- [GL2] https://docs.oracle.com/en/cloud/saas/financials/25d/farfa/api-journal-batches.html , https://docs.oracle.com/en/cloud/saas/financials/25d/farfa/op-journalbatches-get.html : opened
- [GL3] https://userapps.support.sap.com/sap/support/knowledge/en/2870954 : opened
- [GL4] https://community.sap.com/t5/enterprise-resource-planning-blog-posts-by-sap/user-guide-for-journal-entry-post-api-on-s-4-hana-cloud/ba-p/13424193 : search result only (fetch refused, HTTP 403). api.sap.com was not opened
- [GL5] https://community.workday.com/sites/default/files/file-hosting/productionapi/Financial_Management/v44.0/Submit_Accounting_Journal.html : opened
- [GL6] https://doc.workday.com/admin-guide/en-us/financial-management/optimize-financial-management-performance/reference--tenant-configuration-guidelines-for-jou.html , https://doc.workday.com/workday-education/en-us/course-manuals/financial-accounting-for-administrators/accounting-journals.html : search result only
- [GL7] https://docs.mambu.com/docs/journal-entries/ : opened
- [GL8] https://docs.mambu.com/docs/linking-products-to-accounting/ : opened
- [GL9] https://docs.mambu.com/docs/cash-vs-accruals-accounting/ : opened
- [GL10] https://docs.mambu.com/api/api-v2/gljournalentries/get-all/ : opened (the schema pages could not be read; the `:search` form is from a search result)
- [GL11] https://docs.oracle.com/cd/E64763_01/html/AEOD/Oper_02_A.htm : opened

**Reconciliation and statement formats**
- [R1] https://bankrec.westpac.com.au/docs/statements/mt940 : opened
- [R2] https://assets.ing.com/m/4dac40a51dd3ec00/original/ING-Format-Description-Structured-MT940-MT942-1.pdf : opened (PDF text extracted)
- [R3] https://docs.oracle.com/en/applications/jd-edwards/financials/9.2/eoaga/block-4.html : opened
- [R4] https://bankrec.westpac.com.au/docs/statements/iso/cash-management : opened
- [R5] https://docs.mambupayments.com/docs/camt053-xsd-business-logic (reached by redirect from https://docs.numeral.io/docs/camt053-xsd-business-logic) : opened. The note on version `.02` against `.08` status is from a search summary
- [R6] https://www.six-group.com/dam/download/banking-services/standardization/sps/ig-cash-management-v2.0.2-en.pdf : opened (PDF text extracted)
- [R7] https://www.eastwestbank.com/content/dam/ewb-dotcom/docs/business-training-center/BAI2_Reporting_Reference_Guide.pdf : opened (PDF text extracted)
- [R8] https://bankrec.westpac.com.au/docs/statements/bai2/ : opened
- [R9] https://docs.oracle.com/cd/E88855_01/html/RE/RE03_Ruledf.htm : opened
- [R10] https://docs.oracle.com/en/industries/financial-services/banking-accounts/14.8.2.0.0/obanu/nostro-reconciliation-overview.html : opened
- [R11] https://developer.trintech.com/ , https://developer.trintech.com/doc/cadency-match-transaction-api.yaml : opened
- [R12] https://apis.io/providers/blackline/ : opened (third-party directory). https://developer.blackline.com/ : not read (the fetch returned an empty page)
- [R13] https://apis.io/providers/duco/ , https://www.apitracker.io/a/du-co : search result only
- [R14] https://smart.stream/?p=21236 : search result only
- [R15] https://www.fisglobal.com/products/fis-data-integrity-manager : search result only
- [R16] https://www.iso20022.org/catalogue-messages/additional-content-messages/external-code-sets : search result only (fetch refused, HTTP 403). https://assets.ing.com/m/3235595966a614f9/original/Codification-Annex-ING-update-2026-03-02.pdf : search result only
- [R17] https://www.fdic.gov/resources/supervision-and-examinations/examination-policies-manual/section4-2.pdf : opened (PDF text extracted)

**Treasury and liquidity**
- [T1] https://developer.kyriba.com/static/llm/skills/kyriba-catalog/SKILL.md : opened
- [T2] https://developer.kyriba.com/static/llm/skills/bank-statement-balances/SKILL.md : opened
- [T3] https://developer.kyriba.com/static/llm/skills/cash-flows/SKILL.md : opened
- [T4] https://developer.kyriba.com/static/llm/skills/cash-balances/SKILL.md : search result only
- [T5] https://www.murex.com/en/mx3-apis , https://apis.io/providers/murex/ : search result only
- [T6] https://www.finastra.com/sites/default/files/file/2023-03/factsheet-kondor.pdf : search result only
- [B1] https://www.bis.org/basel_framework/chapter/LCR/20.htm?inforce=20191215&published=20191215 : opened
- [B2] https://www.bis.org/basel_framework/chapter/LCR/30.htm?inforce=20191215&published=20191215 : opened
- [B3] https://www.bis.org/basel_framework/chapter/LCR/40.htm?inforce=20191215&published=20191215 : opened
- [B4] https://www.bis.org/basel_framework/chapter/NSF/20.htm?inforce=20191215&published=20191215 : opened
- [B5] https://www.bis.org/basel_framework/chapter/SRP/31.htm?inforce=20191215&published=20191215 : opened (in part)

**Regulatory reporting and deposit guarantee**
- [RR1] https://www.eba.europa.eu/risk-and-data-analysis/reporting-frameworks/reporting-framework-40 : opened
- [RR2] https://www.eba.europa.eu/node/19029 , https://www.dnb.nl/en/login/dlr/supervisory-reports/banks/news-and-messages/news/2025/2025-12-19-additional-information-on-new-eba-reporting-framework-4-2-and-transition-from-xbrl-xml-to-xbrl-csv : search result only
- [RR3] https://cdr.ffiec.gov/Public/HelpFiles/PWSInfo.htm : opened
- [RR4] https://cdr.ffiec.gov/Public/Files/SIS611_-_Retrieve_Public_Data_via_Web_Service.pdf : opened (PDF text extracted)
- [RR5] https://www.federalreserve.gov/apps/reportingforms/Report/Index/FR_Y-9C : opened
- [RR6] https://www.bankofengland.co.uk/prudential-regulation/regulatory-reporting/regulatory-reporting-banking-sector : opened
- [RR7] https://www.prarulebook.co.uk/pra-rules/depositor-protection/12-single-customer-view-requirements/22-12-2023?p=1 : opened
- [RR8] https://www.fscs.org.uk/globalassets/pdfs/scv-guide---jan-2021.pdf : opened (PDF text extracted)
- [RR9] https://www.bankofengland.co.uk/prudential-regulation/publication/2025/november/depositor-protection-policy-statement : opened
- [RR10] https://www.law.cornell.edu/cfr/text/12/appendix-B_to_part_370 : opened
- [RR11] https://www.fdic.gov/banker-resource-center/12-cfr-part-370-recordkeeping-timely-deposit-insurance-determination : opened
- [RR12] https://www.bis.org/publications/201301-guidelines-principles-effective-risk-data-aggregation-and-risk-reporting.pdf : opened (PDF text extracted)
- [RR13] https://axiomsl.education.nasdaq.com/catalog/index/cat:87 : search result only. Nothing was found for Regnology or OneSumX

**Complaints**
- [C1] https://handbook.fca.org.uk/handbook/disp1/disp1s6 : opened in a browser (a plain fetch returned only the page title)
- [C2] https://handbook.fca.org.uk/handbook/disp1/disp1s5 : opened in a browser
- [C3] https://handbook.fca.org.uk/handbook/disp2/disp2s8 : opened in a browser
- [C4] https://financial-ombudsman.org.uk/businesses/resolving-complaint : opened
- [C5] https://raw.githubusercontent.com/cfpb/ccdb5-api/main/swagger-config.yaml : opened
- [C6] https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/?size=1 : opened (one live call)
- [C7] https://cfpb.github.io/api/ccdb/fields.html : opened
- [C8] https://www.consumerfinance.gov/compliance/consumer-complaint-program/company-process/ : opened
- [C9] https://www.consumerfinance.gov/complaint/data-use/ : opened
- [C10] https://www.eba.europa.eu/sites/default/files/documents/10180/2298559/b71d60e8-1ee2-4baa-844d-26760f11c80d/Extension%20of%20the%20Joint%20Committee%20Guidelines%20on%20complaints-handling%20%28JC%202018%2035%29.pdf : opened (PDF text extracted; headings and guideline 7 read)
- [C11] https://www.aptean.com/en-AU/solutions/complaints-and-case-management/products/aptean-respond , https://softwarefinder.com/customer-service-software/aptean-respond : search result only
- No tag: https://www.fca.org.uk/firms/complaints-data/complaints-return-form : not read (HTTP 404)

**Customer relationship** (Salesforce base: https://developer.salesforce.com/docs/industries/fsc-dev-guide/guide/ ; every page opened in a browser, because a plain fetch was refused with HTTP 403)
- [S1] sforce-api-objects-financialaccount.html : opened
- [S2] sforce-api-objects-financialaccountrole.html : opened
- [S3] sforce-api-objects-financialholding.html : opened
- [S4] sforce-api-objects-financialgoal.html : opened
- [S5] sforce-api-objects-accountcontactrelation.html : opened
- [S6] fsc-standard-objects-parent.html : opened
- [S7] sforce-api-objects-interaction.html : opened
- [S8] sforce-api-objects-interactionsummary.html : opened
- [S9] fsc-sforce-api-objects-financialaccount.html : opened
- [S10] fsc-sforce-api-objects-financialaccounttransaction.html : opened
- [S11] fsc-sforce-api-objects-financialaccountparty.html : opened
- [M1] https://learn.microsoft.com/en-us/common-data-model/schema/core/industrycommon/financialservices/bankingcoredatamodel/overview : opened
- [M2] https://learn.microsoft.com/en-us/common-data-model/schema/core/industrycommon/financialservices/bankingcoredatamodel/financialholding : opened
- [N1] https://developer.ncino.com/ : opened. https://developer.ncinomortgage.com/mortgage , https://apis.io/providers/ncino/ : search result only

**IT service management and resilience**
- [SN1] https://www.servicenow.com/docs/r/api-reference/rest-apis/c_TableAPI.html : opened
- [SN2] https://www.servicenow.com/docs/r/it-service-management/change-management/c_ChangeStateModel.html : opened
- [SN3] https://www.servicenow.com/docs/r/it-service-management/incident-management/def-prio-lookup-rules.html : opened
- [SN4] https://www.servicenow.com/docs/r/it-service-management/incident-management/c_IncidentManagementStateModel.html : opened
- [PD1] https://docs.pagerduty.com/developer/api/reference/rest : opened
- [PD2] https://docs.pagerduty.com/llms.txt : opened (index of the pages below)
- [PD3] https://docs.pagerduty.com/developer/pagination.md : opened
- [PD4] https://docs.pagerduty.com/developer/errors.md : opened
- [PD5] https://docs.pagerduty.com/developer/rest-api-overview.md : opened
- [D1] https://eur-lex.europa.eu/eli/reg_del/2025/301/oj/eng : opened
- [D2] https://eur-lex.europa.eu/eli/reg_del/2024/1772/oj/eng : opened
- [UK1] https://www.fca.org.uk/firms/operational-resilience/insights-observations : opened
- [UK2] https://prarulebook.co.uk/guidance/supervisory-statements/ss01-21---operational-resilience-impact-tolerances-for-important-business-services/4-actions-to-remain-within-impact-tolerance/31-03-2022?p=1 : search result only

**Documents and correspondence**
- No source was read. Section 7 reuses [C1], [C2], [R2], [R5], [R6], [S6], [RR9] and [N1] from the groups above.

# Part 2: the simulator compared with the research

This part sets the research beside the simulated bank, system by system. A gap marked **Covered** is one the simulator plays; Part 3 says how far. Every other gap is open.

## What the simulator already does well

- Each system has its own OpenAPI document and its own MCP address, as a real bank keeps its core, its card system, its payment system and its financial crime systems apart.
- Reads, drafts and changes are told apart. A draft changes nothing, and a change that the records do not allow is refused with status 409 and the figures.
- Payments already look like payments. A payment holds a timeline and the ISO 20022 messages that carried it (a credit transfer, a status report with its four-letter code, a return with its reason code). Held payments wait in a repair queue, a sent payment can be recalled, and an IBAN check and a bank directory stand beside them.
- The financial crime systems are close to real practice: screening alerts with a match score and the matched fields against a watchlist, monitoring alerts raised by numbered rules, cases with narratives, fraud cases with rules and devices. The monitoring system cannot file a report, on purpose.
- Onboarding holds applications with their documents, the bank's requirements, the shares along a company's ownership chain and periodic reviews.
- The data holds planted cases with right answers, records that differ between systems on purpose, and a way to say what a run changed and to put one system back.

## The gaps, system by system

### Core banking: accounts, products and balances

- **Covered: balances by type.** Every open core and every open banking standard gives an account several balances at once: booked, available, held or blocked, and the overdraft. The core system's account holds one `balance`. The `deposits` system gives the booked balance, the amount held with the holds that make it up, the arranged overdraft and the available balance, with the sum written out.
- **Covered: holds.** In the open cores a hold is its own record with an amount, a reason, an expiry date and a state, apart from a block on the whole account. The `deposits` system holds card authorisation holds, a cheque hold and a hold under a legal order, each with its expiry and its state.
- **Covered: products as records.** In the open cores the product is its own resource and the account points at it: the fee, the interest rate by tier, the notice period and the overdraft terms sit on the product. The core system's account names its product in words. The `deposits` system holds the five products with their terms.
- **Covered: standing orders and direct debits.** The open banking standards list standing orders and direct debits as resources of an account, and the direct debit schemes give a mandate a life of its own and give the payer a refund right. The `deposits` system holds standing orders with each payment made, mandates with each collection, and refund claims.
- **Covered: a statement and the interest of a period.** A statement for a month with its opening and closing balance, and interest worked out day by day from the tiers of the product.
- **Differs: account states.** Every account of the simulator is `open`. The open cores hold a life (applied for, approved, active, dormant, locked, matured, closed) and, apart from it, restrictions such as no debits or no credits.
- **Missing: dormancy and closure.** No account goes inactive or dormant after a time without activity, none is closed, and no balance is handed over as unclaimed.
- **Differs: one holder for each account.** The open sources give an account its parties with a role each (owner, joint holder, signatory) and a way of operating it (singly or jointly). The simulator's account has one customer.
- Close to real practice: a customer is a person or a company, an account has an IBAN and a bank code, and every entry on an account is a dated record with a type.

### Open banking

- **Missing entirely.** No consent, no third party, no account information or payment initiation as a licensed third party would call it. The agents built on the simulator work inside the bank, so this ranks low.

### Confirmation of payee

- **Missing.** The payments system checks an IBAN and looks up a bank in a directory. It does not check the name of the payee against the name on the account, and a payment holds no result of such a check.

### Payments

- Close to real practice: the message types, the status report on a payment, the reason code on a return, the repair queue, recalls and investigations.
- **Differs: few outcomes.** The status reports of the simulator say settled or pending, and two payments were returned. The standards give a status at each step (received, accepted, settled, rejected) and a reason code for every rejection, return and recall answer.
- **Missing: instant payments and bulk files.** Every payment of the simulator is a single credit transfer.
- **Covered in part: direct debits.** The `deposits` system holds mandates, collections, a refused collection and refund claims as records. The messages of a direct debit (the collection, the return, the refund and their reason codes) are not held.

### Cards

- **Covered: authorisation and clearing as separate records.** In the open card processors an authorisation puts a hold on the account, and the clearing record that follows posts the payment and names the authorisation. An authorisation can also expire, be reversed or be declined. The cards system holds posted card payments only. The `processing` system holds the authorisations and how each one cleared.
- **Covered: the life of a chargeback.** The card schemes give a dispute stages (the chargeback, the merchant's second presentment, pre-arbitration, arbitration), a time limit for each side at each stage, and evidence. A dispute of the cards system has one status. The `processing` system holds chargebacks with their stage, the scheme's rules, each time limit worked out, the merchant's evidence and the bank's answer.
- **Differs: card states.** `active` and `blocked` in the simulator. Real systems also hold a card that is not yet activated, suspended for a time, reported lost or stolen, expired or closed.
- **Missing: card controls and tokens.** No spending limits by channel, no merchant category blocks, no wallet tokens.
- **Missing: credit cards.** Every card is a debit card, so there is no statement balance, no minimum payment and no interest on a card.

### Lending

- Close to real practice: applications with their documents, a credit policy, ratios worked out from the figures, a credit memo, and approved terms set against the signed documents.
- **Covered: loan servicing.** In the open cores a loan has a repayment schedule of instalments, each repayment is split into interest and principal, arrears are measured in days past due, a settlement figure can be asked for on any day, and a payment arrangement changes what is due. The lending system ends at the approved loan. The `loans` system holds the instalments and repayments of each loan, the arrears on any day, the settlement figure, agreed arrangements and receipts that reached the bank without a loan.
- **Missing: changes to a loan in its life.** A change of rate, penalty interest and fees on arrears, a restructure, a write-off, and the paying out of a loan.
- **Missing: credit data.** No credit bureau record of a customer and no staging of a loan for expected credit loss.

### Collections

- Close to real practice in one respect: call transcripts, conduct rules and promises to pay.
- **Covered in part: payment arrangements.** An agreed arrangement is a record of the `loans` system, and a new one can be saved as a draft. The life of an arrangement after it is agreed (kept, broken, ended) is not played.
- **Missing: treatments.** No queue of accounts in arrears, no strategy that sets the next step by days past due, no letters.

### Onboarding and know your customer

- Close to real practice: what is asked of an applicant, the ownership chain of a company, and a periodic review against fresh documents.
- **Missing: the results of outside checks.** Real onboarding calls an identity check, a document check and a company registry, and each returns a result with a status and reasons. The simulator holds the documents and no check results.

### Screening

- Close to real practice: an alert has a match score and the matched fields, an entry of a watchlist, a recommendation and a closure with a decision.
- **Differs:** real screening tools name the list a match came from, hold a match status for each hit apart from the status of the alert, and screen the whole book again when a list changes.

### Transaction monitoring

- Close to real practice: alerts by rule, the sums of an alert's transactions, cases and narratives.
- **Missing: the report as a record.** The formats of a suspicious activity report are public. The simulator stops at the case narrative and cannot file, which is kept on purpose; a report as a draft record is open.

### Fraud

- Close to real practice: cases raised by rules, the devices on a profile, the figures of a case and a decision.
- **Differs:** real tools give one score with reason codes; the simulator gives the rule that raised the case and the measures.
- **Missing: scams on payments the customer made.** No claim by a customer who was tricked into paying, and no reimbursement decision.

### Reconciliation

- Close to real practice: ledger entries and statement entries, matching rules, breaks, proposals and postings.
- **Missing: the statement as a file.** Real statements arrive in a standard format with an opening and a closing balance and a code on each entry. The simulator holds the entries only.

### General ledger and finance

- Partly there: a finance warehouse with a general ledger and management accounts by month, read with SQL.
- **Covered: the ledger at the level of a posting.** In a real bank a journal stands behind every entry on a customer's account, and control accounts of the ledger are set each day against the sum of the customer balances and of the loans. The finance warehouse holds totals by month and no posting. The `ledger` system holds the journals posted from the entries of account servicing and loan servicing by written rules, a trial balance, and a control report that sets each control account beside the records. Card holds are not posted: a hold books nothing.

### Treasury and liquidity

- Partly there: the treasury's rate view and positions in the research system.
- **Missing:** a cash position by account at other banks, and the inputs of a liquidity ratio.

### Regulatory reporting

- Partly there: the regulator's publications, the bank's policy library and control tests in the audit system, and test feeds from the regulator.
- **Missing: a file built from the records.** No return is put together from the accounts and loans, and no single customer view for deposit protection.

### Customer relationship, complaints and operations

- Close to real practice: complaints with a procedure, dates and a check of redress; client meetings and holdings; incidents, changes, runbooks and metrics.

### Across every system: how the API behaves

- **Lists are not paged.** A list returns everything with `count` and `items`. The open sources page every list with a limit and an offset, a page number, or links to the next page.
- **Errors are one sentence.** `{"detail": "...", "applied": false}` with a status code. Real APIs add a machine-readable code beside the message. The sentence is a strength for a language model and is kept.
- **No guard against a repeated write.** The open sources take an idempotency key on a write and return the first answer again.
- **One key opens everything.** Real systems use OAuth with scopes or consents. The simulator's `?effects=` addresses narrow what an agent is shown, which serves the same test.
- **No version in the path or in a header.**

## The gaps ranked

Ranked by how much realism each adds for someone who builds and tests AI agents on the simulator: how common the work is in a real bank, whether it makes a new cross-system flow possible, and whether an agent's answer on it can be marked by the records.

| Rank | Gap | Why it ranks here |
|---|---|---|
| 1 | Account servicing: products as records, balances by type, holds, standing orders, direct debit mandates with their collections and refund claims, a statement and interest | Every open core and every open banking standard models an account this way, and the simulator's account was one balance and a list of entries. The commonest questions in a bank's service (why the available balance is lower, what a direct debit is, why a payment went twice) could not be asked. It is rule-and-date work an agent can be marked on, and it joins the core to cards and complaints. |
| 2 | Loan servicing: the repayment schedule, repayments split into interest and principal, arrears by days past due, the settlement figure, arrangements and receipts not allocated | A loan lives for years after it is approved, and the simulator ended at approval. The collections calls quoted arrears that no system could work out. It joins lending, the core and collections, and every figure has one right answer. |
| 3 | Card authorisations apart from clearing, and the life of a chargeback with its time limits | The open card processors document authorisation, clearing and dispute as separate records. A dispute of the simulator had no life after it was opened. It joins cards, account holds and fraud, and a time limit is date work with one right answer. |
| 4 | A general ledger at the level of a posting, with control accounts set against the customer balances, the loans and the holds | Daily work in a bank's finance team, and the base of every reconciliation. Large: each entry of the core needs its journal entry. |
| 5 | Regulatory files built from the records: a single customer view for deposit protection and the inputs of a liquidity ratio | The formats are public, and a file built from the records can be checked line by line against them. It opens reporting agents and uses the balances by type. |
| 6 | The name check before a payment, and claims for scams on payments the customer made | The result codes are public. A claim is a rule-and-date flow with a right answer, and it joins payments, fraud and complaints. |
| 7 | The payment life in full: rejections and recall answers with their reason codes, direct debit returns as messages, instant payments and bulk files | The simulator already holds the messages, status reports and returns of credit transfers. This widens it to the other outcomes and payment types. |
| 8 | Account states, dormancy and closure | Every open core has them. It changes the account record that every system reads, so it needs care not to break what is built. |
| 9 | Parties with roles on an account (joint holders, signatories) and the way an account is operated | Needed for mandates, disputes between holders and bereavement. It changes the customer and account records. |
| 10 | The results of identity, document and registry checks in onboarding, and the list and match status of a screening hit | The public APIs of these services are among the best documented. They add tool use across sources. |
| 11 | A suspicious activity report as a draft record | The public report formats give the fields. It completes the monitoring flow without filing anything. |
| 12 | Credit data on a loan: bureau records, staging for expected credit loss, restructures and write-off | Opens credit risk agents. The staging rules are public; bureau formats mostly are not. |
| 13 | Collections treatments and the life of an arrangement after it is agreed | Completes the arrears flow that loan servicing starts. |
| 14 | Open banking: consents and third-party access | Best documented of all, and far from the work of an agent inside the bank. |
| 15 | Paged lists, idempotency keys, error codes, versioned paths, and renaming existing status values to match real products | Low for agent testing, and renaming would break the agents built on the current values for little gain. |

# Part 3: what the simulator covers of the ranked gaps

| Rank | Gap | In the simulator |
|---|---|---|
| 1 | Account servicing | Covered. The `deposits` system: five products with their fee, interest tiers and notice period; for any account the booked balance, the amount held, the arranged overdraft and the available balance, with the sum written out; six holds (card authorisations, a cheque and a legal order); 14 standing orders and 15 collections on seven direct debit mandates, where each payment made names the booked entry of the core system it is; refund claims saved as drafts and refused when the amount claimed is not the bank's own sum; a statement for a month; the interest of a period by tier; and `check_account_servicing`, which names six kinds of difference. The changes are `release_account_hold`, `cancel_standing_order` and `cancel_direct_debit_mandate`. Setting up a standing order or a mandate is open. |
| 2 | Loan servicing | Covered. The `loans` system: for each of the bank's eight loans the instalments, the repayments with their split into interest and principal, the arrears on any day in five bands of days past due, and a settlement figure with the early repayment fee; one agreed payment deferral; two receipts that reached the bank without a loan, one of which `allocate_loan_receipt` can place; arrangement drafts, refused when the sums do not clear the amount overdue; and `check_loan_servicing`, which names three kinds of difference. The arrears on the day of each collections call equal the arrears that call quotes. A change of rate, penalty interest, a restructure as a change, and write-off are open. |
| 3 | Card authorisations and chargebacks | Covered. The `processing` system: ten authorisations that are pending, cleared, expired, reversed or declined, each with the hold it placed and the card payments that cleared it; five rules (CB-1 to CB-5) of a card scheme that does not exist, with its time limits; five chargebacks at different stages with the merchant's evidence and every time limit worked out; assessments saved as drafts; `raise_chargeback` on an open dispute, `decide_chargeback_response` and `close_unanswered_chargeback`, each refused with the dates when the rules do not allow it; and `check_card_processing`, which names four kinds of difference. A ruling at arbitration, card controls, tokens and credit cards are open. |
| 4 | A general ledger at the level of a posting | Covered. The `ledger` system: a chart of eleven accounts; seventeen posting rules that turn a booked entry or a loan event into debits and credits; one journal for each product system, day and currency over the 89 days the core system holds, with a balance brought forward on each account; a trial balance that balances in each currency on any day held; a control report that sets the deposits account against the customer balances, the loans account against the principal outstanding, the suspense account against the receipts that wait for a loan and the clearing account against nil, with each difference explained; accounting periods closed on the 5th of the month after; journals entered by a person as drafts, refused when they do not balance or touch a control account, and posted by a second person; `reverse_journal` and `post_interface_batch`, each refused when the records do not allow it; and `check_general_ledger`, which names six kinds of difference. Open: interest accrued day by day, foreign currency revaluation, the close of a period as a change, cost centres on a posting, and postings for the payments, cards and treasury systems. The ledger is at the scale of the core system's records and does not add up to the finance warehouse's monthly totals. |
| 5 | Regulatory files built from the records | Open. |
| 6 | The name check before a payment, and scam claims | Open. |
| 7 | The payment life in full | Covered in part. The payments system holds the messages, status reports and returns of credit transfers, and the `deposits` system holds direct debit collections, a refusal and refund claims as records. Rejections with reason codes, direct debit messages, instant payments and bulk files are open. |
| 8 | Account states, dormancy and closure | Open. Every account is `open`. |
| 9 | Parties with roles on an account | Open. |
| 10 | Results of outside checks in onboarding and screening | Open. |
| 11 | A suspicious activity report as a draft record | Open. That the simulator cannot file a report is kept on purpose. |
| 12 | Credit data on a loan | Open. |
| 13 | Collections treatments and the life of an arrangement | Covered in part. An agreed arrangement is a record of the `loans` system, the instalment it defers is not counted as late, and a new arrangement can be saved as a draft. Queues, strategies and what happens when an arrangement is broken are open. |
| 14 | Open banking | Open. |
| 15 | Paged lists, idempotency keys, error codes, versioned paths, renamed status values | Open on purpose. Lists return everything, and the values the agents read are kept. |

Four choices keep the three servicing and processing systems apart from any one product, and apart from the systems beside them. The general ledger follows the first and the last of them: its account codes, rule numbers, batch states and finding kinds are the simulator's own, and it reads the records of the systems beside it and changes none.

- The names of resources, fields and status values are the simulator's own plain words (`held`, `arranged_overdraft`, `hold_past_expiry`, `collection_above_mandate_limit`, `represented`). The research shaped what exists and how it moves, not what it is called.
- The card scheme and the direct debit scheme are invented, and so are their rules, which are written as numbered records. The 120 days to raise a chargeback is the commonest limit in the public rules. The 21 days for the merchant to answer, the 14 days for the bank to answer the merchant and the 7 days for an authorisation to be cleared are the simulator's own figures, of the order the public sources describe. No reason code, rule number or message format of a real scheme is used.
- Where the open sources disagree (a hold as a record of its own or as a kind of transaction; one state field on an account or a state with restrictions beside it), the simulator takes the smaller shape that still lets the system do the sums.
- The three systems read the records of the core, cards, lending and collections systems and hold their own beside them. A standing order payment, a direct debit collection and a loan repayment each name an entry the core system holds. One change reaches another system's record: `allocate_loan_receipt` lowers the outstanding balance of the loan and of the customer's credit exposure, and its description says so.
