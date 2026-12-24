"""Write the company's ringi rules (稟議規程), standard wordings (定型文) and procedure (稟議手続) of the japan pack as
documents, from the approval system's own records.

    python tools/make_ringi_rule_documents.py           write japan/library/ringi-rules/
    python tools/make_ringi_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules RGK-1 to RGK-8, the standard wordings TKB-1 to TKB-6 and the procedure RGT-1 to RGT-4 are held by the approval
system of demo-japan-company (japan_company/seed_approval.py). The same rules are written here as one Markdown file for
each rule, and the wordings and the procedure as one file each, for a knowledge source a person can search. So the documents cannot drift from the records: change the
seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from japan_company.seed_approval import (CEILINGS, CONSULTED, LEAST_DAYS, LEVELS, NEEDS_REASON, OUTCOMES,  # noqa: E402
                                         OUTSIDE_BUDGET_CONSULTED, PHRASES, PROCEDURES, RULES)
from japan_company.seed_common import yen  # noqa: E402
from japan_company.seed_registry import DEPARTMENTS  # noqa: E402

OUT = SERVICE.parent / "japan" / "library" / "ringi-rules"
NOTICE = ("> 湊葉グループは架空の企業グループであり、この文書も模擬データです。実在の会社、規程、法令または機関を示すものでは"
          "ありません。稟議規程は当社が定めた社内の規程で、法令の条文を引用していません。")
DEPARTMENT_NAMES = {d[0]: d[1] for d in DEPARTMENTS}


def file_name(r: dict) -> str:
    return "rgk-%02d.md" % int(r["id"].split("-")[1])


def band(level: str) -> str:
    at = LEVELS.index(level)
    if at == 0:
        return f"{yen(CEILINGS[level])}以下"
    if level not in CEILINGS:
        return f"{yen(CEILINGS[LEVELS[at - 1]])}を超えるもの"
    return f"{yen(CEILINGS[LEVELS[at - 1]] + 1)}から{yen(CEILINGS[level])}まで"


def document(r: dict) -> str:
    lines = [f"# {r['id']} {r['title']}（架空）", "", "湊葉グループ（架空）の稟議規程の1条です。稟議金額はすべて消費税を含まない金額（税抜）です。",
             "", NOTICE, "", f"**{r['id']} {r['title']}。** {r['text']}"]
    if r["id"] == "RGK-1":
        lines += ["", "| 記載事項 |", "|---|"] + [f"| {item} |" for item in r["items"]]
    if r["id"] == "RGK-3":
        lines += ["", "| 決裁区分 | 稟議金額（税抜） |", "|---|---|"] + [f"| {lv}決裁 | {band(lv)} |" for lv in LEVELS]
    if r["id"] == "RGK-4":
        lines += ["", f"物品の購入または発注を伴う稟議で稟議金額が{yen(r['from_amount'])}ちょうどのものも、相見積が必要です。"
                      f"見積書が{r['least_quotes']}社分ちょうどであれば足ります。"]
    if r["id"] == "RGK-5":
        lines += ["", "稟議金額が残額ちょうどのものは予算内です。"]
    if r["id"] == "RGK-6":
        lines += ["", f"発注日が起案日と同じ日のものは事後稟議に当たりません。比較する期間は、起案日より前の{r['split_days']}日以内"
                      f"（{r['split_days']}日目を含む）です。発注先の記載がない稟議書は比較しません。"]
    if r["id"] == "RGK-7":
        lines += ["", "| 稟議の種別 | 合議先 |", "|---|---|"]
        lines += [f"| {kind} | " + ("、".join(DEPARTMENT_NAMES[d] for d in deps) or "合議を要しない") + " |"
                  for kind, deps in CONSULTED.items()]
        lines += ["", f"予算外の稟議は、あわせて{DEPARTMENT_NAMES[OUTSIDE_BUDGET_CONSULTED]}に合議します。"]
    if r["id"] == "RGK-8":
        lines += ["", "| 決裁区分 | 起案日から決裁希望日までの日数 |", "|---|---|"]
        lines += [f"| {lv}決裁 | {LEAST_DAYS[lv]}日以上 |" for lv in LEVELS]
        lines += ["", "日数がちょうどのものは足ります。"]
    lines += ["", "稟議システムは、稟議書ごとに記録された事実をこの規程で照合します。稟議書チェック結果は起案者に向けた下書きで、"
                  "稟議書の申請、承認、決裁はそれぞれの担当者が行います。", ""]
    return "\n".join(lines)


def phrases() -> str:
    lines = ["# 稟議書の定型文（架空）", "", "湊葉グループ（架空）が稟議書に使う定型文です。稟議書チェックのチェック済み案は、起案者の"
             "くだけた表現を、ここに挙げた定型文にだけ置き換えます。", "", NOTICE, "",
             "| 番号 | 定型文 | 用途 | 置き換える表現の例 |", "|---|---|---|---|"]
    lines += [f"| {ident} | {wording} | {use} | " + "、".join(f"「{x}」" for x in instead) + " |"
              for ident, wording, use, instead in PHRASES]
    return "\n".join(lines + [""])


def procedure() -> str:
    lines = ["# 稟議手続（架空）", "", "湊葉グループ（架空）の稟議書を、申請してから決裁するまでの手続です。申請、統制上の確認、決裁ルートの"
             "各段階の記録は、それぞれの担当者が自分の社員番号で行います。稟議システムは、この手続に合わないものを断ります。", "", NOTICE]
    for r in PROCEDURES:
        lines += ["", f"**{r['id']} {r['title']}。** {r['text']}"]
        if r["id"] == "RGT-3":
            lines += ["", "| 段階 | 記録できる結果 |", "|---|---|"]
            lines += [f"| {kind} | " + "、".join(x + ("（理由が必要）" if x in NEEDS_REASON else "") for x in outcomes) + " |"
                      for kind, outcomes in OUTCOMES.items()]
    return "\n".join(lines + [""])


def index() -> str:
    lines = ["# 稟議規程（架空）", "",
             "**In English.** The ringi rules of Minatoba Group, a simulated manufacturing and trading group in Japan: eight rules, "
             "RGK-1 to RGK-8, on the items a ringi request must fill in, the amount, the approval-authority table, "
             "competitive quotations, the budget, an order before approval and a request split to lower the level, "
             "consultations, and the days from drafting to the decision, with the six standard wordings TKB-1 to TKB-6 a "
             "checked draft may use and the procedure RGT-1 to RGT-4 from the submission to the decision. The approval system holds the same records and measures a request against them. These "
             "documents are written from those records by `demo-japan-company/tools/make_ringi_rule_documents.py`. Nothing "
             "here describes a real company, rule or law.", "",
             "湊葉グループ（架空）の稟議規程を、1条ごとに1つの文書にしたものです。稟議書の定型文と稟議手続は、それぞれ1つの文書にまとめています。稟議"
             "システムが同じ記録を保持し、それに基づいて稟議書を照合します。これらの文書は "
             "`demo-japan-company/tools/make_ringi_rule_documents.py` がその記録から書き出したもので、ナレッジソースとして"
             "人が調べるのに使えます。", "",
             "| 条 | 文書 |", "|---|---|"]
    lines += [f"| {r['id']} {r['title']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines += ["| TKB-1 から TKB-6 稟議書の定型文 | [phrases.md](phrases.md) |",
              "| RGT-1 から RGT-4 稟議手続 | [procedure.md](procedure.md) |"]
    return "\n".join(lines + [""])


def wanted() -> dict:
    out = {OUT / "README.md": index()}
    out.update({OUT / file_name(r): document(r) for r in RULES})
    out[OUT / "phrases.md"] = phrases()
    out[OUT / "procedure.md"] = procedure()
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
