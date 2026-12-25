"""Write the contract clause playbook (合同条款手册) of the china pack as documents, from the legal system's own records.

    python tools/make_playbook_documents.py           write china/library/playbook/
    python tools/make_playbook_documents.py --check   write nothing; exit 1 if a document differs

The playbook HTC-1 to HTC-8 is held by the legal system of demo-china-company (china_company/seed_legal.py). The same
positions are written here as one Markdown file for each topic, for a knowledge source a person can search. The rules
for a reply to the counterparty (合同回复规则), HTL-1 and HTL-2, are one file more, procedures.md. So the documents
cannot drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from china_company.seed_legal import ACCEPTABLE, BEYOND, PLAYBOOK, PROCEDURES, PURCHASE, SALE, STANDARD  # noqa: E402

OUT = SERVICE.parent / "china" / "library" / "playbook"
NOTICE = ("> 澜川集团是模拟的公司，本文件也是模拟的，仅供演示。这里不描述任何真实的公司、规定、法律、法院或机构。"
          "手册所列立场是公司自己的制度，不引用任何法律条文。")


def file_name(p: dict) -> str:
    return "htc-%02d.md" % int(p["id"].split("-")[1])


def document(p: dict) -> str:
    required = "必备条款：合同中必须约定本主题，没有约定的，审查时列为缺少必备条款。" if p["required"] else \
        "非必备条款：合同中可以不约定本主题，没有约定的，审查时列为未约定。"
    lines = [f"# {p['id']} {p['title']}（模拟）", "", "澜川集团（模拟）合同条款手册的一个主题。", "", NOTICE, "",
             f"**{p['id']} {p['title']}。** {required}", "", "| 立场 | 说明 |", "|---|---|"]
    lines += [f"| {k} | {p['positions'][k]} |" for k in (STANDARD, ACCEPTABLE, BEYOND)]
    if p.get("bands"):
        unit = p["unit"]
        lines += ["", "法务登记本主题的数字之后，系统按下表判断立场。区间两端都计入；不在两个区间之内的，即超出底线。", "",
                  "| 合同类型 | 标准立场 | 可接受立场 |", "|---|---|---|"]
        for kind in (PURCHASE, SALE):
            cells = []
            for name in (STANDARD, ACCEPTABLE):
                lo, hi = p["bands"][kind][name]
                cells.append(f"{lo}{unit}至{hi}{unit}" if lo is not None and hi is not None and lo != hi else
                             f"{lo}{unit}" if lo is not None and lo == hi else
                             f"不少于{lo}{unit}" if lo is not None else f"不超过{hi}{unit}")
            lines.append(f"| {kind} | {cells[0]} | {cells[1]} |")
    if p.get("choices"):
        lines += ["", "| 约定方式 | 立场 |", "|---|---|"] + [f"| {k} | {v} |" for k, v in p["choices"].items()]
    lines += ["", "标准措辞（不是标准立场时，供法务专员回复对方使用）：", "",
              f"- 采购合同：{p['wording'][PURCHASE]}", f"- 销售合同：{p['wording'][SALE]}", "",
              "合同条款手册就是 HTC-1 至 HTC-8 这八个主题。手册没有列出的主题，手册对此没有立场，由法务专员决定如何处理。", ""]
    return "\n".join(lines)


def procedures() -> str:
    lines = ["# 合同回复规则（模拟）", "", "澜川集团（模拟）法务部回复交易对方的规则，写明回复应当答复什么、由谁发出。各主题的立场见合同条款手册 "
             "HTC-1 至 HTC-8。", "", NOTICE]
    for r in PROCEDURES:
        lines += ["", f"**{r['id']} {r['title']}。** {r['text']}"]
    lines += ["", "法务系统在保存和发出回复时按这两条核对，不符合的予以拒绝，并写明原因和条目。", ""]
    return "\n".join(lines)


def index() -> str:
    lines = ["# 合同条款手册（模拟）", "",
             "**In English.** The contract clause playbook of Lanchuan Group, a simulated manufacturing and trading group: "
             "eight topics, HTC-1 to HTC-8, each with its standard position, its acceptable position, its bottom line and "
             "its standard wording for a purchase contract and a sales contract. The legal system holds the same records "
             "and measures a contract against them. Two rules, HTL-1 and HTL-2, say what a reply to the counterparty must "
             "answer and who sends it. These documents are written from those records by "
             "`demo-china-company/tools/make_playbook_documents.py`. Nothing here describes a real company, rule or law.", "",
             "澜川集团（模拟）的合同条款手册，每个主题一个文件，合同回复规则另成一个文件。法务系统保存同样的记录，并据此衡量合同；"
             "这些文件由 `demo-china-company/tools/make_playbook_documents.py` 根据这些记录写出，可以作为知识来源供人查阅。", "",
             "| 主题 | 必备 | 文件 |", "|---|---|---|"]
    lines += [f"| {p['id']} {p['title']} | {'是' if p['required'] else '否'} | [{file_name(p)}]({file_name(p)}) |" for p in PLAYBOOK]
    lines += ["", "| 回复规则 | 文件 |", "|---|---|",
              "| " + "、".join(f"{r['id']} {r['title']}" for r in PROCEDURES) + " | [procedures.md](procedures.md) |"]
    return "\n".join(lines + [""])


def wanted() -> dict:
    out = {OUT / "README.md": index(), OUT / "procedures.md": procedures()}
    out.update({OUT / file_name(p): document(p) for p in PLAYBOOK})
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
