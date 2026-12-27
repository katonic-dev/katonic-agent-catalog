"""Seed of the customs system: import declarations (DEC-) with their document sets (DOC-), the certificates of origin, the
operator's simulated tariff and import tax, the customs rules CU-1 to CU-9 and the document rules DR-1 to DR-6. The free zone
stock (seed_customs_freezone) and the customer service guide (seed_customs_guide) are joined here.

Every value of a declaration or a document is kept as printed: a blank stays blank ("" for a word, None for a figure).
Every date is built from the operator date.
"""

from __future__ import annotations

import copy
import json
from datetime import date

from . import seed_customs_freezone as freezone
from . import seed_customs_guide as guide
from . import seed_customs_holds as holds
from .seed_common import NEVER_HELD, at
from .seed_registry import container_number

BROKER_TEAM = "the operator's customs broker team"
IMPORT_TAX_RATE = 10  # per cent of the declared customs value plus the duty
CU2_TOLERANCE = "0.5"   # per cent of the worked-out customs value
CU5_TOLERANCE = "2.0"   # per cent of the declared gross weight
DR6_TOLERANCE = "2.0"   # per cent of the packing list's gross weight
CERTIFICATE_MONTHS = 12

# heading: description, general rate %, preference rate % for goods of Ostrenia (None: none), restricted, permit office
TARIFF = {
    "TH-A110": ("frozen fish fillets", 8, 0, False, None),
    "TH-B220": ("knitted cotton shirts", 12, 4, False, None),
    "TH-D440": ("agricultural pesticides", 6, None, True, "the Meridia plant health office"),
    "TH-F660": ("ceramic floor tiles", 10, 5, False, None),
    "TH-H880": ("laptop computers", 0, None, False, None),
    "TH-K120": ("olive oil in bottles", 7, 2, False, None),
}
PREFERENCE_COUNTRY = "Ostrenia"
PREFERENCE_NAME = "the Meridia and Ostrenia trade preference"

DATA_ELEMENTS = [
    # field of the declaration, the element as the customs authority's list names it
    ("importer_id", "importer"), ("consignor_id", "consignor"), ("country_of_origin", "country of origin"),
    ("description", "description of goods"), ("packages", "number of packages"), ("quantity", "quantity with its unit"),
    ("gross_weight_kg", "gross weight"), ("invoice", "invoice number with its currency and total"),
    ("terms_of_sale", "terms of sale"), ("transport_document_reference", "transport document reference"),
    ("customs_value_declared", "declared customs value"),
]

CUSTOMS_RULES = [
    ("CU-1", "The declaration holds every data element on the customs authority's list: importer, consignor, country of origin, "
             "description of goods, number of packages, quantity with its unit, gross weight, invoice number with its currency "
             "and total, terms of sale, transport document reference, declared customs value. An element blank on the "
             "declaration is an error. A blank is never filled from another document, even where that document prints the value."),
    ("CU-2", "The customs value is the invoice total plus the freight plus the insurance, worked out by the system. A declared "
             "value that differs from it by at most 0.5 per cent of the worked-out value meets the rule; exactly 0.5 per cent "
             "meets it. A larger difference, either way, is an error."),
    ("CU-3", "A tariff heading is declared. A blank heading is a warning: the broker team classifies the goods. The check never "
             "changes, chooses or suggests a heading, and copies the declared heading as printed."),
    ("CU-4", "The package count, the quantity and the gross weight on the declaration are the packing list's. Any difference is "
             "an error."),
    ("CU-5", "The package count and the gross weight on the declaration are compared with the issued transport document. The "
             "package count is the same, and the gross weight differs by at most 2.0 per cent of the declared gross weight; "
             "exactly 2.0 per cent meets the rule. A larger difference: the two records disagree, both stand. A draft, pending "
             "or approved transport document is not compared. Where no issued transport document is held, the rule is a warning."),
    ("CU-6", "A preference rate is supported when a certificate of origin is held, names the same country as the declaration by "
             "the country list, and is in date on the date the declaration was drafted: from its issue date to the same date 12 "
             "months on, both included. A certificate not held or out of date is a warning, and the system gives the duty and "
             "tax at both rates."),
    ("CU-7", "A restricted heading needs an import permit held and in date on the date drafted. No permit, or one out of date, "
             "is an error."),
    ("CU-8", "The duty is the declared customs value times the rate that applies; the import tax is 10 per cent of the declared "
             "customs value plus the duty. Both are worked out by the system, to the cent."),
    ("CU-9", "A heading the tariff does not hold: the rules are silent. The duty, the import tax and whether the goods are "
             "restricted cannot be told. Nothing is guessed."),
]

