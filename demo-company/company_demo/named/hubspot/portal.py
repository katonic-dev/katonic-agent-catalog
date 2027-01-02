"""The account: the company's sales records as the product's objects, properties, records and associations.

It is a view over the record layer of the Salesforce door (named/salesforce/objects.py): Org.rows gives every record
of the company as a row of fields, and each property here says which field of a row it shows. So both doors read the
same values in the same way, and nothing about a record set is written down twice.

Every property of the product's own object types is declared once, in TYPES below. How to read a line:

    P("jobtitle", "Job title", {"Contact": "Title", "Lead": "Title"}, "The person's role ...")

  the third part is the field the value comes from: one name for every row of the type, or one per object of the
  Salesforce door where a type has rows of two. read= names a function where the field is not the value itself.
  _ours(...) is a property of the account's own making, _none(...) names properties of the product for which the
  company holds nothing. ro=True: the door works the value out, or the product sets it itself. unheld=True: no record this
  door writes has a place for it. Neither is ever written through this door, and its definition says so.

The way back. What a write needs is kept on the property as data: Prop.fields (where the value lives) and Prop.write (for
each object, "c" and "u" when the property can be given on create and on update: as the Salesforce door declares the
field, or as writes= says where the value is not the field's own). Nothing in this file changes a record.

The custom objects are made from the Salesforce door's declarations by one rule: every field becomes a property.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

from ..door import Call
from ..salesforce import ids as sf
from ..salesforce.objects import DEFAULT_USER, STAGE_WORDS, Org, base_kind, is_employee
from ..salesforce.shared import shown
from . import ids
from .shared import NEVER, acting, as_day, as_millis, as_number, as_time, close_to, missing_scope, not_found

# ------------------------------------------------------------------ the account: every constant is ours
PORTAL_ID = 990300417   # portalId and hubId
APP_ID = 990300852      # the private app whose token the local server was started with
ACCOUNT = {"portalId": PORTAL_ID, "accountType": "STANDARD", "timeZone": "UTC", "companyCurrency": "USD",
           "additionalCurrencies": [], "utcOffset": "+00:00", "utcOffsetMilliseconds": 0,
           "uiDomain": "crm.tarnwell.example", "dataHostingLocation": "na1"}
SCOPES = ("oauth", "crm.objects.owners.read", "crm.objects.companies.read", "crm.objects.companies.write",
          "crm.objects.contacts.read", "crm.objects.contacts.write", "crm.objects.deals.read",
          "crm.objects.deals.write", "tickets", "crm.objects.line_items.read", "crm.objects.line_items.write",
          "crm.objects.products.read", "crm.objects.quotes.read", "crm.objects.orders.read",
          "crm.objects.custom.read", "crm.schemas.custom.read", "crm.schemas.contacts.read",
          "crm.schemas.companies.read", "crm.schemas.deals.read")
OURS = "tarnwell"       # the group of every property of the account's own making
CURRENCY = "USD"
CHANGED_IN = "CRM_UI"   # the sourceType of every entry of a history

# ------------------------------------------------------------------ pipelines: the account's own, so the ids are ours
DEAL_PIPELINE, TICKET_PIPELINE = ids.pipeline_id(1), ids.pipeline_id(2)
DEAL_STAGES = {word: ids.stage_id(1, n) for n, word in enumerate(STAGE_WORDS, 1)}
TICKET_STAGES = {word: ids.stage_id(2, n) for n, word in enumerate(("open", "closed"), 1)}

LIFECYCLE = (("subscriber", "Subscriber"), ("lead", "Lead"), ("marketingqualifiedlead", "Marketing Qualified Lead"),
             ("salesqualifiedlead", "Sales Qualified Lead"), ("opportunity", "Opportunity"), ("customer", "Customer"),
             ("evangelist", "Evangelist"))
PRICING_MODELS = ("volume", "graduated", "stairstep")
_KINDS = {"int": "number", "double": "number", "currency": "number", "percent": "number", "boolean": "bool",
          "date": "date", "datetime": "datetime", "picklist": "enumeration"}  # every other field type is text
_FIELD_TYPES = {"string": "text", "number": "number", "date": "date", "datetime": "date", "bool": "booleancheckbox",
                "enumeration": "select"}
_SCHEMA = Org(None, None, DEFAULT_USER)  # for the shapes of its objects only: it is never asked for a record


# ------------------------------------------------------------------ what a declaration is
@dataclass(frozen=True)
class P:
    """One property, as declared. What is left out is worked out from the field it reads."""

    name: str
    label: str
    source: str | dict | None = None   # the field of the Salesforce door's row, or {object: field}
    about: str = ""                    # one sentence, ours: what it holds here and where it comes from
    kind: str = ""
    read: Callable | None = None       # (portal, object, row): the value, where the field is not the value itself
    options: tuple | None = None       # words, or (value, label) pairs
    ro: bool = False
    unheld: bool = False               # no record this door writes has a place for it
    writes: tuple = ()                 # objects it can be given for although no field of theirs says so
    long: bool = False
    owner: bool = False
    unique: bool = False
    own: bool = False


def _ours(*args, **more) -> P:
    return P(*args, own=True, **more)


def _spoken(name: str) -> str:
    return name.removeprefix("hs_").replace("_", " ").capitalize()


def _none(names: str, kind: str = "string", **more) -> tuple:
    """Properties of the product for which the company holds nothing. They read as no value and cannot be written."""
    return tuple(P(name, _spoken(name), kind=kind, unheld=not more.get("ro"), about=f"{_spoken(name)}: the company's records hold nothing for "
                   "it, so it never has a value here.", **more) for name in names.split())


# ------------------------------------------------------------------ what comes back
@dataclass(frozen=True)
class Prop:
    """One property of an object type."""

    name: str
    kind: str             # string, number, date, datetime, bool or enumeration
    definition: dict      # as hubspot-get-property gives it
    read_only: bool       # never written through this door
    own: bool             # the account's own making, not the product's
    owner: bool = False   # its value is an owner id
    system: bool = False  # the record id, the created date or the last-modified date
    fields: dict = field(default_factory=dict)  # object of the Salesforce door -> the field the value comes from
    write: dict = field(default_factory=dict)   # object -> "c", "u" or "cu"; an object that is not in it takes none
    read: Callable | None = None                # (portal, object, row) -> the value
    unheld: bool = False  # read only for one reason: no record this door writes has a place for it

    @property
    def held(self) -> bool:
        """Whether the company's records can hold a value for it."""
        return self.system or self.read is not None or bool(self.fields)

    @property
    def options(self) -> tuple:
        """The internal values an enumeration takes. An owner property lists none and takes owner ids."""
        return tuple(option["value"] for option in self.definition["options"])


@dataclass(frozen=True)
class ObjectType:
    """One object type the door serves."""

    name: str             # the plural name, or the name of a custom object
    singular: str
    type_id: str
    custom: bool
    props: dict           # name -> Prop, in the declared order
    defaults: tuple       # what comes back when no property is asked for
    searchable: tuple     # what the free text of a search looks into
    created_name: str
    modified_name: str
    objects: tuple = ()   # the objects of the Salesforce door its records come from
    only: Callable | None = None  # which of their rows are of this type
    labels: tuple = ("", "")      # singular and plural, for a person


