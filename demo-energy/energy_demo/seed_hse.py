"""The HSE system's starting data: the contractors with their prequalification submissions and the prequalification
requirements PQ-1 to PQ-6, the incidents with their reports, statements and actions and the investigation rules IS-1 to IS-5,
and the safety procedures SP-1 to SP-24.

Every date and time is built from the company date. The right answers in scenarios/hse.*.md are written for 2026-11-30.
"""

from __future__ import annotations

import copy
from datetime import date

from . import seed_hse_leaks, seed_hse_releases, seed_hse_water
from .seed_common import at, d_ago, d_ahead
from .seed_operations import CONTROL_OF_WORK_RULES

# ---------------------------------------------------------------- contractor prequalification
CERTIFICATES = {
    "scaffolding": ["scaffold inspection certificate"],
    "lifting operations": ["lifting equipment examination certificate", "crane operator certificate"],
    "well services": ["well control certificate"],
    "catering": ["food hygiene certificate"],
}
HIGH_RISK = ("scaffolding", "lifting operations", "well services")
LTIF_LIMIT = 1.0
PREQUALIFICATION_RULES = [
    ("PQ-1", "Insurance", "The contractor's insurance certificate is in date on the day of the review. A certificate is in "
                          "date on its expiry date."),
    ("PQ-2", "HSE management system", "The contractor's HSE management system certificate is in date on the day of the review."),
    ("PQ-3", "Safety record", "For a high risk service, the lost time injury frequency of each of the last three years is no "
                              "more than 1.0. Exactly 1.0 meets it. For a low risk service the rule does not apply."),
    ("PQ-4", "Trade certificates", "Each certificate the service category needs is held and in date on the day of the review."),
    ("PQ-5", "Declaration", "The contractor has signed the code of conduct declaration."),
    ("PQ-6", "Service categories", "The requirements cover scaffolding, lifting operations, well services and catering, and no "
                                   "other service."),
]


def submissions(today: date) -> dict:
    def sub(sid, ctr, name, category, insurance, hse, ltif, certs, declaration=True):
        return {"id": sid, "contractor_id": ctr, "contractor": name, "service_category": category,
                "submitted_on": d_ago(today, 9), "insurance_expires": insurance, "hse_certificate_expires": hse,
                "ltif_by_year": ltif, "certificates": [{"certificate": c, "expires": e} for c, e in certs],
                "code_of_conduct_signed": declaration}

    y = today.year
    return {s["id"]: s for s in [
        sub("PQ-6101", "CTR-6201", "Harlow Scaffold Services", "scaffolding", d_ahead(today, 0), d_ahead(today, 300),
            {str(y - 3): 0.4, str(y - 2): 1.0, str(y - 1): 0.6}, [("scaffold inspection certificate", d_ahead(today, 200))]),
        sub("PQ-6102", "CTR-6202", "Brenmoor Lifting", "lifting operations", d_ago(today, 10), d_ahead(today, 150),
            {str(y - 3): 0.5, str(y - 2): 0.7, str(y - 1): 0.3},
            [("lifting equipment examination certificate", d_ahead(today, 90)), ("crane operator certificate", d_ahead(today, 40))],
            declaration=False),
        sub("PQ-6103", "CTR-6203", "Quayline Well Services", "well services", d_ahead(today, 180), d_ahead(today, 220),
            {str(y - 3): 0.8, str(y - 2): 1.4, str(y - 1): 0.9}, []),
        sub("PQ-6104", "CTR-6204", "Skyreach Survey", "drone inspection", d_ahead(today, 100), d_ahead(today, 100),
            {str(y - 3): 0.0, str(y - 2): 0.0, str(y - 1): 0.0}, [("aviation operator permit", d_ahead(today, 60))]),
    ]}


# ---------------------------------------------------------------- incidents
INCIDENT_TYPES = ("dropped object", "hydrocarbon release", "slip, trip or fall", "vehicle")
AGREE_MINUTES, NOTIFY_DAYS = 15, 2
INVESTIGATION_RULES = [
    ("IS-1", "Timeline", "The timeline is the incident report's entries in order of time, as recorded."),
    ("IS-2", "Statements", "Every person the report names as involved gives a statement."),
    ("IS-3", "Key time", "The statements agree on the time of the key event when they are no more than 15 minutes apart. "
                         "Exactly 15 minutes agrees. Where they disagree, both stand."),
    ("IS-4", "Actions", "Every action has an owner and a due date, and is done by its due date. An action due on the day of "
                        "the check is not overdue."),
    ("IS-5", "Notification", "An incident of high potential severity is notified to the regulator no later than 2 days after it "
                             "occurred. The classification covers dropped objects, hydrocarbon releases, slips, trips and "
                             "falls, and vehicles, and no other type."),
]


