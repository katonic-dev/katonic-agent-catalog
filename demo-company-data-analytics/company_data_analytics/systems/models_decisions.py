"""Model registry, the decisions part: the change a member of staff makes in this system, a model record signed, and the
rules of who decides. The helper of every change is decisions.py.
"""

from fastapi import Path
from pydantic import Field

from ..common import Ctx, conflict, reg
from ..seed_common import long_date
from ..seed_models_decisions import SET
from . import decisions as D
from .shared import join

END = "Nothing was signed."
FILLED_BY_THE_OWNER = {"DT-MR-1": ("intended_use", "intended use"), "DT-MR-4": ("limits", "limits")}


class Signature(D.StaffBody):
    draft_version: D.Version
    intended_use: D.Note = Field("", description="The intended use in the owner's own words, where the registry entry holds "
                                                 "none. Left out where it is on file.")
    limits: D.Note = Field("", description="The limits in the owner's own words, where the registry entry holds none. Left out "
                                           "where they are on file.")
    note: D.Note = ""


def install(app, ctx: Ctx):
    st = ctx.store

    def sign_model_record(
            body: Signature,
            record_request_id: str = Path(..., description="The model record request's id, for example DTMD-704.")):
        with st.lock:
            d = st.data
            request = D.record_or_404(d["mo_record_requests"], "model record request", record_request_id, END)
            D.person_or_404(d, body.decided_by, END)
            D.once(d, request, END)
            entry = d["mo_registry"][request["entry_id"]]
            if entry["record_signed_on"]:
                raise conflict(f"The model record of {entry['id']} was already signed on "
                               f"{long_date(entry['record_signed_on'])}. {END}")
            held_as = D.must_hold(d, "DT-AU-41", request, body.decided_by, END)
            draft = D.saved_draft(request, "record_drafts", body.draft_version, "model record", END)
            measures = D.measured(app, "get_model_record_request", request["id"])["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, END)
            filled = {}
            for m in measures:
                field, words = FILLED_BY_THE_OWNER.get(m["item"], ("", ""))
                sent = getattr(body, field) if field else ""
                if m["standing"] != "blank":
                    if sent:
                        raise conflict(f"The {words} of {entry['id']} {'are' if field == 'limits' else 'is'} on file "
                                       f"({m['item']}), and a signature does not change words on file. {END}")
                elif not sent:
                    raise conflict(f"{m['sentence']} A record with a blank field is not signed ({m['item'].split('.')[0]}, "
                                   f"DT-MR-6). {END}")
                else:
                    filled[field] = sent
            entry.update({**filled, "record_signed_on": st.settings.company_today.isoformat()})
            request["status"] = "signed"
            made = D.decide(st, request, decision="sign", decided_by=body.decided_by, held_as=held_as, rule_ids=["DT-AU-41"],
                            draft_version=body.draft_version, note=body.note, filled=list(filled))
            words = join(v for k, v in FILLED_BY_THE_OWNER.values() if k in filled)
            return {"applied": True, "kind": "change", "record_request_id": request["id"], "decision": made,
                    "registry_entry": dict(entry),
                    "message": f"The model record of {entry['id']} is signed in the simulated company. "
                               + (f"The {words} on the entry {'is' if words == 'intended use' else 'are'} the owner's words. "
                                  if filled else "No field was filled. ")
                               + "Nothing is deployed or validated. get_model_record_request and list_registry_entries show it."}

    reg(app, "post", "/model-record-requests/{record_request_id}/sign", "sign_model_record", "Sign a model record (change)",
        "Sign the model record a request asks for, in the name of the owner on the registry entry (DT-AU-41), resting on a saved "
        "model record. A blank intended use or blank limits are filled on the entry with the owner's own words, sent in "
        "intended_use and limits. The entry then carries record_signed_on and the request its decision. It validates and "
        "deploys nothing. "
        + D.refused_when("model record request", END, "the request is already signed",
                         "the entry's record was already signed on another occasion",
                         "the person is not the owner on the entry, or the entry names no owner",
                         "the draft version is not saved or no longer agrees with the records",
                         "words are sent for a field already on file",
                         "a field is still blank, a segment with no evaluation or a missing training data set among them "
                         "(DT-MR-1 to DT-MR-4)"))(sign_model_record)

    D.authority_read(app, st, "models", SET)