@dataclass(frozen=True)
class Record:
    """One record of the account."""

    id: str
    key: str              # the company's key
    object_type: ObjectType
    values: dict          # every property of the type: name -> text, or None
    created_at: str
    updated_at: str
    source: str = ""      # the object of the Salesforce door it is a view of
    row: dict = field(default_factory=dict, repr=False)  # its row there


# ------------------------------------------------------------------ values that are not a field's own
def _stage(p: "Portal", obj: str, row: dict) -> str | None:
    return DEAL_STAGES.get(row["StageName"])


def _ticket_stage(p: "Portal", obj: str, row: dict) -> str | None:
    return TICKET_STAGES.get(row["Status"])


def _company_stage(p: "Portal", obj: str, row: dict) -> str:
    return "customer" if row["Type"] == "customer" else "opportunity"


def _contact_stage(p: "Portal", obj: str, row: dict) -> str | None:
    if obj == "Lead":
        return "salesqualifiedlead" if row["Status"] in ("sales-ready", "with owner") else "lead"
    account = p.org.row("Account", row["AccountId"])
    return _company_stage(p, "Account", account) if account else None


def names_of(name) -> tuple[str | None, str | None]:
    """The first and the last name in the one name the company holds of a person: its first word, and what follows.

    Reading, searching and writing all use this. It is not the rule of the Salesforce door, whose product asks for a
    last name, so that a single word is the last name there.
    """
    first, *rest = str(name or "").strip().split(maxsplit=1) or [""]
    return first or None, rest[0] if rest else None


def _contact_company(p: "Portal", obj: str, row: dict) -> str | None:
    if obj == "Lead":
        return row["Company"]
    return (p.org.row("Account", row["AccountId"]) or {}).get("Name")


def _product_key(p: "Portal", obj: str, row: dict) -> str | None:
    return sf.from_sf(row["Product2Id"])[1] if row["Product2Id"] else None


def _product_name(p: "Portal", obj: str, row: dict) -> str | None:
    key = _product_key(p, obj, row)
    return p.org.item(key) if key else None


def _price(p: "Portal", obj: str, row: dict) -> float | None:
    return p.prices().get(row["Id"])


def _line_number(p: "Portal", obj: str, row: dict) -> int:
    return int(row["External_Id__c"].rpartition("-")[2])


def _meeting_title(p: "Portal", obj: str, row: dict) -> str | None:
    """What a meeting of the calendar is about. The subject of an activity only repeats its kind."""
    return row["Subject"] if row["Kind__c"] is None else None


def _meeting_kind(p: "Portal", obj: str, row: dict) -> str | None:
    return base_kind(row["Kind__c"]) or None


def _record_id(p: "Portal", obj: str, row: dict) -> str:
    return ids.to_id(row["External_Id__c"])


# ------------------------------------------------------------------ the types of the product
@dataclass(frozen=True)
class T:
    """One object type of the product, as declared: objects are the Salesforce door's objects it shows."""

    name: str
    objects: tuple
    props: tuple
    defaults: str = ""      # without the three system properties, which always come
    searchable: str = ""
    created: str = "createdate"
    modified: str = "hs_lastmodifieddate"
    only: Callable | None = None


def _lead(name: str) -> dict:
    return {"Lead": name}


_OWNER = "hubspot_owner_id"
_PINNED = "hs_pinned_engagement_id"
_TIERS = "hs_tier_ranges hs_tier_prices"

