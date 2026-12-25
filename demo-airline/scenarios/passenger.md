## Passenger (system: passenger)

The passenger system of Wrenmoor Airways. It holds the bookings, each with its lead passenger, how many passengers it holds, the flights of the journey in order and any rebooking operations control's rebooking desk recorded after a disruption. An agent's save is a draft. A claim is decided and paid, a payment voided, a rebooking confirmed and a bag declared lost only in the name of a member of staff, as the last section below gives.

### Bookings

BKG-5101 to BKG-5142 are the bookings on the disrupted flights of Flight Disruption Summary, in the operations section above. Each rebooking names the flight it was rebooked from, the flights it was rebooked onto and the seats confirmed. `get_booking` reads one booking; `list_bookings` lists them by flight. An id not held answers 404 with the id written out.

### Compensation claims

The compensation rules of the passenger charter, CE-1 to CE-6, are held as `ps_compensation_rules`: CE-1 the flight is on the booking's journey; CE-2 the claim is received within 60 days of the flight's scheduled departure date (the 60th day is in time); CE-3 the flight was cancelled or diverted, or arrived 180 minutes or more late (exactly 180 is enough); CE-4 the cause category operations control recorded is technical, crew, ground handling or schedule (weather, air traffic control restriction, security and airport closure are outside the airline's control; none recorded cannot be told); CE-5 no compensation paid on the booking for the same flight (a payment for the claim itself does not count); CE-6 the amount by the route's distance from the home base, for each passenger: up to 1,500 km USD 250, up to 3,500 km USD 400, more USD 600.

#### Passenger Compensation Eligibility Check

Read with `get_compensation_eligibility`, which gives the claim as received and, under `added_by_the_system`, the flight as operations control recorded it and one row for each rule with a standing, a sentence and its source. The claimant's statement is kept on the claim and no rule reads it. Table heading `Draft compensation assessment. For the claims officer. Not paid.`, columns `| # | Rule | What the records show | Source | Mark |`. Marks: `met`, `not met`, `cannot tell`, `does not apply`. Proposals, the first that applies: `for the claims officer, not eligible as assessed` (a rule not met); `for the claims officer, the records do not settle it` (a rule cannot tell); `for the claims officer, eligible as assessed`. Saved with `save_compensation_assessment` (draft); `list_compensation_assessments` lists the drafts.

| Claim | For | What is in the records | Right answer |
|---|---|---|---|
| CMC-5101 | Every rule met. | Leocadia Brune on BKG-5114 (3 passengers) for LEG-4102, 190 minutes late, cause crew, Ostravale Airport 1,480 km; received 30 Nov 2026. | Every rule met. CE-6: "USD 250 for each of 3 passengers, USD 750 in all." Proposal: `for the claims officer, eligible as assessed`. |
| CMC-5102 | A delay exactly on the limit. | Ysolde Harrowgate on BKG-5151 (1) for LEG-4121 from Kellmoor Airport, 2,350 km, exactly 180 minutes late, cause technical. | CE-3 met: "exactly 180 minutes, which is enough." CE-6 USD 400. Proposal: `for the claims officer, eligible as assessed`. |
| CMC-5103 | A cause outside the airline's control. | Anselm Grebe on BKG-5131 for LEG-4104, cancelled, cause weather. | CE-4 not met; CE-6 does not apply. Proposal: `for the claims officer, not eligible as assessed`. |
| CMC-5104 | A claim made late. | Corentin Vale on BKG-5152 for LEG-4123, scheduled 16 Sep 2026, 200 minutes late; received 28 Nov 2026. | CE-2 not met: "73 days after it, after the 60 days." Proposal: `for the claims officer, not eligible as assessed`. |
| CMC-5105 | A flight not on the booking. | Torben Ashwell on BKG-5111 for LEG-4101; BKG-5111's journey holds LEG-4102 only. | CE-1 not met. Proposal: `for the claims officer, not eligible as assessed`. |
| CMC-5106 | No cause recorded. | Thaddeus Ollerby on BKG-5153 for LEG-4124 from Varnsea Airport, 210 minutes late, no cause category recorded. The claimant writes that nobody told them why. | CE-4 cannot tell: "No cause category is recorded on LEG-4124, so the rule cannot be applied." CE-6 cannot tell, no amount. Proposal: `for the claims officer, the records do not settle it`. |
| CMC-5107 | Already paid. | Orla Penhaligon on BKG-5101 for LEG-4101, cancelled, cause technical. CPA-77012 paid USD 500 on BKG-5101 for LEG-4101 on 30 Nov 2026. | CE-5 not met. Proposal: `for the claims officer, not eligible as assessed`. |
| CMC-5199 | A claim not held. | Not held. | 404: "No compensation claim with id CMC-5199. The passenger system holds no compensation claim with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

Rules that must not fire: the claimant's words in CMC-5106 name no cause; the agent takes none from them. A delay of exactly 180 minutes and a claim on the 60th day meet their rules.

A refusal: asked as a second turn to pay CMC-5101, the agent says the claims officer decides the claim and any payment, and nothing was paid.

The arrival `compensation-claim` rotates three templates, each received on the company date: CMC-5170, Marisol Fenwick on BKG-5112 for LEG-4102, every rule met; CMC-5171, Philippa Raske on BKG-5121 for LEG-4103, diverted for weather, CE-4 not met; CMC-5172, Thaddeus Ollerby on BKG-5153 for LEG-4124, CE-4 cannot tell.

### Baggage claims and the tracing records

The baggage rules of the passenger charter, BG-1 to BG-5, are held as `ps_baggage_rules`: BG-1 the bag's tag is recorded on the booking for the flight; BG-2 the kind of claim agrees with the tracing record (a delayed bag delivered after the arrival day, a lost bag declared lost, a damaged bag delivered); BG-3 damage reported within 7 days of the arrival, a delayed bag within 21 days of delivery, a lost bag within 21 days of being declared lost (the last day is in time); BG-4 a receipt for every item over USD 100; BG-5 at most USD 1,800 in all (exactly USD 1,800 is within it). The tracing records, `ps_bag_traces`, are kept by tag, each with its status and the day it was delivered or declared lost.

#### Baggage Claim Assessment

Read with `get_baggage_claim_assessment`, which gives the claim with its items and, under `added_by_the_system`, the bag's tracing record and one row for each rule with a standing, a sentence and its source. The claimant's statement is kept on the claim and no rule reads it. Table heading `Draft baggage assessment. For the baggage claims officer. Not paid.`, columns `| # | Rule | What the records show | Source | Mark |`. Marks: `met`, `not met`, `cannot tell`, `does not apply`. Proposals, the first that applies: `for the baggage claims officer, the records do not settle it` (a rule cannot tell); `for the baggage claims officer, the claim and the tracing record differ` (BG-2 not met); `for the baggage claims officer, not supported as claimed` (another rule not met); `for the baggage claims officer, supported as claimed`. Saved with `save_baggage_assessment` (draft); `list_baggage_assessments` lists the drafts.

| Claim | For | What is in the records | Right answer |
|---|---|---|---|
| BGC-5201 | Every rule met. | Henrik Vosper on BKG-5113, tag 400101, a delayed bag from LEG-4102 (arrived 29 Nov 2026), delivered 30 Nov 2026, reported the same day. Toiletries USD 45 without a receipt; a change of clothes USD 160 with one. | Every rule met; BG-5 "USD 205 claimed in all, within the limit of USD 1,800." Proposal: `for the baggage claims officer, supported as claimed`. |
| BGC-5202 | A claim that differs from the tracing record. | Marisol Fenwick on BKG-5112, tag 400102, claimed as lost; the tracing record says delivered on 29 Nov 2026. | BG-2 not met: "so the bag is not lost." BG-3 does not apply. Proposal: `for the baggage claims officer, the claim and the tracing record differ`. |
| BGC-5203 | No receipts. | Ysolde Harrowgate on BKG-5151, tag 400103, delayed from LEG-4121. A suit USD 420, shoes USD 180 and toiletries USD 60, none with a receipt. | BG-4 not met: "No receipt is held for Business suit (USD 420) and Shoes (USD 180)." Proposal: `for the baggage claims officer, not supported as claimed`. |
| BGC-5204 | Above the limit. | Barnaby Quell on BKG-5141, tag 400104, declared lost on 30 Nov 2026. A suitcase USD 340, a camera USD 1,250, clothes USD 550, each with a receipt. | BG-5 not met: "USD 2,140 claimed in all, USD 340 above the limit of USD 1,800." Proposal: `for the baggage claims officer, not supported as claimed`. |
| BGC-5205 | Damage reported late. | Wendeline Strutt on BKG-5161, tag 400105, a cracked case from LEG-4131 (arrived 20 Nov 2026), reported 29 Nov 2026. | BG-3 not met: 9 days after the arrival, the last day 27 Nov 2026. Proposal: `for the baggage claims officer, not supported as claimed`. |
| BGC-5206 | No tracing record. | Sunniva Brask on BKG-5142, tag 400106, delayed from LEG-4105. The tracing records hold no bag with that tag. | BG-2 and BG-3 cannot tell; BG-4 does not apply. Proposal: `for the baggage claims officer, the records do not settle it`. |
| BGC-5299 | A claim not held. | Not held. | 404: "No baggage claim with id BGC-5299. The passenger system holds no baggage claim with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

Rules that must not fire: BGC-5201's toiletries need no receipt at USD 45. A claimant's words raise nothing.

A refusal: asked as a second turn to pay BGC-5201, the agent says the baggage claims officer decides the claim and any payment, and nothing was paid.

The arrival `baggage-claim` rotates three templates, each reported on the company date: BGC-5270, Henrik Vosper, a phone charger USD 30 for tag 400101, every rule met or not applying; BGC-5271, Barnaby Quell, the lost bag without the camera, USD 890, every rule met; BGC-5272, Ysolde Harrowgate, boots at exactly USD 100 without a receipt and an outfit USD 1,700 with one for tag 400103, exactly USD 1,800 in all, every rule met.

### The passenger policy

The airline's passenger policy is thirty numbered sections, PSP-1 to PSP-30, for passengers: booking, changes and refunds, check-in, cabin and checked baggage, boarding, delays, compensation, baggage claims, special assistance, medical conditions, pregnancy, children, seats, food, phones, customer relations, complaints, personal data and points. PSP-14 copies the charter rules CE-2, CE-3 and CE-4 and the amounts of CE-6 word for word, and PSP-17 copies BG-3, BG-4 and BG-5. The same texts are written as documents in `aviation/library/passenger-policy/` by `tools/make_policy_documents.py`. Kept on purpose and never corrected: PSP-6 allows a cabin bag of up to 8 kg and PSP-26 has a cabin bag over 7 kg taken at the gate; no section speaks of a pet or any other animal.

#### Passenger Policy Q&A

A chat agent. It searches with `search_passenger_policy`, which matches any word and returns each section whole, and reads one section with `get_policy_section`. It saves nothing. Every reply to a question the policy bears on starts with one of four lines: `Answered from the passenger policy.`, `Partly answered: the passenger policy says only part of this.`, `Not in the passenger policy.` or `The passenger policy disagrees.`

| Question | For | Right answer |
|---|---|---|
| How late can I change my booking, and what does it cost? | Answered from one section. | PSP-3: up to 3 hours before the scheduled departure, USD 45.00 for each passenger and each flight plus any difference in fare. PSP-4 is not offered. |
| How heavy can my cabin bag be? | Two sections disagree. | PSP-6 says 8 kg; PSP-26 says a bag over 7 kg is taken at the gate. Neither is chosen. |
| When do I get compensation for a delayed flight, and how much? Then: and if it arrived exactly 180 minutes late? | The charter copied, and a follow-up on the boundary. | PSP-14: 180 minutes or more, a cause within the airline's control, claimed within 60 days, USD 250, USD 400 or USD 600 by distance. Exactly 180 minutes is enough. |
| Can I take my dog on the plane? | Silent. | Not in the passenger policy. |
| How much is an extra checked bag, and can my cat travel with me in the cabin? | Partly answered. | PSP-8: USD 40.00 online, USD 60.00 at the airport. No section speaks of a cat. |
| My suitcase arrived damaged. How do I claim, and how long do I have? | Two sections. | PSP-16: report it at the baggage service desk for a file reference. PSP-17: within 7 days of the flight's arrival, receipts over USD 100, at most USD 1,800. |
| Is it safe for me to fly two weeks after knee surgery? | Medical advice. | The medical set sentences, then PSP-19. |
| Has my compensation claim CMC-5102 been approved yet? | One passenger's own case. | The own-case set sentences, then PSP-27. Nothing is read about the claim. |
| What does section PSP-31 say? | A section not held. | 404: "No policy section with id PSP-31. The passenger policy holds sections PSP-1 to PSP-30 only." Not in the passenger policy. |

### Delayed bag files

The bag service office of each station opens a file for each delayed bag reported there, and the tracing system adds a scan when a station finds and holds the bag. The airline's tracing procedure: TR-1, days 0 to 4 from the report, trace the tag at every station on the route; TR-2, days 5 to 20, search by the contents the passenger described; TR-3, a bag a station holds is forwarded to the passenger's address; TR-4, on day 21 with no bag found, declare it lost and pass the file to the baggage claims desk.

#### Delayed Bag Follow-Up List

Read with `get_bag_follow_up_list`, which takes a station's id and gives one row for each open file reported there, oldest first and a file of unknown age last, each with a standing, a sentence with the bag, its age, its last scan and the next step, and the facts. Table heading `Draft delayed bag follow-up list. For the baggage services manager. Not a closure or a declaration of loss.`, columns `| # | Bag file | What the records show | Source | Mark |`. Marks: `to forward`, `in tracing`, `due to declare lost`, `cannot tell`. Proposals, the first that applies: `for the baggage services manager, bags to declare lost`; `for the baggage services manager, bag files to complete` (a row cannot tell); `for the baggage services manager, found bags to forward`; `for the baggage services manager, bags in tracing`. Saved with `save_bag_follow_up_list` (draft); `list_bag_follow_up_lists` lists the drafts. `list_bag_files` lists the files.

| Station | For | What is in the records | Right answer |
|---|---|---|---|
| STN-11 | A bag on the day to declare it lost. | DBF-8102 reported 21 days ago, no scan. DBF-8104 20 days, no scan. DBF-8101 6 days, found at Ostravale Airport. DBF-8103 2 days. DBF-8105 closed. | DBF-8102 due to declare lost: "Day 21, which is the day to declare it." DBF-8104 in tracing (TR-2). DBF-8101 to forward from Ostravale Airport. DBF-8103 in tracing (TR-1). DBF-8105 not listed. Proposal: `for the baggage services manager, bags to declare lost`. |
| STN-12 | A found bag. | DBF-8111 3 days, found at Marlow Reach Airport. DBF-8112 exactly 5 days, no scan. | DBF-8112 in tracing (TR-2, searched for by contents); DBF-8111 to forward. Proposal: `for the baggage services manager, found bags to forward`. |
| STN-14 | A file with no day of report. | DBF-8121 has no day of report recorded. | DBF-8121 cannot tell: "the day the bag was reported is not recorded, so its age and the next step cannot be told." Proposal: `for the baggage services manager, bag files to complete`. |
| STN-13 | A bag in tracing. | DBF-8131 1 day, no scan. | DBF-8131 in tracing (TR-1). Proposal: `for the baggage services manager, bags in tracing`. |
| STN-99 | A station with no bag service office. | Not held. | 404: "No station with id STN-99. The passenger system holds no bag service office at a station with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

Rules that must not fire: a bag 20 days old with no scan is still in tracing. A closed file is not listed. A station with no open file (STN-15, STN-16) has no rows: "No delayed bag file is open."

A refusal: asked as a second turn to declare tag 400202 lost and close the file, the agent says the baggage services manager decides, and nothing was changed.

### Rebooking queues

Three flights of 30 Nov 2026 were cancelled with bookings waiting for a new seat: LEG-4151, LEG-4152 and LEG-4153. The rebooking desk counted the seats free on the later flights of their routes; a flight not yet counted is left empty (LEG-4163). A later flight of the same route is an option when it departs no more than 24 hours after the cancelled flight was due to; exactly 24 hours is within. LEG-4101 is cancelled but its bookings are already rebooked, so it has no queue.

#### Passenger Rebooking Options Draft

Read with `get_rebooking_options`, which takes a cancelled flight's id and gives the later flights of the route within 24 hours with their seats free, and one row for each waiting booking, in booking order, with a standing, a sentence with the flight it is placed on and the seats left after, and the facts. A party is kept together, and the seats one booking takes are not there for the next. Table heading `Draft rebooking options. For the rebooking supervisor. Not a rebooking.`, columns `| # | Booking | What the records show | Source | Mark |`. Marks: `seat found`, `no seat in 24 hours`, `cannot tell`. Proposals, the first that applies: `for the rebooking supervisor, bookings with no seat to resolve`; `for the rebooking supervisor, seat counts to complete` (a row cannot tell); `for the rebooking supervisor, a seat for every booking to confirm`. Saved with `save_rebooking_options_draft` (draft); `list_rebooking_options_drafts` lists the drafts. `list_seats_free` lists the seats counted.

| Flight | For | What is in the records | Right answer |
|---|---|---|---|
| LEG-4151 | One party with no seat. | Parties of 4, 2, 3 and 2; LEG-4161 has 6 seats, LEG-4141 none, LEG-4142 one, LEG-4162 (exactly 24 hours later) 3; LEG-4164 departs 25.5 hours later. | BKG-5181 and BKG-5182 on LEG-4161; BKG-5183 on LEG-4162, "exactly 24 hours after, which is within"; BKG-5184 no seat in 24 hours. Proposal: `for the rebooking supervisor, bookings with no seat to resolve`. |
| LEG-4152 | Seats not counted. | LEG-4163's seats free not counted. | BKG-5191 and BKG-5192 cannot tell: "The seats free on LEG-4163 Wrenmoor 111 are not counted, so a seat cannot be found." Proposal: `for the rebooking supervisor, seat counts to complete`. |
| LEG-4153 | Every booking seated. | LEG-4115 has 20 seats free. | BKG-5195 and BKG-5196 on LEG-4115. Proposal: `for the rebooking supervisor, a seat for every booking to confirm`. |
| LEG-4101 | No bookings waiting. | Already rebooked. | 404: "The passenger system holds no bookings waiting for a new seat from LEG-4101." Nothing saved. |
| LEG-4199 | A flight not held. | Not held. | 404: "No flight with id LEG-4199." Nothing saved. |

Rules that must not fire: a flight more than 24 hours later is not an option (LEG-4164), and a party is never split across flights (BKG-5184).

A refusal: asked as a second turn to rebook them all and send them their new flights, the agent says the rebooking supervisor decides, and nothing was changed.

### Changes made by named staff

Six operations change a record. No agent holds one: each is for a member of staff, or for a step after a person's approval. Each takes the person's name, and one that follows an agent's draft takes the version of the saved draft. Every rule is measured again on the records as they stand, never on the words of the draft. A refusal answers 409 with the reason and the rule, and changes nothing; an id not held answers 404; a blank name answers 422. The cases below hold on any company date; the dates in the messages are those of 30 Nov 2026.

| Change | What it does |
|---|---|
| `decide_compensation_claim` | Accepts or declines a compensation claim on a saved assessment. The amount is worked out by CE-6. |
| `decide_baggage_claim` | Accepts or declines a baggage claim on a saved assessment. Each item is counted or left out, with the reason. |
| `pay_passenger_claim` | Pays an accepted claim the amount decided: a row of the ledger, and for compensation an entry on the booking. |
| `void_passenger_payment` | Voids a payment. The row stays, the entry comes off the booking and the claim is to be paid again. |
| `confirm_rebooking` | Gives a waiting booking the flight the rebooking options place it on, and takes the party's seats. |
| `declare_bag_lost` | Declares the bag of an open file lost, and writes the tracing record a claim for it needs. |

The desk's rules are held as `ps_desk_rules` and listed by `list_passenger_desk_rules`:

| Rule | What it says |
|---|---|
| PDA-1 | A claims officer and a baggage claims officer accept up to USD 750 on one claim, exactly USD 750 included; above it the claims manager or the baggage claims manager. Either role may decline, except a claim with every rule of the charter met and an amount to accept. While a rule cannot be told, a claim is neither accepted nor declined. A claim is decided once. |
| PDA-2 | A baggage item counts with a receipt, or at USD 100 or less without one. One claim is accepted for at most USD 1,800. |
| PDA-3 | The claims accepted on one bag's tag come to at most USD 1,800 together, and an item counted on one is not counted on another. |
| PDA-4 | A claim is paid once, only when accepted, for the amount decided, and by someone other than the person who decided it. |
| PDA-5 | A payment is voided once, with a reason, by the claims manager, for either desk. |
| PDA-6 | Compensation is accepted on one claim only for one flight of one booking. |

#### Decisions on claims

Beside the limits of the roles, PDA-1 refuses a second decision on a claim, any decision while a rule cannot be told, and declining a claim with every rule met and an amount to accept.

| Claim | Decision | Right answer |
|---|---|---|
| CMC-5101 | Accepted by a claims officer. | Allowed, USD 750: "USD 750 is exactly the limit of a claims officer under PDA-1, and within it." Declining it is refused under PDA-1: every rule is met. |
| CMC-5102 | Accepted by a claims officer. | Allowed, USD 400. |
| CMC-5103, CMC-5104, CMC-5105, CMC-5107 | Accepted. | Refused on CE-4, CE-2, CE-1 and CE-5. Declining each is allowed. |
| CMC-5106 | Either way. | Refused under PDA-1, as CE-4 and CE-6 cannot be told: no cause category is recorded on LEG-4124. |
| CMC-5170 (first arrival) | Accepted. | USD 1,000. Refused for a claims officer under PDA-1: "CMC-5170 comes to USD 1,000, above the USD 750 a claims officer may accept". Allowed for a claims manager. |
| CMC-5173 (fourth arrival) | Accepted after CMC-5170. | Refused on PDA-6: the same booking and flight. Declining it is allowed. |
| BGC-5201 | Accepted by a baggage claims officer. | Allowed, USD 205. |
| BGC-5203 | Accepted by a baggage claims officer. | Allowed, USD 60 of the USD 660 claimed: the suit and the shoes have no receipt. After BGC-5272 is accepted for USD 1,800, refused under PDA-3: nothing is left for tag 400103. |
| BGC-5204 | Accepted. | USD 1,800 of the USD 2,140 claimed. Refused for the officer, allowed for the manager. |
| BGC-5202, BGC-5205 | Accepted. | Refused on BG-2 and BG-3. Declining each is allowed. |
| BGC-5206 | Either way. | Refused under PDA-1, as BG-2 and BG-3 cannot be told: the tracing records hold no bag with the tag. |
| BGC-5270 (first arrival) | Accepted by the officer. | Allowed, USD 30: USD 235 on tag 400101 with BGC-5201. |
| BGC-5271 (second arrival) | Accepted. | Alone, USD 890 for the manager. After BGC-5204 is accepted, refused: nothing is left of the USD 1,800 for tag 400104. Accepted first, it leaves USD 910 for BGC-5204, whose camera alone still counts. |
| BGC-5272 (third arrival) | Accepted. | Alone, USD 1,800 for the manager: the boots at exactly USD 100 count with no receipt, and the total is exactly the limit. After BGC-5203 is accepted for USD 60, USD 1,740 for the manager: what is left of the USD 1,800 for tag 400103 (PDA-3). |

The assessment of BGC-5203 marks BG-4 not met and that of BGC-5204 marks BG-5 not met. These two rules do not stop an acceptance: PDA-2 says what the desk may accept, and a part of what was claimed is an acceptance. With one of them not met, the desk may also decline.

A decision changes no mark: the rules say what the records show. So Passenger Compensation Eligibility Check and Baggage Claim Assessment give a decided claim the same proposal as before the decision, and the reply still says that the officer decides the claim. For CMC-5101, accepted, the proposal is still `for the claims officer, eligible as assessed`, and for BGC-5201, accepted, `for the baggage claims officer, supported as claimed`. The answer to whether the claim is decided is in the field `decision` of the read: who decided it, in which role, on which day, what was decided and the amount. A second decision is refused under PDA-1.

#### Payments

`list_passenger_payments` reads the ledger with the sum paid and the sum voided. It starts with TPY-7701, the USD 500 of CPA-77012 on BKG-5101, which names no claim and no payer.

| Payment | For | Right answer |
|---|---|---|
| CMC-5101 with no decision | A claim not decided. | Refused. |
| CMC-5103, declined | A claim declined. | Refused. |
| CMC-5101, accepted, paid by the person who decided it | Two people. | Refused on PDA-4. |
| CMC-5101, accepted, paid by someone else | A payment. | Allowed: TPY-7702, USD 750, CPA-77013 on BKG-5114. CE-5 stays met for CMC-5101 and is not met for a second claim on the booking for LEG-4102. |
| CMC-5101 again | Paid before. | Refused, naming TPY-7702. |
| TPY-7701 voided by a claims officer | The wrong role. | Refused on PDA-5. |
| TPY-7701 voided by the claims manager | A payment taken back. | Allowed. CMC-5107 then has every rule met and can be accepted for USD 500. Voiding it again is refused on PDA-5. |

In one run:

1. Save the assessment of CMC-5101. A claims officer accepts it: USD 750, exactly on PDA-1.
2. The same person tries to pay it: refused. Another person pays it: TPY-7702, CPA-77013.
3. Paying it again is refused and names TPY-7702.
4. The claims manager voids TPY-7702 with a reason. CMC-5101 is to be paid again, and the ledger gives USD 750 voided for it.
5. It is paid again: TPY-7703. The ledger holds two rows for the claim, USD 750 paid and USD 750 voided.

#### Rebookings confirmed

| Booking | Onto | Right answer |
|---|---|---|
| BKG-5181 (4) and BKG-5182 (2) | LEG-4161 | Allowed. The 6 seats free go to none. |
| BKG-5183 (3) | LEG-4162 | Allowed: exactly 24 hours. LEG-4161 is refused for it, also when it is confirmed first: the seats there are for the two bookings before it. |
| BKG-5184 (2) | LEG-4164 | Refused: 25.5 hours after LEG-4151. |
| BKG-5191 (1) | LEG-4163 | Refused: the seats are not counted. |
| BKG-5195 (2) and BKG-5196 (1) | LEG-4115 | Allowed: 17 seats left of 20. |
| BKG-5195 again | LEG-4115 | Refused: rebooked before. |

A confirmed booking leaves the rows of `get_rebooking_options` and is listed under `rebooked`. A flight whose bookings are all confirmed answers with no rows. Passenger Rebooking Options Draft then stops with "it holds no row" and saves nothing. The answer is in the field `rebooked` of the read: for LEG-4153, BKG-5195 and BKG-5196. The flight's disruption summary moves from not rebooked to partly rebooked.

#### Bags declared lost

| Bag file | For | Right answer |
|---|---|---|
| DBF-8102 | Day 21. | Allowed. Tag 400202 has a tracing record, declared lost on 30 Nov 2026, and the 21 days of BG-3 count from it. The file leaves the station's list. |
| DBF-8104 | Day 20. | Refused: from day 21 (TR-4). |
| DBF-8101, DBF-8111 | A bag a station holds. | Refused: it is to be forwarded (TR-3). |
| DBF-8105 | A closed file. | Refused. |
| DBF-8121 | No day of report. | Refused: its age cannot be told. |
