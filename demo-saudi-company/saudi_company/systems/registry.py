"""Registry (السجل الموحد للمجموعة): the group's companies and departments, the staff the records name, and the
counterparties the group buys from, sells to and bids to. Every other system reads it; nothing here changes a record.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_registry import counterparty_of, department_of, employee_of, entity_of

KEY = "registry"
ORDER = 1
TITLE = "السجل الموحد للمجموعة"
LINE = "شركات المجموعة وإداراتها، والموظفون الوارد ذكرهم في سجلات الأنظمة، والجهات المتعاملة من موردين وعملاء وجهات طارحة."
SAMPLE_READ = ("get_counterparty", {"counterparty_id": "GMP-201"}, "id", "GMP-201")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "السجل الموحد لمجموعة غيمران (محاكاة). يضم شركات المجموعة الأربع، وإداراتها، والموظفين الوارد ذكرهم في سجلات "
        "الأنظمة (الرقم والاسم والمسمى الوظيفي والإدارة والمدير المباشر والمستوى الوظيفي وتاريخ الالتحاق)، والجهات "
        "المتعاملة (الرقم والاسم والصفة ومجال التعامل والرقم الضريبي والسجل التجاري وتاريخ أول تعامل). جميع العمليات "
        "للقراءة فقط، ولا تغيّر أي سجل."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/entities", "list_entities", "قائمة شركات المجموعة",
         "تعرض شركات مجموعة غيمران. لكل شركة رقمها (GMC-) واسمها واسمها بالإنجليزية والمدينة وعدد الموظفين والرقم الضريبي "
         "والسجل التجاري وما تقوم به. وكل عقد أو فاتورة أو مطالبة تخص المجموعة تكون باسم إحدى هذه الشركات. لا توجد خيارات "
         "تصفية. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_entities():
        items = list(d().get("rg_entities", {}).values())
        return listing(items, sentence=f"عدد شركات المجموعة {len(items)}.")

    @reg(app, "get", "/departments", "list_departments", "قائمة الإدارات",
         "تعرض إدارات المجموعة. لكل إدارة رقمها (GMD-) واسمها ورقم الشركة التابعة لها ورقم الموظف الذي يرأسها. لا توجد "
         "خيارات تصفية. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_departments():
        items = list(d().get("rg_departments", {}).values())
        return listing(items, sentence=f"عدد الإدارات {len(items)}.")

    @reg(app, "get", "/employees", "list_employees", "قائمة الموظفين",
         "تعرض الموظفين الوارد ذكرهم في سجلات الأنظمة. لكل موظف رقمه (GME-) واسمه ومسماه الوظيفي ورقم إدارته ورقم مديره "
         "المباشر ومستواه الوظيفي (تنفيذي أو مدير إدارة أو رئيس قسم أو موظف) وتاريخ التحاقه. يمكن التصفية بالإدارة، فالرقم "
         "GMD-2 مثلًا للإدارة القانونية. وإذا لم يوجد موظف مطابق عادت قائمة فارغة وجملة توضح ذلك. للقراءة فقط، ولا تغيّر "
         "أي سجل.")
    def list_employees(department_id: str | None = Query(None, description="رقم الإدارة لعرض موظفيها وحدهم، مثل GMD-2.")):
        wanted = (department_id or "").strip().upper()
        items = [e for e in d().get("rg_employees", {}).values() if not wanted or e["department_id"] == wanted]
        return listing(items, sentence=f"عدد الموظفين في القائمة {len(items)}." if items else "لا يوجد موظف مطابق.")

    @reg(app, "get", "/employees/{employee_id}", "get_employee", "قراءة بيانات موظف",
         "تقرأ بيانات موظف واحد: الرقم والاسم والمسمى الوظيفي ورقم الإدارة واسمها ورقم المدير المباشر والمستوى الوظيفي "
         "وتاريخ الالتحاق. وإذا كان الرقم غير مسجل عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def get_employee(employee_id: str = Path(..., description="رقم الموظف، مثل GME-1102.")):
        e = employee_of(d(), employee_id)
        if e is None:
            raise not_found("موظف", employee_id.strip().upper(), "الموظف", TITLE)
        dep = department_of(d(), e["department_id"]) or {}
        return {**e, "department_name": dep.get("name")}

    @reg(app, "get", "/counterparties", "list_counterparties", "قائمة الجهات المتعاملة",
         "تعرض الجهات التي تتعامل معها المجموعة. لكل جهة رقمها (GMP-) واسمها وصفتها (مورد أو عميل أو جهة طارحة) ومجال "
         "التعامل والرقم الضريبي والسجل التجاري وتاريخ أول تعامل. يمكن التصفية بالصفة. وإذا لم توجد جهة مطابقة عادت قائمة "
         "فارغة وجملة توضح ذلك. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_counterparties(role: str | None = Query(
            None, description="الصفة لعرض الجهات التي تحملها وحدها: مورد أو عميل أو جهة طارحة.")):
        wanted = " ".join((role or "").split())
        items = [c for c in d().get("rg_counterparties", {}).values() if not wanted or c["role"] == wanted]
        return listing(items, sentence=f"عدد الجهات في القائمة {len(items)}." if items else "لا توجد جهة مطابقة.")

    @reg(app, "get", "/counterparties/{counterparty_id}", "get_counterparty", "قراءة بيانات جهة متعاملة",
         "تقرأ بيانات جهة متعاملة واحدة: الرقم والاسم والصفة (مورد أو عميل أو جهة طارحة) ومجال التعامل والرقم الضريبي "
         "والسجل التجاري وتاريخ أول تعامل. ولا يذكر هذا السجل هل بين المجموعة والجهة نزاع. وإذا كان الرقم غير مسجل عاد "
         "الرد 404 مع ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def get_counterparty(counterparty_id: str = Path(..., description="رقم الجهة المتعاملة، مثل GMP-201.")):
        c = counterparty_of(d(), counterparty_id)
        if c is None:
            raise not_found("جهة متعاملة", counterparty_id.strip().upper(), "الجهة المتعاملة", TITLE, feminine=True)
        return dict(c)

    @reg(app, "get", "/entities/{entity_id}", "get_entity", "قراءة بيانات شركة من المجموعة",
         "تقرأ بيانات شركة واحدة من شركات المجموعة: الرقم والاسم والاسم بالإنجليزية والمدينة وعدد الموظفين والرقم الضريبي "
         "والسجل التجاري وما تقوم به. وإذا كان الرقم غير مسجل عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def get_entity(entity_id: str = Path(..., description="رقم الشركة، مثل GMC-3.")):
        e = entity_of(d(), entity_id)
        if e is None:
            raise not_found("شركة", entity_id.strip().upper(), "الشركة", TITLE, feminine=True)
        return dict(e)

    return app
