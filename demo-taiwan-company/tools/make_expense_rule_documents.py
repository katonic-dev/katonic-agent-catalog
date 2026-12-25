"""Write the company's expense rules (公司費用報銷辦法) of the taiwan pack as documents, from the finance system's own records.

    python tools/make_expense_rule_documents.py           write taiwan/library/expense-rules/
    python tools/make_expense_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules FYR-1 to FYR-7 and the procedure rules FYC-1 to FYC-7 are held by the finance system of demo-taiwan-company
(taiwan_company/seed_finance.py). The same rules are written here, one Markdown file for each FYR rule and one for the
procedure, for a knowledge source a person can search. So the documents cannot drift from the records: change the seed
and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from taiwan_company.seed_common import twd  # noqa: E402
from taiwan_company.seed_finance import CATEGORIES, GRADES, PROCEDURES, RULES  # noqa: E402

OUT = SERVICE.parent / "taiwan" / "library" / "expense-rules"
NOTICE = ("> 榕汐集團是模擬的公司，本檔案也是模擬的，僅供展示。這裡不描述任何真實的公司、規定、法律或機構。"
          "費用報銷辦法是公司自己的制度，不引用任何法律條文。發票號碼和統一編號都是模擬的：每個統一編號都不符合檢查碼，發票號碼也不對應任何真實的配號。")


def file_name(r: dict) -> str:
    return "fyr-%02d.md" % int(r["id"].split("-")[1])


def document(r: dict) -> str:
    lines = [f"# {r['id']} {r['title']}（模擬）", "", "榕汐集團（模擬）公司費用報銷辦法的一條。", "", NOTICE, "",
             f"**{r['id']} {r['title']}。** {r['says']}"]
    if r.get("days"):
        lines += ["", f"報銷期限為{r['days']}日：發票開立日期在報銷單提交日期之前{r['days']}日之內（兩端都計入）的，在期限內。"]
    if r.get("limits"):
        lines += ["", "| 費用類別 | 單位 | " + " | ".join(GRADES) + " |", "|---|---|" + "---|" * len(GRADES)]
        for category in CATEGORIES:
            limit = r["limits"][category]
            cells = [("每%s%s" % (limit["unit"], twd(limit[g]))) if limit[g] is not None else "不設限額" for g in GRADES]
            lines.append(f"| {category} | {limit['unit']} | " + " | ".join(cells) + " |")
        lines += ["", "限額為每單位標準乘以報銷單上該行的數量。職級以報銷人在報銷單上填寫的為準。"]
    if r.get("levels"):
        lines += ["", "| 報銷總額 | 核決層級 |", "|---|---|"]
        low = None
        for band in r["levels"]:
            top = band["up_to"]
            span = (f"{twd(top)}及以下" if low is None else
                    f"{twd(low + 1)}至{twd(top)}" if top is not None else f"超過{twd(low)}")
            lines.append(f"| {span} | {band['level']} |")
            low = top
    lines += ["", "財務系統按本制度衡量每一份報銷單，審核意見只是草稿，報銷單由誰核准、退回和入帳見報銷作業程序。", ""]
    return "\n".join(lines)


def procedures() -> str:
    lines = ["# 報銷作業程序（模擬）", "", "榕汐集團（模擬）的報銷單由誰核准、退回、補件、入帳和沖銷，共七條。", "", NOTICE]
    for r in PROCEDURES:
        lines += ["", f"**{r['id']} {r['title']}。** {r['says']}"]
        figures = r["figures"]
        if figures:
            lines += ["", "| 費用類別 | 借方科目 | 列為費用的金額 | 營業稅 |", "|---|---|---|---|"]
            for category in CATEGORIES:
                gross = category in figures["booked_gross"]
                lines.append(f"| {category} | {figures['accounts'][category]} | {'總計' if gross else '銷售額'} | "
                             f"{'計入費用' if gross else figures['input_tax']} |")
            lines += ["", f"貸方科目為{figures['payable']}，金額等於借方合計。"]
    lines += ["", "財務系統依本作業程序受理每一項變更，不符合的拒絕並寫明理由。入帳只是記錄，不代表已付款。", ""]
    return "\n".join(lines)


def index() -> str:
    lines = ["# 公司費用報銷辦法（模擬）", "",
             "**In English.** The expense rules of Rongxi Group, a simulated manufacturing and trading group: seven "
             "rules, FYR-1 to FYR-7, on invoices attached to every line, the line's amount against the invoice, the "
             "invoice's buyer, the claim window, the limits by category and grade, an invoice number claimed twice and "
             "the approval levels, and the procedure, FYC-1 to FYC-7, on who approves, returns, books and reverses. The "
             "finance system holds the same records and measures a claim against them. These "
             "documents are written from those records by `demo-taiwan-company/tools/make_expense_rule_documents.py`. "
             "Nothing here describes a real company, rule or law.", "",
             "榕汐集團（模擬）的公司費用報銷辦法，每條一個檔案，報銷作業程序合為一個檔案。財務系統儲存同樣的記錄，並據此衡量報銷單；"
             "這些檔案由 `demo-taiwan-company/tools/make_expense_rule_documents.py` 根據這些記錄寫出，可以作為知識來源供人查閱。", "",
             "| 條目 | 檔案 |", "|---|---|"]
    lines += [f"| {r['id']} {r['title']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines += ["| FYC-1 至 FYC-7 報銷作業程序 | [procedures.md](procedures.md) |"]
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
