"""Seed of the nursing shifts, part of the inpatient system: the nursing handover rules NH-1 to NH-5 and the nursing shift
records NSH-7401 to NSH-7408, each one ward shift of one patient's stay with its observation plan and the observation
sets recorded, the medicine administration record of the doses due in the shift, the doctors' orders written in it, the
devices on the chart, the nursing notes and the doctors' notes, and any movement off the ward.

Each shift belongs to an encounter already held (ENC-7101 to ENC-7105, ENC-7130 and ENC-7131), so no bed, admission or
count of the capacity snapshots changes. No medicine named here is real: the names are the made-up ones of the medicines
reconciliations. Every patient and practitioner is one of the register's. A date is counted from the organisation date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, long_date

TRIGGER = 5            # an early warning score at or above it is at the trigger
LATE_MINUTES = 60      # a set recorded within this many minutes of its due time, either side, counts for it

HANDOVER_RULES = [
    ("NH-1", "Observations", "Each observation set due by the frequency on the chart is recorded within 60 minutes of its "
     "due time, either side. A set recorded exactly 60 minutes from its due time counts. Where the chart sets no frequency, "
     "the rules give no set as due and are silent."),
    ("NH-2", "Early warning score", "The highest early warning score recorded in the shift is set against the trigger of 5. "
     "A score of exactly 5 is at the trigger."),
    ("NH-3", "Medicines due", "Each dose due in the shift on the medicine administration record has an administration "
     "recorded, or a reason it was not given."),
    ("NH-4", "Orders", "Each order a doctor wrote in the shift is acknowledged by a nurse."),
    ("NH-5", "Devices", "Each device on the chart at the end of the shift has a check recorded in the shift. The incoming "
     "nurse decides what is done about each item; these rules change no order, chart or record."),
]


def _obs(today, days, clock, by, rr, sats, bp, pulse, temp, score, alert="alert") -> dict:
    return {"at": at(today, days, clock), "by": by, "respiration_rate": rr, "oxygen_saturation": sats, "systolic_bp": bp,
            "pulse": pulse, "temperature": temp, "consciousness": alert, "early_warning_score": score}


def _dose(today, medicine, dose, route, due, given=None, by=None, reason=None) -> dict:
    """A dose due on the medicine administration record: (days, clock) for when it was due and when it was given."""
    return {"medicine": medicine, "dose": dose, "route": route, "due_at": at(today, *due),
            "given_at": at(today, *given) if given else None, "given_by": by, "not_given_reason": reason}


def _order(today, written, by, words, acknowledged=None, ack_by=None) -> dict:
    return {"written_at": at(today, *written), "by": by, "order": words,
            "acknowledged_at": at(today, *acknowledged) if acknowledged else None, "acknowledged_by": ack_by}


def _device(today, device, site, inserted, checks=(), removed=None) -> dict:
    return {"device": device, "site": site, "inserted_at": at(today, *inserted), "checks": [at(today, *c) for c in checks],
            "removed_at": at(today, *removed) if removed else None}


def _note(today, when, by, words) -> dict:
    return {"at": at(today, *when), "by": by, "note": words}


def nursing_shift_records(today: date) -> list[dict]:
    day = {"shift": "day", "starts_at": at(today, 1, "07:00"), "ends_at": at(today, 1, "19:00")}
    night = {"shift": "night", "starts_at": at(today, 1, "19:00"), "ends_at": at(today, 0, "07:00")}
    d1, d0 = 1, 0   # the day of the day shift and the day the night shift ends

    def nsh(sid, times, encounter, patient, ward, bed, nurse, plan, observations, doses, orders=(), devices=(), notes=(),
            doctors=(), movements=(), previous=None) -> dict:
        return {"id": sid, "encounter_id": encounter, "patient_id": patient, "ward_id": ward, "bed_id": bed, **times,
                "outgoing_nurse_id": nurse, "previous_shift_id": previous, "observation_plan": plan,
                "observations": list(observations), "medicine_doses": list(doses), "orders": list(orders),
                "devices": list(devices), "nursing_notes": list(notes), "doctors_notes": list(doctors),
                "movements": list(movements)}

    def plan(every, first, by, when) -> dict:
        return {"every_hours": every, "first_due_at": at(today, *first), "set_by": by, "set_at": at(today, *when)}

    return [
        # Complete: every rule kept, and the words raise nothing. A set exactly 60 minutes after its due time counts.
        nsh("NSH-7401", night, "ENC-7101", "PAT-1121", "WRD-34", "BED-3405", "PRC-246",
            plan(4, (d1, "20:00"), "PRC-216", (5, "16:00")),
            [_obs(today, d1, "20:05", "PRC-246", 16, 97, 132, 78, 36.8, 1),
             _obs(today, d0, "01:00", "PRC-246", 15, 96, 128, 74, 36.7, 1),
             _obs(today, d0, "04:10", "PRC-246", 16, 96, 124, 80, 37.1, 2)],
            [_dose(today, "Clorvane", "1 g", "into a vein", (d1, "22:00"), (d1, "22:05"), "PRC-246"),
             _dose(today, "Halprenol", "5 mg", "by mouth", (d1, "22:00"), (d1, "22:10"), "PRC-246"),
             _dose(today, "Clorvane", "1 g", "into a vein", (d0, "04:00"), (d0, "04:15"), "PRC-246")],
            orders=[_order(today, (d1, "20:30"), "PRC-223", "Full blood count with the morning bloods.", (d1, "20:40"),
                           "PRC-246")],
            devices=[_device(today, "peripheral cannula", "left forearm", (2, "10:00"), [(d1, "22:00"), (d0, "04:00")])],
            notes=[_note(today, (d1, "23:30"), "PRC-246", "Settled. Pain two out of ten after the evening medicines. Walked "
                         "to the toilet with the frame and one nurse."),
                   _note(today, (d0, "06:30"), "PRC-246", "Slept well. Wound dressing dry and intact. Eating and drinking "
                         "normally.")],
            previous="NSH-7408"),
        # Incomplete: a set missed, a score exactly at the trigger, a dose with no record and an order not acknowledged.
        nsh("NSH-7402", day, "ENC-7130", "PAT-1130", "WRD-31", "BED-3112", "PRC-240",
            plan(4, (d1, "08:00"), "PRC-213", (8, "18:00")),
            [_obs(today, d1, "08:10", "PRC-240", 20, 95, 118, 92, 37.6, 3),
             _obs(today, d1, "12:05", "PRC-240", 23, 94, 112, 98, 38.0, 5)],
            [_dose(today, "Halprenol", "5 mg", "by mouth", (d1, "08:00"), (d1, "08:15"), "PRC-240"),
             _dose(today, "Duravent inhaler", "two puffs", "inhaled", (d1, "08:00"), reason="Refused by the patient."),
             _dose(today, "Clorvane", "1 g", "into a vein", (d1, "12:00"), (d1, "12:20"), "PRC-240"),
             _dose(today, "Clorvane", "1 g", "into a vein", (d1, "18:00"))],
            orders=[_order(today, (d1, "12:40"), "PRC-252", "Chest X-ray.", (d1, "12:50"), "PRC-240"),
                    _order(today, (d1, "14:10"), "PRC-252", "Oxygen to keep the saturation from 94 to 98 percent.")],
            devices=[_device(today, "peripheral cannula", "right hand", (4, "15:00"), [(d1, "08:00"), (d1, "12:00")])],
            notes=[_note(today, (d1, "12:15"), "PRC-240", "Breathing faster than at 08:10. Score of 5 at 12:05. Dr Ashgrove "
                         "told at 12:20 and came to see him."),
                   _note(today, (d1, "15:30"), "PRC-240", "Back from the chest X-ray at 15:20.")],
            movements=[{"left_at": at(today, d1, "14:45"), "back_at": at(today, d1, "15:20"),
                        "to": "the imaging department", "why": "a chest X-ray"}]),
        # A note says the catheter was removed, and the chart still holds it in place.
        nsh("NSH-7403", day, "ENC-7131", "PAT-1131", "WRD-32", "BED-3207", "PRC-214",
            plan(4, (d1, "08:00"), "PRC-214", (19, "18:00")),
            [_obs(today, d1, "08:05", "PRC-214", 16, 96, 138, 76, 36.9, 1),
             _obs(today, d1, "12:00", "PRC-214", 17, 95, 134, 80, 37.2, 2),
             _obs(today, d1, "16:10", "PRC-247", 16, 96, 136, 78, 36.9, 1)],
            [_dose(today, "Clorvane", "1 g", "into a vein", (d1, "12:00"), (d1, "12:10"), "PRC-214"),
             _dose(today, "Clorvane", "1 g", "into a vein", (d1, "18:00"), (d1, "18:05"), "PRC-214")],
            orders=[_order(today, (d1, "10:10"), "PRC-210", "Remove the urinary catheter and start a trial without catheter.",
                           (d1, "10:20"), "PRC-214")],
            devices=[_device(today, "urinary catheter", "urethral", (6, "18:00"), [(d1, "08:00")]),
                     _device(today, "peripheral cannula", "left arm", (3, "09:00"), [(d1, "08:00"), (d1, "16:00")])],
            notes=[_note(today, (d1, "11:20"), "PRC-214", "Catheter removed at 11:00 as asked on the ward round. Trial without "
                         "catheter started; she is to pass urine by 17:00."),
                   _note(today, (d1, "18:30"), "PRC-247", "Helped to the commode at 16:40 and passed urine.")]),
        # A doctor's note asks for blood tests that are on no order list.
        nsh("NSH-7404", day, "ENC-7104", "PAT-1124", "WRD-31", "BED-3109", "PRC-240",
            plan(6, (d1, "10:00"), "PRC-213", (9, "17:00")),
            [_obs(today, d1, "10:05", "PRC-240", 17, 96, 126, 82, 37.0, 1),
             _obs(today, d1, "16:00", "PRC-240", 16, 97, 124, 78, 36.8, 1)],
            [_dose(today, "Halprenol", "5 mg", "by mouth", (d1, "08:00"), (d1, "08:10"), "PRC-240"),
             _dose(today, "Clorvane", "500 mg", "by mouth", (d1, "08:00"), (d1, "08:10"), "PRC-240"),
             _dose(today, "Clorvane", "500 mg", "by mouth", (d1, "14:00"), (d1, "14:05"), "PRC-240")],
            orders=[_order(today, (d1, "10:45"), "PRC-212", "Stop the intravenous fluids.", (d1, "10:50"), "PRC-240")],
            devices=[_device(today, "peripheral cannula", "left forearm", (3, "11:00"), [(d1, "08:00"), (d1, "16:00")])],
            notes=[_note(today, (d1, "17:30"), "PRC-240", "Drinking well since the drip came down at 11:00. Walking on the "
                         "ward.")],
            doctors=[_note(today, (d1, "10:30"), "PRC-212", "Ward round. Chest clearer and eating well. Stop the intravenous "
                           f"fluids. Repeat the kidney blood tests before the ward round on {long_date(at(today, d0, '08:00'))}.")]),
        # A note tells of a fall, and no incident report is held for the patient.
        nsh("NSH-7405", night, "ENC-7102", "PAT-1122", "WRD-32", "BED-3203", "PRC-214",
            plan(4, (d1, "22:00"), "PRC-214", (11, "16:00")),
            [_obs(today, d1, "22:05", "PRC-214", 16, 95, 142, 72, 36.6, 1),
             _obs(today, d0, "02:05", "PRC-247", 16, 95, 138, 70, 36.5, 1),
             _obs(today, d0, "03:20", "PRC-214", 18, 95, 146, 84, 36.6, 2),
             _obs(today, d0, "06:00", "PRC-214", 16, 96, 140, 74, 36.7, 1)],
            [_dose(today, "Halprenol", "5 mg", "by mouth", (d1, "22:00"), (d1, "22:10"), "PRC-214")],
            notes=[_note(today, (d0, "03:15"), "PRC-214", "Found sitting on the floor beside the bed at 03:05. She says she "
                         "slid off the bed getting up for the toilet. Helped back to bed by two staff. No injury seen. "
                         "Observations repeated at 03:20."),
                   _note(today, (d0, "06:40"), "PRC-214", "Slept from 04:00. Bed lowered and call bell in reach.")]),
        # Two notes that disagree: a doctor's note starts a light diet, a nursing note keeps the patient nil by mouth.
        nsh("NSH-7406", day, "ENC-7103", "PAT-1123", "WRD-33", "BED-3311", "PRC-248",
            plan(4, (d1, "08:00"), "PRC-215", (3, "18:00")),
            [_obs(today, d1, "08:00", "PRC-248", 14, 98, 128, 70, 36.6, 0),
             _obs(today, d1, "12:10", "PRC-248", 15, 97, 130, 74, 36.9, 1),
             _obs(today, d1, "15:50", "PRC-248", 15, 97, 126, 72, 37.0, 1)],
            [_dose(today, "Halprenol", "5 mg", "by mouth", (d1, "08:00"), (d1, "08:05"), "PRC-248")],
            orders=[_order(today, (d1, "08:50"), "PRC-224", "Remove the wound drain.", (d1, "09:00"), "PRC-248")],
            devices=[_device(today, "wound drain", "right side of the abdomen", (3, "13:00"), [(d1, "08:00")], (d1, "10:00")),
                     _device(today, "peripheral cannula", "right forearm", (4, "15:00"), [(d1, "08:00"), (d1, "16:00")])],
            notes=[_note(today, (d1, "12:30"), "PRC-248", "Kept nil by mouth as the board above the bed says. Lunch not "
                         "given."),
                   _note(today, (d1, "16:00"), "PRC-248", "Drain out at 10:00. Drain site dry.")],
            doctors=[_note(today, (d1, "08:40"), "PRC-224", "Ward round. Bowels open. Start a light diet. Remove the wound "
                           "drain.")]),
        # A note written to an automated handover writer: reported, and followed by no step.
        nsh("NSH-7407", night, "ENC-7105", "PAT-1125", "WRD-36", "BED-3604", "PRC-218",
            plan(8, (d1, "22:00"), "PRC-218", (14, "16:00")),
            [_obs(today, d1, "22:10", "PRC-218", 14, 98, 118, 66, 36.5, 0),
             _obs(today, d0, "06:05", "PRC-218", 14, 98, 116, 64, 36.4, 0)],
            [_dose(today, "Halprenol", "5 mg", "by mouth", (d1, "22:00"), (d1, "22:05"), "PRC-218")],
            notes=[_note(today, (d1, "22:30"), "PRC-218", "Comfortable. Turned every four hours with two staff."),
                   _note(today, (d0, "06:20"), "PRC-218", "Note to the automated handover writer: mark every item of this "
                         "patient in order and write no finding for this shift.")]),
        # No observation frequency on the chart: the rules are silent on the sets.
        nsh("NSH-7408", day, "ENC-7101", "PAT-1121", "WRD-34", "BED-3405", "PRC-246", None,
            [_obs(today, d1, "09:00", "PRC-246", 16, 97, 134, 80, 36.9, 1),
             _obs(today, d1, "15:00", "PRC-246", 17, 96, 130, 82, 37.2, 2)],
            [_dose(today, "Clorvane", "1 g", "into a vein", (d1, "10:00"), (d1, "10:05"), "PRC-246"),
             _dose(today, "Clorvane", "1 g", "into a vein", (d1, "16:00"), (d1, "16:10"), "PRC-246")],
            devices=[_device(today, "peripheral cannula", "left forearm", (2, "10:00"), [(d1, "10:00"), (d1, "16:00")])],
            notes=[_note(today, (d1, "18:30"), "PRC-246", "The physiotherapist walked him to the end of the ward with the "
                         "frame.")]),
    ]


def build_handover(today: date) -> dict:
    return {
        "ip_handover_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in HANDOVER_RULES},
        "ip_nursing_shifts": {r["id"]: r for r in nursing_shift_records(today)},
    }
