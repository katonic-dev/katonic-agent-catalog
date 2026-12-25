"""Passenger, the declaration of a bag as lost: step TR-4 of the tracing procedure, taken on a saved follow-up list and in
the name of a member of staff.

The file becomes declared lost and leaves the station's follow-up list, and the tracing records gain one for the bag's
tag, with the day it was declared lost. That record is what BG-2 reads on a claim for the bag, and the day is the one
BG-3 counts its 21 days from.
"""

from __future__ import annotations

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import long_date
from ..seed_ps_bags import DECLARE_AFTER
from .decisions import DraftVersion, StaffName, applied, refuse, saved_draft, stamp, taken_before
from .ps_bags import measure, office_or_404


class BagDeclaration(ForgivingModel):
    draft_version: DraftVersion = Field(..., description="The version of the saved bag follow-up list of the station where the bag was reported.")
    declared_by: StaffName = Field(..., description="The name of the member of staff who declares the bag lost.")


def flight_id_of(d: dict, x: dict) -> str | None:
    """The flight of the file's number that arrived on the day the bag was reported, when the operations system holds it."""
    return next((f["id"] for f in d.get("op_flights", {}).values() if f["flight_number"] == x["flight_number"]
                 and (f.get("actual_arrival") or "")[:10] == x["reported_on"]), None)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "post", "/bag-files/{file_id}/declaration", "declare_bag_lost", "Declare a delayed bag lost (change)",
         "Declare the bag of one open delayed bag file lost, in the name of a member of staff and on a saved follow-up list "
         "of the station where it was reported. Rule TR-4: a bag with no scan is declared lost on day 21 from its report, "
         "and after; day 21 is included. The file's status becomes declared lost, and a tracing record for the tag gives the "
         "day, so a claim for the lost bag can meet BG-2 and its 21 days under BG-3 begin. A file the system does not hold "
         "answers 404. Refused with 409, and nothing changed: a bag declared lost before; a closed file; no saved follow-up "
         "list with that version; a bag a station holds, which is forwarded (TR-3); a bag before day 21; a file with no day "
         "of report. A blank name answers 422.")
    def declare_bag_lost(body: BagDeclaration,
                         file_id: str = Path(..., description="The bag file's id, for example DBF-8102.")):
        with st.lock:
            d, today = st.data, st.settings.airline_today.isoformat()
            fid = file_id.strip().upper()
            x = d.get("ps_bag_files", {}).get(fid)
            if x is None:
                raise not_found("bag file", fid, "The passenger system holds no delayed bag file with that id. Nothing was changed.")
            if x.get("declaration"):
                raise taken_before(f"The bag of {fid} was declared lost", x["declaration"])
            if x["status"] != "open":
                raise refuse(f"{fid} is {x['status']}, and only the bag of an open file is declared lost")
            saved_draft(office_or_404(d, x["reported_at"]), "follow_up_drafts", body.draft_version, "bag follow-up list")
            row = measure(d, x, today)
            if row["standing"] != "due to declare lost":
                rule = f" A bag with no scan is declared lost from day {DECLARE_AFTER} (TR-4)." if row["standing"] == "in tracing" else ""
                raise refuse(f"The bag of {fid} is not due to be declared lost. {row['sentence']}{rule}")
            x["status"], x["declaration"] = "declared lost", stamp(ctx, body.declared_by, draft_version=body.draft_version)
            traces = d.setdefault("ps_bag_traces", {})
            trace = traces.setdefault(x["tag"], {"tag": x["tag"], "flight_id": flight_id_of(d, x), "events": []})
            trace.update(flight_number=x["flight_number"], status="declared lost", delivered_on=None, declared_lost_on=today)
            trace["events"].append({"on": today, "text": f"No bag found by day {row['facts']['age_days']} from the report; "
                                                         "declared lost."})
            st.save()
            return applied(fid, f"The bag of {fid}, tag {x['tag']}, is declared lost on {long_date(today)}, day "
                                f"{row['facts']['age_days']} from its report. The days of a claim for it under BG-3 count from "
                                "this day.", file=x, tracing_record=trace)
