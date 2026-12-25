"""HSE, part 7: the notice of an incident to the regulator. The notice is saved as a draft, and a named person sends a saved
version.

A saved notice gives the incident by id, the day it happened and the place, and names no id the incident's record does not
hold. The send is held to IS-5 as the investigation summary measures it, and to the decision rules AR-1, AR-2, AR-3 and AR-15.
The saved notices are kept in a record set of their own, one entry for each incident, so a draft leaves the incident as it was.
"""

from __future__ import annotations

import json
import re

from fastapi import HTTPException, Path
from pydantic import Field

from ..common import ForgivingModel, listing, reg
from ..seed_common import days_between, long_date
from ..seed_hse import NOTIFY_DAYS
from .decisions import (OptionalText, PersonId, Text, Whole, applied, held_or_404, holder_for, once, refusal,
                        register_authority_rules, saved_version, signed)
from .hse_incidents import days_after, notification
from .shared import join, plural, who

NOTHING = "Nothing was sent."
FIELD = "regulator_notice_drafts"
FULL_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
               "December")
DASHES = dict.fromkeys((*range(0x2010, 0x2016), 0x2212), "-")  # every other sign written for a hyphen


class NoticeBody(ForgivingModel):
    notice_text: Text = Field(..., description="The notice, in full. It gives the incident's id, the day it happened, for "
                                               "example 25 Nov 2026, and the place in the words of the incident's record.")
    drafted_by: OptionalText = Field(None, description="Who wrote the notice. Free text. Left blank, it is agent.")


class SendBody(ForgivingModel):
    draft_version: Whole = Field(..., ge=1, description="The version of the saved notice to send, for example 1.")
    sent_by: PersonId = Field(..., description="The id of the investigation lead who sends it, for example PER-3008.")
    late_reason: OptionalText = Field(None, description="Why the notice is late. Needed only after the last day for the notice, "
                                                        "and not kept when the notice is in time.")


def ids_in(text: str, prefixes=frozenset()) -> list[str]:
    """The ids a text names, in its order: letters, a hyphen and figures. In small letters it counts when the letters are the
    ones a record of the company starts with."""
    found = re.findall(r"(?<![A-Za-z0-9])([A-Za-z]{1,4})-([0-9]+)(?![A-Za-z0-9])", text.translate(DASHES))
    return list(dict.fromkeys(f"{a.upper()}-{n}" for a, n in found if a.isupper() or a.upper() in prefixes))


def gives_the_day(text: str, day: str) -> bool:
    year, month, n = (int(x) for x in day[:10].split("-"))
    name = FULL_MONTHS[month - 1]
    written = rf"0?{n}\s+(?:{name}|{name[:3]})\s+{year}|{day[:10]}"
    return re.search(rf"(?<![0-9])(?:{written})(?![0-9])", text.translate(DASHES), re.IGNORECASE) is not None


def problems(d: dict, i: dict, text: str) -> list[str]:
    """What is wrong with the text of a notice, a sentence for each."""
    held = set(ids_in(json.dumps({k: v for k, v in i.items() if not k.endswith("_drafts")})))
    prefixes = {k.split("-")[0] for records in d.values() if isinstance(records, dict) for k in records if "-" in str(k)}
    named = ids_in(text, prefixes)
    out = []
    if i["id"] not in named:
        out.append(f"The notice does not give the incident's id, {i['id']}.")
    if not gives_the_day(text, i["occurred_at"]):
        out.append(f"The notice does not give the day it happened, {long_date(i['occurred_at'])}.")
    if " ".join(i["location"].lower().split()) not in " ".join(text.translate(DASHES).lower().split()):
        out.append(f"The notice does not give the place as the record has it, {i['location']}.")
    other = [x for x in named if x not in held]
    if other:
        out.append(f"The notice names {join(other)}, which the record of {i['id']} does not hold.")
    return out