TYPES: tuple = (
    T("companies", ("Account",), (
        P("name", "Company name", "Name", "The name of the account, as the company's sales records hold it."),
        P("domain", "Company domain name", "Website", "The web domain of the account, without https:// or a path."),
        P("city", "City", "BillingCity", "The town of the account."),
        P("country", "Country", "BillingCountry", "The country of the account."),
        P(_OWNER, "Company owner", "OwnerId", "The employee who owns the account, as an owner id."),
        P("lifecyclestage", "Lifecycle stage", "Type", "Worked out: customer when the company's register of customers "
          "holds the account, else opportunity.", kind="enumeration", options=LIFECYCLE, read=_company_stage, ro=True),
        *_none("phone state website hs_additional_domains"),
        *_none("industry", "enumeration"), *_none("annualrevenue", "number"), *_none(_PINNED),
        _ours("registration_number", "Registration number", "Registration_Number__c", "The number of the account in "
              "the public company register."),
        _ours("account_type", "Account type", "Type", "Customer when the company's register of customers holds the "
              "account, else prospect.", ro=True),
        _ours("customer_key", "Customer key", "Customer_Key__c", "The key of the account in the company's register of "
              "customers.", ro=True),
        _ours("record_state", "Record state", "State__c", "The state of the account's record in the company's sales "
              "records.", ro=True),
        _ours("territory_id", "Territory", "Territory__c", "The id of the territory record the account belongs to."),
        _ours("partner_id", "Partner", "Partner__c", "The id of the record of the partner that looks after the "
              "account."),
    ), "name domain", "website phone name domain"),

    T("contacts", ("Contact", "Lead"), (
        P("firstname", "First name", "FirstName", "The person's first name, one word: the first word of the one name the "
          "company holds.", read=lambda p, obj, row: names_of(row["Name"])[0]),
        P("lastname", "Last name", "LastName", "The person's last name: what follows the first word of the one name the "
          "company holds, so it stands only behind a firstname.", read=lambda p, obj, row: names_of(row["Name"])[1]),
        P("email", "Email", _lead("Email"), "The email address of the person of an enquiry; the company holds none of "
          "a person at an account."),
        P("jobtitle", "Job title", "Title", "The person's role, for example buyer or decision maker."),
        P("company", "Company name", {"Lead": "Company"}, "The name of the account of a person at an account, or the "
          "company an enquiry names in words.", kind="string", read=_contact_company),
        P("website", "Website", _lead("Website"), "The web domain an enquiry gives."),
        P("city", "City", _lead("City"), "The town an enquiry gives."),
        P("country", "Country", _lead("Country"), "The country an enquiry gives."),
        P(_OWNER, "Contact owner", _lead("OwnerId"), "The employee an enquiry was given to, as an owner id; a person "
          "at an account has no owner of their own."),
        P("lifecyclestage", "Lifecycle stage", kind="enumeration", options=LIFECYCLE, read=_contact_stage,
          writes=("Lead",), about="For a person at an account that of the company, for an enquiry lead while it is new "
          "and salesqualifiedlead once it is sales-ready or with an owner."),
        *_none("phone mobilephone fax"), *_none("address state zip"),
        *_none("hs_lead_status", "enumeration", options=("IN_PROGRESS",)), *_none("hs_additional_emails"),
        *_none("hs_timezone", "enumeration"),
        *_none("hs_buying_role", "enumeration", options=("BUDGET_HOLDER", "END_USER", "DECISION_MAKER")),
        *_none("hs_marketable_until_renewal"), *_none(_PINNED),
        _ours("contact_kind", "Kind of contact", kind="enumeration", options=("account contact", "enquiry"), ro=True,
              read=lambda p, obj, row: "enquiry" if obj == "Lead" else "account contact",
              about="Whether the person is a contact at an account or the person of an enquiry."),
        _ours("signatory", "Signatory", {"Contact": "Signatory__c"}, "Whether a person at an account may sign an "
              "order form."),
        _ours("enquiry_state", "State of the enquiry", _lead("Status"), "How far the company's work on the enquiry "
              "is: new, sales-ready or with an owner."),
        _ours("enquiry_text", "Text of the enquiry", _lead("Description"), "The enquiry in the sender's words."),
        _ours("enquiry_kind", "Kind of enquiry", _lead("Kind__c"), "What the sender asks for: to buy for own use, to "
              "resell, or services only."),
        _ours("enquiry_channel", "Channel of the enquiry", _lead("LeadSource"), "How the enquiry reached the "
              "company."),
        _ours("enquiry_industry", "Industry in the enquiry", _lead("Industry"), "The industry of the company that "
              "enquires, in words."),
        _ours("enquiry_employees", "Employees in the enquiry", _lead("NumberOfEmployees"), "How many employees the "
              "company that enquires has, where it is known."),
        _ours("enquiry_source_reference", "Source reference", _lead("Source_Reference__c"), "The reference of the "
              "form, the call or the list the enquiry came from."),
        _ours("budget_stated", "Budget stated", _lead("Budget_Stated__c"), "The budget an enquiry states, in the "
              "sender's words."),
        _ours("timing_date", "Timing date", _lead("Timing_Date__c"), "The day by which the sender of an enquiry needs "
              "the goods."),
        _ours("consent_given", "Consent given", _lead("Consent_Given__c"), "Whether the person of an enquiry agreed "
              "to be contacted."),
        _ours("consent_date", "Date of the consent", _lead("Consent_Date__c"), "The day the consent to be contacted "
              "was given."),
        _ours("consent_where", "Place of the consent", _lead("Consent_Where__c"), "Where the consent to be contacted "
              "was given, for example the web form."),
        _ours("qualified_by", "Qualified by", _lead("Qualified_By__c"), "The employee who qualified the enquiry, as "
              "an owner id."),
        _ours("qualified_at", "Qualified at", _lead("Qualified_At__c"), "When the enquiry was qualified.", ro=True),
        _ours("register_extract", "Company register extract", _lead("Register_Extract__c"), "What the public company "
              "register says of the company that enquires, as JSON, where the company holds it.", ro=True),
    ), "firstname lastname email", "firstname lastname email phone hs_additional_emails fax mobilephone company "
       "hs_marketable_until_renewal", modified="lastmodifieddate"),

    T("deals", ("Opportunity",), (
        P("dealname", "Deal name", "Name", "The name of the opportunity."),
        P("amount", "Amount", "Amount", "The value of the deal in US dollars, without a value where it is not known "
          "yet."),
        P("closedate", "Close date", "CloseDate", "The day the deal is expected to close, or closed, as the first "
          "second of that day.", kind="datetime"),
        P("pipeline", "Pipeline", kind="enumeration", options=((DEAL_PIPELINE, "Tarnwell sales pipeline"),),
          writes=("Opportunity",),
          read=lambda p, obj, row: DEAL_PIPELINE, about="The one deal pipeline of the account."),
        P("dealstage", "Deal stage", "StageName", "The stage of the deal, as the id of the stage; the label of each "
          "option is the company's word for it.", kind="enumeration",
          options=tuple((made, word) for word, made in DEAL_STAGES.items()), read=_stage),
        P(_OWNER, "Deal owner", "OwnerId", "The employee who owns the deal, as an owner id."),
        *_none("dealtype", "enumeration"), *_none("description", long=True),
        *_none("hs_all_collaborator_owner_ids"), *_none(_PINNED),
        _ours("deal_state", "Deal state", "State__c", "Open, closed won or closed lost, which follows from the "
              "stage.", ro=True),
        _ours("forecast_category", "Forecast category", "ForecastCategoryName", "How the deal counts in the "
              "company's sales forecast."),
        _ours("lead_source", "Lead source", "LeadSource", "How the deal came to the company."),
        _ours("next_step", "Next step", "NextStep", "What happens next on the deal, held together with its date."),
        _ours("next_step_date", "Next step date", "Next_Step_Date__c", "The day of the next step."),
        _ours("term_years", "Term in years", "Term_Years__c", "How many years a deal over several years runs."),
        _ours("delivery_days", "Delivery days", "Delivery_Days__c", "How many days pass from the order to the "
              "delivery."),
        _ours("close_reason", "Close reason", "Close_Reason__c", "Why the deal was won or lost."),
        _ours("competitor", "Competitor", "Competitor__c", "The competitor named with the reason a deal closed."),
        _ours("close_reason_recorded_on", "Close reason recorded on", "Close_Reason_Date__c", "The day the reason was "
              "recorded.", ro=True),
        _ours("close_reason_recorded_by", "Close reason recorded by", "Close_Reason_By__c", "The employee who "
              "recorded the reason, as an owner id.", ro=True),
        _ours("reopened_on", "Reopened on", "Reopened_On__c", "The day a closed deal was opened again.", ro=True),
        _ours("split_with", "Split with", "Split_With__c", "The employee the deal is shared with, as an owner id.",
              ro=True),
        _ours("split_percent", "Split percent", "Split_Percent__c", "The share of the deal, in percent, that belongs "
              "to the employee it is shared with.", ro=True),
        _ours("last_stage_change", "Last stage change", "LastStageChangeDate", "When the deal entered its present "
              "stage, without a value where the company holds no date for it.", ro=True),
    ), "dealname amount closedate pipeline dealstage", "dealname pipeline dealstage description dealtype"),

    T("tickets", ("Case",), (
        P("subject", "Ticket name", "Subject", "What the support case is about."),
        P("hs_pipeline", "Pipeline", kind="enumeration", options=((TICKET_PIPELINE, "Tarnwell support cases"),),
          writes=("Case",),
          read=lambda p, obj, row: TICKET_PIPELINE, about="The one ticket pipeline of the account."),
        P("hs_pipeline_stage", "Ticket status", "Status", "The state of the support case, open or closed, as the id "
          "of the stage; the label of each option is the company's word for it.", kind="enumeration",
          options=tuple((made, word) for word, made in TICKET_STAGES.items()), read=_ticket_stage),
        P("hs_ticket_id", "Ticket ID", kind="number", read=_record_id, ro=True, about="The id of the record, the same "
          "as hs_object_id."),
        *_none("content", long=True), *_none("hs_ticket_priority", "enumeration", options=("HIGH", "URGENT")),
        *_none("hs_ticket_category", "enumeration"), *_none(_PINNED),
        *_none("hs_helpdesk_sort_timestamp", "datetime"),
        *_none("hs_last_message_from_visitor hs_object_source hs_object_source_label"),
        _ours("closed_on", "Closed on", "ClosedDate", "When the support case was closed.", ro=True),
        _ours("closed_by", "Closed by", "Closed_By__c", "The employee who closed the support case, as an owner id.",
              ro=True),
    ), "content hs_pipeline hs_pipeline_stage hs_ticket_category hs_ticket_priority subject",
       "subject content hs_pipeline_stage hs_ticket_category hs_ticket_id"),

    T("products", ("Product2",), (
        P("name", "Name", "Name", "The name of the product or the service.", ro=True),
        P("hs_sku", "SKU", "ProductCode", "The company's own key of the product.", ro=True),
        P("price", "Unit price", kind="number", read=_price, ro=True, about="The list price in US dollars that is in "
          "force on the company's date, without a value where none is."),
        P("hs_cost_of_goods_sold", "Unit cost", "Cost__c", "What one unit costs the company, in US dollars, which is "
          "not for customers.", ro=True),
        *_none("description", long=True, ro=True), *_none("hs_folder hs_recurring_billing_period", ro=True),
        *_none("hs_pricing_model", "enumeration", options=PRICING_MODELS, ro=True), *_none(_TIERS, ro=True),
        _ours("product_family", "Product family", "Family", "Whether the company sells it as goods or as a service.",
              ro=True),
        _ours("active", "Active", "IsActive", "Whether the product is sold on the company's date.", ro=True),
        _ours("discontinued_from", "Discontinued from", "Discontinued_From__c", "The day from which the product is "
              "no longer sold.", ro=True),
    ), "name description price", "name description price hs_sku"),

    T("line_items", ("OpportunityLineItem", "QuoteLineItem"), (
        P("name", "Name", kind="string", read=_product_name, ro=True, about="The name of the product on the line."),
        P("hs_product_id", "Product ID", "Product2Id", "The id of the product on the line."),
        P("hs_sku", "SKU", kind="string", read=_product_key, ro=True, about="The company's own key of the product on "
          "the line."),
        P("quantity", "Quantity", "Quantity", "How many units the line has."),
        P("price", "Unit price", "UnitPrice", "The price of one unit on the line, in US dollars."),
        P("amount", "Net price", "TotalPrice", "The quantity times the price, in US dollars.", ro=True),
        P("hs_line_item_currency_code", "Currency", kind="string", read=lambda p, obj, row: CURRENCY, ro=True,
          about="The currency of the line, always US dollars."),
        *_none("description", long=True), *_none("hs_tax_rate_group_id hs_recurring_billing_period"),
        *_none("hs_recurring_billing_start_date hs_recurring_billing_end_date", "date"),
        *_none("hs_pricing_model", "enumeration", options=PRICING_MODELS), *_none(_TIERS),
        *_none("recurringbillingfrequency", "enumeration", options=tuple((word, _spoken(word)) for word in (
            "weekly", "biweekly", "monthly", "quarterly", "per_six_months", "annually", "per_two_years",
            "per_three_years", "per_four_years", "per_five_years"))),
        *_none("hs_recurring_billing_terms", ro=True),
        *_none("hs_recurring_billing_number_of_payments", "number", ro=True),
        _ours("list_price", "List price", {"QuoteLineItem": "ListPrice"}, "The list price written on the line of a "
              "quote, in US dollars.", unheld=True),
        _ours("line_note", "Line note", {"QuoteLineItem": "Note__c"}, "A note on the line of a quote.",
              unheld=True),
        _ours("line_number", "Line number", kind="number", read=_line_number, ro=True, about="The number of the line "
              "in its deal or its quote."),
    ), "quantity amount price", "name hs_sku"),

    T("quotes", ("Quote",), (
        P("hs_title", "Quote title", "Name", "The company's own key of the quote, since the company gives a quote no "
          "title.", ro=True),
        P("hs_expiration_date", "Expiration date", "ExpirationDate", "The last day on which the quote stands.",
          ro=True),
        P("hs_quote_number", "Quote number", "QuoteNumber", "The company's own key of the quote.", ro=True),
        P("hs_quote_amount", "Quote amount", "TotalPrice", "The total of the lines of the quote, in US dollars.",
          ro=True),
        *_none("hs_status", "enumeration", ro=True, options=(
            "DRAFT", "APPROVAL_NOT_NEEDED", "PENDING_APPROVAL", "APPROVED", "REJECTED", "ACCEPTED")),
        *_none("hs_public_url_key hs_proposal_slug hs_slug hs_domain hs_quote_link hs_pdf_download_link", ro=True),
        *_none("hs_template_type", "enumeration", ro=True, options=("CUSTOMIZABLE_QUOTE_TEMPLATE", "CPQ_QUOTE")),
        *_none("hs_payment_type", "enumeration", ro=True, options=(("HUBSPOT", "HubSpot"),
                                                                   ("BYO_STRIPE", "BYO Stripe"))),
        *_none("hs_allowed_payment_methods", "enumeration", ro=True, options=(
            "CREDIT_OR_DEBIT_CARD", ("ACH", "ACH"), ("SEPA", "SEPA"), ("BACS", "BACS"), ("PADS", "PADS"))),
        *_none("hs_payment_status", "enumeration", ro=True, options=("PENDING", "PROCESSING", "PAID")),
        *_none("hs_esign_enabled hs_payment_enabled hs_collect_billing_address hs_collect_shipping_address "
               "hs_locked hs_expired", "bool", ro=True),
        *_none("hs_terms hs_comments", long=True, ro=True),
        *_none("hs_sender_firstname hs_sender_lastname hs_sender_email hs_sender_phone hs_sender_jobtitle "
               "hs_sender_company_name hs_sender_company_domain hs_purchase_order_number hs_deal_name hs_currency "
               "hs_language hs_locale hs_timezone hs_quote_total_preference hs_quote_status hs_quote_esign_status "
               "hs_quote_progression_status hs_created_by_user_id hs_updated_by_user_id hs_merged_object_ids "
               "hs_object_source_label hs_object_source_detail_1 hs_object_source_detail_2 "
               "hs_object_source_detail_3 hubspot_team_id", ro=True),
        *_none("hs_fees_total hs_quote_amount_in_home_currency hs_tcv hs_total_discount hs_total_discount_percent "
               "hs_quote_activity_count hs_quote_view_count hs_esign_num_signers_completed "
               "hs_esign_num_signers_required num_contacted_notes num_notes", "number", ro=True),
        *_none("hs_accepted_date hs_esign_date hs_payment_date hs_last_buyer_interaction_date "
               "hs_last_published_date hs_last_sent_date notes_last_contacted notes_last_updated", "datetime",
               ro=True),
        *_none("hs_quote_owner_id hubspot_owner_id", "enumeration", owner=True, ro=True),
        _ours("quote_state", "Quote state", "Status", "How far the quote is in the company's own words: draft, sent "
              "or accepted.", ro=True),
        _ours("quote_date", "Quote date", "Quote_Date__c", "The date the quote carries.", ro=True),
        _ours("subtotal", "Subtotal", "Subtotal", "The lines of the quote at the list prices in force on its date, in "
              "US dollars.", ro=True),
        _ours("discount_percent", "Discount percent", "Discount", "The subtotal less the total, in percent of the "
              "subtotal.", ro=True),
        _ours("prepared_by", "Prepared by", "CreatedById", "The employee who prepared the quote, as an owner id.",
              ro=True),
        _ours("approver", "Approver", "Approver__c", "The approver named on the quote, as an owner id, which does not "
              "show that a discount was approved.", ro=True),
        _ours("payment_terms", "Payment terms", "Payment_Terms__c", "The payment terms of the quote, for example net "
              "30.", ro=True),
        _ours("rebate", "Rebate", "Rebate__c", "A rebate promised beside the quote, in words.", ro=True),
        _ours("special_terms", "Special terms", "Special_Terms__c", "The terms the quote adds, as JSON.", ro=True),
        _ours("document_sent", "Document sent", "Document__c", "The quote document as it was sent, as JSON.",
              ro=True),
    ), "hs_expiration_date hs_public_url_key hs_status hs_title",
       "hs_sender_firstname hs_sender_lastname hs_proposal_slug hs_title hs_sender_company_name hs_sender_email "
       "hs_quote_number hs_public_url_key", created="hs_createdate"),

    T("notes", ("Note",), (
        P("hs_timestamp", "Activity date", "CreatedDate", "The day the note was written, as its first second.",
          writes=("Note",)),
        P("hs_note_body", "Note body", "Body", "The text of the note, in the writer's words."),
        P(_OWNER, "Activity owner", "OwnerId", "The employee who wrote the note, as an owner id."),
        *_none("hs_attachment_ids hs_body_preview_html"),
    ), "", "hs_note_body", created="hs_createdate"),

    T("calls", ("Task",), (
        P("hs_timestamp", "Activity date", "ActivityDate", "The day of the call, as its first second.",
          kind="datetime"),
        P(_OWNER, "Activity owner", "OwnerId", "The employee who recorded the call, as an owner id."),
        *_none("hs_call_title"), *_none("hs_call_body", long=True),
        *_none("hs_call_direction", "enumeration", options=("INBOUND", "OUTBOUND")),
        *_none("hs_call_duration", "number"),
        *_none("hs_call_from_number hs_call_to_number hs_call_recording_url"),
        *_none("hs_call_status", "enumeration", options=(
            "BUSY", "CALLING_CRM_USER", "CANCELED", "COMPLETED", "CONNECTING", "FAILED", "IN_PROGRESS", "NO_ANSWER",
            "QUEUED", "RINGING")),
        *_none("hs_call_source", "enumeration", options=("INTEGRATIONS_PLATFORM",)),
        *_none("hs_call_callee_object_id hs_call_callee_object_type"), *_none("hs_call_has_voicemail", "bool"),
        *_none("hs_activity_type", "enumeration"),
        *_none("hs_call_disposition", "enumeration", options=(
            ("9d9162e7-6cf3-4944-bf63-4dff82258764", "Busy"), ("f240bbac-87c9-4f6e-bf70-924b57d47db7", "Connected"),
            ("a4c4c377-d246-4b32-a13b-75a56a4cd0ff", "Left live message"),
            ("b2cf5968-551e-4856-9783-52b3da59a7d0", "Left voicemail"),
            ("73a0d17f-1163-4015-bdd5-ec830791da20", "No answer"),
            ("17b47fee-58de-441e-a44c-c6300d46f273", "Wrong number"))),
        *_none("hs_attachment_ids hs_body_preview hs_body_preview_html"),
        _ours("activity_kind", "Kind of activity", "Kind__c", "The kind in the company's words, with the word planned "
              "for a call dated ahead.", ro=True),
    ), "", "hs_call_title hs_body_preview", created="hs_createdate", only=lambda row: row["TaskSubtype"] == "Call"),

    T("emails", ("Task",), (
        P("hs_timestamp", "Activity date", "ActivityDate", "The day of the email, as its first second.",
          kind="datetime"),
        P(_OWNER, "Activity owner", "OwnerId", "The employee who recorded the email, as an owner id."),
        *_none("hs_email_direction", "enumeration", options=("EMAIL", "INCOMING_EMAIL", "FORWARDED_EMAIL")),
        *_none("hs_email_subject"), *_none("hs_email_text hs_email_html", long=True),
        *_none("hs_email_status", "enumeration", options=("BOUNCED", "FAILED", "SCHEDULED", "SENDING", "SENT")),
        *_none("hs_email_headers", long=True), *_none("hs_attachment_ids"),
        *_none("hs_email_from_email hs_email_from_firstname hs_email_from_lastname hs_email_to_email "
               "hs_email_to_firstname hs_email_to_lastname", ro=True),
        *_none("hs_body_preview hs_body_preview_html"),
        _ours("activity_kind", "Kind of activity", "Kind__c", "The kind in the company's words, with the word planned "
              "for an email dated ahead.", ro=True),
    ), "", "hs_email_subject", created="hs_createdate", only=lambda row: row["TaskSubtype"] == "Email"),

    T("meetings", ("Event",), (
        P("hs_timestamp", "Activity date", "ActivityDate", "The day of the meeting or the visit, as its first "
          "second.", kind="datetime"),
        P("hs_meeting_title", "Meeting title", kind="string", read=_meeting_title, about="What a meeting of the "
          "company's calendar is about, without a value for one from the list of activities.", ro=True),
        P("hs_activity_type", "Meeting type", "Kind__c", "Whether it was a meeting or a site visit, without a value "
          "for a meeting of the company's calendar.", kind="enumeration", options=("meeting", "site visit"),
          read=_meeting_kind),
        P(_OWNER, "Activity owner", "OwnerId", "The employee who recorded the meeting, as an owner id, without a "
          "value for a meeting of the company's calendar."),
        *_none("hs_meeting_body hs_internal_meeting_notes", long=True),
        *_none("hs_meeting_external_url hs_meeting_location"),
        *_none("hs_meeting_start_time hs_meeting_end_time", "datetime"),
        *_none("hs_meeting_outcome", "enumeration", options=("SCHEDULED",)),
        *_none("hs_attachment_ids hs_body_preview_html"),
        _ours("activity_kind", "Kind of activity", "Kind__c", "The kind in the company's words, with the word planned "
              "for a meeting or a visit dated ahead.", ro=True),
        _ours("meeting_with", "Meeting with", "With__c", "Who a meeting of the company's calendar is with.", ro=True),
    ), "", "hs_meeting_title hs_meeting_body", created="hs_createdate"),

    T("tasks", (), (
        *_none("hs_timestamp", "datetime"), *_none("hs_task_subject"), *_none("hs_task_body", long=True),
        *_none("hs_task_status", "enumeration", options=("COMPLETED", "NOT_STARTED", "WAITING")),
        *_none("hs_task_priority", "enumeration", options=("LOW", "MEDIUM", "HIGH")),
        *_none("hs_task_type", "enumeration", options=("EMAIL", "CALL", ("TODO", "To-do"))),
        *_none("hs_task_reminders", "datetime"), *_none(_OWNER, "enumeration", owner=True),
        *_none("hs_body_preview_html"),
    ), "", "hs_task_body hs_task_subject", created="hs_createdate"),

    T("orders", ("Order",), (
        _ours("order_number", "Order number", "OrderNumber", "The company's own key of the order.", ro=True),
        _ours("order_amount", "Order amount", "TotalAmount", "The value of the order in US dollars, without a value "
              "where the company holds none yet.", ro=True),
        _ours("order_description", "Order description", "Description", "What was ordered, in words.", ro=True),
        _ours("order_start_date", "Order start date", "EffectiveDate", "The day the order starts, which is the day it "
              "was booked unless another was given.", ro=True),
        _ours("booked_by", "Booked by", "OwnerId", "The employee who booked the order, as an owner id.", ro=True),
        _ours("company_id", "Company", "AccountId", "The id of the company the order was booked for.", ro=True),
    ), "", "order_number order_description"),

    T("postal_mail", (), (), created="hs_createdate"),
    T("communications", (), (), created="hs_createdate"),
)

