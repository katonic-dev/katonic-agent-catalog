"""The exposure register, the advisory part: the advisory rules SE-AD-1 to SE-AD-4 and the published advisories.

Two reads serve Security Advisory Exposure Check. The question gives one advisory as text, and three closed lists a
model picks from: the products of the asset inventory, the versions the text names, and whether the text says the
weakness is exploited. The review takes the model's answer, measures each pick against its list and the advisory's
words, and lists the assets that run the product below the fixed version, each with its owner. Nothing here raises a
fix or changes an asset.
"""

import re

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, measure, pick_fault, pick_for, picks_of, plain, plural, received_only, worked

MARKS = ("not a choice", "check the words", "exposed", "version to check", "not worked out", "exploited",
         "none stated", "not run", "not exposed", "not known", "stated")
PROPOSALS = (
    "for the vulnerability management lead, a pick is missing or not on its list: check the advisory by hand",
    "for the vulnerability management lead, check the words a pick rests on against the advisory, then act on the note",
    "for the vulnerability management lead, raise the fix for the matching assets with their owners",
    "for the vulnerability management lead, check the listed assets against the advisory by hand",
    "for the vulnerability management lead, record that no asset is exposed, or change the note")
DRAFTS = {"exposure_drafts": "advisory_exposure_notes"}
FAULTS = ("not a choice", "check the words")
EXPLOITED = ("exploited", "not known to be exploited")
NO_FIX = "no fixed version"
VERSION = re.compile(r"(?<![\w.])\d+(?:\.\d+)+(?![\w]|\.\d)")


