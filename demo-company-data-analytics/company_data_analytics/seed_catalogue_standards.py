"""Seed of the standards part of the data catalogue: the clauses of the data policy, DTPL-1 to DTPL-8, and the data
standards, DTSD-1 to DTSD-8. With the business glossary's terms, DTG-1 to DTG-8, they are the data pages Data Standards
and Glossary Q&A answers from.

Kept on purpose and never corrected: DTPL-4 says personal data in a reporting copy is kept for at most 180 days, and
DTSD-5 says 365 days. No page speaks of production data in a test environment, or of how long a column name may be.
"""

from __future__ import annotations

from datetime import date

POLICY = [
    ("DTPL-1", "Data ownership", "Every data domain has a data owner, the head of the business area the domain serves. "
     "The data owner decides who may read the domain's tables, and answers for the quality of the domain's data."),
    ("DTPL-2", "Data stewardship", "Every table has a data steward, who keeps the table's description, the descriptions "
     "of its columns and its classification up to date. A steward updates them within 10 working days of a change to "
     "the table."),
    ("DTPL-3", "Classification", "Every table is classified internal, restricted or personal before anyone outside the "
     "data and analytics department reads it. A table that holds any column of personal data is classified personal."),
    ("DTPL-4", "Personal data in reporting copies", "Personal data copied into a reporting table or an extract is kept "
     "for at most 180 days from the day it is copied, and is then deleted or made anonymous."),
    ("DTPL-5", "Certification", "A table is certified when its steward has documented it, at least one quality check "
     "covers it, and the data governance lead has signed it off. Only a certified table is used for a figure reported "
     "outside the company."),
    ("DTPL-6", "Access to restricted and personal tables", "Access to a restricted table is approved by the data "
     "governance lead. Access to a personal table is approved by the privacy steward and by the data owner of its "
     "domain. Access is granted for at most the days the access policy allows for the table's classification, and is "
     "recertified every 6 months."),
    ("DTPL-7", "Data quality incidents", "A data quality incident on a certified table is opened within 4 hours of its "
     "monitor firing, and the table's owner is told the same working day."),
    ("DTPL-8", "Sharing data outside the company", "Data is shared outside the company only under a signed data sharing "
     "agreement, which the chief data officer approves."),
]
STANDARDS = [
    ("DTSD-1", "Table names", "A table's name is the schema of its domain, a full stop, then its subject written with a "
     "capital at the start of each word and no spaces, such as sales.DailyRevenue. A table of the sandbox layer is in "
     "the schema sandbox."),
    ("DTSD-2", "Column names", "A column's name has a capital at the start of each word, with no spaces and no "
     "underscores. A key column's name ends in Id, a date column's in Date, and a column that holds a date and a time "
     "ends in At."),
    ("DTSD-3", "Layers", "A source table holds the data as it arrives. A core table cleans and joins source tables. A "
     "mart table is built only from core tables, for one use. A sandbox table is for one analyst's work and is never "
     "read by a dashboard."),
    ("DTSD-4", "What every table records", "Every table records its owner, its steward, its classification, how often it "
     "is refreshed, and a description of at least one sentence."),
    ("DTSD-5", "Retention in reporting copies", "A reporting copy that holds personal data is kept for at most 365 days, "
     "and is then deleted."),
    ("DTSD-6", "Quality checks", "Every core and mart table has a uniqueness check on its key, and every column used in "
     "a figure on a dashboard has a check that it is never empty."),
    ("DTSD-7", "Metric definitions", "A metric shown on more than one dashboard is defined once, in the semantic layer, "
     "with its name, formula, grain, filters, owner and a plain description."),
    ("DTSD-8", "Dates and times", "Every timestamp is stored in UTC. A date with no time is stored as a date, never as "
     "text."),
]


def build(today: date) -> dict:
    return {
        "ca_data_policy": {i: {"id": i, "kind": "policy clause", "title": t, "text": x} for i, t, x in POLICY},
        "ca_data_standards": {i: {"id": i, "kind": "data standard", "title": t, "text": x} for i, t, x in STANDARDS},
    }


def counts(d: dict) -> dict:
    return {"data pages": len(d.get("ca_data_policy", {})) + len(d.get("ca_data_standards", {}))}


EVENTS: dict = {}
