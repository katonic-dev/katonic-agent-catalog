"""Internal audit, the sampling part: the sampling rules RX-SS-1 to RX-SS-6 and the sampling requests. One read gives
the whole proposal: one line for each set rule run over the whole population, with every item that breaks it, and as
facts the method RX-SS-1 gives for the population left once the exceptions are taken out, and the count it implies.
Nothing here selects a sample.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, usd
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("exceptions found", "none found")
PROPOSALS = ("for the auditor, items break a set rule: decide whether to test each in full and set the sample from the "
             "rest",
             "for the auditor, no item breaks a set rule: set the method and the sample")
DRAFTS = {"proposal_drafts": "sample_selection_proposals"}


def method(left: int) -> tuple[str, int]:
    """RX-SS-1 on the population left once the exceptions are taken out: the method in words, and the items it picks."""
    if left < 60:
        return "every item tested, as the population is fewer than 60 items (RX-SS-1)", left
    if left <= 250:
        return "25 items picked at random, as the population is from 60 to 250 items (RX-SS-1)", 25
    return f"40 items picked at an even interval of one in every {left // 40}, as the population is over 250 items " \
           "(RX-SS-1)", 40


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("au_sampling_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("sampling request", ident.strip().upper(),
                            "The internal audit system holds no sampling request with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def breaks(r: dict, rule: str) -> list:
        """Each item that breaks the rule, with the words that say how."""
        items = r["items"]
        if rule == "RX-SS-2":
            return [(i["item"], f"{i['item']} {usd(i['amount'])}") for i in items if i["amount"] >= r["threshold_usd"]]
        if rule == "RX-SS-3":
            return [(i["item"], f"{i['item']} keyed and approved by {named(d(), i['keyed_by'])}") for i in items
                    if i["approved_by"] == i["keyed_by"]]
        if rule == "RX-SS-4":
            return [(i["item"], f"{i['item']} has no approver") for i in items if not i["approved_by"]]
        seen: dict = {}
        out = []
        for i in items:
            key = (i["payee_id"], i["amount"])
            if key in seen:
                out.append((i["item"], f"{i['item']} repeats {seen[key]}: {i['payee_id']}, {usd(i['amount'])}"))
            else:
                seen[key] = i["item"]
        return out

    def one(r: dict, rule: dict) -> tuple[dict, list]:
        found = breaks(r, rule["id"])
        over = f" of {usd(r['threshold_usd'])}" if rule["id"] == "RX-SS-2" else ""
        head = f"{rule['title']}{over}, run over all {len(r['items'])} items."
        if not found:
            return measure(rule["id"], rule["title"], "none found", f"{head} No item breaks it ({rule['id']}).",
                           r["id"]), []
        return measure(rule["id"], rule["title"], "exceptions found",
                       f"{head} {plural(len(found), 'item')} {'breaks' if len(found) == 1 else 'break'} it, "
                       f"{'tested' if len(found) == 1 else 'each tested'} in full: "
                       f"{'; '.join(w for _, w in found)} ({rule['id']}).", r["id"],
                       items=[i for i, _ in found]), [i for i, _ in found]

    def whole(r: dict) -> dict:
        area = d()["au_areas"][r["area_id"]]
        rules = d()["au_sampling_rules"]
        measures, taken = [], set()
        for rid in r["set_rules"]:
            m, found = one(r, rules[rid])
            measures.append(m)
            taken.update(found)
        left = len(r["items"]) - len(taken)
        words, picks = method(left)
        facts = [("area", f"{area['id']} {area['name']}"), ("population", r["population_title"]),
                 ("items in the population", str(len(r["items"]))),
                 ("exceptions, tested in full", str(len(taken)) if taken else "none"),
                 ("population left to sample", str(left)), ("method proposed", words),
                 ("items the method picks", str(picks)), ("items tested in all", str(picks + len(taken))),
                 ("status", r["status"])]
        return {**received_only({k: v for k, v in r.items() if k != "items"}, DRAFTS),
                "items_in_the_population": len(r["items"]),
                "added_by_the_company": worked(
                    long_date(st.settings.company_today.isoformat()), facts, measures,
                    decision_note="The system selects no sample: the auditor sets the method and the sample.")}

    @reg(app, "get", "/sampling/rules", "get_sampling_rules", "Get the sampling rules",
         "Read the sampling rules RX-SS-1 to RX-SS-6, each with its id, title and words: the method by population size, "
         "the set rules run over every item (over the threshold, same person, no approval, repeated), and that the "
         "auditor sets the sample. It selects nothing.")
    def get_sampling_rules():
        return listing(list(d().get("au_sampling_rules", {}).values()),
                       sentence="The sampling rules are RX-SS-1 to RX-SS-6.")

    rid_p = Path(..., description="The sampling request's id, for example RXSS-9601.")

    @reg(app, "get", "/sampling-requests/{sampling_request_id}/review", "get_sampling_request_review",
         "Get one sampling request with every set rule run over the whole population",
         "Read one sampling request whole, in one call, with every set rule run over every item of the population. "
         "First the request as opened: the audit area, what the population is, the threshold, the set rules to run and "
         "the count of items. Then, under added_by_the_company: the day of the review; the facts the reply opens with "
         "(area, population, items in the population, exceptions tested in full, population left to sample, method "
         "proposed by RX-SS-1, items the method picks, items tested in all, status); and measures, one for each set "
         "rule run, each with a standing in the words of the marks (exceptions found, none found), a sentence with "
         "every item that breaks it, and a source. The read selects no sample. An id the system does not hold answers "
         "404 with the id written out.")
    def get_sampling_request_review(sampling_request_id: str = rid_p):
        return whole(request_or_404(sampling_request_id))

    draft_operations(app, st, path="/sampling-requests/{sampling_request_id}/proposals", id_name="sampling_request_id",
                     id_example="RXSS-9601", record_or_404=request_or_404, field="proposal_drafts",
                     label="sample_selection_proposals", what="sample selection proposal",
                     list_op="list_sample_selection_proposals", save_op="save_sample_selection_proposal",
                     for_whom="auditor", marks=MARKS, proposals=PROPOSALS, item_words="a set rule run over the population",
                     model_name="SampleSelectionProposal",
                     unchanged="The population and the request are unchanged; no sample is selected.")
