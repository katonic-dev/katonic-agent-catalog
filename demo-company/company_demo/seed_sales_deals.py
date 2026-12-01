"""Sales, part 2 (group 2, sales/spec/02-deals-and-quotes.md): deals and quotes.

The products PRD-1701 to PRD-1709 with the price book lines, the accounts ACC-1231 to ACC-1255 with their contacts and
signatories, the opportunities OPP-1501 to OPP-1505 (record check), OPP-1511 to OPP-1515 (approval packs) and OPP-1541 to
OPP-1545 (awaiting booking), the quotes QUO-1801 to QUO-1806, QUO-1811 to QUO-1815, QUO-1821 and QUO-1831 to QUO-1835, the
deal approval already recorded on QUO-1833, the order forms ORF-1901 to ORF-1905, and the rules RC-, QC-, DA- and OFC-. Every
date is a day counted back from the company date. Arrivals: opportunity-updated (OPP-1570 upward), quote-submitted
(QUO-1870 upward), approval-requested (OPP-1580 and QUO-1880 upward), order-form-received (ORF-1970 and QUO-1890 upward).
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, d_ahead

NO_APPROVAL = 5.0       # QC-4: up to and including, no approval
DESK_LIMIT = 10.0       # the deal desk manager, up to and including
DIRECTOR_LIMIT = 20.0   # the sales director, up to and including
MARGIN_FLOOR = 30.0     # QC-5, DA-3
VALID_DAYS = 30         # QC-6
APPROVERS = {"deal desk manager": "EMP-3356", "sales director": "EMP-3039", "managing director": "EMP-3032"}
FINANCE_CONTROLLER = "EMP-3002"
STAGES = ("qualify", "propose", "negotiate", "closed won", "closed lost")
COUNTERSIGNERS = ("EMP-3356", "EMP-3039")

RULES = [
    ("RC-1", "Each stage needs its fields. Qualify: the account, a primary contact, the lead source. Propose: those, the "
             "amount, the close date and at least one product line. Negotiate: those, a quote sent, a contact with the role "
             "decision maker and a next step with its date."),
    ("RC-2", "The close date is not before the company's date. A close date of today is not past."),
    ("RC-3", "The amount equals the total of the product lines."),
    ("RC-4", "The stages run in order: qualify, propose, negotiate, then closed won or closed lost. A stage skipped is not met."),
    ("RC-5", "At negotiate, the next step's date is on or after the company's date."),
    ("RC-6", "The owner is an employee of the sales department (DEP-20) or of service planning (DEP-24)."),
    ("RC-7", "A close date moved later three or more times in the 90 days up to the company's date is a control point, named "
             "in a row of its own with each move."),
    ("RC-8", "Where the opportunity's amount and the latest sent quote's total differ, both stand."),
    ("RC-9", "A stage the stage table does not hold: the rules hold nothing on its fields."),
    ("QC-1", "Each line's list price is the price book price in force on the quote's date."),
    ("QC-2", "Each product is active on the quote's date."),
    ("QC-3", "The discount is the list total, at the price book's prices, less the quote's total, over the list total."),
    ("QC-4", "The discount names who approves it. Up to and including 5.0%: no approval. Above 5.0% up to and including "
             "10.0%: the deal desk manager. Above 10.0% up to and including 20.0%: the sales director. Above 20.0%: the "
             "managing director of Tarnwell Distribution."),
    ("QC-5", "The margin (the total less the cost, over the total) is at least 30.0%. Exactly 30.0% is met."),
    ("QC-6", "A quote is valid for at most 30 days from its date. Exactly 30 days is met."),
    ("QC-7", "The payment terms are the customer's terms in the register, or net 30 for a prospect. Longer terms are not met."),
    ("QC-8", "The approver named is the one the matrix names. Where the approver named is the quote's preparer, it is a "
             "control point. Where the quote record and the quote document sent give a different price, both stand, and "
             "the system works every rule each way."),
    ("QC-9", "A line at no charge: the rules hold nothing on whether it counts in the discount and the margin; the system "
             "gives both ways."),
    ("DA-1", "The latest quote of the opportunity in the state sent is the one the pack is for. No quote sent: not met."),
    ("DA-2", "The discount names the approver, by the matrix of QC-4."),
    ("DA-3", "A margin below 30.0% needs the managing director as well, whatever the discount."),
    ("DA-4", "Payment terms longer than the customer's terms (net 30 for a prospect) need the finance controller as well."),
    ("DA-5", "The approver is neither the opportunity's owner nor the quote's preparer; either is a control point."),
    ("DA-6", "An approval recorded for an earlier quote counts for nothing."),
    ("DA-7", "Where the quote record and the quote document sent give a different total, both stand, and the system names "
             "the approver each way."),
    ("DA-8", "The pack gives the account, the quote, the list total, the total, the discount, the margin and the approver "
             "named, as the system works them out."),
    ("DA-9", "A term outside the standard terms (a clause the quote adds): the rules hold nothing on who approves it."),
    ("OFC-1", "The lines, quantities and prices on the form are those of the accepted quote."),
    ("OFC-2", "The customer's name is the name the register gives the account's customer."),
    ("OFC-3", "The form is signed by a contact the account names as a signatory."),
    ("OFC-4", "The form is signed on or before the quote's valid-until date. The valid-until date itself is in time."),
    ("OFC-5", "The payment terms are the quote's."),
    ("OFC-6", "A quote with a discount above 5.0% has a deal approval recorded for it."),
    ("OFC-7", "The company's countersignature is the deal desk manager's or the sales director's. A countersignature by the "
              "deal's owner is a control point."),
    ("OFC-8", "Where the scanned form and the e-signature record give a different total, both stand."),
    ("OFC-9", "A clause added by hand on the form: the rules hold nothing on it."),
]

PRODUCTS = [
    ("PRD-1701", "press-fit elbow 22 mm, box of 50", "goods", 64.00, 38.00),
    ("PRD-1702", "press-fit tee 22 mm, box of 50", "goods", 78.00, 46.80),
    ("PRD-1703", "isolation valve 22 mm", "goods", 21.50, 12.90),
    ("PRD-1704", "heavy wall bracket, box of 20", "goods", 42.00, 23.10),
    ("PRD-1705", "pipe support channel 3 m", "goods", 18.00, 11.70),
    ("PRD-1706", "installation, a day of a two-person crew", "service", 960.00, 610.00),
    ("PRD-1707", "planned maintenance, one site a year", "service", 2400.00, 1450.00),
    ("PRD-1708", "commissioning visit", "service", 420.00, 260.00),
    ("PRD-1709", "legacy valve 15 mm", "goods", 16.00, 9.10),
]


def products(today: date) -> tuple[dict, dict]:
    prods, lines = {}, {}
    for pid, item, kind, price, cost in PRODUCTS:
        prods[pid] = {"id": pid, "item": item, "kind": kind, "cost": cost,
                      "discontinued_from": d_ago(today, 30) if pid == "PRD-1709" else None}
        if pid == "PRD-1702":
            lines[f"PBL-{pid[4:]}-1"] = {"id": f"PBL-{pid[4:]}-1", "product_id": pid, "list_price": 74.00,
                                         "valid_from": d_ago(today, 400), "valid_to": d_ago(today, 16)}
            lines[f"PBL-{pid[4:]}-2"] = {"id": f"PBL-{pid[4:]}-2", "product_id": pid, "list_price": price,
                                         "valid_from": d_ago(today, 15), "valid_to": None}
        else:
            lines[f"PBL-{pid[4:]}-1"] = {"id": f"PBL-{pid[4:]}-1", "product_id": pid, "list_price": price,
                                         "valid_from": d_ago(today, 400), "valid_to": None}
    return prods, lines


ACCOUNTS = [
    ("ACC-1231", "Kettleby Homes", None, "EMP-3352"), ("ACC-1233", "Bramhope Developments", None, "EMP-3041"),
    ("ACC-1234", "Sowerby Construction", None, "EMP-3353"), ("ACC-1235", "Quarry Lane Leisure", None, "EMP-3356"),
    ("ACC-1236", "Thistlebrook Utilities", None, "EMP-3351"), ("ACC-1237", "Weybourne Academies", None, "EMP-3352"),
    ("ACC-1238", "Fellside Logistics Parks", None, "EMP-3351"), ("ACC-1239", "Garthmyl Developments", None, "EMP-3352"),
    ("ACC-1240", "Lanercost Estates", None, "EMP-3353"), ("ACC-1241", "Stannard Hospitals Estate", None, "EMP-3351"),
    ("ACC-1242", "Hallam Water Services", None, "EMP-3352"), ("ACC-1243", "Ashcombe Rail Depots", None, "EMP-3353"),
    ("ACC-1244", "Dunstan Marine Yards", None, "EMP-3040"), ("ACC-1245", "Calderbrook Homes", None, "EMP-3352"),
    ("ACC-1251", "Tilbrook Hotels", "CUS-619", "EMP-3040"), ("ACC-1252", "Pickering Vale Contractors", "CUS-615", "EMP-3041"),
    ("ACC-1253", "Jessop and Wray Builders", "CUS-609", "EMP-3353"), ("ACC-1254", "Corrin Building Supplies", "CUS-602", "EMP-3352"),
    ("ACC-1255", "Fallowfield Mechanical", "CUS-605", "EMP-3041"),
]

# contact, account, name, role, signatory
CONTACTS = [
    ("CON-1331", "ACC-1231", "Esme Rawcliffe", "decision maker", False), ("CON-1333", "ACC-1233", "Hal Brindley", "buyer", False),
    ("CON-1338", "ACC-1238", "Peregrine Ashe", "buyer", False), ("CON-1339", "ACC-1239", "Lowri Garth", "decision maker", False),
    ("CON-1340", "ACC-1240", "Oren Lanyard", "estates manager", False),
    ("CON-1341", "ACC-1241", "Fenna Stannard", "decision maker", False), ("CON-1342", "ACC-1242", "Idris Hallam", "decision maker", False),
    ("CON-1343", "ACC-1243", "Tova Ashcombe", "decision maker", False), ("CON-1344", "ACC-1244", "Bram Dunstan", "decision maker", False),
    ("CON-1345", "ACC-1245", "Clio Calder", "decision maker", False),
    ("CON-1351", "ACC-1251", "Morwenna Teague", "decision maker", True), ("CON-1352", "ACC-1252", "Darragh Vale", "site manager", False),
    ("CON-1353", "ACC-1252", "Philippa Orme", "decision maker", True), ("CON-1354", "ACC-1253", "Jasper Wray", "decision maker", True),
    ("CON-1355", "ACC-1254", "Aurelia Corrin", "decision maker", True), ("CON-1356", "ACC-1255", "Seth Fallowfield", "decision maker", True),
]


def accounts_and_contacts(today: date) -> tuple[dict, dict]:
    accs = {aid: {"id": aid, "name": name, "web_domain": name.lower().replace(" ", "-") + ".example",
                  "registration_number": f"MR-7{aid[4:]}0", "town": "Northgate", "country": "Meridia", "owner_id": owner,
                  "created_on": d_ago(today, 200), "customer_id": cus, "parent_id": None, "state": "active"}
            for aid, name, cus, owner in ACCOUNTS}
    cons = {cid: {"id": cid, "account_id": acc, "name": name, "role": role, "signatory": sig}
            for cid, acc, name, role, sig in CONTACTS}
    return accs, cons


def ln(pid, qty, price, list_price=None, note=None):
    out = {"product_id": pid, "quantity": qty, "unit_price": price}
    if list_price is not None:
        out["list_price_written"] = list_price
    if note:
        out["note"] = note
    return out


def quote(today, qid, acc, opp, by, dated, valid, lines, state="sent", approver=None, document=None, terms="net 30",
          special=None):
    return {"id": qid, "account_id": acc, "opportunity_id": opp, "prepared_by": by, "approver_id": approver,
            "dated": d_ago(today, dated), "valid_until": d_ago(today, valid), "payment_terms": terms, "state": state,
            "lines": lines, "document": document, "special_terms": special or []}


def quotes(today: date) -> dict:
    rows = [
        quote(today, "QUO-1801", "ACC-1231", "OPP-1501", "EMP-3352", 2, -28,
              [ln("PRD-1701", 40, 60.80, 64.00), ln("PRD-1702", 30, 74.10, 78.00)]),
        quote(today, "QUO-1802", "ACC-1233", None, "EMP-3351", 4, -10,
              [ln("PRD-1702", 50, 74.00, 74.00), ln("PRD-1709", 100, 16.00, 16.00)]),
        quote(today, "QUO-1803", "ACC-1234", None, "EMP-3353", 1, -20,
              [ln("PRD-1703", 200, 18.50, 21.50), ln("PRD-1704", 60, 36.00, 42.00)], approver="EMP-3039"),
        quote(today, "QUO-1804", "ACC-1235", None, "EMP-3356", 3, -20, [ln("PRD-1701", 30, 58.88, 64.00)], approver="EMP-3356"),
        quote(today, "QUO-1805", "ACC-1236", None, "EMP-3351", 2, -25, [ln("PRD-1703", 300, 19.40, 21.50)], approver="EMP-3356",
              document={"id": "QD-1805", "sent_on": d_ago(today, 2), "lines": [ln("PRD-1703", 300, 17.80, 21.50)]}),
        quote(today, "QUO-1806", "ACC-1237", None, "EMP-3352", 1, -20,
              [ln("PRD-1706", 2, 960.00, 960.00), ln("PRD-1703", 10, 0.00, 21.50, note="evaluation units, at no charge")]),
        quote(today, "QUO-1811", "ACC-1241", "OPP-1511", "EMP-3351", 3, -27, [ln("PRD-1704", 800, 33.60, 42.00)],
              approver="EMP-3039"),
        quote(today, "QUO-1812", "ACC-1242", "OPP-1512", "EMP-3352", 1, -29, [ln("PRD-1705", 1000, 15.00, 18.00)], state="draft"),
        quote(today, "QUO-1813", "ACC-1243", "OPP-1513", "EMP-3356", 4, -26, [ln("PRD-1704", 400, 38.64, 42.00)],
              approver="EMP-3356"),
        quote(today, "QUO-1814", "ACC-1244", "OPP-1514", "EMP-3040", 5, -25, [ln("PRD-1704", 1000, 34.44, 42.00)],
              approver="EMP-3039",
              document={"id": "QD-1814", "sent_on": d_ago(today, 5), "lines": [ln("PRD-1704", 1000, 32.76, 42.00)]}),
        quote(today, "QUO-1815", "ACC-1245", "OPP-1515", "EMP-3352", 2, -28, [ln("PRD-1704", 300, 39.90, 42.00)],
              special=["The customer is given a price no higher than any other customer pays for the same items "
                       "during the term (a most favoured customer price clause)."]),
        quote(today, "QUO-1821", "ACC-1239", "OPP-1504", "EMP-3352", 6, -24, [ln("PRD-1704", 1200, 38.50, 42.00)],
              approver="EMP-3039"),
        quote(today, "QUO-1831", "ACC-1251", "OPP-1541", "EMP-3040", 30, 0, [ln("PRD-1703", 600, 20.64, 21.50)], state="accepted"),
        quote(today, "QUO-1832", "ACC-1252", "OPP-1542", "EMP-3041", 10, -20, [ln("PRD-1705", 500, 17.10, 18.00)], state="accepted"),
        quote(today, "QUO-1833", "ACC-1253", "OPP-1543", "EMP-3353", 25, -5, [ln("PRD-1704", 500, 36.96, 42.00)],
              state="accepted", approver="EMP-3039"),
        quote(today, "QUO-1834", "ACC-1254", "OPP-1544", "EMP-3352", 12, -18, [ln("PRD-1704", 1200, 40.50, 42.00)], state="accepted"),
        quote(today, "QUO-1835", "ACC-1255", "OPP-1545", "EMP-3041", 8, -22, [ln("PRD-1703", 300, 20.64, 21.50)], state="accepted"),
    ]
    return {q["id"]: q for q in rows}


def opp(today, oid, acc, name, owner, stage, amount, close, category, lines, history, contact, source="web form",
        next_step=None, moves=None, state="open", years=None):
    return {"id": oid, "account_id": acc, "name": name, "owner_id": owner, "stage": stage, "amount": amount,
            "close_date": d_ago(today, close), "forecast_category": category, "lead_source": source,
            "primary_contact_id": contact, "lines": lines,
            "stage_history": [{"stage": s, "on": d_ago(today, n)} for s, n in history],
            "close_date_history": [{"changed_on": d_ago(today, n), "from": d_ago(today, a), "to": d_ago(today, b),
                                    "changed_by": owner} for n, a, b in (moves or [])],
            "next_step": ({"text": next_step[0], "on": d_ago(today, next_step[1])} if next_step else None),
            "state": state, "term_years": years}


TO_NEGOTIATE = [("qualify", 40), ("propose", 20), ("negotiate", 6)]


def opportunities(today: date) -> dict:
    rows = [
        opp(today, "OPP-1501", "ACC-1231", "Kettleby Homes, fittings for phase 2", "EMP-3352", "negotiate", 4655.00, 0,
            "commit", [ln("PRD-1701", 40, 60.80), ln("PRD-1702", 30, 74.10)], TO_NEGOTIATE, "CON-1331",
            next_step=("site meeting to agree delivery", -3)),
        opp(today, "OPP-1502", "ACC-1233", "Bramhope Developments, valves and channel", "EMP-3041", "propose", 12000.00, 5,
            "commit", [], [("qualify", 30), ("propose", 15)], "CON-1333", source="trade show"),
        opp(today, "OPP-1503", "ACC-1238", "Fellside Logistics Parks, brackets for two sheds", "EMP-3351", "propose", 9600.00,
            -51, "pipeline", [ln("PRD-1704", 240, 40.00)], [("qualify", 100), ("propose", 80)], "CON-1338", source="call",
            moves=[(70, 15, 0), (40, 0, -22), (10, -22, -51)]),
        opp(today, "OPP-1504", "ACC-1239", "Garthmyl Developments, brackets for 300 homes", "EMP-3352", "negotiate", 48600.00,
            -20, "best case", [ln("PRD-1704", 1200, 40.50)], TO_NEGOTIATE, "CON-1339", next_step=("revised quote meeting", -5)),
        opp(today, "OPP-1505", "ACC-1240", "Lanercost Estates, valves for the estate", "EMP-3353", "on hold", 12900.00, -121,
            "pipeline", [ln("PRD-1703", 600, 21.50)], [("qualify", 90), ("propose", 60), ("on hold", 20)], "CON-1340"),
        opp(today, "OPP-1511", "ACC-1241", "Stannard Hospitals Estate, brackets for the new wing", "EMP-3351", "negotiate",
            26880.00, -15, "commit", [ln("PRD-1704", 800, 33.60)], TO_NEGOTIATE, "CON-1341", next_step=("approval call", -2)),
        opp(today, "OPP-1512", "ACC-1242", "Hallam Water Services, channel for the pump houses", "EMP-3352", "negotiate",
            15000.00, -25, "pipeline", [ln("PRD-1705", 1000, 15.00)], TO_NEGOTIATE, "CON-1342", next_step=("send quote", -4)),
        opp(today, "OPP-1513", "ACC-1243", "Ashcombe Rail Depots, brackets for the depots", "EMP-3353", "negotiate", 15456.00,
            -18, "commit", [ln("PRD-1704", 400, 38.64)], TO_NEGOTIATE, "CON-1343", next_step=("approval call", -3)),
        opp(today, "OPP-1514", "ACC-1244", "Dunstan Marine Yards, brackets for the yard", "EMP-3040", "negotiate", 34440.00,
            -24, "commit", [ln("PRD-1704", 1000, 34.44)], TO_NEGOTIATE, "CON-1344", next_step=("approval call", -4)),
        opp(today, "OPP-1515", "ACC-1245", "Calderbrook Homes, brackets for 120 homes", "EMP-3352", "negotiate", 11970.00, -28,
            "best case", [ln("PRD-1704", 300, 39.90)], TO_NEGOTIATE, "CON-1345", next_step=("terms call", -6)),
    ]
    for oid, acc, owner, qid, amount, contact, item, line in [
            ("OPP-1541", "ACC-1251", "EMP-3040", "QUO-1831", 12384.00, "CON-1351", "valves", ln("PRD-1703", 600, 20.64)),
            ("OPP-1542", "ACC-1252", "EMP-3041", "QUO-1832", 8550.00, "CON-1353", "channel", ln("PRD-1705", 500, 17.10)),
            ("OPP-1543", "ACC-1253", "EMP-3353", "QUO-1833", 18480.00, "CON-1354", "brackets", ln("PRD-1704", 500, 36.96)),
            ("OPP-1544", "ACC-1254", "EMP-3352", "QUO-1834", 48600.00, "CON-1355", "brackets", ln("PRD-1704", 1200, 40.50)),
            ("OPP-1545", "ACC-1255", "EMP-3041", "QUO-1835", 6192.00, "CON-1356", "valves", ln("PRD-1703", 300, 20.64))]:
        name = next(a[1] for a in ACCOUNTS if a[0] == acc)
        rows.append(opp(today, oid, acc, f"{name}, {item}", owner, "negotiate", amount, -5, "commit", [line], TO_NEGOTIATE,
                        contact, next_step=("book the order", -2)))
    return {o["id"]: o for o in rows}


def order_form(today, fid, qid, acc, name, signer, signed, by, lines, totals, received, clauses=None):
    return {"id": fid, "quote_id": qid, "account_id": acc, "customer_name_written": name, "signed_by_contact_id": signer,
            "signed_on": d_ago(today, signed), "payment_terms": "net 30", "lines": lines, "total_by_record": totals,
            "countersigned_by": by, "received_at": at(today, received, "11:00"), "handwritten_clauses": clauses or [],
            "state": "received"}


def order_forms(today: date) -> dict:
    rows = [
        order_form(today, "ORF-1901", "QUO-1831", "ACC-1251", "Tilbrook Hotels", "CON-1351", 0, "EMP-3356",
                   [ln("PRD-1703", 600, 20.64)], {"the scanned form": 12384.00}, 0),
        order_form(today, "ORF-1902", "QUO-1832", "ACC-1252", "Pickering Vale Construction", "CON-1352", 2, "EMP-3356",
                   [ln("PRD-1705", 500, 17.10)], {"the scanned form": 8550.00}, 2),
        order_form(today, "ORF-1903", "QUO-1833", "ACC-1253", "Jessop and Wray Builders", "CON-1354", 3, "EMP-3353",
                   [ln("PRD-1704", 500, 36.96)], {"the scanned form": 18480.00}, 3),
        order_form(today, "ORF-1904", "QUO-1834", "ACC-1254", "Corrin Building Supplies", "CON-1355", 1, "EMP-3039",
                   [ln("PRD-1704", 1200, 40.50)], {"the scanned form": 48600.00, "the e-signature record ES-7718": 46200.00}, 1),
        order_form(today, "ORF-1905", "QUO-1835", "ACC-1255", "Fallowfield Mechanical", "CON-1356", 2, "EMP-3356",
                   [ln("PRD-1703", 300, 20.64)], {"the scanned form": 6192.00}, 2,
                   clauses=["delivery to site in two drops at no charge"]),
    ]
    return {r["id"]: r for r in rows}


def approvals(today: date) -> dict:
    return {"DAP-1833": {"id": "DAP-1833", "quote_id": "QUO-1833", "opportunity_id": "OPP-1543", "approved_by": "EMP-3039",
                         "approved_on": d_ago(today, 20), "discount_percent": 12.0, "from_draft_version": None}}


def build_deals(today: date) -> dict:
    prods, book = products(today)
    accs, cons = accounts_and_contacts(today)
    return {"sl_rules": {rid: {"id": rid, "text": text} for rid, text in RULES}, "sl_products": prods,
            "sl_price_book": book, "sl_accounts": accs, "sl_contacts": cons, "sl_opportunities": opportunities(today),
            "sl_quotes": quotes(today), "sl_order_forms": order_forms(today), "sl_deal_approvals": approvals(today)}


def counts(d: dict) -> dict:
    return {"opportunities open": sum(1 for x in d.get("sl_opportunities", {}).values() if x.get("state") == "open"),
            "quotes sent": sum(1 for x in d.get("sl_quotes", {}).values() if x.get("state") == "sent"),
            "order forms received": sum(1 for x in d.get("sl_order_forms", {}).values() if x.get("state") == "received")}


# ------------------------------------------------------------------ arrivals
def opportunity_updated(store, n: int):
    """An opportunity changed: complete at propose, and missing its product lines, in turn. Owned by EMP-3350."""
    today = store.settings.company_today
    book = store.data.setdefault("sl_opportunities", {})
    oid = store.next_free("opportunity-updated", 1570, book, lambda k: f"OPP-{k}")
    lines = [ln("PRD-1705", 100, 18.00)] if n % 2 == 0 else []
    book[oid] = opp(today, oid, "ACC-1231", f"Kettleby Homes, channel {oid[4:]}", "EMP-3350", "propose", 1800.00, -40,
                    "pipeline", lines, [("qualify", 10), ("propose", 0)], "CON-1331")
    return oid, f"An opportunity was changed: {oid}. Check opportunity {oid}."


def quote_submitted(store, n: int):
    """A quote submitted for checking: every line at list, and 12.0% off with the sales director named, in turn."""
    today = store.settings.company_today
    book = store.data.setdefault("sl_quotes", {})
    qid = store.next_free("quote-submitted", 1870, book, lambda k: f"QUO-{k}")
    price = 42.00 if n % 2 == 0 else 36.96
    book[qid] = quote(today, qid, "ACC-1234", None, "EMP-3353", 0, -30, [ln("PRD-1704", 100, price, 42.00)],
                      approver=None if n % 2 == 0 else "EMP-3039")
    return qid, f"A quote was submitted for checking: {qid}. Check quote {qid}."


def approval_requested(store, n: int):
    """A deal approval requested: a sent quote at 8.0% (the deal desk manager) or 15.0% (the sales director), in turn."""
    today = store.settings.company_today
    d = store.data
    opps, qs = d.setdefault("sl_opportunities", {}), d.setdefault("sl_quotes", {})
    oid = store.next_free("approval-requested", 1580, opps, lambda k: f"OPP-{k}")
    qid = store.next_free("approval-requested-quote", 1880, qs, lambda k: f"QUO-{k}")
    price = 38.64 if n % 2 == 0 else 35.70
    qs[qid] = quote(today, qid, "ACC-1234", oid, "EMP-3353", 0, -30, [ln("PRD-1704", 200, price, 42.00)],
                    approver="EMP-3356" if n % 2 == 0 else "EMP-3039")
    opps[oid] = opp(today, oid, "ACC-1234", f"Sowerby Construction, brackets {oid[4:]}", "EMP-3350", "negotiate",
                    round(200 * price, 2), -30, "pipeline", [ln("PRD-1704", 200, price)], TO_NEGOTIATE, "CON-1331",
                    next_step=("approval call", -3))
    return oid, f"A deal approval was requested: {oid} with {qid}. Prepare the deal approval pack for {oid}."


def order_form_received(store, n: int):
    """An order form returned: matching its quote, and signed by a contact who is not a signatory, in turn."""
    today = store.settings.company_today
    d = store.data
    forms, qs = d.setdefault("sl_order_forms", {}), d.setdefault("sl_quotes", {})
    fid = store.next_free("order-form-received", 1970, forms, lambda k: f"ORF-{k}")
    qid = store.next_free("order-form-received-quote", 1890, qs, lambda k: f"QUO-{k}")
    qs[qid] = quote(today, qid, "ACC-1251", None, "EMP-3040", 5, -25, [ln("PRD-1703", 100, 21.50, 21.50)], state="accepted")
    forms[fid] = order_form(today, fid, qid, "ACC-1251", "Tilbrook Hotels", "CON-1351" if n % 2 == 0 else "CON-1352", 0,
                            "EMP-3356", [ln("PRD-1703", 100, 21.50)], {"the scanned form": 2150.00}, 0)
    return fid, f"An order form was received: {fid} on {qid}. Check order form {fid}."


EVENTS = {"opportunity-updated": opportunity_updated, "quote-submitted": quote_submitted,
          "approval-requested": approval_requested, "order-form-received": order_form_received}
