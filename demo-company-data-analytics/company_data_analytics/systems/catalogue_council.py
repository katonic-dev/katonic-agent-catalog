"""Data catalogue, the council part: the council pack rules DT-GC-1 to DT-GC-4, the agenda items the governance office
logs and the monthly council packs. One read gives each item of a pack with whether it needs a decision, carries one
over from an earlier pack, or is for noting. Nothing here decides an item or sends the pack.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import MONTH_NAMES, long_date, long_time
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("decision needed", "carried over", "for noting")
PROPOSALS = ("for the chief data officer, put each decision carried over to the council first, then each new one",
             "for the chief data officer, put each decision needed to the council",
             "for the chief data officer, send the pack to the council for noting")
DRAFTS = {"council_drafts": "council_packs"}


def month_words(month: str) -> str:
    y, m = month.split("-")
    return f"{MONTH_NAMES[int(m) - 1]} {y}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def pack_or_404(ident: str) -> dict:
        p = d().get("ca_council_packs", {}).get(ident.strip().upper())
        if p is None:
            raise not_found("council pack", ident.strip().upper(),
                            "The data catalogue holds no council pack with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return p

    def whole(p: dict) -> dict:
        items = d().get("ca_council_items", {})
        earlier = sorted((q for q in d().get("ca_council_packs", {}).values() if q["month"] < p["month"]),
                         key=lambda q: q["month"])
        rows = []
        for iid in p["item_ids"]:
            it = items[iid]
            about = f"{'An' if it['kind'][0] in 'aeiou' else 'A'} {it['kind']}" + (f" ({it['record_id']})" if it["record_id"] else "") + \
                    f", owned by {named(d(), it['owner_id'])}. {it['words']}"
            source = it["record_id"] or it["id"]
            if it["asks"] and not it["decided"]:
                before = [q for q in earlier if iid in q["item_ids"]]
                if before:
                    q = before[-1]
                    rows.append(measure(iid, it["title"], "carried over",
                                        f"{about} Decision asked: {it['asks']} It was in the pack of "
                                        f"{month_words(q['month'])} ({q['id']}), with no decision on file.", source))
                else:
                    rows.append(measure(iid, it["title"], "decision needed",
                                        f"{about} Decision asked: {it['asks']}", source))
            elif it["asks"]:
                rows.append(measure(iid, it["title"], "for noting",
                                    f"{about} Decision on file: {it['decided']}", source))
            else:
                rows.append(measure(iid, it["title"], "for noting", f"{about} No decision is asked.", source))
        rows.sort(key=lambda x: MARKS.index(x["standing"]) if x["standing"] != "carried over" else -1)
        asked = sum(1 for x in rows if x["standing"] != "for noting")
        facts = [("pack", p["id"]), ("month", month_words(p["month"])),
                 ("items", f"{len(rows)}, {plural(asked, 'decision')} needed"),
                 ("opened", long_time(p["opened_at"])), ("status", p["status"])]
        return {**received_only(p, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system decides no item and sends no pack: the chief data officer and the council "
                          "decide.")}

    @reg(app, "get", "/council-packs/rules", "get_council_pack_rules", "Get the rules of a council pack",
         "Read the rules of a data governance council pack, DT-GC-1 to DT-GC-4, each with its id, title and words: "
         "decision needed, carried over, for noting and decision. It judges no pack.")
    def get_council_pack_rules():
        return listing(list(d().get("ca_council_rules", {}).values()),
                       sentence="The rules of a council pack are DT-GC-1 to DT-GC-4.")

    @reg(app, "get", "/council-items", "list_council_items", "List the governance office's agenda items",
         "List the agenda items the governance office logs: id, kind, record_id, title, words, owner_id, asks (the "
         "decision asked, or None) and decided (the decision on file, or None). No filter. It reads only.")
    def list_council_items():
        items = list(d().get("ca_council_items", {}).values())
        return listing(items, sentence=f"The governance office holds {len(items)} agenda items.")

    pid_p = Path(..., description="The council pack's id, for example DTGC-201.")

    @reg(app, "get", "/council-packs/{council_pack_id}/review", "get_council_pack",
         "Get one council pack with each item measured",
         "Read one council pack whole, in one call. First the pack as drafted: its month, its items, when and its "
         "status. Then, under added_by_the_company: the day of the review; the facts the reply opens with (pack, month, "
         "items, opened, status); and measures, one for each item, carried over first, then decisions needed, then "
         "for noting, each with the item as the item, its title as the title, a standing in the words of the marks "
         "(decision needed, carried over, for noting), a sentence with the kind, the record, the owner, what happened "
         "and the decision asked or on file, and a source. The read changes nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_council_pack(council_pack_id: str = pid_p):
        return whole(pack_or_404(council_pack_id))

    draft_operations(app, st, path="/council-packs/{council_pack_id}/drafts", id_name="council_pack_id",
                     id_example="DTGC-201", record_or_404=pack_or_404, review_of=whole,
                     field="council_drafts", label="council_packs",
                     what="council pack", list_op="list_council_pack_drafts", save_op="save_council_pack",
                     for_whom="chief data officer", marks=MARKS, proposals=PROPOSALS, item_words="an agenda item",
                     model_name="CouncilPack",
                     unchanged="Every agenda item and every record it reports on is unchanged; nothing is decided or "
                               "sent.")
