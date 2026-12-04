"""Engineering, the part of Airworthiness Directive Applicability Pack: one read of a new directive with its text in
sentences, the date it must be complied with by, and the parts installed on the fleet, and the drafts of the pack.

The read judges nothing. Which part numbers, serials and modifications the directive names is in its words, which the
engineering system does not parse: the workflow's model step reads them, and its code holds each installed part to
them. The date to comply by is the effective date plus the days the directive gives, which the system records as fields.

Nothing here raises an engineering order, grounds an aircraft or changes a record. Every save is a draft.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from .shared import as_received, plural, register_drafts

OWN = {"applicability_drafts": "applicability_packs"}
MARKS = ("applies", "does not apply", "cannot tell")
PROPOSALS = ("for the engineer, serials or modifications to confirm before the order is raised",
             "for the engineer, an engineering order to raise",
             "for the engineer, no installed part affected to confirm")


def directive_or_404(d: dict, directive_id: str) -> dict:
    did = (directive_id or "").strip().upper()
    held = next((x for x in d.get("en_new_directives", []) if x["id"] == did), None)
    if held is None:
        if did in d.get("en_directives", {}):
            raise not_found("new directive", did, f"{did} is a directive already assessed, with its compliance recorded "
                                                  "on each aircraft. Nothing else was looked up and nothing was saved.")
        raise not_found("directive", did, "The engineering system holds no directive with that id. Nothing else was "
                                          "looked up and nothing was saved.")
    return held


def sentences(text: str) -> list[str]:
    """The directive's text cut after each full stop that ends a sentence."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text or "") if s.strip()]


def whole(d: dict, rec: dict, today: str) -> dict:
    by = (date.fromisoformat(rec["effective_on"]) + timedelta(days=rec["comply_within_days"])).isoformat()
    parts = sorted(d.get("en_installed_parts", []), key=lambda p: (p["aircraft_id"], p["position"]))
    return {**as_received(rec, OWN), "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{rec['id']} {rec['title']}, effective {long_date(rec['effective_on'])}, to be complied with "
                     f"within {rec['comply_within_days']} days: by {long_date(by)}."),
        "comply_by": by,
        "sentences": sentences(rec["text"]),
        "installed_parts": parts,
        "note": ("The system reads no applicability from the text and raises no engineering order: the engineer "
                 "decides.")}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/new-directives", "list_new_directives", "List the new airworthiness directives",
         "List the airworthiness directives received and not yet assessed: id, title, the day received, the effective "
         "date, the days to comply within and the text. It reads only.")
    def list_new_directives():
        items = [as_received(x, OWN) for x in d().get("en_new_directives", [])]
        return listing(items, sentence=f"The engineering system holds {plural(len(items), 'new directive')}.")

    @reg(app, "get", "/installed-parts", "list_installed_parts", "List the parts installed on the fleet",
         "List the parts installed on the fleet that a directive may name: the aircraft, the position, the part number, "
         "the serial number and the modifications embodied, each empty where not recorded. It reads only.")
    def list_installed_parts():
        items = d().get("en_installed_parts", [])
        return listing(items, sentence=f"Found {plural(len(items), 'installed part')}.")

    @reg(app, "get", "/directives/{directive_id}/applicability-inputs", "get_directive_applicability_inputs",
         "Get a new directive's text in sentences, its date to comply by and the parts installed on the fleet",
         "Read one new airworthiness directive for its applicability pack, in one call. First the directive as received, "
         "with its text. Then, under added_by_the_system: a headline, the date to comply by (the effective date plus the "
         "days the directive gives), the text cut into sentences in order, and every part installed on the fleet with "
         "its aircraft, position, part number, serial number and modifications, each empty where not recorded. The read "
         "judges nothing and raises nothing. A directive the system does not hold, or one already assessed, answers 404 "
         "with the reason written out.")
    def get_directive_applicability_inputs(
            directive_id: str = Path(..., description="The directive's id, for example DIR-0603.")):
        return whole(d(), directive_or_404(d(), directive_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/directives/{directive_id}/applicability-packs",
                    find=lambda i: directive_or_404(d(), i),
                    field="applicability_drafts", noun="directive applicability pack",
                    list_op="list_directive_applicability_packs", save_op="save_directive_applicability_pack",
                    id_name="directive", id_param="directive_id", id_desc="The directive's id, for example DIR-0603.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The installed part, for example: ACF-302 left main landing gear side brace actuator, s/n 2150.",
                    who="the engineer",
                    unchanged="The directive and the installed parts stay as they were, and no engineering order is raised.")
