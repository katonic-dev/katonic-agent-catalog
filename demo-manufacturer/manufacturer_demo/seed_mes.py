"""Seed of the MES: the records of the company's manufacturing execution system. Each agent that works on MES records
adds its record sets here, from a seed module of its own listed in PARTS, and its arrivals in EVENTS."""

from __future__ import annotations

from datetime import date

from .seed_mes_batch import batch_record_closed, build_batch
from .seed_mes_downtime import build_downtime
from .seed_mes_scrap import build_scrap
from .seed_mes_shift import build_shift
from .seed_mes_trace import build_trace, lot_held

PARTS: list = [build_downtime, build_scrap, build_batch, build_shift, build_trace]
EVENTS: dict = {"batch-record-closed": batch_record_closed, "lot-held-as-suspect": lot_held}


def build_mes(today: date) -> dict:
    data: dict = {}
    for part in PARTS:
        data.update(part(today))
    return data


def counts(d: dict) -> dict:
    return {"stoppages recorded": len(d.get("mes_stoppages", {})),
            "scrap entries recorded": len(d.get("mes_scrap_entries", {})),
            "batch records closed": len(d.get("mes_batch_records", {})),
            "quality holds open": sum(1 for x in d.get("mes_holds", {}).values() if x["status"] == "open")}
