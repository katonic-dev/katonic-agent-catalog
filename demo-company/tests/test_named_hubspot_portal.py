"""The account of the HubSpot door on the real seed, at the company date 2026-11-30.

EVERY record of the starting data is compared with the company's own record. The mapping is written down here a second
time, straight from the company's record sets: nothing is worked out with portal.py or ids.py, and what this file does
not name must read as no value. The tests share one app and only read; what needs other data works on a copy.
"""

import copy
import json
from collections import Counter
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from types import SimpleNamespace

import pytest

from company_demo.named import DoorError
from company_demo.named.hubspot import portal as code
from company_demo.named.hubspot.shared import Refused
from company_demo.named.salesforce.objects import Org
from conftest import create_app, make_env

TODAY = "2026-11-30"
NEVER = "1970-01-01T00:00:00.000Z"
PORTAL, APP = 990300417, 990300852
DIGITS = {"ACC": "20", "CON": "21", "LD": "22", "OPP": "23", "CASE": "25", "PRD": "26", "QUO": "28", "MTN": "30",
          "ACT": "31", "CAL": "32", "BKO": "33", "TER": "40", "PRT": "41", "DR": "42", "SUB": "43", "ORF": "44",
          "DAP": "45", "CRF": "46", "RRQ": "47", "RQD": "48", "OPP line": "24", "QUO line": "29", "PBL line": "49"}
STAGES = {"qualify": "900101", "propose": "900102", "negotiate": "900103", "on hold": "900104", "closed won": "900105",
          "closed lost": "900106"}
CASE_STAGES = {"open": "900201", "closed": "900202"}
COUNTS = {"companies": 77, "contacts": 158, "deals": 56, "tickets": 9, "products": 9, "line_items": 95, "quotes": 29,
          "notes": 7, "calls": 16, "emails": 1, "meetings": 17, "tasks": 0, "orders": 13, "postal_mail": 0,
          "communications": 0, "territory": 5, "partner": 4, "dealregistration": 6, "maintenancesubscription": 5,
          "orderform": 5, "dealapproval": 4, "customerreference": 5, "referencerequest": 5, "requestdocument": 4,
          "pricebookentry": 10}


@pytest.fixture(scope="module")
def store():
    return create_app(make_env()).state.ctx.store


@pytest.fixture(scope="module")
def data(store):
    return store.data


def portal_of(data, user="EMP-3351"):
    return code.Portal(Org(SimpleNamespace(data=data), date.fromisoformat(TODAY), user))


@pytest.fixture(scope="module")
def portal(data):
    return portal_of(data)


# ------------------------------------------------------------------ the company's values as the product's text
def rid(key):
    """The record id of a company key."""
    if not key:
        return None
    letters, *numbers = key.split("-")
    if len(numbers) == 2:
        return f"{DIGITS[letters + ' line']}{numbers[0]}{int(numbers[1]):03d}"
    return DIGITS[letters] + numbers[0]


def own(key):
    """The owner id of an employee."""
    return "11" + key.removeprefix("EMP-") if key else None


def num(value):
    if value is None:
        return None
    text = str(value)
    assert "e" not in text
    return text.removesuffix(".0")


def at(value):
    """A day or a time of the company, which holds a time to the minute."""
    if not value:
        return None
    assert len(value) in (10, 16), value
    return (f"{value}T00:00" if len(value) == 10 else value) + ":00.000Z"


def yes(value):
    return "true" if value else "false"


def js(value):
    return None if value is None else json.dumps(value, ensure_ascii=False)


def given(value):
    """A text of the company, where "not given" and nothing both mean no value."""
    return None if value in (None, "", "not given") else value


def names(person):
    first, _, last = person["name"].partition(" ")
    return {"firstname": first or None, "lastname": last or None}


def cents(quantity, price):
    return (Decimal(str(quantity)) * Decimal(str(price))).quantize(Decimal("0.01"), ROUND_HALF_UP)


def list_price(data, product, on):
    return next((p["list_price"] for p in data["sl_price_book"].values() if p["product_id"] == product
                 and p["valid_from"] <= on <= (p["valid_to"] or "9999")), None)


def dec(value):
    text = f"{value:f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


# ------------------------------------------------------------------ every type, from the company's own records
def companies(d):
    for key, r in d["sl_accounts"].items():
        changed = [r["created_on"], *(h["changed_on"] for h in r.get("owner_history") or [])]
        yield key, {
            "name": r["name"], "domain": r["web_domain"], "city": r["town"], "country": r["country"],
            "hubspot_owner_id": own(r["owner_id"]), "lifecyclestage": "customer" if r["customer_id"] else "opportunity",
            "registration_number": r["registration_number"], "account_type": "customer" if r["customer_id"] else "prospect",
            "customer_key": r["customer_id"], "record_state": r["state"], "territory_id": rid(r.get("territory_id")),
            "partner_id": rid(r.get("partner_id")), "createdate": at(r["created_on"]),
            "hs_lastmodifieddate": at(max(changed))}


def contacts(d):
    for key, r in d["sl_contacts"].items():
        account = d["sl_accounts"][r["account_id"]]
        yield key, {**names(r), "jobtitle": r["role"], "company": account["name"], "contact_kind": "account contact",
                    "lifecyclestage": "customer" if account["customer_id"] else "opportunity",
                    "signatory": yes(r["signatory"])}
    for key, r in d["sl_leads"].items():
        consent = r["consent"] or {}
        yield key, {
            **names(r["contact"]), "email": r["contact"]["email"], "jobtitle": given(r["contact"]["role"]),
            "company": r["company"], "website": given(r["web_domain"]), "city": given(r["town"]),
            "country": given(r["country"]), "hubspot_owner_id": own(r["owner_id"]),
            "lifecyclestage": "lead" if r["state"] == "new" else "salesqualifiedlead", "contact_kind": "enquiry",
            "enquiry_state": r["state"], "enquiry_text": given(r["enquiry"]), "enquiry_kind": given(r["kind"]),
            "enquiry_channel": given(r["channel"]), "enquiry_industry": given(r["industry"]),
            "enquiry_employees": num(r["employees"] or None), "enquiry_source_reference": given(r["source_reference"]),
            "budget_stated": r["budget_stated"], "timing_date": r["timing_date"],
            "consent_given": yes(consent.get("given")), "consent_date": consent.get("on"),
            "consent_where": consent.get("where"), "qualified_by": own(r["qualified_by"]),
            "qualified_at": at(r["qualified_at"]), "register_extract": js(r["register_extract"]),
            "createdate": at(r["received_at"]),
            "lastmodifieddate": max(at(r["received_at"]), at(r["qualified_at"]) or "")}


def deals(d):
    for key, r in d["sl_opportunities"].items():
        step, why, split = r["next_step"] or {}, r.get("close_reason") or {}, r.get("split") or {}
        entered = [h["on"] for h in r["stage_history"]]
        dated = [*entered, *(h["changed_on"] for h in r["close_date_history"]), r.get("reopened_on"),
                 why.get("recorded_on")]
        last = r["stage_history"][-1]
        yield key, {
            "dealname": r["name"], "amount": num(r["amount"]) if r["amount"] or r["lines"] else None,
            "closedate": at(r["close_date"]), "pipeline": "900100", "dealstage": STAGES[r["stage"]],
            "hubspot_owner_id": own(r["owner_id"]), "deal_state": r["state"], "forecast_category": r["forecast_category"],
            "lead_source": r["lead_source"], "next_step": step.get("text"), "next_step_date": step.get("on"),
            "term_years": num(r.get("term_years")), "delivery_days": num(r.get("delivery_days")),
            "close_reason": why.get("reason"), "competitor": why.get("competitor"),
            "close_reason_recorded_on": why.get("recorded_on"), "close_reason_recorded_by": own(why.get("recorded_by")),
            "reopened_on": r.get("reopened_on"), "split_with": own(split.get("with")),
            "split_percent": num(split.get("share_percent")),
            "last_stage_change": at(last["on"]) if last["stage"] == r["stage"] else None,
            "createdate": at(min(entered)), "hs_lastmodifieddate": at(max(x for x in dated if x))}