def incidents(today: date) -> dict:
    def inc(iid, title, itype, potential, when, location, asset, involved, entries, statements, actions, notified=None,
            permit=None):
        return {"id": iid, "title": title, "incident_type": itype, "potential_severity": potential, "occurred_at": when,
                "location": location, "asset_id": asset, "people_involved": involved, "permit_id": permit,
                "report_entries": [{"at": a, "entry": e} for a, e in entries],
                "statements": [{"statement": s, "by": b, "taken_on": t, "key_time": k, "says": w}
                               for s, b, t, k, w in statements],
                "actions": [{"action": a, "what": w, "owner": o, "due_on": du, "done_on": dn} for a, w, o, du, dn in actions],
                "regulator_notified_on": notified, "investigation_lead": "PER-3008"}

    return {i["id"]: i for i in [
        inc("IR-9101", "Spanner dropped from the pipe rack walkway", "dropped object", "medium", at(today, 12, "10:40"),
            "production deck, pipe rack PR-2", "AST-2203", ["PER-3001", "PER-3003"],
            [(at(today, 12, "10:40"), "A spanner fell about 6 metres from the walkway to the deck below."),
             (at(today, 12, "10:45"), "The area was barriered off by the deck supervisor."),
             (at(today, 12, "11:30"), "The incident was reported to the control room.")],
            [("STM-9111", "PER-3001", d_ago(today, 11), at(today, 12, "10:40"),
              "I put the spanner down on the grating to move the hose and it slid off the edge."),
             ("STM-9112", "PER-3003", d_ago(today, 11), at(today, 12, "10:55"),
              "I heard it land at about five to eleven and kept people out of the area.")],
            [("ACT-9111", "Fit toe boards along the pipe rack walkway", "PER-3011", d_ahead(today, 20), None),
             ("ACT-9112", "Brief the crews on tool lanyards", "PER-3002", d_ago(today, 3), d_ago(today, 5))]),
        inc("IR-9102", "Technician slipped on the wet pipe rack stairs", "slip, trip or fall", "low", at(today, 20, "07:15"),
            "production deck, pipe rack PR-2", "AST-2203", ["PER-3003", "PER-3005"],
            [(at(today, 20, "07:15"), "A technician slipped on the stairs and bruised a wrist."),
             (at(today, 20, "07:40"), "The medic examined the technician, who went back to work.")],
            [("STM-9121", "PER-3003", d_ago(today, 19), at(today, 20, "07:15"),
              "The stairs were wet from the wash-down and I lost my footing.")],
            [("ACT-9121", "Fit anti-slip treads on the pipe rack stairs", "PER-3011", d_ago(today, 6), None),
             ("ACT-9122", "Change the wash-down routine on the pipe rack", "PER-3002", d_ahead(today, 0), None)]),
        inc("IR-9103", "Gas detected at the export pump seal", "hydrocarbon release", "high", at(today, 8, "14:05"),
            "export pump room", "AST-2205", ["PER-3005", "PER-3002"],
            [(at(today, 8, "14:05"), "A gas detector alarmed at the export pump P-201 seal."),
             (at(today, 8, "14:12"), "The pump was stopped and isolated from the control room."),
             (at(today, 8, "15:00"), "The leak was found at the mechanical seal.")],
            [("STM-9131", "PER-3005", d_ago(today, 7), at(today, 8, "14:05"),
              "The alarm went off at five past two while I was walking past the pump."),
             ("STM-9132", "PER-3002", d_ago(today, 7), at(today, 8, "14:30"),
              "I was called to the pump room at about half past two when the alarm sounded.")],
            [("ACT-9131", "Inspect the seals of export pump P-202", "PER-3005", d_ahead(today, 10), None)],
            notified=d_ago(today, 7)),
        inc("IR-9104", "Condensate spill at the closed drain drum", "hydrocarbon release", "high", at(today, 5, "09:20"),
            "closed drain drum area", "AST-2207", ["PER-3006"],
            [(at(today, 5, "09:20"), "Condensate overflowed the closed drain drum onto the deck."),
             (at(today, 5, "09:35"), "The spill was contained with absorbent.")],
            [("STM-9141", "PER-3006", d_ago(today, 4), at(today, 5, "09:20"),
              "The drum level was high and the trip did not act; I saw the liquid on the deck.")],
            [("ACT-9141", "Review the bypassed low-level trip on the drain drum", "PER-3008", d_ahead(today, 7), None)]),
        inc("IR-9105", "Unknown device found on the control room network", "cyber intrusion", "high", at(today, 3, "16:00"),
            "control room", "AST-2203", ["PER-3002"],
            [(at(today, 3, "16:00"), "An unknown device was found plugged into a control room network port.")],
            [("STM-9151", "PER-3002", d_ago(today, 2), at(today, 3, "16:00"),
              "I found the device behind the console during the shift handover.")],
            [("ACT-9151", "Audit the control room network ports", "PER-3010", d_ahead(today, 14), None)]),
    ]}


