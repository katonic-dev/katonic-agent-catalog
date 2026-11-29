"""Pieces the four parts of the quality system share: a measure, hours and minutes written out, the patient and the
practitioner as the register gives them, a flag row, and a row model for a save."""

from __future__ import annotations

from ..seed_common import long_date, long_time
from ..seed_registry import flag_of, name_of, patient_of, practitioner_of


def measure(item, rule, standing, sentence, source, **facts) -> dict:
    return {"item": item, "rule": rule, "standing": standing, "sentence": sentence, "source": source, "facts": facts}


def hm(minutes: int) -> str:
    """A length of time as the audit writes it: 15 h 30."""
    return f"{minutes // 60} h {minutes % 60:02d}"


def who(d: dict, any_id: str | None) -> str:
    """An id with its name from the register: PRC-213 Rosa Tennick."""
    if not any_id:
        return "not recorded"
    name = name_of(d, any_id)
    return f"{any_id} {name}" if name else any_id


def when(iso: str | None) -> str | None:
    if not iso:
        return None
    return long_time(iso) if "T" in iso else long_date(iso)


def patient_brief(d: dict, patient_id: str | None) -> dict | None:
    p = patient_of(d, patient_id)
    if not p:
        return None
    return {"id": p["id"], "name": p["name"], "date_of_birth_written_out": long_date(p["date_of_birth"]),
            "contact_preference": p.get("contact_preference"), "flag_kind": p.get("flag_kind"),
            "flag_reason": p.get("flag_reason")}


def practitioner_brief(d: dict, practitioner_id: str | None) -> dict | None:
    p = practitioner_of(d, practitioner_id)
    if not p:
        return None
    return {"id": p["id"], "name": p["name"], "role": p.get("role"), "specialty": p.get("specialty"), "place": p.get("place")}


def flag_row(d: dict, patient_id: str | None, rule: str, record: str | None = None) -> dict | None:
    """A row of its own for a patient with a safeguarding or vulnerability flag, with the register's reason."""
    f = flag_of(d, patient_id)
    if not f:
        return None
    on = f" ({record})" if record else ""
    return measure(f"{f['patient_id']} {f['kind']}", rule, "recorded",
                   f"{f['sentence']}{on} The patient is named in a row of their own. The flag adds no judgement and does not "
                   "change the proposal.", f["patient_id"], flag_kind=f["kind"], flag_reason=f["reason"],
                   name=f["name"])
