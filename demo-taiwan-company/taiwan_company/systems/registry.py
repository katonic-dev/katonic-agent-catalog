"""Registry (組織與往來單位): the group's entities and departments, the staff the records name, and the counterparties
the company buys from and sells to. Every other system reads it; nothing here changes a record.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_registry import counterparty_of, department_of, employee_of, entity_of

KEY = "registry"
ORDER = 1
TITLE = "組織與往來單位"
LINE = "集團的法人主體、部門、記錄中提到的員工，以及與公司有購銷往來的單位。"
SAMPLE_READ = ("get_counterparty", {"counterparty_id": "RNP-201"}, "id", "RNP-201")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "榕汐集團（模擬）的組織登記系統。它儲存集團的三家法人主體、各部門、各系統記錄中提到的員工（編號、姓名、職務、部門、"
        "上級），以及與公司有採購或銷售往來的單位（編號、名稱、往來角色、首次交易日期）。這裡的操作都只讀，不改變任何記錄。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/entities", "list_entities", "列出集團的法人主體",
         "列出榕汐集團的法人主體，每一項給出編號（RNB-）、名稱和主營業務。合約的簽約主體就是其中之一。不帶篩選條件，只讀，不改變任何記錄。")
    def list_entities():
        items = list(d().get("rg_entities", {}).values())
        return listing(items, sentence=f"集團共有{len(items)}家法人主體。")

    @reg(app, "get", "/departments", "list_departments", "列出部門",
         "列出集團的部門，每一項給出編號（RND-）、名稱、所屬法人主體的編號和部門主管的員工編號。不帶篩選條件，只讀，不改變任何記錄。")
    def list_departments():
        items = list(d().get("rg_departments", {}).values())
        return listing(items, sentence=f"共有{len(items)}個部門。")

    @reg(app, "get", "/employees", "list_employees", "列出員工",
         "列出各系統記錄中提到的員工，每一項給出編號（RNE-）、姓名、職務、部門編號、上級的員工編號和入職日期。可按部門篩選，"
         "例如 RND-2 為法務部。沒有符合條件的員工時返回空列表和一句說明。只讀，不改變任何記錄。")
    def list_employees(department_id: str | None = Query(None, description="只列出這個部門的員工，例如 RND-2。")):
        wanted = (department_id or "").strip().upper()
        items = [e for e in d().get("rg_employees", {}).values() if not wanted or e["department_id"] == wanted]
        return listing(items, sentence=f"找到{len(items)}名員工。" if items else "沒有符合條件的員工。")

    @reg(app, "get", "/employees/{employee_id}", "get_employee", "讀取一名員工",
         "讀取一名員工：編號、姓名、職務、部門編號及部門名稱、上級的員工編號和入職日期。系統中沒有的編號返回 404，"
         "並寫明該編號。只讀，不改變任何記錄。")
    def get_employee(employee_id: str = Path(..., description="員工編號，例如 RNE-1002。")):
        e = employee_of(d(), employee_id)
        if e is None:
            raise not_found("員工", employee_id.strip().upper(), "員工編號為 RNE-1000 至 RNE-1601 之間登記的編號。未儲存任何內容。")
        dep = department_of(d(), e["department_id"]) or {}
        return {**e, "department_name": dep.get("name")}

    @reg(app, "get", "/counterparties", "list_counterparties", "列出往來單位",
         "列出與公司有採購或銷售往來的單位，每一項給出編號（RNP-）、名稱、往來角色（供應商或客戶）和首次交易日期。"
         "可按往來角色篩選。沒有符合條件的單位時返回空列表和一句說明。只讀，不改變任何記錄。")
    def list_counterparties(role: str | None = Query(None, description="只列出這個往來角色的單位：供應商或客戶。")):
        wanted = (role or "").strip()
        items = [c for c in d().get("rg_counterparties", {}).values() if not wanted or c["role"] == wanted]
        return listing(items, sentence=f"找到{len(items)}家往來單位。" if items else "沒有符合條件的往來單位。")

    @reg(app, "get", "/counterparties/{counterparty_id}", "get_counterparty", "讀取一家往來單位",
         "讀取一家往來單位：編號、名稱、往來角色（供應商或客戶）和首次交易日期。是否有未結爭議由法務系統給出，不在此處。"
         "系統中沒有的編號返回 404，並寫明該編號。只讀，不改變任何記錄。")
    def get_counterparty(counterparty_id: str = Path(..., description="往來單位編號，例如 RNP-201。")):
        c = counterparty_of(d(), counterparty_id)
        if c is None:
            raise not_found("往來單位", counterparty_id.strip().upper(), "往來單位編號以 RNP- 開頭。未儲存任何內容。")
        return dict(c)

    @reg(app, "get", "/entities/{entity_id}", "get_entity", "讀取一家法人主體",
         "讀取集團的一家法人主體：編號、名稱和主營業務。合約的簽約主體以此編號寫明。系統中沒有的編號返回 404，並寫明該編號。只讀，不改變任何記錄。")
    def get_entity(entity_id: str = Path(..., description="法人主體編號，例如 RNB-2。")):
        e = entity_of(d(), entity_id)
        if e is None:
            raise not_found("法人主體", entity_id.strip().upper(), "法人主體為 RNB-1 至 RNB-3。未儲存任何內容。")
        return dict(e)

    return app