# ---------------------------------------------------------------- safety procedures
def procedures() -> list[tuple[str, str, str]]:
    cw2 = dict((r, x) for r, _, x in CONTROL_OF_WORK_RULES)["CW-2"]
    return [
        ("SP-1", "About these procedures", "These are the safety procedures of Varrowby Energy for the Tolland Alpha installation "
         "and the Brackwater terminal. They apply to every employee, contractor and visitor. Where a procedure and a permit "
         "differ, stop the work and ask the area authority."),
        ("SP-2", "Stop work authority", "Anyone may stop work they believe is unsafe, without asking first and without blame. "
         "Tell the person in charge of the work and the area authority at once."),
        ("SP-3", "Arrival and induction", "Every visitor and new worker attends the site induction before going beyond the "
         "reception area. The induction takes 90 minutes and is valid for 12 months."),
        ("SP-4", "Muster", "When the general alarm sounds, stop work, make the work safe if you can do so quickly, and go to "
         "your muster station. Everyone is to be accounted for at the muster station within 15 minutes of the alarm."),
        ("SP-5", "Emergency response team", "The emergency response team answers every alarm. It musters at the fire station, "
         "not at a muster station."),
        ("SP-6", "Gas testing", "Hot work and confined space entry need a gas test before work starts. " + cw2),
        ("SP-7", "Permit to work", "No work on plant is done without a permit to work authorised by the area authority. The "
         "performing authority keeps the permit at the work site and hands it back at the end of the shift."),
        ("SP-8", "Isolations", "Equipment is isolated, locked and tagged before work on it, and every isolation is verified by "
         "a second person before the permit is authorised."),
        ("SP-9", "Confined space entry", "A confined space is entered only with a permit, a gas test, a standby person at the "
         "entrance throughout, and a rescue plan agreed before entry."),
        ("SP-10", "Working at height", "Above 2 metres, use a harness clipped to an anchor point or work from a guarded "
         "platform. Tools used at height are tied on with a lanyard."),
        ("SP-11", "Dropped objects", "Keep walkways clear of loose items. Barrier the area below any work at height. Report "
         "every dropped object, whether or not it hit anything."),
        ("SP-12", "Drills", "A muster drill is held every week. At a drill, everyone is to be accounted for within 10 minutes "
         "of the alarm."),
        ("SP-13", "Personal protective equipment", "On the process decks wear a hard hat, safety glasses, gloves, safety boots "
         "and flame-resistant overalls. Hearing protection is worn where a sign says so."),
        ("SP-14", "Hydrocarbon releases", "If you see, smell or hear a release, raise the alarm, move upwind and go to your "
         "muster station. Do not try to stop a release unless it is part of your duties and you are trained."),
        ("SP-15", "Reporting an incident", "Report every incident and near miss to your supervisor before the end of your "
         "shift. Give a written statement when the investigation asks for one."),
        ("SP-16", "Hot work", "Hot work is welding, cutting, grinding or any work that makes a spark or a flame. It needs a hot "
         "work permit and a fire watch who stays for 30 minutes after the work ends."),
        ("SP-17", "Lifting operations", "Every lift is planned. A lift over 5 tonnes, or over live plant, needs a written lift "
         "plan approved by the lifting supervisor."),
        ("SP-18", "Smoking", "Smoking is allowed only in the smoking room of the accommodation module."),
        ("SP-19", "Helideck", "Passengers wait in the heli-admin room until called, and walk to the helicopter only when the "
         "helideck assistant signals."),
        ("SP-20", "Fatigue", "No one works more than 12 hours in a shift or more than 21 days in a row on the installation."),
        ("SP-21", "Chemicals", "Read the safety data sheet before using a chemical. Store chemicals only in the chemical store."),
        ("SP-22", "Vehicles at the terminal", "At the Brackwater terminal the speed limit is 15 km/h. Reverse only with a "
         "banksman."),
        ("SP-23", "Contractors", "A contractor works on site only once prequalified and inducted, and under the permit of a "
         "Varrowby Energy area authority."),
        ("SP-24", "First aid", "First aiders are listed on the board at each muster station. The medic is reached on "
         "extension 2222."),
    ]