# object of the Salesforce door -> (the name of the custom object, the letters of its keys). One word and no underscore:
# the product's hubspot-get-schemas cuts fullyQualifiedName at every underscore and gives only the second piece.
CUSTOM: dict[str, tuple[str, str]] = {
    "Territory__c": ("territory", "TER"), "Partner__c": ("partner", "PRT"),
    "Deal_Registration__c": ("dealregistration", "DR"), "Subscription__c": ("maintenancesubscription", "SUB"),
    "Order_Form__c": ("orderform", "ORF"), "Deal_Approval__c": ("dealapproval", "DAP"),
    "Customer_Reference__c": ("customerreference", "CRF"), "Reference_Request__c": ("referencerequest", "RRQ"),
    "Request_Document__c": ("requestdocument", "RQD"), "PricebookEntry": ("pricebookentry", "PBL")}
# The label of a custom object is that of the Salesforce door's object, but for one whose name here says more.
_LABELS = {"maintenancesubscription": ("Maintenance Subscription", "Maintenance Subscriptions")}
_SAID_BY_THE_RECORD = ("Id", "IsDeleted")  # hs_object_id and archived say the same in the product's own way
_KNOWN_HERE = {obj for t in TYPES for obj in t.objects} | set(CUSTOM) | {"User"}  # what a reference can lead to


