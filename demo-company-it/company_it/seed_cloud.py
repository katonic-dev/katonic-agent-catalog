"""Seed of the cloud system, the base: the company's cloud accounts with their owners, and the price list of the sizes
it runs.

The cloud system is where cloud cost management keeps its records. A part adds its own records beside these, each in a
module seed_cloud_<part>.py, found by file name: resources with their use, daily costs, commitments, deployments. A part
never changes a record of this file. The cloud provider is simulated and so is every price.
"""

from __future__ import annotations

from datetime import date

# cloud account, name, environment, owner, cost centre it is charged to by default
ACCOUNTS = [
    ("CLA-1", "Production", "production", "EMP-3603", "CC-105"),
    ("CLA-2", "Staging", "staging", "EMP-3606", "CC-106"),
    ("CLA-3", "Development", "development", "EMP-3606", "CC-106"),
    ("CLA-4", "Data platform", "production", "EMP-3603", "CC-105"),
]

# size, virtual processors, memory in GB, price per hour in USD
SIZES = [
    ("vm-2x8", 2, 8, 0.096), ("vm-4x16", 4, 16, 0.192), ("vm-8x32", 8, 32, 0.384), ("vm-16x64", 16, 64, 0.768),
    ("vm-32x128", 32, 128, 1.536), ("db-4x32", 4, 32, 0.476), ("db-8x64", 8, 64, 0.952), ("db-16x128", 16, 128, 1.904),
]


def build_cloud(today: date) -> dict:
    return {
        "cl_accounts": {a: {"id": a, "name": n, "environment": e, "owner_id": o, "default_cost_centre_id": c}
                        for a, n, e, o, c in ACCOUNTS},
        "cl_prices": {s: {"size": s, "processors": p, "memory_gb": m, "price_per_hour": price} for s, p, m, price in SIZES},
    }


def build(today: date) -> dict:
    return build_cloud(today)


def counts(d: dict) -> dict:
    return {"cloud accounts": len(d.get("cl_accounts", {}))}


EVENTS: dict = {}
