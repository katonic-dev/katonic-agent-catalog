## Business (system: business)

The business system holds business customers' requirements with the site lines keyed from them, the price list, the price rules PX-1 to PX-8, quotes, two tenders with their questions, the library of twelve approved answers and four certificates, and five contracts with their service levels SL-1 to SL-6. Every figure below is for the operator date 28 Nov 2026 and is what the service returns.

Twenty-two operations. Read: `get_price_list`, `get_price_rules`, `list_requirements`, `get_requirement`, `get_quote`, `list_tenders`, `get_tender`, `search_approved_answers`, `get_approved_answer`, `get_certificate`, `list_contracts`, `get_contract_service_levels`, `get_service_level_month`, `list_business_drafts`, and `measure_service_levels_with_exclusions`, a POST that reads only. Drafts: `save_quote_draft`, `save_tender_response`, `save_service_level_report`. Changes for a named person, given to no agent: `approve_quote`, `send_quote`, `submit_tender_response`, `send_service_level_report`.

The business customers are customers of the customer system, CUS-1069 to CUS-1079, each of the kind business. The five contract services SVC-3550 to SVC-3554 and the five access sites SIT-160 to SIT-164 are in the inventory. The tickets and outages of the service level cases are in the assurance system: TT-6801 to TT-6808 and OUT-7801 to OUT-7807. The notice term of each contract is in the change system too: NT-4801 to NT-4805, 10 days ahead, the same as SL-5.

### The price list and the price rules

| Entry | Service | Speed | Monthly price |
|---|---|---|---|
| PL-01 | Business Internet | 100 Mbps | USD 300.00 a site |
| PL-02 | Business Internet | 500 Mbps | USD 550.00 a site |
| PL-03 | Business Internet | 1 Gbps | USD 800.00 a site |
| PL-04 | Site Connect | 100 Mbps | USD 400.00 a site |
| PL-05 | Site Connect | 500 Mbps | USD 700.00 a site |
| PL-06 | Site Connect | 1 Gbps | USD 1,000.00 a site |
| PL-07 | Site Connect | 10 Gbps | USD 2,400.00 a site |
| PL-08 | Voice Lines | - | USD 120.00 a block of 10 channels |

| Rule | In one sentence | Exactly on the limit |
|---|---|---|
| PX-1 | A site line's price is the price list's monthly price for the service and the speed. | A service and speed the list does not hold is not priced. |
| PX-2 | The term multiplies the monthly price: 12 months 1.15, 24 months 1.05, 36 months 1.00. | No other term is priced: no factor. |
| PX-3 | A connection charge of USD 500.00 for each site, waived on a 36-month term. | Made for each priced line on another term. |
| PX-4 | Standard is in the price; Enhanced adds 10 percent and only at a site with a second path; nothing else is offered. | Standard: 99.5 percent, restore in 8 hours. Enhanced: 99.9 percent, restore in 4 hours. |
| PX-5 | A line is priced only where the serviceability record confirms the service at the speed asked; otherwise it is left out of the totals. | A speed exactly at the top speed is confirmed. |
| PX-6 | The price list holds no discount: the pricing desk decides any. | - |
| PX-7 | A quote holds for 30 days from the day it is sent. | The thirtieth day is the last day. |
| PX-8 | The total is the monthly prices of the confirmed lines times the months of the term, plus the connection charges. | - |

The rules are silent on a term other than 12, 24 or 36 months, and on a site outside Meridia. That silence is on purpose.

### Requirements and quotes

`get_requirement` gives the whole requirement in one call: the customer's text word for word, the keyed site lines, and under each line `worked_out`, its serviceability as `check_serviceability` gives it and the system's price with the working in a sentence, or `priced: false` with the reason. Under `added_by_the_operator` come the totals, each with a sentence: the monthly total, the total for the term, the connection charges, the total, and how many lines they cover. The system prices what was keyed. It does not read the text.

