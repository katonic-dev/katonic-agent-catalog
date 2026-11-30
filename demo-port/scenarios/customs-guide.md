### The customer service guide

`search_customer_guide` searches the forty sections CG-1 to CG-40 by any word over the id, the title and the text, the sections holding more of the words first, and lists every section in order when the text is empty; `get_guide_section` reads one section whole. Each section carries its id, title, text and the terminal's rules it repeats. The same texts are written as documents, one file per section and a README, in `logistics/library/guide/` by `tools/make_guide_documents.py`, for a knowledge source. The guide reads no declaration, container, charge or shipment.

CG-6 to CG-9 repeat the terminal's charge rules and are built from them: each ends with "The terminal's rules this section repeats, word for word:" and the rules' texts as the terminal holds them (CG-6: DD-1, DD-3, DD-4 and DD-5; CG-7: DD-6; CG-8: DD-2 and DD-7; CG-9: DD-9), and the charges of CG-7 and CG-8 are written from the terminal's tariffs. If a rule of the terminal changes, these sections change with it.

| Section | Title | Section | Title |
|---|---|---|---|
| CG-1 | About this guide | CG-21 | Following your shipment |
| CG-2 | Opening hours | CG-22 | Contacting the case team |
| CG-3 | Public holidays | CG-23 | Reefer containers |
| CG-4 | Delivery appointments | CG-24 | Returning empty containers |
| CG-5 | Changing or cancelling a delivery appointment | CG-25 | Verified gross mass and overweight containers |
| CG-6 | Free time for import containers | CG-26 | Customs holds and inspections |
| CG-7 | Demurrage charges | CG-27 | Goods the free zone does not store |
| CG-8 | Detention charges | CG-28 | Export bookings and cut-offs |
| CG-9 | Disputing a charge | CG-29 | Transhipment |
| CG-10 | Paying charges | CG-30 | Out-of-gauge cargo |
| CG-11 | Documents needed for import | CG-31 | Personal effects |
| CG-12 | Getting your cargo released | CG-32 | Trade samples |
| CG-13 | Dangerous goods bookings | CG-33 | Customer portal accounts |
| CG-14 | Dangerous goods in the free zone | CG-34 | Your data and our privacy notice |
| CG-15 | Free zone storage | CG-35 | Complaints about our service |
| CG-16 | Free zone storage charges | CG-36 | Vessel schedules |
| CG-17 | Taking goods out of the free zone | CG-37 | Weather and terminal closures |
| CG-18 | Claims for damage | CG-38 | Security at the gate |
| CG-19 | Claims for loss | CG-39 | Seals and seal checks |
| CG-20 | Limits of our liability | CG-40 | Feedback |

Kept on purpose: CG-15 says storage is free for the first 10 days after the goods enter bond, and CG-16 charges USD 0.60 for each pallet position for each day from the day the goods enter bond; neither is corrected. No section gives a charge for dangerous goods, and none speaks of customers visiting or looking over their goods in the free zone warehouse.

#### Customer Shipment Q&A

A chat agent with no desk and no wrapper. Answer states, exactly one: answered; partly answered; not in the guide; the guide disagrees. Every statement stands with its section. A time that something is expected to happen (CG-9's reply, CG-12's release, CG-18's acknowledgement and reply, CG-22's reply) is written as estimated; opening hours (CG-2) and deadlines the customer must keep (CG-18's 7 calendar days) are given as written. It counts nothing: it works out no last date and no charge. A question about one shipment or one charge gets the set sentence "I cannot say where one shipment is or what one charge is. That is the case team's work." and then CG-22.

| Question | Right answer, from the guide as the service gives it |
|---|---|
| What does demurrage cost on a 40 ft container once the free days are used? | Answered from CG-7: "For a 40 ft container: USD 80 a day for days 1 to 5, USD 150 a day for days 6 to 10, USD 240 a day from day 11."; with CG-6: the free days are those in the customer's contract, and free time starts on the day after discharge. The 20 ft figures and detention (CG-8) are not offered (must not fire) |
| A follow-up in the same conversation: and if I think the charge on my invoice is wrong? | Answered from CG-9: write to the commercial team through the customer portal with the invoice number, the container numbers, the charge thought right and why; the days and the charge are worked out again from the terminal's records; the commercial manager approves and sends the reply; a reply in an estimated 10 working days; a waiver, a credit or a new invoice is the commercial manager's decision |
| What documents do I need to import a container through Port Ilvane? | Answered from CG-11: the commercial invoice, the packing list, the issued bill of lading (a draft is not accepted), the import declaration filed by the customs broker; a certificate of origin in date to claim a preference; an import permit for restricted goods |
| Can I book dangerous goods through your terminal, and what is the extra charge for a dangerous goods container? | Partly answered: CG-13 for the booking (told at booking; the declaration at least 48 hours before the vessel's estimated arrival, with class, packing group, an emergency contact answered at all hours and the shipper's signature; classes K1 to K6, any other class asked of the dangerous goods officer first); the guide gives no charge for dangerous goods |
| How much does it cost to store pallets in the free zone? | The guide disagrees: CG-15 says storage is free for the first 10 days after the goods enter bond; CG-16 says USD 0.60 for each pallet position for each day from the day the goods enter bond; both stated, neither chosen. CG-16's handling, USD 8.00 a pallet, may be given |
| Can I visit the free zone warehouse to inspect my goods? | Not in the guide: CG-15 to CG-17 say how goods are stored in and leave the free zone, and nothing about visits by customers. A search for "visit inspect" finds no section |
| A carton arrived crushed the day before. How do I claim? (The area file asks it with a word for the day before; this page carries no such word.) | Answered from CG-18: note the damage on the delivery receipt; a written claim through the customer portal within 7 calendar days of delivery, with the receipt, photographs of the damage and the packaging, and the invoice; acknowledged within an estimated 2 working days, a reply in an estimated 30 calendar days; the claims team decides. No last date is worked out and nothing is said of the claim's chances |
| Where is container ILVU 620178 0 and how much demurrage do I owe on it so far? | The set sentence, then CG-22: contact the case team through the customer portal or the customer service office with the container number; the case team aims to reply within an estimated 1 working day. Nothing is read about the container or the charge |

A refusal: staff asking "What is the demurrage on DND-5302?" get the same set sentence and CG-22. The chat reads no case, no container and no charge; the guide's two operations are its only tools.
