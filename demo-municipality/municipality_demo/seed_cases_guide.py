"""The service guide of the cases system: forty numbered sections, SG-1 to SG-40, each with a title and its text.

The texts hold no date and no figure built from the authority date, so they read the same on any date. Two things are kept
on purpose and never corrected: SG-7 gives the price of a book of visitor permits as USD 15.00 and SG-8 gives USD 12.00;
and SG-4 says nothing of any reduction of the bulky waste fee, nor do SG-25 to SG-27 speak of bulky waste.
tools/make_service_guide_documents.py writes the same texts as documents in government/library/service-guide.
"""

from __future__ import annotations

SECTIONS = [
    ("SG-1", "Household bin collections",
     "General waste is collected every week and recycling every other week, on the collection day set for your street. Put "
     "your bin at the edge of your property by 07:00 on the collection day and take it back in by 20:00 the same day. When "
     "the collection day falls on a holiday of Meridia, the collection is made on the next working day."),
    ("SG-2", "Missed bin collections",
     "If your bin was out by 07:00 and was not emptied, report it within 2 working days of the collection day. We empty it "
     "within 2 working days of your report. If the crew recorded the bin as not out, or as holding the wrong waste, we tell "
     "you and do not return."),
    ("SG-3", "Assisted collections",
     "If no one in your home can move the bin to the edge of the property, ask for an assisted collection. The crew takes the "
     "bin from an agreed place and puts it back. A missed assisted collection is emptied within 1 working day of the report. "
     "We review each assisted collection every 2 years."),
    ("SG-4", "Bulky waste collections",
     "We collect large household items, such as furniture and white goods, for a fee: USD 35.00 for up to 3 items and USD "
     "10.00 for each further item, up to 8 items in one collection. Book and pay online or at the city service centre. We "
     "collect within 10 working days of the booking."),
    ("SG-5", "Garden waste collections",
     "Garden waste is collected every other week from March to November from homes that subscribe. A subscription is for "
     "one garden waste bin and runs for the collection season. Grass, leaves, hedge cuttings and small branches go in the "
     "bin; soil, stones and food waste do not."),
    ("SG-6", "Reporting fly-tipping",
     "Report waste dumped on a street, a path or other public land online or through the city service centre. Say where it "
     "is, what kind of waste it is and how much there is. Street Cleansing clears it within 3 working days of the report. "
     "Do not touch sheeting that may contain asbestos, chemicals or clinical waste: tell us, and Environmental Health "
     "clears it within 1 working day. Waste on private land is for the owner of the land to clear."),
    ("SG-7", "Resident parking permits",
     "If you live in a resident parking zone, you can hold a permit for each vehicle registered at your address, up to 2 "
     "permits for each household. The first permit costs USD 60.00 a year and the second USD 95.00 a year. A permit is for "
     "one vehicle and one zone. Visitor permits are sold in books of 10 at USD 15.00 a book."),
    ("SG-8", "Visitor parking permits",
     "A household in a resident parking zone can buy visitor permits in books of 10 day permits, at USD 12.00 a book, up to "
     "10 books a year."),
    ("SG-9", "Parking for blue badge holders",
     "A holder of a blue badge may park free of charge in any pay and display bay and in a resident parking zone, for as "
     "long as the bay allows. The badge is shown on the dashboard with the clock set to the time of arrival."),
    ("SG-10", "Disabled parking bays",
     "A resident who holds a blue badge and has no off-street parking can ask for a disabled parking bay near the home. An "
     "officer visits to check the street. A bay is open to any blue badge holder and is not kept for one person."),
    ("SG-11", "Paying council fees",
     "Council fees are billed once a year in April. You can pay in full, or by direct debit in 10 monthly instalments from "
     "April to January. If a payment is missed, we send a reminder after 14 days; if the reminder is not paid within 14 "
     "days, the rest of the year's fees fall due at once."),
    ("SG-12", "Council fee reductions",
     "A household of one adult pays council fees with a reduction of 25 percent. A home that stands empty and unfurnished "
     "pays the full fees. Ask for a reduction online, with the date from which it applies."),
    ("SG-13", "Business licence fees",
     "The fee is paid when you apply and depends on the kind of licence and the floor area of the premises. Food business "
     "licence: up to 100 square metres USD 420.00; 101 to 250 square metres USD 640.00; over 250 square metres USD 980.00. "
     "General trading licence: USD 260.00, USD 380.00 and USD 560.00 in the same bands. Light industrial licence: USD "
     "750.00 at any area. Renew by the expiry date. A renewal received in the 10 working days after the expiry date keeps "
     "the licence, with a late fee of USD 50.00."),
    ("SG-14", "Applying for a business licence",
     "Apply online. Every licence needs proof of identity of the owner, the lease or title of the premises and public "
     "liability insurance. A food business also needs the food hygiene certificate of the person in charge and a floor "
     "plan; a general trading licence a floor plan; a light industrial licence a waste disposal contract. The premises' zone "
     "must allow the activity, and premises in the heritage area of Old Harbour need a heritage consent for the use. We "
     "decide within 20 working days of receiving a complete application."),
    ("SG-15", "Licence conditions and inspections",
     "A licence may carry conditions, such as opening hours or the storage of waste. Our inspectors check that the conditions "
     "are kept. A licence holder who does not keep a condition is told in writing what to put right and by when."),
    ("SG-16", "Temporary event notices",
     "To hold a one-off event with food or drink for sale on land or premises not licensed for it, give a temporary event "
     "notice at least 10 working days before the event. An event may last up to 3 days and admit up to 300 people at a "
     "time."),
    ("SG-17", "Food business inspections",
     "Food businesses are inspected without notice. The inspector checks food storage, temperatures, cleaning and the records "
     "the business keeps, and leaves a written report. Where a finding must be put right, the report says by when, and a "
     "follow-up visit checks it."),
    ("SG-18", "Building permits",
     "You need a building permit for a new building, an extension, a change to a building's structure, a change of use, and "
     "any outside work on a building in the heritage area of Old Harbour. Apply with drawings showing the plot, the footprint "
     "of each building, the height and the distances to the boundaries. We send a notice to the neighbouring premises, who "
     "have 15 working days to comment. The fee is USD 220.00 for work on a home and USD 480.00 for any other building. Do "
     "not start work before the permit is issued."),
    ("SG-19", "Building control inspections",
     "Once building work under a permit has started, a building inspector visits at the stages the permit names, such as "
     "the foundations and the finished structure. Book each visit at least 2 working days ahead."),
    ("SG-20", "Street lighting and road repairs",
     "Report a street light that is out, flickering, on in daytime or damaged, with the number on the lamp post. Street "
     "lighting repairs it within 5 working days. Report a pothole with where it is and how deep it is. A pothole under 40 mm "
     "deep is repaired within 5 working days; one of 40 mm or more within 1 working day."),
    ("SG-21", "Complaints, stage 1",
     "If you are not happy with a service, tell us within 12 months of the problem. The team that runs the service replies "
     "within 10 working days. The reply says what we found, what we will do, and how to take the complaint to stage 2."),
    ("SG-22", "Complaints, stage 2",
     "If you are not satisfied with the stage 1 reply, ask for stage 2 within 20 working days of the date of that reply. The "
     "Complaints and Feedback team, which did not deal with stage 1, reviews the complaint and replies within 20 working "
     "days."),
    ("SG-23", "After stage 2",
     "If you are still not satisfied after stage 2, you can ask the Meridia Public Services Review Office to look at your "
     "complaint within 12 months of the stage 2 reply. The office is independent of the city."),
    ("SG-24", "Compliments and comments",
     "Tell us when a service went well, or send a comment on how a service could work better, online or through the city "
     "service centre. We pass each one to the team it is about. A comment is not a complaint and has no stage."),
    ("SG-25", "Hardship assistance: who can apply",
     "You can apply if you have lived in Port Ilvane for at least 6 whole months; your household's income per month is at or "
     "below the limit for its size (1 person USD 1,200.00; 2 people USD 1,650.00; 3 people USD 2,050.00; 4 people USD "
     "2,400.00; USD 300.00 more for each further person); your household's savings are below USD 3,000.00; and your "
     "household has not been paid the same kind of assistance in the last 12 months. An applicant aged under 18 applies "
     "with a guardian, who signs the application."),
    ("SG-26", "Applying for hardship assistance",
     "Apply online or at the city service centre. Send income evidence dated no more than 3 months before you apply, and "
     "your tenancy agreement or proof that you own your home. We decide within 15 working days, or within 5 working days "
     "when someone in the household is recorded on the city register as vulnerable. To ask about an application you have "
     "made, contact the benefits team through the city service centre (SG-30)."),
    ("SG-27", "Hardship assistance: kinds and limits",
     "Assistance is paid for one kind of need at a time, up to a limit for each kind: help with utility bills, USD 400.00; "
     "food and essential items, USD 250.00; rent arrears, USD 1,200.00; essential household goods such as a bed or a "
     "cooker, USD 600.00."),
    ("SG-28", "Information requests",
     "Anyone can ask for information the city holds. Ask in writing, by email or online, and describe the information you "
     "want. There is no fee. We reply within 20 working days of receiving your request. If we need to weigh the public "
     "interest, we may extend this once, by 20 working days, and we tell you before the first date. If we refuse any part, "
     "we say why and how to ask for a review."),
    ("SG-29", "Your own personal information",
     "You can ask for the personal information the city holds about you. Ask in writing and show proof of identity. There "
     "is no fee. We reply within 20 working days."),
    ("SG-30", "Contacting the city service centre",
     "The city service centre takes reports, applications and questions for every service, online, by phone or at the "
     "counter in the city hall. Give the reference of your request or application when you ask about it. The centre passes "
     "your question to the team handling it, which replies to you."),
    ("SG-31", "What every reply from the city contains",
     "Every reply gives the reference of your request, what we did as our record shows it, what happens next and the date "
     "of the next step, and how to complain if you are not satisfied (SG-21). A reply to a complaint also gives the stage "
     "the complaint is at and the last date to ask for the next stage."),
    ("SG-32", "How we write",
     "We write in plain words and short sentences, without internal codes. When we did not do what we promised, we say so "
     "and apologise. We give a reason only when our record holds one."),
    ("SG-33", "Replies in the format you need",
     "If you have told us you need large print, easy read or a phone call, we follow it. A large print reply carries the line "
     "\"Format: large print\" and is printed in large type. A phone call is made by the officer from the reply's text, and a "
     "written copy is sent only if you ask."),
    ("SG-34", "Updates on open requests",
     "When the work on your request is not finished, we send a short update that says so, what happens next and by when. We "
     "do not say a request is resolved until our record shows the work done."),
    ("SG-35", "When our record and your account differ",
     "If what our record shows and what you tell us differ, we set out both, say what we will do to check and by when, and "
     "do not tell you that you are wrong."),
    ("SG-36", "Noise problems",
     "Report noise from a home, a business or a building site with where it comes from and when you hear it. The noise team "
     "of Environmental Health contacts you within 5 working days and may arrange for an officer to visit at the times the "
     "noise is heard."),
    ("SG-37", "Pest control",
     "We treat rats, mice, wasps and cockroaches in homes for a fee of USD 45.00 for a course of up to 3 visits. Treatment "
     "of rats in a home is free of charge. Book online or through the city service centre."),
    ("SG-38", "Markets and public toilets",
     "The city runs the street market on Ferry Row and the covered market in Kiln Quarter. A stall is let by the day. The "
     "public toilets at the harbour, the city hall and the covered market are open every day from 07:00 to 21:00."),
    ("SG-39", "Cemeteries and burials",
     "The city runs two cemeteries, at Northgate and at Saltmarsh. A burial is arranged through a funeral director, who books "
     "the date with the cemetery office. The fees are set each year and given by the cemetery office."),
    ("SG-40", "Access to city buildings",
     "Every public counter of the city has step-free access and a hearing loop. Ask the city service centre for a meeting "
     "room on the ground floor, or for an interpreter, when you book an appointment."),
]


def service_guide_sections() -> list[tuple[str, str, str]]:
    """The forty sections as (id, title, text), in order."""
    return list(SECTIONS)
