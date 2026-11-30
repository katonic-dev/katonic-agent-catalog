"""Procurement, part 2 (group 2, procurement/spec/02-suppliers.md): the supplier desk. A stub until group 2 builds it.

Group 2 replaces this file: build_suppliers(today) returns its pc_ record sets, counts(d) its counts, EVENTS its arrivals.
A record set it shares with another part (pc_rules, pc_catalogue_items, pc_contract_price_lines) is merged by id in
seed_procurement; an id held twice stops the build.
"""

from __future__ import annotations

from datetime import date


def build_suppliers(today: date) -> dict:
    return {}


def counts(d: dict) -> dict:
    return {}


EVENTS: dict = {}