def tickets(d):
    for key, r in d["sl_support_cases"].items():
        yield key, {
            "subject": r["about"], "hs_pipeline": "900200", "hs_pipeline_stage": CASE_STAGES[r["state"]],
            "hs_ticket_id": rid(key), "closed_on": at(r.get("closed_on")), "closed_by": own(r.get("closed_by")),
            "createdate": at(r["opened_on"]), "hs_lastmodifieddate": at(max(r["opened_on"], r.get("closed_on") or ""))}


def products(d):
    for key, r in d["sl_products"].items():
        gone = r["discontinued_from"]
        yield key, {"name": r["item"], "hs_sku": key, "price": num(list_price(d, key, TODAY)),
                    "hs_cost_of_goods_sold": num(r["cost"]), "product_family": r["kind"],
                    "active": yes(not gone or gone > TODAY), "discontinued_from": gone}


def line_items(d):
    for record_set in ("sl_opportunities", "sl_quotes"):
        for key, r in d[record_set].items():
            for number, x in enumerate(r["lines"], 1):
                values = {"name": d["sl_products"][x["product_id"]]["item"], "hs_product_id": rid(x["product_id"]),
                          "hs_sku": x["product_id"], "quantity": num(x["quantity"]), "price": num(x["unit_price"]),
                          "amount": dec(cents(x["quantity"], x["unit_price"])), "hs_line_item_currency_code": "USD",
                          "line_number": str(number)}
                if record_set == "sl_quotes":
                    values.update(list_price=num(x.get("list_price_written")), line_note=x.get("note"))
                yield f"{key}-{number}", values


def quotes(d):
    for key, r in d["sl_quotes"].items():
        total = sum(cents(x["quantity"], x["unit_price"]) for x in r["lines"])
        full = sum(cents(x["quantity"], list_price(d, x["product_id"], r["dated"]) or 0) for x in r["lines"])
        percent = ((full - total) * 100 / full).quantize(Decimal("0.1"), ROUND_HALF_UP) if full else Decimal(0)
        sent = (r["document"] or {}).get("sent_on") or ""
        yield key, {
            "hs_title": key, "hs_quote_number": key, "hs_expiration_date": r["valid_until"], "hs_quote_amount": dec(total),
            "quote_state": r["state"], "quote_date": r["dated"], "subtotal": dec(full),
            "discount_percent": dec(percent) if percent else "0", "prepared_by": own(r["prepared_by"]),
            "approver": own(r["approver_id"]), "payment_terms": r["payment_terms"], "rebate": r.get("rebate"),
            "special_terms": js(r["special_terms"]), "document_sent": js(r["document"]),
            "hs_createdate": at(r["dated"]), "hs_lastmodifieddate": at(max(r["dated"], sent))}


def notes(d):
    for key, r in d["sl_meeting_notes"].items():
        day = at(r["written_on"])
        yield key, {"hs_timestamp": day, "hs_note_body": r["text"], "hubspot_owner_id": own(r["written_by"]),
                    "hs_createdate": day, "hs_lastmodifieddate": day}


def _activities(d, kinds):
    for key, r in d["sl_activities"].items():
        if r["kind"].removesuffix(", planned") in kinds:
            noted = at(r["recorded_at"])
            yield key, {"hs_timestamp": at(r["dated"]), "hubspot_owner_id": own(r["recorded_by"]),
                        "activity_kind": r["kind"], "hs_createdate": noted, "hs_lastmodifieddate": noted}


def calls(d):
    return _activities(d, ("call",))


def emails(d):
    return _activities(d, ("email",))


def meetings(d):
    for key, values in _activities(d, ("meeting", "site visit")):
        yield key, {**values, "hs_activity_type": values["activity_kind"].removesuffix(", planned")}
    for key, r in d["sl_calendar_meetings"].items():
        yield key, {"hs_timestamp": at(r["dated"]), "hs_meeting_title": r["about"], "meeting_with": r["with"]}


def orders(d):
    for key, r in d["sl_booked_orders"].items():
        day = at(r["booked_on"])
        yield key, {"order_number": key, "order_amount": num(r["amount"]), "order_description": r["about"],
                    "order_start_date": r["booked_on"], "booked_by": own(r["booked_by"]), "company_id": rid(r["account_id"]),
                    "createdate": day, "hs_lastmodifieddate": day}


def _custom(d, record_set, make, created=None):
    for key, r in d[record_set].items():
        when = at(r[created]) if created else None
        dated = {"createddate": when, "hs_createdate": when, "hs_lastmodifieddate": when} if created else {}
        yield key, {"external_id": key, **make(key, r), **dated}


def territory(d):
    return _custom(d, "sl_territories", lambda key, r: {
        "name": r["name"], "region": r["region"], "manager": own(r["manager_id"])})


def partner(d):
    return _custom(d, "sl_partners", lambda key, r: {
        "name": r["name"], "tier": r["tier"], "agreement_from": r["agreement"]["from"],
        "agreement_to": r["agreement"]["to"]})


def dealregistration(d):
    return _custom(d, "sl_deal_registrations", lambda key, r: {
        "name": key, "partner": rid(r["partner_id"]), "account": rid(r["account_id"]), "description": r["what"],
        "products": js(r["products"]), "value_on_form": num(r["value_by_record"]["registration form"]),
        "value_on_portal": num(r["value_by_record"]["partner portal"]), "status": r["state"],
        "entered_by": r["entered_by"], "approved_on": r["approved_on"], "approved_by": own(r["approved_by"])},
        "submitted_at")


def maintenancesubscription(d):
    return _custom(d, "sl_subscriptions", lambda key, r: {
        "name": key, "account": rid(r["account_id"]), "product": rid(r["product_id"]), "customer_key": r["customer_id"],
        "sites": num(r["sites"]), "yearly_price": num(r["yearly_price"]), "term_start": r["term_start"],
        "term_end": r["term_end"], "notice_days": num(r["notice_days"]), "renewal": r["renewal"],
        "month_to_month": yes(r["running_month_to_month"]), "status": r["state"],
        "visits_included": num(r["usage"]["visits_included"]), "visits_used": num(r["usage"]["visits_used"]),
        "usage": js(r["usage"]), "signed_contract": js(r["signed_contract"]), "price_index": js(r["price_index"])})


def orderform(d):
    return _custom(d, "sl_order_forms", lambda key, r: {
        "name": key, "quote": rid(r["quote_id"]), "account": rid(r["account_id"]),
        "customer_name_written": r["customer_name_written"], "signed_by": rid(r["signed_by_contact_id"]),
        "signed_on": r["signed_on"], "payment_terms": r["payment_terms"], "lines": js(r["lines"]),
        "totals": js(r["total_by_record"]), "countersigned_by": own(r["countersigned_by"]),
        "handwritten_clauses": js(r["handwritten_clauses"]), "status": r["state"]}, "received_at")


def dealapproval(d):
    return _custom(d, "sl_deal_approvals", lambda key, r: {
        "name": key, "quote": rid(r["quote_id"]), "opportunity": rid(r["opportunity_id"]),
        "approved_by": own(r["approved_by"]), "approved_on": r["approved_on"],
        "discount_percent": num(r["discount_percent"]), "from_draft_version": num(r["from_draft_version"]),
        "recorded_at": at(r.get("recorded_at"))})


def customerreference(d):
    return _custom(d, "sl_references", lambda key, r: {
        "name": key, "account": rid(r["account_id"]), "contact_name": r["contact"],
        "consent_given_on": r["consent"]["given_on"], "consent_ends_on": r["consent"]["ends_on"],
        "consent_kinds": js(r["consent"]["kinds"]), "consent_recorded_by": own(r["consent"]["recorded_by"]),
        "consent_note": r["consent"]["note"], "uses": js(r["uses"])})


