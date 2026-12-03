"""Seed of the QMS: the records of the company's quality management system. Each agent that works on QMS records adds
its record sets here, from a seed module of its own listed in PARTS, and its arrivals in EVENTS."""

from __future__ import annotations

from datetime import date

from .seed_qms_ncr import build_ncr, non_conformance_raised

PARTS: list = [build_ncr]
EVENTS: dict = {"non-conformance-raised": non_conformance_raised}


def build_qms(today: date) -> dict:
    data: dict = {}
    for part in PARTS:
        data.update(part(today))
    return data


def counts(d: dict) -> dict:
    return {"non-conformance reports open": sum(1 for x in d.get("qms_ncrs", {}).values() if x["status"] == "open")}
