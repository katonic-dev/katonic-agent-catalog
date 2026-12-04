"""Compliance, the mapping part: the mapping rules RX-OM-1 to RX-OM-4, the topics of the controls, the links between
obligations and controls, and the mapping reviews. One read gives the whole review: one line for each obligation of
the business line, with the controls linked to it, a link to a retired obligation, or, where a live obligation has no
control, the controls that share its topic, proposed; and, as a fact, the controls linked to no live obligation.
Nothing here makes, accepts or removes a link.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("retired link", "no control", "linked")
PROPOSALS = ("for the control owners, a control is linked to a retired obligation: decide whether to remove the link",
             "for the control owners, a live obligation has no control: accept or decline each proposed link",
             "for the compliance officer, every live obligation of the line has a control: check the controls linked "
             "to no obligation")
DRAFTS = {"mapping_drafts": "obligation_control_maps"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def review_or_404(ident: str) -> dict:
        r = d().get("cp_mapping_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("mapping review", ident.strip().upper(),
                            "The compliance system holds no mapping review with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def controls_of(obligation_id: str) -> list:
        return [d()["ct_controls"][lk["control_id"]] for lk in sorted(d()["cp_obligation_links"].values(),
                                                                         key=lambda lk: int(lk["id"].split("-")[1]))
                if lk["obligation_id"] == obligation_id]

    def control_words(c: dict) -> str:
        return f"{c['id']} {c['title']}, owned by {named(d(), c['owner_id'])}"

    def one(o: dict) -> dict:
        linked = controls_of(o["id"])
        head = f"{o['title']}, from {o['source_reference']}, on the topic {o['topic']}."
        if o["status"] == "retired":
            if linked:
                return measure(o["id"], o["title"], "retired link",
                               f"{head} The obligation is retired, and is still linked to "
                               f"{'; '.join(control_words(c) for c in linked)} (RX-OM-3).", o["id"])
            return measure(o["id"], o["title"], "linked", f"{head} The obligation is retired and linked to nothing.",
                           o["id"])
        if linked:
            return measure(o["id"], o["title"], "linked",
                           f"{head} Linked to {'; '.join(control_words(c) for c in linked)} (RX-OM-1).", o["id"])
        shared = [d()["ct_controls"][t["control_id"]] for t in sorted(d()["cp_control_topics"].values(),
                                                                       key=lambda t: int(t["id"].split("-")[1]))
                  if t["topic"] == o["topic"]]
        prop = (" Proposed by shared topic, not linked: " + "; ".join(control_words(c) for c in shared) +
                " (RX-OM-4)." if shared else f" No control of the library shares the topic {o['topic']}.")
        return measure(o["id"], o["title"], "no control", f"{head} No control is linked to it (RX-OM-1).{prop}", o["id"],
                       proposed=[c["id"] for c in shared])

    def whole(r: dict) -> dict:
        line = d()["cp_business_lines"].get(r["business_line_id"] or "")
        mine = [o for o in sorted(d()["cp_obligations"].values(), key=lambda o: int(o["id"].split("-")[1]))
                if o["business_line_id"] == r["business_line_id"]]
        measures = [one(o) for o in mine]
        live = {o["id"] for o in d()["cp_obligations"].values() if o["status"] == "live"}
        used = {lk["control_id"] for lk in d()["cp_obligation_links"].values() if lk["obligation_id"] in live}
        loose = [c for c in sorted(d()["ct_controls"].values(), key=lambda c: int(c["id"].split("-")[1]))
                 if c["id"] not in used]
        facts = [("business line", f"{line['id']} {line['name']}" if line else "the whole group"),
                 ("obligations", str(len(measures))),
                 ("live with no control", str(sum(1 for x in measures if x["standing"] == "no control") or "none")),
                 ("controls linked to no live obligation (RX-OM-2)",
                  f"{len(loose)} of {len(d()['ct_controls'])}: " + ", ".join(c["id"] for c in loose) if loose else "none"),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system makes, accepts and removes no link: the control owners decide.")}

    @reg(app, "get", "/mapping/rules", "get_mapping_rules", "Get the obligation mapping rules",
         "Read the obligation mapping rules RX-OM-1 to RX-OM-4, each with its id, title and words: linked obligations, "
         "unlinked controls, retired obligations and proposed links. It judges no link.")
    def get_mapping_rules():
        return listing(list(d().get("cp_mapping_rules", {}).values()),
                       sentence="The obligation mapping rules are RX-OM-1 to RX-OM-4.")

    @reg(app, "get", "/obligation-links", "list_obligation_links", "List the links between obligations and controls",
         "List the links between the obligations register and the control library: id, obligation_id and control_id. "
         "No filter. It reads only.")
    def list_obligation_links():
        items = list(d().get("cp_obligation_links", {}).values())
        return listing(items, sentence=f"The compliance system holds {plural(len(items), 'link')}.")

    rid_p = Path(..., description="The mapping review's id, for example RXMR-9401.")

    @reg(app, "get", "/mapping-reviews/{mapping_review_id}/review", "get_mapping_review",
         "Get one mapping review with every obligation measured",
         "Read one mapping review whole, in one call, with every obligation of the business line measured. First the "
         "review as opened: the business line (none for the obligations of the whole group). Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (business line, obligations, "
         "live with no control, the controls linked to no live obligation across the library, status); and measures, "
         "one for each obligation of the line, each with a standing in the words of the marks (retired link, no "
         "control, linked), a sentence with the controls linked to it or, for a live obligation with none, the controls "
         "that share its topic, proposed and not linked, and a source. The read changes no link. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_mapping_review(mapping_review_id: str = rid_p):
        return whole(review_or_404(mapping_review_id))

    draft_operations(app, st, path="/mapping-reviews/{mapping_review_id}/drafts", id_name="mapping_review_id",
                     id_example="RXMR-9401", record_or_404=review_or_404, field="mapping_drafts",
                     label="obligation_control_maps", what="obligation control map", list_op="list_obligation_control_maps",
                     save_op="save_obligation_control_map", for_whom="compliance officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="an obligation of the business line", model_name="ObligationControlMap",
                     unchanged="The obligations register, the control library and the links are unchanged; no link is "
                               "made or removed.")
