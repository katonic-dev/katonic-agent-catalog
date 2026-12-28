"""Seed of the registry: the fixed register every other system reads and none changes.

One function gives the records of each kind: organisation_records, location_records (wards, beds, clinics),
practitioner_records and patient_records. A later group adds its records by appending to the list its kind's function
returns: group 2 adds patients PAT-1150 to PAT-1169 and practitioners PRC-291 to PRC-298; group 3 adds patients PAT-1170 to
PAT-1190 and practitioners PRC-240 to PRC-254 (PRC-255 to PRC-270 stay free). Each function takes the organisation date,
so every date is built from it.

The helpers at the end (patient_of, practitioner_of, location_of, organisation_of, flag_of, age_on, cover_on, name_of and
the rest) are what the other systems import. Each reads with .get, so it works while a record set is empty.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_authority import build_authority
from .seed_common import long_date, whole_months_between

HOSPITAL = "Halverne General Hospital"
REGISTER_YEAR = 2026  # the year the register's dates of birth are written for; another organisation year moves them with it


def born(today: date, year: int, month: int, day: int) -> str:
    """A date of birth as the register gives it for an organisation date in 2026, moved by whole years with the date."""
    return date(today.year - (REGISTER_YEAR - year), month, day).isoformat()


def years_before(iso: str, years: int) -> str:
    """The same day of the year, a number of years before the given date (29 Feb falls back to 28 Feb)."""
    day = date.fromisoformat(iso[:10])
    try:
        return day.replace(year=day.year - years).isoformat()
    except ValueError:
        return day.replace(year=day.year - years, day=28).isoformat()


# ------------------------------------------------------------------ organisations
def _org(oid, name, kind) -> dict:
    return {"id": oid, "name": name, "kind": kind}


def organisation_records(today: date) -> list[dict]:
    return [
        _org("ORG-501", "Meridia Health Fund", "payer, public"),
        _org("ORG-502", "Harbourline Health Insurance", "payer, private"),
        _org("ORG-503", "Tallowby Mutual Health", "payer, private"),
        _org("ORG-504", "Quayside Family Practice", "referring practice"),
        _org("ORG-505", "Ropewalk Medical Practice", "referring practice"),
        _org("ORG-506", "Saltmarsh Health Centre", "referring practice"),
        _org("ORG-507", "Northgate Surgery", "referring practice"),
        _org("ORG-508", "Ferry Row Practice", "referring practice"),
        _org("ORG-509", "Tannery Lane Medical Group", "referring practice"),
        _org("ORG-510", "Lanternhill Practice", "referring practice"),
        _org("ORG-511", "Marlow Reach Surgery", "referring practice"),
        _org("ORG-512", "Heronsgate Practice", "referring practice"),
        _org("ORG-513", "Cinder Hill Practice", "referring practice"),
        _org("ORG-514", "Port Ilvane Walk-in Practice", "referring practice"),
        _org("ORG-515", "Brackwater Practice", "referring practice"),
        _org("ORG-516", "Harbour View Care Home", "care home"),
        _org("ORG-517", "Ilvane Community Nursing", "community nursing"),
        _org("ORG-518", "Port Ilvane Home Care Agency", "home care agency"),
        _org("ORG-519", "Ilvane Patient Transport", "patient transport"),
        _org("ORG-520", "Larkspur Hospice", "hospice"),
    ]


# ------------------------------------------------------------------ locations
WARDS = [
    # id, name, purpose, beds, ward manager
    ("WRD-31", "Kestrel Ward", "acute medical admissions", 28, "PRC-213"),
    ("WRD-32", "Heron Ward", "medicine for older people", 24, "PRC-214"),
    ("WRD-33", "Osprey Ward", "surgery", 24, "PRC-215"),
    ("WRD-34", "Plover Ward", "orthopaedics", 20, "PRC-216"),
    ("WRD-35", "Tern Ward", "children's ward", 16, "PRC-217"),
    ("WRD-36", "Curlew Ward", "rehabilitation", 18, "PRC-218"),
]
CLINICS = [("CLN-41", "Old Harbour Clinic"), ("CLN-42", "Saltmarsh Clinic"), ("CLN-43", "Northgate Clinic")]


def location_records(today: date) -> list[dict]:
    out = []
    for wid, name, purpose, beds, manager in WARDS:
        number = wid[-2:]
        out.append({"id": wid, "kind": "ward", "name": name, "purpose": purpose, "site": HOSPITAL, "beds": beds,
                    "ward_manager_id": manager, "adult_ward": wid != "WRD-35"})
        out += [{"id": f"BED-{number}{n:02d}", "kind": "bed", "name": f"Bed {n} of {name}", "ward_id": wid, "site": HOSPITAL}
                for n in range(1, beds + 1)]
    out += [{"id": cid, "kind": "clinic", "name": name, "site": "Port Ilvane"} for cid, name in CLINICS]
    return out


# ------------------------------------------------------------------ practitioners
def _prc(pid, name, role, specialty, place=None) -> dict:
    return {"id": pid, "name": name, "role": role, "specialty": specialty, "place": place or HOSPITAL}


def practitioner_records(today: date) -> list[dict]:
    return [
        _prc("PRC-201", "Dr Ansel Varro", "consultant", "orthopaedics"),
        _prc("PRC-202", "Dr Maren Holt", "consultant", "orthopaedics"),
        _prc("PRC-203", "Dr Teodor Brisk", "consultant", "cardiology"),
        _prc("PRC-204", "Dr Isla Wrenfield", "consultant", "general surgery, breast clinic"),
        _prc("PRC-205", "Dr Corvin Ash", "consultant", "general surgery"),
        _prc("PRC-206", "Dr Liesl Drummond", "consultant", "gastroenterology"),
        _prc("PRC-207", "Dr Pell Ostrander", "consultant", "dermatology"),
        _prc("PRC-208", "Dr Saffi Noor", "consultant", "paediatrics"),
        _prc("PRC-209", "Dr Hollis Grane", "consultant", "acute medicine"),
        _prc("PRC-210", "Dr Eda Vantreck", "consultant", "medicine for older people"),
        _prc("PRC-211", "Dr Joaquin Lorne", "consultant", "rehabilitation medicine"),
        _prc("PRC-212", "Dr Mira Castellan", "consultant", "acute medicine"),
        _prc("PRC-213", "Rosa Tennick", "ward manager", None, "WRD-31"),
        _prc("PRC-214", "Bram Ellery", "ward manager", None, "WRD-32"),
        _prc("PRC-215", "Nadia Fross", "ward manager", None, "WRD-33"),
        _prc("PRC-216", "Owain Petch", "ward manager", None, "WRD-34"),
        _prc("PRC-217", "Cleo Abernath", "ward manager", None, "WRD-35"),
        _prc("PRC-218", "Idris Calloway", "ward manager", None, "WRD-36"),
        _prc("PRC-219", "Thea Morland", "site manager", None),
        _prc("PRC-220", "Yusuf Brannock", "referral coordinator", None, "access"),
        _prc("PRC-221", "Gwen Halloway", "waiting list coordinator", None, "access"),
        _prc("PRC-222", "Felix Arden", "discharge coordinator", None, "inpatient"),
        _prc("PRC-223", "Dr Kiri Selwyn", "specialty doctor", "orthopaedics"),
        _prc("PRC-224", "Dr Anouk Pell", "specialty doctor", "general surgery"),
        _prc("PRC-225", "Ines Garrow", "pharmacist", "pharmacy"),
        _prc("PRC-226", "Lior Banet", "occupational therapist", "therapies"),
        _prc("PRC-227", "Sabine Tarrant", "physiotherapist", "therapies"),
        _prc("PRC-228", "Marek Dunlin", "safeguarding lead", None),
        _prc("PRC-229", "Dr Elodie Fenn", "consultant", "cardiology"),
        _prc("PRC-230", "Rafe Calder", "patient flow manager", None),
        # group 2, revenue cycle: from the top of the range downward
        _prc("PRC-298", "Dr Corin Maddox", "consultant", "orthopaedic surgery"),
        _prc("PRC-297", "Hanne Ruskin", "physiotherapist", "therapies"),
        _prc("PRC-296", "Dr Ilse Marrow", "consultant", "gastroenterology"),
        _prc("PRC-295", "Dr Bartholomew Keane", "consultant", "general medicine"),
        _prc("PRC-294", "Dr Oriel Fanshawe", "consultant", "general medicine"),
        _prc("PRC-293", "Dr Agathe Lindqvist", "consultant", "medicine for older people"),
        _prc("PRC-292", "Dr Tobin Achterberg", "consultant", "general surgery"),
        _prc("PRC-291", "Dr Wren Halvorsen", "surgical registrar", "general surgery"),
        # group 3, quality and compliance
        _prc("PRC-240", "Maddox Quill", "staff nurse", None, "WRD-31"),
        _prc("PRC-241", "Dr Oona Fairlie", "consultant", "gastroenterology"),
        _prc("PRC-242", "Dr Casimir Vell", "consultant", "orthopaedics"),
        _prc("PRC-243", "Dr Linnea Shaw", "consultant", "ophthalmology"),
        _prc("PRC-244", "Dr Aurelio Penn", "consultant", "respiratory and sleep medicine"),
        _prc("PRC-245", "Dr Henrike Lasse", "locum consultant", "gastroenterology"),
        _prc("PRC-246", "Tamsin Rook", "staff nurse", None, "WRD-34"),
        _prc("PRC-247", "Joel Marrick", "healthcare assistant", None, "WRD-32"),
        _prc("PRC-248", "Priya Lennard", "staff nurse", None, "WRD-33"),
        _prc("PRC-249", "Esme Torvald", "clinic nurse", None, "CLN-43"),
        _prc("PRC-250", "Dr Rowan Achter", "consultant", "general surgery"),
        _prc("PRC-251", "Dr Signe Hallam", "specialty doctor", "general surgery"),
        _prc("PRC-252", "Dr Tobin Ashgrove", "resident doctor", "acute medicine"),
        _prc("PRC-253", "Wren Callis", "pharmacy technician", "pharmacy"),
        _prc("PRC-254", "Dr Ilse Varden", "consultant", "dermatology"),
    ]


# ------------------------------------------------------------------ patients
SAFEGUARDING_1105 = "a child protection plan is in place; the named social worker is told of every appointment"
VULNERABILITY_1114 = "a learning disability; letters in easy read and a phone call to his carer"
SAFEGUARDING_1122 = ("a safeguarding concern about care at home; a safeguarding plan signed off by the safeguarding lead is "
                     "needed before discharge")
VULNERABILITY_1153 = "a learning disability; a named carer attends appointments"
VULNERABILITY_1159 = "a registered disability (hearing loss)"
VULNERABILITY_1167 = "a registered disability (sight loss)"
SAFEGUARDING_1171 = "an adult safeguarding plan is in place after concerns about care at home"
VULNERABILITY_1186 = "lives alone, aged over 80"
VULNERABILITY_1190 = "a learning disability; her brother is her registered attorney for health decisions"


def payer_cover(today: date, payer_id: str, ends_on: str | None = None) -> list[dict]:
    """A cover with a payer, from long before the organisation date to long after it unless an end is given."""
    return [{"kind": "payer", "payer_id": payer_id, "starts_on": (today - timedelta(days=1200)).isoformat(),
             "ends_on": ends_on or (today + timedelta(days=800)).isoformat()}]


def self_pay(today: date) -> list[dict]:
    return [{"kind": "self-pay", "payer_id": None, "starts_on": (today - timedelta(days=1200)).isoformat(), "ends_on": None,
             "note": "a recorded choice to pay for themselves"}]


def _pat(pid, name, dob, covers, practice, contact, flag_kind=None, flag_reason=None) -> dict:
    return {"id": pid, "name": name, "date_of_birth": dob, "covers": covers, "practice_id": practice,
            "contact_preference": contact, "flag_kind": flag_kind, "flag_reason": flag_reason}


def patient_records(today: date) -> list[dict]:
    def p(pid, name, y, m, dd, payer, practice, contact, flag_kind=None, flag_reason=None):
        covers = self_pay(today) if payer == "self-pay" else payer_cover(today, payer)
        return _pat(pid, name, born(today, y, m, dd), covers, practice, contact, flag_kind, flag_reason)

    # PAT-1105 turns 16 on the day his referral REF-6104 is received, 9 days before the organisation date.
    dob_1105 = years_before((today - timedelta(days=9)).isoformat(), 16)
    # PAT-1106's cover ends on the day her referral REF-6105 is received, 5 days before the organisation date.
    ended_1106 = (today - timedelta(days=5)).isoformat()
    return [
        p("PAT-1101", "Hester Quinlan", 1968, 3, 4, "ORG-501", "ORG-504", "text message"),
        p("PAT-1102", "Amara Tolland", 1979, 6, 19, "ORG-502", "ORG-505", "phone"),
        p("PAT-1103", "Gideon Farrow", 1957, 2, 2, "ORG-501", "ORG-507", "letter"),
        p("PAT-1104", "Nell Ashdown", 1985, 9, 14, "ORG-501", "ORG-506", "email"),
        _pat("PAT-1105", "Callum Reddaway", dob_1105, payer_cover(today, "ORG-501"), "ORG-508", "phone, to his mother",
             "safeguarding", SAFEGUARDING_1105),
        _pat("PAT-1106", "Wilhelmina Strake", born(today, 1990, 8, 30), payer_cover(today, "ORG-503", ended_1106), "ORG-509",
             "email"),
        p("PAT-1107", "Percival Lunt", 1962, 1, 11, "ORG-502", "ORG-504", "letter"),
        p("PAT-1108", "Sorcha Delane", 1999, 5, 7, "ORG-501", "ORG-510", "text message"),
        p("PAT-1109", "Tobias Merrow", 1974, 10, 23, "ORG-503", "ORG-511", "phone"),
        p("PAT-1110", "Marta Haverly", 1971, 4, 12, "ORG-501", "ORG-504", "text message"),
        p("PAT-1111", "Osric Penwarden", 1959, 12, 3, "ORG-502", "ORG-505", "letter"),
        p("PAT-1112", "Delphine Arkwright", 1965, 2, 28, "ORG-501", "ORG-506", "phone"),
        p("PAT-1113", "Bastian Holloway", 1953, 7, 9, "ORG-503", "ORG-507", "letter"),
        p("PAT-1114", "Ruben Fairweather", 1988, 1, 17, "ORG-501", "ORG-508", "phone, to his carer", "vulnerability",
          VULNERABILITY_1114),
        p("PAT-1115", "Agnes Pellow", 1949, 11, 5, "ORG-501", "ORG-509", "letter"),
        p("PAT-1116", "Kasimir Dole", 1980, 3, 21, "ORG-502", "ORG-510", "email"),
        p("PAT-1117", "Fenella Royce", 1962, 9, 30, "ORG-501", "ORG-511", "text message"),
        p("PAT-1118", "Hamish Tarrow", 1958, 6, 14, "self-pay", "ORG-512", "email"),
        p("PAT-1119", "Leontine Barr", 1970, 8, 8, "ORG-503", "ORG-513", "phone"),
        p("PAT-1120", "Ottilie Fenwick", 1995, 1, 2, "ORG-501", "ORG-514", "text message"),
        p("PAT-1121", "Gareth Ilsley", 1960, 4, 26, "ORG-502", "ORG-504", "phone"),
        p("PAT-1122", "Winifred Galloway", 1942, 3, 15, "ORG-501", "ORG-505", "phone, to her daughter", "safeguarding",
          SAFEGUARDING_1122),
        p("PAT-1123", "Rhodri Vance", 1976, 12, 9, "ORG-503", "ORG-506", "text message"),
        p("PAT-1124", "Ambrose Kettle", 1951, 7, 1, "ORG-501", "ORG-507", "phone"),
        p("PAT-1125", "Jessamy Hale", 1983, 10, 18, "ORG-502", "ORG-508", "email"),
        p("PAT-1126", "Silas Brennan", 1966, 2, 6, "ORG-501", "ORG-509", "letter"),
        p("PAT-1127", "Imogen Thackery", 1973, 8, 22, "ORG-502", "ORG-510", "email"),
        p("PAT-1128", "Caspar Wilde", 1955, 5, 13, "self-pay", "ORG-511", "phone"),
        p("PAT-1129", "Elspeth Varga", 1991, 11, 29, "ORG-501", "ORG-512", "text message"),
        p("PAT-1130", "Reginald Moss", 1945, 4, 4, "ORG-501", "ORG-513", "phone"),
        p("PAT-1131", "Dorothea Pym", 1939, 1, 19, "ORG-501", "ORG-514", "phone, to her son"),
        p("PAT-1132", "Lucan Ferris", 2015, 3, 7, "ORG-501", "ORG-504", "phone, to his father"),
        p("PAT-1133", "Philippa Carrow", 1987, 7, 25, "ORG-502", "ORG-505", "email"),
        p("PAT-1134", "Emrys Talbot", 1969, 11, 11, "ORG-503", "ORG-506", "letter"),
        p("PAT-1135", "Rosalind Ashby", 2019, 9, 3, "ORG-501", "ORG-507", "phone, to her mother"),
        p("PAT-1136", "Thaddeus Crane", 1948, 12, 16, "ORG-501", "ORG-508", "letter"),
        p("PAT-1137", "Mirela Haddon", 1993, 2, 8, "ORG-503", "ORG-509", "text message"),
        p("PAT-1138", "August Harker", 1961, 6, 20, "ORG-502", "ORG-510", "email"),
        p("PAT-1139", "Saoirse Blackwood", 2001, 4, 27, "ORG-501", "ORG-511", "text message"),
        p("PAT-1140", "Benedikt Rowe", 1978, 10, 30, "self-pay", "ORG-512", "phone"),
        # group 2, revenue cycle
        p("PAT-1150", "Leona Brask", 1961, 5, 12, "ORG-502", "ORG-504", "letter"),
        p("PAT-1151", "Odile Marren", 1974, 9, 3, "ORG-501", "ORG-506", "letter"),
        p("PAT-1152", "Ruben Hask", 1958, 2, 17, "ORG-503", "ORG-507", "letter"),
        p("PAT-1153", "Matthias Orle", 1990, 7, 21, "self-pay", "ORG-508", "letter to the patient and the carer",
          "vulnerability", VULNERABILITY_1153),
        p("PAT-1154", "Celia Vantor", 1969, 11, 8, "ORG-501", "ORG-509", "letter"),
        p("PAT-1155", "Jonas Pell", 1982, 4, 25, "ORG-502", "ORG-510", "email"),
        p("PAT-1156", "Mira Solvei", 1977, 1, 14, "ORG-501", "ORG-511", "letter"),
        p("PAT-1157", "Tomas Erlund", 1950, 6, 30, "ORG-502", "ORG-512", "letter"),
        p("PAT-1158", "Anja Korrel", 1986, 3, 9, "ORG-503", "ORG-513", "email"),
        p("PAT-1159", "Edvin Starr", 1947, 10, 2, "ORG-501", "ORG-514", "letter", "vulnerability", VULNERABILITY_1159),
        p("PAT-1160", "Lidia Orvane", 1971, 8, 19, "ORG-503", "ORG-515", "letter"),
        p("PAT-1161", "Petra Holm", 1944, 12, 1, "ORG-501", "ORG-504", "letter"),
        p("PAT-1162", "Gideon Rask", 1966, 5, 27, "ORG-502", "ORG-505", "letter"),
        p("PAT-1163", "Wilma Torsk", 1939, 9, 15, "ORG-501", "ORG-506", "letter"),
        p("PAT-1164", "Aurel Bende", 1979, 2, 4, "ORG-503", "ORG-507", "letter"),
        p("PAT-1165", "Sabine Morrow", 1983, 7, 11, "ORG-502", "ORG-508", "email"),
        p("PAT-1166", "Henrik Dalby", 1972, 3, 28, "ORG-501", "ORG-509", "letter"),
        p("PAT-1167", "Greta Ostrow", 1941, 4, 6, "ORG-503", "ORG-510", "large print", "vulnerability", VULNERABILITY_1167),
        p("PAT-1168", "Yusuf Tarell", 1988, 10, 22, "ORG-501", "ORG-511", "letter"),
        p("PAT-1169", "Nora Kessel", 1995, 6, 16, "self-pay", "ORG-512", "email"),
        # group 3, quality and compliance
        p("PAT-1170", "Ottoline Brack", 1952, 2, 12, "ORG-501", "ORG-504", "letter"),
        p("PAT-1171", "Senna Halvorsen", 1964, 6, 3, "ORG-501", "ORG-505", "phone", "safeguarding", SAFEGUARDING_1171),
        p("PAT-1172", "Ludmila Graye", 1941, 9, 27, "ORG-501", "ORG-506", "phone, to her son"),
        p("PAT-1173", "Corwen Tally", 1958, 1, 8, "ORG-502", "ORG-507", "email"),
        p("PAT-1174", "Maud Ellerby", 1960, 4, 19, "ORG-503", "ORG-508", "letter"),
        p("PAT-1175", "Jesper Kaine", 1975, 10, 30, "ORG-502", "ORG-509", "email"),
        p("PAT-1176", "Ilona Fairbank", 1949, 3, 14, "ORG-501", "ORG-510", "letter"),
        p("PAT-1177", "Torvald Neame", 1983, 12, 2, "ORG-501", "ORG-511", "text message"),
        p("PAT-1178", "Bettina Crewe", 1957, 7, 21, "ORG-503", "ORG-512", "phone"),
        p("PAT-1179", "Anselm Varick", 1969, 5, 6, "self-pay", "ORG-513", "email"),
        p("PAT-1180", "Rhona Dask", 1946, 11, 11, "ORG-501", "ORG-514", "phone"),
        p("PAT-1181", "Emeric Stowe", 1972, 8, 25, "ORG-502", "ORG-515", "email"),
        p("PAT-1182", "Pernille Ash", 1951, 2, 9, "ORG-501", "ORG-504", "letter"),
        p("PAT-1183", "Gustav Merriam", 1944, 6, 17, "ORG-501", "ORG-505", "phone"),
        p("PAT-1184", "Odalys Penhale", 1980, 3, 28, "ORG-503", "ORG-506", "text message"),
        p("PAT-1185", "Wendel Okafor-Lind", 1955, 10, 4, "ORG-502", "ORG-507", "letter"),
        p("PAT-1186", "Agathe Morrow", 1938, 1, 15, "ORG-501", "ORG-508", "phone", "vulnerability", VULNERABILITY_1186),
        p("PAT-1187", "Laurits Penn", 1962, 9, 22, "ORG-501", "ORG-509", "letter"),
        p("PAT-1188", "Sunniva Cort", 1948, 7, 7, "ORG-503", "ORG-510", "phone"),
        p("PAT-1189", "Barnaby Ince", 1970, 12, 13, "ORG-502", "ORG-511", "email"),
        p("PAT-1190", "Elin Rask", 1991, 8, 1, "ORG-501", "ORG-512", "letter, to her and her brother", "vulnerability",
          VULNERABILITY_1190),
    ]


# ------------------------------------------------------------------ build
def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def build_registry(today: date) -> dict:
    return {
        "rg_organisations": _keyed(organisation_records(today)),
        "rg_locations": _keyed(location_records(today)),
        "rg_practitioners": _keyed(practitioner_records(today)),
        "rg_patients": _keyed(patient_records(today)),
        **build_authority(),
    }


def counts(d: dict) -> dict:
    return {"patients in the register": len(d.get("rg_patients", {})),
            "practitioners in the register": len(d.get("rg_practitioners", {}))}


EVENTS: dict = {}


# ------------------------------------------------------------------ helpers other systems import
def patient_of(d: dict, patient_id: str | None) -> dict | None:
    return d.get("rg_patients", {}).get((patient_id or "").strip().upper())


def practitioner_of(d: dict, practitioner_id: str | None) -> dict | None:
    return d.get("rg_practitioners", {}).get((practitioner_id or "").strip().upper())


def location_of(d: dict, location_id: str | None) -> dict | None:
    return d.get("rg_locations", {}).get((location_id or "").strip().upper())


def organisation_of(d: dict, organisation_id: str | None) -> dict | None:
    return d.get("rg_organisations", {}).get((organisation_id or "").strip().upper())


def name_of(d: dict, any_id: str | None) -> str | None:
    """The name of a patient, a practitioner, a location or an organisation, or None when the register holds no such id."""
    for rec in (patient_of(d, any_id), practitioner_of(d, any_id), location_of(d, any_id), organisation_of(d, any_id)):
        if rec:
            return rec.get("name")
    return None


def is_referring_practice(d: dict, organisation_id: str | None) -> bool:
    return (organisation_of(d, organisation_id) or {}).get("kind") == "referring practice"


def age_on(patient: dict, on: str) -> int:
    """Age in whole years on the given date. A birthday on that date gives the new age."""
    return whole_months_between(patient["date_of_birth"], on) // 12


def cover_on(patient: dict, on: str) -> dict | None:
    """The cover in force on the given date: a payer's cover whose dates hold it (a cover that ends on that date is in
    force that day), or a recorded choice to pay for themselves. None when nothing is in force."""
    for c in patient.get("covers", []):
        if c.get("starts_on") and c["starts_on"] > on[:10]:
            continue
        if c.get("ends_on") and c["ends_on"] < on[:10]:
            continue
        return c
    return None


def cover_sentence(d: dict, patient: dict, on: str) -> str:
    c = cover_on(patient, on)
    if c is None:
        ended = [x for x in patient.get("covers", []) if x.get("ends_on") and x["ends_on"] < on[:10]]
        last = f" The last cover, with {name_of(d, ended[-1]['payer_id'])} ({ended[-1]['payer_id']}), ended on " \
               f"{long_date(ended[-1]['ends_on'])}." if ended else ""
        return f"{patient['id']} has no cover in force on {long_date(on)}.{last}"
    if c["kind"] == "self-pay":
        return f"{patient['id']} is recorded as paying for themselves on {long_date(on)}."
    end = c.get("ends_on")
    on_end = " The cover ends on that day and is in force on it." if end and end == on[:10] else ""
    return (f"{patient['id']} is covered by {name_of(d, c['payer_id'])} ({c['payer_id']}) on {long_date(on)}, the cover "
            f"running to {long_date(end)}.{on_end}")


def flag_of(d: dict, patient_id: str | None) -> dict | None:
    """The register's safeguarding or vulnerability flag of a patient with its reason, or None when there is none."""
    p = patient_of(d, patient_id)
    if not p or not p.get("flag_kind"):
        return None
    return {"patient_id": p["id"], "name": p.get("name"), "kind": p["flag_kind"], "reason": p.get("flag_reason"),
            "sentence": f"The register holds a {p['flag_kind']} flag for {p['id']} {p['name']}: \"{p.get('flag_reason')}\"."}


def beds_of_ward(d: dict, ward_id: str | None) -> list[dict]:
    return [x for x in d.get("rg_locations", {}).values() if x.get("kind") == "bed" and x.get("ward_id") == ward_id]


def wards(d: dict) -> list[dict]:
    return [x for x in d.get("rg_locations", {}).values() if x.get("kind") == "ward"]
