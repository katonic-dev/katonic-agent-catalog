"""Write the company's after-sales rules (アフターサービス規程) and procedures (アフターサービス手続) of the japan pack as
documents, from the service system's own records.

    python tools/make_service_rule_documents.py           write japan/library/service-rules/
    python tools/make_service_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules ASK-1 to ASK-8 and the procedures AST-1 to AST-5 are held by the service system of demo-japan-company
(japan_company/seed_service.py). They are written here as one Markdown file for each rule and one for the procedures,
for a knowledge source a person can search. So the documents cannot drift from the records: change the seed and run the
script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from japan_company.seed_common import yen  # noqa: E402
from japan_company.seed_service import CATEGORIES, GRADES, PROCEDURES, RULES  # noqa: E402

OUT = SERVICE.parent / "japan" / "library" / "service-rules"
NOTICE = ("> 湊葉グループは架空の企業グループであり、この文書も模擬データです。実在の会社、規程、法令または機関を示すものでは"
          "ありません。アフターサービス規程は当社が定めた社内の規程で、法令の条文を引用していません。")


def file_name(r: dict) -> str:
    return "ask-%02d.md" % int(r["id"].split("-")[1])


def document(r: dict) -> str:
    lines = [f"# {r['id']} {r['title']}（架空）", "", "湊葉グループ（架空）のアフターサービス規程の1条です。", "", NOTICE, "",
             f"**{r['id']} {r['title']}。** {r['says']}"]
    if r.get("months"):
        lines += ["", "| 区分 | 保証期間 |", "|---|---|"]
        lines += [f"| {c} | " + (f"{r['months'][c]}か月" if r["months"][c] else "保証の対象外") + " |" for c in CATEGORIES]
    if r.get("hours"):
        lines += ["", "| 保守区分 | 訪問の手配期限 |", "|---|---|"]
        lines += [f"| {g} | 受付から{r['hours'][g]}時間 |" for g in GRADES]
    if r.get("most"):
        lines += ["", f"補償の上限は、対象の受注明細の金額（税込）の{r['percent']}%と{yen(r['most'])}のいずれか低い額です。"]
    if r["id"] == "ASK-3":
        lines += ["", f"返品期限は{r['days']}日です。問い合わせの受付日が納入日から{r['days']}日以内（{r['days']}日目を含む）であれば、"
                      "返品期限内です。"]
    lines += ["", "アフターサービスシステムは、問い合わせごとに登録された事実をこの規程で照合します。対応メモは下書きで、"
                  "問い合わせへの対応はサポート担当が決めます。", ""]
    return "\n".join(lines)


PROCEDURES_FILE = "procedure.md"


def procedures() -> str:
    """The procedures (アフターサービス手続), all on one page: who replies, decides, arranges a visit and closes."""
    lines = ["# アフターサービス手続 AST-1 から AST-5（架空）", "",
             "湊葉グループ（架空）のアフターサービスの手続です。お客様への返信、対応の決定、訪問の手配、問い合わせの完了を、だれが"
             "どの条件で行うかを定めます。", "", NOTICE]
    for r in PROCEDURES:
        lines += ["", f"**{r['id']} {r['title']}。** {r['says']}"]
    return "\n".join(lines + ["", "アフターサービスシステムは、この手続に反するものを断り、理由を示します。断ったときは何も変更しません。", ""])


def index() -> str:
    lines = ["# アフターサービス規程（架空）", "",
             "**In English.** The after-sales rules of Minatoba Group, a simulated manufacturing and trading group in Japan: eight "
             "rules, ASK-1 to ASK-8, on the warranty by kind of product, damage from misuse, the return window, who bears "
             "the shipping, the time to arrange a visit by maintenance class, the ceiling of compensation, when a ticket "
             "goes to the support supervisor and the deadline of the first answer, and the procedures AST-1 to AST-5 on who "
             "replies, decides, arranges a visit and closes a ticket. The service system holds the same "
             "records and measures a ticket against them. These documents are written from those records by "
             "`demo-japan-company/tools/make_service_rule_documents.py`. Nothing here describes a real company, rule or law.", "",
             "湊葉グループ（架空）のアフターサービス規程を、1条ごとに1つの文書にしたものです。アフターサービス手続は1つの文書に"
             "まとめています。アフターサービスシステムが同じ"
             "記録を保持し、それに基づいて問い合わせを照合します。これらの文書は "
             "`demo-japan-company/tools/make_service_rule_documents.py` がその記録から書き出したもので、ナレッジソースとして"
             "人が調べるのに使えます。", "",
             "| 条 | 文書 |", "|---|---|"]
    lines += [f"| {r['id']} {r['title']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines.append(f"| AST-1 から AST-5 アフターサービス手続 | [{PROCEDURES_FILE}]({PROCEDURES_FILE}) |")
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
