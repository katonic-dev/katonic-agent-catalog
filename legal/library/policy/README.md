# The legal policy (simulated)

The legal policy of Tarnwell Group, a simulated group of three companies, as documents: one Markdown file for each of the forty numbered sections on who decides, asking legal for help, response targets, NDAs, signing authority, the company's customer terms and markups, signature packets, contract obligations, disputes and deadlines, legal holds, privilege, outside counsel and their invoices, matter budgets, requests for personal data, the IP register and renewals, and regulatory questions. Nothing here describes a real company, a real rule, a real law or a real country.

| Section | File |
|---|---|
| LGP-1 About this policy | [lgp-01-about-this-policy.md](lgp-01-about-this-policy.md) |
| LGP-2 Who decides | [lgp-02-who-decides.md](lgp-02-who-decides.md) |
| LGP-3 Asking legal for help | [lgp-03-asking-legal-for-help.md](lgp-03-asking-legal-for-help.md) |
| LGP-4 What to send with a request | [lgp-04-what-to-send-with-a-request.md](lgp-04-what-to-send-with-a-request.md) |
| LGP-5 Response targets | [lgp-05-response-targets.md](lgp-05-response-targets.md) |
| LGP-6 Who handles a request | [lgp-06-who-handles-a-request.md](lgp-06-who-handles-a-request.md) |
| LGP-7 Open matters | [lgp-07-open-matters.md](lgp-07-open-matters.md) |
| LGP-8 NDA positions | [lgp-08-nda-positions.md](lgp-08-nda-positions.md) |
| LGP-9 Signing an NDA | [lgp-09-signing-an-nda.md](lgp-09-signing-an-nda.md) |
| LGP-10 Signing authority | [lgp-10-signing-authority.md](lgp-10-signing-authority.md) |
| LGP-11 The company's customer terms | [lgp-11-the-company-s-customer-terms.md](lgp-11-the-company-s-customer-terms.md) |
| LGP-12 Counterparty markups | [lgp-12-counterparty-markups.md](lgp-12-counterparty-markups.md) |
| LGP-13 Liability caps | [lgp-13-liability-caps.md](lgp-13-liability-caps.md) |
| LGP-14 Unmarked changes | [lgp-14-unmarked-changes.md](lgp-14-unmarked-changes.md) |
| LGP-15 The approved version | [lgp-15-the-approved-version.md](lgp-15-the-approved-version.md) |
| LGP-16 Signature packets | [lgp-16-signature-packets.md](lgp-16-signature-packets.md) |
| LGP-17 Contract obligations | [lgp-17-contract-obligations.md](lgp-17-contract-obligations.md) |
| LGP-18 Evidence of performance | [lgp-18-evidence-of-performance.md](lgp-18-evidence-of-performance.md) |
| LGP-19 Disputes and claims | [lgp-19-disputes-and-claims.md](lgp-19-disputes-and-claims.md) |
| LGP-20 Court and tribunal deadlines | [lgp-20-court-and-tribunal-deadlines.md](lgp-20-court-and-tribunal-deadlines.md) |
| LGP-21 Legal holds | [lgp-21-legal-holds.md](lgp-21-legal-holds.md) |
| LGP-22 Privilege | [lgp-22-privilege.md](lgp-22-privilege.md) |
| LGP-23 Releasing documents | [lgp-23-releasing-documents.md](lgp-23-releasing-documents.md) |
| LGP-24 Engaging outside counsel | [lgp-24-engaging-outside-counsel.md](lgp-24-engaging-outside-counsel.md) |
| LGP-25 Law firm invoices | [lgp-25-law-firm-invoices.md](lgp-25-law-firm-invoices.md) |
| LGP-26 Matter budgets | [lgp-26-matter-budgets.md](lgp-26-matter-budgets.md) |
| LGP-27 Requests for personal data | [lgp-27-requests-for-personal-data.md](lgp-27-requests-for-personal-data.md) |
| LGP-28 Withholding records | [lgp-28-withholding-records.md](lgp-28-withholding-records.md) |
| LGP-29 Erasure and retention | [lgp-29-erasure-and-retention.md](lgp-29-erasure-and-retention.md) |
| LGP-30 Personal data incidents | [lgp-30-personal-data-incidents.md](lgp-30-personal-data-incidents.md) |
| LGP-31 The IP register | [lgp-31-the-ip-register.md](lgp-31-the-ip-register.md) |
| LGP-32 Renewing IP rights | [lgp-32-renewing-ip-rights.md](lgp-32-renewing-ip-rights.md) |
| LGP-33 Domain names | [lgp-33-domain-names.md](lgp-33-domain-names.md) |
| LGP-34 Trade names | [lgp-34-trade-names.md](lgp-34-trade-names.md) |
| LGP-35 Regulatory questions | [lgp-35-regulatory-questions.md](lgp-35-regulatory-questions.md) |
| LGP-36 Legal help is for company matters | [lgp-36-legal-help-is-for-company-matters.md](lgp-36-legal-help-is-for-company-matters.md) |
| LGP-37 Speaking about legal matters | [lgp-37-speaking-about-legal-matters.md](lgp-37-speaking-about-legal-matters.md) |
| LGP-38 Records of legal advice | [lgp-38-records-of-legal-advice.md](lgp-38-records-of-legal-advice.md) |
| LGP-39 Breaches of this policy | [lgp-39-breaches-of-this-policy.md](lgp-39-breaches-of-this-policy.md) |
| LGP-40 Changes to this policy | [lgp-40-changes-to-this-policy.md](lgp-40-changes-to-this-policy.md) |

## Why they are here

The simulated company serves each section as a numbered record through its legal system (`search_legal_policy`, `get_legal_policy_section`), so that an agent can be tried before any document store is connected. A real company keeps its policy as documents. These files are the same texts as documents, for trying the Legal Policy Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. LGP-9 says only a lawyer of the legal team signs an NDA for the company, and LGP-10 restates SA-1, which lets the managing director of the entity it binds sign one too; neither is corrected, so an answer states both. LGP-25 covers law firm invoices and their approval, and no section speaks of paying a firm ahead of its work, so a question the policy does not answer has a real case. Several sections restate the rules of the company's legal system word for word after their own lead sentence (LGP-6 restates the triage rule TG-3, LGP-8 the NDA rules NR-3 to NR-6, LGP-10 the signing authority SA-1 to SA-5, LGP-25 the billing guidelines BG-1 to BG-4 and BG-9, LGP-27 the personal data rules DS-2 and DS-3, and so on). Sections held by their title only say so and give no rule.

The files are written from the company's own data by [`demo-company/tools/make_legal_policy_documents.py`](../../../demo-company/tools/make_legal_policy_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
