"""The patient and staff guide of the quality system: forty numbered sections GS-1 to GS-40, each a title and a text.

The guide holds no date, so the same texts serve any organisation date. Three sections copy rules of the revenue system word
for word and are built from them here, so the two can never drift apart: GS-30 copies BL-1, the first two sentences of BL-2
and BL-6; GS-31 copies BL-3; GS-33 copies the first sentence of PR-9 and the whole of PR-8. GS-22 carries the candour clock
of IF-3 and GS-21 the near miss of IF-1.

Two things are kept on purpose. GS-5 asks for an interpreter at least 48 hours before an appointment and GS-6 at least 24
hours before it: neither is corrected, and an answer states both. GS-8 gives the parking charges and says nothing of any
concession. No section says how to raise a concern without giving a name.

The same texts are written as documents in healthcare/library/guide by tools/make_guide_documents.py.
"""

from __future__ import annotations

from .seed_revenue import BILLING_RULES, PAYER_RULES


def _rule(rows, rule_id: str) -> str:
    return next(text for rid, _, text in rows if rid == rule_id)


def _sentences(text: str, n: int) -> str:
    """The first n sentences of a rule's text."""
    parts = text.split(". ")
    return ". ".join(parts[:n]) + ("." if not parts[n - 1].endswith(".") else "")


BL1, BL3, BL6 = _rule(BILLING_RULES, "BL-1"), _rule(BILLING_RULES, "BL-3"), _rule(BILLING_RULES, "BL-6")
BL2_FIRST_TWO = _sentences(_rule(BILLING_RULES, "BL-2"), 2)
PR8 = _rule(PAYER_RULES, "PR-8")
PR9_FIRST = _sentences(_rule(PAYER_RULES, "PR-9"), 1)

