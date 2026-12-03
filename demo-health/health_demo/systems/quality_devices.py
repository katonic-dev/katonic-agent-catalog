"""Quality, part 6: the device register, the recall notices and the recall rules MD-1 to MD-4, registered on the quality
app.

For a recall notice the system sets every device of the notice's maker and model in the register against the notice's
range of serial numbers, both ends included: affected, on a ward or on loan outside the hospital; not affected; or cannot
tell where no serial number is recorded. Nothing here takes a device out of use or tells anyone.
"""

from __future__ import annotations

import re

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_registry import name_of
from .check_shared import check_models, register_check
from .flow_shared import plural, received_only

DRAFTS = {"recall_drafts": "device_recall_checks"}
MARKS = ("affected", "affected, on loan", "not affected", "cannot tell")
PROPOSALS = ("for the medical devices officer, affected devices to act on",
             "for the medical devices officer, serial numbers to find first",
             "for the medical devices officer, nothing held is affected")

RecallCheck = check_models(
    "DeviceRecallCheck", MARKS, PROPOSALS,
    item_doc="The device: its id, model and serial number, for example: DEV-6201 Vigil M5 patient monitor, serial VM5-04100.",
    proposal_doc="The first that applies: for the medical devices officer, affected devices to act on (any affected or "
                 "affected, on loan); for the medical devices officer, serial numbers to find first (any cannot tell); for "
                 "the medical devices officer, nothing held is affected.",
    rows_doc="One row for each device of the notice's maker and model in the register, in the order of the register.")

SERIAL = re.compile(r"^([A-Z0-9]+)-(\d+)$")


def serial_parts(serial: str | None):
    """VM5-04187 -> ('VM5', 4187). None when there is no serial number or it is not written that way."""
    found = SERIAL.match((serial or "").strip().upper())
    return (found.group(1), int(found.group(2))) if found else None


