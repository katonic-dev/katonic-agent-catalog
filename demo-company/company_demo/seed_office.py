"""Seed of the office system, record sets starting of_: the records the office pack's agents read, the ones every team
uses. This file joins the three parts:

- seed_office_meetings: meetings already held, MTG-6501 to MTG-6506, each with its invitation and its transcript.
- seed_office_documents: documents sent for a second reading, DOC-6601 to DOC-6605, each as headings and paragraphs.
- seed_office_reports: written progress reports to the Tarnwell Community Fund, PGR-6701 to PGR-6706, each with the
  documents sent with it (ATT-6711 to ATT-6763).

The office system holds no rules: what a meeting decided, what a document lacks and whether a report's statement is
borne out are read by the agents. People are named by their ids in the register (seed_registry.py), which the office
system reads and does not change. An id held by two parts in one record set stops the build.
"""

from __future__ import annotations

import json
from datetime import date

from . import seed_office_documents as documents
from . import seed_office_meetings as meetings
from . import seed_office_reports as reports

PARTS = [(meetings, meetings.build_meetings), (documents, documents.build_documents), (reports, reports.build_reports)]


def build_office(today: date) -> dict:
    data: dict = {}
    for module, build in PARTS:
        for name, records in build(today).items():
            held = data.setdefault(name, {})
            twice = set(held) & set(records)
            if twice:
                raise ValueError(f"{module.__name__} gives ids another office part holds in {name}: {sorted(twice)}")
            held.update(records)
    return json.loads(json.dumps(data))  # no record shares an object with another


def counts(d: dict) -> dict:
    out: dict = {}
    for module, _ in PARTS:
        out.update(module.counts(d))
    return out


EVENTS: dict = {}