SECTIONS: list[tuple[str, str, str]] = [
    ("GS-1", "About Halverne Health",
     "Halverne Health runs Halverne General Hospital and three community clinics in Port Ilvane: Old Harbour Clinic, Saltmarsh "
     "Clinic and Northgate Clinic. The hospital has six wards, one of them a children's ward, and sees patients referred by "
     "their family practice. This guide answers common questions from patients, visitors and staff. It does not take the "
     "place of the team caring for you."),
    ("GS-2", "Visiting hours on the wards",
     "Visiting hours on the adult wards are 11:00 to 20:00 every day. Mealtimes from 12:00 to 13:00 are protected: visitors are "
     "asked to leave the ward unless they help the patient to eat. Up to 2 visitors may be at a bedside at one time. Children "
     "under 12 visit with an adult. The nurse in charge can agree a visit outside these hours."),
    ("GS-3", "Visiting on the children's ward and in critical care",
     "On Tern Ward, the children's ward, a parent or carer can be with their child at any time, and one parent or carer can "
     "stay overnight beside the bed. Brothers and sisters come with an adult. In critical care, the nurse caring for the "
     "patient agrees each visit, and visitors may be asked to wait while care is given. Please clean your hands before you go "
     "in to either area."),
    ("GS-4", "What to bring for a patient",
     "Bring night clothes, day clothes, slippers with a firm sole, toiletries, and any glasses, hearing aids or dentures with "
     "their cases. Bring a list of the medicines the patient takes, or the medicines in their boxes. Label personal items with "
     "the patient's name. Please keep money and valuables at home (GS-26)."),
    ("GS-5", "Interpreter services",
     "Interpreters for spoken languages and for sign language are free for patients. Ask for one when you book, or at least 48 "
     "hours before your appointment. We do not ask family members, and never children under 16, to interpret. In an "
     "emergency, staff use a telephone interpreting line at any time."),
    ("GS-6", "Your appointment",
     "Your appointment letter gives the date, the time, the clinic and what to bring. Please arrive 15 minutes before the time. "
     "If you need an interpreter or help to get around, tell the clinic at least 24 hours before the appointment."),
    ("GS-7", "Changing or cancelling an appointment",
     "To change or cancel an appointment, call the number on your appointment letter, or reply by email or text message where "
     "the letter offers it. Please tell us as soon as you can, so that the time can be offered to another patient. We send a "
     "new letter with the new date and time. If an appointment is missed without word from you, the clinic decides with the "
     "clinician who referred you whether to offer another."),
    ("GS-8", "Parking",
     "Parking at Halverne General Hospital costs USD 2.00 for each hour or part of an hour, up to USD 12.00 a day. Pay at the "
     "machines or by phone. Parking at Old Harbour Clinic, Saltmarsh Clinic and Northgate Clinic is free for up to 3 hours."),
    ("GS-9", "Getting here by public transport",
     "Buses stop at the main entrance of Halverne General Hospital and outside each clinic. The harbour ferry stops at Old "
     "Harbour, a short walk from Old Harbour Clinic. Timetables are on show at the main entrance."),
    ("GS-10", "Making a complaint, stage 1",
     "Tell us within 12 months of the problem, in writing, by email or through the patient advice service (GS-12). We "
     "acknowledge the complaint within 3 working days and reply within 25 working days. The reply says what we found, what we "
     "will do, and how to take the complaint to stage 2."),
    ("GS-11", "Complaints, stage 2",
     "If you are not satisfied with the stage 1 reply, ask for stage 2 within 20 working days of the date of that reply. A "
     "senior manager who did not deal with stage 1 reviews the complaint and replies within 20 working days. If you are still "
     "not satisfied, you can ask the Meridia Health Complaints Office, which is independent of Halverne Health, to look at it "
     "within 12 months of the stage 2 reply."),
    ("GS-12", "The patient advice service",
     "The patient advice service helps patients and families with a question or a problem about their care that the team "
     "caring for them has not settled, and can help you make a complaint. It is at the main entrance of Halverne General "
     "Hospital, open 09:00 to 17:00 on working days, and can be reached by phone and email."),
    ("GS-13", "Compliments",
     "To thank a team or a member of staff, tell the ward or the clinic, write to us, or tell the patient advice service "
     "(GS-12). We pass every compliment to the team it names."),
    ("GS-14", "Getting a copy of your records",
     "Ask the records team in writing or by email, with proof of your identity. We send the copy within 30 calendar days of "
     "receiving your request and the proof. The first copy is free. To see another person's records, you need that person's "
     "written consent or a legal authority to act for them."),
    ("GS-15", "Correcting your records",
     "If you think something in your records is wrong, tell the records team in writing or by email and say what you think is "
     "wrong. The clinician responsible reviews the entry. A factual error is corrected; where the clinician does not agree, "
     "your own account is added beside the entry. We tell you in writing what was done."),
    ("GS-16", "Who can see your records",
     "The staff caring for you see the parts of your records they need for your care. Your records are shared with your family "
     "practice and, where you have agreed, with others who care for you. Every opening of the electronic record is logged. "
     "Your payer sees only what it needs to pay for your care."),
    ("GS-17", "Patient transport",
     "Patient transport takes patients to and from appointments when their health means they cannot travel another way. The "
     "clinician who refers you, or the clinic, decides whether you can use it, and the transport desk books it. Book at least "
     "2 working days before the appointment. One escort may travel with a patient who needs one."),
    ("GS-18", "Chaperones",
     "You can ask for a chaperone for any examination or procedure. A chaperone is a trained member of staff. If none is free, "
     "you can choose to rebook. You can also bring a relative or a friend, who does not take the chaperone's place."),
    ("GS-19", "Consent to treatment",
     "We ask for your consent before any examination, treatment or procedure. For a planned procedure, the clinician explains "
     "what it involves, its risks and the other options, and you sign a consent form. You can withdraw your consent at any "
     "time before the procedure. You can ask for a copy of your consent form."),
    ("GS-20", "Raising a safety concern as a member of staff",
     "If you are worried about the safety of patients or staff, tell your line manager or the nurse or doctor in charge first. "
     "If that does not settle it, or you cannot raise it with them, contact the patient safety team. A concern raised in good "
     "faith never counts against you."),
    ("GS-21", "Reporting an incident (staff)",
     "Any member of staff who sees an incident or a near miss reports it in the incident reporting system the same day. A near "
     "miss, where nothing reached the patient, is reported too. Record what happened, when and where, who was involved, and "
     "the harm as you see it. The patient safety team reviews every report. A report is not a finding of fault."),
    ("GS-22", "Being open when things go wrong",
     "When a patient is harmed moderately or more by an incident in our care, we tell the patient, or the person they have "
     "asked us to speak to, what happened and apologise, in a conversation no later than the 10th working day after the day "
     "we learned of the incident. We follow the conversation with a letter."),
    ("GS-23", "Safeguarding",
     "Safeguarding means protecting children and adults at risk from abuse and neglect. Every member of staff is trained to "
     "recognise abuse and to act on it. If you are worried that a patient is at risk, tell a member of staff or the nurse in "
     "charge. The safeguarding lead advises staff and works with the city's social care teams."),
    ("GS-24", "Food and drink on the wards",
     "Meals are served three times a day, with drinks and snacks between meals. Tell the nurse about any food allergy, a diet "
     "for health reasons, or a diet for religious or cultural reasons. Food brought in for a patient must be in a sealed "
     "container labelled with the patient's name."),
    ("GS-25", "Phones and wifi",
     "Free wifi is available across the hospital and the clinics. Patients can use their own phones on the wards; please keep "
     "the sound low and take no photos or videos of other patients or of staff. Staff may ask for phones to be switched off "
     "in some treatment areas."),
    ("GS-26", "Personal belongings and valuables",
     "Please keep money, jewellery and other valuables at home. Where a patient must bring them, the ward can lock them in the "
     "ward safe and give a receipt. Halverne Health is not responsible for items kept at the bedside that are not handed in."),
    ("GS-27", "Spiritual care",
     "The spiritual care team supports patients, families and staff of any faith or none. A quiet room near the main entrance "
     "is open at all times. Ask a member of staff to contact the team."),
    ("GS-28", "Questions about your care",
     "For a question about your health, your treatment or your medicines, speak to the clinician or nurse caring for you, or "
     "call the ward or clinic on the number on your letter. In an emergency, call the emergency services."),
    ("GS-29", "Leaving hospital",
     "The team caring for you plans your discharge with you and tells you the expected date as early as they can. Before you "
     "leave you receive a copy of your discharge letter, which also goes to your family practice. Where you can, arrange for "
     "someone to collect you. If you need help at home, the team arranges it with you before you leave."),
    ("GS-30", "Your bill",
     f"Your bill lists each service, the amount charged, what your payer paid and what you owe. {BL1} {BL2_FIRST_TWO} {BL6}"),
    ("GS-31", "Payment plans", f"{BL3} To set up a plan, contact the billing team."),
    ("GS-32", "Health cover and payers",
     "Most patients are covered by the Meridia Health Fund, a public payer, or by a private payer such as Harbourline Health "
     "Insurance or Tallowby Mutual Health. Bring your cover details to your first appointment. The billing team sends the claim "
     "to your payer for you. Tell us if your cover changes."),
    ("GS-33", "Prior authorisation explained",
     "Some payers ask for their agreement before a planned procedure. This is prior authorisation. Whether it is needed depends "
     "on your payer and the procedure. The hospital's authorisation officer sends the request with the documents the payer "
     f"asks for, and you may be asked to sign your consent to share your records. You do not send it yourself. {PR9_FIRST} "
     f"{PR8}"),
    ("GS-34", "If your payer does not pay a claim",
     "If your payer does not pay part of a claim, the billing team reads the payer's reason. Where the reason is one the "
     "billing team can put right, it corrects the claim or asks the payer to look at it again. Where your cover does not "
     "include the service, your bill says what you owe and gives the payer's reason in the payer's words."),
    ("GS-35", "Paying for yourself",
     "If you have no health cover, or choose not to use it, you pay for your care yourself. Where it can, the clinic tells you "
     "the expected charge before a planned procedure. Your bill lists each service and the amount charged."),
    ("GS-36", "Clinical audit",
     "Clinical audit checks our records against agreed standards, such as the consent forms of planned procedures, the "
     "observations taken on the wards and the checking of medicines on admission. A sample of records is checked each month. "
     "The results go to the clinical audit lead and the teams concerned, who decide what to change. No patient is named in a "
     "report of the results."),
    ("GS-37", "Smoking",
     "Smoking and vaping are not allowed in any building or on the grounds of Halverne Health. Staff can tell you about "
     "support to stop smoking."),
    ("GS-38", "Volunteers",
     "Volunteers help at the main entrance, on some wards and in the clinics, showing people the way and helping patients at "
     "mealtimes. Volunteers wear a green lanyard. To volunteer, ask at the main entrance for the volunteer service."),
    ("GS-39", "Staff training and clinical privileges",
     "Every member of staff completes mandatory training, including safeguarding, resuscitation and information governance, "
     "and renews it before it expires. A doctor performs a procedure at Halverne Health only when the credentials committee "
     "has granted the privilege for it. A privilege is reviewed before it ends, against the doctor's registration, cover, "
     "training and recent cases."),
    ("GS-40", "Access to our buildings",
     "The main entrance of Halverne General Hospital is open at all times. The clinics are open 08:00 to 18:00 on working days. "
     "Every entrance has step-free access, and wheelchairs can be borrowed at the main entrance. Hearing loops are fitted at "
     "the reception desks."),
]


def guide_sections() -> list[tuple[str, str, str]]:
    """The forty sections as (id, title, text), in order."""
    return list(SECTIONS)


def guide_records() -> dict:
    return {sid: {"id": sid, "title": title, "text": text} for sid, title, text in SECTIONS}