DOCUMENT_RULES = [
    ("DR-1", "The invoice, the packing list and the issued transport document are compared. A transport document with any other "
             "status is not compared; a difference on a draft is a note to the shipper. Where no issued transport document is "
             "held, its fields are not compared and the review says so."),
    ("DR-2", "Values are copied as printed. A field blank on one document stays blank, and is never filled from another; a field "
             "blank where another document prints it is a finding."),
    ("DR-3", "Consignee, marks and numbers, and description are the same words on each document that prints them, after the "
             "system normalises case, spacing and punctuation only. Any other difference is a discrepancy. Whether two different "
             "wordings mean the same company or goods is not settled by the review."),
    ("DR-4", "A container number is four letters, six digits and a check digit. The system works out the check digit from the "
             "first ten characters; a printed check digit that differs fails. The same container numbers stand on each document "
             "that prints them."),
    ("DR-5", "The package count is the same on each document."),
    ("DR-6", "The gross weight on the invoice and on the issued transport document differs from the packing list's by at most "
             "2.0 per cent of the packing list's weight; exactly 2.0 per cent meets the rule. A larger difference is a discrepancy."),
]
TRANSPORT_DOCUMENT_STATUSES = ["draft", "pending approval", "approved", "issued", "surrendered", "void"]

PARTY_NAMES = {
    "PTY-1150": "Quellmoor Seafoods", "PTY-1151": "Pellbury Agri Supplies", "PTY-1152": "Brannock Tile Supply",
    "PTY-1153": "Fenwold Interiors", "PTY-1154": "Corrow Cycles", "PTY-1155": "Tamsin Hollow Trading",
    "PTY-1156": "Marrable Kitchenware", "PTY-1157": "Larchmere Foods", "PTY-1158": "Sorrel Quay Hardware",
    "PTY-1159": "Veldane Cold Store Trading", "PTY-1160": "Wrenlow Garments", "PTY-1161": "Ambrel Electronics",
    "PTY-1162": "Olvessa Foods", "PTY-1163": "Coldwater Fisheries of Ostrenia", "PTY-1164": "Calvaro Crop Care",
    "PTY-1165": "Tessaro Tileworks", "PTY-1166": "Ostrenia Kiln Works", "PTY-1167": "Belmark Frameworks",
    "PTY-1168": "Dravin Export House", "PTY-1169": "Kessick Metalworks",
}
FOB = "free on board at the port of loading"


def ilvu(serial: str) -> str:
    return container_number("ILVU", serial)


def day(today: date, n: int) -> str:
    return at(today, n, "00:00")[:10]