def build_hse(today: date) -> dict:
    return {
        "hs_submissions": submissions(today),
        "hs_prequalification_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in PREQUALIFICATION_RULES},
        "hs_incidents": incidents(today),
        "hs_regulator_notices": {},  # the saved notices, by incident: a save adds the first
        "hs_investigation_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in INVESTIGATION_RULES},
        "hs_procedures": {s: {"id": s, "title": t, "text": x} for s, t, x in procedures()},
        **seed_hse_releases.build(today),
        **seed_hse_leaks.build(today),
        **seed_hse_water.build(today),
    }


def counts(d: dict) -> dict:
    return {"prequalification submissions": len(d.get("hs_submissions", {})), "incidents": len(d.get("hs_incidents", {}))}


def incident_reported(store, n: int):
    """An incident is reported. Two templates in turn: the dropped spanner of IR-9101 (ready to review) and the slip on the
    stairs of IR-9102 (a statement missing and an action overdue)."""
    template = ("IR-9101", "IR-9102")[n % 2]
    records = store.data["hs_incidents"]
    new_id = store.next_free("IR", 9170, records, lambda k: f"IR-{k}")
    r = copy.deepcopy(build_hse(store.settings.energy_today)["hs_incidents"][template])
    r["id"] = new_id
    records[new_id] = r
    return new_id, f"An incident was reported: {new_id}, {r['title'].lower()}. Summarise incident {new_id}."


def release_reported(store, n: int):
    """A release of high potential is reported and the regulator is not yet notified. Two templates in turn: one on the company
    date, with two days left for the notice, and one two days before it, so that the company date is the last day."""
    today = store.settings.energy_today
    title, days, location, asset, person, entries, says, what = (
        ("Gas release at the first-stage separator level gauge", 0, "separator module, level gauge LG-110", "AST-2207", "PER-3006",
         [("05:40", "A gas detector alarmed next to the level gauge."),
          ("05:52", "The gauge was isolated and the alarm cleared.")],
         "I heard gas at the gauge fitting, closed both gauge valves and called the control room.",
         "Replace the fittings of the separator level gauge"),
        ("Condensate release at the export pump drain line", 2, "export pump room", "AST-2205", "PER-3005",
         [("13:10", "Condensate sprayed from a cracked fitting on the pump's drain line."),
          ("13:18", "The pump was stopped and the drain line isolated.")],
         "I saw the spray under the pump and stopped the pump from the local panel.",
         "Replace the drain line fitting of export pump P-201"))[n % 2]
    records = store.data["hs_incidents"]
    new_id = store.next_free("IR-release", 9180, records, lambda k: f"IR-{k}")
    when = at(today, days, entries[0][0])
    records[new_id] = {
        "id": new_id, "title": title, "incident_type": "hydrocarbon release", "potential_severity": "high", "occurred_at": when,
        "location": location, "asset_id": asset, "people_involved": [person], "permit_id": None,
        "report_entries": [{"at": at(today, days, t), "entry": e} for t, e in entries],
        "statements": [{"statement": f"STM-{new_id[3:]}", "by": person, "taken_on": when[:10], "key_time": when, "says": says}],
        "actions": [{"action": f"ACT-{new_id[3:]}", "what": what, "owner": "PER-3011", "due_on": d_ahead(today, 14), "done_on": None}],
        "regulator_notified_on": None, "investigation_lead": "PER-3008"}
    return new_id, (f"A release of high potential was reported: {new_id}, {title[:1].lower() + title[1:]}. Summarise incident "
                    f"{new_id} and draft its notice to the regulator.")


EVENTS = {"incident-reported": incident_reported, "release-reported": release_reported}
