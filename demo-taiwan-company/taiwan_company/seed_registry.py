"""Seed of the registry system: the group's entities, departments, the staff the records name, and the counterparties
(往來單位) the company buys from and sells to.

榕汐集團 has about 1,500 staff. The register holds the people the records of the systems name, not every member of
staff. Every system reads the register and none changes it. A start date is built from the company date, so every
date moves with it.

The helpers at the end (employee_of, named, counterparty_of, entity_of, department_of) are what the systems import.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

SYSTEM = "registry"

# entity id, name, what it does
ENTITIES = [
    ("RNB-1", "榕汐集團股份有限公司", "集團母公司，負責集團的投資、財務與法務管理"),
    ("RNB-2", "榕汐精密機械股份有限公司", "集團旗下製造公司，生產CNC工具機主軸、自動化設備及其零組件"),
    ("RNB-3", "榕汐國際貿易股份有限公司", "集團旗下貿易公司，經營工業材料與包裝材料的買賣"),
]

# department id, name, entity, head
DEPARTMENTS = [
    ("RND-1", "總經理室", "RNB-1", "RNE-1000"),
    ("RND-2", "法務部", "RNB-1", "RNE-1001"),
    ("RND-3", "採購部", "RNB-2", "RNE-1101"),
    ("RND-4", "業務部", "RNB-3", "RNE-1201"),
    ("RND-5", "財務部", "RNB-1", "RNE-1301"),
    ("RND-6", "行政部", "RNB-1", "RNE-1401"),
    ("RND-7", "生產部", "RNB-2", "RNE-1501"),
    ("RND-8", "人力資源部", "RNB-1", "RNE-1601"),
]

# employee id, name, title, department, manager, days since joining (counted back from the company date)
EMPLOYEES = [
    ("RNE-1000", "黃柏翰", "總經理", "RND-1", None, 5480),
    ("RNE-1001", "陳怡蓁", "法務部主管", "RND-2", "RNE-1000", 3290),
    ("RNE-1002", "林冠廷", "法務專員", "RND-2", "RNE-1001", 1460),
    ("RNE-1003", "吳佩珊", "法務專員", "RND-2", "RNE-1001", 640),
    ("RNE-1101", "張家豪", "採購部經理", "RND-3", "RNE-1000", 2920),
    ("RNE-1102", "李宜靜", "採購專員", "RND-3", "RNE-1101", 910),
    ("RNE-1201", "王志明", "業務部經理", "RND-4", "RNE-1000", 2555),
    ("RNE-1202", "蔡承恩", "業務專員", "RND-4", "RNE-1201", 730),
    ("RNE-1301", "劉建宏", "財務部經理", "RND-5", "RNE-1000", 3650),
    ("RNE-1302", "楊雅婷", "費用會計", "RND-5", "RNE-1301", 1095),
    ("RNE-1303", "許淑芬", "應付帳款會計", "RND-5", "RNE-1301", 820),
    ("RNE-1401", "鄭文彥", "行政部經理", "RND-6", "RNE-1000", 4015),
    ("RNE-1402", "謝欣怡", "文書專員", "RND-6", "RNE-1401", 545),
    ("RNE-1501", "周俊傑", "生產部經理", "RND-7", "RNE-1000", 3105),
    ("RNE-1601", "郭佳穎", "人力資源部經理", "RND-8", "RNE-1000", 2190),
]

# counterparty id, name, role, days since the first deal (counted back from the company date)
COUNTERPARTIES = [
    ("RNP-201", "汀溪精工機械股份有限公司", "供應商", 2010),
    ("RNP-202", "棲澄包裝科技股份有限公司", "客戶", 1240),
    ("RNP-203", "霽川電子材料股份有限公司", "供應商", 860),
    ("RNP-204", "鶴汀倉儲設備有限公司", "供應商", 455),
    ("RNP-205", "嵐嶼精工機械股份有限公司", "客戶", 1580),
    ("RNP-206", "澄嶺化學原料股份有限公司", "供應商", 1330),
    ("RNP-207", "青崖辦公用品有限公司", "供應商", 1825),
    ("RNP-208", "泊澄旅行社股份有限公司", "供應商", 690),
    ("RNP-209", "硯溪包裝材料有限公司", "供應商", 380),
    ("RNP-210", "棠嶺輸送設備股份有限公司", "供應商", 260),
    ("RNP-211", "芷汀包裝製品有限公司", "供應商", 150),
]


def build(today: date) -> dict:
    return {
        "rg_entities": {e: {"id": e, "name": n, "what_it_does": w} for e, n, w in ENTITIES},
        "rg_departments": {d: {"id": d, "name": n, "entity_id": e, "head_id": h} for d, n, e, h in DEPARTMENTS},
        "rg_employees": {e: {"id": e, "name": n, "title": t, "department_id": dep, "manager_id": m,
                             "joined_on": d_ago(today, days)} for e, n, t, dep, m, days in EMPLOYEES},
        "rg_counterparties": {c: {"id": c, "name": n, "role": r, "first_deal_on": d_ago(today, days)}
                              for c, n, r, days in COUNTERPARTIES},
    }


def counts(d: dict) -> dict:
    return {"往來單位": len(d.get("rg_counterparties", {}))}


# ---------------------------------------------------------------- what the systems import

def employee_of(d: dict, ident) -> dict | None:
    return d.get("rg_employees", {}).get(str(ident or "").strip().upper())


def named(d: dict, ident) -> str:
    """An employee as a record names them: 林冠廷（RNE-1002，法務專員）."""
    e = employee_of(d, ident)
    return f"{e['name']}（{e['id']}，{e['title']}）" if e else str(ident)


def counterparty_of(d: dict, ident) -> dict | None:
    return d.get("rg_counterparties", {}).get(str(ident or "").strip().upper())


def entity_of(d: dict, ident) -> dict | None:
    return d.get("rg_entities", {}).get(str(ident or "").strip().upper())


def department_of(d: dict, ident) -> dict | None:
    return d.get("rg_departments", {}).get(str(ident or "").strip().upper())