# ------------------------------------------------------------------ document sets
def doc_set(today, sid, *, consignee, consignor, goods, packages, kind, quantity, unit, gross, net, invoice_no, total,
            serials, carrier, bill_ref, shipped_day, marks, origin, terms=FOB, invoiced_day=40, declaration_id=None,
            bill_status="issued", seal_base=440100) -> dict:
    """A document set whose three documents agree. A case then changes the fields it is about."""
    boxes = [ilvu(s) for s in serials]
    seals = {b: f"SL {seal_base + i * 7}" for i, b in enumerate(boxes)}
    name = PARTY_NAMES.get(consignee, consignee)
    invoice = {"number": invoice_no, "issued_on": day(today, invoiced_day), "seller": PARTY_NAMES.get(consignor, consignor),
               "consignee": name, "marks": marks, "description": goods, "packages": {"count": packages, "kind": kind},
               "quantity": {"value": quantity, "unit": unit}, "gross_weight_kg": gross, "currency": "USD", "total": total,
               "terms_of_sale": terms, "country_of_origin": origin}
    packing = {"consignee": name, "marks": marks, "description": goods, "packages": {"count": packages, "kind": kind},
               "quantity": {"value": quantity, "unit": unit}, "gross_weight_kg": gross, "net_weight_kg": net,
               "containers": list(boxes), "seals": dict(seals), "notify_party": name}
    bill = {"reference": bill_ref, "kind": "bill of lading", "carrier_id": carrier, "status": bill_status,
            "shipped_on_board": day(today, shipped_day) if bill_status in ("issued", "surrendered") else None,
            "consignee": name, "notify_party": name, "marks": marks, "description": goods,
            "packages": {"count": packages, "kind": kind}, "gross_weight_kg": gross, "containers": list(boxes),
            "seals": dict(seals), "remark": ""}
    return {"id": sid, "declaration_id": declaration_id, "consignee_id": consignee, "consignor_id": consignor,
            "received_on": day(today, max(shipped_day - 2, 0)), "invoice": invoice, "packing_list": packing,
            "transport_documents": [bill]}


def declaration(today, did, *, docs: dict, drafted_day, heading, value, freight, insurance, state="drafted",
                preference=None, certificate=None, permit=None, dangerous=None, filed_day=None) -> dict:
    """A declaration as the broker team drafted it from its document set: every field taken from the documents, as printed.
    A case then changes the fields it is about."""
    inv, pl = docs["invoice"], docs["packing_list"]
    issued = [t for t in docs["transport_documents"] if t["status"] == "issued"]
    ref = (issued or docs["transport_documents"])[0]["reference"]
    return {"id": did, "state": state, "declarant": BROKER_TEAM, "importer_id": docs["consignee_id"],
            "consignor_id": docs["consignor_id"], "country_of_origin": inv["country_of_origin"], "description": inv["description"],
            "tariff_heading": heading, "packages": dict(pl["packages"]), "quantity": dict(pl["quantity"]),
            "gross_weight_kg": pl["gross_weight_kg"], "net_weight_kg": pl["net_weight_kg"],
            "invoice": {"number": inv["number"], "currency": inv["currency"], "total": inv["total"]},
            "freight": freight, "insurance": insurance, "terms_of_sale": inv["terms_of_sale"],
            "transport_document_reference": ref, "customs_value_declared": value, "procedure": "home use",
            "preference_claimed": preference is not None, "preference_rate_claimed": preference,
            "certificate_of_origin": certificate, "import_permit": permit, "dangerous_goods": dangerous,
            "drafted_on": day(today, drafted_day), "filed_on": day(today, filed_day) if filed_day is not None else None,
            "document_set_id": docs["id"]}


def certificate(today, number, country, goods, issued_day) -> dict:
    issued = day(today, issued_day)
    return {"number": number, "kind": "certificate of origin", "country": country, "goods": goods, "issued_on": issued,
            "last_day": add_months(issued, CERTIFICATE_MONTHS)}


def add_months(iso: str, months: int) -> str:
    """The same date the given number of months on; a day the month does not have falls on its last day."""
    d = date.fromisoformat(iso[:10])
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    for dd in (d.day, 30, 29, 28):
        try:
            return date(y, m, min(d.day, dd)).isoformat()
        except ValueError:
            continue
    return date(y, m, 28).isoformat()