def referencerequest(d):
    return _custom(d, "sl_reference_requests", lambda key, r: {
        "name": key, "customer_reference": rid(r["reference_id"]), "kind": r["kind"], "requested_by": own(r["requested_by"]),
        "requested_on": r["requested_on"], "for_prospect": r["for_prospect"], "status": r["state"]})


def requestdocument(d):
    return _custom(d, "sl_request_documents", lambda key, r: {
        "name": r["title"], "opportunity": rid(r["opportunity_id"]), "received_on": r["received_on"],
        "paragraphs": js(r["paragraphs"])})


def pricebookentry(d):
    return _custom(d, "sl_price_book", lambda key, r: {
        "name": d["sl_products"][r["product_id"]]["item"], "product2id": rid(r["product_id"]),
        "unitprice": num(r["list_price"]), "isactive": yes(r["valid_from"] <= TODAY <= (r["valid_to"] or "9999")),
        "valid_from": r["valid_from"], "valid_to": r["valid_to"]})


def nothing(d):
    return ()


MAPPING = {**{f.__name__: f for f in (
    companies, contacts, deals, tickets, products, line_items, quotes, notes, calls, emails, meetings, orders, territory,
    partner, dealregistration, maintenancesubscription, orderform, dealapproval, customerreference, referencerequest,
    requestdocument, pricebookentry)}, "tasks": nothing, "postal_mail": nothing, "communications": nothing}


# ------------------------------------------------------------------ every record
def test_the_types_served_and_how_many_records_each_has(portal):
    assert [t.name for t in portal.object_types()] == list(COUNTS) and set(MAPPING) == set(COUNTS)
    assert {t.name: len(portal.records(t)) for t in portal.object_types()} == COUNTS


@pytest.mark.parametrize("name", list(COUNTS))
def test_every_record_is_the_company_s_own_record(portal, data, name):
    kind = portal.object_type(name)
    records = portal.records(kind)
    expected = {rid(key): (key, values) for key, values in MAPPING[name](data)}
    assert len(expected) == COUNTS[name] and [r.id for r in records] == sorted(expected, key=int)
    created = {"contacts": "createdate", "companies": "createdate", "deals": "createdate", "tickets": "createdate",
               "products": "createdate", "line_items": "createdate", "orders": "createdate"}.get(name, "hs_createdate")
    changed = "lastmodifieddate" if name == "contacts" else "hs_lastmodifieddate"
    assert (kind.created_name, kind.modified_name) == (created, changed)
    used = set()
    for record in records:
        key, values = expected[record.id]
        wanted = {**dict.fromkeys(kind.props), **values, "hs_object_id": record.id}
        assert set(values) <= set(kind.props), set(values) - set(kind.props)
        assert record.key == key and record.object_type is kind
        assert record.values == wanted, key
        assert list(record.values) == list(kind.props)
        assert record.created_at == (values.get(created) or NEVER)
        assert record.updated_at == (values.get(changed) or NEVER)
        assert all(v is None or type(v) is str for v in record.values.values())
        assert portal.record(kind, record.id) is portal.record(kind, int(record.id)) is record
        used |= set(values)
    if records:  # a property the declaration says can hold a value is one this file gives a source, and no other
        assert {n for n, p in kind.props.items() if p.held} == used | {"hs_object_id", created, changed}
    else:
        assert {n for n, p in kind.props.items() if p.held} == {"hs_object_id", created, changed}


def test_a_value_is_one_its_property_can_take(portal, data):
    owners = {own(key) for key in data["rg_employees"]}
    for t in portal.object_types():
        for name, prop in t.props.items():
            values = {r.values[name] for r in portal.records(t)} - {None}
            if prop.owner:
                assert values <= owners, (t.name, name)
            elif prop.kind in ("enumeration", "bool"):
                assert values <= set(prop.options), (t.name, name)


def test_no_property_of_a_person_at_an_account_is_an_address_or_a_number(portal):
    for record in portal.records(portal.object_type("contacts")):
        if record.key.startswith("CON-"):
            assert not any(record.values[n] for n in ("email", "phone", "mobilephone", "hubspot_owner_id"))


