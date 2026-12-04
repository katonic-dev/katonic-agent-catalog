"""Seed of the register part of the third-party risk system: the register rules RX-RI-1 to RX-RI-4, the map of the
company's functions RXFN-1 to RXFN-5, the entity identifiers of the providers, the ICT service contracts RXIC-1 to
RXIC-6, and the register preparations RXRI-8101 to RXRI-8105.

The regulator of Meridia, the simulated home country, asks each firm for a register of information on its contracts for
ICT services: for each contract, the provider and its entity identifier, the service and the function of the firm it
supports. The third-party risk analyst prepares the rows in batches, with a list of data-quality exceptions and a view
of the providers that support more than one critical function. Register of Information Preparation reads one batch
with every contract measured. The register is never submitted here.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-RI-1", "In the vendor master", "The provider of each contract is a third party of the vendor master."),
    ("RX-RI-2", "Entity identifier", "Each provider has an entity identifier on file."),
    ("RX-RI-3", "Function mapped", "Each contract is mapped to a function of the function map."),
    ("RX-RI-4", "Concentration", "A provider that supports more than one critical function, across every contract of "
     "the register, is named in the concentration view."),
]

# function, name, critical or important
FUNCTIONS = [
    ("RXFN-1", "Financial reporting", "critical"),
    ("RXFN-2", "Order fulfilment", "critical"),
    ("RXFN-3", "Paying staff", "critical"),
    ("RXFN-4", "Email and calendars", "important"),
    ("RXFN-5", "Deliveries to customers", "important"),
]

# record, third party, entity identifier (simulated format of the Meridia registry)
IDENTIFIERS = [("RXEN-1", "RXV-3", "MDLEI-4051882600"), ("RXEN-2", "RXV-4", "MDLEI-4821330700")]

# contract, provider (a third party, or None with a name), service, function or None, started (days before the date)
CONTRACTS = [
    ("RXIC-1", "RXV-3", None, "hosting of the finance system", "RXFN-1", 700),
    ("RXIC-2", "RXV-3", None, "hosting of the warehouse management system", "RXFN-2", 300),
    ("RXIC-3", "RXV-2", None, "payroll processing and payslips", "RXFN-3", 1500),
    ("RXIC-4", None, "Glasswick Mail Services", "hosted email and calendars", "RXFN-4", 400),
    ("RXIC-5", "RXV-3", None, "offsite backup storage", None, 200),
    ("RXIC-6", "RXV-4", None, "vehicle tracking and proof of delivery", "RXFN-5", 250),
]

# preparation, the contracts of the batch
PREPARATIONS = [
    ("RXRI-8101", ["RXIC-1", "RXIC-2"]),
    ("RXRI-8102", ["RXIC-3", "RXIC-1"]),
    ("RXRI-8103", ["RXIC-4"]),
    ("RXRI-8104", ["RXIC-5", "RXIC-6"]),
    ("RXRI-8105", ["RXIC-6", "RXIC-2"]),
]
STATUS = "awaiting the third-party risk analyst"
ARRIVALS = [0, 3]


def preparation_record(today: date, pid, contracts) -> dict:
    return {"id": pid, "opened_on": today.isoformat(), "contract_ids": list(contracts), "status": STATUS}


def build(today: date) -> dict:
    return {
        "tp_register_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "tp_functions": {f: {"id": f, "name": n, "criticality": c} for f, n, c in FUNCTIONS},
        "tp_entity_identifiers": {e: {"id": e, "third_party_id": v, "identifier": i} for e, v, i in IDENTIFIERS},
        "tp_ict_contracts": {c: {"id": c, "third_party_id": v, "provider_name": n, "service": s, "function_id": f,
                                 "started_on": d_ago(today, st)} for c, v, n, s, f, st in CONTRACTS},
        "tp_register_preparations": {p[0]: preparation_record(today, *p) for p in PREPARATIONS},
    }


def counts(d: dict) -> dict:
    return {"ICT contracts": len(d.get("tp_ict_contracts", {})),
            "register preparations": len(d.get("tp_register_preparations", {}))}


def _arrive(store, n: int):
    """A new batch: the contracts of a batch on file, opened again."""
    row = PREPARATIONS[ARRIVALS[n % len(ARRIVALS)]]
    pid = f"RXRI-{8901 + n}"
    store.data["tp_register_preparations"][pid] = preparation_record(store.settings.company_today, pid, row[1])
    return pid, f"A batch of the register of information, {pid}, was opened. It awaits the third-party risk analyst."


EVENTS = {"register-batch": _arrive}