def register(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def place(dev: dict) -> str:
        if dev["on_loan"]:
            return f"on loan to {dev['on_loan']['to']} since {long_date(dev['on_loan']['since'])}, outside the hospital"
        return f"on {dev['ward_id']} {name_of(d(), dev['ward_id'])}"

    def row(n: dict, dev: dict) -> dict:
        span = f"{n['serial_from']} to {n['serial_to']}"
        item = f"{dev['id']} {dev['model']}, " + (f"serial {dev['serial_number']}" if dev["serial_number"] else "no serial")
        low, high, mine = serial_parts(n["serial_from"]), serial_parts(n["serial_to"]), serial_parts(dev["serial_number"])
        facts = {"device_id": dev["id"], "serial_number": dev["serial_number"], "serial_from": n["serial_from"],
                 "serial_to": n["serial_to"], "in_range": None, "ward_id": dev["ward_id"], "on_loan": dev["on_loan"]}
        if mine is None:
            return {"item": item, "standing": "cannot tell", "source": "the device register", "facts": facts,
                    "sentence": f"No serial number is recorded, so it cannot be checked against {span} (MD-3); it is "
                                f"{place(dev)}."}
        facts["in_range"] = mine[0] == low[0] and low[1] <= mine[1] <= high[1]
        if not facts["in_range"]:
            return {"item": item, "standing": "not affected", "source": "the device register; the recall notice",
                    "facts": facts, "sentence": f"Serial {dev['serial_number']} is outside {span} (MD-1)."}
        return {"item": item, "standing": "affected, on loan" if dev["on_loan"] else "affected",
                "source": "the device register; the recall notice", "facts": facts,
                "sentence": f"Serial {dev['serial_number']} is within {span}, both ends included (MD-1); it is {place(dev)} "
                            "(MD-2)."}

    def measure(n: dict) -> dict:
        held = [x for x in d().get("ql_devices", {}).values() if x["maker"] == n["maker"] and x["model"] == n["model"]]
        rows = [row(n, x) for x in held]
        affected = sum(1 for r in rows if r["standing"].startswith("affected"))
        return {"heading": (f"Recall notice {n['id']} from {n['maker']}, issued on {long_date(n['issued_on'])} and received "
                            f"on {long_date(n['received_on'])}, for the {n['model']}, serial numbers {n['serial_from']} to "
                            f"{n['serial_to']}: the register holds {plural(len(held), 'device')} of that model, "
                            f"{affected} of them in the range."),
                "action_asked": n["action_asked"], "rows": rows}

    @reg(app, "get", "/devices", "list_devices", "List the device register",
         "List every device the quality system's register holds: id, maker, model, serial number (null where none is "
         "recorded), the ward it is on, or where it is on loan and since when. It reads only.")
    def list_devices():
        items = list(d().get("ql_devices", {}).values())
        return listing(items, sentence=f"The device register holds {plural(len(items), 'device')}.")

    @reg(app, "get", "/recall-notices", "list_recall_notices", "List the recall notices held",
         "List the recall notices the quality system holds (id, maker, model, serial_from, serial_to, issued_on, received_on, "
         "action_asked). Nothing is worked out and no saved check is shown: drafts_on_file only counts them. It reads only.")
    def list_recall_notices():
        items = [received_only(x, DRAFTS) for x in d().get("ql_recall_notices", {}).values()]
        return listing(items, sentence=f"The quality system holds {plural(len(items), 'recall notice')}.")

    register_check(
        app, ctx, system="quality", kind="recall notice", record_set="ql_recall_notices", id_field="notice_id",
        id_example="RCL-7702", path="recall-notices", key_of=lambda k: (k or "").strip().upper() or None,
        not_held=lambda k: f"The quality system holds no recall notice {k}.",
        rules_set="ql_recall_rules", rules_path="recall-rules", rules_op="get_recall_rules",
        rules_title="Get the recall rules MD-1 to MD-4",
        rules_text="Read the rules a recall notice is checked against, MD-1 to MD-4, each with its id, title and words. It "
                   "judges no notice: the check read does that.",
        read_path="recall-check", read_op="get_device_recall_check",
        read_title="Get one recall notice with every device of its model checked",
        read_text="Read one recall notice whole, in one call. First the notice as received: the maker, the model, the range of "
                  "serial numbers, the days issued and received, and the action the maker asks. Then, under "
                  "added_by_the_organisation: the day of the check; a heading sentence; the action asked; and rows, one for "
                  "each device of the notice's maker and model in the register, each with the device (item), a standing "
                  "(affected, affected, on loan, not affected, cannot tell), a sentence that gives the serial number against "
                  "the range and where the device is, a source and the facts; and standing_by_item. Both ends of the range are "
                  "included. A device with no serial number recorded cannot be checked. The read takes no device out of use. "
                  "An id the system does not hold answers 404.",
        measure=measure, drafts_path="recall-checks", drafts_field="recall_drafts", drafts_label="device_recall_checks",
        draft_word="device recall check",
        list_drafts_op="list_device_recall_checks", list_drafts_title="List the checks saved on a recall notice",
        list_drafts_text="Read every device recall check saved on one recall notice, oldest first, each with its version, who "
                         "wrote it and when, its rows (item, what the records show, source, mark), its proposal and its "
                         "summary. With none saved the list is empty and a sentence says so. An id the system does not hold "
                         "answers 404.",
        save_op="save_device_recall_check", save_title="Save a device recall check for the medical devices officer (draft)",
        save_text="Save the check of one recall notice: one row for each device of its model, each with what the records "
                  "show, the source and a mark (affected; affected, on loan; not affected; cannot tell), then the proposal "
                  "(for the medical devices officer, affected devices to act on; for the medical devices officer, serial "
                  "numbers to find first; for the medical devices officer, nothing held is affected) and an optional summary. "
                  "This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It "
                  "changes nothing else: no device is taken out of use and no one is told. Refused with 422, and nothing "
                  "saved, when a mark or the proposal is not one of the words above or no row is sent. An id the system does "
                  "not hold answers 404 and nothing is saved.",
        body_model=RecallCheck, unchanged="The register and the notice are unchanged.")
