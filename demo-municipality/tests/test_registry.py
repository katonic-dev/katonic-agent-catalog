"""The registry: the fixed city register. Every figure of scenarios/registry.md proved against the service."""
from datetime import date
from pathlib import Path

from municipality_demo.seed import build_all
from municipality_demo.seed_registry import (business_of_premises, days_past_due, money_owed_by, owner_of,
                                             vulnerability_of)
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "registry.md"
README = Path(__file__).resolve().parent.parent / "scenarios" / "registry-readme.md"
OPS = {"list_premises", "get_premises", "list_businesses", "get_business", "list_residents", "get_resident", "list_staff",
       "get_staff_member", "list_money_owed"}


def get(client, path, status=200):
    r = client.get(f"/registry{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_the_register_holds_the_fixed_records_and_those_group_1_adds():
    d = build_all(TODAY_D)
    assert len(d["rg_premises"]) == 25 + 19 + 19 and len(d["rg_businesses"]) == 23 + 21 and len(d["rg_residents"]) == 30 + 20 + 26 + 2  # group 2 adds 19 and 20; group 3 adds 19, 21 and 26; the contact centre 2
    assert sorted(d["rg_staff"]) == [f"STF-40{n}" for n in range(1, 7)] + [f"STF-4{n}" for n in range(10, 28)]  # group 3 adds STF-410 to STF-427
    assert sorted(d["rg_money_owed"]) == ["OWE-1501", "OWE-1503", "OWE-1505", "OWE-1510", "OWE-1512", "OWE-1550", "OWE-1552", "OWE-1556"]  # the last three added by group 3
    assert sorted(d["rg_interest_declarations"]) == ["DEC-451", "DEC-452", "DEC-455", "DEC-456", "DEC-457"] + [f"DEC-46{n}" for n in range(1, 7)]  # group 3
    fixed = {"PRM-1104": ("14 Quay Street", "Old Harbour", "mixed use", True),
             "PRM-1107": ("3 Rope Walk", "Kiln Quarter", "commercial", False),
             "PRM-1111": ("22 Saltmarsh Lane", "Saltmarsh", "residential", False),
             "PRM-1115": ("Unit 6, Northgate Trading Estate", "Northgate", "industrial", False),
             "PRM-1118": ("41 Ferry Row", "Ferry Row", "mixed use", False)}
    for pid, (address, district, zone, heritage) in fixed.items():
        p = d["rg_premises"][pid]
        assert (p["address"], p["district"], p["zone"], p["heritage_area"]) == (address, district, zone, heritage)
    assert [p for p in d["rg_premises"] if d["rg_premises"][p]["heritage_area"]] == ["PRM-1104", "PRM-1138", "PRM-1142", "PRM-1191", "PRM-1190"]  # the last two added by group 2


def test_the_owners_of_the_fixed_businesses(client):
    owners = {"BUS-2101": ("RES-3101", [("RES-3101", 100)]), "BUS-2104": ("RES-3104", [("RES-3104", 60), ("RES-3105", 40)]),
              "BUS-2108": ("RES-3108", [("RES-3108", 60), ("RES-3109", 40)]), "BUS-2111": ("RES-3111", []),
              "BUS-2115": ("RES-3133", [("RES-3133", 100)])}
    for bid, (owner, shares) in owners.items():
        b = get(client, f"/businesses/{bid}")
        assert b["owner_resident_id"] == owner
        assert [(o["resident_id"], o["share_percent"]) for o in b["beneficial_owners"]] == shares
    trust = get(client, "/businesses/BUS-2111")
    assert trust["owner_of_record_basis"] == "the chair of trustees" and trust["premises_id"] == "PRM-1140"
    assert trust["added_by_the_authority"]["beneficial_owners_sentence"] == "The registry records no beneficial owner of BUS-2111."


def test_a_business_read_gives_its_history_owners_and_money_owed(client):
    greens = get(client, "/businesses/BUS-2115")
    assert greens["history"][-1]["event"] == ("Owner changed from RES-3115 Bram Ostler to RES-3133 Juno Ostler on 1 Oct 2026.")
    assert greens["added_by_the_authority"]["owner"]["name"] == "Juno Ostler"
    bakery = get(client, "/businesses/BUS-2121")["added_by_the_authority"]
    assert bakery["money_owed_by_the_business_or_its_owner"][0]["standing"] == "unpaid, not past due"
    assert bakery["other_businesses_of_the_owner"] == ["BUS-2122"]
    takeaway = get(client, "/businesses/BUS-2123")["added_by_the_authority"]
    assert takeaway["money_owed_sentence"] == ("1 entry unpaid past the due date: OWE-1505, a fine of USD 600 due 2 Oct 2026, "
                                               "is unpaid and 59 days past its due date.")
    cart = get(client, "/businesses/BUS-2124")["added_by_the_authority"]
    assert cart["premises"] is None and cart["premises_sentence"] == "The registry holds no premises for BUS-2124."


def test_money_owed_with_its_standing_and_days_past_due(client):
    every = {o["id"]: o for o in get(client, "/money-owed")["items"]}
    assert (every["OWE-1501"]["standing"], every["OWE-1501"]["days_past_due"]) == ("paid", 0)
    assert every["OWE-1503"]["sentence"] == ("OWE-1503, an unpaid fee of USD 85, is due on 30 Nov 2026, the day of the check, "
                                             "and is not past its due date.")
    assert (every["OWE-1505"]["days_past_due"], every["OWE-1510"]["days_past_due"]) == (59, 61)
    assert every["OWE-1510"]["party_name"] == "Northgate Tyre Centre"
    via_owner = get(client, "/money-owed?party_id=BUS-2123")
    assert [o["id"] for o in via_owner["items"]] == ["OWE-1505"]
    unpaid = get(client, "/money-owed?unpaid_only=true")
    assert [o["id"] for o in unpaid["items"]] == ["OWE-1503", "OWE-1505", "OWE-1510", "OWE-1550", "OWE-1552"]  # the last two added by group 3
    none = get(client, "/money-owed?party_id=BUS-2136")
    assert none["count"] == 0 and none["sentence"] == "Looked for: party BUS-2136. The registry holds no money owed that matches."


def test_a_resident_with_the_vulnerability_flag(client):
    r = get(client, "/residents/RES-3131")
    assert r["vulnerability_flag"] is True and r["vulnerability_reason"] == "a registered disability"
    assert r["premises_id"] == "PRM-1123"
    assert r["added_by_the_authority"]["vulnerability_sentence"] == ("The registry flags RES-3131 Ilse Marrow as vulnerable: a "
                                                                      "registered disability.")
    plain = get(client, "/residents/RES-3141")
    assert plain["vulnerability_flag"] is False and plain["added_by_the_authority"]["vulnerability_sentence"] == (
        "The registry records no vulnerability flag for RES-3141.")
    assert get(client, "/residents/RES-3148")["vulnerability_reason"] == "lives alone, aged over 80"


def test_premises_reads_and_searches(client):
    p = get(client, "/premises/prm-1104")
    assert p["id"] == "PRM-1104" and p["heritage_consents"][0]["use"] == "restaurant"
    assert p["heritage_consents"][0]["issued_written_out"] == "3 Aug 2026"
    added = p["added_by_the_authority"]
    assert added["businesses_here"] == [{"id": "BUS-2101", "trading_name": "Harbourlight Kitchen", "status": "trading"}]
    assert [a["id"] for a in added["adjoining_premises_written_out"]] == ["PRM-1138", "PRM-1142"]
    assert get(client, "/premises/PRM-1123")["added_by_the_authority"]["residents_here"][0]["vulnerability_flag"] is True
    assert [x["id"] for x in get(client, "/premises?q=Quay zebra")["items"]] == ["PRM-1104", "PRM-1138", "PRM-1142"]
    assert get(client, "/premises?zone=Industrial")["count"] == 3 + 12  # group 3 adds 12
    assert get(client, "/premises?district=old harbour")["count"] == 3 + 2  # group 2 adds PRM-1190 and PRM-1191
    assert get(client, "/premises")["count"] == 25 + 19 + 19
    none = get(client, "/premises?q=zebra")
    assert none["count"] == 0 and none["sentence"] == "Looked for: any of the words zebra. The registry holds no premises that match."


def test_lists_of_businesses_residents_and_staff(client):
    assert [b["id"] for b in get(client, "/businesses?owner_id=RES-3121")["items"]] == ["BUS-2121", "BUS-2122"]
    assert [b["id"] for b in get(client, "/businesses?q=noodle bakery")["items"]] == ["BUS-2121", "BUS-2124"]
    assert [r["id"] for r in get(client, "/residents?q=Ostler")["items"]] == ["RES-3115", "RES-3133"]
    assert [s["name"] for s in get(client, "/staff?role=Licensing Officer")["items"]] == ["Rhea Tollan"]
    s = get(client, "/staff/STF-404")
    assert s["role"] == "environmental health manager" and s["added_by_the_authority"]["interest_declarations"] == []


def test_a_record_the_registry_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path, kind, ident in (("/premises/PRM-1199", "premises", "PRM-1199"), ("/premises/NOPE", "premises", "NOPE"),
                              ("/businesses/BUS-2199", "business", "BUS-2199"), ("/residents/RES-3199", "resident", "RES-3199"),
                              ("/staff/STF-499", "staff member", "STF-499")):
        body = get(client, path, 404)
        assert body["detail"].startswith(f"No {kind} with id {ident}.") and body["applied"] is False


def test_the_helpers_other_systems_import():
    d = build_all(TODAY_D)
    assert owner_of(d, "BUS-2115")["id"] == "RES-3133" and owner_of(d, "BUS-2199") is None
    assert [b["id"] for b in business_of_premises(d, "PRM-1104")] == ["BUS-2101"] and business_of_premises(d, None) == []
    assert [o["id"] for o in money_owed_by(d, "BUS-2123", "RES-3123")] == ["OWE-1505"]
    assert days_past_due(d["rg_money_owed"]["OWE-1503"], TODAY) == 0
    assert vulnerability_of(d, "RES-3131")["reason"] == "a registered disability" and vulnerability_of(d, "RES-3141") is None
    assert owner_of({}, "BUS-2101") is None and money_owed_by({}, "BUS-2101") == []


def test_every_registry_operation_reads(client):
    doc = client.get("/registry/openapi.json").json()
    ops = {op["operationId"]: m for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == OPS and set(ops.values()) == {"get"}


def test_no_sentence_the_registry_returns_holds_a_field_name(client):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [get(client, "/premises?q=zebra"), get(client, "/money-owed"), get(client, "/premises/PRM-1199", 404)]
    for bid in ("BUS-2101", "BUS-2111", "BUS-2115", "BUS-2121", "BUS-2123", "BUS-2124"):
        answers.append(get(client, f"/businesses/{bid}"))
    for text in (t for a in answers for t in values(a)):
        if " " in text:
            assert "_" not in text, text


def test_the_scenarios_file_holds_the_register():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Registry (system: registry)")
    for cid in ("PRM-1104", "PRM-1199", "BUS-2111", "BUS-2199", "RES-3131", "RES-3148", "OWE-1503", "59 days", "61 days",
                "a registered disability", "STF-406"):
        assert cid in text, cid
    assert "| registry | /registry |" in README.read_text(encoding="utf-8")


def test_a_beneficial_owner_who_is_not_a_resident_is_named(client):
    b = get(client, "/businesses/BUS-2159")["added_by_the_authority"]
    assert b["beneficial_owners_sentence"] == "Lene Asmussen (CPR 210477-5512, not a resident) 100 percent"
    assert b["beneficial_owners_named"] == [{"resident_id": None, "name": "Lene Asmussen", "share_percent": 100}]
    d = build_all(TODAY_D)
    for bid, rec in d["rg_businesses"].items():
        if rec.get("beneficial_owners"):
            assert "None" not in get(client, f"/businesses/{bid}")["added_by_the_authority"]["beneficial_owners_sentence"]


def test_the_pages_count_what_the_register_holds():
    d = build_all(TODAY_D)
    n = {k: len(d[f"rg_{k}"]) for k in ("premises", "businesses", "residents", "staff", "money_owed")}
    assert n["money_owed"] == 8
    assert (f"It holds {n['premises']} premises, {n['businesses']} businesses, {n['residents']} residents, {n['staff']} staff "
            "members, eight entries of money owed") in SCENARIOS.read_text(encoding="utf-8")
    note = README.read_text(encoding="utf-8")
    for words in (f"{n['premises']} premises with", f"{n['businesses']} businesses with", f"{n['residents']} residents with",
                  f"{n['staff']} staff;"):
        assert words in note, words
