"""Privacy, the technical file part: the technical file rules RX-TF-1 to RX-TF-5, the headings of Schedule 4 of the
simulated Meridia Artificial Intelligence Act, the documents of the technical files and the checks. One read gives the
whole check: one line for each heading, present, partial, out of date or missing, with the document it rests on.
Nothing here writes the technical file.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("missing", "out of date", "partial", "present")
PROPOSALS = ("for the system owner, a heading of Schedule 4 has no document: write it before the committee accepts the "
             "file",
             "for the system owner, a heading rests on a document for an older version: bring it up to the current "
             "version",
             "for the system owner, a heading is covered only in part: complete it",
             "for the AI governance committee, every heading has a current document: check the file and decide whether "
             "to accept it")
DRAFTS = {"check_drafts": "technical_file_checks"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def check_or_404(ident: str) -> dict:
        r = d().get("pv_techfile_checks", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("technical file check", ident.strip().upper(),
                            "The privacy and AI governance system holds no technical file check with that id. Nothing "
                            "else was looked up and nothing was saved.")
        return r

    def one(ai: dict, h: dict) -> dict:
        docs = sorted((x for x in d()["pv_tech_documents"].values()
                       if x["ai_system_id"] == ai["id"] and h["id"] in x["covers"]), key=lambda x: int(x["id"][5:]))
        current = [x for x in docs if x["version"] == ai["version"]]
        older = [x for x in docs if x["version"] != ai["version"]]
        words = lambda x: f"{x['id']} {x['title']}, for version {x['version']}, dated {long_date(x['dated'])}"
        if any(x["covers"][h["id"]] == "full" for x in current):
            x = next(x for x in current if x["covers"][h["id"]] == "full")
            return measure(h["id"], h["title"], "present", f"{h['title']}: covered by {words(x)} (RX-TF-1).", x["id"])
        if current:
            x = current[0]
            return measure(h["id"], h["title"], "partial", f"{h['title']}: covered only in part by {words(x)} (RX-TF-3).",
                           x["id"])
        if older:
            x = older[0]
            return measure(h["id"], h["title"], "out of date",
                           f"{h['title']}: covered by {words(x)}, an older version than {ai['version']} (RX-TF-2).",
                           x["id"])
        return measure(h["id"], h["title"], "missing", f"{h['title']}: no document of the file covers it (RX-TF-1).",
                       ai["id"])

    def whole(c: dict) -> dict:
        ai = d()["pv_ai_systems"][c["ai_system_id"]]
        measures = [one(ai, h) for h in sorted(d()["pv_techfile_headings"].values(), key=lambda h: int(h["id"][3:]))]
        docs = [x for x in d()["pv_tech_documents"].values() if x["ai_system_id"] == ai["id"]]
        present = [x["item"] for x in measures if x["standing"] == "present"]
        facts = [("AI system", f"{ai['id']} {ai['name']}"), ("current version", ai["version"]),
                 ("owner", named(d(), ai["owner_id"])), ("documents in the file", str(len(docs))),
                 ("headings present", f"{len(present)} of {len(measures)}"),
                 ("high-risk duties of the Act apply from (RX-TF-4)", "2 December 2027"), ("status", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system writes nothing in the file: the system owner writes it and the AI governance "
                          "committee accepts it.")}

    @reg(app, "get", "/technical-files/rules", "get_technical_file_rules", "Get the technical file rules",
         "Read the technical file rules RX-TF-1 to RX-TF-5, each with its id, title and words: each heading, the "
         "current version, partial cover, the date the duties apply, and that the check writes nothing. It writes "
         "nothing.")
    def get_technical_file_rules():
        return listing(list(d().get("pv_techfile_rules", {}).values()),
                       sentence="The technical file rules are RX-TF-1 to RX-TF-5.")

    @reg(app, "get", "/technical-files/headings", "list_technical_file_headings", "List the headings of Schedule 4",
         "List the headings a technical file needs under Schedule 4 of the simulated Meridia Artificial Intelligence "
         "Act: id and title. No filter. It reads only.")
    def list_technical_file_headings():
        items = list(d().get("pv_techfile_headings", {}).values())
        return listing(items, sentence="Schedule 4 has 8 headings, TF-1 to TF-8.")

    cid_p = Path(..., description="The technical file check's id, for example RXTF-9201.")

    @reg(app, "get", "/technical-file-checks/{technical_file_check_id}/review", "get_technical_file_check_review",
         "Get one technical file check with every heading measured",
         "Read one technical file check whole, in one call, with every heading of Schedule 4 measured against the "
         "documents of the AI system's technical file. First the check as asked: the AI system. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (AI system, current version, "
         "owner, documents in the file, headings present, the date the high-risk duties apply, status); and measures, "
         "one for each heading, each with a standing in the words of the marks (missing, out of date, partial, "
         "present), a sentence with the document it rests on, its version and date, and a source. The read writes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_technical_file_check_review(technical_file_check_id: str = cid_p):
        return whole(check_or_404(technical_file_check_id))

    draft_operations(app, st, path="/technical-file-checks/{technical_file_check_id}/drafts",
                     id_name="technical_file_check_id", id_example="RXTF-9201", record_or_404=check_or_404,
                     field="check_drafts", label="technical_file_checks", what="technical file check",
                     list_op="list_technical_file_checks", save_op="save_technical_file_check",
                     for_whom="system owner", marks=MARKS, proposals=PROPOSALS, item_words="a heading of Schedule 4",
                     model_name="TechnicalFileCheck",
                     unchanged="The technical file and its documents are unchanged; nothing is written in the file.")
