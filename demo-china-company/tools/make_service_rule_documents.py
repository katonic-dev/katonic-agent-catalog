"""Write the company's after-sales rules (售后服务规定) of the china pack as documents, from the service system's own records.

    python tools/make_service_rule_documents.py           write china/library/service-rules/
    python tools/make_service_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules SHR-1 to SHR-8 and the procedure SHL-1 to SHL-4 are held by the service system of demo-china-company
(china_company/seed_service.py). The same rules are written here as one Markdown file for each rule, and the procedure as
one file, for a knowledge source a person can search. So the documents
cannot drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from china_company.seed_common import yuan  # noqa: E402
from china_company.seed_service import GRADES, LINES, PROCEDURES, RULES  # noqa: E402

OUT = SERVICE.parent / "china" / "library" / "service-rules"
NOTICE = ("> 澜川集团是模拟的公司，本文件也是模拟的，仅供演示。这里不描述任何真实的公司、规定、法律或机构。"
          "售后服务规定是公司自己的规定，不引用任何法律条文。")


def file_name(r: dict) -> str:
    return "shr-%02d.md" % int(r["id"].split("-")[1])


def document(r: dict) -> str:
    lines = [f"# {r['id']} {r['title']}（模拟）", "", "澜川集团（模拟）售后服务规定的一条。", "", NOTICE, "",
             f"**{r['id']} {r['title']}。** {r['says']}"]
    if r.get("months"):
        lines += ["", "| 货物类别 | 保修期 |", "|---|---|"]
        lines += [f"| {line} | " + (f"{r['months'][line]}个月" if r["months"][line] else "不在保修范围之内") + " |"
                  for line in LINES]
    if r.get("hours"):
        lines += ["", "| 客户等级 | 上门响应时限 |", "|---|---|"]
        lines += [f"| {g} | {r['hours'][g]}小时 |" for g in GRADES]
    if r.get("share"):
        lines += ["", f"赔偿上限为所涉货物价款的{int(r['share'] * 100)}%与{yuan(r['most'])}之中较低的一个。"]
    if r["id"] == "SHR-3":
        lines += ["", f"退货期限为{r['days']}日：工单受理之日在货物交付之日之后{r['days']}日之内（含第{r['days']}日）的，在期限内。"]
    lines += ["", "客服系统按本规定衡量每一张工单登记的事实，处理意见只是草稿，由售后专员决定如何处理工单。", ""]
    return "\n".join(lines)


def procedures() -> str:
    lines = [f"# {PROCEDURES[0]['id']} 至 {PROCEDURES[-1]['id']} 售后工单办理流程（模拟）", "",
             "澜川集团（模拟）售后工单的办理流程：诉求由谁处理、处理的限度，以及回复由谁发出。", "", NOTICE, ""]
    for r in PROCEDURES:
        lines += [f"**{r['id']} {r['title']}。** {r['says']}", ""]
    lines += ["客服系统在处理诉求和发出回复时按本流程核对，不符合的不予办理，并写明所依据的条目。", ""]
    return "\n".join(lines)


def index() -> str:
    lines = ["# 售后服务规定（模拟）", "",
             "**In English.** The after-sales rules of Lanchuan Group, a simulated manufacturing and trading group: eight "
             "rules, SHR-1 to SHR-8, on the warranty by kind of goods, damage the customer caused, the return window, "
             "who bears the freight, the on-site response time by customer grade, the ceiling of compensation, when a "
             "ticket goes to the supervisor and the deadline of the first reply. The procedure, SHL-1 to SHL-4, says who "
             "decides a request, within which limits, and who sends a reply. The service system holds the same "
             "records and measures a ticket against them. These documents are written from those records by "
             "`demo-china-company/tools/make_service_rule_documents.py`. Nothing here describes a real company, rule or law.", "",
             "澜川集团（模拟）的售后服务规定，每条一个文件，办理流程另为一个文件。客服系统保存同样的记录，并据此衡量售后工单；"
             "这些文件由 `demo-china-company/tools/make_service_rule_documents.py` 根据这些记录写出，可以作为知识来源供人查阅。", "",
             "| 条目 | 文件 |", "|---|---|"]
    lines += [f"| {r['id']} {r['title']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines += [f"| {PROCEDURES[0]['id']} 至 {PROCEDURES[-1]['id']} 办理流程 | [procedures.md](procedures.md) |"]
    return "\n".join(lines + [""])


def wanted() -> dict:
    out = {OUT / "README.md": index(), OUT / "procedures.md": procedures()}
    out.update({OUT / file_name(r): document(r) for r in RULES})
    return out


def main(check: bool) -> int:
    differ = []
    for path, text in wanted().items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                differ.append(path.name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
    extra = sorted(p.name for p in OUT.glob("*.md") if p not in wanted()) if OUT.is_dir() else []
    for name in differ + extra:
        print("differs:" if name in differ else "not written by this script:", name)
    return 1 if differ or extra else 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