# ------------------------------------------------------------------ the properties, written down a second time
LIFECYCLE = ["subscriber", "lead", "marketingqualifiedlead", "salesqualifiedlead", "opportunity", "customer", "evangelist"]
MODELS = ["volume", "graduated", "stairstep"]
KINDS_OF_MEETING = ["meeting", "meeting, planned", "site visit", "site visit, planned"]
# for each type: name:kind, a * for one never written here. First the product's names, then the account's own.
# s text, l long text, n number, d day, t time, b yes or no, o owner, e a choice (its options are in OPTIONS)
PROPERTIES = {
    "companies": ("""name:s domain:s city:s country:s hubspot_owner_id:o lifecyclestage:e* phone:s* state:s* website:s*
        hs_additional_domains:s* industry:e* annualrevenue:n* hs_pinned_engagement_id:s* hs_object_id:n* createdate:t*
        hs_lastmodifieddate:t*""", """registration_number:s account_type:e* customer_key:s* record_state:s* territory_id:s
        partner_id:s"""),
    "contacts": ("""firstname:s lastname:s email:s jobtitle:s company:s website:s city:s country:s hubspot_owner_id:o
        lifecyclestage:e phone:s* mobilephone:s* fax:s* address:s* state:s* zip:s* hs_lead_status:e* hs_additional_emails:s*
        hs_timezone:e* hs_buying_role:e* hs_marketable_until_renewal:s* hs_pinned_engagement_id:s* hs_object_id:n* createdate:t*
        lastmodifieddate:t*""", """contact_kind:e* signatory:b enquiry_state:e enquiry_text:l enquiry_kind:e
        enquiry_channel:e enquiry_industry:s enquiry_employees:n enquiry_source_reference:s budget_stated:s timing_date:d
        consent_given:b consent_date:d consent_where:s qualified_by:o qualified_at:t* register_extract:l*"""),
    "deals": ("""dealname:s amount:n closedate:t pipeline:e dealstage:e hubspot_owner_id:o dealtype:e* description:l*
        hs_all_collaborator_owner_ids:s* hs_pinned_engagement_id:s* hs_object_id:n* createdate:t* hs_lastmodifieddate:t*""",
              """deal_state:s* forecast_category:e lead_source:e next_step:s next_step_date:d term_years:n delivery_days:n
        close_reason:e competitor:s close_reason_recorded_on:d* close_reason_recorded_by:o* reopened_on:d* split_with:o*
        split_percent:n* last_stage_change:t*"""),
    "tickets": ("""subject:s hs_pipeline:e hs_pipeline_stage:e hs_ticket_id:n* content:l* hs_ticket_priority:e*
        hs_ticket_category:e* hs_pinned_engagement_id:s* hs_helpdesk_sort_timestamp:t* hs_last_message_from_visitor:s*
        hs_object_source:s* hs_object_source_label:s* hs_object_id:n* createdate:t* hs_lastmodifieddate:t*""",
                "closed_on:t* closed_by:o*"),
    "products": ("""name:s* hs_sku:s* price:n* hs_cost_of_goods_sold:n* description:l* hs_folder:s*
        hs_recurring_billing_period:s* hs_pricing_model:e* hs_tier_ranges:s* hs_tier_prices:s* hs_object_id:n* createdate:t*
        hs_lastmodifieddate:t*""", "product_family:e* active:b* discontinued_from:d*"),
    "line_items": ("""name:s* hs_product_id:s hs_sku:s* quantity:n price:n amount:n* hs_line_item_currency_code:s*
        description:l* hs_tax_rate_group_id:s* hs_recurring_billing_period:s* hs_recurring_billing_start_date:d*
        hs_recurring_billing_end_date:d* hs_pricing_model:e* hs_tier_ranges:s* hs_tier_prices:s* recurringbillingfrequency:e*
        hs_recurring_billing_terms:s* hs_recurring_billing_number_of_payments:n* hs_object_id:n* createdate:t*
        hs_lastmodifieddate:t*""", "list_price:n* line_note:s* line_number:n*"),
    "quotes": ("""hs_title:s* hs_expiration_date:d* hs_quote_number:s* hs_quote_amount:n* hs_status:e* hs_public_url_key:s*
        hs_proposal_slug:s* hs_slug:s* hs_domain:s* hs_quote_link:s* hs_pdf_download_link:s* hs_template_type:e*
        hs_payment_type:e* hs_allowed_payment_methods:e* hs_payment_status:e* hs_esign_enabled:b* hs_payment_enabled:b*
        hs_collect_billing_address:b* hs_collect_shipping_address:b* hs_locked:b* hs_expired:b* hs_terms:l* hs_comments:l*
        hs_sender_firstname:s* hs_sender_lastname:s* hs_sender_email:s* hs_sender_phone:s* hs_sender_jobtitle:s*
        hs_sender_company_name:s* hs_sender_company_domain:s* hs_purchase_order_number:s* hs_deal_name:s* hs_currency:s*
        hs_language:s* hs_locale:s* hs_timezone:s* hs_quote_total_preference:s* hs_quote_status:s* hs_quote_esign_status:s*
        hs_quote_progression_status:s* hs_created_by_user_id:s* hs_updated_by_user_id:s* hs_merged_object_ids:s*
        hs_object_source_label:s* hs_object_source_detail_1:s* hs_object_source_detail_2:s* hs_object_source_detail_3:s*
        hubspot_team_id:s* hs_fees_total:n* hs_quote_amount_in_home_currency:n* hs_tcv:n* hs_total_discount:n*
        hs_total_discount_percent:n* hs_quote_activity_count:n* hs_quote_view_count:n* hs_esign_num_signers_completed:n*
        hs_esign_num_signers_required:n* num_contacted_notes:n* num_notes:n* hs_accepted_date:t* hs_esign_date:t*
        hs_payment_date:t* hs_last_buyer_interaction_date:t* hs_last_published_date:t* hs_last_sent_date:t*
        notes_last_contacted:t* notes_last_updated:t* hs_quote_owner_id:o* hubspot_owner_id:o* hs_object_id:n*
        hs_createdate:t* hs_lastmodifieddate:t*""", """quote_state:e* quote_date:d* subtotal:n* discount_percent:n*
        prepared_by:o* approver:o* payment_terms:s* rebate:l* special_terms:l* document_sent:l*"""),
    "notes": ("""hs_timestamp:t hs_note_body:l hubspot_owner_id:o hs_attachment_ids:s* hs_body_preview_html:s* hs_object_id:n*
        hs_createdate:t* hs_lastmodifieddate:t*""", ""),
    "calls": ("""hs_timestamp:t hubspot_owner_id:o hs_call_title:s* hs_call_body:l* hs_call_direction:e* hs_call_duration:n*
        hs_call_from_number:s* hs_call_to_number:s* hs_call_recording_url:s* hs_call_status:e* hs_call_source:e*
        hs_call_callee_object_id:s* hs_call_callee_object_type:s* hs_call_has_voicemail:b* hs_activity_type:e*
        hs_call_disposition:e* hs_attachment_ids:s* hs_body_preview:s* hs_body_preview_html:s* hs_object_id:n* hs_createdate:t*
        hs_lastmodifieddate:t*""", "activity_kind:s*"),
    "emails": ("""hs_timestamp:t hubspot_owner_id:o hs_email_direction:e* hs_email_subject:s* hs_email_text:l* hs_email_html:l*
        hs_email_status:e* hs_email_headers:l* hs_attachment_ids:s* hs_email_from_email:s* hs_email_from_firstname:s*
        hs_email_from_lastname:s* hs_email_to_email:s* hs_email_to_firstname:s* hs_email_to_lastname:s* hs_body_preview:s*
        hs_body_preview_html:s* hs_object_id:n* hs_createdate:t* hs_lastmodifieddate:t*""", "activity_kind:s*"),
    "meetings": ("""hs_timestamp:t hs_meeting_title:s* hs_activity_type:e hubspot_owner_id:o hs_meeting_body:l*
        hs_internal_meeting_notes:l* hs_meeting_external_url:s* hs_meeting_location:s* hs_meeting_start_time:t*
        hs_meeting_end_time:t* hs_meeting_outcome:e* hs_attachment_ids:s* hs_body_preview_html:s* hs_object_id:n*
        hs_createdate:t* hs_lastmodifieddate:t*""", "activity_kind:e* meeting_with:s*"),
    "tasks": ("""hs_timestamp:t* hs_task_subject:s* hs_task_body:l* hs_task_status:e* hs_task_priority:e* hs_task_type:e*
        hs_task_reminders:t* hubspot_owner_id:o* hs_body_preview_html:s* hs_object_id:n* hs_createdate:t*
        hs_lastmodifieddate:t*""", ""),
    "orders": ("hs_object_id:n* createdate:t* hs_lastmodifieddate:t*", """order_number:s* order_amount:n*
        order_description:l* order_start_date:d* booked_by:o* company_id:s*"""),
    "postal_mail": ("hs_object_id:n* hs_createdate:t* hs_lastmodifieddate:t*", ""),
    "communications": ("hs_object_id:n* hs_createdate:t* hs_lastmodifieddate:t*", ""),
    "territory": (None, "name:s region:s manager:o"),
    "partner": (None, "name:s tier:e agreement_from:d agreement_to:d"),
    "dealregistration": (None, """name:s partner:s account:s description:s products:l value_on_form:n value_on_portal:n
        status:e createddate:t entered_by:s approved_on:d approved_by:o"""),
    "maintenancesubscription": (None, """name:s account:s product:s customer_key:s sites:n yearly_price:n term_start:d
        term_end:d notice_days:n renewal:s month_to_month:b status:s visits_included:n visits_used:n usage:l
        signed_contract:l price_index:l"""),
    "orderform": (None, """name:s quote:s account:s customer_name_written:s signed_by:s signed_on:d payment_terms:s lines:l
        totals:l countersigned_by:o handwritten_clauses:l createddate:t status:s"""),
    "dealapproval": (None, """name:s quote:s opportunity:s approved_by:o approved_on:d discount_percent:n
        from_draft_version:n recorded_at:t"""),
    "customerreference": (None, """name:s account:s contact_name:s consent_given_on:d consent_ends_on:d consent_kinds:l
        consent_recorded_by:o consent_note:s uses:l"""),
    "referencerequest": (None, """name:s customer_reference:s kind:e requested_by:o requested_on:d for_prospect:s
        status:s"""),
    "requestdocument": (None, "name:s opportunity:s received_on:d paragraphs:l"),
    "pricebookentry": (None, "name:s product2id:s unitprice:n isactive:b valid_from:d valid_to:d"),
}
SPOKEN = {"s": ("string", "text"), "l": ("string", "textarea"), "n": ("number", "number"), "d": ("date", "date"),
          "t": ("datetime", "date"), "b": ("bool", "booleancheckbox"), "o": ("enumeration", "select"),
          "e": ("enumeration", "select")}