def case_sets(today: date) -> tuple[dict, dict, dict]:
    sets, decs, certs = {}, {}, {}
    # DEC-6101: everything met, two limits that must not fire, two spellings of Ostrenia
    s = doc_set(today, "DOC-6211", consignee="PTY-1150", consignor="PTY-1163", goods="frozen fish fillets", packages=1200,
                kind="cartons", quantity=24000, unit="kg", gross=24600, net=24000, invoice_no="CFO-2026-1184", total=48000.0,
                serials=["620105", "620106"], carrier="PTY-1102", bill_ref="SRS-B-44120", shipped_day=19,
                marks="QSF/CFO/1-1200", origin="Republic of Ostrenia", declaration_id="DEC-6101")
    s["transport_documents"][0]["gross_weight_kg"] = 24850
    sets[s["id"]] = s
    decs["DEC-6101"] = declaration(today, "DEC-6101", docs=s, drafted_day=0, heading="TH-A110", value=50250.0, freight=1600.0,
                                   insurance=400.0, preference=0, certificate="OC-44821")
    decs["DEC-6101"]["country_of_origin"] = "Ostrenia"
    certs["OC-44821"] = certificate(today, "OC-44821", "Ostrenia", "frozen fish fillets", 60)
    # DEC-6102: dangerous goods, a blank never filled, the value out, quantity out, restricted without a permit
    s = doc_set(today, "DOC-6212", consignee="PTY-1151", consignor="PTY-1164", goods="agricultural pesticides", packages=150,
                kind="drums", quantity=28500, unit="litres", gross=33600, net=30600, invoice_no="CCC-88213", total=36500.0,
                serials=["620189"], carrier="PTY-1104", bill_ref="TCL-B-71904", shipped_day=16, marks="PAS/CCC/1-150",
                origin="Calvaro", terms="delivered to the buyer's premises", declaration_id="DEC-6102")
    sets[s["id"]] = s
    d = declaration(today, "DEC-6102", docs=s, drafted_day=0, heading="TH-D440", value=36500.0, freight=2100.0, insurance=300.0,
                    dangerous={"goods": "agricultural pesticides", "class": "K3", "container": ilvu("620189")})
    d["terms_of_sale"] = ""
    d["quantity"] = {"value": 30000, "unit": "litres"}
    decs["DEC-6102"] = d
    # DEC-6103: heading blank; the issued bill gives another weight; the draft bill is not compared
    s = doc_set(today, "DOC-6213", consignee="PTY-1152", consignor="PTY-1165", goods="ceramic floor tiles", packages=640,
                kind="cartons", quantity=2400, unit="square metres", gross=18200, net=17600, invoice_no="TTW-5530",
                total=22000.0, serials=["620107"], carrier="PTY-1102", bill_ref="SRS-B-44187", shipped_day=14,
                marks="BTS/TTW/1-640", origin="Calvaro", declaration_id="DEC-6103")
    issued = s["transport_documents"][0]
    issued["gross_weight_kg"] = 19300
    draft = {**copy.deepcopy(issued), "reference": "SRS-D-44187", "status": "draft", "shipped_on_board": None,
             "gross_weight_kg": 18200, "remark": "the shipper's draft for approval"}
    s["transport_documents"] = [draft, issued]
    sets[s["id"]] = s
    d = declaration(today, "DEC-6103", docs=s, drafted_day=0, heading="", value=24000.0, freight=1800.0, insurance=200.0)
    decs["DEC-6103"] = d
    # DEC-6104: the weight exactly on the limit; the certificate out of date on the date drafted
    s = doc_set(today, "DOC-6214", consignee="PTY-1153", consignor="PTY-1166", goods="ceramic floor tiles", packages=800,
                kind="cartons", quantity=3000, unit="square metres", gross=22500, net=21800, invoice_no="OKW-2026-0412",
                total=30400.0, serials=["620108", "620109"], carrier="PTY-1104", bill_ref="TCL-B-71822", shipped_day=18,
                marks="FWI/OKW/1-800", origin="Ostrenia", declaration_id="DEC-6104")
    s["transport_documents"][0]["gross_weight_kg"] = 22950
    sets[s["id"]] = s
    decs["DEC-6104"] = declaration(today, "DEC-6104", docs=s, drafted_day=3, heading="TH-F660", value=32000.0, freight=1450.0,
                                   insurance=150.0, preference=5, certificate="OC-39107")
    certs["OC-39107"] = certificate(today, "OC-39107", "Ostrenia", "ceramic floor tiles", 410)
    # DEC-6105: a heading the tariff does not hold
    s = doc_set(today, "DOC-6215", consignee="PTY-1154", consignor="PTY-1167", goods="carbon bicycle frames", packages=300,
                kind="cartons", quantity=300, unit="pieces", gross=2700, net=2250, invoice_no="BMF-7781", total=18000.0,
                serials=["620110"], carrier="PTY-1102", bill_ref="SRS-B-44203", shipped_day=15, marks="CCY/BMF/1-300",
                origin="Belmark", declaration_id="DEC-6105")
    sets[s["id"]] = s
    decs["DEC-6105"] = declaration(today, "DEC-6105", docs=s, drafted_day=3, heading="TH-G770", value=19000.0, freight=900.0,
                                   insurance=100.0)
    return sets, decs, certs