def register(app, ctx) -> None:
    st = ctx.store
    id_p = Path(..., description="The incident's id, for example IR-9104.")

    def incident(ident: str) -> dict:
        return held_or_404(st.data, "hs_incidents", ident, "incident", "HSE system")

    def saved_on(iid: str) -> dict:
        return st.data["hs_regulator_notices"].get(iid) or {"id": iid, FIELD: []}

    @reg(app, "get", "/incidents/{incident_id}/regulator-notice/drafts", "list_regulator_notices",
         "List the notices to the regulator saved for an incident",
         "Read every notice to the regulator saved for one incident, oldest first, each with its version number, who wrote it "
         "and when, and its text. A saved notice is a draft and has not been sent: the incident's read says whether the regulator "
         "is notified. With none saved the list is empty and a sentence says so. An id the system does not hold answers 404 with "
         "the id written out. It reads only.")
    def list_regulator_notices(incident_id: str = id_p):
        i = incident(incident_id)
        items = saved_on(i["id"])[FIELD]
        return listing(items, incident_id=i["id"], sentence=(
            f"{plural(len(items), 'saved regulator notice')} for {i['id']}." if items else
            f"No regulator notice is saved for {i['id']}."))

    @reg(app, "post", "/incidents/{incident_id}/regulator-notice/drafts", "save_regulator_notice",
         "Save a notice of an incident to the regulator (draft)",
         "Save the text of a notice of one incident to the regulator. This is a draft: stored with who wrote it, a time and a "
         "version number, earlier versions kept. The incident is unchanged and nothing is sent. Refused with 422, and nothing "
         "saved, when the text is blank; does not give the incident's id; does not give the day it happened (25 Nov 2026, "
         "25 November 2026 or 2026-11-25); does not give the place in the words of the incident's record; or names an id, "
         "letters with a hyphen and figures, that the incident's record does not hold. The answer names each of these that is "
         "wrong. Whether the incident is to be notified at all is the investigation summary's to say, not the save's. An id the "
         "system does not hold answers 404 and nothing is saved.")
    def save_regulator_notice(body: NoticeBody, incident_id: str = id_p):
        with st.lock:
            i = incident(incident_id)
            wrong = problems(st.data, i, body.notice_text)
            if wrong:
                raise HTTPException(422, " ".join(wrong) + " Nothing was saved.")
            record = st.data["hs_regulator_notices"].setdefault(i["id"], {"id": i["id"], FIELD: []})
            v = st.add_draft(record, FIELD, {"incident_id": i["id"], "notice_text": body.notice_text}, body.drafted_by or "agent")
            return {"applied": True, "kind": "draft", "incident_id": i["id"], "draft": v,
                    "message": f"Version {v['version']} of the regulator notice is saved for {i['id']} as a draft. The incident is "
                               "unchanged and nothing was sent to the regulator."}

    @reg(app, "post", "/incidents/{incident_id}/regulator-notice", "send_regulator_notice",
         "Send a saved notice to the regulator (change)",
         "Send one saved version of the notice of an incident to the regulator, in the name of the investigation lead. The "
         "incident then holds the notice as sent, with who sent it, and the company date as the day the regulator was notified. "
         "Refused with 409, the reason and the rule, and nothing sent, when: the regulator is already notified of the incident; "
         "the person is not held or is not an investigation lead; the incident is not of high potential; its type is not one the "
         "classification covers; no notice with this version is saved for it; or the company date is past the last day for the "
         "notice and no reason for that is given. On the last day itself no reason is needed. A blank person or a bad version "
         "answers 422, an id the system does not hold 404.")
    def send_regulator_notice(body: SendBody, incident_id: str = id_p):
        with st.lock:
            d, today = st.data, st.settings.energy_today.isoformat()
            i = incident(incident_id)
            once(d, i, "regulator_notice", NOTHING)
            if i["regulator_notified_on"]:
                raise refusal(f"The regulator was already notified of {i['id']} on {long_date(i['regulator_notified_on'])}.",
                              ("AR-2", "AR-15"), NOTHING)
            holder_for(d, body.sent_by, "investigation lead", NOTHING)
            row = notification(i, today)
            if row["standing"] not in ("missing", "overdue"):
                said = (f"The rules do not say whether {i['id']} is to be notified." if row["standing"] == "rules silent" else
                        f"{i['id']} is not to be notified under the rules.")
                raise refusal(f"{said} {row['sentence']}", ("IS-5", "AR-15"), NOTHING)
            draft = saved_version(saved_on(i["id"]), FIELD, "regulator notice", body.draft_version, NOTHING)
            last = days_after(i["occurred_at"], NOTIFY_DAYS)
            late = max(0, days_between(last, today))
            if late and body.late_reason is None:
                raise refusal(f"The last day to notify the regulator of {i['id']} was {long_date(last)}, {plural(late, 'day')} before "
                              f"{long_date(today)}, and no reason is given for the late notice.", ("IS-5", "AR-15"), NOTHING)
            i["regulator_notified_on"] = today
            i["regulator_notice"] = signed("sent", body.sent_by, today, draft_version=draft["version"],
                                           notice_text=draft["notice_text"], days_late=late,
                                           late_reason=body.late_reason if late else None)
            st.save()
            when = f"{plural(late, 'day')} after the last day, {long_date(last)}" if late else \
                f"in time: the last day is {long_date(last)}"
            return applied("incident_id", i["id"], "incident", i, (
                f"Version {draft['version']} of the notice of {i['id']} is sent to the regulator by {who(d, body.sent_by)} on "
                f"{long_date(today)}, {when}. The investigation stays open."))

    register_authority_rules(app, st, "hse")
