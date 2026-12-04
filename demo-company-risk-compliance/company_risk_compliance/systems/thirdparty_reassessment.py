"""Third-party risk, the reassessment part: the reassessment rules RX-RD-1 to RX-RD-4, the last assessments, the third-party
incidents, the contract changes and the due lists of each relationship owner. One read gives the whole list: one line
for each third party the owner holds, with its tier, its last assessment, the day its cycle falls due and the trigger,
if any, that brings it forward. Nothing here starts an assessment, sets a tier or reads certificates or insurance.
"""

from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from ..seed_thirdparty_reassessment import CYCLE_DAYS, SOON_DAYS
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("overdue", "triggered", "due soon", "not due")
PROPOSALS = ("for the third-party risk analyst, start the reassessment of each third party overdue, with its owner",
             "for the third-party risk analyst, a trigger brings a reassessment forward: decide its scope with the owner",
             "for the relationship owner, a reassessment falls due soon: ask the third party for its file",
             "for the third-party risk analyst, no third party of the owner is due: nothing to start")
DRAFTS = {"list_drafts": "reassessment_due_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def list_or_404(ident: str) -> dict:
        r = d().get("tp_due_lists", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("reassessment due list", ident.strip().upper(),
                            "The third-party risk system holds no reassessment due list with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def one(v: dict) -> dict:
        today = st.settings.company_today
        last = next((a["last_assessed_on"] for a in d()["tp_assessments"].values() if a["third_party_id"] == v["id"]),
                    None)
        head = f"{v['name']}, {v['tier']}."
        if last is None:
            return measure(v["id"], v["name"], "overdue",
                           f"{head} The third party has never been assessed, so it is overdue (RX-RD-1).", v["id"])
        cycle = CYCLE_DAYS[v["tier"]]
        due = date.fromordinal(date.fromisoformat(last).toordinal() + cycle)
        head += f" Last assessed on {long_date(last)}; at {v['tier']} the cycle is {cycle:,} days, so it falls due on " \
                f"{long_date(due.isoformat())}."
        if due < today:
            return measure(v["id"], v["name"], "overdue",
                           f"{head} It is {plural((today - due).days, 'day')} overdue (RX-RD-1).", v["id"])
        later = [i for i in sorted(d()["tp_incidents"].values(), key=lambda i: i["on"])
                 if i["third_party_id"] == v["id"] and i["on"] > last]
        serious = [i for i in later if i["severity"] == "high"]
        changes = [c for c in sorted(d()["tp_contract_changes"].values(), key=lambda c: c["on"])
                   if c["third_party_id"] == v["id"] and c["on"] > last]
        scope = [c for c in changes if c["kind"] == "scope"]
        noted = []
        for i in later:
            if i["severity"] != "high":
                noted.append(f"The incident {i['id']} of {long_date(i['on'])} is of {i['severity']} severity, so it "
                             "triggers nothing (RX-RD-2).")
        for c in changes:
            if c["kind"] != "scope":
                noted.append(f"The contract change {c['id']} of {long_date(c['on'])} is a change of price only, so it "
                             "triggers nothing (RX-RD-3).")
        rest = (" " + " ".join(noted)) if noted else ""
        if serious or scope:
            why = [f"the incident {i['id']} of {long_date(i['on'])}, of high severity: {i['what'].rstrip('.')} (RX-RD-2)"
                   for i in serious] + [f"the contract change {c['id']} of {long_date(c['on'])}, a change of scope: "
                                        f"{c['what'].rstrip('.')} (RX-RD-3)" for c in scope]
            return measure(v["id"], v["name"], "triggered",
                           f"{head} A reassessment is triggered now by {'; and '.join(why)}.{rest}", v["id"])
        left = (due - today).days
        if left <= SOON_DAYS:
            return measure(v["id"], v["name"], "due soon",
                           f"{head} It falls due in {plural(left, 'day')}, within {SOON_DAYS} (RX-RD-1).{rest}", v["id"])
        return measure(v["id"], v["name"], "not due", f"{head} It is not due for {plural(left, 'day')}.{rest}", v["id"])

    def whole(r: dict) -> dict:
        mine = [v for v in sorted(d()["tp_parties"].values(), key=lambda v: int(v["id"].split("-")[1]))
                if v["owner_id"] == r["owner_id"]]
        measures = [one(v) for v in mine]
        count = {m: sum(1 for x in measures if x["standing"] == m) for m in MARKS}
        facts = [("relationship owner", named(d(), r["owner_id"])), ("as of", long_date(r["as_of"])),
                 ("third parties", str(len(measures))),
                 ("overdue", str(count["overdue"]) if count["overdue"] else "none"),
                 ("triggered", str(count["triggered"]) if count["triggered"] else "none"),
                 ("due soon", str(count["due soon"]) if count["due soon"] else "none"),
                 ("not read here", "certificate and insurance expiry"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system starts no assessment and sets no tier: the third-party risk analyst decides.")}

    @reg(app, "get", "/reassessment/rules", "get_reassessment_rules", "Get the reassessment rules",
         "Read the reassessment rules RX-RD-1 to RX-RD-4, each with its id, title and words: the cycle by tier, the "
         "incidents and contract changes that bring a reassessment forward, and what is not read here. It judges no "
         "third party.")
    def get_reassessment_rules():
        return listing(list(d().get("tp_reassessment_rules", {}).values()),
                       sentence="The reassessment rules are RX-RD-1 to RX-RD-4.")

    @reg(app, "get", "/third-party-incidents", "list_third_party_incidents", "List the third-party incidents",
         "List the incidents involving a third party: id, third_party_id, the day (on), severity and what happened. No "
         "filter. It reads only.")
    def list_third_party_incidents():
        items = list(d().get("tp_incidents", {}).values())
        return listing(items, sentence=f"The system holds {plural(len(items), 'third-party incident')}.")

    @reg(app, "get", "/contract-changes", "list_contract_changes", "List the contract changes",
         "List the changes to third-party contracts: id, third_party_id, the day (on), kind (scope or price) and what "
         "changed. No filter. It reads only.")
    def list_contract_changes():
        items = list(d().get("tp_contract_changes", {}).values())
        return listing(items, sentence=f"The system holds {plural(len(items), 'contract change')}.")

    lid_p = Path(..., description="The reassessment due list's id, for example RXDL-7101.")

    @reg(app, "get", "/reassessment-lists/{due_list_id}/review", "get_reassessment_list_review",
         "Get one reassessment due list with every third party measured",
         "Read one relationship owner's reassessment due list whole, in one call, with every third party the owner "
         "holds measured. First the list as opened: the owner and the day. Then, under added_by_the_company: the day of "
         "the review; the facts the reply opens with (relationship owner, as of, third parties, overdue, triggered, due "
         "soon, not read here, status); and measures, one for each third party, each with a standing in the words of "
         "the marks (overdue, triggered, due soon, not due), a sentence with the tier, the last assessment, the day the "
         "cycle falls due and the incident or contract change that triggers a reassessment, and a source. Certificate "
         "and insurance expiry are not read. The read changes nothing. An id the system does not hold answers 404 with "
         "the id written out.")
    def get_reassessment_list_review(due_list_id: str = lid_p):
        return whole(list_or_404(due_list_id))

    draft_operations(app, st, path="/reassessment-lists/{due_list_id}/drafts", id_name="due_list_id",
                     id_example="RXDL-7101", record_or_404=list_or_404, field="list_drafts",
                     label="reassessment_due_lists", what="reassessment due list", list_op="list_reassessment_due_lists",
                     save_op="save_reassessment_due_list", for_whom="third-party risk analyst", marks=MARKS,
                     proposals=PROPOSALS, item_words="a third party of the owner", model_name="ReassessmentDueList",
                     unchanged="The third-party register, the assessments, the incidents and the contracts are "
                               "unchanged; no assessment is started.")
