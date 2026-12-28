"""The registry: the fixed register of finance/spec/01-payables.md proved against the service, the helpers other systems
import, and the scenarios file."""
from datetime import date
from pathlib import Path

from company_demo.seed import build_all
from company_demo.seed_registry import approver_limit, covers, management_line, named
from conftest import H, TODAY

ROOT = Path(__file__).resolve().parent.parent
D = build_all(date.fromisoformat(TODAY))


def get(client, path, status=200):
    r = client.get(f"/registry{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_the_register_holds_what_the_area_file_fixes():
    assert sorted(D["rg_entities"]) == ["ENT-1", "ENT-2", "ENT-3"]
    assert len(D["rg_departments"]) == 15 and len(D["rg_cost_centres"]) == 30
    hr_1 = ["EMP-3100", "EMP-3101", "EMP-3103", "EMP-3105", "EMP-3108", "EMP-3109"] + [f"EMP-{n}" for n in range(3131, 3138)]
    hr_3 = ([f"EMP-{n}" for n in range(3240, 3247)] + [f"EMP-{n}" for n in range(3250, 3256)]
            + [f"EMP-{n}" for n in range(3260, 3263)] + [f"EMP-{n}" for n in range(3265, 3268)])
    assert ([f"EMP-{n}" for n in range(3001, 3061)] + ["EMP-3150", "EMP-3151", "EMP-3152", "EMP-3153", "EMP-3170"]
            + hr_1 + hr_3 + [f"EMP-{n}" for n in range(3200, 3221)] + ["EMP-3300", "EMP-3301", "EMP-3302"]
            + [f"EMP-{n}" for n in range(3325, 3329)]  # procurement group 2
            + [f"EMP-{n}" for n in range(3350, 3359)]  # sales group 1
            + [f"EMP-{n}" for n in range(3380, 3392)]  # customer service group 1
            + [f"EMP-{n}" for n in range(3440, 3447)]  # legal group 1
            + [f"EMP-{n}" for n in range(3470, 3473)]  # marketing
            == list(D["rg_employees"]))
    assert ([f"VEN-{n}" for n in range(501, 541)] + [f"VEN-{n}" for n in range(560, 572)]
            + [f"VEN-{n}" for n in range(590, 594)] == list(D["rg_vendors"]))
    assert [f"CUS-{n}" for n in range(601, 621)] + [f"CUS-{n}" for n in range(640, 645)] == list(D["rg_customers"])
    assert [f"AL-{n}" for n in range(1, 10)] == list(D["rg_approval_limits"])
    assert {b["name"] for b in D["rg_banks"].values()} == {"Marrowgate Bank", "Kesterby Bank", "Calvaro Commerce Bank",
                                                           "Ostrenia Union Bank"}
    for emp in ("EMP-4299", "EMP-3061", "EMP-3099"):
        assert emp not in D["rg_employees"]


def test_the_limits_each_employee_holds_are_the_area_files():
    want = {"EMP-3001": ["AL-5", "AL-6", "AL-9"], "EMP-3002": ["AL-4", "AL-7", "AL-9"], "EMP-3003": ["AL-3", "AL-9"],
            "EMP-3004": ["AL-1"], "EMP-3007": [], "EMP-3011": ["AL-3", "AL-9"], "EMP-3014": ["AL-5"], "EMP-3025": ["AL-2"],
            "EMP-3060": ["AL-5", "AL-8"], "EMP-3026": []}
    for emp, limits in want.items():
        assert D["rg_employees"][emp]["limits"] == limits, emp
    assert D["rg_employees"]["EMP-3027"]["cost_centre_id"] == "CC-110"
    assert D["rg_employees"]["EMP-3016"]["cost_centre_id"] == "CC-103"
    assert D["rg_employees"]["EMP-3001"]["start_date"] == "2019-02-04"
    assert D["rg_employees"]["EMP-3060"]["manager_id"] is None


def test_the_approver_limit_helper():
    assert approver_limit(D, "EMP-3025", "purchase orders")["up_to"] == 5000.0
    assert approver_limit(D, "EMP-3001", "purchase orders")["limit_id"] == "AL-6"
    assert approver_limit(D, "EMP-3060", "purchase orders")["no_upper_limit"] is True
    assert approver_limit(D, "EMP-3002", "payments")["up_to"] == 250000.0
    assert approver_limit(D, "EMP-3002", "manual journals")["up_to"] == 500000.0
    assert approver_limit(D, "EMP-3001", "manual journals")["no_upper_limit"] is True
    assert approver_limit(D, "EMP-3003", "manual journals")["up_to"] == 50000.0
    assert approver_limit(D, "EMP-3015", "offers")["up_to"] == 20000.0
    assert approver_limit(D, "EMP-3007", "expense claims")["limit_id"] is None
    assert approver_limit(D, "EMP-3027", "purchase orders", "2025-01-01")["limit_id"] is None  # before the start date
    lim = approver_limit(D, "EMP-3020", "purchase orders")
    assert covers(lim, 20000.0) and not covers(lim, 20000.01)  # an amount equal to a limit is within it
    assert [m["id"] for m in management_line(D, "EMP-3004")] == ["EMP-3003", "EMP-3002", "EMP-3001", "EMP-3060"]
    assert named(D, "VEN-503") == "Hesketh Pipe and Fitting (VEN-503)" and named(D, "NOPE") == "NOPE"


def test_employees_through_the_service(client):
    e = get(client, "/employees/EMP-3025")
    a = e["added_by_the_company"]
    assert e["id"] == "EMP-3025" and e["grade"] == "G4" and a["manager"] == "Leopold Harnett (EMP-3024)"
    assert a["start_date_written_out"] == "23 Mar 2015" and a["direct_reports"] == ["EMP-3026", "EMP-3027", "EMP-3240",
                                                                                         "EMP-3250", "EMP-3255"]
    assert [x["id"] for x in a["management_line_upward"]] == ["EMP-3024", "EMP-3023", "EMP-3060"]
    assert {x["kind"]: x["up_to"] for x in a["limits_by_kind"]} == {"purchase orders": 5000.0, "expense claims": 5000.0}
    assert get(client, "/employees/EMP-3060")["added_by_the_company"]["manager"] == "none (reports to the board)"
    assert "EMP-4299" in get(client, "/employees/EMP-4299", 404)["detail"]
    assert get(client, "/employees?department_id=DEP-11")["count"] == 18
    assert {x["id"] for x in get(client, "/employees?q=buyer treasury")["items"]} == {"EMP-3010", "EMP-3021", "EMP-3022", "EMP-3150",
                                                                                    "EMP-3302"}
    assert get(client, "/employees?manager_id=EMP-3003")["count"] == 4
    nothing = get(client, "/employees?q=astronaut")
    assert nothing["count"] == 0 and "holds no employee" in nothing["sentence"]


def test_vendors_customers_cost_centres_and_the_matrix(client):
    v = get(client, "/vendors/VEN-503")
    assert v["terms"] == "2% 10, net 30" and v["discount_percent"] == 2.0 and v["net_days"] == 30
    assert v["on_the_non_po_list"] is False and get(client, "/vendors/VEN-521")["on_the_non_po_list"] is True
    assert "2% of the gross off" in v["added_by_the_company"]["terms_in_words"]
    assert {x["id"] for x in get(client, "/vendors?country=Ostrenia")["items"]} == {"VEN-506", "VEN-540"}
    assert "VEN-599" in get(client, "/vendors/VEN-599", 404)["detail"]
    assert get(client, "/customers/CUS-617")["country"] == "Calvaro"
    assert "CUS-699" in get(client, "/customers/CUS-699", 404)["detail"]
    assert get(client, "/customers?buys_from=ENT-1")["count"] == 6
    cc = get(client, "/cost-centres?department_id=DEP-24")
    assert [x["id"] for x in cc["items"]] == ["CC-127", "CC-128"] and cc["items"][0]["manager_id"] == "EMP-3054"
    m = get(client, "/approval-matrix?employee_id=EMP-3025&kind=purchase orders&amount=6200")
    lim = m["added_by_the_company"]["limits"][0]
    assert m["count"] == 9 and lim["limit_id"] == "AL-2" and lim["covers_the_amount"] is False and lim["amount_over"] == 1200.0
    assert get(client, "/approval-matrix?employee_id=EMP-3020&kind=purchase order&amount=20000")[
        "added_by_the_company"]["limits"][0]["covers_the_amount"] is True
    assert get(client, "/approval-matrix?employee_id=EMP-3099", 404)


def test_the_matrix_refuses_what_it_cannot_read(client):
    path = "/registry/approval-matrix"
    for q in ({"on": "yesterday"}, {"on": "2026-99-99"}, {"on": "9999-12"}, {"on": "0000-10"}, {"amount": "nan"},
              {"amount": "inf"}, {"amount": "-1"}, {"kind": "holidays"}):
        for who in ({"employee_id": "EMP-3025"}, {}):
            r = client.get(path, headers=H, params={**who, **q})
            assert r.status_code == 422 and r.json()["applied"] is False, (q, r.text)
    refused = get(client, "/approval-matrix?kind=holidays", 422)["detail"]
    assert "purchase orders, expense claims, requisitions, offers, payments, manual journals" in refused
    assert "nothing was saved" in refused
    for on in ("30 Nov 2026", "2026-11-30", "today", "-", ""):
        a = get(client, f"/approval-matrix?employee_id=EMP-3025&kind=Purchase_Order&amount=5000&on={on}")["added_by_the_company"]
        assert a["date_read"] == TODAY and a["limits"][0]["covers_the_amount"] is True, on


def test_every_operation_reads_and_none_writes(client):
    doc = client.get("/registry/openapi.json").json()
    methods = [m for item in doc["paths"].values() for m in item]
    assert set(methods) == {"get"} and len(methods) == 8


def test_the_scenarios_file_holds_the_register():
    text = (ROOT / "scenarios" / "registry.md").read_text(encoding="utf-8")
    assert text.startswith("## Registry (system: registry)")
    for x in ("EMP-3001", "EMP-3060", "VEN-501", "VEN-540", "CUS-601", "CUS-620", "AL-1", "AL-9", "EMP-4299", "VEN-599",
              "CUS-699", "Marrowgate Bank", "Ostrenia Union Bank", "approver_limit"):
        assert x in text, x
    for book in ("rg_vendors", "rg_customers"):
        assert {f"| {x['id']} | {x['name']} |" for x in D[book].values()} <= {
            " | ".join(line.split(" | ")[:2]) + " |" for line in text.splitlines()}, book
    row = (ROOT / "scenarios" / "registry-readme.md").read_text(encoding="utf-8")
    assert f"{len(D['rg_vendors'])} vendors (VEN-501" in row and f"{len(D['rg_customers'])} customers (CUS-601" in row
    assert "| registry | /registry |" in (ROOT / "scenarios" / "registry-readme.md").read_text(encoding="utf-8")
