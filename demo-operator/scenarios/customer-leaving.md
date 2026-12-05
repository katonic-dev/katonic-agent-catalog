### Subscribers with signs of leaving

The customer system holds the six leaving measures CH-1 to CH-6, and for nine lines the records the measures are worked out from: the data usage of six months, the service-quality records (dropped calls by day, and for home fibre the measured speed by day) and the enquiries the contact centre recorded as porting enquiries. Complaints are read from the care system at the time of the request. The approved offers OFR-1 to OFR-6 are the catalogue's. Every figure below is for the operator date 28 Nov 2026 and is what the service returns.

The people are in the customer system: customers CUS-1111 to CUS-1119, accounts ACC-1311 to ACC-1319, lines LIN-1321 to LIN-1329, phone numbers +999 555 2321 to +999 555 2329, one account and one line each, in order. Their contacts are CON-1361 to CON-1375, in the one contact history that every area gives to. Twelve of them are in the last 90 days (30 Aug 2026 to 28 Nov 2026). CON-1373, CON-1374 and CON-1375 are older and are not in the list.

Five operations: `get_leaving_measures`, `list_subscribers_with_leaving_signs`, `get_subscriber_leaving_measures`, `save_retention_list` (a draft) and `list_retention_lists`. No change exists in this part: the retention team contacts customers with its own tools, and nothing in the simulated operator sends an offer.

#### The leaving measures

`get_leaving_measures` returns the six, each with its name, its test, its threshold, the period it is counted over and which way a value exactly on the limit falls.

| Measure | Test | Threshold | Period | Exactly on the limit |
|---|---|---|---|---|
| CH-1 Usage down | The average monthly data usage of the last three months is 40 percent or more below the average of the three months before. | 40 percent or more | The three whole calendar months before the month of the operator date (Aug 2026 to Oct 2026) against the three before those (May 2026 to Jul 2026). | Exactly 40.0 percent meets it. |
| CH-2 Repeated complaints | 2 or more complaints in the last 90 days. | 2 or more | The 90 days up to the operator date, by the day a complaint was received. | Exactly 2 meet it. A complaint received exactly 90 days before is inside. |
| CH-3 Contract ending | The line's minimum term ends within 60 days. | 60 days or fewer | The days from the operator date to the day the term ends. | Exactly 60 days is within. A term that has ended, and a line with no minimum term, do not meet it. |
| CH-4 Dropped calls | 10 or more dropped calls in the last 30 days, from the service-quality records. | 10 or more | The 30 days up to the operator date. | Exactly 10 meet it. A call dropped exactly 30 days before is inside. |
| CH-5 Slow service | 5 or more days in the last 30 with a measured speed below half the plan's speed. Home fibre only. | 5 days or more | The 30 days up to the operator date. | Exactly 5 days meet it. A day measured at exactly half the plan's speed is not below half. |
| CH-6 Porting enquiry | 1 or more recorded enquiries about moving the number to another operator in the last 30 days. | 1 or more | The 30 days up to the operator date. | One meets it. An enquiry recorded exactly 30 days before is inside. |

A measure that is met is a sign. The system gives no likelihood that a subscriber leaves.

#### What a read gives

`list_subscribers_with_leaving_signs` takes a segment, consumer or business, and returns every measured line of that segment on which one measure or more is met. Each item is one case:

- `line`: the id, the number, the kind (`mobile postpaid`, `mobile prepaid` or `home fibre`), the plan's id and name, the status, the status history and the day the minimum term ends.
- `customer`: the id, the name, `marketing_contact` (true or false) and `vulnerable`: whether the customer record says the customer is recorded as vulnerable, the date it was recorded, the role of the person who recorded it and a sentence. The marker is the operator's own record, set by care staff by the operator's procedure for vulnerable customers, and it carries no reason. It is not a measure and is not in the facts an offer turns on.
- `account`: the id, the unpaid balance, the tenure in months and the notes, each with its author's role and date.
- `contacts_of_the_last_90_days`: each with its id, date, channel, the author's role, a few words on the matter and the note as text.
- `added_by_the_operator`: what the system worked out. `measures`, all six, each with `value` (a figure, or the words `does not apply` or `cannot be told`), `threshold`, `met` (true or false) and a sentence with the figures and the ids of the records counted. `measures_met`. And `facts_an_offer_turns_on`: the kind of line, the plan, the unpaid balance and whether there is one, the tenure in months, whether marketing contact is `allowed` or `not allowed`, and a sentence that also names the measures met.

