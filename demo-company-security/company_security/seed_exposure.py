"""Seed of the exposure management system, the base: the assets.

A part adds its own records beside these, each in a module seed_exposure_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "ex_assets"
FIELDS = ("id", "name", "kind", "product", "version", "criticality", "internet_facing", "owner_id")
# asset: id, name, kind, product, version, criticality, internet_facing, owner_id
ROWS = [
    ("SEAS-1", "Remote access gateway", "appliance", "Corvane VPN", "9.2.1", "critical", True, "EMP-3018"),
    ("SEAS-2", "Customer order portal", "web application", "Tessaly web server", "2.8.4", "critical", True, "EMP-3039"),
    ("SEAS-3", "ERP application server", "server", "Merrow ERP", "14.1", "critical", False, "EMP-3002"),
    ("SEAS-4", "ERP database server", "server", "Velmora database", "12.6", "critical", False, "EMP-3002"),
    ("SEAS-5", "Payroll and HR server", "server", "Quillon HR suite", "7.3", "high", False, "EMP-3014"),
    ("SEAS-6", "Mail relay", "server", "Ostrel mail relay", "5.0.2", "high", True, "EMP-3018"),
    ("SEAS-7", "Northgate file server", "server", "Tessaly file services", "3.1", "high", False, "EMP-3019"),
    ("SEAS-8", "Warehouse scanner hub", "server", "Kellan device hub", "4.4", "medium", False, "EMP-3033"),
    ("SEAS-9", "Press line controller", "industrial controller", "Strake line controller", "2.0", "high", False, "EMP-3024"),
    ("SEAS-10", "Backup server", "server", "Dunmere backup", "8.2", "high", False, "EMP-3135"),
    ("SEAS-11", "Company website", "web application", "Tessaly web server", "2.9.0", "medium", True, "EMP-3039"),
    ("SEAS-12", "Test laboratory workstation", "workstation", "Corvane desktop", "23.4", "low", False, "EMP-3028"),
    ("SEAS-13", "Service planning app", "web application", "Pellow planner", "6.1", "medium", False, "EMP-3054"),
    ("SEAS-14", "Directory server", "server", "Kestle directory", "11.0", "critical", False, "EMP-3018"),
    ("SEAS-15", "Ferry Row print server", "server", "Dunmere print services", "2.2", "low", False, "EMP-3135"),
    ("SEAS-16", "Sales laptop pool", "laptops", "Corvane desktop", "23.2", "medium", False, "EMP-3039"),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"assets": len(d.get(SET, {}))}


EVENTS: dict = {}