# ------------------------------------------------------------------ from a declaration to a type
def _options(options: tuple | None, kind: str) -> list[dict]:
    if kind == "bool":
        options = (("true", "Yes"), ("false", "No"))
    pairs = [(one, _spoken(one.lower()) if one.isupper() else one) if isinstance(one, str) else one
             for one in options or ()]
    return [{"label": label, "value": value, "hidden": False, "displayOrder": n}
            for n, (value, label) in enumerate(pairs)]


_KIND_WORDS = {("Lead",): " (written on an enquiry only).", ("Contact",): " (written on a person at an account only)."}


def _definition(p: P, kind: str, owner: bool, long: bool, options: tuple | None, group: str, about: str) -> dict:
    out = {"name": p.name, "label": p.label, "type": kind,
           "fieldType": "textarea" if long and kind == "string" else _FIELD_TYPES[kind], "description": about,
           "groupName": OURS if p.own else group, "options": [] if owner else _options(options, kind),
           "displayOrder": -1, "calculated": False, "externalOptions": owner}
    if owner:
        out["referencedObjectType"] = "OWNER"
    return {**out, "hasUniqueValue": p.unique, "hidden": False, "hubspotDefined": not p.own,
            "modificationMetadata": {"archivable": p.own, "readOnlyDefinition": not p.own,
                                     "readOnlyValue": p.ro or p.unheld},
            "formField": False}


