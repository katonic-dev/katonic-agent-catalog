"""Payables, part 6: the incoming tax invoices TXI-66xx with their lines, the vendors' sales tax registrations TRG-<vendor
number>, and the tax invoice rules TX-1 to TX-6 (Tax Invoice Check).

A tax invoice holds the vendor, the vendor's invoice number and date, the entity, the registration number printed on it
(or none), and each line with what it is, its net, the tax rate printed and the tax charged. A registration record holds
what the payables system knows of a vendor's sales tax registration in Meridia: registered with its number, or not
registered. A vendor with no record has no registration on file.

Cases: TXI-6601 (every line right, a zero-rated line with no tax), TXI-6602 (a registered vendor charges no tax on a
standard-rated line: missing tax), TXI-6603 (a vendor not registered charges tax: wrong tax), TXI-6605 (no registration on
file for the vendor: cannot tell). TXI-6699 is not held.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

TX_RULES = [
    ("TX-1", "A vendor registered for sales tax in Meridia charges tax at 12% on each standard-rated line, worked out on the "
             "line's net and rounded to the cent."),
    ("TX-2", "A zero-rated line, such as carriage on goods sent out of Meridia, carries tax at 0%."),
    ("TX-3", "A vendor not registered for sales tax in Meridia charges no tax. A tax line on its invoice is wrong."),
    ("TX-4", "The tax on an invoice is the tax of its lines added up."),
    ("TX-5", "A line whose tax is not the tax TX-1 to TX-3 give goes back to the vendor for a corrected tax invoice."),
    ("TX-6", "Where the payables system holds no sales tax registration for the vendor, the tax cannot be told."),
]

# vendor -> (registered, number)
REGISTRATIONS = {"VEN-501": (True, "MTR-501882"), "VEN-513": (True, "MTR-513410"), "VEN-525": (False, None)}

# id, vendor, vendor invoice number, days before the company date, entity, number printed,
# lines: (description, zero-rated, net, rate printed, tax charged)
INVOICES = [
    ("TXI-6601", "VEN-501", "BSS-90412", 8, "ENT-1", "MTR-501882", [
        ("steel sheet, 2 mm", False, 2400.00, 12.0, 288.00),
        ("carriage on goods sent to Ostrenia", True, 300.00, 0.0, 0.00),
    ]),
    ("TXI-6602", "VEN-513", "YL-77031", 6, "ENT-1", "MTR-513410", [
        ("hydraulic oil drums", False, 1850.00, 0.0, 0.00),
        ("grease cartridges", False, 400.00, 12.0, 48.00),
    ]),
    ("TXI-6603", "VEN-525", "HOS-5521", 5, "ENT-3", None, [
        ("printer paper and toner", False, 600.00, 12.0, 72.00),
    ]),
    ("TXI-6605", "VEN-537", "WS-30318", 4, "ENT-3", "MTR-537006", [
        ("installation spares kit", False, 1320.00, 12.0, 158.40),
    ]),
]


def build_tax(today: date) -> dict:
    regs = {f"TRG-{v[4:]}": {"id": f"TRG-{v[4:]}", "vendor_id": v, "registered_in_meridia": reg, "registration_number": num}
            for v, (reg, num) in REGISTRATIONS.items()}
    out = {}
    for tid, ven, number, days, ent, printed, lines in INVOICES:
        rec_lines = [{"line": n, "description": desc, "zero_rated": zero, "net": net, "rate_printed": rate,
                      "tax_charged": tax} for n, (desc, zero, net, rate, tax) in enumerate(lines, start=1)]
        out[tid] = {"id": tid, "vendor_id": ven, "vendor_invoice_number": number, "invoice_date": d_ago(today, days),
                    "entity_id": ent, "registration_number_printed": printed, "lines": rec_lines,
                    "net": round(sum(x[2] for x in lines), 2), "tax": round(sum(x[4] for x in lines), 2),
                    "gross": round(sum(x[2] + x[4] for x in lines), 2)}
    return {"ap_tax_invoices": out, "ap_tax_registrations": regs}
