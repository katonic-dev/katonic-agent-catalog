"""Registry (组织与往来单位): the group's entities and departments, the staff the records name, and the counterparties
the company buys from and sells to. Every other system reads it; nothing here changes a record.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_registry import counterparty_of, department_of, employee_of, entity_of

KEY = "registry"
ORDER = 1
TITLE = "组织与往来单位"
LINE = "集团的法人主体、部门、记录中提到的员工，以及与公司有购销往来的单位。"
SAMPLE_READ = ("get_counterparty", {"counterparty_id": "LCP-201"}, "id", "LCP-201")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的组织登记系统。它保存集团的三家法人主体、各部门、各系统记录中提到的员工（编号、姓名、职务、部门、"
        "上级），以及与公司有采购或销售往来的单位（编号、名称、往来角色、首次交易日期）。这里的操作都只读，不改变任何记录。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/entities", "list_entities", "列出集团的法人主体",
         "列出澜川集团的法人主体，每一项给出编号（LCG-）、名称和主营业务。合同的签约主体就是其中之一。不带筛选条件，只读，不改变任何记录。")
    def list_entities():
        items = list(d().get("rg_entities", {}).values())
        return listing(items, sentence=f"集团共有{len(items)}家法人主体。")

    @reg(app, "get", "/departments", "list_departments", "列出部门",
         "列出集团的部门，每一项给出编号（LCD-）、名称、所属法人主体的编号和部门负责人的员工编号。不带筛选条件，只读，不改变任何记录。")
    def list_departments():
        items = list(d().get("rg_departments", {}).values())
        return listing(items, sentence=f"共有{len(items)}个部门。")

    @reg(app, "get", "/employees", "list_employees", "列出员工",
         "列出各系统记录中提到的员工，每一项给出编号（LCE-）、姓名、职务、部门编号、上级的员工编号和入职日期。可按部门筛选，"
         "例如 LCD-2 为法务部。没有符合条件的员工时返回空列表和一句说明。只读，不改变任何记录。")
    def list_employees(department_id: str | None = Query(None, description="只列出这个部门的员工，例如 LCD-2。")):
        wanted = (department_id or "").strip().upper()
        items = [e for e in d().get("rg_employees", {}).values() if not wanted or e["department_id"] == wanted]
        return listing(items, sentence=f"找到{len(items)}名员工。" if items else "没有符合条件的员工。")

    @reg(app, "get", "/employees/{employee_id}", "get_employee", "读取一名员工",
         "读取一名员工：编号、姓名、职务、部门编号及部门名称、上级的员工编号和入职日期。系统中没有的编号返回 404，"
         "并写明该编号。只读，不改变任何记录。")
    def get_employee(employee_id: str = Path(..., description="员工编号，例如 LCE-1002。")):
        e = employee_of(d(), employee_id)
        if e is None:
            raise not_found("员工", employee_id.strip().upper(), "员工编号为 LCE-1000 至 LCE-1803 之间登记的编号。未保存任何内容。")
        dep = department_of(d(), e["department_id"]) or {}
        return {**e, "department_name": dep.get("name")}

    @reg(app, "get", "/counterparties", "list_counterparties", "列出往来单位",
         "列出与公司有采购或销售往来的单位，每一项给出编号（LCP-）、名称、往来角色（供应商或客户）和首次交易日期。"
         "可按往来角色筛选。没有符合条件的单位时返回空列表和一句说明。只读，不改变任何记录。")
    def list_counterparties(role: str | None = Query(None, description="只列出这个往来角色的单位：供应商或客户。")):
        wanted = (role or "").strip()
        items = [c for c in d().get("rg_counterparties", {}).values() if not wanted or c["role"] == wanted]
        return listing(items, sentence=f"找到{len(items)}家往来单位。" if items else "没有符合条件的往来单位。")

    @reg(app, "get", "/counterparties/{counterparty_id}", "get_counterparty", "读取一家往来单位",
         "读取一家往来单位：编号、名称、往来角色（供应商或客户）和首次交易日期。是否有未结争议由法务系统给出，不在此处。"
         "系统中没有的编号返回 404，并写明该编号。只读，不改变任何记录。")
    def get_counterparty(counterparty_id: str = Path(..., description="往来单位编号，例如 LCP-201。")):
        c = counterparty_of(d(), counterparty_id)
        if c is None:
            raise not_found("往来单位", counterparty_id.strip().upper(), "往来单位编号以 LCP- 开头。未保存任何内容。")
        return dict(c)

    @reg(app, "get", "/entities/{entity_id}", "get_entity", "读取一家法人主体",
         "读取集团的一家法人主体：编号、名称和主营业务。合同的签约主体以此编号写明。系统中没有的编号返回 404，并写明该编号。只读，不改变任何记录。")
    def get_entity(entity_id: str = Path(..., description="法人主体编号，例如 LCG-2。")):
        e = entity_of(d(), entity_id)
        if e is None:
            raise not_found("法人主体", entity_id.strip().upper(), "法人主体为 LCG-1 至 LCG-3。未保存任何内容。")
        return dict(e)

    return app