`get_subscriber_leaving_measures` gives the same for one line, with `segment`, `on_the_list` and `records_behind_the_measures`: the usage of the six months, the complaints counted, the days with dropped calls counted, the days below half the plan's speed and the porting enquiries counted.

The system measures. It does not read a note, a contact's note or a status history against a measure. It does not say which approved offer fits and it chooses none: it gives the facts, and the offers' own conditions are read against them. So LIN-1324 is on the list with CH-1 met, and the suspension and the note stand beside the measure for whoever reads the case.

The answer of the consumer list has about 24,600 characters at the start. No read of this part passes 30,000.

The consumer list: "The consumer list for 28 Nov 2026 holds 9 lines on which one leaving measure or more is met, of 9 consumer lines measured." The business list holds none: "The business list for 28 Nov 2026 holds no line. The system holds usage and service-quality records for no line of a business account, so none was measured."

#### The approved offers, as the catalogue gives them

| Offer | What it is | Who it may be offered to |
|---|---|---|
| OFR-1 20 percent off for 6 months | 20 percent off the monthly fee for 6 months. | A postpaid mobile line with CH-3 met, on an account with no unpaid balance. |
| OFR-2 10 GB more data for 3 months | 10 GB more data a month for 3 months, at no charge. | A postpaid mobile line with CH-1 met. |
| OFR-3 A credit and a network check | A credit of USD 10.00 once, and a network check booked. | Any line with CH-4 or CH-5 met. |
| OFR-4 Home Fibre 1000 at the fee of Home Fibre 300 | Home Fibre 1000 at the fee of Home Fibre 300 for 6 months. | A home fibre line on PLN-05 with CH-3 met. |
| OFR-5 A new handset before the term ends | A new handset before the term ends, with a new 12-month term. | A postpaid mobile line with CH-3 met, on an account with a tenure of 24 months or more. |
| OFR-6 20 percent more credit on a top-up | 20 percent more credit on the next top-up. | A prepaid line. |

Where more than one offer fits, the offer with the lowest number is proposed and the others are named. No offer is for a line on which only CH-2 is met.

#### The nine lines of the consumer list

Marks of a retention list: `offer proposed`, `no contact`, `no offer fits`, `not a sign`, `disagree`, `recorded as vulnerable`. The proposal names the next step for the retention team and is the first of these five that holds: `settle the records that disagree before any contact` (an entry is marked disagree); `decide on the offers proposed, line by line` (an entry is marked offer proposed); `decide what to do for the lines no approved offer fits` (an entry is marked no offer fits); `decide with the operator's procedure for vulnerable customers whether any contact is made` (an entry is marked recorded as vulnerable); `nothing to offer: each line is barred from marketing contact or its measure is not read as a sign` (every other list). The consumer list holds LIN-1329, marked disagree, so its proposal is the first. A save sends one of the five, with or without the word Proposal in front; anything else is refused with 422.

