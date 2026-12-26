"""Write the expense rules (経費精算規程) of the japan pack as documents, from the finance system's own records.

    python tools/make_expense_rule_documents.py           write japan/library/expense-rules/
    python tools/make_expense_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules SSK-1 to SSK-8 and the procedures SST-1 to SST-4 are held by the finance system of demo-japan-company
(japan_company/seed_finance.py). They are written here as one Markdown file for each rule and one for the procedures, for a knowledge source a person can search. So the documents
cannot drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from japan_company.seed_common import yen  # noqa: E402
from japan_company.seed_finance import CATEGORIES, GRADES, PROCEDURES, RULES, UNITS  # noqa: E402

OUT = SERVICE.parent / "japan" / "library" / "expense-rules"
NOTICE = ("> 湊葉グループは架空の企業グループで、この文書も模擬データです。実在の会社、規程、法令、機関を述べたものではありません。"
          "経費精算規程は当社の社内規程であり、法令の条文を引用していません。証憑の登録番号はすべて「T0」で始まる模擬の番号で、"
          "実在する登録番号の検査用数字の計算に合わないため、実在の番号と取り違えることはありません。")


def file_name(r: dict) -> str:
    return "ssk-%02d.md" % int(r["id"].split("-")[1])


def document(r: dict) -> str:
    lines = [f"# {r['id']} {r['title']}（架空）", "", "湊葉グループ（架空）の経費精算規程の一条です。", "", NOTICE, "",
             f"**{r['id']} {r['title']}。** {r['says']}"]
    if r.get("kinds"):
        lines += ["", "証憑の種類は次の二つです：" + "、".join(r["kinds"]) + "。"]
    if r.get("addressee_from"):
        lines += ["", f"宛名を要する適格簡易請求書の合計額は{yen(r['addressee_from'])}以上です（{yen(r['addressee_from'])}ちょうどは宛名を要します）。"
                      f"消費税額と計算額の差は{yen(r['tax_slack'])}以内を許容します（{yen(r['tax_slack'])}ちょうどは許容の範囲内です）。"
                      "税率は" + "%と".join(str(x) for x in r["rates"]) + "%です。"]
    if r.get("days"):
        lines += ["", f"日数は{r['days']}日で、{r['days']}日目は期限内です。"]
    if r.get("limits"):
        lines += ["", "| 費目 | 単位 | " + " | ".join(GRADES) + " |", "|---|---|" + "---|" * len(GRADES)]
        for category in CATEGORIES:
            limit = r["limits"][category]
            cells = [("%s%s" % (limit["per"], yen(limit[g]))) if limit[g] is not None else "上限なし" for g in GRADES]
            lines.append(f"| {category} | {UNITS[category]} | " + " | ".join(cells) + " |")
        lines += ["", "上限は単位ごとの額に申請の明細の数量を乗じた額です。職位区分は組織・取引先の登録によります。"
                      "利用理由として認めるものは次のとおりです：" + "、".join(r["taxi_reasons"]) + "。"]
    if r.get("levels"):
        lines += ["", "| 申請総額（税込） | 承認区分 |", "|---|---|"]
        low = None
        for band in r["levels"]:
            top = band["up_to"]
            span = (f"{yen(top)}以下" if low is None else
                    f"{yen(low + 1)}以上{yen(top)}以下" if top is not None else f"{yen(low)}を超えるもの")
            lines.append(f"| {span} | {band['level']} |")
            low = top
    lines += ["", "経理システムはこの規程に照らして各経費精算申請を照合します。チェック結果は下書きで、申請を先へ進めるかどうかは"
                  "経理担当が判断します。", ""]
    return "\n".join(lines)


PROCEDURES_FILE = "procedure.md"


def procedures() -> str:
    """The procedures (経費精算手続), all on one page: who approves, returns, settles and reverses."""
    lines = ["# 経費精算手続 SST-1 から SST-4（架空）", "",
             "湊葉グループ（架空）の経費精算の手続です。経費精算申請の承認、差戻し、精算、精算の取消をだれがどの条件で行うかを定めます。",
             "", NOTICE]
    for r in PROCEDURES:
        lines += ["", f"**{r['id']} {r['title']}。** {r['says']}"]
    lines += ["", "経理システムはこの手続に反する承認、差戻し、精算、取消を断り、理由を示します。断ったときは何も変更しません。", ""]
    return "\n".join(lines)


def index() -> str:
    lines = ["# 経費精算規程（架空）", "",
             "**In English.** The expense rules of Minatoba Group, a simulated manufacturing and trading group in Japan: "
             "eight rules, SSK-1 to SSK-8, on a receipt for every line, the particulars of a qualified invoice, the line's "
             "amount against the receipt, the claim window, the limits by category and grade, a receipt claimed twice, the "
             "settlement of an advance and the approval levels, and the procedures SST-1 to SST-4 on who approves, returns, "
             "settles and reverses. The finance system holds the same records and measures a "
             "claim against them. These documents are written from those records by "
             "`demo-japan-company/tools/make_expense_rule_documents.py`. Nothing here describes a real company, rule or law.",
             "",
             "湊葉グループ（架空）の経費精算規程を条ごとに一つのファイルに、経費精算手続を一つのファイルにまとめたものです。経理システムは同じ記録を保存し、"
             "それに照らして経費精算申請を照合します。これらのファイルは `demo-japan-company/tools/make_expense_rule_documents.py` が"
             "その記録から書き出しており、人が調べるための知識ソースとして使えます。", "",
             "| 条 | ファイル |", "|---|---|"]
    lines += [f"| {r['id']} {r['title']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines.append(f"| SST-1 から SST-4 経費精算手続 | [{PROCEDURES_FILE}]({PROCEDURES_FILE}) |")
    return "\n".join(lines + [""])


def wanted() -> dict:
    out = {OUT / "README.md": index()}
    out.update({OUT / file_name(r): document(r) for r in RULES})
    out[OUT / PROCEDURES_FILE] = procedures()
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