OPTIONS = {  # the internal values, in order; a choice that is not here has none
    "companies": {"lifecyclestage": LIFECYCLE, "account_type": ["customer", "prospect"]},
    "contacts": {"lifecyclestage": LIFECYCLE, "hs_lead_status": ["IN_PROGRESS"],
                 "hs_buying_role": ["BUDGET_HOLDER", "END_USER", "DECISION_MAKER"],
                 "contact_kind": ["account contact", "enquiry"], "enquiry_state": ["new", "sales-ready", "with owner"],
                 "enquiry_kind": ["end customer", "request to resell", "services only"],
                 "enquiry_channel": ["web form", "trade show list", "call"]},
    "deals": {"pipeline": ["900100"], "dealstage": list(STAGES.values()),
              "forecast_category": ["pipeline", "best case", "commit", "closed"],
              "lead_source": ["web form", "call", "trade show", "referral"],
              "close_reason": ["price", "product fit", "relationship", "timing", "a competitor", "no decision"]},
    "tickets": {"hs_pipeline": ["900200"], "hs_pipeline_stage": ["900201", "900202"],
                "hs_ticket_priority": ["HIGH", "URGENT"]},
    "products": {"hs_pricing_model": MODELS, "product_family": ["goods", "service"]},
    "line_items": {"hs_pricing_model": MODELS, "recurringbillingfrequency": [
        "weekly", "biweekly", "monthly", "quarterly", "per_six_months", "annually", "per_two_years", "per_three_years",
        "per_four_years", "per_five_years"]},
    "quotes": {"hs_status": ["DRAFT", "APPROVAL_NOT_NEEDED", "PENDING_APPROVAL", "APPROVED", "REJECTED", "ACCEPTED"],
               "hs_template_type": ["CUSTOMIZABLE_QUOTE_TEMPLATE", "CPQ_QUOTE"], "hs_payment_type": ["HUBSPOT", "BYO_STRIPE"],
               "hs_allowed_payment_methods": ["CREDIT_OR_DEBIT_CARD", "ACH", "SEPA", "BACS", "PADS"],
               "hs_payment_status": ["PENDING", "PROCESSING", "PAID"], "quote_state": ["draft", "sent", "accepted"]},
    "calls": {"hs_call_direction": ["INBOUND", "OUTBOUND"], "hs_call_source": ["INTEGRATIONS_PLATFORM"],
              "hs_call_status": ["BUSY", "CALLING_CRM_USER", "CANCELED", "COMPLETED", "CONNECTING", "FAILED", "IN_PROGRESS",
                                 "NO_ANSWER", "QUEUED", "RINGING"],
              "hs_call_disposition": [
                  "9d9162e7-6cf3-4944-bf63-4dff82258764", "f240bbac-87c9-4f6e-bf70-924b57d47db7",
                  "a4c4c377-d246-4b32-a13b-75a56a4cd0ff", "b2cf5968-551e-4856-9783-52b3da59a7d0",
                  "73a0d17f-1163-4015-bdd5-ec830791da20", "17b47fee-58de-441e-a44c-c6300d46f273"]},
    "emails": {"hs_email_direction": ["EMAIL", "INCOMING_EMAIL", "FORWARDED_EMAIL"],
               "hs_email_status": ["BOUNCED", "FAILED", "SCHEDULED", "SENDING", "SENT"]},
    "meetings": {"hs_activity_type": ["meeting", "site visit"], "hs_meeting_outcome": ["SCHEDULED"],
                 "activity_kind": KINDS_OF_MEETING},
    "tasks": {"hs_task_status": ["COMPLETED", "NOT_STARTED", "WAITING"], "hs_task_priority": ["LOW", "MEDIUM", "HIGH"],
              "hs_task_type": ["EMAIL", "CALL", "TODO"]},
    "partner": {"tier": ["silver", "gold"]}, "dealregistration": {"status": ["submitted", "approved"]},
    "referencerequest": {"kind": ["reference call", "site visit", "case study"]},
}
LABELS = {  # where the label of an option is not its value
    "lifecyclestage": ["Subscriber", "Lead", "Marketing Qualified Lead", "Sales Qualified Lead", "Opportunity", "Customer",
                       "Evangelist"],
    "dealstage": list(STAGES), "hs_pipeline_stage": ["open", "closed"], "pipeline": ["Tarnwell sales pipeline"],
    "hs_pipeline": ["Tarnwell support cases"], "hs_ticket_priority": ["High", "Urgent"],
    "hs_call_disposition": ["Busy", "Connected", "Left live message", "Left voicemail", "No answer", "Wrong number"]}
DEFINITION = ["name", "label", "type", "fieldType", "description", "groupName", "options", "displayOrder", "calculated",
              "externalOptions", "hasUniqueValue", "hidden", "hubspotDefined", "modificationMetadata", "formField"]


@pytest.mark.parametrize("name", list(PROPERTIES))
def test_every_property_is_defined_as_the_layout_says(portal, name):
    kind = portal.object_type(name)
    theirs, ours = PROPERTIES[name]
    if theirs is None:
        theirs = "hs_object_id:n* hs_createdate:t* hs_lastmodifieddate:t*"
        ours = " ".join(f"{word}*" for word in ours.split()) + " external_id:s*"
    wanted = [(word, False) for word in theirs.split()] + [(word, True) for word in ours.split()]
    assert list(kind.props) == [word.partition(":")[0] for word, _ in wanted]
    for word, mine in wanted:
        prop_name, _, letter = word.partition(":")
        fixed, letter = letter.endswith("*"), letter.rstrip("*")
        prop = kind.props[prop_name]
        made = prop.definition
        field_type = SPOKEN[letter]
        assert (made["type"], made["fieldType"]) == field_type, prop_name
        assert (prop.name, prop.kind, prop.read_only, prop.own) == (prop_name, field_type[0], fixed, mine), prop_name
        assert list(made) == ([*DEFINITION[:10], "referencedObjectType", *DEFINITION[10:]] if letter == "o" else DEFINITION)
        assert made["name"] == prop_name and made["label"] and made["label"] != prop_name
        assert made["description"].endswith(".") and ". " not in made["description"], made["description"]
        assert made["groupName"] == ("tarnwell" if mine else {
            "companies": "companyinformation", "contacts": "contactinformation", "deals": "dealinformation",
            "tickets": "ticketinformation", "products": "productinformation", "line_items": "lineiteminformation",
            "quotes": "quoteinformation", "notes": "noteinformation", "calls": "callinformation",
            "emails": "emailinformation", "meetings": "meetinginformation", "tasks": "taskinformation",
            "orders": "orderinformation", "postal_mail": "postalmailinformation",
            "communications": "communicationinformation"}.get(name, f"{name}information"))
        assert made["externalOptions"] is prop.owner is (letter == "o") and made.get("referencedObjectType", "OWNER") == "OWNER"
        assert made["hasUniqueValue"] is False and made["displayOrder"] == -1
        assert made["hidden"] is made["formField"] is made["calculated"] is False and made["hubspotDefined"] is not mine
        assert made["modificationMetadata"] == {"archivable": mine, "readOnlyDefinition": not mine, "readOnlyValue": fixed}
        values = ["true", "false"] if letter == "b" else OPTIONS.get(name, {}).get(prop_name, [])
        assert [o["value"] for o in made["options"]] == list(prop.options) == values, prop_name
        for place, option in enumerate(made["options"]):
            assert list(option) == ["label", "value", "hidden", "displayOrder"]
            assert option["hidden"] is False and option["displayOrder"] == place
        labels = [o["label"] for o in made["options"]]
        if letter == "b":
            assert labels == ["Yes", "No"]
        elif mine:
            assert labels == values  # the company's own words, as they are
        elif prop_name in LABELS:
            assert labels == LABELS[prop_name]
    assert set(OPTIONS.get(name, {})) <= set(kind.props)


def test_a_property_of_the_account_s_own_making_has_a_plain_name(portal):
    for t in portal.object_types():
        for prop in t.props.values():
            if prop.own:
                assert prop.name == prop.name.lower() and prop.name.isidentifier() and not prop.name.startswith("hs_")


def test_the_way_back_is_kept_as_data(portal):
    """What a write needs: where a value lives, and whether it can be written on create and on update."""
    for t in portal.object_types():
        for prop in t.props.values():
            assert prop.read_only is not bool(prop.write), (t.name, prop.name)
            assert prop.read_only or not prop.unheld
            assert set(prop.write) | set(prop.fields) <= set(t.objects)
            assert all(letters in ("c", "u", "cu") for letters in prop.write.values())
    props = portal.object_type("contacts").props
    assert props["jobtitle"].write == {"Contact": "cu", "Lead": "cu"} and props["company"].write == {"Lead": "cu"}
    assert props["email"].write == {"Lead": "cu"} and props["signatory"].write == {"Contact": "cu"}
    assert not props["phone"].held and props["phone"].unheld and props["phone"].write == {}
    assert props["lifecyclestage"].write == {"Lead": "cu"} and not props["contact_kind"].unheld
    deals = portal.object_type("deals").props
    assert deals["dealstage"].fields == {"Opportunity": "StageName"} and deals["dealstage"].write == {"Opportunity": "cu"}
    assert deals["pipeline"].write == {"Opportunity": "cu"}
    assert portal.object_type("notes").props["hs_timestamp"].write == {"Note": "cu"}
    assert portal.object_type("line_items").props["hs_product_id"].write == {"OpportunityLineItem": "c", "QuoteLineItem": "c"}