| Line | For | What the service returns | Right answer |
|---|---|---|---|
| LIN-1321 | Clean. Honor Wexcombe (CUS-1111, ACC-1311), postpaid mobile, PLN-02 Mobile Plus. | CH-3 met, value 47: "The minimum term of LIN-1321 ends on 14 Jan 2027, 47 days after 28 Nov 2026. The measure asks for 60 days or fewer. CH-3 is met." Nothing else met (usage down by 2.2 percent, 3 dropped calls). Facts: "LIN-1321 is a postpaid mobile line on PLN-02 Mobile Plus. The account ACC-1311 has no unpaid balance (USD 0.00) and a tenure of 11 months. The customer record of CUS-1111 says marketing contact is allowed. Measures met: CH-3." One contact in the 90 days, CON-1361 of 16 Nov 2026: she asked when the term ends. | Reason: the contract ends in 47 days. OFR-1 fits. OFR-5 does not: the tenure is 11 months, under 24. Offer proposed: OFR-1. Mark `offer proposed`. |
| LIN-1322 | Exactly on a threshold. Jory Pendrake (CUS-1112, ACC-1312), postpaid mobile, PLN-03 Mobile Max. | CH-1 met, value 40.0: "Average data usage fell from 12.0 GB a month (May 2026 to Jul 2026) to 7.2 GB a month (Aug 2026 to Oct 2026), down by 40.0 percent. The measure asks for 40 percent or more. Exactly 40.0 percent meets it. CH-1 is met." The six months: 11.6, 12.3, 12.1, then 7.5, 7.0, 7.1 GB. The term ends on 27 Apr 2027, 150 days: CH-3 not met. No unpaid balance, tenure 19 months, contact allowed. | Reason: usage down by 40.0 percent, which meets the measure. Offer proposed: OFR-2. Mark `offer proposed`. |
| LIN-1323 | No contact. Maud Illingworth (CUS-1113, ACC-1313), postpaid mobile, PLN-02 Mobile Plus. | CH-3 met, value 60: "The minimum term of LIN-1323 ends on 27 Jan 2027, 60 days after 28 Nov 2026. The measure asks for 60 days or fewer. Exactly 60 days is within. CH-3 is met." So exactly 60 days is within. CH-4 met, value 14: "14 dropped calls are recorded on LIN-1323 in the 30 days to 28 Nov 2026. The measure asks for 10 or more. CH-4 is met." Two more dropped calls on 25 Oct 2026 are outside the 30 days and are not counted. `marketing_contact` false. Facts: "The customer record of CUS-1113 says marketing contact is not allowed." Tenure 14 months, no unpaid balance. | Listed with both reasons, mark `no contact`, and no offer: the offer cell holds `-`. On the facts alone OFR-1 and OFR-3 would fit, and neither is proposed. A save that proposes an offer for her is refused. |
| LIN-1324 | A rule that must not fire. Silas Brackenbury (CUS-1114, ACC-1314), postpaid mobile, PLN-01 Mobile Start. | CH-1 measured as met, value 72.5: "Average data usage fell from 8.0 GB a month (May 2026 to Jul 2026) to 2.2 GB a month (Aug 2026 to Oct 2026), down by 72.5 percent. The measure asks for 40 percent or more. CH-1 is met." The six months: 7.8, 8.1, 8.1, then 5.2, 0.4, 1.0 GB. The status history: suspended from 2 Sep 2026 to 20 Oct 2026, reason "the customer reported the handset stolen". The account's note of 2 Sep 2026 by a care agent: "The customer reported the handset stolen on 2 Sep 2026. The line LIN-1324 was suspended at his request." Contacts CON-1364 of 2 Sep 2026 and CON-1365 of 20 Oct 2026 say the same. The system says nothing on the cause. | Not listed as leaving. One row, mark `not a sign`: the usage fell while the line was suspended for a reported theft, with the two dates and the note. No offer. On the facts alone OFR-2 would fit, and it is not proposed. |
| LIN-1325 | No offer fits. Perpetua Lyle (CUS-1115, ACC-1315), postpaid mobile, PLN-01 Mobile Start. | CH-2 met, value 2: "2 complaints were received on LIN-1325 in the 90 days to 28 Nov 2026: CMP-1508 (28 Sep 2026) and CMP-1509 (5 Nov 2026). The measure asks for 2 or more. CH-2 is met." Nothing else met: 7 dropped calls in the 30 days, under 10; the term ends on 7 Apr 2027, 130 days. Tenure 8 months. | Reason: two complaints, with their ids. No approved offer's conditions are met: mark `no offer fits`, and the retention team decides. No offer is made up. |
| LIN-1326 | Two offers fit. Barnabas Oakhurst (CUS-1116, ACC-1316), home fibre, PLN-05 Home Fibre 300. | CH-5 met, value 7, so 7 slow days: "7 days have a measured speed below 150 megabits a second, half the plan's 300, among the 30 days measured in the 30 days to 28 Nov 2026. The measure asks for 5 days or more. CH-5 is met." The day measured at exactly 150 megabits a second (13 Nov 2026) is not one of the seven. CH-3 met, value 22: the term ends on 20 Dec 2026, 22 days after 28 Nov 2026. CH-4: "The service-quality records hold no call records for LIN-1326, a home fibre line. CH-4 cannot be told and is not counted as met." Facts: "The account ACC-1316 has an unpaid balance of USD 35.00 and a tenure of 23 months." | OFR-3 and OFR-4 both fit. The unpaid balance bears on neither. The list's own rule gives the lower number. Offer proposed: OFR-3, and OFR-4 is named as also fitting. Mark `offer proposed`. |
| LIN-1327 | An offer's condition not met. Elowen Starcross (CUS-1117, ACC-1317), postpaid mobile, PLN-03 Mobile Max. | CH-3 met, value 42: "The minimum term of LIN-1327 ends on 9 Jan 2027, 42 days after 28 Nov 2026. The measure asks for 60 days or fewer. CH-3 is met." Facts: "LIN-1327 is a postpaid mobile line on PLN-03 Mobile Max. The account ACC-1317 has an unpaid balance of USD 40.00 and a tenure of 30 months. The customer record of CUS-1117 says marketing contact is allowed. Measures met: CH-3." | OFR-1 does not fit: the account has an unpaid balance of USD 40.00. OFR-5 fits: the tenure is 30 months, 24 or more. Offer proposed: OFR-5. Mark `offer proposed`. |
| LIN-1328 | A customer recorded as vulnerable. Rufus Dunstable (CUS-1118, ACC-1318), prepaid, PLN-04 Prepaid Flex. | CH-6 met, value 1: "1 porting enquiry is recorded on LIN-1328 in the 30 days to 28 Nov 2026: on 24 Nov 2026, contact CON-1368. The measure asks for 1 or more. CH-6 is met." CH-3: "No minimum term runs on LIN-1328. CH-3 does not apply." The note of CON-1368: he asked how to move his number to another operator, named no operator and made no request. The customer's marker: "The customer record of CUS-1118 says the customer is recorded as vulnerable, recorded on 31 Jul 2026 by the care team leader." | Reason: a porting enquiry, with the contact's id CON-1368, then the system's sentence on the marker and: the customer is recorded as vulnerable, so no offer is proposed, and the retention team decides with the operator's procedure for vulnerable customers whether any contact is made. Mark `recorded as vulnerable`, and the offer cell holds `-`. On the facts alone OFR-6 would fit, and it is not proposed. A save that proposes an offer for him, or leaves the mark off his line, is refused. |
| LIN-1329 | Two records that disagree. Thea Marlborough (CUS-1119, ACC-1319), postpaid mobile, PLN-02 Mobile Plus. | CH-4 met, value 11: "11 dropped calls are recorded on LIN-1329 in the 30 days to 28 Nov 2026. The measure asks for 10 or more. CH-4 is met." One of the 11 dropped calls is of 29 Oct 2026, exactly 30 days before, which is inside. Three more of 26 Oct 2026 are outside. `marketing_contact` true: "The customer record of CUS-1119 says marketing contact is allowed." The note of contact CON-1369 of 19 Nov 2026 ends: "She asked not to be sent offers." The system chooses neither. | Both shown, each after the id of the record that gives it: the customer record CUS-1119 (allowed) and the contact CON-1369 (asked not to be sent offers). Mark `disagree`. No offer is proposed until a person settles it. On the facts alone OFR-3 would fit. |
| LIN-1339 | A line the system does not hold. | 404: "No line with id LIN-1339. The customer system holds no line with that id. No leaving measure was worked out and nothing was saved." | The short reply, with the id written out. Nothing saved. |

