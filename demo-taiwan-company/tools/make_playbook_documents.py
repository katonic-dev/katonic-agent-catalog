"""Write the contract clause playbook (合約條款手冊) of the taiwan pack as documents, from the legal system's own records.

    python tools/make_playbook_documents.py           write taiwan/library/playbook/
    python tools/make_playbook_documents.py --check   write nothing; exit 1 if a document differs

The playbook HYR-1 to HYR-8 is held by the legal system of demo-taiwan-company (taiwan_company/seed_legal.py). The same
positions are written here as one Markdown file for each topic, for a knowledge source a person can search. The
procedure HYC-1 to HYC-4 for the reply to a contract and its release for the seal is written as procedures.md. So the
documents cannot drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from taiwan_company.seed_legal import ACCEPTABLE, BEYOND, PLAYBOOK, PROCEDURES, PURCHASE, SALE, STANDARD  # noqa: E402

OUT = SERVICE.parent / "taiwan" / "library" / "playbook"
NOTICE = ("> 榕汐集團是模擬的公司，本檔案也是模擬的，僅供展示。這裡不描述任何真實的公司、規定、法律、法院或機構。"
          "手冊所列立場是公司自己的制度，不引用任何法律條文。")


def file_name(p: dict) -> str:
    return "hyr-%02d.md" % int(p["id"].split("-")[1])


def document(p: dict) -> str:
    required = "必備條款：合約中必須約定本主題，沒有約定的，審閱時列為缺少必備條款。" if p["required"] else \
        "非必備條款：合約中可以不約定本主題，沒有約定的，審閱時列為未約定。"
    lines = [f"# {p['id']} {p['title']}（模擬）", "", "榕汐集團（模擬）合約條款手冊的一個主題。", "", NOTICE, "",
             f"**{p['id']} {p['title']}。** {required}", "", "| 立場 | 說明 |", "|---|---|"]
    lines += [f"| {k} | {p['positions'][k]} |" for k in (STANDARD, ACCEPTABLE, BEYOND)]
    if p.get("bands"):
        unit = p["unit"]
        lines += ["", "法務登記本主題的數字之後，系統按下表判斷立場。區間兩端都計入；不在兩個區間之內的，即超出底線。", "",
                  "| 合約類型 | 標準立場 | 可接受立場 |", "|---|---|---|"]
        for kind in (PURCHASE, SALE):
            cells = []
            for name in (STANDARD, ACCEPTABLE):
                lo, hi = p["bands"][kind][name]
                cells.append(f"{lo}{unit}至{hi}{unit}" if lo is not None and hi is not None and lo != hi else
                             f"{lo}{unit}" if lo is not None and lo == hi else
                             f"不少於{lo}{unit}" if lo is not None else f"不超過{hi}{unit}")
            lines.append(f"| {kind} | {cells[0]} | {cells[1]} |")
    if p.get("choices"):
        lines += ["", "| 約定方式 | 立場 |", "|---|---|"] + [f"| {k} | {v} |" for k, v in p["choices"].items()]
    lines += ["", "標準措辭（不是標準立場時，供法務專員回覆對方使用）：", "",
              f"- 採購合約：{p['wording'][PURCHASE]}", f"- 銷售合約：{p['wording'][SALE]}", "",
              "合約條款手冊就是 HYR-1 至 HYR-8 這八個主題。手冊沒有列出的主題，手冊對此沒有立場，由法務專員決定如何處理。", ""]
    return "\n".join(lines)


def procedures() -> str:
    lines = [f"# 合約作業程序 {PROCEDURES[0]['id']} 至 {PROCEDURES[-1]['id']}（模擬）", "",
             "榕汐集團（模擬）對合約的回覆、送出和核准用印所依據的作業程序。", "", NOTICE, ""]
    for p in PROCEDURES:
        lines += [f"**{p['id']} {p['title']}。** {p['says']}", ""]
    return "\n".join(lines + ["條款本身的立場見合約條款手冊 HYR-1 至 HYR-8。", ""])


def index() -> str:
    lines = ["# 合約條款手冊（模擬）", "",
             "**In English.** The contract clause playbook of Rongxi Group, a simulated manufacturing and trading group: "
             "eight topics, HYR-1 to HYR-8, each with its standard position, its acceptable position, its bottom line and "
             "its standard wording for a purchase contract and a sales contract. The legal system holds the same records "
             "and measures a contract against them. The procedure HYC-1 to HYC-4 for the reply to a contract and its release "
             "for the seal is in procedures.md. These documents are written from those records by "
             "`demo-taiwan-company/tools/make_playbook_documents.py`. Nothing here describes a real company, rule or law.", "",
             "榕汐集團（模擬）的合約條款手冊，每個主題一個檔案。法務系統儲存同樣的記錄，並據此衡量合約；"
             "這些檔案由 `demo-taiwan-company/tools/make_playbook_documents.py` 根據這些記錄寫出，可以作為知識來源供人查閱。", "",
             "| 主題 | 必備 | 檔案 |", "|---|---|---|"]
    lines += [f"| {p['id']} {p['title']} | {'是' if p['required'] else '否'} | [{file_name(p)}]({file_name(p)}) |" for p in PLAYBOOK]
    lines += ["", "合約的回覆、送出和核准用印所依據的作業程序 HYC-1 至 HYC-4，見 [procedures.md](procedures.md)。"]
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
