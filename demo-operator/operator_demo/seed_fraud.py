"""Seed data for the fraud system. It is built in three parts, each in a file of its own:
the fraud patterns and the flagged accounts, the SIM swap requests, and the scam reports."""

from __future__ import annotations

from datetime import date

from . import seed_fraud_patterns, seed_fraud_scams, seed_fraud_swaps
from .seed_customer import build_customer

PARTS = (seed_fraud_patterns, seed_fraud_swaps, seed_fraud_scams)


def build_fraud(today: date) -> dict:
    people = build_customer(today)  # the same records the customer system serves, for a part that needs them while building
    data: dict = {}
    for part in PARTS:
        made = part.build_part(today, people)
        clash = set(made) & set(data)
        if clash:
            raise ValueError(f"Two parts of the fraud system use the same record set name: {sorted(clash)}")
        data.update(made)
    return data


def counts(d: dict) -> dict:
    out: dict = {}
    for part in PARTS:
        out.update(part.counts(d))
    return out


EVENTS: dict = {}
for _part in PARTS:
    EVENTS.update(getattr(_part, "EVENTS", {}))