def review_sets(today: date) -> dict:
    """DOC-6201 to DOC-6204, the cases of Shipment Document Discrepancy Review, and DOC-6216 and DOC-6217."""
    out = {}
    s = doc_set(today, "DOC-6201", consignee="PTY-1155", consignor="PTY-1168", goods="porcelain dinner sets", packages=420,
                kind="cartons", quantity=420, unit="sets", gross=9800, net=9100, invoice_no="DEH-3307", total=25200.0,
                serials=["620101", "620112"], carrier="PTY-1104", bill_ref="TCL-B-71950", shipped_day=12, marks="THT/DRV/1-420",
                origin="Belmark")
    s["transport_documents"][0]["gross_weight_kg"] = 9950
    out[s["id"]] = s
    s = doc_set(today, "DOC-6202", consignee="PTY-1156", consignor="PTY-1169", goods="stainless steel kitchen sinks",
                packages=560, kind="cartons", quantity=560, unit="pieces", gross=12500, net=11800, invoice_no="KMW-1902",
                total=39200.0, serials=["620123", "620134"], carrier="PTY-1102", bill_ref="SRS-B-44231", shipped_day=11,
                marks="MKW/KM/1-560", origin="Ostrenia")
    s["invoice"]["marks"] = ""
    bill = s["transport_documents"][0]
    bill["containers"] = ["ILVU 620123 5", ilvu("620134")]
    bill["seals"] = {"ILVU 620123 5": s["packing_list"]["seals"][ilvu("620123")],
                     ilvu("620134"): s["packing_list"]["seals"][ilvu("620134")]}
    bill.update({"packages": {"count": 556, "kind": "cartons"}, "gross_weight_kg": 12750, "description": "steel sinks"})
    out[s["id"]] = s
    s = doc_set(today, "DOC-6203", consignee="PTY-1157", consignor="PTY-1168", goods="tinned tomatoes", packages=310,
                kind="cartons", quantity=7440, unit="tins", gross=7900, net=7300, invoice_no="DEH-3341", total=9300.0,
                serials=["620145"], carrier="PTY-1104", bill_ref="TCL-D-72011", shipped_day=6, marks="LMF/DRV/1-310",
                origin="Belmark", bill_status="draft")
    s["transport_documents"][0].update({"gross_weight_kg": 8300, "remark": "the shipper's draft for approval"})
    out[s["id"]] = s
    s = doc_set(today, "DOC-6204", consignee="PTY-1158", consignor="PTY-1169", goods="galvanised steel hinges", packages=480,
                kind="cartons", quantity=96000, unit="pieces", gross=15400, net=14900, invoice_no="KMW-1931", total=21600.0,
                serials=["620156", "620167"], carrier="PTY-1102", bill_ref="SRS-B-44266", shipped_day=10, marks="SQH/KM/1-480",
                origin="Ostrenia", seal_base=448120)
    issued = s["transport_documents"][0]
    issued["seals"] = {**issued["seals"], ilvu("620156"): "SL 448210"}
    draft = {**copy.deepcopy(issued), "reference": "SRS-D-44266", "status": "draft", "shipped_on_board": None,
             "consignee": "Sorrel Quay Hardwear", "seals": dict(s["packing_list"]["seals"]),
             "remark": "an earlier draft, superseded by the issued bill"}
    s["transport_documents"] = [draft, issued]
    out[s["id"]] = s
    s = doc_set(freezone.stock_day(today), "DOC-6216", consignee="PTY-1168", consignor="PTY-1160", goods="knitted cotton shirts", packages=100,
                kind="cartons", quantity=2400, unit="pieces", gross=1300, net=1150, invoice_no="WRG-X-0218", total=14400.0,
                serials=["620113"], carrier="PTY-1104", bill_ref="TCL-B-71688", shipped_day=14, marks="DEH/WRG/1-100",
                origin="Ostrenia", invoiced_day=18)
    s["purpose"] = "re-export from the Northgate Free Zone (proof of export of FZM-6304)"
    out[s["id"]] = s
    s = doc_set(today, "DOC-6217", consignee="PTY-1157", consignor="PTY-1169", goods="cast iron cookware", packages=260,
                kind="cartons", quantity=1560, unit="pieces", gross=6200, net=5800, invoice_no="KMW-1955", total=17160.0,
                serials=["620114"], carrier="PTY-1102", bill_ref="SRS-B-44290", shipped_day=9, marks="LMF/KM/1-260",
                origin="Ostrenia")
    out[s["id"]] = s
    return out


