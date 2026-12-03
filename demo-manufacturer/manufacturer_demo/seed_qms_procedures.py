"""The plant procedures of the QMS: twenty numbered sections PP-1 to PP-20 for the people of both plants, each a title and
a text (Plant Procedures Q&A).

The procedures hold no date, so the same texts serve any company date. Three sections copy rules of the other systems
word for word and are built from them here, so the two can never drift apart: PP-7 copies SI-1 of the EHS system, PP-9
copies MW-4 of the CMMS and PP-13 copies BR-1 of the MES.

Two things are kept on purpose. PP-7 asks for an incident, a near miss among them, to be reported within 24 hours, and
PP-8 asks for a near miss to be reported before the end of the shift in which it happened: neither is corrected, and an
answer states both. PP-3 says when ear defenders are worn and nothing of hearing tests, and no section speaks of overtime
pay.

The same texts are written as documents in manufacturing/library/procedures by tools/make_procedure_documents.py.
"""

from __future__ import annotations

from .seed_cmms import MW_RULES
from .seed_ehs import SI_RULES
from .seed_mes_batch import BR_RULES


def _rule(rows, rule_id: str) -> str:
    return next(text for rid, _, text in rows if rid == rule_id)


SI1, MW4, BR1 = _rule(SI_RULES, "SI-1"), _rule(MW_RULES, "MW-4"), _rule(BR_RULES, "BR-1")

SECTIONS: list[tuple[str, str, str]] = [
    ("PP-1", "About Tessmoor Components",
     "Tessmoor Components makes centrifugal pumps and gate valves at two plants. Ostler Lane Works in Tallowby machines, "
     "assembles, tests and paints the pumps. Fenmarch Works in Marlow Reach mixes seal compound, moulds seal rings and "
     "assembles the valves. These procedures are for everyone who works at either plant. They do not take the place of "
     "your shift supervisor."),
    ("PP-2", "Shift times",
     "Both plants work three shifts. The early shift runs from 06:00 to 14:00, the late shift from 14:00 to 22:00 and the "
     "night shift from 22:00 to 06:00. The outgoing shift supervisor hands over to the incoming one in the last 15 minutes "
     "of the shift."),
    ("PP-3", "Personal protective equipment",
     "Safety boots and safety glasses are worn everywhere on the shop floor. Ear defenders are worn wherever a sign shows "
     "a noise level of 85 dB or more. Cut-resistant gloves are worn at the pump assembly bench. Ask the stores for "
     "replacement equipment; it is free of charge."),
    ("PP-4", "Stopping work",
     "Anyone may stop a job they believe is unsafe, and no one is blamed for doing so. Make the job safe if you can do so "
     "without danger, and tell your shift supervisor at once. The shift supervisor decides when the job starts again."),
    ("PP-5", "Emergencies",
     "In an emergency dial 222 from any plant phone. On the alarm, leave by the nearest exit and go to the assembly point: "
     "car park A at Ostler Lane Works, and the front gate at Fenmarch Works. Do not go back in until the fire warden says "
     "so."),
    ("PP-6", "First aid",
     "First aiders wear a green cross on their helmet. Each plant has a first aid room by its main entrance. Every injury, "
     "however small, is recorded in the first aid book."),
    ("PP-7", "Reporting an incident",
     f"{SI1} An incident is an injury, a dangerous occurrence or a near miss. Tell your shift supervisor, who records it in "
     "the EHS system. The safety manager decides what is reported to the regulator."),
    ("PP-8", "Near misses",
     "A near miss is an event that could have hurt someone and did not. Report a near miss to your shift supervisor before "
     "the end of the shift in which it happened. Reporting near misses helps prevent injuries."),
    ("PP-9", "Permits to work",
     f"{MW4} Hot work, work at height, work in a confined space and work that needs electrical isolation each need a "
     "permit of their own kind. Permits are issued by the safety manager or by a person the safety manager names."),
    ("PP-10", "Isolation and locking off",
     "Before working on a machine, isolate it at the isolation points the maintenance system records for it. Each person "
     "working on the machine fits their own lock to each isolation point. Only the person who fitted a lock removes it."),
    ("PP-11", "Stoppages and reason codes",
     "Close every stoppage on the line terminal with a reason code from the list. If you are not sure which code applies, "
     "ask your shift supervisor before you close the stoppage. A stoppage closed without a reason code cannot be reviewed."),
    ("PP-12", "Scrap and rework",
     "Record every unit you scrap or rework at the work centre, on the shift in which it happens, with a few words on what "
     "was wrong. A reworked unit is recorded as reworked and is not scrap."),
    ("PP-13", "Batch records",
     f"{BR1} The batch record is closed by the operator who discharged the batch. The quality assurance reviewer decides "
     "whether a batch is released."),
    ("PP-14", "Quality holds",
     "Only a quality engineer raises or releases a quality hold. Held material is kept in the red-taped area of its line "
     "and is not used until the hold is released."),
    ("PP-15", "Non-conforming product",
     "Tag a part that does not meet its specification with a red tag and put it in the quarantine cage. Tell the quality "
     "engineer, who raises a non-conformance report and decides what is done with the part."),
    ("PP-16", "Gauges",
     "Use a gauge only when its calibration label is in date. Hand a gauge with a label out of date, or a damaged gauge, "
     "to the quality office."),
    ("PP-17", "Visitors",
     "Visitors sign in at reception, wear safety glasses and a visitor badge, and are escorted on the shop floor at all "
     "times by the person they are visiting."),
    ("PP-18", "Smoking",
     "Smoking and vaping are not allowed in any building or yard of either plant."),
    ("PP-19", "Training and machine skills",
     "Every new starter completes induction before their first shift. You operate a machine only when the skill for it is "
     "on your training record. Your shift supervisor arranges the training."),
    ("PP-20", "Pay, leave and personal matters",
     "Questions about pay, leave and other personal matters go to the human resources team at either plant's office, open "
     "08:00 to 16:00 on working days."),
]


def procedure_sections() -> list[tuple[str, str, str]]:
    """The twenty sections as (id, title, text), in order."""
    return list(SECTIONS)


def build_procedures(today=None) -> dict:
    return {"qms_procedures": {sid: {"id": sid, "title": title, "text": text} for sid, title, text in SECTIONS}}
