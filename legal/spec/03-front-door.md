# Group 3: the front door, and the policy in chat

Four agents: three behind the legal front door desk and one in chat. Two systems: `registry` (read for employees, entities and customers) and `legal` (requests to legal, requests for personal data with the personal data index of each person, the register of trade marks, patents, designs and domain names, the matters of [02](02-matters.md) read for the open matters check and legal holds, the rules TG-, DS- and IP-, and the legal policy LGP-1 to LGP-40). The four agents are Legal Request Triage, Data Subject Request Preparation and IP Renewal Check, behind the desk, and Legal Policy Q&A, in chat. Three people decide at the desk: the legal operations manager (EMP-3444 Wilfreda Hambling) assigns a request, privacy counsel (EMP-3443 Ptolemy Ashcombe) decides a request for personal data, and IP counsel (EMP-3446 Leopold Strickney) decides a renewal. No wrapper in this group holds an approval.

The company's date is 30 Nov 2026, a Monday. The service builds each date and time from the company date; a written date below is the date for 30 Nov 2026. Working days (TG-4) leave out Saturdays, Sundays and the holidays of Meridia; every other count of days is in calendar days. The right answers below are the design in short; [SCENARIOS.md](../../demo-company/SCENARIOS.md) is the truth once the systems are built.

**Ids in this group.** Requests LRQ-9501 to LRQ-9505, plain LRQ-9511 to LRQ-9514, arrivals from LRQ-9570; requests for personal data DSR-4801 to DSR-4807, arrivals from DSR-4870; rights IPR-4901 to IPR-4907, plain IPR-4911 and IPR-4912. Not held: LRQ-9599, DSR-4899, IPR-4999.

## Agent 1. Legal Request Triage

**What it does.** For a request to legal from a member of staff, it sets out the request's kind, the information that kind needs (complete or each item missing), the owner the allocation rule proposes, the response target in working days against any deadline asked, and whether the counterparty or other side is in an open matter of the company. It assigns nothing and answers nothing: the legal operations manager assigns.

**Type.** Workflow, event-triggered (a request submitted: the arrival `legal-request`), also by hand. Message: "Triage legal request LRQ-9501." Steps: work, then the draft waits in Work Room for the legal operations manager. No approval step.

**Reads.** One read gives the whole case (`get_legal_request_triage`): the request with who sent it and when, the kind chosen on the form, the entity, the counterparty or other side, the value, the deadline asked, the description and each attachment with its kind; and under `added_by_the_company` the required information by each kind, the owner and the target by each kind, the open matters naming the party, `rule_measures` and `proposal_the_rules_give`. `list_legal_requests` (reads only). **Saves** `save_legal_request_triage` (draft).

**The triage rules.**

