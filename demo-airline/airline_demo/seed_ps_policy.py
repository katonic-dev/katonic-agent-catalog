"""Seed of the passenger system, the part of Passenger Policy Q&A: the airline's passenger policy, thirty numbered
sections PSP-1 to PSP-30 for passengers. The same texts are written as documents in aviation/library/passenger-policy by
tools/make_policy_documents.py.

Kept on purpose and never corrected: PSP-6 allows a cabin bag of up to 8 kg and PSP-26 has cabin bags over 7 kg taken at
the gate, so the two disagree on the weight of a cabin bag; and no section speaks of travelling with a pet or any other
animal. PSP-14 and PSP-17 copy rules of the passenger charter (CE and BG) word for word. The sections hold no date and no
figure built from the company date: they read the same on any date.
"""

from __future__ import annotations

from .seed_passenger import BAGGAGE_RULES, COMPENSATION_RULES

_CE = {rid: text for rid, _, text in COMPENSATION_RULES}
_BG = {rid: text for rid, _, text in BAGGAGE_RULES}


def policy_sections() -> list[tuple[str, str, str]]:
    return [
        ("PSP-1", "About Wrenmoor Airways",
         "Wrenmoor Airways flies from its home base at Marlow Reach Airport to Port Ilvane, Tallowby, Ostravale, Kellmoor "
         "and Varnsea. This passenger policy is the 30 sections PSP-1 to PSP-30. Where a section and the passenger charter "
         "rules both speak of a claim, the passenger charter rules decide it."),
        ("PSP-2", "Booking a flight",
         "Book on the airline's website, in the airline's app or through customer relations. A booking is confirmed when "
         "payment is received and an e-ticket number is sent by email."),
        ("PSP-3", "Changing a booking",
         "A booking can be changed up to 3 hours before the scheduled departure. A change costs USD 45.00 for each "
         "passenger and each flight, plus any difference in fare. A booking cannot be changed after check-in has closed."),
        ("PSP-4", "Cancelling a booking and refunds",
         "A booking cancelled 24 hours or more before the scheduled departure is refunded less a fee of USD 60.00 for each "
         "passenger. A booking cancelled less than 24 hours before the scheduled departure is not refunded, apart from "
         "airport taxes. A refund is paid to the card used for the booking within 14 days."),
        ("PSP-5", "Check-in",
         "Online check-in opens 30 hours before the scheduled departure and closes 60 minutes before it. Check-in desks at "
         "the airport close 45 minutes before the scheduled departure for a domestic flight and 60 minutes before it for an "
         "international flight."),
        ("PSP-6", "Cabin baggage",
         "Each passenger may bring one cabin bag of up to 8 kg and up to 55 x 40 x 20 cm, and one small personal item that "
         "fits under the seat in front."),
        ("PSP-7", "Checked baggage",
         "Each checked bag may weigh up to 23 kg. A bag over 23 kg and up to 32 kg costs USD 50.00 for each flight. A bag "
         "over 32 kg is not carried as checked baggage."),
        ("PSP-8", "Extra bags",
         "An extra checked bag costs USD 40.00 for each flight when it is added online and USD 60.00 for each flight when "
         "it is added at the airport."),
        ("PSP-9", "Sports equipment",
         "Golf bags, skis and bicycles are carried as checked bags and count towards the checked baggage of PSP-7. A "
         "bicycle is carried in a box or a bag, with the pedals removed and the handlebars turned."),
        ("PSP-10", "Items that are not carried",
         "Explosives, gas canisters and flammable liquids are not carried in the cabin or in the hold. Spare lithium "
         "batteries are not carried in checked bags; up to 2 spare lithium batteries for each passenger go in the cabin "
         "bag."),
        ("PSP-11", "Liquids in the cabin",
         "Liquids in the cabin bag are in containers of up to 100 ml each, all in one clear bag of up to 1 litre. Medicines "
         "and baby food needed during the flight are allowed in larger amounts."),
        ("PSP-12", "Boarding",
         "Boarding starts 40 minutes before the scheduled departure and the gate closes 20 minutes before it. A passenger "
         "who reaches the gate after it has closed is not boarded."),
        ("PSP-13", "When a flight is delayed or cancelled",
         "When a flight is delayed by 2 hours or more, the airline gives a meal voucher at the airport. When a flight is "
         "cancelled, the airline offers a seat on the next flight with free seats or a refund of the unused part of the "
         "ticket. A hotel room is offered when the new flight leaves on a later day."),
        ("PSP-14", "Compensation for a delay or cancellation",
         f"Compensation is due when all of these hold. {_CE['CE-3']} {_CE['CE-4']} {_CE['CE-2']} The amount is set {_CE['CE-6'][0].lower()}{_CE['CE-6'][1:]} "
         "Claim compensation through customer relations (PSP-27)."),
        ("PSP-15", "Missed connections",
         "When a Wrenmoor flight arrives late and a passenger misses a Wrenmoor connection on the same booking, the airline "
         "rebooks the passenger on the next flight with free seats at no charge. The minimum connection time at Marlow "
         "Reach Airport is 45 minutes."),
        ("PSP-16", "A missing or damaged bag at the airport",
         "Report a missing or damaged bag at the baggage service desk in the arrivals hall before leaving the airport. The "
         "desk gives a file reference, which a claim needs."),
        ("PSP-17", "Claims for a delayed, lost or damaged bag",
         f"{_BG['BG-3']} {_BG['BG-4']} {_BG['BG-5']} Make the claim through customer relations (PSP-27), with the file "
         "reference of PSP-16."),
        ("PSP-18", "Special assistance",
         "A passenger who needs help to move through the airport or on board asks for special assistance at least 48 hours "
         "before the scheduled departure, through customer relations. Special assistance is free."),
        ("PSP-19", "Flying with a medical condition",
         "A passenger who is not sure whether to fly with a medical condition asks their own doctor. A passenger who needs "
         "oxygen on board tells special assistance at least 7 days before the scheduled departure. The airline gives no "
         "medical advice."),
        ("PSP-20", "Flying when pregnant",
         "A passenger may fly up to the end of the 36th week of pregnancy. From the start of the 28th week, the passenger "
         "carries a doctor's letter dated no more than 7 days before the flight."),
        ("PSP-21", "Children and infants",
         "A child under 2 travels on an adult's lap with an infant ticket, one infant for each adult. A child aged 2 to 11 "
         "travels with a passenger aged 16 or over, or with the unaccompanied child service of PSP-22. A child aged 12 to "
         "15 may travel alone."),
        ("PSP-22", "Unaccompanied children",
         "A child aged 6 to 11 may travel alone on a domestic flight with the unaccompanied child service. It costs USD "
         "75.00 for each flight and is booked through customer relations at least 48 hours before the scheduled "
         "departure."),
        ("PSP-23", "Seats",
         "A seat can be chosen at booking for USD 8.00 to USD 25.00 for each flight, or free of charge at check-in. An "
         "exit row seat is given only to a passenger aged 16 or over who is able to help in an emergency."),
        ("PSP-24", "Food and drink on board",
         "Drinks and snacks are sold on board on every flight. A hot meal is included on the flights to Kellmoor and "
         "Varnsea."),
        ("PSP-25", "Phones and wifi",
         "Phones may be used in flight mode for the whole flight. Wifi is not offered on board."),
        ("PSP-26", "At the gate",
         "Cabin bags are checked at the gate. A cabin bag over 7 kg is taken at the gate and carried in the hold, free of "
         "charge, and given back on the belt at arrival."),
        ("PSP-27", "Customer relations",
         "Customer relations answers questions about bookings, claims and refunds by phone from 07:00 to 21:00 every day, "
         "and by email. It answers an email within 5 working days."),
        ("PSP-28", "Complaints",
         "A complaint is made to customer relations in writing within 6 months of the flight. It is acknowledged within 5 "
         "working days and answered within 28 days. A passenger who is not satisfied with the answer may ask the Meridia "
         "Air Passenger Ombudsman to look at it within 12 months of the answer."),
        ("PSP-29", "Your personal data",
         "The airline keeps booking data for 7 years after the last flight of the booking. A passenger can ask customer "
         "relations for a copy of the data held about them, and it is sent within 30 days."),
        ("PSP-30", "Wrenmoor Reach points",
         "Wrenmoor Reach points are earned on every flight: 5 points for each USD 1.00 of fare paid. Points are spent on "
         "flights and seats, and expire 24 months after they are earned."),
    ]


def build_policy() -> dict:
    return {"ps_policy": {sid: {"id": sid, "title": title, "text": text} for sid, title, text in policy_sections()}}
