"""Seed data: the bank's policy library as the audit system serves it (simulated).

The text of each document is the text of the file of the same id in banking/policy-library, word for word. The test
tests/test_regulatory_reads.py holds the two together where the library is next to this folder. The documents are
parsed into sections and numbered clauses, so that a reader can search them and quote a clause by its number.
"""

from __future__ import annotations

import re

TEXTS = {
    "MTB-POL-014": """# Meridian Trust Bank (a simulated bank, for demonstration only)
# Policy MTB-POL-014: Artificial intelligence and model risk

Version 2.1. Owner: Head of Model Risk. Approved by the Risk Committee, 3 March 2026. Next review: March 2027.

## 1. Purpose and scope

1.1 This policy sets out how the bank governs models, including models that use machine learning and generative artificial intelligence. It applies to every model used in a decision that affects a customer, a financial position or a regulatory report.

1.2 A "model" is a quantitative method that turns inputs into estimates or decisions. A generative AI system used to draft text for a person to review is a model for the purposes of this policy where its output reaches a customer or a regulator.

## 2. Governance

2.1 The Risk Committee owns model risk. The Head of Model Risk maintains the model inventory and reports to the Committee each quarter.

2.2 Every model has a named owner, a named validator and an entry in the inventory before first use.

2.3 Accountability for a model's outcomes rests with the business owner, not the developer and not the vendor.

## 3. Inventory and materiality

3.1 The inventory records, for each model, its purpose, owner, validator, materiality tier, data sources, last validation date and known limitations.

3.2 Materiality has three tiers. Tier 1 models affect customer outcomes directly or feed regulatory reporting. Tier 2 models inform a decision a person takes. Tier 3 models are exploratory.

3.3 Models obtained from a vendor are in the inventory on the same terms as models built in the bank.

## 4. Development and validation

4.1 A Tier 1 or Tier 2 model is validated by someone independent of its development before first use and after any material change.

4.2 Validation covers data quality, conceptual soundness, performance against a benchmark, and fairness where the model affects individuals.

4.3 Generative AI models used in Tier 1 or Tier 2 work are tested for unsupported statements against a sample of their outputs before first use. The sample size and the acceptable rate are set by the validator.

## 5. Use and monitoring

5.1 A Tier 1 model's outputs are monitored monthly against the thresholds set at validation. A breach is reported to the model owner within five working days.

5.2 A person reviews every customer-facing output of a generative AI model before it is sent. The reviewer's name is recorded.

5.3 Staff are told which systems use AI and what the system may and may not do.

## 6. Third parties

6.1 Where a model or an AI service is obtained from a vendor, the contract gives the bank the right to information needed to validate and monitor it.

## 7. What this policy does not cover

7.1 Systems that act without a person's review ("autonomous agents") are not permitted under this policy. A proposal to use one is a material change under 4.1 and needs the Committee's approval.

7.2 This policy does not set out how customers are told that AI was used in a decision about them.

7.3 This policy does not require the board to receive a report on AI risk; the Risk Committee receives it.""",
    "MTB-POL-021": """# Meridian Trust Bank (a simulated bank, for demonstration only)
# Policy MTB-POL-021: Customer information and data sharing

Version 3.0. Owner: Chief Data Officer. Approved by the Board, 12 January 2026. Next review: January 2027.

## 1. Purpose and scope

1.1 This policy sets out how the bank collects, holds, shares and disposes of customer information. It applies to every employee, contractor and service provider who handles it.

## 2. Collection and purpose

2.1 Customer information is collected for a stated purpose and used only for that purpose or one the customer has agreed to.

2.2 The bank records the purpose for each category of information it holds.

## 3. Consent

3.1 The bank obtains a customer's consent before sharing their information with a third party, except where the law requires the sharing.

3.2 Consent is recorded with the date, the channel and what it covers. A customer can withdraw consent through any channel the bank offers, and the withdrawal takes effect within two working days.

## 4. Sharing with third parties

4.1 Information is shared with a third party only under a written agreement that covers purpose, security, retention and onward sharing.

4.2 Information leaves the bank's systems only through a channel approved by Information Security.

4.3 The bank keeps a record of each sharing arrangement: the recipient, the categories of information, the purpose and the legal basis.

## 5. Customer access and correction

5.1 A customer may ask for a copy of the information the bank holds about them, and the bank answers within 30 days.

5.2 A customer may ask for a correction. Where the bank disagrees, it records the request beside the information.

## 6. Security and disposal

6.1 Customer information is encrypted at rest and in transit.

6.2 Information is kept for the period set in the retention schedule and then disposed of securely.

## 7. What this policy does not cover

7.1 The bank does not currently share customer information with other financial institutions at the customer's request through a shared platform. Such sharing would need a consent mechanism, a data format and a dispute process that this policy does not define.""",
    "MTB-POL-033": """# Meridian Trust Bank (a simulated bank, for demonstration only)
# Policy MTB-POL-033: Technology risk and outsourcing

Version 1.4. Owner: Chief Information Officer. Approved by the Risk Committee, 20 May 2026. Next review: May 2027.

## 1. Purpose and scope

1.1 This policy sets out how the bank manages the risks of its technology and of services it obtains from others.

## 2. Critical systems

2.1 A system is critical where its failure for more than four hours would stop a customer service or a regulatory obligation.

2.2 Every critical system has a named owner, a recovery time objective and a tested recovery plan. Recovery is tested at least once a year.

## 3. Changes to technology

3.1 A change to a critical system goes through change control, with a rollback plan and a named approver.

3.2 Before first use of a public cloud service or an emerging technology in a critical system, the bank completes a risk assessment and informs its regulator where the regulator requires it.

## 4. Incidents

4.1 A technology incident that affects customers is reported to the Head of Operational Risk within one hour of being detected, and to the regulator within the period the regulator sets.

## 5. Outsourcing

5.1 An outsourcing arrangement for a critical service is approved by the Risk Committee and covered by a written agreement that gives the bank audit rights, exit rights and the right to be told of sub-contracting.

5.2 The bank keeps a register of outsourcing arrangements, reviewed yearly.

## 6. Access and security

6.1 Access to systems follows least privilege and is reviewed quarterly.

6.2 Multi-factor authentication is required for every staff account that reaches a critical system.

## 7. What this policy does not cover

7.1 This policy does not set out how the bank assesses a provider's own use of artificial intelligence in a service it supplies to the bank.""",
    "MTB-PRD-051": """# Meridian Trust Bank (a simulated bank, for demonstration only)
# Product terms MTB-PRD-051: Everyday Current Account, terms and fees

Version 2.0. Owner: Head of Retail Banking. Approved by the Product Committee, 3 March 2026. Next review: March 2027.

## 1. Purpose and scope

1.1 These terms apply to the Everyday Current Account of an individual customer. All amounts are in US dollars.

## 2. Monthly account fee

2.1 The monthly account fee is USD 12.00. It is charged once in each calendar month.

2.2 The fee is waived for a calendar month if the total paid into the account in the previous calendar month was at least USD 3,000.00. Payments in include salary and transfers from other people. Transfers from the customer's own accounts with the bank do not count.

2.3 Only one monthly account fee is charged in a calendar month. If a second one is charged, the extra amount is refunded once the bank has confirmed it.

2.4 The bank gives 60 days' written notice before it raises the monthly account fee.

## 3. Overdrafts

3.1 An account may be overdrawn only up to a limit the bank has agreed with the customer in writing.

3.2 When an account is overdrawn without an agreed limit, or beyond it, the bank charges an overdraft fee of USD 20.00. It is charged once in a calendar month, however many days the account is overdrawn.

3.3 The bank may refuse a payment that would overdraw the account.

## 4. Cards

4.1 A replacement debit card costs USD 9.00. There is no charge when the card has expired or is faulty.

## 5. Payments

5.1 Transfers to another account in Meridia, in US dollars, are free of charge.

5.2 The fee for a payment sent to an account outside Meridia is set in the Tariff of Charges.

## 6. Changes and complaints

6.1 A customer who disagrees with a charge may complain to the bank. The complaint is handled under the bank's complaints procedure.""",
    "MTB-PRD-052": """# Meridian Trust Bank (a simulated bank, for demonstration only)
# Product terms MTB-PRD-052: Saver Account, terms

Version 1.5. Owner: Head of Retail Banking. Approved by the Product Committee, 3 March 2026. Next review: March 2027.

## 1. Purpose and scope

1.1 These terms apply to the Saver Account of an individual customer. All amounts are in US dollars.

## 2. Interest

2.1 Interest is worked out each day on the closing balance and paid on the last day of each month.

2.2 Each part of the balance earns the rate of its tier. The first USD 5,000.00 earns 1.50 percent a year. The part above USD 5,000.00 and up to USD 25,000.00 earns 2.25 percent a year. The part above USD 25,000.00 earns 2.75 percent a year.

2.3 The bank gives 30 days' written notice before it lowers a rate.

## 3. Paying in and withdrawing

3.1 A customer may pay into the account at any time, by transfer from the customer's own accounts or from other people.

3.2 A withdrawal needs 14 days' notice, given to the bank in writing or through online banking.

3.3 A customer who asks to withdraw without giving notice may do so in a branch. The bank then takes 14 days' interest on the amount withdrawn.

## 4. Fees

4.1 There is no monthly fee on the Saver Account.

## 5. Closing the account

5.1 A customer may close the account after the notice in clause 3.2 has been given. Interest earned to the day of closing is paid with the balance.""",
    "MTB-STD-041": """# Meridian Trust Bank (a simulated bank, for demonstration only)
# Standard MTB-STD-041: Third-party security and resilience

Version 1.2. Owner: Third-Party Risk Officer. Approved by the Risk Committee, 9 June 2026. Next review: June 2027.

## 1. Purpose and scope

1.1 This standard sets out what the bank requires of a supplier before it uses the supplier's service, and each year after that. It supports policy MTB-POL-033, Technology risk and outsourcing.

1.2 A supplier is tier 1 where its service is critical under MTB-POL-033, clause 2.1, or where it holds or can read customer information. Every other supplier is tier 2.

1.3 Every requirement below applies to a tier 1 supplier. Requirements 2.1, 2.4, 5.1 and 6.1 apply to a tier 2 supplier.

## 2. Information security

2.1 The supplier holds an independent security certification or audit report dated within the last 12 months.

2.2 Customer information is encrypted at rest and in transit.

2.3 Multi-factor authentication is required for every member of the supplier's staff who can reach the bank's information, not only for administrators and not only for remote access.

2.4 The supplier tells the bank of a security incident that affects the bank within 24 hours of detecting it.

2.5 The supplier has a penetration test carried out at least once a year, and closes critical findings within 30 days.

## 3. Data

3.1 Customer information stays in Meridia unless the bank has agreed otherwise in writing. This covers backups.

3.2 The supplier lists its sub-processors and tells the bank at least 30 days before it adds or changes one.

3.3 At the end of the contract the supplier returns or deletes the bank's information within 60 days and gives a certificate.

## 4. Resilience

4.1 The supplier has a business continuity plan that was tested within the last 12 months.

4.2 The recovery time objective for a tier 1 service is no longer than four hours.

4.3 Backups are tested at least twice a year.

## 5. Contract

5.1 The contract gives the bank the right to audit the supplier.

5.2 An exit plan is agreed before the service starts.

5.3 The contract gives the bank the right to be told of sub-contracting.

5.4 A tier 1 supplier holds liability insurance of at least USD 5 million.

## 6. People

6.1 Staff who can reach customer information have passed a background check.

6.2 Staff complete security training at least once a year.

## 7. Assessment and decision

7.1 The supplier answers the bank's questionnaire and gives evidence for each answer. An answer with no evidence, or with evidence that says something else, does not meet the requirement.

7.2 Each requirement is marked met, partly met, not met or not answered, with the reason.

7.3 The Third-Party Risk Officer makes the recommendation: approve, approve with conditions, or do not approve.

7.4 A tier 1 supplier is approved by the Risk Committee, as MTB-POL-033, clause 5.1 requires. A tier 2 supplier is approved by the Head of Procurement.

7.5 A requirement that is not met can be accepted only as a recorded exception approved by the Risk Committee, with an end date.

## 8. What this standard does not cover

8.1 This standard does not set out how the bank assesses a supplier's own use of artificial intelligence in the service it supplies.""",
}


def parse(policy_id: str, text: str) -> dict:
    """One document as a record: its id, kind and title, the line of its version and owner, and its sections, each with
    its numbered clauses."""
    lines = [line for line in text.splitlines() if line.strip()]
    head = re.fullmatch(r"# (Policy|Standard|Product terms) (MTB-[A-Z]{3}-\d{3}): (.+)", lines[1])
    assert head and head.group(2) == policy_id, (policy_id, lines[1])
    sections = []
    for line in lines[3:]:
        section = re.fullmatch(r"## (\d+)\. (.+)", line)
        clause = re.fullmatch(r"(\d+\.\d+) (.+)", line)
        if section:
            sections.append({"section": section.group(1), "heading": section.group(2), "clauses": []})
        elif clause and sections:
            sections[-1]["clauses"].append({"clause": clause.group(1), "text": clause.group(2)})
        else:
            raise ValueError(f"{policy_id}: a line that is not a section or a clause: {line[:60]}")
    return {"policy_id": policy_id, "kind": head.group(1).lower(), "title": head.group(3), "issued": lines[2],
            "sections": sections}


def build_policy_library() -> dict:
    return {pid: parse(pid, text) for pid, text in TEXTS.items()}
