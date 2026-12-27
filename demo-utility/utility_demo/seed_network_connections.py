"""Network, part 2: applications for a new electricity connection and the connection checklist CL-1 to CL-6.

An application gives the applicant, the premises and its address, the load asked in kVA, the documents supplied, and the
distribution transformer the network planner named to supply it. The system measures each checklist item: each document
supplied or missing, the load against the transformer's headroom (rating less peak load), and whether the network model
already holds a usage point at the address. A named connections engineer decides on an application; nothing here quotes a
charge.

This module reads nothing from the network model when it is built, so the model can import it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, long_date

CHECKLIST = [  # id, title, kind, what is checked
    ("CL-1", "Proof of ownership of the premises, or the owner's written consent", "document",
     "The application holds the deed or the owner's written consent."),
    ("CL-2", "Site plan showing the proposed point of supply", "document",
     "The application holds a site plan with the point of supply marked."),
    ("CL-3", "Load schedule giving the maximum load asked in kVA", "document",
     "The application holds a load schedule, and the load asked is stated in kVA."),
    ("CL-4", "Electrical contractor's certificate for the installation", "document",
     "The application holds the certificate of the electrical contractor who wired the installation."),
    ("CL-5", "The load fits the headroom of the supplying transformer", "network",
     "The system works out the headroom of the transformer named to supply the premises, its rating less its peak load, and "
     "compares the load asked. A load exactly equal to the headroom fits."),
    ("CL-6", "The premises is not already connected", "network",
     "The system looks for an electricity usage point of the network model at the same address. One found: the application "
     "and the model disagree. A usage point of another service at the address is listed and does not count against it."),
]
DOCUMENT_ITEMS = ("CL-1", "CL-2", "CL-3", "CL-4")
DOCUMENTS = {"CL-1": "title deed of the premises", "CL-2": "site plan with the point of supply marked",
             "CL-3": "load schedule", "CL-4": "electrical contractor's certificate"}


def _application(today, aid, *, received_days_ago, applicant, applicant_kind, premises_kind, address, region, load_kva,
                 transformer, documents, applicant_says="") -> dict:
    return {"id": aid, "status": "awaiting check", "received_on": d_ago(today, received_days_ago), "applicant": applicant,
            "applicant_kind": applicant_kind, "premises_kind": premises_kind, "address": address, "region": region,
            "connection_asked": "new connection", "service": "electricity", "load_kva": load_kva,
            "supplying_transformer_id": transformer, "transformer_named_by": "the network planner, from the address",
            "documents_supplied": [{"checklist_item": i[0], "document": i[1]} if isinstance(i, tuple) else
                                   {"checklist_item": i, "document": DOCUMENTS[i]} for i in documents],
            "applicant_says": applicant_says}


ALL = list(DOCUMENT_ITEMS)


def build_network_connections(today: date) -> dict:
    apps = {}

    def add(rec):
        apps[rec["id"]] = rec

    add(_application(today, "NC-8101", received_days_ago=6, applicant="Edda Marrin", applicant_kind="person",
                     premises_kind="house", address="52 Orchard Gate, Tallowby", region="Tallowby", load_kva=15,
                     transformer="TX-651", documents=ALL, applicant_says="A new house on a plot at the end of Orchard Gate."))
    add(_application(today, "NC-8102", received_days_ago=9, applicant="Harbourline Charging Ltd", applicant_kind="company",
                     premises_kind="electric vehicle charging hub", address="Chandlers Walk car park, Port Ilvane",
                     region="Port Ilvane", load_kva=250, transformer="TX-612",
                     documents=[("CL-1", "car park owner's written consent"), "CL-2", "CL-3", "CL-4"],
                     applicant_says="Ten charging bays for the public car park."))
    add(_application(today, "NC-8103", received_days_ago=4, applicant="Weir Lane Provisions", applicant_kind="company",
                     premises_kind="shop", address="14 Weir Lane, Marlow Reach", region="Marlow Reach", load_kva=40,
                     transformer="TX-633", documents=["CL-1", "CL-2", "CL-3"],
                     applicant_says="A corner shop with two chiller cabinets."))
    add(_application(today, "NC-8104", received_days_ago=3, applicant="Corin Ashdale", applicant_kind="person",
                     premises_kind="house", address="11 Brook End, Tallowby", region="Tallowby", load_kva=20,
                     transformer="TX-653", documents=ALL,
                     applicant_says="A new connection for the house; it has no electricity supply."))
    add(_application(today, "NC-8105", received_days_ago=2, applicant="Brook End Joinery", applicant_kind="company",
                     premises_kind="workshop", address="Unit 3, Brook End Yard, Tallowby", region="Tallowby", load_kva=114,
                     transformer="TX-653", documents=ALL, applicant_says="A joinery workshop with a dust extraction plant."))
    checklist = {i: {"id": i, "title": t, "kind": k, "what_is_checked": w} for i, t, k, w in CHECKLIST}
    return {"nw_connection_applications": apps, "nw_connection_checklist": checklist}


def counts(d: dict) -> dict:
    return {"connection applications awaiting check": sum(
        1 for a in d.get("nw_connection_applications", {}).values() if a.get("status") == "awaiting check")}


# ------------------------------------------------------------------ arrivals
_TEMPLATES = [  # applicant, kind, premises, address, region, load, transformer, documents, what the applicant says
    ("Lorne Fenwick", "person", "house", "6 Tallowby Down, Tallowby", "Tallowby", 12, "TX-652", ALL,
     "A new house on the Tallowby Down plots."),
    ("Lockgate Bakehouse", "company", "bakery", "3 Lockgate, Marlow Reach", "Marlow Reach", 60, "TX-632", ["CL-1", "CL-3", "CL-4"],
     "A bakery with two electric ovens."),
    ("Saltings Boatyard", "company", "boat repair shed", "Saltings Road slipway, Port Ilvane", "Port Ilvane", 45, "TX-641", ALL,
     "A repair shed with a crane and welding sets."),
]


def _new_application(store, n: int) -> tuple[str, str]:
    today = store.settings.utility_today
    applicant, kind, premises, address, region, load, tx, docs, says = _TEMPLATES[n % len(_TEMPLATES)]
    apps = store.data.setdefault("nw_connection_applications", {})
    aid = store.next_free("connection_application", 8151, apps, lambda k: f"NC-{k}")
    apps[aid] = _application(today, aid, received_days_ago=0, applicant=applicant, applicant_kind=kind, premises_kind=premises,
                             address=address, region=region, load_kva=load, transformer=tx, documents=list(docs),
                             applicant_says=says)
    return aid, (f"A new connection application arrived: {aid}, a {premises} at {address}, {load} kVA, received on "
                 f"{long_date(apps[aid]['received_on'])}. Check it.")


EVENTS = {"connection-application": _new_application}