def _prop(p: P, objects: tuple, group: str, system: bool = False) -> Prop:
    if isinstance(p.source, str):
        fields = {obj: p.source for obj in objects}
    else:
        fields = dict(p.source or {})
    held = {obj: _SCHEMA.sobject(obj).fields[name] for obj, name in fields.items()}
    first = next(iter(held.values()), None)
    owner = p.owner or (p.read is None and first is not None and first.reference_to == ("User",))
    kind = p.kind or ("enumeration" if owner else _KINDS.get(first.type, "string") if first else "string")
    options = p.options if p.options is not None else (first.picklist if first and first.type == "picklist" else None)
    long = p.long or (first is not None and first.type == "textarea")
    write = {obj: ("c" if f.createable else "") + ("u" if f.updateable else "")
             for obj, f in held.items() if f.createable or f.updateable}
    write = {} if p.ro or p.unheld else {**write, **dict.fromkeys(p.writes, "cu")}
    # a definition cannot say that only one kind of contact takes a property, so its description does
    about = p.about.removesuffix(".") + _KIND_WORDS.get(tuple(write), ".") if len(objects) == 2 else p.about
    return Prop(p.name, kind, _definition(p, kind, owner, long, options, group, about), p.ro or p.unheld, p.own, owner,
                system, fields, write, p.read, p.unheld)


def _system_props(created: str, modified: str, group: str) -> dict:
    lines = (P("hs_object_id", "Record ID", kind="number", ro=True, about="The id of the record, which is made from "
               "the company's own key."),
             P(created, "Create date", kind="datetime", ro=True, about="When the record was created, without a value "
               "where the company's record names no created date."),
             P(modified, "Last modified date", kind="datetime", ro=True, about="The latest change the company dates, "
               "without a value where the company's record names no created date."))
    return {p.name: _prop(p, (), group, system=True) for p in lines}


def singular_of(name: str) -> str:
    """The singular of one of the product's plural names: company, tax, line_item. postal_mail has no plural."""
    if name.endswith("ies"):
        return f"{name[:-3]}y"
    return "tax" if name == "taxes" else name.removesuffix("s")


def _product_type(t: T) -> ObjectType:
    singular = singular_of(t.name)
    group = f"{singular.replace('_', '')}information"
    made = [_prop(p, t.objects, group) for p in t.props]
    system = _system_props(t.created, t.modified, group)
    props = {**{p.name: p for p in made if not p.own}, **system, **{p.name: p for p in made if p.own}}
    if len(props) != len(made) + len(system):
        raise RuntimeError(f"A property of {t.name} is declared twice.")
    spoken = _spoken(t.name)
    return ObjectType(t.name, singular, ids.TYPE_IDS[t.name], False, props,
                      (*t.defaults.split(), t.created, t.modified, "hs_object_id"), tuple(t.searchable.split()),
                      t.created, t.modified, t.objects, t.only, (_spoken(singular), spoken))


def _custom_type(obj: str) -> ObjectType:
    """A custom object: one property for every field of the Salesforce door's object, all read only."""
    name, letters = CUSTOM[obj]
    shape = _SCHEMA.sobject(obj)
    props = _system_props("hs_createdate", "hs_lastmodifieddate", f"{name}information")
    for f in shape.fields.values():
        if f.name in _SAID_BY_THE_RECORD or (f.reference_to and not set(f.reference_to) & _KNOWN_HERE):
            continue  # the second: a price belongs to the company's one price book, which is no record here
        about = f"{f.label}, from the {shape.label.lower()} in the company's sales records"
        if f.reference_to:
            about += ", as an owner id" if f.reference_to == ("User",) else ", as the id of the record"
        if f.help:
            about += (", " if f.help.startswith("As ") else ": ") + f.help[0].lower() + f.help[1:].rstrip(".")
        p = _ours(f.name.removesuffix("__c").lower(), f.label, f.name, f"{about}.", ro=True)
        props[p.name] = _prop(p, (obj,), "")
    return ObjectType(name, name, ids.custom_type_id(letters), True, props,
                      ("hs_createdate", "hs_lastmodifieddate", "hs_object_id"), ("name", "external_id"),
                      "hs_createdate", "hs_lastmodifieddate", (obj,), None,
                      _LABELS.get(name, (shape.label, shape.label_plural)))


def qualified(name: str) -> str:
    """The fullyQualifiedName of a custom object of this account."""
    return f"p{PORTAL_ID}_{name}"


_SERVED: tuple = (*map(_product_type, TYPES), *map(_custom_type, CUSTOM))
_BY_NAME: dict[str, ObjectType] = {
    word: t for t in _SERVED
    for word in (t.name, t.singular, t.type_id, *((qualified(t.name),) if t.custom else ()))}
_ELSEWHERE: dict[str, str] = {  # every other type of the product's own table, by each way to name it
    word: name for name, type_id in ids.TYPE_IDS.items() if name not in _BY_NAME
    for word in (name, singular_of(name), type_id)}
_NO_SCOPE_PRINTED = ("discounts", "feedback_submissions", "fees", "goals", "payments", "projects", "taxes")
# whose definitions of properties the vendor prints a scope to write for, as crm.schemas.<type>.write
_SCHEMA_WRITE_PRINTED = (
    "contacts", "companies", "deals", "tickets", "quotes", "orders", "notes", "calls", "emails", "meetings", "tasks",
    "appointments", "courses", "listings", "services", "subscriptions", "invoices", "carts")
