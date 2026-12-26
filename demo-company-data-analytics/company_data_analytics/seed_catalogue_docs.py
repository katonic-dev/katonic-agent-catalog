"""Seed of the documentation part of the data catalogue: the documentation rules DT-TD-1 to DT-TD-4, the business
glossary DTG-1 to DTG-8, the column dictionary, and the documentation requests DTDR-401 to DTDR-405, each for one table, with its transformation
code, the queries of its query log, a sample of its rows, the grains it could have and the description the catalogue
holds now (None where it holds none).

Table Documentation Draft reads a queued table with the glossary and its grains as closed lists, has a model pick the
business term and the grain from the words of the code and the queries, and reads it again with the picks measured:
the grain checked against the sample, and every column described from the column dictionary.
DTDR-405 is the request a named member of staff publishes from (systems/catalogue_decisions.py).
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, period_of

RULES = [
    ("DT-TD-1", "Business term", "The table is described by one term of the business glossary, picked from the words "
     "of its transformation code or its queries."),
    ("DT-TD-2", "Grain", "The grain says what one row is. It is picked from the table's possible grains, from the words "
     "of its code or its queries, and it must be unique in the sample of rows."),
    ("DT-TD-3", "Columns", "Every column is described from the column dictionary, and no description names a column "
     "that neither the table nor a table it is built from holds."),
    ("DT-TD-4", "Current description", "The draft says whether the catalogue holds a description now, which a published "
     "description would replace."),
]
WORDS_RULE = ("A pick is proposed only when it is on its list and the words it rests on stand in the transformation "
              "code or the queries, word for word. The "
              "words count as whole words, with three letters or figures or more.")

# term, name, meaning
GLOSSARY = [
    ("DTG-1", "Order", "A customer's order as placed, with its lines, whatever its later status."),
    ("DTG-2", "Net revenue", "Revenue after discounts and returns booked on the day of the order."),
    ("DTG-3", "Sales target", "The revenue a region is set to reach in a month."),
    ("DTG-4", "Service visit", "One visit of a technician to a site under a service contract."),
    ("DTG-5", "Stock cover", "The days of demand the stock on hand would meet."),
    ("DTG-6", "Month-end balance", "An account's balance as the ledger closed the month."),
    ("DTG-7", "First-time fix", "A service visit that settles the fault with no second visit."),
    ("DTG-8", "Customer", "A party that has placed at least one order, as the customer master holds it."),
]

# column name, what it holds (a column named in CamelCase is a column the description names)
DICTIONARY = {
    "Day": "The calendar day, in the company's time zone.",
    "Month": "The calendar month, written YYYY-MM.",
    "Region": "The sales or service region: North, South, East or West.",
    "Channel": "The sales channel: key account, online or trade.",
    "Revenue": "The sum of NetAmount of the day's orders.",
    "Orders": "The count of OrderId placed on the day.",
    "OrderId": "The order's number in the order system.",
    "OrderDate": "The day the order was placed.",
    "NetAmount": "The order's amount after discounts, in USD.",
    "VisitId": "The visit's number in the field service system.",
    "ContractId": "The service contract the visit is made under.",
    "TechnicianId": "The technician who made the visit, by their staff number.",
    "ArrivedAt": "When the technician arrived on site.",
    "FinishedAt": "When the technician left the site, after ArrivedAt.",
    "Outcome": "How the visit ended: fixed, second visit, parts ordered or no access.",
}

STATUS = "queued for documentation"
# request, table, queued days ago, transformation code, queries, grains, sample rows, current description, its date
DOCS = [
    ("DTDR-401", "DTT-14", 2,
     "-- Daily net revenue by region and channel, built every hour from sales.Orders.\n"
     "SELECT OrderDate AS Day, Region, Channel, SUM(NetAmount) AS Revenue, COUNT(OrderId) AS Orders\n"
     "FROM sales.Orders WHERE Status <> 'cancelled'\nGROUP BY OrderDate, Region, Channel",
     ["SELECT Region, SUM(Revenue) FROM sales.DailyRevenue WHERE Day >= '{m0}-01' GROUP BY Region",
      "SELECT Day, SUM(Orders) FROM sales.DailyRevenue GROUP BY Day ORDER BY Day"],
     ["one row per Day", "one row per Day and Region", "one row per Day, Region and Channel"],
     [{"Day": "{d3}", "Region": "North", "Channel": "online", "Revenue": 11406.0, "Orders": 152},
      {"Day": "{d3}", "Region": "North", "Channel": "trade", "Revenue": 7604.0, "Orders": 27},
      {"Day": "{d3}", "Region": "South", "Channel": "online", "Revenue": 9887.0, "Orders": 132},
      {"Day": "{d2}", "Region": "North", "Channel": "online", "Revenue": 9695.0, "Orders": 129}],
     None, None),
    ("DTDR-402", "DTT-21", 3,
     "-- Sales target of each region for the month, loaded by hand from the planning workbook.\n"
     "INSERT INTO sales.RegionTargets (Month, Region, Target)\nSELECT Month, Region, Target FROM upload.TargetSheet",
     ["SELECT Region, Target FROM sales.RegionTargets WHERE Month = '{m0}'"],
     ["one row per Month", "one row per Month and Region", "one row per Region"],
     [{"Month": "{m0}", "Region": "North", "Target": 1300000.0},
      {"Month": "{m0}", "Region": "South", "Target": 1150000.0},
      {"Month": "{m1}", "Region": "North", "Target": 1250000.0}],
     None, None),
    ("DTDR-403", "DTT-23", 1,
     "-- Copy of the orders for the pricing test, one row per order, copied by hand.\n"
     "INSERT INTO sandbox.OrdersCopy SELECT OrderId, OrderDate, Region, NetAmount FROM sales.Orders",
     ["SELECT Region, SUM(NetAmount) FROM sandbox.OrdersCopy GROUP BY Region"],
     ["one row per OrderId", "one row per OrderDate", "one row per OrderDate and Region"],
     [{"OrderId": 880412, "OrderDate": "{d10}", "Region": "East", "NetAmount": 412.5},
      {"OrderId": 880413, "OrderDate": "{d10}", "Region": "West", "NetAmount": 96.0},
      {"OrderId": 880412, "OrderDate": "{d10}", "Region": "East", "NetAmount": 412.5},
      {"OrderId": 880414, "OrderDate": "{d9}", "Region": "North", "NetAmount": 1880.0}],
     None, None),
    ("DTDR-404", "DTT-19", 4,
     "-- Service visits as the field service system closed them, built every night from raw.ServiceVisits.\n"
     "SELECT VisitId, ContractId, TechnicianId, ArrivedAt, FinishedAt, Outcome\nFROM raw.ServiceVisits "
     "WHERE FinishedAt IS NOT NULL",
     ["SELECT Outcome, COUNT(*) FROM service.Visits GROUP BY Outcome",
      "SELECT TechnicianId, COUNT(VisitId) FROM service.Visits WHERE ArrivedAt >= '{m0}-01' GROUP BY TechnicianId"],
     ["one row per VisitId", "one row per ContractId", "one row per TechnicianId"],
     [{"VisitId": 51201, "ContractId": "SC-114", "TechnicianId": "EMP-3101", "ArrivedAt": "{d4}T09:10",
       "FinishedAt": "{d4}T10:05", "Outcome": "fixed"},
      {"VisitId": 51202, "ContractId": "SC-114", "TechnicianId": "EMP-3205", "ArrivedAt": "{d4}T11:30",
       "FinishedAt": "{d4}T12:40", "Outcome": "parts ordered"},
      {"VisitId": 51203, "ContractId": "SC-127", "TechnicianId": "EMP-3101", "ArrivedAt": "{d3}T08:45",
       "FinishedAt": "{d3}T09:20", "Outcome": "fixed"}],
     "Visits.", 400),
    ("DTDR-405", "DTT-25", 1,
     "-- One row per callback asked for on the support line, built every night.\n"
     "SELECT CallbackId, ContactName, ContactPhone, RequestedDate, Region FROM upload.CallbackList",
     ["SELECT Region, COUNT(CallbackId) FROM support.CallbackRequests GROUP BY Region",
      "SELECT ContactName FROM support.CallbackRequests -- the customer to call"],
     ["one row per CallbackId", "one row per Region"],
     [{"CallbackId": 71001, "ContactName": "Tegen Rosewarne", "ContactPhone": "01632 960701", "RequestedDate": "{d2}",
       "Region": "North"},
      {"CallbackId": 71002, "ContactName": "Piran Hocking", "ContactPhone": "01632 960702", "RequestedDate": "{d2}",
       "Region": "East"},
      {"CallbackId": 71003, "ContactName": "Loveday Skewes", "ContactPhone": "01632 960703", "RequestedDate": "{d1}",
       "Region": "North"}],
     None, None),
]


def fill(value, marks: dict):
    """The sample and the queries with their dates built from the company date."""
    if isinstance(value, str):
        return value.format(**marks)
    if isinstance(value, list):
        return [fill(v, marks) for v in value]
    if isinstance(value, dict):
        return {k: fill(v, marks) for k, v in value.items()}
    return value


def build(today: date) -> dict:
    marks = {f"d{n}": d_ago(today, n) for n in range(1, 15)}
    marks.update(m0=period_of(today, 0), m1=period_of(today, 1))
    return {
        "ca_doc_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ca_glossary": {g: {"id": g, "name": n, "means": m} for g, n, m in GLOSSARY},
        "ca_column_dictionary": {c: {"column": c, "holds": h} for c, h in DICTIONARY.items()},
        "ca_doc_requests": {r: {"id": r, "table_id": t, "queued_at": at(today, back, "07:30"), "code": code,
                                "queries": fill(list(queries), marks), "grains": list(grains),
                                "sample": fill([dict(x) for x in sample], marks), "description": desc,
                                "described_on": d_ago(today, desc_back) if desc_back else None, "status": STATUS}
                            for r, t, back, code, queries, grains, sample, desc, desc_back in DOCS},
    }


def counts(d: dict) -> dict:
    return {"glossary terms": len(d.get("ca_glossary", {})),
            "documentation requests": len(d.get("ca_doc_requests", {}))}


def _arrive(store, n: int):
    """A new documentation request for DTT-14, a copy of DTDR-401 with the description the catalogue holds now."""
    rid = f"DTDR-{901 + n}"
    source = build(store.settings.company_today)["ca_doc_requests"]["DTDR-401"]  # as at the start, undecided
    table = store.data["ca_tables"][source["table_id"]]
    store.data["ca_doc_requests"][rid] = {**source, "id": rid,
                                          "queued_at": at(store.settings.company_today, 0, "08:00"),
                                          **{k: table[k] for k in ("description", "described_on") if table.get(k)}}
    return rid, f"A documentation request, {rid}, was queued for DTT-14 sales.DailyRevenue. It awaits its steward."


EVENTS = {"table-to-document": _arrive}
