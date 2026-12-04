"""Service desk, the control evidence part: the evidence rules IT-CE-1 to IT-CE-4, the IT controls, the evidence
records, and the evidence requests, each for some controls and one period. One read gives the whole pack: one line for
each control the request lists, with the records that show it and each gap. Nothing here submits a pack, writes a
record or signs one.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("evidence complete", "gap", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a control",
             "for the IT compliance lead, not ready to submit until each gap is closed",
             "for the IT compliance lead, ready to submit")
DRAFTS = {"evidence_pack_drafts": "control_evidence_packs"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("sd_evidence_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("evidence request", ident.strip().upper(),
                            "The service desk system holds no evidence request with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def one(r: dict, asked: dict):
        """The line of one control: the standing, the sentence, the records and the number of gaps."""
        control = d().get("sd_controls", {}).get(asked["control_id"])
        if control is None:
            return measure(asked["control_id"], "not on the control list", "rules silent",
                           f"The request names {asked['control_id']}, which the control list does not hold. The rules "
                           "say what counts as evidence for a control, and say nothing of one that is not on the list.",
                           r["id"]), 0
        first, last = r["period_from"], r["period_to"]
        if not asked["items"]:
            return measure(control["id"], control["title"], "rules silent",
                           f"The control asks for {control['asks_for']} ({control['policy_clause']}), and the request "
                           "lists no item for it in the period. The rules say a control is evidenced when each item "
                           "listed has a record, and say nothing of a control with no item to show.", r["id"]), 0
        shown, gaps, sources = [], [], []
        for item in asked["items"]:
            held = sorted((e for e in d().get("sd_evidence", {}).values()
                           if e["control_id"] == control["id"] and e["about"] == item), key=lambda e: e["dated_on"])
            inside = [e for e in held if first <= e["dated_on"] <= last]
            signed = [e for e in inside if e.get("signed_by")]
            if signed:
                e = signed[-1]
                when = long_date(e["dated_on"])
                edge = (", the last day of the period, which counts" if e["dated_on"] == last
                        else ", the first day of the period, which counts" if e["dated_on"] == first else "")
                shown.append(f"{item}: {e['id']}, {e['record']}, dated {when}{edge}, signed by {named(d(), e['signed_by'])}.")
                sources.append(e["id"])
            elif inside:
                e = inside[-1]
                gaps.append(f"{item}: {e['id']}, {e['record']}, is dated {long_date(e['dated_on'])}, in the period, and "
                            "nobody signed it, so it does not count (IT-CE-3).")
                sources.append(e["id"])
            elif held:
                e = held[-1]
                after = days_between(last, e["dated_on"])
                where = (f"{plural(after, 'day')} after the period ended" if after > 0
                         else f"{plural(days_between(e['dated_on'], first), 'day')} before the period began")
                gaps.append(f"{item}: {e['id']}, {e['record']}, is dated {long_date(e['dated_on'])}, {where}, so it is "
                            "not evidence for the period (IT-CE-1).")
                sources.append(e["id"])
            else:
                gaps.append(f"{item}: no record is on file (IT-CE-2).")
        asks = f"The control asks for {control['asks_for']} ({control['policy_clause']})."
        source = join(sources) if sources else r["id"]
        if gaps:
            count = f"{len(shown)} of the {plural(len(asked['items']), 'item')} {'is' if len(shown) == 1 else 'are'} shown"
            return measure(control["id"], control["title"], "gap",
                           f"{asks} {count}. {' '.join(shown + gaps)}", source, items=len(asked["items"]),
                           shown=len(shown), gaps=len(gaps)), len(gaps)
        each = "The 1 item" if len(asked["items"]) == 1 else f"Each of the {len(asked['items'])} items"
        return measure(control["id"], control["title"], "evidence complete",
                       f"{asks} {each} is shown (IT-CE-2). {' '.join(shown)}",
                       source, items=len(asked["items"]), shown=len(shown), gaps=0), 0

    def whole(r: dict) -> dict:
        lines = [one(r, asked) for asked in r.get("controls", [])]
        measures = [m for m, _ in lines]
        gaps = sum(n for _, n in lines)
        complete = sum(1 for m in measures if m["standing"] == "evidence complete")
        facts = [("asked by", r["asked_by"]),
                 ("period", f"{long_date(r['period_from'])} to {long_date(r['period_to'])}"),
                 ("controls asked for", str(len(measures))), ("evidence complete", str(complete)),
                 ("gaps", str(gaps) if gaps else "none"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, gaps=gaps,
            decision_note="The system submits nothing and writes no record: the IT compliance lead decides.")}

    @reg(app, "get", "/control-evidence/rules", "get_evidence_rules", "Get the evidence rules",
         "Read the evidence rules IT-CE-1 to IT-CE-4, each with its id, title and words and the clause of the IT policy it "
         "comes from. It judges no control.")
    def get_evidence_rules():
        return listing(list(d().get("sd_evidence_rules", {}).values()),
                       sentence="The evidence rules are IT-CE-1 to IT-CE-4.")

    @reg(app, "get", "/controls", "list_it_controls", "List the IT controls",
         "List the IT controls: id, title, what the control asks for and the clause of the IT policy it comes from. No "
         "filter. It reads only.")
    def list_it_controls():
        items = list(d().get("sd_controls", {}).values())
        return listing(items, sentence=f"{len(items)} IT controls are on the list.")

    @reg(app, "get", "/evidence-records", "list_evidence_records", "List the evidence records",
         "List the evidence records: id, control_id, what the record is about, the record that shows it, the day it is "
         "dated and who signed it (null where nobody did). No filter. It reads only.")
    def list_evidence_records():
        items = list(d().get("sd_evidence", {}).values())
        return listing(items, sentence=f"{len(items)} evidence records are on file.")

    rid_p = Path(..., description="The evidence request's id, for example EVP-8601.")

    @reg(app, "get", "/evidence-requests/{evidence_request_id}/review", "get_evidence_request_review",
         "Get one evidence request with the whole pack",
         "Read one evidence request whole, in one call, with the pack worked out. First the request as raised: who asks, "
         "the period, and the controls with the items each must show. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (asked by, period, controls asked for, evidence complete, gaps, "
         "status); and measures, one for each control the request lists, with a standing in the words of the marks "
         "(evidence complete, gap, rules silent), a sentence that gives what the control asks for, each record that "
         "shows an item with its date and signer, and each gap, and the records as the source. A record dated on the "
         "first or the last day of the period counts; a record nobody signed, a record dated outside the period and an "
         "item with no record are gaps; a control with no item to show is a case the rules hold nothing for. The read "
         "changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_evidence_request_review(evidence_request_id: str = rid_p):
        return whole(request_or_404(evidence_request_id))

    draft_operations(app, st, path="/evidence-requests/{evidence_request_id}/packs", id_name="evidence_request_id",
                     id_example="EVP-8601", record_or_404=request_or_404, field="evidence_pack_drafts",
                     label="control_evidence_packs", what="control evidence pack",
                     list_op="list_control_evidence_packs", save_op="save_control_evidence_pack",
                     for_whom="IT compliance lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a control of the request", model_name="ControlEvidencePack",
                     unchanged="The request and the evidence records are unchanged; nothing is submitted, no record is "
                               "written or signed and no one is told.")