_UNDER_CONTACTS = ("notes", "calls", "emails", "meetings", "tasks", "postal_mail", "communications")


def scopes_for(name: str, write: bool = False) -> tuple:
    """The scopes of which one lets an app read, or write, the records of a type. () where the vendor prints none."""
    if name in _NO_SCOPE_PRINTED:
        return ()
    if name == "tickets":
        return ("tickets",)
    kind = "contacts" if name in _UNDER_CONTACTS else "custom" if name in _BY_NAME and _BY_NAME[name].custom else name
    first = f"crm.objects.{kind}.{'write' if write else 'read'}"
    return (first, "e-commerce") if write and name == "products" else (first,)


def schema_scopes_for(name: str) -> tuple:
    """The scope that lets an app write the properties of a type. () where the vendor prints none."""
    if name in _BY_NAME and _BY_NAME[name].custom:
        return ("crm.schemas.custom.write",)
    if name == "products":
        return ("e-commerce",)
    return (f"crm.schemas.{name}.write",) if name in _SCHEMA_WRITE_PRINTED else ()


# ------------------------------------------------------------------ associations: the type ids are the product's own
@dataclass(frozen=True)
class Link:
    """One kind of association, read from the rows of one object: start and end are the fields that name the two."""

    one: str
    two: str
    there: tuple          # (type id, label) from one to two, the labelled one first
    back: tuple
    obj: str
    start: str
    end: str


def _primary(labelled: int, unlabelled: int) -> tuple:
    return (labelled, "Primary"), (unlabelled, None)


def _plain(type_id: int) -> tuple:
    return ((type_id, None),)


LINKS: tuple = (
    Link("contacts", "companies", _primary(1, 279), _primary(2, 280), "Contact", "Id", "AccountId"),
    Link("deals", "companies", _primary(5, 341), _primary(6, 342), "Opportunity", "Id", "AccountId"),
    Link("deals", "contacts", _plain(3), _plain(4), "Opportunity", "Id", "ContactId"),
    Link("tickets", "companies", _primary(26, 339), _primary(25, 340), "Case", "Id", "AccountId"),
    Link("deals", "line_items", _plain(19), _plain(20), "OpportunityLineItem", "OpportunityId", "Id"),
    Link("quotes", "line_items", _plain(67), _plain(68), "QuoteLineItem", "QuoteId", "Id"),
    Link("quotes", "deals", _plain(64), _plain(63), "Quote", "Id", "OpportunityId"),
    Link("quotes", "companies", _plain(71), _plain(72), "Quote", "Id", "AccountId"),
    Link("notes", "companies", _plain(190), _plain(189), "Note", "Id", "Account__c"),
    Link("notes", "deals", _plain(214), _plain(213), "Note", "Id", "ParentId"),
    Link("calls", "companies", _plain(182), _plain(181), "Task", "Id", "AccountId"),
    Link("emails", "companies", _plain(186), _plain(185), "Task", "Id", "AccountId"),
    Link("meetings", "companies", _plain(188), _plain(187), "Event", "Id", "AccountId"),
    Link("calls", "deals", _plain(206), _plain(205), "Task", "Id", "WhatId"),
    Link("emails", "deals", _plain(210), _plain(209), "Task", "Id", "WhatId"),
    Link("meetings", "deals", _plain(212), _plain(211), "Event", "Id", "WhatId"),
    Link("companies", "companies", ((13, "Parent to child"),), ((14, "Child to parent"),), "Account", "ParentId",
         "Id"),
)
ENGAGEMENTS = {"notes": "NOTE", "calls": "CALL", "emails": "EMAIL", "meetings": "MEETING"}


# ------------------------------------------------------------------ the account, for one call
def _written(kind: str, value: Any) -> str | None:
    """A value as the product gives it: every one is text, or null."""
    if value is None or value == "":
        return None
    if kind == "bool":
        return "true" if value else "false"
    made = {"number": as_number, "date": as_day, "datetime": as_time}.get(kind, str)
    return made(value)


def _id_of(value: str | None) -> str | None:
    """The id here of what an id of the Salesforce door names: an owner id for an employee, else a record id."""
    if not value:
        return None
    obj, key = sf.from_sf(value)
    return ids.owner_id(key) if obj == "User" else ids.to_id(key)


