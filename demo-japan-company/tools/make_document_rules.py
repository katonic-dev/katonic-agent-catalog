"""Write the company's document rules (文書作成規程) and standard wordings (標準表現) of the japan pack as documents, from
the office system's own records.

    python tools/make_document_rules.py           write japan/library/document-rules/
    python tools/make_document_rules.py --check   write nothing; exit 1 if a document differs

The rules BSK-1 to BSK-8, the wordings HYG-1 to HYG-10 and the procedures BST-1 and BST-2 are held by the office system of
demo-japan-company (japan_company/seed_office.py). They are written here as one Markdown file for each rule, one for the
wordings and one for the procedures, for a knowledge source a person can search. So the documents cannot drift from the records: change the seed
and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OFFICE = HERE.parent
sys.path.insert(0, str(OFFICE))

from japan_company.seed_office import (CODES, GREETINGS, HONORIFICS, KINDS, PAIRS, PHRASES, PROCEDURES,  # noqa: E402
                                       RULES, _phrase)
from japan_company.seed_registry import DEPARTMENTS  # noqa: E402

OUT = OFFICE.parent / "japan" / "library" / "document-rules"
NOTICE = ("> 湊葉グループは架空の企業グループであり、この文書も模擬データです。実在の会社、規程、法令または機関を示すものでは"
          "ありません。文書作成規程は当社が定めた社内の規程で、法令の条文を引用していません。")


def file_name(r: dict) -> str:
    return "bsk-%02d.md" % int(r["id"].split("-")[1])


def department_names() -> dict:
    return {row[0]: row[1] for row in DEPARTMENTS}


def document(r: dict) -> str:
    lines = [f"# {r['id']} {r['title']}（架空）", "", "湊葉グループ（架空）の文書作成規程の1項目です。", "", NOTICE, "",
             f"**{r['id']} {r['title']}。** {r['text']}"]
    if r.get("parts"):
        lines += ["", "| 文書の種類 | 構成項目 |", "|---|---|"]
        lines += [f"| {k} | {'、'.join(r['parts'][k])} |" for k in KINDS]
    if r.get("codes"):
        names = department_names()
        lines += ["", "| 部署 | 部署記号 |", "|---|---|"]
        lines += [f"| {names.get(d, d)}（{d}） | {c} |" for d, c in CODES.items()]
    if r.get("honorifics"):
        lines += ["", "| 宛先の区分 | 敬称 |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in HONORIFICS.items()]
    if r.get("pairs"):
        lines += ["", "| 頭語 | 結語 |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in PAIRS.items()]
        lines += ["", "| 月 | 時候の挨拶 |", "|---|---|"]
        lines += [f"| {m}月 | {'、'.join(g)} |" for m, g in GREETINGS.items()]
        lines += ["", f"どの月にも「{r['any_month']}」を用いることができます。"]
    if r.get("least_rank"):
        lines += ["", "| 文書の種類 | 必要な職位 |", "|---|---|"]
        lines += [f"| {k}（{'確認者' if k == '議事録' else '発信者'}） | {v}以上 |" for k, v in r["least_rank"].items()]
    if r.get("issues"):
        lines += ["", "文面を読む人が使う指摘区分：" + "、".join(r["issues"]) + "。"]
    if r["measured"]:
        lines += ["", "総務・文書システムは、文書案ごとに登録された項目と起案票の登録事項をこの規程で照合します。文書チェック結果は"
                      "下書きで、文書の修正と発信は総務担当と各部署が行います。", ""]
    else:
        lines += ["", "この項目はシステムでは照合しません。文書読解エージェントが本文を読み、指摘します。文書チェック結果は"
                      "下書きで、文書の修正と発信は総務担当と各部署が行います。", ""]
    return "\n".join(lines)


def phrases() -> str:
    lines = ["# 標準表現 HYG-1 から HYG-10（架空）", "", "湊葉グループ（架空）の文書作成規程 BSK-8 が定める標準表現です。", "",
             NOTICE, "", "| 番号 | 誤りの種類 | 対象の文書 | 言い換え前 | 言い換え後 |", "|---|---|---|---|---|"]
    for row in PHRASES:
        p = _phrase(row)
        kinds = "すべて" if len(p["kinds"]) == len(KINDS) else "、".join(p["kinds"])
        for pair in p["pairs"]:
            lines.append(f"| {p['id']} | {p['title']} | {kinds} | {pair['before']} | {pair['after']} |")
    lines += ["", "チェック済み案では、文書読解エージェントが引用した文言だけを、選んだ組の言い換え後の表現に置き換えます。", ""]
    return "\n".join(lines)


def procedures() -> str:
    """The procedures (文書管理手続), both on one page: who numbers a draft again and who enters it in the register."""
    lines = ["# 文書管理手続 BST-1 と BST-2（架空）", "",
             "湊葉グループ（架空）の文書管理の手続です。文書番号の付し直しと文書発信簿への登録を、だれがどの条件で行うかを定めます。",
             "", NOTICE]
    for r in PROCEDURES:
        lines += ["", f"**{r['id']} {r['title']}。** {r['text']}"]
    lines += ["", "総務・文書システムは、この手続に反する付し直しと登録を断り、理由を示します。断ったときは何も変更しません。", ""]
    return "\n".join(lines)


def index() -> str:
    lines = ["# 文書作成規程（架空）", "",
             "**In English.** The document rules of Minatoba Group, a simulated manufacturing and trading group in Japan: eight "
             "rules, BSK-1 to BSK-8, on the parts each kind of document shows (external letters, internal notices and "
             "minutes), the document number, the addressee and its honorific, the opening and closing words and the "
             "seasonal greeting, the subject and one matter to a document, the rank of the sender, dates and deadlines, "
             "and the kind of document and its wording; ten standard wordings, HYG-1 to HYG-10; and the procedures BST-1 "
             "and BST-2 on who numbers a draft again and who enters it in the register. The office system "
             "holds the same records and checks a draft against them. These documents are written from those records "
             "by `demo-japan-company/tools/make_document_rules.py`. Nothing here describes a real company, rule or law.", "",
             "湊葉グループ（架空）の文書作成規程を、1項目ごとに1つの文書にしたものです。標準表現と文書管理手続は、それぞれ1つの文書にまとめています。"
             "総務・文書システムが同じ記録を保持し、それに基づいて文書案を照合します。これらの文書は "
             "`demo-japan-company/tools/make_document_rules.py` がその記録から書き出したもので、ナレッジソースとして人が"
             "調べるのに使えます。", "",
             "| 項目 | 文書 |", "|---|---|"]
    lines += [f"| {r['id']} {r['title']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines += ["| HYG-1 から HYG-10 標準表現 | [phrases.md](phrases.md) |",
              "| BST-1 と BST-2 文書管理手続 | [procedure.md](procedure.md) |"]
    return "\n".join(lines + [""])


def wanted() -> dict:
    out = {OUT / "README.md": index()}
    out.update({OUT / file_name(r): document(r) for r in RULES})
    out[OUT / "phrases.md"] = phrases()
    out[OUT / "procedure.md"] = procedures()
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
