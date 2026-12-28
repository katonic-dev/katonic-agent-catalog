"""Third-party risk, the intake part: the questions and checks RX-TI-1 to RX-TI-8, the services the company's third
parties provide now, and the requests for a new third party. One read gives the whole pre-screen of a request: the
inherent risk questionnaire filled in from the request's own answers, question by question, and the checks of the
vendor master and the current services for the same vendor or the same service. Nothing here sets a tier, onboards a
third party or writes to anyone.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, usd
from ..seed_register import named
from ..seed_thirdparty_intake import SPEND_LINE
from .shared import draft_operations, measure, received_only, words, worked

MARKS = ("pre-filled", "not answered", "possible duplicate", "no match")
PROPOSALS = ("for the third-party risk analyst, check the possible duplicate before the questionnaire goes on",
             "for the third-party risk analyst, ask the requester the questions not answered",
             "for the third-party risk analyst, every question is pre-filled: check the answers and set the tier")
DRAFTS = {"prescreen_drafts": "intake_prescreens"}
ASKED = [("RX-TI-1", "personal_data", "whether the third party will hold or see personal data"),
         ("RX-TI-2", "system_access", "whether the third party will have access to a system of the company"),
         ("RX-TI-3", "critical_operation", "whether the company's operations would stop if the service stopped"),
         ("RX-TI-4", "annual_spend_usd", "what the company expects to spend in a year"),
         ("RX-TI-5", "delivered_from", "from where the service will be delivered"),
         ("RX-TI-6", "subcontractors", "whether the third party will use subcontractors")]
PLAIN = {"ltd", "limited", "the", "and", "of", "co"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("tp_intake_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("intake request", ident.strip().upper(),
                            "The third-party risk system holds no intake request with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def title_of(rule: str) -> str:
        return d()["tp_intake_rules"][rule]["title"]

    def question(r: dict, rule: str, field: str, what: str) -> dict:
        answer = r["answers"].get(field)
        requester = named(d(), r["requester_id"])
        if answer is None or str(answer).strip() == "":
            return measure(rule, title_of(rule), "not answered",
                           f"The request does not say {what}. The questionnaire leaves it open for {requester} to "
                           "answer.", r["id"])
        if field == "annual_spend_usd":
            amount = float(answer)
            line = f"USD {SPEND_LINE:,}"
            if amount == SPEND_LINE:
                where = f"exactly the {line} of the question, which counts as at or above it"
            elif amount > SPEND_LINE:
                where = f"above the {line} of the question"
            else:
                where = f"below the {line} of the question"
            return measure(rule, title_of(rule), "pre-filled", f"The request expects {usd(amount)} a year, {where}.",
                           r["id"], spend=amount)
        return measure(rule, title_of(rule), "pre-filled", f'The request says: "{answer}".', r["id"])

    def same_vendor(r: dict) -> dict:
        title = title_of("RX-TI-7")
        mine = {w for w in words(r["vendor_name"]) if w not in PLAIN}
        held = [p for p in d().get("tp_parties", {}).values() if p.get("intake_request_id") != r["id"]]  # not its own
        for p in held:
            if p.get("company_number") == r["company_number"]:
                return measure("RX-TI-7", title, "possible duplicate",
                               f"{p['id']} {p['name']} in the vendor master has the same company number, "
                               f"{r['company_number']}, as {r['vendor_name']}. It may be the same company under another "
                               "name.", p["id"], third_party=p["id"])
        for p in held:
            if {w for w in words(p["name"]) if w not in PLAIN} == mine:
                return measure("RX-TI-7", title, "possible duplicate",
                               f"{p['id']} {p['name']} in the vendor master has the same name as the vendor of the "
                               f"request, with another company number, {p['company_number']}.", p["id"],
                               third_party=p["id"])
        near = [p for p in held if mine & {w for w in words(p["name"]) if w not in PLAIN}]
        sentence = (f"No third party in the vendor master has the company number {r['company_number']} or the name "
                    f"{r['vendor_name']}.")
        if near:
            sentence += " " + " ".join(f"{p['id']} {p['name']} shares a word of the name and has another company "
                                       f"number, {p['company_number']}, so it is not the same name (RX-TI-7)."
                                       for p in near)
        return measure("RX-TI-7", title, "no match", sentence, near[0]["id"] if near else r["id"])

    def same_service(r: dict) -> dict:
        title = title_of("RX-TI-8")
        held = [s for s in d().get("tp_services", {}).values()
                if s["category"] == r["category"] and s.get("intake_request_id") != r["id"]]
        if not held:
            return measure("RX-TI-8", title, "no match",
                           f"No third party provides a service in the category of the request, {r['category']}.",
                           r["id"])
        found = []
        for s in held:
            p = d()["tp_parties"][s["third_party_id"]]
            found.append(f"{s['id']}, {s['service']}, by {p['id']} {p['name']}")
        return measure("RX-TI-8", title, "possible duplicate",
                       f"{'; '.join(found)}, {'is' if len(found) == 1 else 'are'} in the same category as the request, "
                       f"{r['category']}.", held[0]["id"], services=len(found))

    def whole(r: dict) -> dict:
        measures = [question(r, rule, field, what) for rule, field, what in ASKED]
        measures += [same_vendor(r), same_service(r)]
        facts = [("requester", named(d(), r["requester_id"])), ("department", named(d(), r["department_id"])),
                 ("vendor", f"{r['vendor_name']}, company number {r['company_number']}"), ("service", r["service"]),
                 ("category", r["category"]), ("raised on", long_date(r["raised_on"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system sets no tier and onboards no one: the third-party risk analyst decides.")}

    @reg(app, "get", "/intake/rules", "get_intake_questions", "Get the intake questions and checks",
         "Read the questions and checks of the inherent risk questionnaire, RX-TI-1 to RX-TI-8, each with its id, "
         "title and words, and the spend in a year the questionnaire asks about. It judges no request.")
    def get_intake_questions():
        return listing(list(d().get("tp_intake_rules", {}).values()), spend_line_usd=SPEND_LINE,
                       sentence=f"The questions are RX-TI-1 to RX-TI-6 and the checks RX-TI-7 and RX-TI-8. A spend of "
                                f"exactly USD {SPEND_LINE:,} a year is at or above the line.")

    @reg(app, "get", "/services", "list_current_services", "List the services the third parties provide now",
         "List the services the company's third parties provide now: id, the third party (third_party_id), the service "
         "and its category, and intake_request_id for one that came with an accepted request. No filter. It reads only.")
    def list_current_services():
        items = list(d().get("tp_services", {}).values())
        return listing(items, sentence=f"The third parties provide {len(items)} services now.")

    rid_p = Path(..., description="The intake request's id, for example RXN-2101.")

    @reg(app, "get", "/intake-requests/{intake_request_id}/review", "get_intake_request_review",
         "Get one intake request with the questionnaire pre-filled",
         "Read one request for a new third party whole, in one call, with the pre-screen worked out. First the request "
         "as raised: the requester, the department, the vendor with its company number, the service and its category, "
         "and the answers of the intake form. Then, under added_by_the_company: the day of the review; the facts the "
         "reply opens with (requester, department, vendor, service, category, raised on, status); and measures, one "
         "for each question and check RX-TI-1 to RX-TI-8 in order, each with a standing in the words of the marks "
         "(pre-filled, not answered, possible duplicate, no match), a sentence and a source. A question the request "
         "answers gives the request's own words; a spend of exactly USD 50,000 counts as at or above the line. The "
         "vendor check looks for the same company number or the same name in the vendor master, and a shared word is "
         "not the same name; the service check looks for a current service in the same category. The read sets no "
         "tier. An id the system does not hold answers 404 with the id written out.")
    def get_intake_request_review(intake_request_id: str = rid_p):
        return whole(request_or_404(intake_request_id))

    draft_operations(app, st, path="/intake-requests/{intake_request_id}/prescreens", id_name="intake_request_id",
                     id_example="RXN-2101", record_or_404=request_or_404, field="prescreen_drafts",
                     label="intake_prescreens", what="intake pre-screen", list_op="list_intake_prescreens",
                     save_op="save_intake_prescreen", for_whom="third-party risk analyst", marks=MARKS,
                     proposals=PROPOSALS, item_words="a question or check of the questionnaire",
                     model_name="IntakePrescreen",
                     unchanged="The request, the vendor master and the services are unchanged; no tier is set, no third "
                               "party is onboarded and no one is written to.")
