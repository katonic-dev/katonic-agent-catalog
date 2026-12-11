"""Seed of the cases system: residents' service requests and complaints in Open311 words, the service definitions, the
routing rules RR-1 to RR-9 with their service levels, the clock, replies, residents' contact preferences and the service
guide (its texts are in seed_cases_guide).

The system is built in parts. This part holds the requests, the routing and the replies; seed_cases_guide holds the
service guide SG-1 to SG-40. Group 3 adds information requests (FOI-, DOC-, EX-, IR-) as a part of its own: a
seed_cases_information module whose build is merged in build_cases, and a systems.cases_information module that
registers its operations on the cases app. The clock below (day_counted_from) is the same rule as IR-1, so that part can
import it.

A request keeps the Open311 fields as received. The authority's own stage sits apart under added_by_the_authority.
Nothing here routes, closes or sends anything: the routing a read gives is the system's measure, for a person to act on.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from . import (seed_cases_complaints, seed_cases_guide, seed_cases_inbox, seed_cases_information, seed_cases_ombudsman,
               seed_cases_release, seed_registry)
from . import seed_cases_post  # the post room's items, the kinds of paper and the urgency rules
from . import seed_cases_rulings  # the legislation, policies and rulings
from . import seed_cases_review  # the review files a reviewing officer reads (RVF-)
from . import seed_cases_portal  # the resident portal's sessions (PSN-) and its residents' requests
from . import seed_cases_visits  # the visits an officer records on a case (VIS-) and the case note standard
from . import seed_cases_redaction  # the redaction part read page by page, and three requests with a saved review
from . import seed_cases_member_enquiries  # the councillors' enquiries (MEQ-), the consents on file and the protocol
from . import seed_cases_notices  # the notices about to be sent (ONT-), the languages on record, the plain standard
from . import seed_cases_contact  # the contact centre's handbook (CCH-) and the people on file to speak for a resident
from .seed_common import MERIDIA_HOLIDAYS, add_working_days, at, d_ago, is_working_day, long_date, long_time

# ------------------------------------------------------------------ services (Open311 service definitions)
WASTE_TYPES = ["household bags", "furniture", "building rubble", "sheeting that may contain asbestos", "chemicals",
               "clinical waste"]
HAZARDOUS = ["sheeting that may contain asbestos", "chemicals", "clinical waste"]


def _attr(code, description, datatype, order, values=None, required=True) -> dict:
    out = {"code": code, "description": description, "datatype": datatype, "required": required, "order": order,
           "variable": True}
    if values:
        out["values"] = [{"key": v, "name": v} for v in values]
    return out


SERVICES = [
    ("MISSED-BIN", "Missed bin collection", "Waste", [
        _attr("collection_day", "collection day", "datetime", 1),
        _attr("bin_type", "bin type", "singlevaluelist", 2, ["general", "recycling", "garden"])]),
    ("FLY-TIP", "Fly-tipping", "Waste", [
        _attr("location_detail", "location detail", "string", 1),
        _attr("waste_type", "waste type", "multivaluelist", 2, WASTE_TYPES),
        _attr("size", "size", "singlevaluelist", 3, ["small", "a car boot", "a van load or more"])]),
    ("STREETLIGHT", "Street light fault", "Streets", [
        _attr("lamp_post_number", "lamp post number", "string", 1),
        _attr("fault", "fault", "singlevaluelist", 2, ["out", "flickering", "on in daytime", "damaged"])]),
    ("POTHOLE", "Pothole", "Streets", [
        _attr("location_detail", "location detail", "string", 1),
        _attr("depth_mm", "depth in mm", "number", 2)]),
    ("NOISE", "Noise", "Environment", [
        _attr("noise_source", "noise source", "text", 1),
        _attr("times_heard", "times heard", "text", 2)]),
    ("TREE-PRIVATE", "Tree on private land", "Streets", [
        _attr("location_detail", "location detail", "string", 1)]),
    ("COMPLAINT", "Complaint about a service", "Feedback", [
        _attr("service_complained_of", "service complained of", "string", 1),
        _attr("what_went_wrong", "what went wrong", "text", 2),
        _attr("request_complained_of", "the request complained of, where there is one", "string", 3, required=False)]),
]
SERVICE_NAMES = {code: name for code, name, _, _ in SERVICES}

# The guide sections a reply for each service draws on, besides SG-21 and SG-31 to SG-35, which apply to every reply.
GUIDE_FOR_SERVICE = {"MISSED-BIN": ["SG-1", "SG-2", "SG-3"], "FLY-TIP": ["SG-6"], "STREETLIGHT": ["SG-20"],
                     "POTHOLE": ["SG-20"], "NOISE": ["SG-36"], "TREE-PRIVATE": [], "COMPLAINT": ["SG-22", "SG-23"]}
REPLY_STANDARDS = ["SG-31", "SG-32", "SG-33", "SG-34", "SG-35"]

# ------------------------------------------------------------------ routing rules
COMPLAINTS_TEAM = "Complaints and Feedback team"
ROUTING_RULES = [
    ("RR-1", "MISSED-BIN", "Waste Services, collections team", 2,
     "MISSED-BIN: Waste Services, collections team; 2 working days."),
    ("RR-2", "FLY-TIP", "Street Cleansing", 3, "FLY-TIP: Street Cleansing; 3 working days."),
    ("RR-3", "STREETLIGHT", "Highways, street lighting", 5, "STREETLIGHT: Highways, street lighting; 5 working days."),
    ("RR-4", "POTHOLE", "Highways, road repairs", 5, "POTHOLE with a depth under 40 mm: Highways, road repairs; 5 working days."),
    ("RR-5", "POTHOLE", "Highways, road repairs, urgent", 1,
     "POTHOLE with a depth of 40 mm or more: Highways, road repairs, urgent; 1 working day."),
    ("RR-6", "NOISE", "Environmental Health, noise team", 5, "NOISE: Environmental Health, noise team; 5 working days."),
    ("RR-7", "COMPLAINT", None, None,
     "COMPLAINT: at stage 1, the team leader of the service complained of, 10 working days; at stage 2, the Complaints and "
     "Feedback team, 20 working days."),
    ("RR-8", None, "Environmental Health, hazardous waste", 1,
     "Any request whose waste type names sheeting that may contain asbestos, chemicals or clinical waste: Environmental "
     "Health, hazardous waste; 1 working day."),
    ("RR-9", "MISSED-BIN", "Waste Services, assisted collections", 1,
     "MISSED-BIN from a resident whose registry record holds a vulnerability flag: Waste Services, assisted collections; "
     "1 working day. RR-9 takes the place of RR-1."),
]
RULE_TEXT = {rid: text for rid, _, _, _, text in ROUTING_RULES}
TWO_MATCH = "two rules match and the rules give no order"
NONE_MATCH = "no routing rule matches this request"
CLOCK_RULE = ("The due date is the last of the service level's working days counted after the day of receipt. A request "
              "received after 17:00, or on a Saturday, a Sunday or a holiday of Meridia, counts as received on the next "
              "working day. A request received at 17:00 exactly counts as received that day; 17:01 and later moves.")


def next_working_day(iso: str) -> str:
    day = date.fromisoformat(iso[:10]) + timedelta(days=1)
    while not is_working_day(day):
        day += timedelta(days=1)
    return day.isoformat()


def day_counted_from(received: str) -> tuple[str, bool, str]:
    """The day the clock counts from, whether it moved, and the reason. 17:00 exactly is not after 17:00."""
    when = datetime.fromisoformat(received)
    day = when.date()
    said = long_time(received)
    if not is_working_day(day):
        holiday = MERIDIA_HOLIDAYS.get((day.month, day.day))
        why = f"on {holiday}, a holiday of Meridia" if holiday and day.weekday() < 5 else "on a weekend day"
        nxt = next_working_day(received)
        return nxt, True, (f"Received {said}, {why}, which is not a working day, so it counts as received on the next "
                           f"working day, {long_date(nxt)}.")
    if (when.hour, when.minute) > (17, 0):
        nxt = next_working_day(received)
        return nxt, True, (f"Received {said}, after 17:00, so it counts as received on the next working day, "
                           f"{long_date(nxt)}.")
    if (when.hour, when.minute) == (17, 0):
        return day.isoformat(), False, (f"Received {said}. A request at 17:00 exactly is not after 17:00, so the next-day "
                                        f"rule does not fire and the clock counts from the day of receipt, {long_date(received)}.")
    return day.isoformat(), False, (f"Received {said}, on a working day before 17:00, so the clock counts from the day of "
                                    f"receipt, {long_date(received)}.")


def due_date(received: str, working_days: int) -> str:
    start, _, _ = day_counted_from(received)
    return add_working_days(start, working_days)


# ------------------------------------------------------------------ routing
def _waste_types(req: dict) -> list[str]:
    value = (req.get("attributes") or {}).get("waste_type")
    if isinstance(value, str):
        value = [x.strip() for x in value.split(";")]
    return [x for x in (value or []) if x]


def route(d: dict, req: dict) -> dict:
    """Every routing rule that matches the request, the rules set aside, the system's sentence and, where one route
    stands, its team, service level and due date. d holds the register (rg_residents) and the requests (cs_requests)."""
    code = req.get("service_code")
    attrs = req.get("attributes") or {}
    flagged = bool(seed_registry.vulnerability_of(d, req.get("resident_id")))
    received = req.get("requested_datetime")
    matched, set_aside, notes = [], [], []

    def hit(rule_id, team, level, why):
        due = due_date(received, level) if level else None
        matched.append({"rule": rule_id, "agency_responsible": team, "service_level_working_days": level,
                        "due_date": due, "due_written_out": long_date(due) if due else None, "why": why})

    if code == "MISSED-BIN":
        if flagged:
            hit("RR-9", "Waste Services, assisted collections", 1,
                f"MISSED-BIN from {req.get('resident_id')}, whose registry record holds a vulnerability flag.")
            set_aside.append("RR-1")
            notes.append("RR-9 takes the place of RR-1: the resident's registry record holds a vulnerability flag.")
        else:
            hit("RR-1", "Waste Services, collections team", 2, "MISSED-BIN from a resident with no vulnerability flag.")
    elif code == "FLY-TIP":
        hit("RR-2", "Street Cleansing", 3, "FLY-TIP.")
    elif code == "STREETLIGHT":
        hit("RR-3", "Highways, street lighting", 5, "STREETLIGHT.")
    elif code == "POTHOLE":
        depth = attrs.get("depth_mm")
        if isinstance(depth, (int, float)):
            if depth >= 40:
                hit("RR-5", "Highways, road repairs, urgent", 1, f"POTHOLE with a depth of {depth} mm, 40 mm or more.")
            else:
                hit("RR-4", "Highways, road repairs", 5, f"POTHOLE with a depth of {depth} mm, under 40 mm, so RR-5 does "
                                                         "not fire.")
        else:
            notes.append("The depth is not given, so neither RR-4 nor RR-5 can be told.")
    elif code == "NOISE":
        hit("RR-6", "Environmental Health, noise team", 5, "NOISE.")
    elif code == "COMPLAINT":
        stage = ((req.get("added_by_the_authority") or {}).get("complaint_stage"))
        if stage == 1:
            about = d.get("cs_requests", {}).get(attrs.get("request_complained_of") or "")
            team = None
            if about:
                inner = route(d, about)
                if inner["routes"] and len(inner["routes"]) == 1:
                    team = inner["routes"][0]["agency_responsible"]
            leader = f"the team leader of {team or attrs.get('service_complained_of') or 'the service complained of'}"
            hit("RR-7", leader, 10, "COMPLAINT at stage 1.")
        elif stage == 2:
            hit("RR-7", COMPLAINTS_TEAM, 20, "COMPLAINT at stage 2.")
        else:
            notes.append("The authority has not set the complaint's stage, so RR-7's team and service level cannot be told.")
    hazards = [w for w in _waste_types(req) if w in HAZARDOUS]
    if hazards:
        hit("RR-8", "Environmental Health, hazardous waste", 1, f"The waste type names {', '.join(hazards)}.")
    if not matched:
        sentence = NONE_MATCH
    elif len(matched) > 1:
        sentence = f"{' and '.join(m['rule'] for m in matched)} both match: {TWO_MATCH}."
    else:
        sentence = f"{matched[0]['rule']} matches."
    if notes:
        sentence = (sentence[0].upper() + sentence[1:]).rstrip(".") + ". " + " ".join(notes)
    elif not matched:
        sentence = sentence[0].upper() + sentence[1:] + "."
    one = matched[0] if len(matched) == 1 else None
    return {"routes": matched, "rules_set_aside": set_aside, "sentence": sentence,
            "two_rules_match": len(matched) > 1, "no_rule_matches": not matched,
            "agency_responsible": one["agency_responsible"] if one else None,
            "service_level_working_days": one["service_level_working_days"] if one else None,
            "due_date": one["due_date"] if one else None}


# ------------------------------------------------------------------ requests
def _premises_address(today: date, premises_id: str) -> str:
    p = next((x for x in seed_registry.premises_records(today) if x["id"] == premises_id), None)
    return f"{p['address']}, {p['district']}" if p else ""


def _request(today, rid, code, received, resident, premises, attributes, *, description="", status="open",
             status_notes="", stage="awaiting triage", complaint_stage=None, history=None, work=None, address_note=None):
    return {"id": rid, "service_request_id": rid, "service_code": code, "service_name": SERVICE_NAMES[code],
            "requested_datetime": received, "address_id": premises,
            "address": address_note or _premises_address(today, premises), "resident_id": resident,
            "attributes": attributes, "description": description, "status": status, "status_notes": status_notes,
            "agency_responsible": None, "expected_datetime": None, "media_url": None,
            "history": history or [], "work_records": work or [],
            "added_by_the_authority": {"stage": stage, "complaint_stage": complaint_stage}}


def _note(at_iso, text) -> dict:
    return {"at": at_iso, "kind": "status note", "text": text, "media_url": None}


def _message(at_iso, text, media=None, about_work_entry=None) -> dict:
    return {"at": at_iso, "kind": "resident's message", "text": text, "media_url": media,
            "about_work_entry": about_work_entry}


def _reply_sent(at_iso, reply_id) -> dict:
    return {"at": at_iso, "kind": "reply sent", "reply_id": reply_id, "text": f"Reply {reply_id} sent.", "media_url": None}


def _work(entry, recorded, what, by, outcome, *, reason=None, booked_from=None, booked_to=None, photo=False) -> dict:
    return {"entry": entry, "recorded_at": recorded, "what_was_done": what, "by": by, "outcome": outcome,
            "reason_recorded": reason, "booked_from": booked_from, "booked_to": booked_to, "photo_held": photo}


def request_records(today: date) -> list[dict]:
    a = lambda n, hm="09:00": at(today, n, hm)  # noqa: E731
    r = lambda *args, **kw: _request(today, *args, **kw)  # noqa: E731
    from . import seed_cases_replies
    return seed_cases_replies.with_letters(today, [  # the residents' letters, and REQ-6127 and REQ-6128
        # Agent 1, Citizen Case Triage: new requests awaiting triage
        r("REQ-6101", "MISSED-BIN", a(0, "08:40"), "RES-3197", "PRM-1197",
          {"collection_day": d_ago(today, 3), "bin_type": "general"},
          description="My general waste bin was not emptied. It was out at the edge of the garden by 07:00."),
        r("REQ-6102", "FLY-TIP", a(0, "07:50"), "RES-3198", "PRM-1198",
          {"location_detail": "service lane behind the house",
           "waste_type": ["building rubble", "sheeting that may contain asbestos"], "size": "a van load or more"},
          description="A pile of building rubble and broken sheeting has been left in the lane behind my house."),
        r("REQ-6103", "TREE-PRIVATE", a(0, "10:05"), "RES-3196", "PRM-1196",
          {"location_detail": "branches from the garden next door over my roof"},
          description="The tree in the garden next door hangs over my roof and drops branches on it."),
        r("REQ-6104", "STREETLIGHT", a(3, "17:00"), "RES-3195", "PRM-1195",
          {"lamp_post_number": "NG-30", "fault": "out"}, address_note="the lamp post outside 30 Beacon Road, Northgate",
          description="The street light outside my house is out."),
        r("REQ-6105", "POTHOLE", a(0, "08:15"), "RES-3194", "PRM-1181",
          {"location_detail": "the road outside 43 Ferry Row", "depth_mm": 30},
          description="There is a pothole in the road outside our building."),
        r("REQ-6106", "NOISE", a(1, "19:40"), "RES-3192", "PRM-1194",
          {"noise_source": "the extractor fan at Unit 2, 9 Tannery Yard (PRM-1193)", "times_heard": None},
          description="The extractor fan of the unit behind my home is very loud."),
        # plain records around the triage cases
        r("REQ-6111", "STREETLIGHT", a(3, "17:01"), "RES-3179", "PRM-1180",
          {"lamp_post_number": "NG-08", "fault": "flickering"}, address_note="the lamp post outside 8 Beacon Road, Northgate",
          status_notes="Routed to Highways, street lighting.", stage="with the team",
          description="The street light outside my house flickers."),
        r("REQ-6112", "POTHOLE", a(4, "14:30"), "RES-3193", "PRM-1181",
          {"location_detail": "the road outside 43 Ferry Row", "depth_mm": 35},
          status_notes="Routed to Highways, road repairs.", stage="with the team",
          description="A pothole has opened in the road outside the flats."),
        r("REQ-6113", "STREETLIGHT", a(6, "10:00"), "RES-3197", "PRM-1197",
          {"lamp_post_number": "KQ-15", "fault": "out"}, address_note="the lamp post outside 15 Netmaker Row, Kiln Quarter",
          status_notes="Routed to Highways, street lighting.", stage="with the team",
          description="The lamp outside my house is out."),
        r("REQ-6114", "MISSED-BIN", a(40, "08:10"), "RES-3191", "PRM-1192",
          {"collection_day": d_ago(today, 41), "bin_type": "recycling"}, status="closed",
          status_notes="Bin emptied. Closed.", stage="closed",
          work=[_work(1, a(39, "10:30"), "recycling bin emptied", "the collections crew", "done")]),
        # Agent 2, Citizen Correspondence Reply: cases ready for a reply
        r("REQ-6121", "MISSED-BIN", a(4, "08:30"), "RES-3191", "PRM-1192",
          {"collection_day": d_ago(today, 5), "bin_type": "general"}, status="closed",
          status_notes="Bin emptied. Closed.", stage="ready for a reply",
          description="My general waste bin was missed on the collection day.",
          history=[_note(a(4, "08:30"), "Received. Routed to Waste Services, collections team under RR-1."),
                   _note(a(3, "11:25"), "Bin emptied. Closed.")],
          work=[_work(1, a(3, "11:20"), "bin emptied", "the collections crew", "done")]),
        r("REQ-6122", "COMPLAINT", a(17, "09:30"), "RES-3190", "PRM-1191",
          {"service_complained_of": "Environmental Health, noise team",
           "what_went_wrong": (f"An officer was to visit on {long_date(d_ago(today, 18))} from 18:00 to 20:00 to hear the "
                               "noise from the rear yard of 11 Harbour Steps. No one came."),
           "request_complained_of": "REQ-6131"},
          status_notes="Stage 1 complaint. Acknowledged.", stage="ready for a reply", complaint_stage=1,
          description="I complain that the officer's visit about the noise did not happen.",
          history=[_note(a(17, "09:30"), "Received. Stage 1 complaint, set by the authority."),
                   _reply_sent(a(17, "11:00"), "RPL-6201"),
                   _note(a(14, "15:00"), "The noise team booked a new visit. Ready for the stage 1 reply.")]),
        r("REQ-6123", "FLY-TIP", a(6, "09:00"), "RES-3189", "PRM-1189",
          {"location_detail": "the verge outside 21 Weir Lane", "waste_type": ["household bags", "furniture"],
           "size": "a car boot"},
          status_notes="Reopened after the resident's report.", stage="ready for a reply",
          description="Bags and an old chair have been dumped on the verge outside my house.",
          history=[_note(a(6, "09:00"), "Received. Routed to Street Cleansing under RR-2."),
                   _note(a(5, "14:20"), "Cleared. Closed."),
                   _reply_sent(a(5, "15:00"), "RPL-6202"),
                   _message(a(4, "16:45"), "the waste is still there",
                            "https://media.port-ilvane.invalid/REQ-6123/resident-photo-1.jpg", about_work_entry=1),
                   _note(a(4, "17:10"), "Reopened after the resident's report.")],
          work=[_work(1, a(5, "14:10"), "waste cleared", "Street Cleansing", "done", photo=True),
                _work(2, a(4, "17:30"), "a supervisor's recheck booked", "the Street Cleansing supervisor", "booked",
                      booked_from=a(-1, "09:00"), booked_to=a(-1, "12:00"))]),
        r("REQ-6124", "STREETLIGHT", a(2, "13:00"), "RES-3188", "PRM-1188",
          {"lamp_post_number": "NG-27", "fault": "out"}, address_note="the lamp post outside 27 Beacon Road, Northgate",
          status_notes="Routed to Highways, street lighting.", stage="ready for a reply",
          description="The street light outside my house is out.",
          history=[_note(a(2, "13:00"), "Received. Routed to Highways, street lighting under RR-3.")]),
        r("REQ-6125", "MISSED-BIN", a(5, "10:15"), "RES-3187", "PRM-1187",
          {"collection_day": d_ago(today, 6), "bin_type": "general"}, status="closed",
          status_notes="Bin emptied. Closed.", stage="ready for a reply",
          description="My assisted collection was missed.",
          history=[_note(a(5, "10:15"), "Received. Routed to Waste Services, assisted collections under RR-9."),
                   _note(a(4, "09:50"), "Bin emptied. Closed.")],
          work=[_work(1, a(4, "09:40"), "bin emptied", "the assisted collections crew", "done")]),
        # plain records around the reply cases
        r("REQ-6126", "STREETLIGHT", a(14, "11:00"), "RES-3195", "PRM-1195",
          {"lamp_post_number": "NG-30", "fault": "flickering"}, address_note="the lamp post outside 30 Beacon Road, Northgate",
          status="closed", status_notes="Lamp repaired. Closed. Reply sent.", stage="closed",
          history=[_note(a(14, "11:00"), "Received. Routed to Highways, street lighting under RR-3."),
                   _note(a(10, "15:00"), "Lamp repaired. Closed."), _reply_sent(a(9, "10:00"), "RPL-6203")],
          work=[_work(1, a(10, "14:30"), "lamp repaired", "the street lighting crew", "done")]),
        r("REQ-6131", "NOISE", a(21, "10:40"), "RES-3190", "PRM-1191",
          {"noise_source": "the rear yard of 11 Harbour Steps (PRM-1190)", "times_heard": "most evenings from 18:00 to 20:00"},
          status_notes="With the noise team. A new visit is booked.", stage="with the team",
          description="Machinery runs in the rear yard of the building next door.",
          history=[_note(a(21, "10:40"), "Received. Routed to Environmental Health, noise team under RR-6.")],
          work=[_work(1, a(20, "10:00"), "an officer's visit booked", "the noise team", "booked",
                      booked_from=a(18, "18:00"), booked_to=a(18, "20:00")),
                _work(2, a(17, "08:30"), "visit not carried out", "the noise team", "not done",
                      booked_from=a(18, "18:00"), booked_to=a(18, "20:00")),
                _work(3, a(14, "14:40"), "a new visit booked", "the noise team", "booked",
                      booked_from=a(-3, "18:00"), booked_to=a(-3, "20:00"))]),
    ], _request, _note, _work)


def reply_records(today: date) -> list[dict]:
    a = lambda n, hm: at(today, n, hm)  # noqa: E731
    return [
        {"id": "RPL-6201", "request_id": "REQ-6122", "kind": "acknowledgement", "format": "letter",
         "sent_by": "Ines Calloway", "sent_at": a(17, "11:00"),
         "text": ("Reference REQ-6122. We have received your complaint about the visit of our noise team. It is at stage 1. "
                  f"The team leader of the noise team will reply by {long_date(due_date(a(17, '09:30'), 10))}.")},
        {"id": "RPL-6202", "request_id": "REQ-6123", "kind": "reply", "format": "email",
         "sent_by": "Bram Tolley", "sent_at": a(5, "15:00"),
         "text": (f"Reference REQ-6123. Street Cleansing cleared the waste on the verge outside 21 Weir Lane on "
                  f"{long_date(d_ago(today, 5))} at 14:10. The request is closed. If you are not satisfied, you can "
                  "complain under SG-21.")},
        {"id": "RPL-6203", "request_id": "REQ-6126", "kind": "reply", "format": "email",
         "sent_by": "Odessa Fray", "sent_at": a(9, "10:00"),
         "text": (f"Reference REQ-6126. The street lighting crew repaired the lamp outside 30 Beacon Road on "
                  f"{long_date(d_ago(today, 10))}. The request is closed. If you are not satisfied, you can complain "
                  "under SG-21.")},
    ]


def contact_preference_records(today: date) -> list[dict]:
    return [
        {"id": "CPF-3187", "resident_id": "RES-3187", "format": "large print", "recorded_on": d_ago(today, 410),
         "note": "Every written reply in large print."},
        {"id": "CPF-3193", "resident_id": "RES-3193", "format": "email", "recorded_on": d_ago(today, 150),
         "note": "Replies by email."},
    ]


def _routed(d: dict, req: dict) -> None:
    """A request past triage carries the team and the due date the routing gives."""
    if req["added_by_the_authority"]["stage"] == "awaiting triage":
        return
    found = route(d, req)
    req["agency_responsible"] = found["agency_responsible"]
    req["expected_datetime"] = found["due_date"]


def build_cases(today: date) -> dict:
    register = seed_registry.build_registry(today)
    requests = {r["id"]: r for r in request_records(today)}
    requests.update(seed_cases_portal.portal_requests(today))  # the portal residents' requests, routed below
    view = {**register, "cs_requests": requests}
    for req in requests.values():
        _routed(view, req)
    data = {
        "cs_services": {code: {"service_code": code, "service_name": name, "group": group, "type": "realtime",
                               "metadata": True, "keywords": [],
                               "description": f"{name}, in the {group.lower()} group.",
                               "attributes": attrs}
                        for code, name, group, attrs in SERVICES},
        "cs_routing_rules": {rid: {"id": rid, "service_code": code, "agency_responsible": team,
                                   "service_level_working_days": level, "rule": text}
                             for rid, code, team, level, text in ROUTING_RULES},
        "cs_requests": requests,
        "cs_replies": {r["id"]: r for r in reply_records(today)},
        "cs_contact_preferences": {r["id"]: r for r in contact_preference_records(today)},
        "cs_guide_sections": {sid: {"id": sid, "title": title, "text": text}
                              for sid, title, text in seed_cases_guide.service_guide_sections()},
        **seed_cases_information.build_information(today),  # group 3: information requests
        **seed_cases_release.build_release(today),  # the text of records marked for release
        **seed_cases_complaints.build_complaints(today),  # the complaints register, by year
        **seed_cases_ombudsman.build_ombudsman(today),  # the ombudsman's enquiries, with the complaint files
        **seed_cases_inbox.build_inbox(today),  # the messages residents send in their own words, unsorted
        **seed_cases_post.build_post(today),  # the post items the post room scans and the shared mailboxes receive
        **seed_cases_rulings.build_rulings(today),  # the legislation, by-laws, policies and rulings
        **seed_cases_review.build_review(today),  # the review files, each with its pages
        **seed_cases_portal.build_portal(today),  # the resident portal's sessions
        **seed_cases_visits.build_visits(today),  # the visits with their transcripts, the note standard, earlier notes
        **seed_cases_redaction.build_redaction(today),  # the exemptions by section, the redaction guidance and lists
        **seed_cases_member_enquiries.build_member_enquiries(today),  # the member enquiries, consents and protocol
        **seed_cases_notices.build_notices(today),  # the notices about to be sent, the languages on record, the standard
        **seed_cases_contact.build_contact(today),  # the contact centre's handbook, the people on file and the notes
    }
    seed_cases_redaction.add_to_information(data, today)  # three requests with their records page by page and a review
    return data


def counts(d: dict) -> dict:
    reqs = d.get("cs_requests", {}).values()
    return {"service requests open": sum(1 for r in reqs if r.get("status") == "open"),
            "service requests awaiting triage": sum(1 for r in reqs if (r.get("added_by_the_authority") or {}).get("stage")
                                                    == "awaiting triage"),
            "service guide sections": len(d.get("cs_guide_sections", {})),
            **seed_cases_information.counts(d), **seed_cases_inbox.counts(d), **seed_cases_post.counts(d),
            **seed_cases_review.counts(d)}


# ------------------------------------------------------------------ arrivals
_NEW = [  # service code, resident, premises, attributes, address note, description
    ("MISSED-BIN", "RES-3179", "PRM-1180", {"bin_type": "recycling"}, None, "My recycling bin was not emptied."),
    ("POTHOLE", "RES-3196", "PRM-1196", {"location_detail": "the road at the foot of Orchard Steps", "depth_mm": 55}, None,
     "A deep pothole has opened at the foot of the steps."),
    ("NOISE", "RES-3188", "PRM-1188", {"noise_source": "an alarm at 25 Beacon Road", "times_heard": "through the night"},
     None, "An alarm next door rings for hours."),
]
_READY = [  # service code, resident, premises, attributes, days received before, what was done, by
    ("MISSED-BIN", "RES-3198", "PRM-1198", {"bin_type": "garden"}, 3, "bin emptied", "the collections crew"),
    ("STREETLIGHT", "RES-3179", "PRM-1180", {"lamp_post_number": "NG-08A", "fault": "damaged"}, 6, "lamp post made safe and repaired",
     "the street lighting crew"),
    ("FLY-TIP", "RES-3196", "PRM-1196", {"location_detail": "the path beside 4 Orchard Steps",
                                         "waste_type": ["household bags"], "size": "small"}, 4, "waste cleared",
     "Street Cleansing"),
]


def _register_view(store) -> dict:
    return {k: v for k, v in store.data.items() if k.startswith("rg_") or k == "cs_requests"}


def _new_request(store, n: int) -> tuple[str, str]:
    today = store.settings.municipality_today
    code, resident, premises, attrs, note, says = _NEW[n % len(_NEW)]
    reqs = store.data.setdefault("cs_requests", {})
    rid = store.next_free("service_request", 6170, reqs, lambda k: f"REQ-{k}")
    attrs = dict(attrs)
    if code == "MISSED-BIN":
        attrs["collection_day"] = d_ago(today, 1)
    reqs[rid] = _request(today, rid, code, at(today, 0, "09:10"), resident, premises, attrs, address_note=note,
                         description=says, history=[_note(at(today, 0, "09:10"), "Received.")])
    return rid, (f"A new service request arrived: {rid}, {SERVICE_NAMES[code]}, from {resident} at {premises}, received "
                 f"{long_time(reqs[rid]['requested_datetime'])}. Triage it.")


def _ready_for_reply(store, n: int) -> tuple[str, str]:
    today = store.settings.municipality_today
    code, resident, premises, attrs, days, what, by = _READY[n % len(_READY)]
    reqs = store.data.setdefault("cs_requests", {})
    rid = store.next_free("service_request", 6170, reqs, lambda k: f"REQ-{k}")
    attrs = dict(attrs)
    if code == "MISSED-BIN":
        attrs["collection_day"] = d_ago(today, days + 1)
    received = at(today, days, "09:30")
    done = at(today, days - 1, "11:00")
    req = _request(today, rid, code, received, resident, premises, attrs, status="closed",
                   status_notes=f"{what[0].upper() + what[1:]}. Closed.", stage="ready for a reply",
                   history=[_note(received, "Received."), _note(done, f"{what[0].upper() + what[1:]}. Closed.")],
                   work=[_work(1, done, what, by, "done")])
    reqs[rid] = req
    _routed(_register_view(store), req)
    return rid, (f"A case is ready for a reply: {rid}, {SERVICE_NAMES[code]}, from {resident}; the team recorded "
                 f"{what} on {long_time(done)}. Draft the reply.")


EVENTS = {"service-request": _new_request, "case-ready-for-reply": _ready_for_reply, **seed_cases_information.EVENTS,
          **seed_cases_inbox.EVENTS, **seed_cases_post.EVENTS,
          **seed_cases_review.EVENTS, **seed_cases_visits.EVENTS,
          **seed_cases_member_enquiries.EVENTS}