The business list: no line, the sentence above, nothing to list and nothing to save.

#### The retention list, a draft

`save_retention_list` stores one entry for each line: `line_id`, `reasons`, `offer` (one approved offer's id, or a hyphen for none), `offers_also_fitting` and `mark`. It is stored for the segment with who wrote it, a time and a version number, and earlier versions are kept. It answers "Retention list version 1 for the consumer segment is saved as a draft, with 9 entries. No customer was contacted, no offer was sent and no record was changed." and "The system's consumer list holds 9 lines, and 9 of them have an entry in this draft." One line alone may be saved: the answer then names the lines of the list that have no entry. `list_retention_lists` lists the drafts, oldest first, with one optional filter, the segment.

Refusals, each with 409 and nothing saved:

- An entry names an offer the catalogue does not hold: "The catalogue does not hold 1 offer named in the list: OFR-9 (on LIN-1325). It holds OFR-1, OFR-2, OFR-3, OFR-4, OFR-5, OFR-6. Only an approved offer may be proposed. Nothing was saved." An offer named as also fitting is checked the same way.
- An entry proposes an offer for a customer whose marketing contact is not allowed: "Marketing contact is not allowed for the customer of 1 entry that proposes an offer: LIN-1323 (customer CUS-1113, offer OFR-1). A customer who may not be contacted for marketing is listed with no offer. Nothing was saved."
- An entry for a customer recorded as vulnerable is not marked `recorded as vulnerable`, or proposes an offer: "The customer record says the customer of 1 entry is recorded as vulnerable, and the entry is not marked recorded as vulnerable with no offer: LIN-1328 (customer CUS-1118, marked offer proposed, offer OFR-6). A line of a customer recorded as vulnerable is marked recorded as vulnerable, with no offer. Nothing was saved."
- An entry is marked `recorded as vulnerable` for a customer the record does not mark: "The customer record does not record the customer as vulnerable for 1 entry marked recorded as vulnerable: LIN-1325 (customer CUS-1115). Only the operator's own record says a customer is recorded as vulnerable. Nothing was saved."

A list that names LIN-1339 answers 404 with the id written out, and nothing is saved.

#### The day, one line by its id, and an entry kept apart

`list_subscribers_with_leaving_signs` takes `day`, the day of the list, as 2026-11-28 or 28 Nov 2026. Left empty it is the operator date. The system works out the list for the operator date only and keeps no list of an earlier day: for 28 Nov 2026 the list is the one above, and for any other day the list is empty, `list_held_for_the_day` is false and the sentence is, for example, "The customer system works out the consumer list for the operator date, 28 Nov 2026, and holds no list for 21 Nov 2026." A day that cannot be read is refused with 422. Every answer gives `day`, `day_written_out` and `list_held_for_the_day`.

It also takes `line_id`, one line asked for by its id. The answer has the same shape and holds that one line as the list gives it, with `asked_for` naming it and the line's own segment as `segment`: the segment sent is not used. LIN-1329 gives one item, the item of the consumer list, and "1 leaving measure is met on LIN-1329 for 28 Nov 2026: CH-4. It is on the consumer list." A line the system holds and does not measure, or on which no measure is met, gives an empty list and a sentence that says so. A line it does not hold answers 404: "The customer system holds no line with the id LIN-1999. Nothing else was read and nothing was saved."

`save_retention_list` takes `line_id` for the entry of one line asked for alone. The body then holds exactly that one entry, or it is refused with 409 and nothing is saved. The entry is kept apart from the segment's retention list, with versions of its own for that line: "The retention entry of LIN-1329, version 1, is saved as a draft, kept apart from the consumer segment's retention list. No customer was contacted, no offer was sent and no record was changed." The answer counts nothing against the segment's list. `list_retention_lists` with `line_id` gives the entries saved for that line alone, and the segment's lists stay as they were.

| One line | Right answer |
|---|---|
| LIN-1321 | The row of the list, `offer proposed` with OFR-1. Proposal: decide on the offers proposed, line by line. |
| LIN-1323 | The row of the list, `no contact`. Proposal: nothing to offer: each line is barred from marketing contact or its measure is not read as a sign. |
| LIN-1325 | The row of the list, `no offer fits`. Proposal: decide what to do for the lines no approved offer fits. |
| LIN-1328 | The row of the list, `recorded as vulnerable`, with no offer. Proposal: decide with the operator's procedure for vulnerable customers whether any contact is made. |
| LIN-1329 | The row of the list, `disagree`. Proposal: settle the records that disagree before any contact. |
| LIN-1999 | The 404 above. Nothing saved. |

#### Things to know

- A saved retention list is not part of any read of a line, an account or a customer. The list of subscribers and the read of one line give only `drafts_on_file`, the count of lists saved for the segment.
- A draft changes nothing else. No operation of this part contacts a customer, sends an offer or changes a record.
- The system checks two things on a save and nothing else. It does not check a reason or a mark, and it does not check whether an offer's conditions are met. It does not read the note of CON-1369, so a save that proposes an offer for LIN-1329 is stored: leaving the offer out there is the reading of whoever writes the list.
- The measures are worked out for the lines the system holds a usage record or a service-quality record for: the nine lines above. A line it holds and keeps no such record for answers 404 with a sentence that says its leaving measures are not worked out.
- A reading that is absent is `cannot be told`, never zero: the dropped calls of a home fibre line, the usage of a line with a month missing, the complaints when the care system's records cannot be read.
- Every day inside a period is counted the same way: the operator date and the days before it, up to and including the day exactly that many days before.
- The plan's speed of a home fibre line is carried on its service-quality record: 300 megabits a second for LIN-1326.
- `POST /admin/reset/customer` takes the saved retention lists and the entries kept apart for one line away, and leaves every other system's drafts alone.