# The filed declarations for home use out of the free zone: (declaration, document set, container serial,
# depositor, consignor, goods, heading, cartons, quantity, unit, gross kg, invoice total, freight, insurance, drafted day,
# filed day), the days counted back from the free zone's stock day. DEC-6111 to DEC-6113 are November's exits, DEC-6114 to DEC-6119 October's.
FILED = [
    ("DEC-6111", "DOC-6221", "620190", "PTY-1159", "PTY-1163", "frozen fish fillets", "TH-A110", 300, 6000, "kg", 6150, 12000.0, 0.0, 0.0, 13, 12),
    ("DEC-6112", "DOC-6222", "620191", "PTY-1160", "PTY-1166", "knitted cotton shirts", "TH-B220", 200, 4800, "pieces", 2600, 28800.0, 0.0, 0.0, 21, 20),
    ("DEC-6113", "DOC-6223", "620192", "PTY-1153", "PTY-1166", "ceramic floor tiles", "TH-F660", 200, 750, "square metres", 5620, 7600.0, 0.0, 0.0, 19, 18),
    ("DEC-6114", "DOC-6224", "620193", "PTY-1159", "PTY-1163", "frozen fish fillets", "TH-A110", 150, 3000, "kg", 3075, 6000.0, 0.0, 0.0, 61, 60),
    ("DEC-6115", "DOC-6225", "620194", "PTY-1159", "PTY-1163", "frozen fish fillets", "TH-A110", 100, 2000, "kg", 2050, 4000.0, 0.0, 0.0, 46, 45),
    ("DEC-6116", "DOC-6226", "620195", "PTY-1160", "PTY-1166", "knitted cotton shirts", "TH-B220", 120, 2880, "pieces", 1560, 17280.0, 0.0, 0.0, 56, 55),
    ("DEC-6117", "DOC-6227", "620196", "PTY-1160", "PTY-1166", "knitted cotton shirts", "TH-B220", 80, 1920, "pieces", 1040, 11520.0, 0.0, 0.0, 41, 40),
    ("DEC-6118", "DOC-6228", "620197", "PTY-1153", "PTY-1166", "ceramic floor tiles", "TH-F660", 160, 600, "square metres", 4500, 6080.0, 0.0, 0.0, 51, 50),
    ("DEC-6119", "DOC-6229", "620198", "PTY-1162", "PTY-1169", "olive oil in bottles", "TH-K120", 90, 1080, "bottles", 1170, 3240.0, 0.0, 0.0, 36, 35),
]


