"""Registry (組織・取引先): the group's entities and departments, the staff the records name, and the counterparties
the company buys from and sells to. Every other system reads it; nothing here changes a record.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_registry import counterparty_of, department_of, employee_of, entity_of

KEY = "registry"
ORDER = 1
TITLE = "組織・取引先"
LINE = "グループ会社、部署、各システムの記録に登場する社員、および当社と取引のある仕入先・得意先を登録しています。"
SAMPLE_READ = ("get_counterparty", {"counterparty_id": "MNP-201"}, "id", "MNP-201")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "湊葉グループ（架空）の組織・取引先システムです。グループ会社3社、部署、各システムの記録に登場する社員（番号、氏名、"
        "よみ、役職、部署、上長、職位区分、入社日）、および当社と仕入・販売の取引がある取引先（番号、名称、よみ、区分、"
        "取引内容、取引開始日）を登録しています。操作はすべて読み取りのみで、記録を変更することはありません。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/entities", "list_entities", "グループ会社の一覧",
         "湊葉グループのグループ会社を一覧にします。各項目に番号（MNG-）、名称、よみ、英語名、事業内容を示します。"
         "契約書の締結主体や経費を負担する会社は、このいずれかです。絞り込みの条件はありません。読み取りのみで、記録は変更しません。")
    def list_entities():
        items = list(d().get("rg_entities", {}).values())
        return listing(items, sentence=f"グループ会社は{len(items)}社です。")

    @reg(app, "get", "/departments", "list_departments", "部署の一覧",
         "グループの部署を一覧にします。各項目に番号（MND-）、名称、所属するグループ会社の番号、部署長の社員番号を示します。"
         "登録しているのは、いずれかの記録に登場する部署だけです。絞り込みの条件はありません。読み取りのみで、記録は変更しません。")
    def list_departments():
        items = list(d().get("rg_departments", {}).values())
        return listing(items, sentence=f"部署は{len(items)}件です。")

    @reg(app, "get", "/employees", "list_employees", "社員の一覧",
         "各システムの記録に登場する社員を一覧にします。各項目に番号（MNE-）、氏名、よみ、役職、部署番号、上長の社員番号、"
         "職位区分（役員・部長・課長・一般）、入社日を示します。部署で絞り込めます（例：MND-2 は法務部）。条件に合う社員が"
         "いない場合は、空の一覧と一文の説明を返します。読み取りのみで、記録は変更しません。")
    def list_employees(department_id: str | None = Query(None, description="この部署の社員だけを一覧にします。例：MND-2。")):
        wanted = (department_id or "").strip().upper()
        items = [e for e in d().get("rg_employees", {}).values() if not wanted or e["department_id"] == wanted]
        return listing(items, sentence=f"社員が{len(items)}名見つかりました。" if items else "条件に合う社員はいません。")

    @reg(app, "get", "/employees/{employee_id}", "get_employee", "社員の読み取り",
         "社員1名を読み取ります。番号、氏名、よみ、役職、部署番号と部署名、上長の社員番号、職位区分、入社日を返します。"
         "登録のない番号には 404 を返し、その番号を示します。読み取りのみで、記録は変更しません。")
    def get_employee(employee_id: str = Path(..., description="社員番号。例：MNE-1102。")):
        e = employee_of(d(), employee_id)
        if e is None:
            raise not_found("社員", employee_id.strip().upper(), "社員の番号は MNE- で始まります。何も保存していません。")
        dep = department_of(d(), e["department_id"]) or {}
        return {**e, "department_name": dep.get("name")}

    @reg(app, "get", "/counterparties", "list_counterparties", "取引先の一覧",
         "当社と仕入または販売の取引がある取引先を一覧にします。各項目に番号（MNP-）、名称、よみ、区分（仕入先または得意先）、"
         "取引内容、取引開始日を示します。区分で絞り込めます。条件に合う取引先がない場合は、空の一覧と一文の説明を返します。"
         "読み取りのみで、記録は変更しません。")
    def list_counterparties(role: str | None = Query(None, description="この区分の取引先だけを一覧にします。仕入先または得意先。")):
        wanted = (role or "").strip()
        items = [c for c in d().get("rg_counterparties", {}).values() if not wanted or c["role"] == wanted]
        return listing(items, sentence=f"取引先が{len(items)}社見つかりました。" if items else "条件に合う取引先はありません。")

    @reg(app, "get", "/counterparties/{counterparty_id}", "get_counterparty", "取引先の読み取り",
         "取引先1社を読み取ります。番号、名称、よみ、区分（仕入先または得意先）、取引内容、取引開始日を返します。"
         "係争の有無は、ここには含みません。登録のない番号には 404 を返し、その番号を示します。読み取りのみで、記録は変更しません。")
    def get_counterparty(counterparty_id: str = Path(..., description="取引先の番号。例：MNP-201。")):
        c = counterparty_of(d(), counterparty_id)
        if c is None:
            raise not_found("取引先", counterparty_id.strip().upper(), "取引先の番号は MNP- で始まります。何も保存していません。")
        return dict(c)

    @reg(app, "get", "/entities/{entity_id}", "get_entity", "グループ会社の読み取り",
         "グループ会社1社を読み取ります。番号、名称、よみ、英語名、事業内容を返します。契約書の締結主体などは、この番号で"
         "示します。登録のない番号には 404 を返し、その番号を示します。読み取りのみで、記録は変更しません。")
    def get_entity(entity_id: str = Path(..., description="グループ会社の番号。例：MNG-2。")):
        e = entity_of(d(), entity_id)
        if e is None:
            raise not_found("グループ会社", entity_id.strip().upper(), "グループ会社は MNG-1 から MNG-3 までです。何も保存していません。")
        return dict(e)

    return app
