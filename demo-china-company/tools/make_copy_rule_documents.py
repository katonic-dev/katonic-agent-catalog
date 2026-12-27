"""Write the company's copy rules (营销文案管理规定) of the china pack as documents, from the marketing system's own records.

    python tools/make_copy_rule_documents.py           write china/library/copy-rules/
    python tools/make_copy_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules YXR-1 to YXR-8, with the channel limits, the disclosure line and the company's own list of words it does not
allow, are held by the marketing system of demo-china-company (china_company/seed_marketing.py). The same rules are
written here as one Markdown file for each rule, for a knowledge source a person can search. The procedure (办理流程)
YXL-1 and YXL-2, by which a draft is passed or returned and given its day, is one file more, procedures.md. So the
documents cannot drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from china_company.seed_marketing import CHANNELS, DISCLOSURE, FORMATS, PROCEDURES, RULES  # noqa: E402

OUT = SERVICE.parent / "china" / "library" / "copy-rules"
NOTICE = ("> 澜川集团是模拟的公司，本文件也是模拟的，仅供演示。这里不描述任何真实的公司、品牌、产品、平台或规定。"
          "营销文案管理规定是公司自己的内部制度，不引用任何法律法规、国家标准或平台规则；小红书和抖音只是文案所发布的渠道。")


def file_name(r: dict) -> str:
    return "yxr-%02d.md" % int(r["id"].split("-")[1])


def document(r: dict) -> str:
    how = ("营销系统按本条校核每一份文案草稿，依据的是拟稿人在文案登记单上登记的内容、产品登记，以及标题的字数和话题标签的个数，不阅读文案的文字。" if r["measured"] else
           "本条由阅读文字的人掌握，系统不校核：文案阅读者阅读标题、正文、话题标签和拟稿说明，从下列问题类别中选出一项，"
           "只为标出的原文拟写改写，由品牌专员决定是否采用。")
    lines = [f"# {r['id']} {r['title']}（模拟）", "", "澜川集团（模拟）营销文案管理规定的一条。", "", NOTICE, "",
             f"**{r['id']} {r['title']}。** {r['text']}", "", how]
    if r["id"] == "YXR-5":
        lines += ["", f"公司规定的促销说明：“{DISCLOSURE}”"]
    if "limits" in r:
        lines += ["", "| 渠道 | 形式 | 标题字数上限（含标点） | 话题标签个数 |", "|---|---|---|---|"]
        lines += [f"| {c} | {FORMATS[c]} | {r['limits'][c]['title_most']}字 | {r['limits'][c]['tags_least']}至"
                  f"{r['limits'][c]['tags_most']}个 |" for c in CHANNELS]
    if "words" in r:
        lines += ["", "公司禁用词清单：" + "、".join(f"“{w}”" for w in r["words"]) + "。清单是公司自己的，近似写法同样不得使用。"]
    if "issues" in r:
        lines += ["", "问题类别：" + "、".join(r["issues"]) + "。"]
    return "\n".join(lines + [""])


def procedures() -> str:
    lines = ["# 营销办理流程（模拟）", "", "澜川集团（模拟）品牌营销部审核文案和排定发布日期的办理流程。", "", NOTICE]
    for r in PROCEDURES:
        lines += ["", f"**{r['id']} {r['title']}。** {r['text']}"]
    lines += ["", "营销系统按这两条办理审核和排期，不符合的予以拒绝并写明原因。审核和排期由人作出，没有交给任何智能体。"]
    return "\n".join(lines + [""])


def index() -> str:
    lines = ["# 营销文案管理规定（模拟）", "",
             "**In English.** The copy rules of Lanchuan Group, a simulated manufacturing and trading group, for the posts its "
             "brand marketing department writes for its small home appliances (brand 澜悦) on two channels, 小红书 notes and "
             "抖音 spoken scripts: eight rules, YXR-1 to YXR-8. The marketing system holds the same records and checks a draft "
             "against the first seven from what the drafter registered; the eighth, on wording, with the company's own list "
             "of words it does not allow, is for a reader of the words. The procedure, YXL-1 and YXL-2, says who passes or "
             "returns a draft and how a passed one gets its day of release. These documents are written from those records by "
             "`demo-china-company/tools/make_copy_rule_documents.py`. Nothing here describes a real company, brand, product, "
             "platform or rule.", "",
             "澜川集团（模拟）的营销文案管理规定，每一条一个文件，另有办理流程一个文件。营销系统保存同样的记录，并据此校核文案草稿；这些文件由 "
             "`demo-china-company/tools/make_copy_rule_documents.py` 根据这些记录写出，可以作为知识来源供人查阅。", "",
             "| 条目 | 系统校核 | 文件 |", "|---|---|---|"]
    lines += [f"| {r['id']} {r['title']} | {'是' if r['measured'] else '否'} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines += ["", "| 办理流程 | 文件 |", "|---|---|",
              "| " + "、".join(f"{r['id']} {r['title']}" for r in PROCEDURES) + " | [procedures.md](procedures.md) |"]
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