# ------------------------------------------------------------------ the layout of a record
DEFAULTS = {
    "contacts": "firstname lastname email lastmodifieddate hs_object_id createdate",
    "companies": "name domain createdate hs_lastmodifieddate hs_object_id",
    "deals": "dealname amount closedate pipeline dealstage createdate hs_lastmodifieddate hs_object_id",
    "tickets": "content hs_pipeline hs_pipeline_stage hs_ticket_category hs_ticket_priority subject createdate "
               "hs_lastmodifieddate hs_object_id",
    "products": "name description price createdate hs_lastmodifieddate hs_object_id",
    "line_items": "quantity amount price createdate hs_lastmodifieddate hs_object_id",
    "quotes": "hs_expiration_date hs_public_url_key hs_status hs_title hs_createdate hs_lastmodifieddate hs_object_id",
    "orders": "createdate hs_lastmodifieddate hs_object_id"}
SEARCHED = {
    "contacts": "firstname lastname email phone hs_additional_emails fax mobilephone company hs_marketable_until_renewal",
    "companies": "website phone name domain", "deals": "dealname pipeline dealstage description dealtype",
    "tickets": "subject content hs_pipeline_stage hs_ticket_category hs_ticket_id",
    "products": "name description price hs_sku",
    "quotes": "hs_sender_firstname hs_sender_lastname hs_proposal_slug hs_title hs_sender_company_name hs_sender_email "
              "hs_quote_number hs_public_url_key",
    "notes": "hs_note_body", "tasks": "hs_task_body hs_task_subject", "calls": "hs_call_title hs_body_preview",
    "emails": "hs_email_subject", "meetings": "hs_meeting_title hs_meeting_body", "line_items": "name hs_sku",
    "orders": "order_number order_description", "postal_mail": "", "communications": ""}


def test_what_comes_back_by_default_and_what_free_text_looks_into(portal):
    for t in portal.object_types():
        wanted = DEFAULTS.get(t.name, "hs_createdate hs_lastmodifieddate hs_object_id").split()
        assert set(t.defaults) == set(wanted) and len(t.defaults) == len(wanted), t.name
        assert list(t.searchable) == SEARCHED.get(t.name, "name external_id").split(), t.name
        assert set(t.searchable) <= set(t.props)


def test_a_record_as_the_api_lays_it_out(portal):
    company = portal.record(portal.object_type("companies"), "201201")
    assert json.dumps(portal.shown(company)) == json.dumps({
        "id": "201201",
        "properties": {"createdate": "2026-11-27T00:00:00.000Z", "domain": "pellworth-estates.example",
                       "hs_lastmodifieddate": "2026-11-27T00:00:00.000Z", "hs_object_id": "201201",
                       "name": "Pellworth Estates"},
        "createdAt": "2026-11-27T00:00:00.000Z", "updatedAt": "2026-11-27T00:00:00.000Z", "archived": False})
    assert portal.shown(company, [], []) == portal.shown(company)
    asked = portal.shown(company, ["phone", "city", "made_up", "Name", "city"])
    assert list(asked["properties"].items()) == [
        ("city", "Northgate"), ("createdate", "2026-11-27T00:00:00.000Z"),
        ("hs_lastmodifieddate", "2026-11-27T00:00:00.000Z"), ("hs_object_id", "201201"), ("phone", None)]
    person = portal.shown(portal.record(portal.object_type("contacts"), "211301"))
    assert person["createdAt"] == person["updatedAt"] == NEVER
    assert person["properties"] == {"createdate": None, "email": None, "firstname": "Martha", "hs_object_id": "211301",
                                    "lastmodifieddate": None, "lastname": "Quayle"}
    with_history = portal.shown(company, None, ["name", "phone", "made_up"])
    assert list(with_history) == ["id", "properties", "createdAt", "updatedAt", "propertiesWithHistory", "archived"]
    assert with_history["propertiesWithHistory"] == {
        "name": [{"value": "Pellworth Estates", "timestamp": "2026-11-27T00:00:00.000Z", "sourceType": "CRM_UI"}], "phone": []}


def test_a_record_that_is_not_there_or_is_of_another_type_is_none(portal):
    kind = portal.object_type("companies")
    for given_id in ("209999", "211301", "ACC-1201", "", None, "0201201", " 201201", True, 10 ** 5000):
        assert portal.record(kind, given_id) is None


# ------------------------------------------------------------------ the history of a property
def entry(value, when, by=None):
    made = {"value": value or "", "timestamp": when, "sourceType": "CRM_UI"}
    return {**made, "updatedByUserId": int("12" + by.removeprefix("EMP-"))} if by else made


def test_the_stage_of_every_deal_has_the_company_s_history(portal, data):
    kind = portal.object_type("deals")
    for key, r in data["sl_opportunities"].items():
        wanted = [entry(STAGES[h["stage"]], at(h["on"])) for h in reversed(r["stage_history"])]
        assert portal.history(portal.record(kind, rid(key)), "dealstage") == wanted, key


def test_the_close_date_and_the_owner_have_every_move_and_the_value_before_the_first(portal, data):
    deals_, companies_ = portal.object_type("deals"), portal.object_type("companies")
    moved = 0
    for key, r in data["sl_opportunities"].items():
        record, held = portal.record(deals_, rid(key)), r["close_date_history"]
        moves = [entry(at(h["to"]), at(h["changed_on"]), h["changed_by"]) for h in reversed(held)]
        first = [entry(at(held[0]["from"]), record.created_at)] if held else [entry(at(r["close_date"]), record.updated_at)]
        assert portal.history(record, "closedate") == moves + first, key
        moved += len(held)
    assert moved == 3
    for key, r in data["sl_accounts"].items():
        record, held = portal.record(companies_, rid(key)), r.get("owner_history") or []
        moves = [entry(own(h["to"]), at(h["changed_on"]), h["changed_by"]) for h in reversed(held)]
        if held:
            first = [entry(own(held[0]["from"]), record.created_at)]
        else:
            first = [entry(own(r["owner_id"]), record.updated_at)] if r["owner_id"] else []
        assert portal.history(record, "hubspot_owner_id") == moves + first, key
        moved += len(held)
    assert moved == 4


def test_every_other_property_has_its_present_value_as_its_one_entry(portal):
    kept = {("deals", "dealstage"), ("deals", "closedate"), ("companies", "hubspot_owner_id")}
    for t in portal.object_types():
        for record in portal.records(t):
            for name, value in record.values.items():
                if (t.name, name) not in kept:
                    wanted = [] if value is None else [entry(value, record.updated_at)]
                    assert portal.history(record, name) == wanted


