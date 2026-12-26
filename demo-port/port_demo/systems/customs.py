"""Customs: import declarations with their documents and certificates, the operator's simulated tariff, import tax and country
list, and the customs rules CU-1 to CU-9 (Import Declaration Check). The other parts register on the same app: the document
sets and the document rules DR-1 to DR-6 (customs_documents), the free zone stock with FZ-1 to FZ-9 (customs_freezone), and
the customer service guide CG-1 to CG-40 (customs_guide).

For a declaration the system works out each required data element held or blank, the customs value (invoice total plus
freight plus insurance) against the declared value, the heading's row in the tariff, the package count, quantity and gross
weight against the packing list and the issued transport document, the origin on each document by the country list, whether
a certificate of origin is in date on the date drafted, whether a restricted heading has a permit, and the duty and import
tax. The check is saved as a draft. The customs broker supervisor's filing is the one change here: it rests on a saved check and
on the same measures. Nothing changes a heading, amends a declaration or releases anything.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_customs import (BROKER_TEAM, CU2_TOLERANCE, CU5_TOLERANCE, DATA_ELEMENTS, IMPORT_TAX_RATE, PREFERENCE_COUNTRY,
                            PREFERENCE_NAME, add_months)
from ..seed_authority import BROKER_SUPERVISOR
from ..seed_registry import named, party_of
from . import customs_documents, customs_freezone, customs_guide, customs_holds, decisions
from .customs_shared import (cents, country_by_the_list, date_text, dec, is_blank, n, pct_text, per_cent, rate_text, usd,
                             within)
from .terminal_shared import DraftModel, clean_proposal, flat, join, looked_for, measure, plural, received_only, standings_sentence, visible, words

KEY = "customs"
TITLE = "Customs"
LINE = ("Import declarations with their documents, the tariff and origin rules, free zone stock, and the customer service "
        "guide.")

DRAFTS = {"check_drafts": "declaration_checks"}
MARK = Literal["safety point", "met", "error", "warning", "disagree", "rules silent", "does not apply", "worked out"]
READY = "for the customs broker supervisor, ready to file"
ERRORS = "back to the broker team, errors to correct"
DISAGREE = "for the customs broker supervisor, the records disagree"
WARNINGS = "for the customs broker supervisor, warnings to weigh"
SILENT = "for the customs broker supervisor, the rules are silent"
PROPOSAL = Literal["for the customs broker supervisor, ready to file", "back to the broker team, errors to correct",
                   "for the customs broker supervisor, the records disagree",
                   "for the customs broker supervisor, warnings to weigh",
                   "for the customs broker supervisor, the rules are silent"]
NOT_FILED = "Nothing was filed."


class CheckRow(DraftModel):
    check: str = Field(..., min_length=1, description=(
        "The check, in a few words: dangerous goods, data elements, customs value, tariff heading, packing list, issued "
        "transport document, origin and preference, import permit, duty and import tax. Never a hyphen."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the figures as the system gave them. Where nothing was found, say so in "
        "plain words, for example: no import permit held."))
    rule: str = Field("-", description="The customs rule, CU-1 to CU-9. A hyphen when there is none, as for the dangerous "
                                       "goods row.")
    mark: MARK = Field(..., description="One of: safety point, met, error, warning, disagree, rules silent, does not apply, "
                                        "worked out.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class DeclarationCheck(DraftModel):
    rows: list[CheckRow] = Field(..., min_length=1, description=(
        "One row for each check: the dangerous goods first where the declaration names them, then CU-1 to CU-9 as they apply."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the customs broker supervisor, the rules are silent (a heading the tariff does not hold); "
        "back to the broker team, errors to correct; for the customs broker supervisor, the records disagree; for the customs "
        "broker supervisor, warnings to weigh; for the customs broker supervisor, ready to file. Send the words without the "
        "word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the customs broker supervisor. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class Filing(decisions.DecisionModel):
    filed_by: str = decisions.staff_field(BROKER_SUPERVISOR)
    draft_version: int | None = decisions.version_field()
    rate_basis: Literal["general", "preference"] | None = Field(None, description=(
        "The rate the declaration is filed at: general or preference. Needed where the check works the duty out at both, a "
        "preference claimed and not supported (CU-6). Elsewhere one rate applies: leave it empty."))
    grounds: str = Field("", description="Why it is filed although the check gives a warning. Needed with any warning. May be "
                                         "left empty where the check gives none.")
    note: str = decisions.note_field()

    @field_validator("rate_basis", mode="before")
    @classmethod
    def _blank_is_none_given(cls, value):
        return None if isinstance(value, str) and not visible(value) else value


# where the value of each data element stands on the other documents: (document, how to read it)
ELSEWHERE = {
    "country_of_origin": ("the invoice", lambda s: s.get("invoice", {}).get("country_of_origin")),
    "description": ("the invoice", lambda s: s.get("invoice", {}).get("description")),
    "terms_of_sale": ("the invoice", lambda s: s.get("invoice", {}).get("terms_of_sale")),
    "gross_weight_kg": ("the packing list", lambda s: s.get("packing_list", {}).get("gross_weight_kg")),
    "packages": ("the packing list", lambda s: s.get("packing_list", {}).get("packages")),
    "quantity": ("the packing list", lambda s: s.get("packing_list", {}).get("quantity")),
}


def printed(value) -> str:
    if is_blank(value):
        return "blank"
    if isinstance(value, dict) and "count" in value:
        return f"{n(value['count'])} {value.get('kind', '')}".strip()
    if isinstance(value, dict) and "unit" in value:
        return f"{n(value['value'])} {value.get('unit', '')}".strip()
    if isinstance(value, dict) and "number" in value:
        return f"{value['number']}, {value.get('currency')} {cents(value.get('total') or 0):,.2f}"
    if isinstance(value, float):
        return usd(value)
    if isinstance(value, int):
        return n(value)
    return str(value)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The customs system of the simulated port and logistics operator. It holds the import declarations its customs broker "
        "team drafts and files, each with its document set (the commercial invoice, the packing list and each transport "
        "document with its status), the certificates of origin and import permits, the operator's own simulated tariff with "
        "its general and preference rates and restricted headings, the import tax, the simulated country list and the customs "
        "rules CU-1 to CU-9; the document sets with the document rules DR-1 to DR-6; the free zone stock of the Northgate Free "
        "Zone Bonded Warehouse (WHS-41) with its stock lines, movements, count calendar and the stock rules FZ-1 to FZ-9; and "
        "the customer service guide, forty numbered sections CG-1 to CG-40. It reads the fixed register and the terminal's "
        "dangerous goods class table, and changes neither. The system does the sums: every customs value, difference, per cent, "
        "duty, tax, weight and balance is a figure it returns. Saves are drafts. A text that "
        "cannot be written as UTF-8 is refused with 422. Two operations are changes, each made in the name "
        "of a member of staff: the filing of a declaration, and the decision on a recorded loss in the free zone. Nothing here "
        "changes a heading, amends a declaration, corrects a document, changes a counted balance or sends anything."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.port_today.isoformat()

    dec_p = Path(..., description="The declaration's id, for example DEC-6101.")

    def declaration_or_404(declaration_id: str) -> dict:
        x = d().get("cu_declarations", {}).get(declaration_id.strip().upper())
        if x is None:
            raise not_found("import declaration", declaration_id.strip().upper(),
                            "The customs system holds no import declaration with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return x

    def tariff_row(heading: str | None) -> dict | None:
        return d().get("cu_tariff", {}).get(str(heading or "").strip().upper()) if heading else None

    def duty_and_tax(value: float, rate) -> dict:
        duty = cents(dec(value) * dec(rate) / 100)
        tax = cents((dec(value) + dec(duty)) * IMPORT_TAX_RATE / 100)
        return {"rate": rate, "duty": duty, "import_tax": tax, "duty_written_out": usd(duty), "import_tax_written_out": usd(tax),
                "sentence": f"At {rate_text(rate)}: duty {usd(duty)} and import tax {usd(tax)} ({IMPORT_TAX_RATE}% of "
                            f"{usd(value)} plus the duty)."}

    # ------------------------------------------------------------ the check
    def check_of(x: dict) -> dict:
        s = d().get("cu_document_sets", {}).get(x.get("document_set_id") or "", {})
        inv, pl = s.get("invoice") or {}, s.get("packing_list") or {}
        tds = s.get("transport_documents", [])
        issued = [t for t in tds if t.get("status") == "issued"]
        others = [t for t in tds if t.get("status") != "issued"]
        cert = d().get("cu_certificates", {}).get(x.get("certificate_of_origin") or "")
        permit = d().get("cu_permits", {}).get(x.get("import_permit") or "")
        drafted = x.get("drafted_on")
        rows: list[dict] = []
        silent_row = None

        # dangerous goods: a row of its own, first
        dg = x.get("dangerous_goods")
        if dg:
            covers = d().get("tm_class_table", {}).get(dg.get("class"), {}).get("covers")
            cls = f"class {dg.get('class')}" + (f" {covers}" if covers else "")
            box = dg.get("container") or "no container held"
            rows.append(measure("-", "safety point", f"{dg.get('goods')}, {cls}, {box}. The check does not check the dangerous "
                                                     "goods declaration: that is the dangerous goods officer's work.",
                                "the declaration", item="dangerous goods", goods=dg.get("goods"), dg_class=dg.get("class"),
                                container=dg.get("container")))

        # CU-1 data elements
        elements = []
        for field, label in DATA_ELEMENTS:
            value = x.get(field)
            elements.append({"element": label, "field": field, "held": not is_blank(value), "as_printed": printed(value)})
        blanks = [e for e in elements if not e["held"]]
        if blanks:
            parts = []
            for e in blanks:
                where = ELSEWHERE.get(e["field"])
                other = where[1](s) if where else None
                parts.append(f"{e['element']} is blank on the declaration" +
                             (f"; {where[0]} prints \"{printed(other)}\", which is not copied in" if other and not is_blank(other)
                              else ""))
            rows.append(measure("CU-1", "error", "; ".join(parts) + ". A blank is never filled from another document.",
                                "the declaration", item="data elements", blank=[e["element"] for e in blanks]))
        else:
            rows.append(measure("CU-1", "met", f"Every one of the {len(elements)} data elements is held on the declaration.",
                                "the declaration", item="data elements", blank=[]))

        # CU-2 customs value
        total, freight, ins = (x.get("invoice") or {}).get("total"), x.get("freight"), x.get("insurance")
        declared = x.get("customs_value_declared")
        value = None
        if None not in (total, freight, ins, declared):
            worked = cents(dec(total) + dec(freight) + dec(ins))
            diff = cents(dec(declared) - dec(worked))
            p = per_cent(diff, worked)
            ok = within(diff, worked, CU2_TOLERANCE)
            value = {"invoice_total": total, "freight": freight, "insurance": ins, "worked_out": worked, "declared": declared,
                     "difference_usd": abs(diff), "declared_less_worked_out": diff, "difference_per_cent": p,
                     "tolerance_per_cent": float(CU2_TOLERANCE), "within_tolerance": ok}
            on_limit = ok and diff and dec(abs(diff)) * 100 == dec(worked) * dec(CU2_TOLERANCE)
            sentence = (f"Invoice total {usd(total)} plus freight {usd(freight)} plus insurance {usd(ins)}: {usd(worked)} "
                        f"worked out; {usd(declared)} declared; difference {usd(abs(diff))}, {pct_text(p)} of the worked-out "
                        f"value, " + ("met on the limit of 0.5 per cent." if on_limit else
                                      "within 0.5 per cent, met." if ok else "more than 0.5 per cent, an error."))
            value["sentence"] = sentence
            rows.append(measure("CU-2", "met" if ok else "error", sentence, "the declaration and the invoice",
                                item="customs value", **{k: v for k, v in value.items() if k != "sentence"}))
        else:
            rows.append(measure("CU-2", "error", "The customs value cannot be worked out: the invoice total, the freight, the "
                                                 "insurance or the declared value is blank.", "the declaration",
                                item="customs value"))

        # CU-3 and CU-9 the heading
        heading = str(x.get("tariff_heading") or "").strip()
        row = tariff_row(heading)
        if not heading:
            tariff = {"heading_as_printed": "", "held": None, "row": None,
                      "sentence": "No tariff heading is declared."}
            rows.append(measure("CU-3", "warning", "No tariff heading is declared: the broker team classifies the goods. Duty, "
                                                   "import tax and whether the goods are restricted cannot be told until a "
                                                   "heading is declared. The check names no heading.", "the declaration",
                                item="tariff heading"))
        elif row is None:
            tariff = {"heading_as_printed": heading, "held": False, "row": None,
                      "sentence": f"the tariff holds no heading {heading}"}
            rows.append(measure("CU-3", "met", f"Heading {heading} is declared and copied as printed; it is not changed.",
                                "the declaration", item="tariff heading"))
            silent_row = measure("CU-9", "rules silent", f"The tariff holds no heading {heading}: the rules are silent. The "
                                                         "duty, the import tax and whether a permit is needed cannot be told. "
                                                         "Nothing is guessed.", "the tariff", item="heading not in the tariff")
        else:
            tariff = {"heading_as_printed": heading, "held": True, "row": row,
                      "sentence": f"Heading {heading} is held in the tariff: {row['description']}, general rate "
                                  f"{rate_text(row['general_rate'])}, preference rate for goods of {PREFERENCE_COUNTRY} "
                                  f"{rate_text(row['preference_rate_ostrenia'])}, restricted "
                                  f"{'yes' if row['restricted'] else 'no'}."}
            rows.append(measure("CU-3", "met", f"Heading {heading} is declared, copied as printed, and held in the tariff "
                                               f"({row['description']}).", "the declaration and the tariff",
                                item="tariff heading"))

        # CU-4 the packing list
        pairs = [("package count", x.get("packages"), pl.get("packages")), ("quantity", x.get("quantity"), pl.get("quantity")),
                 ("gross weight", x.get("gross_weight_kg"), pl.get("gross_weight_kg"))]
        against_pl = []
        for what, mine, theirs in pairs:
            same = (mine == theirs) if not isinstance(mine, dict) else (
                mine.get("count", mine.get("value")) == (theirs or {}).get("count", (theirs or {}).get("value"))
                and flat(mine.get("kind", mine.get("unit"))) == flat((theirs or {}).get("kind", (theirs or {}).get("unit"))))
            unit = " kg" if what == "gross weight" else ""
            against_pl.append({"what": what, "declaration": printed(mine) + (unit if not is_blank(mine) else ""),
                               "packing_list": printed(theirs) + (unit if not is_blank(theirs) else ""), "same": same})
        if not pl:
            rows.append(measure("CU-4", "error", "No packing list is held in the document set: the package count, quantity and "
                                                 "gross weight cannot be compared.", "the document set", item="packing list"))
        else:
            diffs = [c for c in against_pl if not c["same"]]
            rows.append(measure("CU-4", "error" if diffs else "met",
                                ("; ".join(f"{c['what']}: the declaration gives {c['declaration']}, the packing list "
                                           f"{c['packing_list']}" for c in diffs) + "." if diffs else
                                 "Package count, quantity and gross weight are the packing list's: "
                                 + "; ".join(f"{c['what']} {c['declaration']}" for c in against_pl) + "."),
                                "the declaration and the packing list", item="packing list", comparisons=against_pl))

        # CU-5 the issued transport document
        against_td = []
        for t in issued:
            gw, mine = t.get("gross_weight_kg"), x.get("gross_weight_kg")
            diff = None if None in (gw, mine) else gw - mine
            p = per_cent(diff, mine) if diff is not None else None
            ok_w = diff is not None and within(diff, mine, CU5_TOLERANCE)
            same_pk = (t.get("packages") or {}).get("count") == (x.get("packages") or {}).get("count")
            on_limit = ok_w and diff and dec(abs(diff)) * 100 == dec(mine) * dec(CU5_TOLERANCE)
            against_td.append({"reference": t.get("reference"), "carrier": named(d(), t.get("carrier_id")),
                               "packages_declaration": (x.get("packages") or {}).get("count"),
                               "packages_transport_document": (t.get("packages") or {}).get("count"), "packages_same": same_pk,
                               "gross_weight_declaration_kg": mine, "gross_weight_transport_document_kg": gw,
                               "weight_difference_kg": abs(diff) if diff is not None else None, "weight_difference_per_cent": p,
                               "tolerance_per_cent": float(CU5_TOLERANCE), "within_tolerance": ok_w and same_pk,
                               "on_the_limit": bool(on_limit)})
        not_compared = [f"the {t.get('status')} bill {t.get('reference')} ({n(t.get('gross_weight_kg'))} kg) is not compared"
                        for t in others]
        if not issued:
            td_sentence = ("No issued transport document is held, so the package count and gross weight are not compared with "
                           "one" + (f"; {'; '.join(not_compared)}" if not_compared else "") + ".")
            rows.append(measure("CU-5", "warning", td_sentence, "the document set", item="issued transport document"))
        else:
            for c in against_td:
                pk = (f"packages the same, {n(c['packages_declaration'])}" if c["packages_same"] else
                      f"packages differ: the declaration gives {n(c['packages_declaration'])}, the issued bill "
                      f"{n(c['packages_transport_document'])}")
                w = (f"gross weight: the declaration gives {n(c['gross_weight_declaration_kg'])} kg"
                     + (" and the packing list gives the same" if pl.get("gross_weight_kg") == c["gross_weight_declaration_kg"]
                        else "") + f", the issued bill {n(c['gross_weight_transport_document_kg'])} kg, "
                     + (f"{n(c['weight_difference_kg'])} kg, {pct_text(c['weight_difference_per_cent'])} of the declared weight"
                        if c["weight_difference_kg"] else "the same"))
                ok = c["within_tolerance"]
                verdict = ("met on the limit of 2.0 per cent" if ok and c["on_the_limit"] else "within 2.0 per cent, met" if ok
                           else "the two records disagree; both stand and neither is chosen")
                joined = "; ".join(not_compared)
                tail = f" {joined[0].upper() + joined[1:]}." if not_compared else ""
                rows.append(measure("CU-5", "met" if ok else "disagree",
                                    f"The issued bill {c['reference']} of {c['carrier']}: {pk}; {w}; {verdict}.{tail}",
                                    "the declaration and the issued transport document", item="issued transport document",
                                    **c))

        # CU-6 origin and preference
        origins = [{"document": "the declaration", "as_written": x.get("country_of_origin"),
                    "country_by_the_list": country_by_the_list(d(), x.get("country_of_origin"))}]
        if inv:
            origins.append({"document": "the invoice", "as_written": inv.get("country_of_origin"),
                            "country_by_the_list": country_by_the_list(d(), inv.get("country_of_origin"))})
        if cert:
            origins.append({"document": f"the certificate of origin {cert['number']}", "as_written": cert.get("country"),
                            "country_by_the_list": country_by_the_list(d(), cert.get("country"))})
        declared_country = origins[0]["country_by_the_list"]
        certificate = None
        if cert:
            last = add_months(cert["issued_on"], 12)
            in_date = bool(drafted) and cert["issued_on"] <= drafted <= last
            certificate = {"number": cert["number"], "country": cert.get("country"), "issued_on": cert["issued_on"],
                           "last_day_printed": cert.get("last_day"), "last_day_worked_out": last,
                           "issued_on_written_out": date_text(cert["issued_on"]), "last_day_written_out": date_text(last),
                           "in_date_on_the_date_drafted": in_date, "same_country_by_the_list":
                               country_by_the_list(d(), cert.get("country")) == declared_country}
        spelled = [o for o in origins if o["as_written"] and o["country_by_the_list"] == declared_country
                   and o["as_written"] != origins[0]["as_written"]]
        one_country = (f" \"{spelled[0]['as_written']}\" on {spelled[0]['document']} and \"{origins[0]['as_written']}\" on the "
                       f"declaration are one country by the list, {declared_country}." if spelled else "")
        supported = None
        if not x.get("preference_claimed"):
            rows.append(measure("CU-6", "does not apply", "No preference is claimed." + one_country, "the declaration",
                                item="origin and preference", origins=origins))
        else:
            why = []
            pref_rate = (row or {}).get("preference_rate_ostrenia") if row else None
            if not cert:
                why.append(f"no certificate of origin {x.get('certificate_of_origin') or ''} is held".replace("  ", " "))
            else:
                if not certificate["same_country_by_the_list"]:
                    why.append(f"the certificate names {cert.get('country')}, and the declaration "
                               f"{x.get('country_of_origin')}")
                if not certificate["in_date_on_the_date_drafted"]:
                    why.append(f"{cert['number']} was in date to {certificate['last_day_written_out']} and is out of date on "
                               f"{date_text(drafted)}, the date drafted")
            if declared_country != PREFERENCE_COUNTRY:
                why.append(f"{PREFERENCE_NAME} gives a preference rate to goods of {PREFERENCE_COUNTRY} only")
            if row is not None and pref_rate is None:
                why.append(f"the tariff gives no preference rate for {heading}")
            supported = not why
            if supported:
                rows.append(measure("CU-6", "met", f"Preference supported: {cert['number']} names {cert.get('country')}, issued "
                                                   f"{certificate['issued_on_written_out']}, in date to "
                                                   f"{certificate['last_day_written_out']} and on {date_text(drafted)}, the "
                                                   f"date drafted.{one_country}", "the certificate of origin",
                                    item="origin and preference", origins=origins, certificate=certificate))
            else:
                rows.append(measure("CU-6", "warning", "Preference not supported: " + "; ".join(why) + ". The duty and tax are "
                                                       "worked out at both rates." + one_country,
                                    "the certificate of origin", item="origin and preference", origins=origins,
                                    certificate=certificate))

        # CU-7 restricted heading and permit
        restricted = None
        if not heading:
            rows.append(measure("CU-7", "warning", "Whether the goods are restricted cannot be told until a heading is declared.",
                                "the tariff", item="import permit"))
        elif row is None:
            rows.append(measure("CU-7", "rules silent", f"Whether a permit is needed cannot be told: the tariff holds no heading "
                                                        f"{heading}.", "the tariff", item="import permit"))
        elif not row["restricted"]:
            restricted = {"restricted": False, "permit_held": bool(permit)}
            rows.append(measure("CU-7", "does not apply", f"{heading} is not restricted; no permit is needed.", "the tariff",
                                item="import permit"))
        else:
            ok = bool(permit) and bool(drafted) and permit.get("issued_on", "") <= drafted <= permit.get("last_day", "")
            restricted = {"restricted": True, "permit_from": row["permit_from"], "permit_held": bool(permit),
                          "permit_in_date": ok if permit else None}
            text = (f"{heading} is restricted: an import permit from {row['permit_from']} is needed. "
                    + (f"Permit {permit['number']} is held and in date on {date_text(drafted)}." if ok else
                       f"Permit {permit['number']} is held but out of date on {date_text(drafted)}." if permit else
                       "No import permit is held."))
            rows.append(measure("CU-7", "met" if ok else "error", text, "the tariff and the permits", item="import permit",
                                **restricted))

        # CU-8 duty and import tax
        duty = None
        if row is not None and declared is not None:
            general = duty_and_tax(declared, row["general_rate"])
            pref_rate = row.get("preference_rate_ostrenia")
            if x.get("preference_claimed") and supported:
                applied = duty_and_tax(declared, pref_rate)
                duty = {"rate_that_applies": pref_rate, "applies": applied, "at_the_general_rate": None, "difference": None}
                text = f"{applied['sentence']} The preference rate applies."
            elif x.get("preference_claimed") and pref_rate is not None:
                claimed = duty_and_tax(declared, pref_rate)
                diff = {"duty": cents(dec(general["duty"]) - dec(claimed["duty"])),
                        "import_tax": cents(dec(general["import_tax"]) - dec(claimed["import_tax"]))}
                duty = {"rate_that_applies": None, "at_the_rate_claimed": claimed, "at_the_general_rate": general,
                        "difference": diff}
                text = (f"At the preference rate claimed, {rate_text(pref_rate)}: duty {claimed['duty_written_out']} and tax "
                        f"{claimed['import_tax_written_out']}. At the general rate, {rate_text(row['general_rate'])}: duty "
                        f"{general['duty_written_out']} and tax {general['import_tax_written_out']}. {usd(diff['duty'])} more "
                        f"duty and {usd(diff['import_tax'])} more tax at the general rate. Which to file on is the "
                        "supervisor's.")
            else:
                duty = {"rate_that_applies": row["general_rate"], "applies": general, "at_the_general_rate": general,
                        "difference": None}
                text = f"{general['sentence']} The general rate applies."
            rows.append(measure("CU-8", "worked out", text, "the tariff and the declared value", item="duty and import tax",
                                **{k: v for k, v in duty.items()}))
        elif not heading:
            rows.append(measure("CU-8", "warning", "The duty and the import tax cannot be told until a heading is declared.",
                                "the tariff", item="duty and import tax"))
        elif row is None:
            rows.append(measure("CU-8", "rules silent", "The duty and the import tax cannot be told: the tariff holds no "
                                                        f"heading {heading}.", "the tariff", item="duty and import tax"))

        if silent_row:
            rows.append(silent_row)
        standings = [r["standing"] for r in rows]
        proposal = (SILENT if "rules silent" in standings else ERRORS if "error" in standings else
                    DISAGREE if "disagree" in standings else WARNINGS if "warning" in standings else READY)
        return {"set": s, "cert": cert, "permit": permit, "elements": elements, "value": value, "tariff": tariff,
                "against_pl": against_pl, "against_td": against_td, "origins": origins, "certificate": certificate,
                "restricted": restricted, "duty": duty, "rows": rows, "proposal": proposal, "issued": issued}

    def whole(x: dict) -> dict:
        m = check_of(x)
        s = m["set"]
        return {**received_only(x, DRAFTS), "added_by_the_operator": {
            "importer": party_of(d(), x.get("importer_id")),
            "consignor": party_of(d(), x.get("consignor_id")),
            "document_set": ({**{k: v for k, v in s.items() if k != "review_drafts"},
                              "transport_documents": [{**t, "carrier": named(d(), t.get("carrier_id")),
                                                       "compared": t.get("status") == "issued"}
                                                      for t in s.get("transport_documents", [])]} if s else None),
            "certificate_of_origin": m["cert"],
            "import_permit": m["permit"],
            "data_elements": m["elements"],
            "customs_value": m["value"],
            "tariff": m["tariff"],
            "against_the_packing_list": m["against_pl"],
            "against_the_issued_transport_document": m["against_td"],
            "issued_transport_document_sentence": (None if m["issued"] else
                                                   "No issued transport document is held; a draft, pending or approved "
                                                   "transport document is not compared."),
            "origin_on_each_document": m["origins"],
            "certificate_worked_out": m["certificate"],
            "restricted_worked_out": m["restricted"],
            "duty_and_tax": m["duty"],
            "drafted_on_written_out": date_text(x.get("drafted_on")),
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "proposal_the_rules_give": m["proposal"],
            "note": "The check never changes, chooses or suggests a heading, and files or amends nothing. The customs broker "
                    "supervisor decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/customs-rules", "get_customs_rules", "Get the customs rules, the tariff, the import tax and the country list",
         "Read the customs rules CU-1 to CU-9, each with its id and text; the data elements CU-1 requires; the operator's "
         "simulated tariff, each heading with its description, general rate, preference rate for goods of Ostrenia (empty where "
         "the trade preference gives none), whether it is restricted and the office that issues the permit; the import tax "
         "(10 per cent of the declared customs value plus the duty); the tolerances (CU-2: 0.5 per cent of the worked-out "
         "customs value, exactly 0.5 per cent meets it; CU-5: 2.0 per cent of the declared gross weight, exactly 2.0 per cent "
         "meets it); and the country list, each simulated country with the names the system takes as the same country. It "
         "reads only.")
    def get_customs_rules():
        return listing(list(d().get("cu_customs_rules", {}).values()),
                       data_elements=[label for _, label in DATA_ELEMENTS],
                       tariff=list(d().get("cu_tariff", {}).values()),
                       import_tax_per_cent=IMPORT_TAX_RATE,
                       tolerances={"CU-2": f"{CU2_TOLERANCE} per cent of the worked-out customs value; exactly on it meets",
                                   "CU-5": f"{CU5_TOLERANCE} per cent of the declared gross weight; exactly on it meets"},
                       country_list=[{"name": c["name"], "also_written": c.get("also_written", [c["name"]])}
                                     for c in d().get("rg_countries", {}).values() if not c.get("home")],
                       declarant=BROKER_TEAM)

    @reg(app, "get", "/tariff/{heading}", "get_tariff_heading", "Get one heading of the operator's tariff",
         "Read one heading of the operator's simulated tariff: heading, description, general_rate, preference_rate_ostrenia "
         "(empty where there is none), restricted (yes or no) and permit_from. A heading the tariff does not hold answers 404 "
         "with the sentence \"the tariff holds no heading\" and the heading written out. It never suggests a heading. It reads "
         "only.")
    def get_tariff_heading(heading: str = Path(..., description="The heading, for example TH-A110.")):
        row = tariff_row(heading)
        if row is None:
            raise not_found("tariff heading", heading.strip().upper(), f"The tariff holds no heading {heading.strip().upper()}. "
                                                                       "Nothing is guessed.")
        return {**row, "id": row["heading"]}

    @reg(app, "get", "/declarations", "list_declarations", "List or search the import declarations",
         "List the import declarations as held: id, state (drafted or filed), declarant, importer_id, consignor_id, "
         "country_of_origin as written, description, tariff_heading (empty when blank), packages, quantity, gross_weight_kg, "
         "invoice, freight, insurance, terms_of_sale, transport_document_reference, customs_value_declared, procedure, "
         "preference_claimed, certificate_of_origin, import_permit, dangerous_goods, drafted_on, filed_on, document_set_id and, "
         "on a declaration filed through file_import_declaration, filing: who filed it, the rate, the duty and the import tax. "
         "Filters, all optional: an importer (party id or words of its name), a heading, a state (drafted or filed) and words "
         "over the id and the description, matching any word. With no filter everything is listed. A search that finds nothing "
         "answers 200 with an empty list and a sentence. Saved checks are not listed: drafts_on_file counts them. It reads only.")
    def list_declarations(importer: str | None = Query(None, description="A party id such as PTY-1150, or words of the name."),
                          heading: str | None = Query(None, description="A tariff heading, for example TH-F660."),
                          state: str | None = Query(None, description="drafted or filed."),
                          q: str | None = Query(None, description="Words to look for. Any word matches.")):
        want = set(words(q))
        imp = set(words(importer))

        def hit_importer(x):
            if not importer:
                return True
            if x.get("importer_id") == importer.strip().upper():
                return True
            return bool(imp & set(words((party_of(d(), x.get("importer_id")) or {}).get("name"))))

        items = [received_only(x, DRAFTS) for x in d().get("cu_declarations", {}).values()
                 if hit_importer(x) and (not heading or flat(x.get("tariff_heading")) == flat(heading))
                 and (not state or flat(x.get("state")) == flat(state))
                 and (not want or want & set(words(f"{x['id']} {x.get('description', '')}")))]
        what = looked_for(want, importer=importer, heading=heading, state=state)
        return listing(items, sentence=(f"Looked for: {what}. Found {plural(len(items), 'declaration')}." if items else
                                        f"Looked for: {what}. The customs system holds no declaration that matches."))

    @reg(app, "get", "/declarations/{declaration_id}", "get_import_declaration", "Get one import declaration as held",
         "Read one import declaration as the broker team drafted it, every field as printed (a blank stays blank), with the "
         "fields the list gives. Under added_by_the_operator: the importer and the consignor by name. Nothing is checked here: "
         "the declaration check does that. Saved checks are not part of this read: drafts_on_file only counts them. An id the "
         "customs system does not hold answers 404 with the id written out.")
    def get_import_declaration(declaration_id: str = dec_p):
        x = declaration_or_404(declaration_id)
        return {**received_only(x, DRAFTS), "added_by_the_operator": {
            "importer": named(d(), x.get("importer_id")), "consignor": named(d(), x.get("consignor_id"))}}

    @reg(app, "get", "/declarations/{declaration_id}/check", "get_declaration_check",
         "Get one import declaration with every customs rule worked out",
         "Read one import declaration whole, in one call. First the declaration as held, every field as printed. Then, under "
         "added_by_the_operator: the importer and the consignor from the register; the document set with the invoice, the "
         "packing list and each transport document with its carrier, status and whether it is compared (only an issued one is); "
         "the certificate of origin and the import permit where held; data_elements, each required element held or blank as "
         "printed; customs_value (the invoice total plus freight plus insurance worked out, the declared value, the difference "
         "in USD and in per cent of the worked-out value to two decimals, and within the 0.5 per cent tolerance or not, exactly "
         "0.5 per cent within it); tariff (the heading's row, or the sentence that the tariff holds no such heading); the package "
         "count, quantity and gross weight against the packing list, each the same or not; against the issued transport "
         "document the package count and gross weight, the weight difference in kg and in per cent of the declared weight, "
         "within the 2.0 per cent tolerance or not (exactly 2.0 per cent within it), and a sentence where only a draft is held; "
         "the origin as written on each document with the country the list makes of it; the certificate's last day worked out "
         "(the same date 12 months on) and whether it is in date on the date drafted, both ends included; whether the heading "
         "is restricted and a permit held and in date; the duty and import tax at the rate that applies, to the cent, and where "
         "a preference is claimed and not supported, at the general rate as well with the difference; rule_measures, one row "
         "per check (a dangerous goods row first, marked safety point, where the declaration names dangerous goods), each with "
         "an item, the rule, a standing in the words of the marks (safety point, met, error, warning, disagree, rules silent, "
         "does not apply, worked out), a sentence and a source; proposal_the_rules_give. It never changes, chooses or suggests a "
         "heading and fills no blank from another document. An id the customs system does not hold answers 404 with the id "
         "written out.")
    def get_declaration_check(declaration_id: str = dec_p):
        return whole(declaration_or_404(declaration_id))

    @reg(app, "get", "/declarations/{declaration_id}/checks", "list_declaration_checks",
         "List the declaration checks saved on a declaration",
         "Read every check saved on one declaration, oldest first, each with its version number, who wrote it and when, its "
         "rows, its proposal and its summary. A saved check files nothing. With none saved the list is empty and a sentence "
         "says so. An id the customs system does not hold answers 404 with the id written out.")
    def list_declaration_checks(declaration_id: str = dec_p):
        x = declaration_or_404(declaration_id)
        items = x.get("check_drafts", [])
        return listing(items, declaration_id=x["id"], sentence=(f"{plural(len(items), 'check')} saved on {x['id']}." if items
                                                                else f"No check is saved on {x['id']}."))

    @reg(app, "post", "/declarations/{declaration_id}/checks", "save_declaration_check",
         "Save an import declaration check for the customs broker supervisor (draft)",
         "Save the check of one declaration: one row per check, each with the check, what the records show, the rule and a mark "
         "(safety point, met, error, warning, disagree, rules silent, does not apply, worked out), then the proposal (for the "
         "customs broker supervisor, ready to file; back to the broker team, errors to correct; for the customs broker "
         "supervisor, the records disagree; for the customs broker supervisor, warnings to weigh; for the customs broker "
         "supervisor, the rules are silent) and an optional summary. This is a draft: stored with who wrote it, a time and a "
         "version number, earlier versions kept. It changes no field of the declaration, chooses no heading and files nothing. "
         "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An "
         "id the customs system does not hold answers 404 and nothing is saved.")
    def save_declaration_check(body: DeclarationCheck, declaration_id: str = dec_p):
        x = declaration_or_404(declaration_id)
        v = st.add_draft(x, "check_drafts", {"declaration_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                             "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "declaration_id": x["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {x['id']}. Nothing was changed or filed."}

    @reg(app, "post", "/declarations/{declaration_id}/filing", "file_import_declaration",
         "Record that an import declaration was filed (change)",
         "Record that the customs broker supervisor filed one import declaration. It sets the state to filed with the day, and "
         "keeps under filing who filed it, the saved check it rests on, the rate, the customs value, the duty and the import tax, "
         "each figure as the check works it out: the caller types none. rate_basis (general or preference) is needed where a "
         "preference is claimed and not supported and the duty is worked out at both rates; grounds are needed with any warning. "
         "Refused with 404 when the declaration or the member of staff is not held. Refused with 409 when the person is not the "
         "customs broker supervisor (DA-1); when the declaration is filed already (DA-2); when no check is saved, no saved check "
         "has the version given, or its proposal is not the one the rules give at that moment (DA-3); when the check gives an "
         "error, records that disagree or a rule that is silent, each named with its rule, or the duty is not worked out (DA-9); "
         "and when rate_basis is not the one rate that applies. Refused with 422 when a warning comes without grounds, two rates "
         "without rate_basis, or filed_by is missing or blank. A refusal changes nothing. It changes no heading and no other "
         "field of the declaration, and sends nothing real: the operator is simulated.")
    def file_import_declaration(body: Filing, declaration_id: str = dec_p):
        with st.lock:
            x = d().get("cu_declarations", {}).get(declaration_id.strip().upper())
            if x is None:
                raise not_found("import declaration", declaration_id.strip().upper(),
                                f"The customs system holds no import declaration with that id. {NOT_FILED}")
            did = x["id"]
            person = decisions.holder(d(), body.filed_by, BROKER_SUPERVISOR, NOT_FILED)
            decisions.once(did, x.get("filing"), "filed", NOT_FILED)
            if x.get("state") != "drafted":
                raise decisions.refused(f"{did} is already {x.get('state')}, on {date_text(x.get('filed_on'))} (DA-2).", NOT_FILED)
            m = check_of(x)
            draft = decisions.standing_draft(did, x.get("check_drafts", []), body.draft_version, m["proposal"],
                                             "declaration check", NOT_FILED)
            stops = [f"{r['rule']}, {what}: {r['sentence']}" for what in ("rules silent", "error", "disagree")
                     for r in m["rows"] if r["standing"] == what]
            duty = m["duty"]
            if duty is None and m["proposal"] != SILENT:  # where the rules are silent, CU-8's own row says so
                stops.append("The duty and the import tax are not worked out.")
                stops += [f"{r['rule']}, warning: {r['sentence']}" for r in m["rows"]
                          if r["rule"] in ("CU-3", "CU-8") and r["standing"] == "warning"]
            if stops:
                raise decisions.refused(f"{did} is not to be filed (DA-9). {' '.join(stops)}", NOT_FILED)

            warnings = [r for r in m["rows"] if r["standing"] == "warning"]
            two_rates = duty["rate_that_applies"] is None
            missing = (["the grounds"] if warnings and not visible(body.grounds) else []) + \
                      (["the rate, rate_basis general or preference"] if two_rates and not body.rate_basis else [])
            if missing:
                decisions.needed("", f"{did} has a warning. " + " ".join(f"{r['rule']}: {r['sentence']}" for r in warnings)
                                 + f" The supervisor gives {join(missing)} (DA-9).", NOT_FILED)
            if two_rates:
                basis = body.rate_basis
                at = duty["at_the_rate_claimed" if basis == "preference" else "at_the_general_rate"]
            else:
                basis, at = "preference" if duty["at_the_general_rate"] is None else "general", duty["applies"]
                if body.rate_basis and body.rate_basis != basis:
                    raise decisions.refused(f"{did} is filed at the {basis} rate, {rate_text(at['rate'])}: it is the one rate that "
                                            f"applies (CU-8), not the {body.rate_basis} rate.", NOT_FILED)

            entry = decisions.signed(person, "filed", today(), draft_version=draft["version"], rate_basis=basis, rate=at["rate"],
                                     customs_value=x["customs_value_declared"], duty=at["duty"], import_tax=at["import_tax"],
                                     grounds=body.grounds, note=body.note)
            x.update(state="filed", filed_on=today(), filing=entry)
            st.save()
        return {"applied": True, "kind": "change", "declaration_id": did, "state": "filed", "filing": entry,
                "message": f"{did} is recorded as filed by {decisions.person_text(person)} on {date_text(today())} at the {basis} "
                           f"rate, {rate_text(at['rate'])}: duty {at['duty_written_out']} and import tax "
                           f"{at['import_tax_written_out']}. Nothing real was filed: the operator is simulated."}

    customs_documents.register(app, ctx)
    customs_freezone.register(app, ctx)
    customs_guide.register(app, ctx)
    customs_holds.register(app, ctx)
    decisions.register(app, ctx, KEY)
    return app