def filed_sets(today: date) -> tuple[dict, dict]:
    today = freezone.stock_day(today)
    sets, decs = {}, {}
    for (did, sid, serial, importer, consignor, goods, heading, cartons, qty, unit, gross, total, freight, insurance,
         drafted, filed) in FILED:
        s = doc_set(today, sid, consignee=importer, consignor=consignor, goods=goods, packages=cartons, kind="cartons",
                    quantity=qty, unit=unit, gross=gross, net=round(gross * 0.95), invoice_no=f"INV-{did[4:]}", total=total,
                    serials=[serial], carrier="PTY-1104", bill_ref=f"TCL-B-7{did[4:]}", shipped_day=drafted + 30,
                    marks=f"{importer[4:]}/{did[4:]}/1-{cartons}", origin="Ostrenia", invoiced_day=drafted + 2,
                    declaration_id=did)
        s["purpose"] = "goods taken into the Northgate Free Zone and declared for home use on their exit"
        sets[sid] = s
        decs[did] = declaration(today, did, docs=s, drafted_day=drafted, heading=heading, value=total + freight + insurance,
                                freight=freight, insurance=insurance, state="filed", filed_day=filed)
        decs[did]["free_zone_exit"] = True
    return sets, decs


def build_customs(today: date) -> dict:
    sets, decs, certs = case_sets(today)
    more_sets, more_decs = filed_sets(today)
    sets.update(review_sets(today))
    sets.update(more_sets)
    decs.update(more_decs)
    data = {
        "cu_declarations": dict(sorted(decs.items())),
        "cu_document_sets": dict(sorted(sets.items())),
        "cu_certificates": certs,
        "cu_permits": {},
        "cu_tariff": {h: {"heading": h, "description": t[0], "general_rate": t[1], "preference_rate_ostrenia": t[2],
                          "restricted": t[3], "permit_from": t[4]} for h, t in TARIFF.items()},
        "cu_customs_rules": {rid: {"id": rid, "text": text} for rid, text in CUSTOMS_RULES},
        "cu_document_rules": {rid: {"id": rid, "text": text} for rid, text in DOCUMENT_RULES},
        **freezone.build_freezone(today),
        **guide.build_guide(today),
        **holds.build_holds(today),
    }
    return json.loads(json.dumps(data))  # no record shares an object with another


def counts(d: dict) -> dict:
    return {"import declarations drafted": sum(1 for x in d.get("cu_declarations", {}).values() if x.get("state") == "drafted"),
            "document sets": len(d.get("cu_document_sets", {})),
            "free zone stock movements": len(d.get("cu_stock_movements", {})),
            "sections of the customer service guide": len(d.get("cu_guide", {}))}


# ------------------------------------------------------------------ arrivals
DECLARATION_TEMPLATES = [
    # importer, consignor, goods, heading, origin, packages, quantity, unit, gross, total, freight, insurance, carrier
    ("PTY-1150", "PTY-1163", "frozen fish fillets", "TH-A110", "Ostrenia", 900, 18000, "kg", 18450, 36000.0, 1200.0, 300.0, "PTY-1102"),
    ("PTY-1156", "PTY-1169", "stainless steel kitchen sinks", "", "Ostrenia", 400, 400, "pieces", 9000, 28000.0, 900.0, 100.0, "PTY-1104"),
    ("PTY-1152", "PTY-1165", "ceramic floor tiles", "TH-F660", "Calvaro", 500, 1875, "square metres", 14200, 17500.0, 1300.0, 200.0, "PTY-1102"),
]
SET_TEMPLATES = [
    # consignee, consignor, goods, packages, gross, the bill's gross, carrier, bill status
    ("PTY-1155", "PTY-1168", "porcelain dinner sets", 300, 7000, 7000, "PTY-1104", "issued"),
    ("PTY-1158", "PTY-1169", "galvanised steel hinges", 360, 11500, 11900, "PTY-1102", "issued"),
    ("PTY-1157", "PTY-1168", "tinned tomatoes", 250, 6400, 6400, "PTY-1104", "draft"),
]