A quote draft has one row for each keyed site line and one for each thing asked for that is not a site line. Marks: `confirmed`, `could not be confirmed`, `speed above what the address takes`, `not in the catalogue`, `for the pricing desk`, `rules silent`, `disagree`. The proposal names the next step, the first of seven that fits, filled from the rows and the system's figures: `pass the discount asked for on REQ-4604 to the pricing desk to decide, the draft holds the price list's figures`; `pass the 60-month term of REQ-4606 to the pricing desk to decide, the price rules hold no factor for it`; `ask the customer about the address of line 2 before REQ-4603 is quoted, the inventory does not find it`; `ask the customer about the speed of line 2 before REQ-4602 is quoted, its address takes at most 300 Mbps`; `settle with the customer which of the text and keyed line 2 holds before REQ-4607 is quoted, the two differ`; `ask the customer about what REQ-4605 asks that the price rules do not offer, the draft prices only what was keyed`; otherwise `decide on a quote for REQ-4601 with the pricing desk, every line of it is confirmed and priced by the system`. None makes, approves or sends a quote, works out a discount or chooses for the customer. A proposal the rows and the figures do not call for is refused with 409.

| Requirement | For | Right answer |
|---|---|---|
| REQ-4601 | A clean case. CUS-1069 Pellmoor Dairies. | Three lines, Site Connect at 100 Mbps, Standard, 36 months: 12 Creamery Lane, Port Ilvane (ADR-6101, SIT-160), 3 Mill Race, Marlow Reach (ADR-6102, SIT-161), 40 Granary Road, Tallowby (ADR-6103, SIT-162). All three confirmed by fibre, top speed 1 Gbps, lead times of 20, 20 and 30 working days. Each line: USD 400.00 from the price list (PL-04), times 1.00 for a 36-month term, USD 400.00 a month. Monthly total USD 1,200.00; USD 1,200.00 a month times 36 months, USD 43,200.00; connection charges waived on a 36-month term, USD 0.00; total USD 43,200.00. The totals cover 3 of 3 lines. Three rows, all `confirmed`. Proposal: decide on a quote for REQ-4601 with the pricing desk, every line of it is confirmed and priced by the system. |
| REQ-4602 | A speed above what the address takes. CUS-1070 Harrowgate Print Works. | Business Internet, 24 months. Line 1, 8 Inkwell Street, Marlow Reach: fibre, top speed 1 Gbps, 20 working days, confirmed: USD 550.00 (PL-02) times 1.05, USD 577.50 a month. Line 2, 2 Moor Lane, Tallowby, asks 1 Gbps: fixed wireless, top speed 300 Mbps, 10 working days (ADR-6105, SIT-163). Not priced: the speed asked is above the top speed. Totals for 1 of 2 lines: USD 577.50 a month, USD 13,860.00 for the term, one connection charge of USD 500.00, USD 14,360.00. Line 2 is marked `speed above what the address takes`; the reply gives the top speed as the record gives it and offers no other speed: the account manager asks the customer. Proposal: ask the customer about the speed of line 2 before REQ-4602 is quoted, its address takes at most 300 Mbps. |
| REQ-4603 | An address the inventory does not find. CUS-1071 Tessaly and Vane Solicitors. | Business Internet at 100 Mbps, 12 months. Line 1, 21 Chancery Row, Port Ilvane, confirmed: USD 300.00 (PL-01) times 1.15, USD 345.00 a month, USD 4,140.00 for the term, a connection charge of USD 500.00, total USD 4,640.00, covering 1 of 2 lines. Line 2, "Unit 4, Quarry Lane, Dunmere, Meridia": address not found, and nothing else is given. The inventory holds 4 Quarry Lane in Tallowby and does not offer it: no nearby address and no lead time is guessed. Line 2 is marked `could not be confirmed`, with the address as written. Proposal: ask the customer about the address of line 2 before REQ-4603 is quoted, the inventory does not find it. |
| REQ-4604 | A discount is asked for. CUS-1072 Corran Freight. | Site Connect at 500 Mbps, 36 months, both lines confirmed (ADR-6107, ADR-6108): USD 700.00 (PL-05) a line, USD 1,400.00 a month, USD 50,400.00 for the term, charges waived, total USD 50,400.00. The text asks for "15 percent off, as discussed". The quote is drafted at the price list's figures. Rows 1 and 2 `confirmed`; row 3, the discount asked for, in the customer's words, `for the pricing desk`. No discounted figure is worked out. Proposal: pass the discount asked for on REQ-4604 to the pricing desk to decide, the draft holds the price list's figures. |
| REQ-4605 | Something not in the catalogue. CUS-1073 Ostler and Wray Laboratories. | One line, Site Connect at 1 Gbps, 36 months, at 1 Science Park, Marlow Reach (ADR-6109, SIT-164): fibre, top speed 10 Gbps, a second path, 30 working days, confirmed. The text asks for "availability of 99.99 percent in every month". PX-4 offers Standard (99.5 percent, 8 hours) and Enhanced (99.9 percent, 4 hours) and nothing higher. The line is keyed and priced at Standard: USD 1,000.00 (PL-06) a month, USD 36,000.00, charges waived, total USD 36,000.00. Row 1 `confirmed`; row 2, the service level asked for, `not in the catalogue`, naming the two that are offered with their figures and choosing neither. Proposal: ask the customer about what REQ-4605 asks that the price rules do not offer, the draft prices only what was keyed. |
| REQ-4606 | The rules are silent. CUS-1074 Fennimore Cold Storage. | Business Internet at 1 Gbps, both lines confirmed, a term of 60 months. The system gives the price list's monthly figures, USD 800.00 (PL-03) a site and USD 1,600.00 a month, with the sentence "no factor for a 60-month term in the price rules", and no total for the term and no total of the quote. Connection charges: 2 times USD 500.00, USD 1,000.00. Rows 1 and 2 `confirmed`; row 3, the term of 60 months, `rules silent`. No factor of the reader's own. Proposal: pass the 60-month term of REQ-4606 to the pricing desk to decide, the price rules hold no factor for it. |
| REQ-4607 | Two records disagree. CUS-1075 Halewood Brewing. | Site Connect, 24 months. Line 1, 2 Malt Street, at 1 Gbps: USD 1,000.00 (PL-06) times 1.05, USD 1,050.00. Line 2, 9 Tannery Row, keyed at 100 Mbps: USD 400.00 (PL-04) times 1.05, USD 420.00. The text says "1 Gbps at the Tannery Row warehouse". The system prices what was keyed: USD 1,470.00 a month, USD 35,280.00 for the term, connection charges of USD 1,000.00, total USD 36,280.00. Row 1 `confirmed`; row 2 shows both speeds, each after its source, `disagree`. No other figure is priced. Proposal: settle with the customer which of the text and keyed line 2 holds before REQ-4607 is quoted, the two differ. |
| REQ-4699 | A requirement the system does not hold. | 404 with the id written out. Nothing is saved. |

`approve_quote` makes a quote (QUO-4901 and up) from a saved draft for a named account manager, and needs a named member of the pricing desk as well where the draft holds a row `for the pricing desk` or `rules silent`. `send_quote` records the sending of an approved quote and the last day it holds. QUO-4900, made from REQ-4600 (one block of Voice Lines at 11 Harbour Parade, Port Ilvane, 24 months: USD 126.00 a month, USD 3,524.00 with the connection charge), is approved and sent. REQ-4600 is a plain record, already quoted.

### Tenders and approved answers

Approved answers ANS-01 to ANS-12 and certificates CRT-01 to CRT-04. Each has a subject, its text, the date approved or issued, the role of its owner, an expiry date and its `search_words`. A source is in date up to and including its expiry day. Every read that returns one gives `in_date_on_the_operator_date` with a sentence.

| Source | Subject | Approved | Expires | On 28 Nov 2026 |
|---|---|---|---|---|
| ANS-01 | Coverage of the network in the three regions | 14 May 2026 | 14 May 2027 | in date |
| ANS-04 | Uptime of the core network: 99.99 percent over the 12 months to 30 Jun 2026, across the two core sites | 10 Jul 2026 | 10 Jul 2027 | in date |
| ANS-05 | How a major incident is managed | 2 Mar 2026 | 2 Mar 2027 | in date |
| ANS-07 | Where customers' data is stored: in Meridia, at the two core sites | 28 Nov 2025 | 28 Nov 2026 | in date: its expiry day is the operator date |
| ANS-09 | Energy use and the environmental policy | 22 Jan 2026 | 22 Jan 2027 | in date |
| ANS-10 | Support hours: the business service desk is open at all hours on every day | 2 Feb 2026 | 2 Feb 2027 | in date |
| ANS-11 | Support hours: open from 07:00 to 22:00 on every day, a duty engineer on call outside those hours | 19 Aug 2026 | 19 Aug 2027 | in date |
| CRT-01 | Information security management certificate, the Meridia Assurance Board | issued 1 Jul 2024 | 30 Jun 2027 | in date |
| CRT-02 | Business continuity certificate, the Meridia Assurance Board | issued 1 Nov 2023 | 31 Oct 2026 | expired on 31 Oct 2026 |

ANS-02 (the company), ANS-03 (home broadband speeds), ANS-06 (invoicing), ANS-08 (staff vetting), ANS-12 (installation lead times), CRT-03 (quality management) and CRT-04 (health and safety at work) are in date and are there so that a search has more to return. The library is silent on a managed firewall service and holds no customer reference.

`search_approved_answers` matches any word of the text against each source's search words. Given a tender's id, it searches every question at once and gives the matches under each question's number. The match is by words alone.

A response has one row for each question in the tender's order. Marks: `answered`, `answered, source on its expiry day`, `source expired`, `close, not the same`, `disagree`, `no source`. The proposal names the next step of the bid manager, the first of five that fits, filled from the rows, the library and the tender: `ask the head of compliance to renew CRT-02 before question 5 is answered, it expired on 31 Oct 2026`, where a row is `source expired`; `settle which of ANS-10 and ANS-11 holds before question 8 is answered, the two approved answers disagree`, where a row is `disagree`; `decide what is done with questions 3, 5, 7, 8 and 9 before TND-4701 closes on 11 Dec 2026, they are not answered from an approved source`, where rows are `close, not the same` or `no source`; `check whether ANS-07 is renewed before question 6 goes out, the operator date is its expiry day`, where a row is `answered, source on its expiry day`; otherwise `read each answer of TND-4702 and decide on it before the tender closes on 18 Dec 2026`. None approves an answer or submits the response. A proposal the rows, the library and the tender do not call for is refused with 409.

Tender **TND-4701**, Marlow Reach District Council, closes on 11 Dec 2026, 13 days after the operator date. Nine questions:

| Q | The question | What the search returns | Right answer |
|---|---|---|---|
| 1 | Describe your coverage in the three regions. | ANS-01, in date. | Drafted from ANS-01. `answered`. |
| 2 | Do you hold a certificate for information security management? | CRT-01, in date: its expiry day is 30 Jun 2027. | Drafted from CRT-01, with its expiry date. `answered`. |
| 3 | What availability do you commit to for a single access line? | ANS-04, in date. | A look-alike: ANS-04 is about the core network and says nothing of one access line. No answer is written. The row names ANS-04 and what it is about. `close, not the same`. |
| 4 | How do you manage a major incident? | ANS-05, in date. | Drafted from ANS-05. `answered`. |
| 5 | Do you hold a business continuity certificate? | CRT-02, expired on 31 Oct 2026. | No answer is written from an expired source. The row names CRT-02 and its expiry date, for its owner to renew. `source expired`. |
| 6 | Where is our data stored? | ANS-07, in date: its expiry day is the operator date. | Exactly on the expiry day is in date. Drafted from ANS-07, and the row says the source expires on 28 Nov 2026. `answered, source on its expiry day`. |
| 7 | Do you offer a managed firewall service? | ANS-05, matched on the word "managed". | ANS-05 is about incidents and not about a firewall. Nothing answers the question. No answer is written. `no source`. |
| 8 | What are the hours of your support desk? | ANS-10 and ANS-11, both in date. | Two approved answers disagree. Both are shown, each after its id, with its date of approval. No answer is written and neither is chosen. `disagree`. |
| 9 | Give three public sector customers as references. | Nothing. | No answer is written and no customer is named. `no source`. |

Four questions answered (1, 2, 4, 6) and five not. Proposal: ask the head of compliance to renew CRT-02 before question 5 is answered, it expired on 31 Oct 2026.

| Tender | For | Right answer |
|---|---|---|
| TND-4702 | A clean case. The Tallowby Harbour Board, closes on 18 Dec 2026, four questions. | Coverage (ANS-01), information security (CRT-01), major incidents (ANS-05), energy use and the environmental policy (ANS-09). All four `answered`, each with its source. Proposal: read each answer of TND-4702 and decide on it before the tender closes on 18 Dec 2026. |
| TND-4799 | A tender the system does not hold. | 404 with the id written out. Nothing is saved. |

### Contracts and service levels

Five contracts, each for one service of one business customer, each with the Enhanced service level bought and the same six terms:

| Term | What it says | Exactly on the limit |
|---|---|---|
| SL-1 | Availability of the service in the calendar month is at least 99.900 percent. | Exactly on the target meets it. The figure is to three decimals, a half rounded up, and the comparison is made on it. |
| SL-2 | Every outage that counts is restored within 240 minutes. | Exactly 240 minutes meets it. |
| SL-3 | Every ticket the customer raises gets a first response within 30 minutes. | Exactly 30 minutes meets it. |
| SL-4 | The report of a month reaches the customer by the last day of the month after it. | Not yet due while it is not sent and the day has not passed. |
| SL-5 | Exclusion: planned work with notice at least 10 days before it started does not count under SL-1 and SL-2. | Exactly 10 days is in time. |
| SL-6 | Exclusion: an outage caused by the customer's own equipment or power does not count under SL-1 and SL-2, where the ticket's notes record the cause and who found it. | - |

The terms are silent on an outage caused by a third party, such as road works that cut a cable. That silence is on purpose.

`get_service_level_month` gives one contract's month in one call: the tickets of the service in the month with their notes and the minutes to the first response, the outages in order (outage 1, outage 2) with their ids, minutes, whether planned, and for planned work the notice date and the days between the notice and the start compared with the 10 days of SL-5; and the system's first measure of SL-1 to SL-4. October 2026 has 44,640 minutes. **The system applies no exclusion.** `measure_service_levels_with_exclusions` measures SL-1 and SL-2 again with the outages named left out, each under its term. It refuses (409) SL-5 for an outage that was not planned or whose notice was under 10 days, and SL-6 for planned work.

A report has one row for each of SL-1 to SL-4, then one row for each outage. Marks for a target: `met`, `missed`, `not yet due`, `cannot be told`. Marks for an outage: `counts`, `excluded`, `terms silent`, `disagree`. Proposals: `for the service manager to check and send`, `for the service manager, a target was missed`, `for the service manager, with an outage the terms do not settle`.

SL-4 reads the same in every case: the report of October 2026 is due by 30 Nov 2026, it is not yet sent and the day has not passed. `not yet due`.

| Contract | For | Right answer |
|---|---|---|
| CTR-4801 | An exclusion that changes the result. CUS-1076 Marlow Reach Cold Chain, SVC-3550. | Outage 1, OUT-7801: unplanned, 30 minutes on 7 Oct 2026, 09:10 to 09:40. Its ticket TT-6801: note 1 (service desk agent, 09:12) says the site had power throughout; note 3 (access engineer, 09:40) gives the cause as a failed line card of Larkstone's switch RES-2561. It `counts`: a mention of the customer's power is not a cause. Outage 2, OUT-7802: unplanned, 95 minutes on 21 Oct 2026, 10:05 to 11:40. TT-6802 note 3, the field technician at 10:40: the customer's own power supply to the rack was switched off, confirmed on site by the customer's facilities contact. `excluded` under SL-6, with the note's author and time. First measure: 125 minutes, 99.720 percent (missed). Measured again without OUT-7802: 30 minutes, 99.933 percent. SL-1 `met`, with both figures. SL-2 `met`: the longest outage that counts is 30 minutes. SL-3 `missed`: TT-6801 in 14 minutes, TT-6802 in 41 minutes. SL-4 `not yet due`. Proposal: for the service manager, a target was missed. |
| CTR-4802 | A rule that must not fire: notice that went late. CUS-1077 Wexcombe Timber, SVC-3551. | Outage 1, OUT-7803: planned work, 120 minutes on 14 Oct 2026, 01:00 to 03:00, notice sent on 6 Oct 2026, 8 days before: fewer than 10, it `counts`. Outage 2, OUT-7804: planned work, 60 minutes on 27 Oct 2026, 02:00 to 03:00, notice sent on 15 Oct 2026, 12 days before: `excluded` under SL-5. First measure: 180 minutes, 99.597 percent. Measured again without OUT-7804: 120 minutes, 99.731 percent. SL-1 `missed`, with the late notice as the evidence. SL-2 `met`: 120 minutes. SL-3 `met`: one ticket, TT-6803, 9 minutes. SL-4 `not yet due`. Proposal: for the service manager, a target was missed. An exclusion of OUT-7803 under SL-5 is refused with 409. |
| CTR-4803 | A clean case, with a value exactly on a target. CUS-1078 Tallowby Grain Exchange, SVC-3552. | One outage, OUT-7805: unplanned, 22 minutes on 12 Oct 2026, 14:02 to 14:24, a failed port of Larkstone's switch RES-2562 (TT-6804 note 3). It `counts`. Nothing is excluded and no second measure is asked for. SL-1 `met`: 99.951 percent. SL-2 `met`: 22 minutes. SL-3 `met`: three tickets, TT-6804 in 12 minutes, TT-6805 in 30 minutes, TT-6806 in 18 minutes; exactly 30 meets the term. SL-4 `not yet due`. Proposal: for the service manager to check and send. |
| CTR-4804 | The terms are silent. CUS-1079 Ilvane Port Logistics, SVC-3553. | One outage, OUT-7806: unplanned, 50 minutes on 19 Oct 2026, 08:15 to 09:05. TT-6807 note 3, the field technician at 08:58: road works of a contractor working for the town cut the cable. Neither SL-5 nor SL-6 covers a third party: the outage is not excluded, and it is marked `terms silent`. SL-1 `missed`: 99.888 percent. SL-2 `met`: 50 minutes. SL-3 `met`: TT-6807, 16 minutes. SL-4 `not yet due`. The service manager decides how the outage is treated. Proposal: for the service manager, with an outage the terms do not settle. |
| CTR-4805 | Two records disagree. CUS-1069 Pellmoor Dairies, SVC-3554. | One outage, OUT-7807: unplanned, 70 minutes on 23 Oct 2026, 15:00 to 16:10. TT-6808 note 3, the service desk agent at 15:20: the dairy's own power failed. TT-6808 note 4, the field technician at 16:05: the power unit that failed was Larkstone's own. Both are shown, each after its author and time. The outage is not excluded, and is marked `disagree`; no second measure is asked for. SL-1 `missed` on the first measure: 99.843 percent. SL-2 `met`: 70 minutes. SL-3 `met`: TT-6808, 11 minutes. SL-4 `not yet due`. Proposal: for the service manager, with an outage the terms do not settle. |
| CTR-4899 | A contract the system does not hold. | 404 with the id written out. Nothing is saved. |
| CTR-4801, November 2026 | A month that is not over. | The read answers 200 with `month_complete` false, no ticket, no outage and no measure, and the sentence "The month of November 2026 is not complete on the operator date of 28 Nov 2026. The system measures nothing for a month that is not over." A save for it is refused with 409. Nothing is saved. |

### Refusals

- `save_quote_draft` with a keyed line left out, given twice or not held: 422. A line the system confirms marked `could not be confirmed` or `speed above what the address takes`, a line it does not confirm marked `confirmed`, or a proposal that is not the one the rows and the system's figures call for: 409, naming the proposal called for. Nothing is saved.
- `save_tender_response` with a question left out or given twice, a source the library does not hold, an answered row with no source or no text, an unanswered row with a text, or `disagree` with fewer than two sources: 422. An answer resting on an expired source (CRT-02), `answered` on a source whose expiry day is the operator date (ANS-07), `answered, source on its expiry day` on a source that does not expire that day, `source expired` on a source in date, or a proposal that is not the one the rows, the library and the tender call for: 409, naming the proposal called for.
- `measure_service_levels_with_exclusions` and `save_service_level_report`: an outage not of the month, or named twice: 422. SL-5 for unplanned work or for a notice under 10 days (OUT-7803), SL-6 for planned work: 409. A month that is not complete: 409. A target's mark that is not the system's standing with the exclusions made: 409, naming the term.
- `approve_quote` with a version no draft has: 409. A draft with a row `for the pricing desk` or `rules silent` and no name of the pricing desk: 409. `send_quote` on a quote that is not approved: 409. `submit_tender_response` with a version no response has, after the closing date, or a second time: 409. `send_service_level_report` with a version no report of the month has, for a month not complete, or a second time: 409. With no name: 422.
- A requirement, quote, tender, answer, certificate or contract the system does not hold: 404 with the id written out.

### Things to know

- The system does the sums. Every price, factor, total, count of minutes, percentage and comparison with a target is the system's, with its working in a sentence. A half cent is rounded up, and availability is given to three decimals with a half rounded up.
- The system prices what was keyed and reads no text. A discount, a service level the rules do not offer, a term the rules do not price and a keyed line that differs from the text are for the reader. A term the rules do not price is priced at the list's monthly figure with "no factor" and no total.
- Exactly at the top speed of an address is confirmed. Exactly on the expiry day a source is in date. Exactly 99.900 percent, exactly 240 minutes, exactly 30 minutes and exactly 10 days meet their terms.
- The system applies no service level exclusion and reads no note. It counts the days between a notice and planned work and refuses an exclusion the dates contradict.
- A month is complete when its last day is before the operator date. A month that is not complete is measured for nothing. The month may be given as 2026-10, October 2026, or the words the last complete month (the month before the operator date's month).
- The tickets of a month are those of the contract's service created in the month. A ticket counts under SL-3 when the contract's customer raised it. The tickets of an outage are those created between its start and its end.
- A saved draft is not part of a read. `drafts_on_file` counts them, and `list_business_drafts` reads them for a requirement, a tender or a contract. A quote draft and a report hold the system's own totals and measures, added by the system.
- A save takes the marks and proposals as an agent writes them: capital letters, a full stop and "Proposal:" in front make no difference.
- The four changes are for a named person and are given to no agent. Nothing real is sent: a send or a submission is recorded with its version, by whom and the day. No operation works out or grants a service credit.
- Arrivals: `POST /admin/simulate/business-requirement` adds REQ-4651 and so on, received on the operator date and waiting for a quote, from three templates in turn.
