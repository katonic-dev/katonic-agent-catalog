"""Write the contract review standard (契約審査基準) of the japan pack as documents, from the legal system's own records.

    python tools/make_playbook_documents.py           write japan/library/playbook/
    python tools/make_playbook_documents.py --check   write nothing; exit 1 if a document differs

The standard KSK-1 to KSK-8 and the procedures KST-1 and KST-2 are held by the legal system of demo-japan-company
(japan_company/seed_legal.py). They are written here as one Markdown file for each topic and one for the procedures, for a
knowledge source a person can search. So the
documents cannot drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from japan_company.seed_legal import (ACCEPTABLE, BEYOND, PLAYBOOK, PROCEDURES, PURCHASE, SALE, STANDARD,  # noqa: E402
                                      band_text)

OUT = SERVICE.parent / "japan" / "library" / "playbook"
NOTICE = ("> 湊葉グループは架空の企業グループで、この文書も模擬データです。実在の会社、規程、法令、裁判所、機関を述べたもの"
          "ではありません。基準の区分は当社の社内規程であり、法令の条文を引用していません。")


def file_name(p: dict) -> str:
    return "ksk-%02d.md" % int(p["id"].split("-")[1])


def document(p: dict) -> str:
    required = ("必須の項目：契約書に必ず定めます。この項目を定める条項がない場合、審査では必須条項なしとします。"
                if p["required"] else
                "任意の項目：契約書に定めなくてもかまいません。この項目を定める条項がない場合、審査では定めなしとします。")
    lines = [f"# {p['id']} {p['title']}（架空）", "", "湊葉グループ（架空）の契約審査基準の一項目です。", "", NOTICE, "",
             f"**{p['id']} {p['title']}。** {required}", "", "| 区分 | 説明 |", "|---|---|"]
    lines += [f"| {k} | {p['positions'][k]} |" for k in (STANDARD, ACCEPTABLE, BEYOND)]
    if p.get("bands"):
        unit = p["unit"]
        lines += ["", "法務部がこの項目の数値を登録すると、法務システムが次の表で区分を付けます。「以上」「以下」はその数値を含み、「を超え」は含みません。"
                      "どちらの範囲にも入らない数値は基準外です。", "",
                  "| 契約の種類 | 標準 | 許容 |", "|---|---|---|"]
        for kind in (PURCHASE, SALE):
            bands = p["bands"][kind]
            lines.append(f"| {kind} | {band_text(bands[STANDARD], unit)} | {band_text(bands[ACCEPTABLE], unit)} |")
    if p.get("choices"):
        lines += ["", "| 定め方 | 区分 |", "|---|---|"] + [f"| {k} | {v} |" for k, v in p["choices"].items()]
    lines += ["", "標準文言（標準でない場合に、法務担当が相手方への回答に使います）：", "",
              f"- 購買契約：{p['wording'][PURCHASE]}", f"- 販売契約：{p['wording'][SALE]}", "",
              "契約審査基準は KSK-1 から KSK-8 の8項目です。基準にない項目について基準は定めておらず、扱いは法務担当が決めます。",
              ""]
    return "\n".join(lines)


def procedures() -> str:
    """The procedures (契約回答手続), both on one page: what a reply to the counterparty answers and who sends it."""
    lines = ["# 契約回答手続 KST-1 と KST-2（架空）", "",
             "湊葉グループ（架空）の契約回答の手続です。相手方への回答案が何に答えるか、だれが回答を送信するかを定めます。", "", NOTICE]
    for p in PROCEDURES:
        lines += ["", f"**{p['id']} {p['title']}。** {p['text']}"]
    lines += ["", "法務システムは、この手続に反する回答案の保存と回答の送信を断り、理由を示します。断ったときは何も変更しません。", ""]
    return "\n".join(lines)


def index() -> str:
    lines = ["# 契約審査基準（架空）", "",
             "**In English.** The contract review standard of Minatoba Group, a simulated manufacturing and trading group in "
             "Japan: eight topics, KSK-1 to KSK-8, each with its standard, acceptable and beyond-the-standard positions and "
             "its standard wording for a purchase contract and a sales contract; and the procedures KST-1 and KST-2 on what a "
             "reply to the counterparty answers and who sends it. The legal system holds the same records "
             "and measures a contract against them. These documents are written from those records by "
             "`demo-japan-company/tools/make_playbook_documents.py`. Nothing here describes a real company, rule or law.", "",
             "湊葉グループ（架空）の契約審査基準を項目ごとに一つのファイルに、契約回答手続を一つのファイルにまとめたものです。法務システムは同じ記録を保存し、"
             "それに照らして契約書を照合します。これらのファイルは `demo-japan-company/tools/make_playbook_documents.py` が"
             "その記録から書き出しており、人が調べるための知識ソースとして使えます。", "",
             "| 項目 | 必須 | ファイル |", "|---|---|---|"]
    lines += [f"| {p['id']} {p['title']} | {'必須' if p['required'] else '任意'} | [{file_name(p)}]({file_name(p)}) |"
              for p in PLAYBOOK]
    lines.append("| KST-1 と KST-2 契約回答手続 | - | [procedure.md](procedure.md) |")
    return "\n".join(lines + [""])


def wanted() -> dict:
    out = {OUT / "README.md": index()}
    out.update({OUT / file_name(p): document(p) for p in PLAYBOOK})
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
    if check and not differ and not extra:
        print("japan/library/playbook is what the script writes")
    return 1 if differ or extra else 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
