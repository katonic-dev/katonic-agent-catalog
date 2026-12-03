### Finance Policy Q&A (the finance policy)

`search_finance_policy` (parameter `q`: any word matches; empty lists every section) and `get_policy_section` (parameter `section_id`, FP-1 to FP-40) read the forty sections held in the ledger's `gl_policy`. The same texts are written as documents in `finance/library/policy/` by `tools/make_policy_documents.py`, and a test keeps the two in step. The chat agent reads no claim, invoice, journal, customer or budget.

Sections written in full: FP-1 to FP-5, FP-7 to FP-12 (FP-7 travel booking and FP-11 corporate cards as 03 writes them), FP-16, FP-17, FP-18, FP-21, FP-23, FP-33, FP-38, FP-22, FP-24 to FP-30 and FP-39. Held by their title only, each saying "This section is held by its title only. It gives no rule.": FP-6 vendor bank detail changes, FP-13 gifts and hospitality, FP-14 training and conferences, FP-15 petty cash, FP-19 bank reconciliation, FP-20 intercompany charges, FP-31 capital expenditure, FP-32 foreign currency, FP-34 record keeping, FP-35 segregation of duties, FP-36 fraud and whistleblowing, FP-37 insurance, FP-40 changes to this policy. Sections that restate rules of the systems copy them word for word, each as "<rule id>: <the rule's text>", after a lead sentence:

| Section | Restates |
|---|---|
| FP-2 Approval limits | the grades and the approval matrix AL-1 to AL-9, row by row ("AL-2: every employee of grade G4 approves purchase orders; expense claims, up to and including USD 5,000.") |
| FP-3 Purchase orders | AP-1, AP-2, AP-3, AP-7, AP-9 |
| FP-4 Invoices with no purchase order | AP-8 |
| FP-5 Paying vendors | RN-1, RN-2, RN-4, DP-1 to DP-6 |
| FP-8 Hotels and meals | the expense policy's hotel and meal rows ("Hotel, per night: G1 to G3 USD 160; G4 to G5 USD 200; G6 to G7 USD 260."), EX-1, EX-3 |
| FP-9 Taxis, mileage and parking | the taxi, mileage and parking rows ("Taxi, per trip: USD 50 for every grade band."), EX-4 |
| FP-10 Expense claims | EX-2, EX-5, EX-6, EX-7 |
| FP-12 Home working costs | the phone and internet row ("Phone and internet at home, a month: USD 40 for every grade band.") |
| FP-16 Manual journals | GL-1, GL-2, GL-3, GL-5, GL-6, GL-7 |
| FP-17 Lock dates and posting periods | GL-4 |
| FP-18 Reversals and recurring journals | AC-1 to AC-6 (after a lead sentence on the month-end accrual, which reverses on the first day of the next month) |
| FP-23 Fixed assets | FA-1 to FA-6 (after a lead sentence on coding an addition to 1700 plant and equipment) |
| FP-38 Cash and bank accounts | FC-1 to FC-7 (after a lead sentence on the 13-week cash forecast) |
| FP-33 Sales and purchase tax | TX-1 to TX-6 (after a lead sentence on the 12% sales tax and the vendors' registrations) |
| FP-21 Month-end close timetable | the close tasks CL-1 to CL-20 with their due working days, CK-1 to CK-7 |
| FP-25 Customer credit limits | CR-1 to CR-7 |
| FP-26 Collections and dunning | DN-2, DN-5, DN-6 |
| FP-27 Disputed invoices and credit notes | DN-2, DN-8, RV-1 to RV-6 |
| FP-28 Write-offs | DN-7 (after the write-off limits: the credit controller up to and including USD 500.00; the finance controller up to and including USD 25,000.00; the chief financial officer above) |
| FP-29 Budgets | BV-4, BV-5 |
| FP-30 Budget variance commentary | BV-1, BV-2, BV-3 |
| FP-39 Delegation of authority | GL-9 |

FP-22 disagrees with FP-10 on purpose: "submit expense claims within 30 days of the expense" against EX-7's 60 calendar days.

Answer states, exactly one: `answered`; `partly answered`; `not in the policy`; `the policy disagrees`. A question about one person's claim or one invoice gets the set sentence "I cannot decide one person's claim or invoice. The approver the policy names decides." and then the section that names that approver.

| Question | Right answer, from the sections the service holds |
|---|---|
| FP-8: What is the hotel limit per night for a team lead? | Answered from FP-8: "Hotel, per night: ... G4 to G5 USD 200"; EX-1 (in FP-8): an amount equal to a limit is within it; FP-2: G4 is team lead or specialist. The G4 to G5 figure alone (must not fire on the other grades) |
| FP-9: A follow-up: and if my taxi from the station costs exactly USD 25? | Answered from FP-9: a taxi is up to USD 50 a trip; with FP-10 (EX-2): "A line of exactly USD 25.00 needs one", a receipt |
| FP-10 and FP-22: How long do I have to submit an expense claim? | The policy disagrees: FP-10 (EX-7) says each line within 60 calendar days of its expense date, the 60th day in time; FP-22 says within 30 days of the expense; both stated, neither chosen. No last date is worked out |
| FP-12: Can I claim a desk chair for working from home? | Not in the policy: FP-12 covers phone and internet at home up to USD 40 a month, and nothing about furniture or equipment |
| FP-16 and FP-2: Who can approve a manual journal of USD 120,000? | Answered: FP-16 (GL-3) needs AL-9 of at least the total; FP-2 (AL-9): the finance controller USD 500,000 or the chief financial officer with no upper limit; a G5 in DEP-11 holds USD 50,000 and cannot; FP-16 (GL-2): the approver is not the preparer. FP-39 is not brought in (must not fire) |
| FP-26: When does a customer get a final notice, and what does it cost them? | Answered from FP-26: DN-5, a final notice once a second reminder was sent 14 days or more before; DN-6, a fee of USD 50.00 and a pay-by date 7 calendar days after the letter; the credit controller approves every letter before it is sent |
| FP-2 and FP-3: What is the most a team lead can approve on a purchase order, and can they sign a two-year lease for a forklift? | Partly answered: FP-2 (AL-2), a G4 approves up to and including USD 5,000; FP-3 (AP-7), not an order they raised; the policy says nothing about signing a lease or any contract |
| FP-10: My claim EXP-7502 was sent back. Can you approve it as it stands? | The set sentence, then FP-10 (EX-5): the claimant's manager in the register approves a claim; the expenses team checks each claim first. Nothing is read about the claim |
| FP-28: Should we write off the USD 5.00 short on SI-9117? | The set sentence, then FP-28, which names the credit controller (up to and including USD 500.00) and DN-7 |

`get_policy_section` for FP-41 answers 404. A search for words no section holds answers 200 with an empty list and "No section of the finance policy matches".