# ------------------------------------------------------------------ associations
def expected_links(d):
    """(from type, to type) -> {(from id, to id): type ids}, one way, from the company's records."""
    links = {}

    def link(one, two, a, b, *types):
        links.setdefault((one, two), {})[(rid(a), rid(b))] = list(types)

    for key, r in d["sl_contacts"].items():
        link("contacts", "companies", key, r["account_id"], 1, 279)
    for key, r in d["sl_opportunities"].items():
        link("deals", "companies", key, r["account_id"], 5, 341)
        if r["primary_contact_id"]:
            link("deals", "contacts", key, r["primary_contact_id"], 3)
        for n in range(1, len(r["lines"]) + 1):
            link("deals", "line_items", key, f"{key}-{n}", 19)
    for key, r in d["sl_support_cases"].items():
        link("tickets", "companies", key, r["account_id"], 26, 339)
    for key, r in d["sl_quotes"].items():
        link("quotes", "companies", key, r["account_id"], 71)
        if r["opportunity_id"]:
            link("quotes", "deals", key, r["opportunity_id"], 64)
        for n in range(1, len(r["lines"]) + 1):
            link("quotes", "line_items", key, f"{key}-{n}", 67)
    for key, r in d["sl_meeting_notes"].items():
        link("notes", "companies", key, r["account_id"], 190)
        if r["opportunity_id"]:
            link("notes", "deals", key, r["opportunity_id"], 214)
    ids = {"call": ("calls", 182, 206), "email": ("emails", 186, 210)}
    for key, r in [*d["sl_activities"].items(), *d["sl_calendar_meetings"].items()]:
        name, company, deal = ids.get(r.get("kind", "").removesuffix(", planned"), ("meetings", 188, 212))
        about = r["opportunity_id"]
        link(name, "companies", key, r.get("account_id") or d["sl_opportunities"][about]["account_id"], company)
        if about:
            link(name, "deals", key, about, deal)
    for key, r in d["sl_accounts"].items():
        if r["parent_id"]:
            link("companies", "companies", r["parent_id"], key, 13)
            link("companies", "companies", key, r["parent_id"], 14)
    return links


BACK = {1: 2, 279: 280, 5: 6, 341: 342, 3: 4, 26: 25, 339: 340, 19: 20, 67: 68, 64: 63, 71: 72, 190: 189, 214: 213, 182: 181,
        186: 185, 188: 187, 206: 205, 210: 209, 212: 211}
LABEL = {1: "Primary", 2: "Primary", 5: "Primary", 6: "Primary", 25: "Primary", 26: "Primary", 13: "Parent to child",
         14: "Child to parent"}


def types(*numbers):
    return [{"category": "HUBSPOT_DEFINED", "typeId": n, "label": LABEL.get(n)} for n in numbers]


def test_every_association_both_ways_and_no_other(portal, data):
    both = {}
    for (one, two), pairs in expected_links(data).items():
        both.setdefault((one, two), {}).update(pairs)
        if one != two:
            both[(two, one)] = {(b, a): [BACK[n] for n in numbers] for (a, b), numbers in pairs.items()}
    assert len(both) == 33
    kinds = portal.object_types()
    for one in kinds:
        for two in kinds:
            wanted = both.get((one.name, two.name), {})
            found = {}
            for record in portal.records(one):
                linked = portal.associated(record, two)
                assert [int(far) for far, _ in linked] == sorted(int(far) for far, _ in linked)
                assert linked == portal.associated(record, two.name)
                found.update({(record.id, far): made for far, made in linked})
            assert found == {pair: types(*numbers) for pair, numbers in wanted.items()}, (one.name, two.name)
            numbers = [13, 14] if one is two and one.name == "companies" else next(iter(wanted.values()), [])
            assert portal.labels(one, two) == portal.labels(one.type_id, two.singular) == types(*numbers)
    assert sum(len(pairs) for pairs in both.values()) > 600


def test_what_is_given_can_be_changed_without_changing_the_account(portal):
    company = portal.record(portal.object_type("companies"), "201204")
    portal.associated(company, "deals")[0][1][0]["typeId"] = 0
    portal.labels("deals", "companies")[0]["typeId"] = 0
    portal.account()["additionalCurrencies"].append("EUR")
    assert portal.associated(company, "deals")[0][1][0]["typeId"] == 6
    assert portal.labels("deals", "companies")[0]["typeId"] == 5 and portal.account()["additionalCurrencies"] == []


# ------------------------------------------------------------------ the older layout of an activity
def millis(text):
    return round((datetime.fromisoformat(text) - datetime.fromisoformat(NEVER)).total_seconds() * 1000)


def test_every_note_call_email_and_meeting_in_the_older_layout(portal, data):
    seen = Counter()
    for name, word in (("notes", "NOTE"), ("calls", "CALL"), ("emails", "EMAIL"), ("meetings", "MEETING")):
        for key, values in MAPPING[name](data):
            r = {**data["sl_activities"], **data["sl_meeting_notes"], **data["sl_calendar_meetings"]}[key]
            account = r.get("account_id") or data["sl_opportunities"][r["opportunity_id"]]["account_id"]
            created = millis(values.get("hs_createdate") or NEVER)
            owner = values.get("hubspot_owner_id")
            made = portal.engagement(int(rid(key)))
            assert json.dumps(made, ensure_ascii=False) == json.dumps({
                "engagement": {"id": int(rid(key)), "portalId": PORTAL, "active": True, "createdAt": created,
                               "lastUpdated": created, "ownerId": int(owner) if owner else None, "type": word,
                               "timestamp": millis(values["hs_timestamp"])},
                "associations": {"contactIds": [], "companyIds": [int(rid(account))],
                                 "dealIds": [int(rid(r["opportunity_id"]))] if r["opportunity_id"] else [], "ownerIds": []},
                "metadata": {"body": r["text"]} if name == "notes" else {}}, ensure_ascii=False), key
            seen[word] += 1
    assert seen == {"NOTE": 7, "CALL": 16, "EMAIL": 1, "MEETING": 17}
    for number in (201201, 319999, 1, 0, -5, 231501):
        assert portal.engagement(number) is None


# ------------------------------------------------------------------ the account, the app and its user
def test_the_account_and_its_app(portal):
    assert json.dumps(portal.account()) == json.dumps({
        "portalId": PORTAL, "accountType": "STANDARD", "timeZone": "UTC", "companyCurrency": "USD",
        "additionalCurrencies": [], "utcOffset": "+00:00", "utcOffsetMilliseconds": 0, "uiDomain": "crm.tarnwell.example",
        "dataHostingLocation": "na1"})
    assert len(str(PORTAL)) == 9 and PORTAL != APP
    assert json.dumps(portal.token()) == json.dumps({"userId": 123351, "hubId": PORTAL, "appId": APP, "scopes": [
        "oauth", "crm.objects.owners.read", "crm.objects.companies.read", "crm.objects.companies.write",
        "crm.objects.contacts.read", "crm.objects.contacts.write", "crm.objects.deals.read", "crm.objects.deals.write",
        "tickets", "crm.objects.line_items.read", "crm.objects.line_items.write", "crm.objects.products.read",
        "crm.objects.quotes.read", "crm.objects.orders.read", "crm.objects.custom.read", "crm.schemas.custom.read",
        "crm.schemas.contacts.read", "crm.schemas.companies.read", "crm.schemas.deals.read"]})


def test_every_employee_is_an_owner_with_one_team(data):
    for key, person in data["rg_employees"].items():
        first, _, last = person["name"].rpartition(" ")
        number, department = key.removeprefix("EMP-"), data["rg_departments"][person["department_id"]]
        user, since = int("12" + number), at(person["start_date"])
        assert json.dumps(portal_of(data, key).owner(), ensure_ascii=False) == json.dumps({
            "id": "11" + number, "type": "PERSON", "firstName": first, "lastName": last, "userId": user,
            "userIdIncludingInactive": user, "createdAt": since, "updatedAt": since, "archived": False,
            "teams": [{"id": "13" + department["id"].removeprefix("DEP-"), "name": department["name"], "primary": True}]},
            ensure_ascii=False)


def test_the_portal_of_a_call_acts_as_the_user_the_address_names(store):
    def a_call(**options):
        return SimpleNamespace(store=store, today=date.fromisoformat(TODAY), option=lambda name, default="": options.get(
            name, default))

    assert code.portal_for(a_call()).token()["userId"] == 123351
    assert code.portal_for(a_call(user="EMP-3040")).token()["userId"] == 123040
    with pytest.raises(DoorError):
        code.portal_for(a_call(user="EMP-1"))


