"""Seed of the MES: the records of the company's manufacturing execution system. Each agent that works on MES records
adds its record sets here, from a seed module of its own listed in PARTS, and its arrivals in EVENTS."""

from __future__ import annotations

from datetime import date

from .seed_mes_downtime import build_downtime

PARTS: list = [build_downtime]
EVENTS: dict = {}


def build_mes(today: date) -> dict:
    data: dict = {}
    for part in PARTS:
        data.update(part(today))
    return data


def counts(d: dict) -> dict:
    return {"stoppages recorded": len(d.get("mes_stoppages", {}))}