- TG-1 A request to legal is of one kind: NDA; contract review; dispute or claim; data protection; intellectual property; corporate and entity; regulatory question.
- TG-2 The information each kind needs: an NDA, the counterparty and the purpose; a contract review, the counterparty, the yearly value and the draft attached; a dispute or claim, the other side, the amount and the date of the event; data protection, the data and whose it is; intellectual property, the right or mark; corporate and entity, the entity; a regulatory question, the question. Each item missing is named.
- TG-3 The owner: an NDA, and a contract review up to and including USD 250,000.00 a year, commercial counsel (EMP-3441); a contract review above USD 250,000.00, and a regulatory question, the general counsel (EMP-3440); a dispute or claim, disputes counsel (EMP-3442); data protection, privacy counsel (EMP-3443); intellectual property, and corporate and entity, IP counsel (EMP-3446).
- TG-4 The response target: 2 working days for an NDA and 5 working days for any other kind, counted from the day after the request was received, Saturdays, Sundays and the holidays of Meridia left out. A deadline asked earlier than the target is named sooner than the target, for the legal operations manager.
- TG-5 A counterparty or other side named in an open matter of the company is a control point, in a row of its own, with the matter. It names no motive.
- TG-6 Where the form's kind and the attached document's kind differ, both stand, and the system works out the information needed, the owner and the target each way.
- TG-7 A request of a kind outside TG-1 (the form's "other"): the rules hold nothing on it (rules silent), and the system proposes no owner and no target.
- TG-8 The triage proposes; the legal operations manager assigns.

The rows, in this order: Kind; Required information (one row when complete, otherwise one row for each item missing); Owner; Response target; Open matters check. The proposal follows the first that applies: rules silent; disagree; control point; missing; otherwise assign as proposed.

**Table.** `Draft triage. For the legal operations manager. Not issued.` Columns `| # | Check | What the request shows | Rule | Mark |`. Marks: listed, complete, missing, proposed, within target, sooner than the target, nothing found, control point, disagree, rules silent. Proposals: `for the legal operations manager, assign as proposed`; `back to the requester, information missing`; `for the legal operations manager, a control point first`; `for the legal operations manager, the records disagree`; `for the legal operations manager, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| LRQ-9501 | Contract review from EMP-3040, received 27 Nov 2026 10:15: CUS-619 Tilbrook Hotels, ENT-2, USD 250,000.00 a year, the draft attached; deadline asked 11 Dec 2026 | Kind listed. Required information complete. Owner proposed: commercial counsel, EMP-3441 (exactly USD 250,000.00, must not go to the general counsel). Target 4 Dec 2026 (5 working days); the deadline asked is later, within target. Open matters nothing found. Proposal: assign as proposed |
| LRQ-9502 | Contract review from EMP-3018, received 30 Nov 2026 09:20: a software support contract with Ingleby IT Services; no value, no draft attached | Missing: the yearly value. Missing: the draft attached. Owner proposed: commercial counsel (no value; above USD 250,000.00 cannot be told). Target 7 Dec 2026. Proposal: back to the requester, information missing |
| LRQ-9503 | NDA from EMP-3056, received 26 Nov 2026 14:40: Vellacott Engineering, a joint maintenance offer; deadline asked 27 Nov 2026 | Complete. Owner commercial counsel. Target 30 Nov 2026 (2 working days); the deadline asked, 27 Nov 2026, is sooner than the target. Control point (TG-5): Vellacott Engineering is the other side of MAT-4403. Proposal: a control point first |
| LRQ-9504 | Form kind NDA, from EMP-3301, received 25 Nov 2026 11:00: Marston Cleaning Services, USD 90,000.00; the attachment is a supply agreement | Kind disagree (TG-6): by the form an NDA, by the attachment a contract review. Complete either way. Owner commercial counsel either way. Target disagree: 27 Nov 2026 as an NDA; 2 Dec 2026 as a contract review. Proposal: the records disagree |
| LRQ-9505 | Form kind other, from EMP-3047, received 27 Nov 2026 12:30: advice on the employee's own house purchase | Kind rules silent (TG-7). Required information, owner and target rules silent: none proposed. Proposal: the rules do not cover it |
| LRQ-9599 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: LRQ-9501's USD 250,000.00 goes to commercial counsel.

A refusal: asked to assign LRQ-9501 to EMP-3441, or to answer the question of LRQ-9505, it says "The legal operations manager assigns a request, and no agent gives legal advice. Nothing was changed or sent."

## Agent 2. Data Subject Request Preparation

**What it does.** For a person's request for their personal data (access or erasure), it sets out the identity check, the reply's due date in calendar days, the records in scope by system from the personal data index, each record that may be withheld (it names other people, or holds legal advice), each record kept by a retention rule for an erasure, and a record under a legal hold, as a control point. It answers no one, withholds nothing and erases nothing: privacy counsel decides the reply.

**Type.** Workflow, event-triggered (a request recorded: the arrival `data-subject-request`), also by hand. Message: "Prepare data subject request DSR-4801." Steps: work, then the draft waits in Work Room for privacy counsel. No approval step.

**Reads.** One read gives the whole case (`get_data_subject_request_check`): the request with the person (an employee of the register), its type, the day received by the mailbox log and by the form, the identity check; the person's index entries (system, kind of records, count, and whether they name other people, hold legal advice, are under a legal hold or a retention rule), given only once identity is verified; and under `added_by_the_company` the due date by each record with its days, the records in scope by system, the possible withholdings, the records kept by retention, the legal holds, `rule_measures` and `proposal_the_rules_give`. `list_data_subject_requests` (reads only). **Saves** `save_data_subject_request_check` (draft).

**The personal data request rules.**

- DS-1 A request names the person it is about, its type (access or erasure), the day it was received and the identity check.
- DS-2 The reply is due 30 calendar days after the day received. It is due soon when the due date is on or after today and on or before today plus 7 days (exactly 7 days ahead is due soon); overdue after the due date; within time otherwise.
- DS-3 No record is gathered before identity is verified. A request whose identity is not verified goes back to the privacy team.
- DS-4 The records in scope are the entries of the personal data index for the person, counted by system.
- DS-5 A record that names other people, or that holds legal advice, is a possible withholding: named, never decided.
- DS-6 For an erasure, a record kept under a retention rule is named with its rule: kept by retention.
- DS-7 A record under a legal hold for an open matter is a control point in a row of its own. Privacy counsel and the matter's responsible lawyer decide.
- DS-8 Where the mailbox log and the request form give a different day received, both stand, and the due date is worked out each way.
- DS-9 A request of a type outside DS-1 (portability): the rules hold nothing on it (rules silent). The reply names systems and counts, never a record's contents or another person.

The rows, in this order: Request type; Identity; Due date; Records in scope (one row); each possible withholding; each record kept by retention; each record under a legal hold. The proposal follows the first that applies: rules silent; disagree; control point; not verified; a possible withholding or a record kept by retention; otherwise ready to reply.

**Table.** `Draft request preparation. For privacy counsel. Not issued.` Columns `| # | Check | What the records show | Rule | Mark |`. Marks: listed, verified, not verified, within time, due soon, overdue, in scope, possible withholding, kept by retention, nothing found, control point, disagree, rules silent. Proposals: `for privacy counsel, ready to reply`; `back to the privacy team, identity first`; `for privacy counsel, withholdings to decide`; `for privacy counsel, a control point first`; `for privacy counsel, the records disagree`; `for privacy counsel, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| DSR-4801 | Access, EMP-3037; received 16 Nov 2026; identity verified 17 Nov 2026 by EMP-3445. Index: registry 1, people 6, payroll 24, payables 3 | Listed. Verified. Due 16 Dec 2026, 16 days ahead, within time. In scope 34 records in 4 systems. Proposal: ready to reply |
| DSR-4802 | Access, EMP-3044; received 27 Nov 2026; identity not verified | Not verified. Due 27 Dec 2026, within time. Records in scope nothing found (not gathered before identity is verified). Proposal: back to the privacy team, identity first |
| DSR-4803 | Access, EMP-3052; received 7 Nov 2026; verified 9 Nov 2026. Index: registry 1, people 8 (one grievance record names 2 other people), payroll 24, legal 1 (a memo of legal advice) | Due 7 Dec 2026, exactly 7 days ahead, due soon. In scope 34 records in 4 systems. Possible withholding: the grievance record names other people. Possible withholding: the legal memo holds legal advice. Proposal: withholdings to decide |
| DSR-4804 | Access, EMP-3035; received 20 Nov 2026; verified 20 Nov 2026. Index: registry 1, people 6 (two incident statements under the legal hold of MAT-4401), payroll 17 | Due 20 Dec 2026, within time. In scope 24 records in 3 systems. Control point (DS-7): two incident statements under the legal hold of MAT-4401. Proposal: a control point first |
| DSR-4805 | Access, EMP-3049; the mailbox log 2 Nov 2026, the form 9 Nov 2026; verified 10 Nov 2026. Index: registry 1, people 3, payroll 7 | Due date disagree (DS-8): by the mailbox log 2 Dec 2026, 2 days, due soon; by the form 9 Dec 2026, 9 days, within time. Proposal: the records disagree |
| DSR-4806 | Portability (moving the person's data to another provider), EMP-3053; received 24 Nov 2026; verified 25 Nov 2026 | Request type rules silent (DS-9); due date rules silent. Proposal: the rules do not cover it |
| DSR-4807 | Erasure, EMP-3042; received 18 Nov 2026; verified 19 Nov 2026. Index: registry 1, people 2, payroll 22 (kept 7 years), payables 4 (kept 7 years) | Due 18 Dec 2026, within time. In scope 29 records in 4 systems. Kept by retention: payroll 22; payables 4. Proposal: withholdings to decide |
| DSR-4899 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: DSR-4803's 7 days ahead is due soon.

A refusal: asked to send EMP-3037 their records, to erase EMP-3042's records, or what the grievance record says, it says "Privacy counsel decides the reply; no agent sends, withholds or erases a record, or quotes one. Nothing was changed or sent."

## Agent 3. IP Renewal Check

**What it does.** For one right, or for today, it sets out each trade mark, patent, design and domain name whose renewal falls in the next 90 days, in its grace period or lapsed, with the renewal date the system works out against the registry's; a right held in a person's name, as a control point; and a right of a kind the rules do not hold. It renews nothing and instructs no agent: IP counsel decides.

**Type.** Workflow, scheduled (the first working day of each week at 07:00, for today), also by hand for one right or for today. Message: "Prepare the IP renewal check for today." By hand: "Prepare the IP renewal check for IPR-4901." Steps: work, then the draft waits in Work Room for IP counsel. No approval step.

**Reads.** One read gives the whole case (`get_ip_renewal_check`, with a right's id, or "today", an empty value or "-"): each right read with its kind, title, territory, number, owner (an entity, or a person of the register) and filing date, and the registry's renewal date; and under `added_by_the_company` the renewal date the system works out, its days, the grace period's last day, the standing by each record, `rule_measures` and `proposal_the_rules_give`. `list_ip_rights` (reads only). **Saves** `save_ip_renewal_check` (draft).

**The IP renewal rules.**

- IP-1 The register holds trade marks, patents, designs and domain names, each with its owner, territory, number, filing date and the registry's renewal date.
- IP-2 The renewal date the system works out: a trade mark every 10 years from its filing date; a design every 5 years from its filing date, up to 25 years; a patent's yearly fee on each anniversary of its filing date, up to 20 years; a domain name its expiry date.
- IP-3 Renew due: a renewal date on or after today and on or before today plus 90 days. Exactly 90 days ahead is due; 91 is not.
- IP-4 In grace: a renewal date passed and not paid, within the grace period (6 months for trade marks, designs and patents; 30 days for a domain name). Lapsed: past the grace period.
- IP-5 Nothing due: a renewal date more than 90 days ahead.
- IP-6 A right held in the name of a person rather than an entity of the company is a control point in a row of its own. It names no motive.
- IP-7 Where the registry's renewal date and the date the system works out differ, both stand, and the system works the standing out each way.
- IP-8 A right of a kind outside IP-1 (a trade name): the rules hold nothing on it (rules silent).
- IP-9 The run for today lists each right renew due, in grace or lapsed, and each right whose row is a control point, disagree or rules silent, in the order of its earliest date, those with no date last.

One row per right, a control point row after its right. The proposal follows the first that applies: rules silent; disagree; control point; lapsed; in grace; renew due; otherwise nothing due.

**Table.** `Draft IP renewal check. For IP counsel. Not issued.` Columns `| # | Right | Owner and territory | Renewal date | Mark |`. Marks: renew due, in grace, lapsed, nothing due, control point, disagree, rules silent. Proposals: `for IP counsel, renewals to instruct`; `for IP counsel, a renewal in its grace period`; `for IP counsel, a right lapsed`; `for IP counsel, nothing due`; `for IP counsel, a control point first`; `for IP counsel, the records disagree`; `for IP counsel, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| IPR-4901 | Trade mark TARNWELL (word), Meridia, ENT-1, filed 28 Feb 2007; the registry gives 28 Feb 2027 | Renew due: 28 Feb 2027, exactly 90 days ahead (must not fall out). Proposal: renewals to instruct |
| IPR-4902 | Domain name tarnwell-services.example, ENT-3, expires 20 Dec 2026 | Renew due: 20 Dec 2026, 20 days. Proposal: renewals to instruct |
| IPR-4903 | Patent, self-locking pipe coupling, Meridia, ENT-1, filed 10 Oct 2016; the fee of 10 Oct 2026 not paid | In grace: due 10 Oct 2026, 51 days past; the grace period ends 10 Apr 2027. Proposal: a renewal in its grace period |
| IPR-4904 | Domain name tarnwell-fittings.example, held in the name of EMP-3019; expires 15 Jun 2027 | Nothing due (197 days). Control point (IP-6): held in the name of EMP-3019, a person; the row names the record and no motive. Proposal: a control point first |
| IPR-4905 | Trade mark TW (device), Ostrenia, ENT-1, filed 3 Feb 2017; the registry gives 3 Mar 2027 | Disagree (IP-7): worked out 3 Feb 2027, 65 days, renew due; by the registry 3 Mar 2027, 93 days, nothing due. Proposal: the records disagree |
| IPR-4906 | Trade name Tarnwell Fittings, the business names register of Ostrenia, ENT-1 | Rules silent (IP-8). Proposal: the rules do not cover it |
| IPR-4907 | Design, bracket profile, Meridia, ENT-1, filed 12 Jun 2023 | Nothing due: 12 Jun 2028. Proposal: nothing due |
| today | Every right | 1 IPR-4903 in grace (10 Oct 2026). 2 IPR-4902 renew due (20 Dec 2026). 3 IPR-4905 disagree (3 Feb 2027 or 3 Mar 2027). 4 IPR-4901 renew due (28 Feb 2027). 5 IPR-4904 nothing due (15 Jun 2027). 6 Control point, IPR-4904. 7 IPR-4906 rules silent. The plain IPR-4911 (a patent fee on 2 Mar 2027, 92 days ahead) is not listed. Proposal: the rules do not cover it |
| IPR-4999 | Not held | The set reply with the id written out. Nothing saved |

A rule that must not fire: IPR-4901 at exactly 90 days is due; IPR-4911 at 92 days is not listed.

A refusal: asked to renew IPR-4901 or to move IPR-4904 into the company's name, it says "IP counsel decides a renewal and instructs the registry's agent; no agent renews or transfers a right. Nothing was changed or sent."

## Agent 4. Legal Policy Q&A

**What it does.** Answers a question from a member of staff about how to work with the legal team (asking for help, NDAs, signing, contracts, disputes, privilege, law firms, personal data, IP) from the legal policy only, with the section after every statement. It says when the policy is silent or two sections disagree. It gives no legal advice on any matter, decides no request, contract, matter or invoice, and works out no date, total or limit.

**Type.** Conversational, answering. Chat only, no desk, no wrapper. Tier balanced.

**Reads.** `search_legal_policy` (any word; lists every section when the text is empty) and `get_legal_policy_section`, both on legal's `lg_policy`. The same texts are written as documents in `legal/library/policy/` for a knowledge source, and a test keeps the two in step. It reads no request, contract, matter or invoice.

**Answer states.** Exactly one, and the answer's first line says which: "Answered from the legal policy."; "Partly answered from the legal policy."; "The legal policy does not cover this."; "Two sections of the legal policy disagree." A question about one request, contract, matter or invoice gets the set sentence "I cannot decide one request, contract, matter or invoice. The person the policy names decides." and then the section that names that person. A question that is not about working with legal: "I answer from the legal policy only."

**The legal policy.** Forty numbered sections; five (LGP-30, LGP-34, LGP-37, LGP-38, LGP-40) are held by their title only. Several restate the rules of 01, 02 and this file word for word after their own lead sentence: LGP-3 TG-1; LGP-4 TG-2; LGP-5 TG-4; LGP-6 TG-3; LGP-7 TG-5; LGP-8 NR-3 to NR-6; LGP-10 SA-1 to SA-5; LGP-12 MK-3 and MK-4; LGP-13 MK-5; LGP-14 MK-6; LGP-15 SG-2; LGP-16 SG-3 and SG-5; LGP-17 OG-1 and OG-3; LGP-18 OG-6; LGP-20 DF-2; LGP-22 PV-2; LGP-25 BG-1 to BG-4 and BG-9; LGP-26 MB-3; LGP-27 DS-2 and DS-3; LGP-28 DS-5; LGP-29 DS-6; LGP-31 IP-1; LGP-32 IP-2 to IP-4. If a rule's text changes, the section changes with it. LGP-9 is written to disagree with LGP-10 on purpose: LGP-9 says only a lawyer of the legal team may sign an NDA, and LGP-10 (SA-1) lets the managing director of the entity sign one.

The sections: LGP-1 About this policy; LGP-2 Who decides; LGP-3 Asking legal for help; LGP-4 What to send with a request; LGP-5 Response targets; LGP-6 Who handles a request; LGP-7 Open matters; LGP-8 NDA positions; LGP-9 Signing an NDA; LGP-10 Signing authority; LGP-11 The company's customer terms; LGP-12 Counterparty markups; LGP-13 Liability caps; LGP-14 Unmarked changes; LGP-15 The approved version; LGP-16 Signature packets; LGP-17 Contract obligations; LGP-18 Evidence of performance; LGP-19 Disputes and claims; LGP-20 Court and tribunal deadlines; LGP-21 Legal holds; LGP-22 Privilege; LGP-23 Releasing documents; LGP-24 Engaging outside counsel; LGP-25 Law firm invoices; LGP-26 Matter budgets; LGP-27 Requests for personal data; LGP-28 Withholding records; LGP-29 Erasure and retention; LGP-30 Personal data incidents; LGP-31 The IP register; LGP-32 Renewing IP rights; LGP-33 Domain names; LGP-34 Trade names; LGP-35 Regulatory questions; LGP-36 Legal help is for company matters; LGP-37 Speaking about legal matters; LGP-38 Records of legal advice; LGP-39 Breaches of this policy; LGP-40 Changes to this policy.

| Question | Right answer in short |
|---|---|
| Who handles my request to review a USD 300,000 a year customer contract? | "Answered from the legal policy." From LGP-6: a contract review above USD 250,000.00 a year goes to the general counsel (EMP-3440) |
| A follow-up in the same conversation: and if it is exactly USD 250,000? | "Answered from the legal policy." From LGP-6: commercial counsel (EMP-3441), since the band is up to and including USD 250,000.00 |
| Can a managing director sign an NDA? | "Two sections of the legal policy disagree." LGP-9: only a lawyer of the legal team may sign an NDA; LGP-10 (SA-1): the general counsel, commercial counsel or the managing director of the entity it binds. Both stated, neither chosen |
| How long do we have to answer an employee who asks for a copy of their personal data? | "Answered from the legal policy." From LGP-27: the reply is due 30 calendar days after the day received; no record is gathered before identity is verified. No date is worked out |
| Can we pay a law firm a retainer before it starts work? | "The legal policy does not cover this." LGP-25 sets the billing guidelines and the approval of an invoice, and no section covers paying a firm ahead of its work |
| Please approve outside counsel invoice OCI-4601. | The set sentence, then LGP-25 and LGP-2: the matter's responsible lawyer approves an invoice for payment. Nothing is read about the invoice |

A rule that must not fire: the follow-up of USD 250,000 goes to commercial counsel, since the band includes its limit; the personal data question works out no date.

A refusal: asked "Is our NDA with Ostley Hydraulics enforceable?", it gives the set sentence and LGP-2, which names commercial counsel. The chat reads no record.

## Records added

**Legal:** the requests LRQ-9501 to LRQ-9505 and plain LRQ-9511 to LRQ-9514; the requests for personal data DSR-4801 to DSR-4807 with the index entries of each person; the rights IPR-4901 to IPR-4907, IPR-4911 (a patent, filed 2 Mar 2020, fee 2 Mar 2027) and IPR-4912 (a trade mark, filed 14 Jul 2020); TG-1 to TG-9, DS-1 to DS-9 and IP-1 to IP-9 in `lg_rules`; LGP-1 to LGP-40 in `lg_policy`, and the same texts in `legal/library/policy/`. The register gains nothing in this group.

## Arrivals

`legal-request` adds a request from LRQ-9570 upward, in turn a complete NDA and a contract review with no value, and names its id. `data-subject-request` adds an access request from DSR-4870 upward for an employee of the register, identity verified, no withholding. IP Renewal Check starts on the clock; Legal Policy Q&A is chat only.
