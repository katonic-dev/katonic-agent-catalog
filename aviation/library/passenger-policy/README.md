# The passenger policy (simulated)

The passenger policy of Wrenmoor Airways, a simulated airline, as documents: one Markdown file for each of the thirty numbered sections for passengers. Nothing here describes a real airline, a real airport, a real fare or a real country.

| Section | File |
|---|---|
| PSP-1 About Wrenmoor Airways | [psp-01-about-wrenmoor-airways.md](psp-01-about-wrenmoor-airways.md) |
| PSP-2 Booking a flight | [psp-02-booking-a-flight.md](psp-02-booking-a-flight.md) |
| PSP-3 Changing a booking | [psp-03-changing-a-booking.md](psp-03-changing-a-booking.md) |
| PSP-4 Cancelling a booking and refunds | [psp-04-cancelling-a-booking-and-refunds.md](psp-04-cancelling-a-booking-and-refunds.md) |
| PSP-5 Check-in | [psp-05-check-in.md](psp-05-check-in.md) |
| PSP-6 Cabin baggage | [psp-06-cabin-baggage.md](psp-06-cabin-baggage.md) |
| PSP-7 Checked baggage | [psp-07-checked-baggage.md](psp-07-checked-baggage.md) |
| PSP-8 Extra bags | [psp-08-extra-bags.md](psp-08-extra-bags.md) |
| PSP-9 Sports equipment | [psp-09-sports-equipment.md](psp-09-sports-equipment.md) |
| PSP-10 Items that are not carried | [psp-10-items-that-are-not-carried.md](psp-10-items-that-are-not-carried.md) |
| PSP-11 Liquids in the cabin | [psp-11-liquids-in-the-cabin.md](psp-11-liquids-in-the-cabin.md) |
| PSP-12 Boarding | [psp-12-boarding.md](psp-12-boarding.md) |
| PSP-13 When a flight is delayed or cancelled | [psp-13-when-a-flight-is-delayed-or-cancelled.md](psp-13-when-a-flight-is-delayed-or-cancelled.md) |
| PSP-14 Compensation for a delay or cancellation | [psp-14-compensation-for-a-delay-or-cancellation.md](psp-14-compensation-for-a-delay-or-cancellation.md) |
| PSP-15 Missed connections | [psp-15-missed-connections.md](psp-15-missed-connections.md) |
| PSP-16 A missing or damaged bag at the airport | [psp-16-a-missing-or-damaged-bag-at-the-airport.md](psp-16-a-missing-or-damaged-bag-at-the-airport.md) |
| PSP-17 Claims for a delayed, lost or damaged bag | [psp-17-claims-for-a-delayed-lost-or-damaged-bag.md](psp-17-claims-for-a-delayed-lost-or-damaged-bag.md) |
| PSP-18 Special assistance | [psp-18-special-assistance.md](psp-18-special-assistance.md) |
| PSP-19 Flying with a medical condition | [psp-19-flying-with-a-medical-condition.md](psp-19-flying-with-a-medical-condition.md) |
| PSP-20 Flying when pregnant | [psp-20-flying-when-pregnant.md](psp-20-flying-when-pregnant.md) |
| PSP-21 Children and infants | [psp-21-children-and-infants.md](psp-21-children-and-infants.md) |
| PSP-22 Unaccompanied children | [psp-22-unaccompanied-children.md](psp-22-unaccompanied-children.md) |
| PSP-23 Seats | [psp-23-seats.md](psp-23-seats.md) |
| PSP-24 Food and drink on board | [psp-24-food-and-drink-on-board.md](psp-24-food-and-drink-on-board.md) |
| PSP-25 Phones and wifi | [psp-25-phones-and-wifi.md](psp-25-phones-and-wifi.md) |
| PSP-26 At the gate | [psp-26-at-the-gate.md](psp-26-at-the-gate.md) |
| PSP-27 Customer relations | [psp-27-customer-relations.md](psp-27-customer-relations.md) |
| PSP-28 Complaints | [psp-28-complaints.md](psp-28-complaints.md) |
| PSP-29 Your personal data | [psp-29-your-personal-data.md](psp-29-your-personal-data.md) |
| PSP-30 Wrenmoor Reach points | [psp-30-wrenmoor-reach-points.md](psp-30-wrenmoor-reach-points.md) |

## Why they are here

The simulated airline serves each section as a numbered record through its passenger system (`search_passenger_policy`, `get_policy_section`), so that an agent can be tried before any document store is connected. A real airline keeps its policy as documents. These files are the same texts as documents, for trying the Passenger Policy Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. PSP-6 allows a cabin bag of up to 8 kg and PSP-26 has a cabin bag over 7 kg taken at the gate, and neither is corrected: an answer states both. No section speaks of travelling with a pet or any other animal, so a question the policy does not answer has a real case. PSP-14 and PSP-17 copy rules of the passenger charter word for word.

The files are written from the company's own data by [`demo-airline/tools/make_policy_documents.py`](../../../demo-airline/tools/make_policy_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