def test_the_custom_objects_and_the_cut_of_their_qualified_name(portal):
    wanted = [("territory", "Territory", "Territories"), ("partner", "Partner", "Partners"),
              ("dealregistration", "Deal Registration", "Deal Registrations"),
              ("maintenancesubscription", "Maintenance Subscription", "Maintenance Subscriptions"),
              ("orderform", "Order Form", "Order Forms"),
              ("dealapproval", "Deal Approval", "Deal Approvals"),
              ("customerreference", "Customer Reference", "Customer References"),
              ("referencerequest", "Reference Request", "Reference Requests"),
              ("requestdocument", "Request Document", "Request Documents"),
              ("pricebookentry", "Price Book Entry", "Price Book Entries")]
    assert json.dumps(portal.schemas()) == json.dumps([
        {"objectTypeId": f"2-4{n}000000", "objectType": name, "name": name, "labels": {"singular": one, "plural": many}}
        for n, (name, one, many) in enumerate(wanted)])


# ------------------------------------------------------------------ naming a type
SINGULAR = {"companies": ("company", "0-2"), "contacts": ("contact", "0-1"), "deals": ("deal", "0-3"),
            "tickets": ("ticket", "0-5"), "products": ("product", "0-7"), "line_items": ("line_item", "0-8"),
            "quotes": ("quote", "0-14"), "notes": ("note", "0-46"), "calls": ("call", "0-48"), "emails": ("email", "0-49"),
            "meetings": ("meeting", "0-47"), "tasks": ("task", "0-27"), "orders": ("order", "0-123"),
            "postal_mail": ("postal_mail", "0-116"), "communications": ("communication", "0-18")}


def refused(portal, name, write=False):
    with pytest.raises(Refused) as caught:
        portal.object_type(name, write)
    return caught.value


def scopes_of(refusal):
    assert (refusal.status, refusal.body["category"]) == (403, "MISSING_SCOPES")
    return refusal.body["errors"][0]["context"]["requiredGranularScopes"] if "errors" in refusal.body else None


def test_a_type_is_named_by_its_plural_its_singular_or_its_type_id_in_any_case(portal):
    for name, (one, type_id) in SINGULAR.items():
        kind = portal.object_type(name)
        assert (kind.name, kind.singular, kind.type_id, kind.custom) == (name, one, type_id, False)
        for word in (one, type_id, name.upper(), one.title()):
            assert portal.object_type(word) is kind
    for t in portal.object_types()[15:]:
        assert t.custom and t.singular == t.name and "_" not in t.name
        for word in (t.type_id, f"p{PORTAL}_{t.name}", f"P{PORTAL}_{t.name.upper()}", t.name.upper()):
            assert portal.object_type(word) is t


@pytest.mark.parametrize("name, one, type_id", [
    ("users", "user", "0-115"), ("leads", "lead", "0-136"), ("appointments", "appointment", "0-421"),
    ("courses", "course", "0-410"), ("listings", "listing", "0-420"), ("services", "service", "0-162"),
    ("marketing_events", "marketing_event", "0-54"), ("subscriptions", "subscription", "0-69"),
    ("invoices", "invoice", "0-53"), ("carts", "cart", "0-142")])
def test_a_type_the_app_has_no_scope_for_is_refused_with_the_scope(portal, name, one, type_id):
    for word in (name, one, type_id, name.upper()):
        assert scopes_of(refused(portal, word)) == [f"crm.objects.{name}.read"]
        assert scopes_of(refused(portal, word, True)) == [f"crm.objects.{name}.write"]


@pytest.mark.parametrize("name", ["0-84", "0-19", "0-85", "0-74", "0-101", "0-970", "0-86", "discounts", "tax", "goal"])
def test_a_type_the_vendor_prints_no_scope_for_is_refused_without_a_list(portal, name):
    for write in (False, True):
        assert scopes_of(refused(portal, name, write)) is None


def test_the_types_that_can_be_written_and_those_that_are_read_only(portal):
    written = {t.name for t in portal.object_types() if t.name in (
        "companies", "contacts", "deals", "tickets", "line_items", "notes", "calls", "emails", "meetings", "tasks",
        "postal_mail", "communications")}
    for t in portal.object_types():
        if t.name in written:
            assert portal.object_type(t.name, True) is t
        else:
            wanted = {"products": ["crm.objects.products.write", "e-commerce"], "quotes": ["crm.objects.quotes.write"],
                      "orders": ["crm.objects.orders.write"]}.get(t.name, ["crm.objects.custom.write"])
            assert scopes_of(refused(portal, t.name, True)) == wanted
    assert len(written) == 12


@pytest.mark.parametrize("name, close", [
    ("deel", "deals"), ("companys", "companies"), ("0-9999", None), ("2-99", None), ("custom", None), ("", None),
    ("p1_territory", "territory"), (f"p{PORTAL}_nothing", None), ("x" * 5000, None)])
def test_what_is_no_object_type_is_not_found_with_names_that_are_close(portal, name, close):
    refusal = refused(portal, name)
    message = refusal.body["message"]
    assert (refusal.status, refusal.body["category"]) == (404, "OBJECT_NOT_FOUND") and len(message) < 260
    assert "is not an object type of this account." in message and name[:80] in message
    hint = message.partition(" Close in spelling: ")[2]
    assert (close in hint) if close else hint == "", message


def test_a_property_that_is_not_there_is_not_found_with_names_that_are_close(portal):
    kind = portal.object_type("deals")
    assert portal.prop(kind, "dealname") is kind.props["dealname"]
    for name, close in (("deal_name", "dealname"), ("DealName", "dealname"), ("zzzz", None), ("", None)):
        with pytest.raises(Refused) as caught:
            portal.prop(kind, name)
        message = caught.value.body["message"]
        assert caught.value.status == 404 and message.startswith("deals has no property named ")
        assert ("Close in spelling" in message) == bool(close) and (not close or close in message)


# ------------------------------------------------------------------ nothing is changed, and other data
def test_reading_the_account_changes_no_record(data):
    before = copy.deepcopy(data)
    portal = portal_of(data)
    for t in portal.object_types():
        for record in portal.records(t):
            portal.shown(record, list(t.props), list(t.props))
            portal.associated(record, "deals")
            portal.engagement(int(record.id))
    portal.owner(), portal.schemas()
    assert data == before


def test_what_the_starting_data_does_not_hold(data):
    """An amount not known, an activity without a kind, a price list without a price today, an owner taken away."""
    mine = copy.deepcopy(data)
    deal = mine["sl_opportunities"]["OPP-1501"]
    deal.update(amount=0.0, lines=[], stage_history=[], close_date_history=[], close_reason=None, reopened_on=None)
    mine["sl_activities"]["ACT-3001"]["kind"] = ""
    for price in mine["sl_price_book"].values():
        price["valid_to"] = "2026-11-29"
    mine["sl_accounts"]["ACC-1648"].update(owner_id=None, owner_history=[
        *mine["sl_accounts"]["ACC-1648"]["owner_history"],
        {"from": "EMP-3243", "to": None, "changed_on": "2026-11-30", "changed_by": "EMP-3351"}])
    mine["sl_contacts"]["CON-1301"].update(name="Martha van der Quayle", last_name="van der Quayle")
    portal = portal_of(mine)
    record = portal.record(portal.object_type("deals"), "231501")
    assert record.values["amount"] is None and record.created_at == record.updated_at == NEVER
    assert portal.history(record, "dealstage") == [entry("900103", NEVER)]
    assert portal.history(record, "amount") == []
    assert len(portal.records(portal.object_type("calls"))) == 15 and portal.engagement(313001) is None
    assert {r.values["price"] for r in portal.records(portal.object_type("products"))} == {None}
    history = portal.history(portal.record(portal.object_type("companies"), "201648"), "hubspot_owner_id")
    assert [one["value"] for one in history] == ["", "113243", "113244"] and history[0]["updatedByUserId"] == 123351
    person = portal.record(portal.object_type("contacts"), "211301").values
    assert (person["firstname"], person["lastname"]) == ("Martha", "van der Quayle")
