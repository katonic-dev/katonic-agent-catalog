"""Write the company's document rules (公文管理办法) of the china pack as documents, from the office system's own records.

    python tools/make_document_rules.py           write china/library/document-rules/
    python tools/make_document_rules.py --check   write nothing; exit 1 if a document differs

The rules GWR-1 to GWR-8, the standard phrases GWY-1 to GWY-10 and the procedures GWL-1 and GWL-2 are held by the office system of demo-china-company
(china_company/seed_office.py). The same rules are written here as one Markdown file for each rule, one for the
standard phrases and one for the procedures, for a knowledge source a person can search. So the documents cannot drift from the records: change
the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from china_company.seed_office import KINDS, PHRASES, PROCEDURES, RULES  # noqa: E402

OUT = SERVICE.parent / "china" / "library" / "document-rules"
NOTICE = ("> 澜川集团是模拟的公司，本文件也是模拟的，仅供演示。这里不描述任何真实的公司、机关、规定或标准。"
          "公文管理办法是公司自己的内部制度，不引用任何法律法规或国家标准。")
DEPARTMENTS = {"LCD-1": "总经理办公室", "LCD-2": "法务部", "LCD-3": "采购部", "LCD-4": "销售部", "LCD-5": "财务部",
               "LCD-6": "综合办公室", "LCD-7": "生产部", "LCD-8": "人力资源部"}


def file_name(r: dict) -> str:
    return "gwr-%02d.md" % int(r["id"].split("-")[1])


def document(r: dict) -> str:
    how = ("综合办公室系统按本条校核每一份公文草稿。" if r["measured"] else
           "本条由阅读正文的人掌握，系统不校核：公文阅读者从下列问题类别中选出一项，用语问题可从规范用语中选出一条替换原文。")
    lines = [f"# {r['id']} {r['title']}（模拟）", "", "澜川集团（模拟）公文管理办法的一条。", "", NOTICE, "",
             f"**{r['id']} {r['title']}。** {r['text']}", "", how]
    if "elements" in r:
        lines += ["", "| 文种 | 必备要素 |", "|---|---|"] + [f"| {k} | {'、'.join(r['elements'][k])} |" for k in KINDS]
    if "codes" in r:
        lines += ["", "| 发文部门 | 代字 |", "|---|---|"] + [f"| {k} {DEPARTMENTS[k]} | {v} |" for k, v in r["codes"].items()]
    if "most_chars" in r:
        lines += ["", f"标题字数上限：{r['most_chars']}字（含标点）。恰为{r['most_chars']}字的，符合规定。"]
    if "signing" in r:
        lines += ["", "| 文种 | 最低签发层级 |", "|---|---|"] + [f"| {k} | {r['signing'][k]} |" for k in KINDS]
    if "least_days" in r:
        lines += ["", f"办理期限的下限：距成文日期{r['least_days']}日。恰为{r['least_days']}日的，符合规定。"]
    if "issues" in r:
        lines += ["", "问题类别：" + "、".join(r["issues"]) + "。", "", "规范用语见 [phrases.md](phrases.md)。"]
    return "\n".join(lines + [""])


def phrases() -> str:
    lines = ["# 规范用语（模拟）", "", "澜川集团（模拟）公文管理办法 GWR-8 所附的规范用语。校核稿只用这些规范用语替换正文中口语化、"
             "含糊或不规范的说法。", "", NOTICE, "", "| 编号 | 规范用语 | 适用文种 | 用于 | 替代的说法（示例） |", "|---|---|---|---|---|"]
    lines += [f"| {i} | {p} | {'、'.join(k)} | {u} | {'；'.join(x)} |" for i, p, k, u, x in PHRASES]
    return "\n".join(lines + [""])


def procedures() -> str:
    lines = ["# 公文办理流程（模拟）", "", "澜川集团（模拟）的公文办理流程，写明校核之后由谁签发、由谁编号登记。公文本身的要求见公文管理办法 "
             "GWR-1 至 GWR-8。", "", NOTICE, ""]
    for r in PROCEDURES:
        lines += [f"**{r['id']} {r['title']}。** {r['text']}", ""]
    lines += ["综合办公室系统在签发和编号登记时按这两条核对，不符合的予以拒绝，并写明理由和条目。"]
    return "\n".join(lines + [""])


def index() -> str:
    lines = ["# 公文管理办法（模拟）", "",
             "**In English.** The document rules of Lanchuan Group, a simulated manufacturing and trading group: eight rules, "
             "GWR-1 to GWR-8, for its internal official documents (notices, requests, reports, letters and minutes), and "
             "ten standard phrases, GWY-1 to GWY-10. The office system holds the same records and checks a draft against "
             "the first seven; the eighth, on kind and wording, is for a reader of the words. "
             "Two procedures, GWL-1 and GWL-2, say who signs a document and who numbers and registers it. These documents are written "
             "from those records by `demo-china-company/tools/make_document_rules.py`. Nothing here describes a real "
             "company, body, rule or standard.", "",
             "澜川集团（模拟）的公文管理办法，每一条一个文件，另有规范用语和公文办理流程各一个文件。综合办公室系统保存同样的记录，并据此校核公文草稿；"
             "这些文件由 `demo-china-company/tools/make_document_rules.py` 根据这些记录写出，可以作为知识来源供人查阅。", "",
             "| 条目 | 系统校核 | 文件 |", "|---|---|---|"]
    lines += [f"| {r['id']} {r['title']} | {'是' if r['measured'] else '否'} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines.append("| GWY-1 至 GWY-10 规范用语 | 否 | [phrases.md](phrases.md) |")
    lines.append("| GWL-1、GWL-2 公文办理流程 | 签发和登记时核对 | [procedures.md](procedures.md) |")
    return "\n".join(lines + [""])


def wanted() -> dict:
    out = {OUT / "README.md": index(), OUT / "phrases.md": phrases(), OUT / "procedures.md": procedures()}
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
