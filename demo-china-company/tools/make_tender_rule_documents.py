"""Write the tender rules (招标管理办法) of the china pack as documents, from the procurement system's own records.

    python tools/make_tender_rule_documents.py           write china/library/tender-rules/
    python tools/make_tender_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules ZBR-1 to ZBR-8 are held by the procurement system of demo-china-company (china_company/seed_procurement.py).
The same rules are written here as one Markdown file for each rule, for a knowledge source a person can search. The
procedure from a bid to an award, ZBL-1 to ZBL-5, is written as one file, procedures.md. So the documents cannot drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from china_company.seed_procurement import COMPLIANT, PROCEDURES, RULES  # noqa: E402

OUT = SERVICE.parent / "china" / "library" / "tender-rules"
NOTICE = ("> 澜川集团是模拟的公司，本文件也是模拟的，仅供演示。这里不描述任何真实的公司、规定、法律或机构。"
          "招标管理办法是公司自己的制度，不引用任何法律条文。")


def file_name(r: dict) -> str:
    return "zbr-%02d.md" % int(r["id"].split("-")[1])


def document(r: dict) -> str:
    lines = [f"# {r['id']} {r['title']}（模拟）", "", "澜川集团（模拟）招标管理办法的一条。", "", NOTICE, "",
             f"**{r['id']} {r['title']}。** {r['text']}", "",
             f"采购系统衡量的内容：{r['measure']}", "",
             "| 结果 | 标记 |", "|---|---|", f"| 满足本条 | {COMPLIANT} |", f"| 不满足本条 | {r['flag']} |", "",
             "采购系统按本办法衡量每一份投标文件，审查意见只是草稿，交采购专员核实。评标、定标和是否否决投标，由公司的评标程序决定，"
             "不由审查意见决定。", ""]
    return "\n".join(lines)


def procedures() -> str:
    lines = ["# 招标办理流程（模拟）", "",
             "澜川集团（模拟）从一份投标文件到定标所遵循的流程，ZBL-1 至 ZBL-5。", "", NOTICE, ""]
    for r in PROCEDURES:
        lines += [f"**{r['id']} {r['title']}。** {r['text']}", "",
                  f"采购系统核对的内容：{r['measure']}不满足时：{r['flag']}。", ""]
    lines += ["审查结论、定标和终止招标都由具名的员工作出。采购系统在每次变更时按本流程核对，不合流程的予以拒绝，不变更任何内容。", ""]
    return "\n".join(lines)


def index() -> str:
    lines = ["# 招标管理办法（模拟）", "",
             "**In English.** The tender rules of Lanchuan Group, a simulated manufacturing and trading group, for the tenders it "
             "runs as the buyer: eight rules, ZBR-1 to ZBR-8, on the submission deadline, the qualification documents, the bid "
             "bond, the bid validity, the bid total against its price lines, the ceiling price, the delivery period and the "
             "declaration of deviations. `procedures.md` holds the procedure from a bid to an award, ZBL-1 to ZBL-5. The "
             "procurement system holds the same records and measures a bid against them. These documents are written from those records by `demo-china-company/tools/make_tender_rule_documents.py`. Nothing here "
             "describes a real company, rule or law.", "",
             "澜川集团（模拟）的招标管理办法，每条一个文件。采购系统保存同样的记录，并据此衡量投标文件；"
             "这些文件由 `demo-china-company/tools/make_tender_rule_documents.py` 根据这些记录写出，可以作为知识来源供人查阅。", "",
             "| 条目 | 不满足时的标记 | 文件 |", "|---|---|---|"]
    lines += [f"| {r['id']} {r['title']} | {r['flag']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines += ["", "从审查结论、澄清到定标或终止招标的流程，ZBL-1 至 ZBL-5，见 [procedures.md](procedures.md)。"]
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
