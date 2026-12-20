"""Seed of the registry system: the group's entities, departments, the staff the records name, and the counterparties
(往来单位) the company buys from and sells to.

澜川集团 has about 1,500 staff. The register holds the people the records of the systems name, not every member of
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
    ("LCG-1", "澜川集团有限公司", "集团母公司，负责集团的投资、财务与法务管理"),
    ("LCG-2", "澜川智能装备有限公司", "集团下属制造企业，生产数控机床及自动化装备，并以“澜悦”品牌生产和销售小家电"),
    ("LCG-3", "澜川国际贸易有限公司", "集团下属贸易企业，经营工业材料与包装材料的购销"),
]

# department id, name, entity, head
DEPARTMENTS = [
    ("LCD-1", "总经理办公室", "LCG-1", "LCE-1000"),
    ("LCD-2", "法务部", "LCG-1", "LCE-1001"),
    ("LCD-3", "采购部", "LCG-2", "LCE-1101"),
    ("LCD-4", "销售部", "LCG-3", "LCE-1201"),
    ("LCD-5", "财务部", "LCG-1", "LCE-1301"),
    ("LCD-6", "综合办公室", "LCG-1", "LCE-1401"),
    ("LCD-7", "生产部", "LCG-2", "LCE-1501"),
    ("LCD-8", "人力资源部", "LCG-1", "LCE-1601"),
    ("LCD-9", "品牌营销部", "LCG-2", "LCE-1701"),
    ("LCD-10", "售后服务部", "LCG-2", "LCE-1801"),
]

# employee id, name, title, department, manager, days since joining (counted back from the company date)
EMPLOYEES = [
    ("LCE-1000", "郑怀远", "总经理", "LCD-1", None, 5480),
    ("LCE-1001", "周婉清", "法务部负责人", "LCD-2", "LCE-1000", 3290),
    ("LCE-1002", "林思远", "法务专员", "LCD-2", "LCE-1001", 1460),
    ("LCE-1003", "唐若溪", "法务专员", "LCD-2", "LCE-1001", 640),
    ("LCE-1101", "陈启航", "采购部经理", "LCD-3", "LCE-1000", 2920),
    ("LCE-1102", "宋雨桐", "采购专员", "LCD-3", "LCE-1101", 910),
    ("LCE-1201", "许嘉宁", "销售部经理", "LCD-4", "LCE-1000", 2555),
    ("LCE-1202", "方立诚", "销售专员", "LCD-4", "LCE-1201", 730),
    ("LCE-1301", "顾明哲", "财务部经理", "LCD-5", "LCE-1000", 3650),
    ("LCE-1302", "沈佳怡", "费用会计", "LCD-5", "LCE-1301", 1095),
    ("LCE-1303", "韩书瑶", "应付会计", "LCD-5", "LCE-1301", 820),
    ("LCE-1401", "罗文博", "综合办公室主任", "LCD-6", "LCE-1000", 4015),
    ("LCE-1402", "白若琳", "文秘", "LCD-6", "LCE-1401", 545),
    ("LCE-1501", "何志远", "生产部经理", "LCD-7", "LCE-1000", 3105),
    ("LCE-1601", "梁晓峰", "人力资源部经理", "LCD-8", "LCE-1000", 2190),
    ("LCE-1701", "苏映雪", "品牌营销部经理", "LCD-9", "LCE-1000", 2370),
    ("LCE-1702", "江一帆", "新媒体运营专员", "LCD-9", "LCE-1701", 610),
    ("LCE-1703", "陶可欣", "新媒体运营专员", "LCD-9", "LCE-1701", 380),
    ("LCE-1704", "程嘉禾", "品牌专员", "LCD-9", "LCE-1701", 1150),
    ("LCE-1801", "杜昕然", "售后主管", "LCD-10", "LCE-1000", 2740),
    ("LCE-1802", "邵嘉禾", "售后专员", "LCD-10", "LCE-1801", 1180),
    ("LCE-1803", "温语晨", "客服专员", "LCD-10", "LCE-1801", 395),
]

# counterparty id, name, role, days since the first deal (counted back from the company date)
COUNTERPARTIES = [
    ("LCP-201", "汀溪精工机械有限公司", "供应商", 2010),
    ("LCP-202", "栖澄包装科技有限公司", "客户", 1240),
    ("LCP-203", "霁川电子材料有限公司", "供应商", 860),
    ("LCP-204", "鹤汀物流设备有限公司", "供应商", 455),
    ("LCP-205", "岚屿精工机械有限公司", "客户", 1580),
    ("LCP-206", "澄岭化工原料有限公司", "供应商", 1330),
    ("LCP-207", "青崖办公用品有限公司", "供应商", 1825),
    ("LCP-208", "泊澄商旅服务有限公司", "供应商", 690),
    ("LCP-209", "砚溪包装材料有限公司", "供应商", 380),
    ("LCP-210", "棠岭输送设备有限公司", "供应商", 260),
    ("LCP-211", "芷汀包装制品有限公司", "供应商", 150),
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
    return {"往来单位": len(d.get("rg_counterparties", {}))}


# ---------------------------------------------------------------- what the systems import

def employee_of(d: dict, ident) -> dict | None:
    return d.get("rg_employees", {}).get(str(ident or "").strip().upper())


def named(d: dict, ident) -> str:
    """An employee as a record names them: 林思远（LCE-1002，法务专员）."""
    e = employee_of(d, ident)
    return f"{e['name']}（{e['id']}，{e['title']}）" if e else str(ident)


def counterparty_of(d: dict, ident) -> dict | None:
    return d.get("rg_counterparties", {}).get(str(ident or "").strip().upper())


def entity_of(d: dict, ident) -> dict | None:
    return d.get("rg_entities", {}).get(str(ident or "").strip().upper())


def department_of(d: dict, ident) -> dict | None:
    return d.get("rg_departments", {}).get(str(ident or "").strip().upper())
