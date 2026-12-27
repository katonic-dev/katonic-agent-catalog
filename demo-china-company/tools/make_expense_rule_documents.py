"""Write the company's expense rules (公司报销制度) of the china pack as documents, from the finance system's own records.

    python tools/make_expense_rule_documents.py           write china/library/expense-rules/
    python tools/make_expense_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules BXZ-1 to BXZ-7 are held by the finance system of demo-china-company (china_company/seed_finance.py). The same
rules are written here as one Markdown file for each rule, for a knowledge source a person can search. So the documents
cannot drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from china_company.seed_common import yuan  # noqa: E402
from china_company.seed_finance import CATEGORIES, GRADES, RULES  # noqa: E402

OUT = SERVICE.parent / "china" / "library" / "expense-rules"
NOTICE = ("> 澜川集团是模拟的公司，本文件也是模拟的，仅供演示。这里不描述任何真实的公司、规定、法律或机构。"
          "报销制度是公司自己的制度，不引用任何法律条文。发票号码和纳税人识别号以 SIM 开头，都是模拟的。")


def file_name(r: dict) -> str:
    return "bxz-%02d.md" % int(r["id"].split("-")[1])


def document(r: dict) -> str:
    lines = [f"# {r['id']} {r['title']}（模拟）", "", "澜川集团（模拟）公司报销制度的一条。", "", NOTICE, "",
             f"**{r['id']} {r['title']}。** {r['says']}"]
    if r.get("days"):
        lines += ["", f"报销期限为{r['days']}日：发票开具日期在报销单提交日期之前{r['days']}日之内（两端都计入）的，在期限内。"]
    if r.get("limits"):
        lines += ["", "| 费用类别 | 单位 | " + " | ".join(GRADES) + " |", "|---|---|" + "---|" * len(GRADES)]
        for category in CATEGORIES:
            limit = r["limits"][category]
            cells = [("每%s%s" % (limit["unit"], yuan(limit[g]))) if limit[g] is not None else "不设限额" for g in GRADES]
            lines.append(f"| {category} | {limit['unit']} | " + " | ".join(cells) + " |")
        lines += ["", "限额为每单位标准乘以报销单上该行的数量。职级以报销人在报销单上填写的为准。"]
    if r.get("levels"):
        lines += ["", "| 报销总额 | 审批层级 |", "|---|---|"]
        low = None
        for band in r["levels"]:
            top = band["up_to"]
            span = (f"{yuan(top)}及以下" if low is None else
                    f"{yuan(low + 0.01)}至{yuan(top)}" if top is not None else f"超过{yuan(low)}")
            lines.append(f"| {span} | {band['level']} |")
            low = top
    lines += ["", "财务系统按本制度衡量每一份报销单，审核意见只是草稿，由财务专员决定是否通过报销。", ""]
    return "\n".join(lines)


def index() -> str:
    lines = ["# 公司报销制度（模拟）", "",
             "**In English.** The expense rules of Lanchuan Group, a simulated manufacturing and trading group: seven "
             "rules, BXZ-1 to BXZ-7, on invoices attached to every line, the line's amount against the invoice, the "
             "invoice's buyer, the claim window, the limits by category and grade, an invoice number claimed twice and "
             "the approval levels. The finance system holds the same records and measures a claim against them. These "
             "documents are written from those records by `demo-china-company/tools/make_expense_rule_documents.py`. "
             "Nothing here describes a real company, rule or law.", "",
             "澜川集团（模拟）的公司报销制度，每条一个文件。财务系统保存同样的记录，并据此衡量报销单；"
             "这些文件由 `demo-china-company/tools/make_expense_rule_documents.py` 根据这些记录写出，可以作为知识来源供人查阅。", "",
             "| 条目 | 文件 |", "|---|---|"]
    lines += [f"| {r['id']} {r['title']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    return "\n".join(lines + [""])


def wanted() -> dict:
    out = {OUT / "README.md": index()}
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