def _serial(store) -> str:
    taken = {c for s in store.data.get("cu_document_sets", {}).values() for t in s.get("transport_documents", [])
             for c in t.get("containers", [])}
    taken |= {c for s in store.data.get("cu_document_sets", {}).values() for c in s.get("packing_list", {}).get("containers", [])}
    return store.next_free("customs-container", 620201, {c[5:11] for c in taken}, lambda k: f"{k:06d}")


def declaration_drafted(store, n: int):
    today = store.settings.port_today
    decs = store.data.setdefault("cu_declarations", {})
    sets = store.data.setdefault("cu_document_sets", {})
    importer, consignor, goods, heading, origin, pk, qty, unit, gross, total, freight, ins, carrier = \
        DECLARATION_TEMPLATES[n % len(DECLARATION_TEMPLATES)]
    did = store.next_free("declaration", 6170, {*decs, *NEVER_HELD}, lambda k: f"DEC-{k}")
    sid = store.next_free("declaration-set", 6270, {*sets, *NEVER_HELD}, lambda k: f"DOC-{k}")
    serial = _serial(store)
    s = doc_set(today, sid, consignee=importer, consignor=consignor, goods=goods, packages=pk, kind="cartons", quantity=qty,
                unit=unit, gross=gross, net=round(gross * 0.95), invoice_no=f"INV-{did[4:]}", total=total, serials=[serial],
                carrier=carrier, bill_ref=f"{'SRS' if carrier == 'PTY-1102' else 'TCL'}-B-{did[4:]}9", shipped_day=12,
                marks=f"{importer[4:]}/{consignor[4:]}/1-{pk}", origin=origin, invoiced_day=20, declaration_id=did)
    sets[sid] = s
    decs[did] = declaration(today, did, docs=s, drafted_day=0, heading=heading, value=total + freight + ins, freight=freight,
                            insurance=ins)
    return did, (f"The broker team drafted import declaration {did} for {PARTY_NAMES[importer]} ({importer}), with document set "
                 f"{sid}. Check import declaration {did}.")


def document_set_complete(store, n: int):
    today = store.settings.port_today
    sets = store.data.setdefault("cu_document_sets", {})
    consignee, consignor, goods, pk, gross, bill_gross, carrier, status = SET_TEMPLATES[n % len(SET_TEMPLATES)]
    sid = store.next_free("document-set", 6280, {*sets, *NEVER_HELD}, lambda k: f"DOC-{k}")
    serial = _serial(store)
    s = doc_set(today, sid, consignee=consignee, consignor=consignor, goods=goods, packages=pk, kind="cartons", quantity=pk,
                unit="pieces", gross=gross, net=round(gross * 0.94), invoice_no=f"INV-{sid[4:]}", total=float(pk * 40),
                serials=[serial], carrier=carrier, bill_ref=f"{'SRS' if carrier == 'PTY-1102' else 'TCL'}-"
                                                         f"{'B' if status == 'issued' else 'D'}-{sid[4:]}8",
                shipped_day=8, marks=f"{consignee[4:]}/{consignor[4:]}/1-{pk}", origin="Ostrenia" if consignor == "PTY-1169"
                else "Belmark", invoiced_day=15, bill_status=status)
    s["transport_documents"][0]["gross_weight_kg"] = bill_gross
    sets[sid] = s
    return sid, (f"Document set {sid} for {PARTY_NAMES[consignee]} ({consignee}) is complete: an invoice, a packing list and a "
                 f"transport document are held. Review document set {sid}.")


EVENTS = {"declaration-drafted": declaration_drafted, "document-set-complete": document_set_complete,
          **freezone.EVENTS}

