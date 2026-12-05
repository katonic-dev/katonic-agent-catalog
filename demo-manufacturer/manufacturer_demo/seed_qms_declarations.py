"""Seed of the QMS for Material Compliance Declaration Gap List: the compliance scopes MCG-9001 to MCG-9003, each a set of
finished items (MCG-9099 is not held), the restricted substance list RSL-9001 to RSL-9005 with the limit of each, and the
substance declarations MDC-9011 to MDC-9036 held for the components, each from its supplier with the day it runs out and
a result for each substance.

The declaration rules MC-1 to MC-5 are kept here as text; the QMS works them out in systems/qms_declarations.py. No
declaration is held for ITM-2212, MDC-9014 has run out, MDC-9033 reports a substance over its limit, and MDC-9034 and
MDC-9035 give no result for one substance, on purpose. Every date is built from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead

MC_RULES = [
    ("MC-1", "The components",
     "The components of a finished item are the lines of its released bill of materials. Each needs a substance "
     "declaration."),
    ("MC-2", "Missing",
     "A component with no declaration held is missing."),
    ("MC-3", "Expired",
     "A declaration whose last day of validity is before the company date is expired."),
    ("MC-4", "Failing and incomplete",
     "A declaration that reports a substance of the restricted substance list at or over its limit is failing. A "
     "declaration that gives no result for a substance of the list cannot be told."),
    ("MC-5", "The finished item and the proposal",
     "A finished item takes the first of its components' gaps that holds: failing, expired, missing, cannot tell; with "
     "none it is declared. Any item failing, expired or missing: follow up the declarations. Otherwise any that cannot be "
     "told: declarations incomplete. Otherwise every finished item declared. The quality manager decides; the list writes "
     "to no supplier and holds no shipment."),
]

SUBSTANCES = [
    ("RSL-9001", "lead", 1000),
    ("RSL-9002", "cadmium", 100),
    ("RSL-9003", "mercury", 1000),
    ("RSL-9004", "hexavalent chromium", 1000),
    ("RSL-9005", "DEHP", 1000),
]

SCOPES = [
    ("MCG-9001", "Centrifugal pumps", ["ITM-1001", "ITM-1002"]),
    ("MCG-9002", "Gate valves", ["ITM-1003"]),
    ("MCG-9003", "Machined parts sold as spares", ["ITM-2201", "ITM-2203"]),
]

CLEAN = {"lead": 40, "cadmium": 0, "mercury": 0, "hexavalent chromium": 0, "DEHP": 0}

# id, component, supplier, valid to (days ahead; negative is past), results that differ from clean, substances not given
DECLARATIONS = [
    ("MDC-9011", "ITM-2201", "SUP-3101", 200, {}, ()),
    ("MDC-9012", "ITM-2202", "SUP-3105", 228, {}, ()),
    ("MDC-9013", "ITM-2203", "SUP-3106", 200, {"lead": 120}, ()),
    ("MDC-9014", "ITM-2204", "SUP-3103", -10, {}, ()),
    ("MDC-9015", "ITM-2205", "SUP-3102", 263, {}, ()),
    ("MDC-9016", "ITM-2206", "SUP-3104", 200, {"lead": 650}, ()),
    ("MDC-9017", "ITM-2207", "SUP-3103", 200, {}, ()),
    ("MDC-9021", "ITM-2211", "SUP-3101", 200, {}, ()),
    ("MDC-9023", "ITM-2213", "SUP-3106", 200, {}, ()),
    ("MDC-9024", "ITM-2214", "SUP-3103", 228, {}, ()),
    ("MDC-9031", "ITM-2221", "SUP-3101", 200, {}, ()),
    ("MDC-9032", "ITM-2222", "SUP-3104", 200, {}, ()),
    ("MDC-9033", "ITM-2223", "SUP-3103", 200, {"cadmium": 150}, ()),
    ("MDC-9034", "ITM-2224", "SUP-3104", 200, {}, ("DEHP",)),
    ("MDC-9035", "ITM-2312", "SUP-3101", 200, {}, ("hexavalent chromium",)),
    ("MDC-9036", "ITM-2311", "SUP-3106", 228, {}, ()),
]


def build_declarations(today: date) -> dict:
    def until(days: int) -> str:
        return d_ahead(today, days) if days >= 0 else d_ago(today, -days)

    return {
        "qms_mc_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in MC_RULES},
        "qms_restricted_substances": {i: {"id": i, "substance": s, "limit_ppm": lim} for i, s, lim in SUBSTANCES},
        "qms_mc_scopes": {i: {"id": i, "name": n, "item_ids": list(items), "manager_id": "EMP-415"}
                          for i, n, items in SCOPES},
        "qms_declarations": {i: {"id": i, "component_id": comp, "supplier_id": sup, "valid_to": until(v),
                                 "results": [{"substance": s, "ppm": {**CLEAN, **diff}[s]}
                                             for _, s, _ in SUBSTANCES if s not in missing]}
                             for i, comp, sup, v, diff, missing in DECLARATIONS},
    }