class Portal:
    """The account as one call sees it. Records are made when first asked for, and nothing here changes one."""

    def __init__(self, org: Org):
        self.org = org
        self._records: dict[str, dict] = {}   # type name -> {id: Record}, in the order of ids as numbers
        self._links: dict[tuple, dict] = {}   # (from, to) -> {from id: {to id: [types]}}
        self._prices: dict | None = None

    # ----- who and what the account is
    def account(self) -> dict:
        return {**ACCOUNT, "additionalCurrencies": list(ACCOUNT["additionalCurrencies"])}

    def token(self) -> dict:
        return {"userId": ids.user_id(self.org.user_key), "hubId": PORTAL_ID, "appId": APP_ID, "scopes": list(SCOPES)}

    def owner(self) -> dict:
        key = self.org.user_key
        row = self.org.row("User", sf.to_sf("User", key))
        since, user = as_time(row["Start_Date__c"]), ids.user_id(key)
        out = {"id": ids.owner_id(key), "type": "PERSON", "firstName": row["FirstName"], "lastName": row["LastName"],
               "userId": user, "userIdIncludingInactive": user, "createdAt": since, "updatedAt": since,
               "archived": False}
        if row["Department_Key__c"]:
            out["teams"] = [{"id": ids.team_id(row["Department_Key__c"]), "name": row["Department"], "primary": True}]
        return out

    # ----- object types and properties
    def object_types(self) -> list[ObjectType]:
        return list(_SERVED)

    def type_name(self, name: str) -> str:
        """The plural name of the type a call names, whether or not the app has a scope for it, or refused."""
        asked = str(name).lower()
        found = _BY_NAME.get(asked)
        plural = found.name if found else _ELSEWHERE.get(asked)
        if plural is None:
            known = [t.name for t in _SERVED] + [n for n in ids.TYPE_IDS if n not in _BY_NAME]
            raise not_found(f"{shown(name) or 'An empty text'} is not an object type of this account."
                            f"{close_to(name, known)}")
        return plural

    def object_type(self, name: str, write: bool = False) -> ObjectType:
        """The type a call names, to read its records or to write them. Refused: no scope, or not an object type."""
        plural = self.type_name(name)
        found, scopes = _BY_NAME.get(plural), scopes_for(plural, write)
        if found is None or not set(scopes) & set(SCOPES):
            raise missing_scope(scopes)
        return found

    def prop(self, object_type: ObjectType, name: str) -> Prop:
        """A property of a type by its exact name, or refused with the names that are close."""
        found = object_type.props.get(name)
        if found is None:
            raise not_found(f"{object_type.name} has no property named {shown(name) or '(empty)'}."
                            f"{close_to(name, object_type.props)}")
        return found

    # ----- records
    def prices(self) -> dict:
        """The list price in force on the company's date, by the Salesforce-style id of the product."""
        if self._prices is None:
            self._prices = {}
            for row in self.org.rows("PricebookEntry"):
                if row["IsActive"]:
                    self._prices.setdefault(row["Product2Id"], row["UnitPrice"])
        return self._prices

    def _text(self, prop: Prop, obj: str, row: dict) -> str | None:
        if prop.read is not None:
            return _written(prop.kind, prop.read(self, obj, row))
        name = prop.fields.get(obj)
        if name is None:
            return None
        if _SCHEMA.sobject(obj).fields[name].type == "reference":
            return _id_of(row[name])
        return _written(prop.kind, row[name])

    def _record(self, t: ObjectType, obj: str, row: dict) -> Record:
        key = row["External_Id__c"]
        made = ids.to_id(key)
        created = row.get("CreatedDate")
        changed = row.get("LastModifiedDate") or created
        known = {"hs_object_id": made, t.created_name: _written("datetime", created),
                 t.modified_name: _written("datetime", changed)}
        values = {name: known[name] if prop.system else self._text(prop, obj, row) for name, prop in t.props.items()}
        return Record(made, key, t, values, known[t.created_name] or NEVER, known[t.modified_name] or NEVER, obj, row)

    def _of(self, t: ObjectType) -> dict:
        if t.name not in self._records:
            made = [self._record(t, obj, row) for obj in t.objects for row in self.org.rows(obj)
                    if t.only is None or t.only(row)]
            self._records[t.name] = {record.id: record for record in sorted(made, key=lambda r: int(r.id))}
        return self._records[t.name]

    def records(self, object_type: ObjectType) -> list[Record]:
        return list(self._of(object_type).values())

    def record(self, object_type: ObjectType, record_id) -> Record | None:
        """A record by its id, given as text or as a whole number, or None."""
        key = ids.to_key(record_id)
        return self._of(object_type).get(ids.to_id(key)) if key else None

    def shown(self, record: Record, names=None, history=None) -> dict:
        """The record as the API lays it out: names are the properties asked for, history those with their history."""
        t = record.object_type
        system = (t.created_name, t.modified_name, "hs_object_id")
        asked = {name for name in (*(names or t.defaults), *system) if name in t.props}
        out = {"id": record.id, "properties": {name: record.values[name] for name in sorted(asked)},
               "createdAt": record.created_at, "updatedAt": record.updated_at}
        if history:
            out["propertiesWithHistory"] = {name: self.history(record, name) for name in sorted(set(history))
                                            if name in t.props}
        return {**out, "archived": False}

    def history(self, record: Record, name: str) -> list[dict]:
        """What a property held, newest first. The company keeps a history of three things: the stage and the close
        date of a deal and the owner of an account. Every other property has one entry, its present value."""
        def entry(value: str | None, at: str, by: str | None = None) -> dict:
            out = {"value": value or "", "timestamp": at, "sourceType": CHANGED_IN}
            return {**out, "updatedByUserId": ids.user_id(by)} if is_employee(self.org.store, by) else out

        def when(value) -> str:
            return as_time(value) if value else NEVER

        def moves(field_name: str, text: Callable) -> list[dict]:
            """The value the first change took away, held from the start, then every change with who made it."""
            held = json.loads(record.row[field_name] or "[]")
            made = [entry(text(one["to"]), when(one["changed_on"]), one.get("changed_by")) for one in held]
            return [entry(text(held[0]["from"]), record.created_at), *made] if held else []

        where = (record.object_type.name, name)
        entries: list[dict] = []
        if where == ("deals", "dealstage"):
            entries = [entry(DEAL_STAGES.get(row["StageName"]), when(row["CreatedDate"]))
                       for row in self.org.rows("OpportunityHistory") if row["OpportunityId"] == record.row["Id"]]
        elif where == ("deals", "closedate"):
            entries = moves("Close_Date_History__c", lambda day: as_time(day) if day else None)
        elif where == ("companies", _OWNER):
            entries = moves("Owner_History__c", lambda key: _id_of(self.org.ref("User", key)))
        if entries:
            return entries[::-1]
        value = record.values[name]
        return [] if value is None else [entry(value, record.updated_at)]

    # ----- associations
    def _name_of(self, object_type) -> str:
        return object_type.name if isinstance(object_type, ObjectType) else self.object_type(object_type).name

    def _pair(self, one: str, two: str) -> dict:
        if (one, two) not in self._links:
            found: dict[str, dict] = {}
            for link in LINKS:
                for forward, types in ((True, link.there), (False, link.back)):
                    if (one, two) != ((link.one, link.two) if forward else (link.two, link.one)):
                        continue
                    known, others = self._of(_BY_NAME[link.one]), self._of(_BY_NAME[link.two])
                    for row in self.org.rows(link.obj):
                        ends = (_id_of(row[link.start]), _id_of(row[link.end]))
                        if ends[0] not in known or ends[1] not in others:
                            continue  # not about this pair: an email, or a note on an account and no deal
                        near, far = ends if forward else ends[::-1]
                        found.setdefault(near, {}).setdefault(far, []).extend(_types(types))
            self._links[(one, two)] = found
        return self._links[(one, two)]

    def associated(self, record: Record, to_type) -> list[tuple[str, list[dict]]]:
        """Every associated record of a type, by its id, with the types of the association, in the order of ids."""
        found = self._pair(record.object_type.name, self._name_of(to_type)).get(record.id, {})
        return [(far, [dict(one) for one in found[far]]) for far in sorted(found, key=int)]

    def labels(self, from_type, to_type) -> list[dict]:
        """The types an association from one object type to another can have here. [] for a pair that holds none."""
        one, two = self._name_of(from_type), self._name_of(to_type)
        return [made for link in LINKS
                for start, end, types in ((link.one, link.two, link.there), (link.two, link.one, link.back))
                if (start, end) == (one, two) for made in _types(types)]

    # ----- the older layout of an activity, and the custom objects
    def engagement(self, number) -> dict | None:
        """A note, a call, an email or a meeting by its number, or None."""
        record = next(filter(None, (self.record(_BY_NAME[name], number) for name in ENGAGEMENTS)), None)
        if record is None:
            return None
        values, owner = record.values, record.values[_OWNER]

        def linked(name: str) -> list[int]:
            return [int(far) for far, _ in self.associated(record, _BY_NAME[name])]

        return {"engagement": {"id": int(record.id), "portalId": PORTAL_ID, "active": True,
                               "createdAt": as_millis(record.created_at), "lastUpdated": as_millis(record.updated_at),
                               "ownerId": int(owner) if owner else None, "type": ENGAGEMENTS[record.object_type.name],
                               "timestamp": as_millis(values["hs_timestamp"] or NEVER)},
                "associations": {"contactIds": linked("contacts"), "companyIds": linked("companies"),
                                 "dealIds": linked("deals"), "ownerIds": []},
                "metadata": {"body": values["hs_note_body"] or ""} if record.object_type.name == "notes" else {}}

    def schemas(self) -> list[dict]:
        """The custom objects. objectType is cut out of fullyQualifiedName exactly as the product's tool does it."""
        return [{"objectTypeId": t.type_id, "objectType": qualified(t.name).split("_")[1], "name": t.name,
                 "labels": {"singular": t.labels[0], "plural": t.labels[1]}} for t in _SERVED if t.custom]


def _types(pairs: tuple) -> list[dict]:
    return [{"category": "HUBSPOT_DEFINED", "typeId": type_id, "label": label} for type_id, label in pairs]


def portal_for(call: Call) -> Portal:
    """The account of one call, as the user the address names."""
    return Portal(Org(call.store, call.today, acting(call)))