def as_numbers(version: str) -> tuple:
    return tuple(int(x) for x in version.split("."))


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def advisory_or_404(ident: str) -> dict:
        aid = ident.strip().upper()
        r = d().get("ex_advisories", {}).get(aid)
        if r is None:
            raise not_found("advisory", aid, "The exposure register holds no advisory with that id. Nothing else was "
                                             "looked up and nothing was saved.")
        return r

    def products() -> list:
        return sorted({a["product"] for a in d().get("ex_assets", {}).values()})

    def versions_in(text: str) -> list:
        return list(dict.fromkeys(VERSION.findall(text)))

    def question_of(a: dict) -> dict:
        said = f'The advisory reads: "{a["text"]}"'
        return {"advisory": a["id"], "items": [
            {"item": "product",
             "ask": f"Which product of the asset inventory is the advisory about? {said} Pick the one product the "
                    "advisory says is affected. Where it is about none of them, answer none.",
             "choices": [{"choice": p, "means": f"The company runs {p}."} for p in products()]},
            {"item": "fixed",
             "ask": f"Which version does the advisory say fixes the weakness? {said} Pick the one version. Where the "
                    f"advisory names no version that fixes it, pick {NO_FIX}.",
             "choices": [{"choice": v, "means": f"A version the advisory's text names: {v}."}
                         for v in versions_in(a["text"])] +
                        [{"choice": NO_FIX, "means": "The advisory names no version that fixes the weakness."}]},
            {"item": "exploited",
             "ask": f"Does the advisory say attacks using the weakness have been seen? {said} Pick one.",
             "choices": [{"choice": EXPLOITED[0], "means": "The advisory says attacks using the weakness have been "
                                                          "seen."},
                         {"choice": EXPLOITED[1], "means": "The advisory says no attack is known, or does not say."}]}]}

    def whole(a: dict, answer: str) -> dict:
        picks, said = picks_of(answer), a["text"]
        rows = []
        # SE-AD-1, the product
        listed = {plain(p): p for p in products()}
        state, product, quote, raw = pick_for(picks, "product", listed, said)
        fault = pick_fault(state, "product", len(listed), quote, raw, "advisory")
        if fault:
            rows.append(measure("SE-AD-1", "Product affected", fault[0], fault[1], a["id"]))
        elif state == "none":
            rows.append(measure("SE-AD-1", "Product affected", "not run",
                                f"The advisory is about none of the {len(listed)} products of the asset inventory, by "
                                "the answer given.", a["id"]))
        else:
            rows.append(measure("SE-AD-1", "Product affected", "stated",
                                f'{product}. The advisory reads: "{quote}".', a["id"], picked=product, quote=quote))
        product_state = rows[-1]["standing"]
        # SE-AD-2, the fixed version
        named_versions = {plain(v): v for v in versions_in(said) + [NO_FIX]}
        state, fixed, quote, raw = pick_for(picks, "fixed", named_versions, said)
        if state in ("ok", "words") and fixed == NO_FIX:
            state = "none"
        fault = pick_fault(state, "fixed", len(named_versions), quote, raw, "advisory")
        if fault:
            rows.append(measure("SE-AD-2", "Fixed version", fault[0], fault[1], a["id"]))
        elif state == "none":
            rows.append(measure("SE-AD-2", "Fixed version", "none stated",
                                "The advisory names no version that fixes the weakness, by the answer given.",
                                a["id"]))
        else:
            rows.append(measure("SE-AD-2", "Fixed version", "stated",
                                f'Version {fixed}. The advisory reads: "{quote}".', a["id"], picked=fixed,
                                quote=quote))
        fixed_state = rows[-1]["standing"]
        # SE-AD-3, exploitation
        choices = {plain(c): c for c in EXPLOITED}
        state, told, quote, raw = pick_for(picks, "exploited", choices, said)
        if state == "none" or (state in ("ok", "words") and told == EXPLOITED[1]):
            state, told = "ok", EXPLOITED[1]
        fault = pick_fault(state, "exploited", len(choices), quote, raw, "advisory")
        if fault:
            rows.append(measure("SE-AD-3", "Exploitation", fault[0], fault[1], a["id"]))
        elif told == EXPLOITED[0]:
            rows.append(measure("SE-AD-3", "Exploitation", "exploited",
                                f'The advisory says attacks have been seen. It reads: "{quote}".', a["id"],
                                picked=told, quote=quote))
        else:
            rows.append(measure("SE-AD-3", "Exploitation", "not known",
                                "The advisory does not say attacks have been seen, by the answer given.", a["id"],
                                picked=told))
        # SE-AD-4, the matching assets
        def shown(x: dict) -> str:
            facing = "reachable from the internet" if x["internet_facing"] else "not reachable from the internet"
            return (f"{x['id']} {x['name']}, version {x['version']}, {x['criticality']}, {facing}, owner "
                    f"{named(d(), x['owner_id'])}")

        if product_state in FAULTS or fixed_state in FAULTS:
            rows.append(measure("SE-AD-4", "Matching assets", "not worked out",
                                "No asset is matched, because a pick above is not settled.", a["id"]))
        elif product_state == "not run":
            rows.append(measure("SE-AD-4", "Matching assets", "not run",
                                "No asset is matched: the company runs none of the products the advisory names, by "
                                "the answer given.", a["id"]))
        else:
            running = sorted((x for x in d()["ex_assets"].values() if x["product"] == product),
                             key=lambda x: int(x["id"].split("-")[1]))
            if fixed_state == "none stated":
                rows.append(measure("SE-AD-4", "Matching assets", "version to check",
                                    f"{plural(len(running), 'asset')} run{'s' if len(running) == 1 else ''} "
                                    f"{product}, and no fixed version is stated to compare with: "
                                    f"{'; '.join(shown(x) for x in running)}.",
                                    ", ".join(x["id"] for x in running), assets=[x["id"] for x in running]))
            else:
                below = [x for x in running if as_numbers(x["version"]) < as_numbers(fixed)]
                rest = [x for x in running if x not in below]
                tail = (f" At or above {fixed}: {', '.join(x['id'] + ' (' + x['version'] + ')' for x in rest)}."
                        if rest else "")
                if below:
                    rows.append(measure("SE-AD-4", "Matching assets", "exposed",
                                        f"{plural(len(below), 'asset')} of the {len(running)} that run {product} "
                                        f"{'is' if len(below) == 1 else 'are'} below version {fixed}: "
                                        f"{'; '.join(shown(x) for x in below)}.{tail}",
                                        ", ".join(x["id"] for x in below), assets=[x["id"] for x in below]))
                else:
                    rows.append(measure("SE-AD-4", "Matching assets", "not exposed",
                                        f"No asset that runs {product} is below version {fixed}.{tail}",
                                        ", ".join(x["id"] for x in running), assets=[]))
        facts = [("advisory", a["title"]), ("received", long_time(a["received_at"])), ("status", a["status"])]
        return {**received_only(a, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system raises no fix and changes no asset: the vulnerability management lead decides.")}

    @reg(app, "get", "/advisories/rules", "get_advisory_rules", "Get the advisory rules",
         "Read the advisory rules SE-AD-1 to SE-AD-4, each with its id, title and words, with the products of the "
         "asset inventory. It checks no advisory.")
    def get_advisory_rules():
        return listing(list(d().get("ex_advisory_rules", {}).values()), products=products(),
                       sentence="The advisory rules are SE-AD-1 to SE-AD-4. An asset is exposed when it runs the "
                                "product in a version below the fixed version.")

    aid_p = Path(..., description="The advisory's id, for example SEAD-9601.")

    @reg(app, "get", "/advisories/{advisory_id}/question", "get_advisory_question",
         "Get the question of one advisory",
         "Read one advisory, in one call, with the question of its exposure check. First the advisory as received: "
         "its title and its text. Then, under added_by_the_company: the day of the review and the question: three "
         "items (product, fixed, exploited), each with what is asked and a closed list of choices: the products of "
         "the asset inventory, the versions the advisory's text names with no fixed version, and exploited or not known to be "
         "exploited. "
         "The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_advisory_question(advisory_id: str = aid_p):
        a = advisory_or_404(advisory_id)
        return {**received_only(a, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(a)}}

    @reg(app, "get", "/advisories/{advisory_id}/review", "get_advisory_review",
         "Get one advisory with an answer measured",
         "Read one advisory whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "product", "choice": "a product of the inventory", "quote": "words of the '
         'advisory"}, {"item": "fixed", "choice": "2.9.0", "quote": "..."}, {"item": "exploited", "choice": '
         '"exploited", "quote": "..."}]}; "none" says the advisory states none. First the advisory as received. '
         "Then, under added_by_the_company: the day of the review; the facts the reply opens with (advisory, "
         "received, status); and measures, one for each rule SE-AD-1 to SE-AD-4 in order (product affected, fixed "
         "version, exploitation, matching assets), each with a standing in the words of the marks (not a choice, "
         "check the words, exposed, version to check, not worked out, exploited, none stated, not run, not exposed, "
         "not known, stated), a sentence, a source and the facts. The read changes nothing. An answer that is not "
         "one JSON object with a list of picks answers 422; an id the system does not hold answers 404 with the id "
         "written out.")
    def get_advisory_review(advisory_id: str = aid_p,
                            answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                 '[{"item": "fixed", "choice": "2.9.0", "quote": '
                                                                 '"fixed in version 2.9.0"}]}.')):
        return whole(advisory_or_404(advisory_id), answer)

    draft_operations(app, st, path="/advisories/{advisory_id}/exposure-notes", id_name="advisory_id",
                     id_example="SEAD-9601", record_or_404=advisory_or_404, field="exposure_drafts",
                     label="advisory_exposure_notes", what="advisory exposure note",
                     list_op="list_advisory_exposure_notes", save_op="save_advisory_exposure_note",
                     for_whom="vulnerability management lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="an advisory rule", model_name="AdvisoryExposureNote",
                     unchanged="The advisory and the assets are unchanged; no fix is raised.")
