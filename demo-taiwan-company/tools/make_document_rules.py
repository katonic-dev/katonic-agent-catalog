"""Write the company's document rules (公文處理規定) and document procedures (公文作業程序) of the taiwan pack as documents, from the office system's own records.

    python tools/make_document_rules.py           write taiwan/library/document-rules/
    python tools/make_document_rules.py --check   write nothing; exit 1 if a document differs

The rules WSR-1 to WSR-8, the standard phrases WSY-1 to WSY-10 and the procedures WSC-1 to WSC-5 are held by the office system of demo-taiwan-company
(taiwan_company/seed_office.py). The same rules are written here as one Markdown file for each rule, one for the
standard phrases and one for the procedures, for a knowledge source a person can search. So the documents cannot drift from the records: change
the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from taiwan_company.seed_office import KINDS, PHRASES, PROCEDURES, RULES  # noqa: E402

OUT = SERVICE.parent / "taiwan" / "library" / "document-rules"
NOTICE = ("> 榕汐集團是模擬的公司，本檔案也是模擬的，僅供展示。這裡不描述任何真實的公司、機關、規定或標準。"
          "公文處理規定是公司自己的內部制度，不引用任何法令或公開的標準。")
DEPARTMENTS = {"RND-1": "總經理室", "RND-2": "法務部", "RND-3": "採購部", "RND-4": "業務部", "RND-5": "財務部",
               "RND-6": "行政部", "RND-7": "生產部", "RND-8": "人力資源部"}


def file_name(r: dict) -> str:
    return "wsr-%02d.md" % int(r["id"].split("-")[1])


def document(r: dict) -> str:
    how = ("行政部系統按本條校核每一份公文草稿。" if r["measured"] else
           "本條由閱讀說明的人掌握，系統不校核：公文閱讀者從下列問題類別中選出一項，用語問題可從公文用語中選出一條替換原文。")
    lines = [f"# {r['id']} {r['title']}（模擬）", "", "榕汐集團（模擬）公文處理規定的一條。", "", NOTICE, "",
             f"**{r['id']} {r['title']}。** {r['text']}", "", how]
    if "elements" in r:
        lines += ["", "| 文別 | 必備要素 |", "|---|---|"] + [f"| {k} | {'、'.join(r['elements'][k])} |" for k in KINDS]
    if "codes" in r:
        lines += ["", "| 發文部門 | 代字 |", "|---|---|"] + [f"| {k} {DEPARTMENTS[k]} | {v} |" for k, v in r["codes"].items()]
    if "most_chars" in r:
        lines += ["", f"主旨字數上限：{r['most_chars']}字（含標點）。恰為{r['most_chars']}字的，符合規定。"]
    if "signing" in r:
        lines += ["", "| 文別 | 最低決行層級 |", "|---|---|"] + [f"| {k} | {r['signing'][k]} |" for k in KINDS]
    if "least_days" in r:
        lines += ["", f"辦理期限的下限：距發文日期{r['least_days']}日。恰為{r['least_days']}日的，符合規定。"]
    if "issues" in r:
        lines += ["", "問題類別：" + "、".join(r["issues"]) + "。", "", "公文用語見 [phrases.md](phrases.md)。"]
    return "\n".join(lines + [""])


def phrases() -> str:
    lines = ["# 公文用語（模擬）", "", "榕汐集團（模擬）公文處理規定 WSR-8 所附的公文用語。校核稿只用這些公文用語替換說明中口語化、"
             "含糊或不規範的說法。", "", NOTICE, "", "| 編號 | 公文用語 | 適用文別 | 用於 | 替代的說法（範例） |", "|---|---|---|---|---|"]
    lines += [f"| {i} | {p} | {'、'.join(k)} | {u} | {'；'.join(x)} |" for i, p, k, u, x in PHRASES]
    return "\n".join(lines + [""])


def procedures() -> str:
    lines = ["# 公文作業程序（模擬）", "", "榕汐集團（模擬）公文及用印的作業程序 WSC-1 至 WSC-5：誰可以修改、改編字號、決行、登記公文，以及登記合約用印。"
             "公文內容的規定見 WSR-1 至 WSR-8。", "", NOTICE.replace("公文處理規定是", "公文作業程序是"), "",
             "| 編號 | 名稱 | 條文 |", "|---|---|---|"]
    lines += [f"| {p['id']} | {p['title']} | {p['says']} |" for p in PROCEDURES]
    return "\n".join(lines + ["", "行政部系統按這些條文接受或拒絕每一項變更。", ""])


def index() -> str:
    lines = ["# 公文處理規定（模擬）", "",
             "**In English.** The document rules of Rongxi Group, a simulated manufacturing and trading group: eight rules, "
             "WSR-1 to WSR-8, for its internal official documents (notices, requests, reports, letters and minutes), and "
             "ten standard phrases, WSY-1 to WSY-10, with five procedures, WSC-1 to WSC-5, for revising, numbering, signing and "
             "registering a document and for registering a seal. The office system holds the same records and checks a draft against "
             "the first seven; the eighth, on kind and wording, is for a reader of the words. These documents are written "
             "from those records by `demo-taiwan-company/tools/make_document_rules.py`. Nothing here describes a real "
             "company, body, rule or standard.", "",
             "榕汐集團（模擬）的公文處理規定，每一條一個檔案，另有公文用語和公文作業程序各一個檔案。行政部系統儲存同樣的記錄，並據此校核公文草稿；"
             "這些檔案由 `demo-taiwan-company/tools/make_document_rules.py` 根據這些記錄寫出，可以作為知識來源供人查閱。", "",
             "| 條目 | 系統校核 | 檔案 |", "|---|---|---|"]
    lines += [f"| {r['id']} {r['title']} | {'是' if r['measured'] else '否'} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines.append("| WSY-1 至 WSY-10 公文用語 | 否 | [phrases.md](phrases.md) |")
    lines.append("| WSC-1 至 WSC-5 公文作業程序 | 不用於校核，用於各項變更 | [procedures.md](procedures.md) |")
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
