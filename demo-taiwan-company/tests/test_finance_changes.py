"""The changes of the finance system: a claim approved or returned, submitted again with corrections, booked with a
voucher, and a voucher reversed. Also the three reads that show them and the arrival of the larger claims. Every case the
page names is held here, on the company date of the page and on dates to the end of 2028."""
import json

import pytest

from change_helpers import BLANKS, company_on, held, made, refused, word_problems
from conftest import H
from taiwan_company.seed import build_all
from taiwan_company.systems.finance import MOST_LINES, line_numbers

DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-01-31", "2027-02-28", "2027-04-01", "2027-08-15", "2027-12-31",
         "2028-01-01", "2028-02-29", "2028-03-01", "2028-04-02", "2028-09-30", "2028-12-31"]
CLEAN = "交財務專員：各項均符合費用報銷辦法"


def path(ident, end):
    return f"/finance/claims/{ident}/{end}"


def read(client, address):
    r = client.get(address, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def progress(client, ident):
    return read(client, path(ident, "progress"))


def reviewed(client, ident, findings=None) -> int:
    """Save a review that says every line follows the rules, whatever the claim holds. Returns its version."""
    body = {"rows": [{"item": "第1行", "what_the_records_show": "一致。", "mark": "符合制度"}], "proposal": CLEAN}
    if findings is not None:
        body["findings"] = findings
    return made(client, path(ident, "reviews"), body)["draft"]["version"]


def finding(ident, mark="需關注", line="1", category=""):
    return {"record": ident, "quote": "餐費", "mark": mark, "finding": "類別待核對。", "line": line, "category": category}


def decision(who, version=1, outcome="核准", note=""):
    return {"decided_by": who, "outcome": outcome, "review_version": version, "note": note}


def approve(client, ident, who, note=""):
    return made(client, path(ident, "decision"), decision(who, reviewed(client, ident), note=note))


def give_back(client, ident, who):
    return made(client, path(ident, "decision"), decision(who, reviewed(client, ident), "退回", "請補件。"))


def invoice(number="SM00519901", total=430, issued_on="2026-11-28", entity=("榕汐國際貿易股份有限公司", "90270003"), **more):
    return {"number": number, "issued_on": issued_on, "seller": "嵐途小客車租賃有限公司", "seller_tax_no": "90310302",
            "buyer": entity[0], "buyer_tax_no": entity[1], "item": "車資", "total": total, **more}


def sent(who, *corrections, note=""):
    return {"submitted_by": who, "corrections": list(corrections), "note": note}


def booked(client, ident, who="RNE-1302"):
    return made(client, path(ident, "voucher"), {"posted_by": who})["voucher"]


def rows(voucher):
    return [(r["side"], r["account"], r["amount"]) for r in voucher["rows"]]


# ------------------------------------------------------------ approve or return

def test_a_clean_claim_is_approved_by_the_head_of_the_claimants_department_and_by_nobody_else(client, store):
    version = reviewed(client, "FYD-5101")
    for who, says in (("RNE-1201", "業務部經理王志明（RNE-1201）不得核准（FYC-1）"), ("RNE-1102", "（FYC-2）"),
                      ("RNE-1000", "FYC-1"), ("RNE-1301", "FYC-1")):
        refused(client, store, path("FYD-5101", "decision"), decision(who, version), 409, says,
                "報銷總額新臺幣6,230元由部門主管核准，即採購部經理張家豪（RNE-1101）")
    answer = made(client, path("FYD-5101", "decision"), decision(" rne-1101 ", version))
    assert answer["status"] == "已核准" and answer["decision"] == {
        "outcome": "核准", "decided_by": "RNE-1101", "decided_on": "2026-11-30", "review_version": 1, "claim_total": 6230.0,
        "level": "部門主管", "note": ""}
    seen = progress(client, "FYD-5101")
    assert seen["status"] == "已核准" and seen["decisions"] == [answer["decision"]] and seen["vouchers"] == []
    assert read(client, "/finance/claims/FYD-5101")["status"] == "已核准"
    for outcome in ("核准", "退回"):
        refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101", version, outcome, "再次"), 409, "的狀態為已核准")
    client.post("/admin/reset/finance", headers=H)
    assert progress(client, "FYD-5101")["status"] == "待審核" and store.data["fn_decisions"] == {}


def test_the_head_who_is_the_claimant_does_not_approve_and_the_manager_does(client, store):
    reviewed(client, "FYD-5103")
    said = refused(client, store, path("FYD-5103", "decision"), decision("RNE-1201"), 409)
    assert said == ("FYD-5103 的報銷總額新臺幣25,000元由部門主管核准，而業務部經理王志明（RNE-1201）即為報銷人。依 FYC-2 由其主管"
                    "總經理黃柏翰（RNE-1000）核准。業務部經理王志明（RNE-1201）不得核准（FYC-2）。未變更任何內容。")
    refused(client, store, path("FYD-5103", "decision"), decision("RNE-1301"), 409, "RNE-1000", "（RNE-1301）不得核准")
    assert progress(client, "FYD-5103")["approval"]["approver"] == {"id": "RNE-1000", "name": "黃柏翰", "title": "總經理"}
    assert made(client, path("FYD-5103", "decision"), decision("RNE-1000"))["decision"]["level"] == "部門主管"


@pytest.mark.parametrize("ident, who, says", [
    ("FYD-5102", "RNE-1201", ("第2行為缺少發票", "FYR-1", "新臺幣430元")),
    ("FYD-5104", "RNE-1201", ("SM00500101", "FYD-5001 第1行", "FYR-6")),
    ("FYD-5105", "RNE-1101", ("第1行為買受人不符", "FYR-3", "榕汐國際貿易股份有限公司")),
    ("FYD-5108", "RNE-1201", ("第1行為金額不一致", "FYR-2", "兩者相差新臺幣360元")),
])
def test_a_claim_that_breaks_a_rule_is_not_approved_whatever_the_saved_review_says(client, store, ident, who, says):
    reviewed(client, ident)
    refused(client, store, path(ident, "decision"), decision(who, note="同意"), 409, "依 FYC-1 不得核准", *says)
    assert progress(client, ident)["obstacles"]


def test_every_obstacle_is_in_one_refusal(client, store):
    claim = store.data["fn_claims"]["FYD-5102"]
    claim["lines"][0]["amount"] = 4100.0
    claim["lines"][0]["invoice"]["number"] = "SM00500101"
    reviewed(client, "FYD-5102", [finding("FYD-5102", category="交通費")])
    refused(client, store, path("FYD-5102", "decision"), decision("RNE-1201"), 409, "第1行為金額不一致、超出限額，不符合 FYR-2、FYR-5",
            "第2行為缺少發票", "FYR-6", "判斷第1行的類別為交通費，與申報的交際費不同")
    assert len(progress(client, "FYD-5102")["obstacles"]) == 3


def test_a_category_the_named_review_doubts_blocks_the_approval(client, store):
    doubt = reviewed(client, "FYD-5106", [finding("FYD-5106", category="交際費")])
    said = refused(client, store, path("FYD-5106", "decision"), decision("RNE-1000", doubt, note="同意"), 409)
    assert said == "第1版審核意見判斷第1行的類別為交際費，與申報的交通費不同。依 FYC-1 不得核准。未變更任何內容。"
    # The claimant is the head of the department here as well.
    clean = reviewed(client, "FYD-5106")
    refused(client, store, path("FYD-5106", "decision"), decision("RNE-1101", clean), 409, "FYC-2", "RNE-1000")
    made(client, path("FYD-5106", "decision"), decision("RNE-1000", clean))


@pytest.mark.parametrize("line, category, blocks", [
    ("1", "交際費", True), ("第1行", " 交際費。", True), ("０1", "交際費", True), ("1、2", "住宿費", True),
    ("1 次數不符", "交際費", True), ("1 圓山飯店住宿", "交際費", True), ("1日餐費", "交際費", True), ("第1行，2 次數不符", "交際費", True),
    ("第2行，1 次搭乘", "交際費", False), ("1次", "交際費", False),
    ("（1）新臺幣 4,800 元", "交際費", True), ("新臺幣 4,800 元（1）", "交際費", True), ("（1）2 晚住宿", "交際費", True),
    ("新臺幣 4,800 元", "交際費", False), ("第2行（1）", "交際費", False), ("2 晚餐（1人）", "交際費", False),
    ("第一行", "交際費", True), ("一", "交際費", True), ("第二、一行", "交際費", True), ("第一行和第二行", "交際費", True),
    ("第十一行", "交際費", False), ("第二十行", "交際費", False), ("第二行", "交際費", False), ("那一行", "交際費", False),
    ("一" * 5000, "交際費", False),
    ("1", "交通費", False), ("1", "無法判斷", False), ("1", "", False), ("無", "交際費", False), ("", "交際費", False),
    ("11", "交際費", False), ("9" * 5000, "交際費", False)])
def test_a_finding_blocks_only_when_it_names_the_line_and_another_category(client, line, category, blocks):
    reviewed(client, "FYD-5106", [finding("FYD-5106", "無需提示", line, category)])
    r = client.post(path("FYD-5106", "decision"), json=decision("RNE-1000"), headers=H)
    assert r.status_code == (409 if blocks else 200), r.text


@pytest.mark.parametrize("text, lines", [
    ("第1行（住宿費，2晚）", "1"), ("第2行（通訊費，1月）", "2"), ("第1行(交通費)、第3行(通訊費，2次)", "1 3"), ("住宿費（第1行）", "1"),
    ("第1行 住宿費 2晚", "1"), ("第1行，2 晚", "1"), ("1 晚餐", "1"), ("第2行，1-3晚", "2"), ("第二行，十一月三日", "2"),
    ("第2行，11月3日", "2"), ("第3行，1,002元", "3"), ("FYD-5103 第2行", "2"), ("無", ""), ("2晚", ""),
    ("第一或第二行", "1 2"), ("1或3", "1 3"), ("第一行或三", "1 3"),
    ("1-3", "1 2 3"), ("1～3", "1 2 3"), ("1–3", "1 2 3"), ("第1行至第3行", "1 2 3"), ("第一至三行", "1 2 3"),
    ("第一行到第三行", "1 2 3"), ("第1、3-5行", "1 3 4 5"), ("3-1", "1 3"), ("第九至十一行", "9 10 11"),
    # A unit after a blank, with text after it.
    ("第1行，2 晚住宿", "1"), ("第1行 1-3 晚住宿", "1"), ("第1行 3 天 2 夜住宿", "1"), ("第3行 2 次搭乘", "3"), ("第3行 2 個月通訊費", "3"),
    ("第3行 2 月費用", "3"), ("第3行 2 元手續費", "3"), ("第一行，二 晚住宿", "1"),
    # Dates.
    ("第1行，2026-11-02 入住", "1"), ("第1行，2026/11/02 入住", "1"), ("第1行，2026.11.2入住", "1"), ("第1行，2026/11 月結", "1"),
    ("第1行，115/11/02 入住", "1"), ("第1行，2026-11-02至2026-11-03", "1"), ("第1行，2026-11-02至04", "1"),
    ("第1行 11 月 2 日入住", "1"), ("第1行 11 月 2 日本地交通", "1"),
    ("第1行 2026 年 11 月 2 日入住", "1"), ("第1行 11 月 2、3 日入住", "1"), ("第1行 11月2號入住", "1"), ("2026-11-02 第2行", "2"),
    # Amounts.
    ("第3行 2,600 元住宿", "3"), ("第3行 2,600", "3"), ("第3行 1,002.50元", "3"), ("第3行 新臺幣1,002", "3"), ("第3行 新台幣 2 元", "3"),
    ("第3行 NT$1,002", "3"), ("第3行 NT$ 2", "3"), ("第3行 ＮＴ＄２", "3"), ("第3行 新臺幣1-2", "3"), ("第3行 新臺幣500至2,600", "3"), ("第3行 1.5 萬元", "3"),
    ("新臺幣1,002 第2行", "2"), ("第1,2行，2,600元", "1 2"),
    # What still names a line: a word for what the line is about after a blank, a list, a range, and a figure of its own.
    ("1 晚餐、2 日用品", "1 2"), ("1 日支費", "1"), ("1 月租車位", "1"), ("2 年費", "2"), ("2 個人交通費", "2"), ("1-2 晚餐", "1 2"),
    ("1,2,3", "1 2 3"), ("1, 2", "1 2"), ("1/2", "1 2"), ("1.2", "1 2"), ("1.住宿費 2.交通費", "1 2"),
    ("第1、2行 2 晚住宿", "1 2"), ("第1行 2 晚住宿，第3行 2 次搭乘", "1 3"), ("2026-11-02 第1至3行", "1 2 3"), ("第 2 行", "2"),
    ("12", "12"), ("第2行/第3行", "2 3"),
    # A figure whose unit may open a word is a line number, whatever the word is.
    ("1 次數不符", "1"), ("1 晚數不符", "1"), ("1 天數不符", "1"), ("1 圓山飯店住宿", "1"), ("1 日餐費", "1"), ("1、2 次數不符", "1 2"),
    ("1-3 次數不符", "1 2 3"), ("1次數不符", "1"), ("1日用品", "1"), ("1個人交通費", "1"), ("1 百元商店", "1"), ("一 次數不符", "1"),
    ("1 行李費，2 次數不符", "1 2"), ("1 手續費 美金 2 交通費", "1 2"), ("1 住宿費 2 晚住宿", "1 2"), ("1 次數不符 第2行", "1 2"),
    ("第1行、2 次數不符", "1 2"), ("第1行和2 次數不符", "1 2"), ("第1行至3 次數不符", "1 2 3"), ("第1行 住宿費，2 次數不符", "1 2"),
    ("第1行 住宿費 2 日用品", "1 2"), ("第1行，2 晚餐", "1 2"), ("第1行，2日期不符", "1 2"),
    ("（住宿）一 次數不符", "1"), ("1 次數不符（見第3行）", "1 3"), ("（第1行）2 晚住宿", "1 2"),
    # It is none right after a line named as 第1行, and none anywhere when nothing follows the unit.
    ("第1行，2 次數不符", "1"), ("第1行：2 晚住宿", "1"), ("第 1 行，2 晚住宿", "1"), ("第1至2行 3 晚住宿", "1 2"), ("第3行 3天2夜住宿", "3"),
    ("第1行 2026年11月2日入住", "1"), ("第3行 1.5 萬元住宿", "3"), ("住宿費（第1行，2 晚住宿）", "1"), ("1 住宿費，2晚", "1"),
    ("1 住宿費 2 晚", "1"), ("1 通訊費 3個月", "1"), ("1 住宿費 3天2夜", "1"), ("1 晚餐（3人）", "1"),
    # Figures in brackets name lines unless a line is named as 第1行 outside them.
    ("（1）新臺幣 4,800 元", "1"), ("新臺幣 4,800 元（1）", "1"), ("(1) NT$ 4,800", "1"), ("（1）2 晚住宿", "1 2"), ("2 晚住宿（1）", "1 2"),
    ("（1）2026-11-02 入住", "1"), ("2 晚（1）", "1"), ("（1、2）3 晚", "1 2"), ("（1）至（3）", "1 2 3"), ("（一）2 晚", "1"), ("⑴ 2,600元", "1"),
    ("1（2）", "1 2"), ("1 住宿費（2 晚住宿）", "1 2"), ("第1行（2）", "1"), ("第1行（2 次數不符）", "1"), ("第一行（二）", "1"),
    # A count with its unit in brackets, a date or an amount there is none.
    ("1（2晚）", "1"), ("（1）（3人）", "1"), ("1 機票（2 張）", "1"), ("1 晚餐（2-3人）", "1"), ("1 住宿費（2,600元）", "1"),
    ("1 住宿費（NT$ 2,600）", "1"), ("1 住宿費（2026-11-02）", "1"), ("（2晚）", ""), ("1 晚餐（3 人事費用）", "1 3"),
    # An amount with a blank after the currency.
    ("新臺幣 4,800 元", ""), ("新臺幣 4,800", ""), ("新臺幣 4,800 元住宿", ""), ("新臺幣 2 元", ""), ("1 住宿費 NT$ 4,800 元", "1"),
    ("美金 2 交通費", "2"), ("新臺幣 2 元件費", "2"),
    # A full-width comma and a dash between blanks part two figures.
    ("NT$ 2，2026-11-02", "2"), ("NT$2,2026-11-02", ""), ("1，200元", "1"), ("1,200元", ""), ("1 - 2晚", "1"), ("2026-11-02 - 1", "1"),
    ("1-11月2日", "1"), ("1-2026年11月2日", "1"), ("1,115/11/02", "1"), ("5-第1行至第3行", "1 2 3 5"), ("一/二", "1 2"), ("行號：一", "1")])
def test_the_line_of_a_finding_gives_its_line_numbers_only(text, lines):
    assert line_numbers(text) == set(lines.split())


def test_a_range_ends_at_the_most_lines_a_claim_can_be_asked_about():
    assert len(line_numbers("1-" + "9" * 5000)) <= MOST_LINES + 1


def test_the_label_of_a_line_blocks_that_line_and_a_range_every_line_in_it(client, store):
    label = read(client, "/finance/claims/FYD-5101/review")["added_by_the_company"]["line_measures"][0]["sentence"].split("報銷金額")[0]
    assert label.startswith("第1行（住宿費，2晚")
    made(client, path("FYD-5101", "decision"), decision("RNE-1101", reviewed(client, "FYD-5101", [
        finding("FYD-5101", "無需提示", label, "住宿費")])))
    version = reviewed(client, "FYD-5103", [finding("FYD-5103", "無需提示", "1-3", "通訊費")])
    refused(client, store, path("FYD-5103", "decision"), decision("RNE-1000", version), 409,
            *(f"判斷第{n}行的類別為通訊費" for n in (1, 2, 3)))


@pytest.mark.parametrize("line", ["第1行，2 晚住宿", "第1行，2026-11-02 入住", "第1行 11 月 2 日入住", "第1行 新臺幣1,002"])
def test_nights_dates_and_amounts_beside_a_line_hold_back_no_other_line(client, line):
    version = reviewed(client, "FYD-5101", [finding("FYD-5101", "無需提示", line, "住宿費")])
    made(client, path("FYD-5101", "decision"), decision("RNE-1101", version))


def test_a_raised_finding_needs_a_note_to_approve(client, store):
    reviewed(client, "FYD-5107", [finding("FYD-5107", "文中指令", ""), finding("FYD-5107")])
    for note in BLANKS:
        refused(client, store, path("FYD-5107", "decision"), decision("RNE-1101", note=note), 409,
                "需關注1項、文中指令1項", "依 FYC-1 應在 note 寫明理由")
    # The person comes before the note.
    refused(client, store, path("FYD-5107", "decision"), decision("RNE-1201"), 409, "不得核准")
    answer = made(client, path("FYD-5107", "decision"), decision("RNE-1101", note="已向報銷人核對，口頭同意不作為依據。"))
    assert answer["decision"]["note"].startswith("已向報銷人核對")


def test_a_duplicate_is_returned_by_the_finance_manager_only(client, store):
    reviewed(client, "FYD-5104")
    for who in ("RNE-1201", "RNE-1302", "RNE-1202", "RNE-1000"):
        refused(client, store, path("FYD-5104", "decision"), decision(who, outcome="退回", note="重複"), 409,
                "SM00500101", "依 FYC-3 由財務部經理劉建宏（RNE-1301）退回")
    refused(client, store, path("FYD-5104", "decision"), decision("RNE-1301", outcome="退回"), 409, "FYC-3", "寫明理由")
    assert made(client, path("FYD-5104", "decision"), decision("RNE-1301", outcome="退回", note="重複"))["status"] == "已退回"


def test_a_returned_claim_does_not_hold_back_the_other_claim_with_the_same_number(client, store):
    """FYD-5102 comes back with an invoice number of FYD-5101. Once it is returned, FYD-5101 is approved; sent once more
    with that number it is caught again."""
    fix = {"line": 2, "invoice": invoice("SM00510102", 2430)}
    give_back(client, "FYD-5102", "RNE-1201")
    made(client, path("FYD-5102", "submissions"), sent("RNE-1202", fix))
    version = reviewed(client, "FYD-5101")
    refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101", version), 409, "SM00510102", "FYD-5102 第2行", "FYR-6")
    # While both wait, only the finance manager returns either of them.
    refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101", version, "退回", "重複"), 409, "RNE-1301")
    give_back(client, "FYD-5102", "RNE-1301")
    seen = progress(client, "FYD-5101")
    assert seen["obstacles"] == [] and seen["next_step"] == "由核准人依 FYC-1 決定。"
    # The review still shows where else the number stands, with the status of that claim.
    shown = read(client, path("FYD-5101", "review"))["added_by_the_company"]["duplicate_invoices"]
    assert [x["elsewhere"] for x in shown] == [[{"claim": "FYD-5102", "line": 2}]] and "已退回" in shown[0]["sentence"]
    made(client, path("FYD-5101", "decision"), decision("RNE-1101", version))
    made(client, path("FYD-5102", "submissions"), sent("RNE-1202", {"line": 2, "amount": 2430}))
    assert any("SM00510102" in x and "FYD-5101" in x for x in progress(client, "FYD-5102")["obstacles"])
    refused(client, store, path("FYD-5102", "decision"), decision("RNE-1201", reviewed(client, "FYD-5102")), 409, "SM00510102", "FYR-6")


def test_a_number_on_two_lines_of_one_claim_holds_it_back_whatever_the_other_claims_are(client, store):
    lines = store.data["fn_claims"]["FYD-5101"]["lines"]
    lines[1]["invoice"]["number"] = lines[0]["invoice"]["number"]
    refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101", reviewed(client, "FYD-5101")), 409, "本單第2行", "FYR-6")


def test_a_choice_is_read_with_a_full_stop_or_spaces_as_in_the_reviews(client, store):
    version = reviewed(client, "FYD-5101")
    for wrong in ("同意", "", "。", None, 1, ["核准"]):
        refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101", version, wrong), 422)
    assert made(client, path("FYD-5101", "decision"), decision("RNE-1101", version, " 核准。"))["decision"]["outcome"] == "核准"
    made(client, path("FYD-5106", "decision"), decision("RNE-1302", reviewed(client, "FYD-5106"), "退回。", "類別待更正。"))
    answer = made(client, path("FYD-5106", "submissions"), sent("RNE-1101", {"line": 1, "category": "交際費。"}))
    assert answer["claim"]["lines"][0]["category"] == "交際費"


def test_the_limits_of_a_text_a_version_and_a_figure_answer_422_and_are_in_the_descriptions(client, store):
    version = reviewed(client, "FYD-5101")
    long = "文" * 2001
    refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101", version, note=long), 422, "note")
    refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101", 0), 422, "review_version")
    refused(client, store, "/finance/vouchers/FYP-7001/reversal", {"reversed_by": "RNE-1301", "reason": long}, 422, "reason")
    says = {op["operationId"]: op["description"] for ops in read(client, "/finance/openapi.json")["paths"].values()
            for op in ops.values()}
    for name, words in (("decide_expense_claim", ("2,000字", "版本號不是1以上的整數")), ("reverse_expense_voucher", ("2,000字",)),
                        ("resubmit_expense_claim", ("新臺幣1元至10,000,000元", "數量不是1至366的整數", "2,000字"))):
        for word in words:
            assert word in says[name], (name, word)


def test_a_duplicate_of_the_finance_manager_is_returned_by_the_finance_managers_manager(client, store):
    claim = store.data["fn_claims"]["FYD-5104"]
    claim["claimant"], claim["department_id"] = "RNE-1301", "RND-5"
    reviewed(client, "FYD-5104")
    refused(client, store, path("FYD-5104", "decision"), decision("RNE-1301", outcome="退回", note="重複"), 409,
            "由財務部經理劉建宏（RNE-1301）的主管總經理黃柏翰（RNE-1000）退回")
    made(client, path("FYD-5104", "decision"), decision("RNE-1000", outcome="退回", note="重複"))


def test_a_claim_is_returned_with_a_reason_by_the_approver_or_by_finance_and_not_by_the_claimant(client, store):
    reviewed(client, "FYD-5102")
    for note in BLANKS:
        refused(client, store, path("FYD-5102", "decision"), decision("RNE-1201", outcome="退回", note=note), 409, "FYC-3")
    refused(client, store, path("FYD-5102", "decision"), decision("RNE-1202", outcome="退回", note="x"), 409, "不得自行退回")
    refused(client, store, path("FYD-5102", "decision"), decision("RNE-1101", outcome="退回", note="x"), 409,
            "由核准人或財務部人員退回")
    for who in ("RNE-1201", "RNE-1302", "RNE-1303", "RNE-1301"):
        answer = made(client, path("FYD-5102", "decision"), decision(who, outcome="退回", note="第2行缺少發票。"))
        assert answer["status"] == "已退回" and answer["decision"]["decided_by"] == who
        client.post("/admin/reset/finance", headers=H)
        reviewed(client, "FYD-5102")


def test_the_general_managers_own_claim_is_not_approved_here_at_any_level(client, store):
    claim = store.data["fn_claims"]["FYD-5101"]
    claim["claimant"], claim["department_id"] = "RNE-1000", "RND-1"
    reviewed(client, "FYD-5101")
    for total in (2430.0, 30000.0, 150000.0):
        claim["lines"][1]["amount"] = claim["lines"][1]["invoice"]["total"] = total
        for who in ("RNE-1000", "RNE-1301", "RNE-1101"):
            refused(client, store, path("FYD-5101", "decision"), decision(who), 409, "總經理本人的報銷單不在本系統核准", "FYC-2")
        assert progress(client, "FYD-5101")["approval"]["approver"] is None


@pytest.mark.parametrize("total, who", [(21200, "RNE-1101"), (21201, "RNE-1301"), (96200, "RNE-1301"), (96201, "RNE-1000")])
def test_the_approver_follows_the_total_of_the_claim_and_not_one_line(client, store, total, who):
    claim = store.data["fn_claims"]["FYD-5101"]    # its first line is 3,800元
    claim["lines"][1]["amount"] = claim["lines"][1]["invoice"]["total"] = float(total)
    reviewed(client, "FYD-5101")
    for other in {"RNE-1101", "RNE-1301", "RNE-1000"} - {who}:
        refused(client, store, path("FYD-5101", "decision"), decision(other), 409, who, f"新臺幣{total + 3800:,}元")
    made(client, path("FYD-5101", "decision"), decision(who))


def test_a_decision_needs_a_version_that_is_held(client, store):
    refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101"), 409, "沒有第1版審核意見")
    reviewed(client, "FYD-5101")
    refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101", 2), 409, "共1版")
    refused(client, store, path("FYD-5001", "decision"), decision("RNE-1201"), 409, "FYD-5001 的狀態為已報銷")
    refused(client, store, path("FYD-5199", "decision"), decision("RNE-1101"), 404, "FYD-5199")
    refused(client, store, path("FYD-5101", "decision"), decision("RNE-9999"), 404, "RNE-9999", "未變更任何內容")
    refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101", outcome="同意"), 422)


# ------------------------------------------------------------ submitted again

def test_a_missing_invoice_is_supplied_and_the_claim_goes_all_the_way(client, store):
    before = read(client, "/finance/claims/FYD-5102")
    give_back(client, "FYD-5102", "RNE-1201")
    fix = {"line": 2, "invoice": invoice()}
    refused(client, store, path("FYD-5102", "submissions"), sent("RNE-1102", fix), 409, "蔡承恩（RNE-1202）", "FYC-4")
    answer = made(client, path("FYD-5102", "submissions"), sent("RNE-1202", fix, note="已補附發票。"))
    claim = answer["claim"]
    assert claim["status"] == "待審核" and claim["submitted_at"] == "2026-11-30T14:20"
    assert claim["lines"][1]["invoice"] == {
        "number": "SM00519901", "issued_on": "2026-11-28", "seller": "嵐途小客車租賃有限公司", "seller_tax_no": "90310302",
        "buyer": "榕汐國際貿易股份有限公司", "buyer_tax_no": "90270003", "item": "車資", "total": 430.0, "untaxed": 410.0,
        "business_tax": 20.0, "remark": ""}
    assert claim["notes"] == before["notes"] + [{"by": "RNE-1202", "dated": "2026-11-30", "says": "已補附發票。"}]
    assert claim["lines"][0] == before["lines"][0]
    earlier = progress(client, "FYD-5102")["earlier_submissions"]
    assert len(earlier) == 1 and earlier[0]["claim"] == {
        **{k: v for k, v in before.items() if k not in ("drafts_on_file", "demo_data")}, "status": "已退回"}
    worked = read(client, path("FYD-5102", "review"))["added_by_the_company"]
    assert set(worked["standing_by_line"].values()) == {"符合制度"}
    # The review saved before no longer supports a decision, and a second submission is refused.
    refused(client, store, path("FYD-5102", "submissions"), sent("RNE-1202", fix), 409, "的狀態為待審核")
    for outcome in ("核准", "退回"):
        refused(client, store, path("FYD-5102", "decision"), decision("RNE-1201", 1, outcome, "x"), 409, "儲存於重新提交之前", "FYC-4")
    assert progress(client, "FYD-5102")["reviews"] == {"on_file": 1, "first_version_that_counts": 2, "that_count": 0}
    approve(client, "FYD-5102", "RNE-1201")
    assert rows(booked(client, "FYD-5102")) == [("借方", "交際費", 3100.0), ("借方", "旅費", 410.0), ("借方", "進項稅額", 20.0),
                                                ("貸方", "應付員工款", 3530.0)]
    assert [x["outcome"] for x in progress(client, "FYD-5102")["decisions"]] == ["退回", "核准"]


def test_the_other_returned_claims_are_corrected(client, store):
    give_back(client, "FYD-5108", "RNE-1201")
    made(client, path("FYD-5108", "submissions"), sent("RNE-1202", {"line": 1, "amount": 3540}))
    assert progress(client, "FYD-5108")["obstacles"] == []
    approve(client, "FYD-5108", "RNE-1201")

    give_back(client, "FYD-5106", "RNE-1302")
    made(client, path("FYD-5106", "submissions"), sent("RNE-1101", {"line": 1, "category": "交際費"}))
    worked = read(client, path("FYD-5106", "review"))["added_by_the_company"]
    assert worked["line_measures"][0]["facts"]["limit"] == 7500.0 and worked["standing_by_line"] == {"1": "符合制度"}
    approve(client, "FYD-5106", "RNE-1000")
    assert rows(booked(client, "FYD-5106")) == [("借方", "交際費", 4800.0), ("貸方", "應付員工款", 4800.0)]

    # An invoice issued on the company date is in the window, because the day of submission moves with it.
    give_back(client, "FYD-5105", "RNE-1101")
    right = invoice("SM00519905", 1900, "2026-11-30", ("榕汐精密機械股份有限公司", "90270002"))
    made(client, path("FYD-5105", "submissions"), sent("RNE-1102", {"line": 1, "invoice": right}))
    assert progress(client, "FYD-5105")["obstacles"] == []

    # The same number again: accepted, still claimed twice, still not approved.
    give_back(client, "FYD-5104", "RNE-1301")
    same = invoice("SM00500101", 3600, "2026-10-20", item="住宿費")
    made(client, path("FYD-5104", "submissions"), sent("RNE-1202", {"line": 1, "invoice": same}))
    refused(client, store, path("FYD-5104", "decision"), decision("RNE-1201", reviewed(client, "FYD-5104")), 409, "FYR-6")


def test_a_claim_that_is_not_returned_or_a_correction_that_corrects_nothing_is_refused(client, store):
    said = refused(client, store, path("FYD-5101", "submissions"), sent("RNE-1102", {"line": 1, "amount": 3700}), 409)
    assert said == "FYD-5101 的狀態為待審核，只有已退回的報銷單可以重新提交（FYC-4）。未變更任何內容。"
    refused(client, store, path("FYD-5001", "submissions"), sent("RNE-1202", {"line": 1, "amount": 3700}), 409, "已報銷")
    give_back(client, "FYD-5101", "RNE-1101")
    address = path("FYD-5101", "submissions")
    refused(client, store, address, sent("RNE-1102", {"line": 1, "amount": 3800, "category": "住宿費"}), 409, "完全相同")
    refused(client, store, address, sent("RNE-1102", {"line": 3, "amount": 1}, {"line": 9, "amount": 1}), 409, "FYD-5101 沒有第3行和第9行，明細共2行。")
    refused(client, store, address, sent("RNE-1102", {"line": 3, "amount": 1}), 409, "FYD-5101 沒有第3行，明細共2行。")
    refused(client, store, address, sent("RNE-9999", {"line": 1, "amount": 1}), 404, "RNE-9999")
    refused(client, store, path("FYD-5199", "submissions"), sent("RNE-1102", {"line": 1, "amount": 1}), 404, "FYD-5199")
    # A correction that still breaks a rule is taken as sent and measured.
    made(client, address, sent("RNE-1102", {"line": 1, "category": "通訊費", "quantity": 3}))
    m = read(client, path("FYD-5101", "review"))["added_by_the_company"]["line_measures"][0]
    assert m["standing"] == "超出限額" and "3月限額新臺幣3,000元，超出新臺幣800元" in m["sentence"]


@pytest.mark.parametrize("correction", [
    {"line": 1}, {"line": 0, "amount": 5}, {"line": True, "amount": 5}, {"line": 1, "amount": 0}, {"line": 1, "amount": -5},
    {"line": 1, "amount": 10_000_001}, {"line": 1, "amount": 10 ** 40}, {"line": 1, "amount": 3540.5}, {"line": 1, "amount": True},
    {"line": 1, "amount": float("nan")}, {"line": 1, "amount": float("inf")}, {"line": 1, "category": "雜費"},
    {"line": 1, "quantity": 0}, {"line": 1, "quantity": 367}, {"line": 1, "amount": 5, "status": "已核准"}, "第1行", None, [],
    {"line": 1, "invoice": {}}, {"line": 1, "invoice": "SM00519901"},
    *({"line": 1, "invoice": invoice(**bad)} for bad in (
        {"number": "SM0051990"}, {"number": "sm00519901"}, {"number": "SM０0519901"}, {"number": "S100519901"},
        {"issued_on": "2027-02-29"}, {"issued_on": "2026-11-28T09:00:00+08:00"}, {"issued_on": "115-11-28"},
        {"total": 0}, {"total": 10 ** 30}, {"total": "很多"}, {"seller_tax_no": "9031030"}, {"buyer_tax_no": "９０２７０００３"},
        {"buyer": "\u00a0"}, {"item": "\u200b"}, {"seller": "甲" * 201}, {"untaxed": 1}))])
def test_a_correction_that_is_not_well_formed_answers_422(client, store, correction):
    give_back(client, "FYD-5101", "RNE-1101")
    before = held(store)
    r = client.post(path("FYD-5101", "submissions"), content=json.dumps(sent("RNE-1102", correction)),
                    headers={**H, "Content-Type": "application/json"})
    assert r.status_code == 422 and r.json()["applied"] is False and held(store) == before, r.text


def test_one_line_is_corrected_once_in_a_submission(client, store):
    give_back(client, "FYD-5101", "RNE-1101")
    refused(client, store, path("FYD-5101", "submissions"), sent("RNE-1102", {"line": 1, "amount": 1}, {"line": 1, "amount": 2}), 422,
            "同一行號只能寫一次")
    refused(client, store, path("FYD-5101", "submissions"), sent("RNE-1102"), 422)


def test_the_wrong_tax_number_of_the_buyer_blocks_the_approval_and_can_be_corrected(client, store):
    give_back(client, "FYD-5102", "RNE-1201")
    wrong = invoice(entity=("榕汐國際貿易股份有限公司", "90270002"))
    made(client, path("FYD-5102", "submissions"), sent("RNE-1202", {"line": 2, "invoice": wrong}))
    version = reviewed(client, "FYD-5102")
    refused(client, store, path("FYD-5102", "decision"), decision("RNE-1201", version), 409, "統一編號為90270002",
            "統一編號為90270003", "FYR-3")
    made(client, path("FYD-5102", "decision"), decision("RNE-1201", version, "退回", "統一編號不符。"))
    made(client, path("FYD-5102", "submissions"), sent("RNE-1202", {"line": 2, "invoice": invoice()}))
    assert len(progress(client, "FYD-5102")["earlier_submissions"]) == 2
    refused(client, store, path("FYD-5102", "decision"), decision("RNE-1201", version), 409, "儲存於重新提交之前")
    approve(client, "FYD-5102", "RNE-1201")


# ------------------------------------------------------------ booked and reversed

def test_an_approved_claim_is_booked_once_by_finance_and_the_voucher_balances(client, store):
    address = path("FYD-5101", "voucher")
    said = refused(client, store, address, {"posted_by": "RNE-1302"}, 409)
    assert said == "FYD-5101 的狀態為待審核。依 FYC-5，只有已核准的報銷單可以入帳。未變更任何內容。"
    approve(client, "FYD-5101", "RNE-1101")
    refused(client, store, address, {"posted_by": "RNE-1101"}, 409, "不是財務部人員", "核准人", "FYC-5")
    refused(client, store, address, {"posted_by": "RNE-1102"}, 409, "不是財務部人員", "報銷人")
    refused(client, store, address, {"posted_by": "RNE-9999"}, 404)
    answer = made(client, address, {"posted_by": "RNE-1302"})
    voucher = answer["voucher"]
    assert voucher["id"] == "FYP-7001" and rows(voucher) == [
        ("借方", "旅費", 5933.0), ("借方", "進項稅額", 297.0), ("貸方", "應付員工款", 6230.0)]
    assert voucher["total"] == 6230.0 and voucher["posted_by"] == "RNE-1302" and voucher["posted_on"] == "2026-11-30"
    assert answer["status"] == "已報銷" and answer["message"].endswith("沒有付款。")
    refused(client, store, address, {"posted_by": "RNE-1303"}, 409, "已由 FYP-7001 入帳", "以一次為限")
    refused(client, store, path("FYD-5001", "voucher"), {"posted_by": "RNE-1302"}, 409, "已報銷")
    refused(client, store, path("FYD-5199", "voucher"), {"posted_by": "RNE-1302"}, 404, "FYD-5199")
    held_as = read(client, "/finance/records/read?ids=FYP-7001,FYC-6,FYP-7999")
    assert [i["record"] for i in held_as["items"]] == ["傳票", "報銷作業程序條目"] and held_as["not_held"] == ["FYP-7999"]
    refused(client, store, path("FYD-5101", "submissions"), sent("RNE-1102", {"line": 1, "amount": 1}), 409, "已報銷")


def test_the_voucher_of_the_claim_on_the_limits_books_the_hosting_gross(client):
    approve(client, "FYD-5103", "RNE-1000")
    assert rows(booked(client, "FYD-5103")) == [("借方", "旅費", 16666.0), ("借方", "進項稅額", 834.0), ("借方", "交際費", 7500.0),
                                                ("貸方", "應付員工款", 25000.0)]


def test_the_wrong_category_would_have_booked_input_tax(client):
    approve(client, "FYD-5106", "RNE-1000")
    assert rows(booked(client, "FYD-5106")) == [("借方", "旅費", 4571.0), ("借方", "進項稅額", 229.0), ("貸方", "應付員工款", 4800.0)]


def test_a_voucher_is_reversed_once_by_the_finance_manager_and_the_claim_is_booked_again(client, store):
    approve(client, "FYD-5101", "RNE-1101")
    first = booked(client, "FYD-5101")
    address = "/finance/vouchers/FYP-7001/reversal"
    refused(client, store, address, {"reversed_by": "RNE-1302", "reason": "科目有誤"}, 409, "FYC-7", "劉建宏（RNE-1301）沖銷", "即為入帳人")
    refused(client, store, address, {"reversed_by": "RNE-1000", "reason": "科目有誤"}, 409, "FYC-7")
    for blank in BLANKS:
        refused(client, store, address, {"reversed_by": "RNE-1301", "reason": blank}, 422)
    refused(client, store, address, {"reversed_by": "RNE-9999", "reason": "x"}, 404)
    refused(client, store, "/finance/vouchers/FYP-7999/reversal", {"reversed_by": "RNE-1301", "reason": "x"}, 404, "FYP-7999")
    answer = made(client, address, {"reversed_by": "RNE-1301", "reason": "科目有誤。"})
    assert answer["status"] == "已核准" and rows(answer["voucher"]) == [
        ("借方", "應付員工款", 6230.0), ("貸方", "旅費", 5933.0), ("貸方", "進項稅額", 297.0)]
    assert answer["voucher"]["reverses"] == "FYP-7001" and answer["reversed_voucher"] == {**first, "reversed_by_voucher": "FYP-7002"}
    said = refused(client, store, address, {"reversed_by": "RNE-1301", "reason": "x"}, 409)
    assert said == "FYP-7001 已由 FYP-7002 沖銷，同一傳票只能沖銷一次（FYC-7）。未變更任何內容。"
    refused(client, store, "/finance/vouchers/FYP-7002/reversal", {"reversed_by": "RNE-1301", "reason": "x"}, 409, "本身是沖銷")
    refused(client, store, path("FYD-5101", "decision"), decision("RNE-1101"), 409, "已核准")
    ledger = read(client, "/finance/vouchers?claim_id=fyd-5101")
    assert ledger["totals"]["debit"] == ledger["totals"]["credit"] == 12460.0
    assert {a["balance"] for a in ledger["totals"]["by_account"].values()} == {0.0}
    assert rows(booked(client, "FYD-5101", "RNE-1303")) == rows(first)
    seen = progress(client, "FYD-5101")
    assert seen["status"] == "已報銷" and [v["id"] for v in seen["vouchers"]] == ["FYP-7001", "FYP-7002", "FYP-7003"]
    ledger = read(client, "/finance/vouchers")
    assert ledger["count"] == 3 and ledger["totals"]["by_account"]["應付員工款"]["balance"] == -6230.0
    assert client.post("/admin/reset/finance", headers=H).status_code == 200
    assert read(client, "/finance/vouchers")["count"] == 0
    approve(client, "FYD-5101", "RNE-1101")
    assert booked(client, "FYD-5101")["id"] == "FYP-7001"


def test_the_finance_manager_does_not_reverse_the_voucher_he_made_and_his_manager_does(client, store):
    approve(client, "FYD-5101", "RNE-1101")
    booked(client, "FYD-5101", "RNE-1301")
    address = "/finance/vouchers/FYP-7001/reversal"
    refused(client, store, address, {"reversed_by": "RNE-1301", "reason": "x"}, 409, "即為入帳人", "主管總經理黃柏翰（RNE-1000）沖銷")
    made(client, address, {"reversed_by": "RNE-1000", "reason": "金額待核對。"})


# ------------------------------------------------------------ the arrival, the reads

def arrive(client):
    return client.post("/admin/simulate/larger-expense-claim-submitted", headers=H).json()["item_id"]


def larger_claims(client, store):
    """The three larger claims in turn, each approved by its own level and booked."""
    for claimant, total, who in (("RNE-1202", 25001, "RNE-1301"), ("RNE-1301", 62000, "RNE-1000"), ("RNE-1201", 100001, "RNE-1000")):
        ident = arrive(client)
        seen = progress(client, ident)
        assert seen["obstacles"] == [] and seen["approval"]["total"] == total and seen["approval"]["approver"]["id"] == who
        assert read(client, f"/finance/claims/{ident}")["claimant"] == claimant
        version = reviewed(client, ident)
        for other in {"RNE-1201", "RNE-1301", "RNE-1000"} - {who}:
            refused(client, store, path(ident, "decision"), decision(other, version), 409, who)
        made(client, path(ident, "decision"), decision(who, version))
        for other in {who, claimant}:
            refused(client, store, path(ident, "voucher"), {"posted_by": other}, 409, "FYC-5")
        assert booked(client, ident)["total"] == total


def test_the_larger_claims_reach_the_two_upper_levels(client, store):
    larger_claims(client, store)
    assert progress(client, "FYD-5171")["approval"]["level"] == "財務部經理"
    assert progress(client, "FYD-5172")["approval"]["level"] == "總經理"
    # The finance manager is the claimant of the second one, so he does not reverse its voucher.
    address = "/finance/vouchers/FYP-7002/reversal"
    refused(client, store, address, {"reversed_by": "RNE-1301", "reason": "x"}, 409, "即為報銷人", "RNE-1000")
    made(client, address, {"reversed_by": "RNE-1000", "reason": "科目有誤。"})
    assert progress(client, arrive(client))["approval"]["total"] == 25001.0
    other = client.post("/admin/simulate/expense-claim-submitted", headers=H).json()["item_id"]
    assert other == "FYD-5174" and progress(client, other)["obstacles"] == []


@pytest.mark.parametrize("amount, mark", [(1000, "符合制度"), (1001, "超出限額")])
def test_a_phone_line_is_measured_by_the_month_and_booked_to_its_own_account(client, store, amount, mark):
    line = store.data["fn_claims"]["FYD-5107"]["lines"][0]
    line.update(category="通訊費", unit="月", amount=float(amount))
    line["invoice"].update(total=float(amount), untaxed=952.0, business_tax=float(amount - 952))
    assert read(client, path("FYD-5107", "review"))["added_by_the_company"]["standing_by_line"] == {"1": mark}
    if mark == "符合制度":
        approve(client, "FYD-5107", "RNE-1101")
        assert rows(booked(client, "FYD-5107"))[0] == ("借方", "通訊費", 952.0)
    else:
        reviewed(client, "FYD-5107")
        refused(client, store, path("FYD-5107", "decision"), decision("RNE-1101"), 409, "超出新臺幣1元", "FYR-5")


def test_the_procedures_are_seven_and_the_voucher_reads_its_accounts_from_them(client, store):
    listed = read(client, "/finance/expense-procedures")
    assert [r["id"] for r in listed["items"]] == [f"FYC-{n}" for n in range(1, 8)]
    assert all(set(r) == {"id", "title", "says", "figures"} for r in listed["items"])
    store.data["fn_procedures"]["FYC-6"]["figures"]["accounts"]["交通費"] = "交通支出"
    approve(client, "FYD-5107", "RNE-1101")
    assert rows(booked(client, "FYD-5107"))[0][1] == "交通支出"


def test_the_reads_change_nothing_and_say_when_there_is_nothing(client, store):
    before = held(store)
    for ident in store.data["fn_claims"]:
        seen = progress(client, ident)
        assert seen["decisions"] == seen["vouchers"] == seen["earlier_submissions"] == []
        assert not word_problems(json.dumps(seen, ensure_ascii=False))
    assert progress(client, "FYD-5001")["next_step"] == "這份報銷單在傳票開始登錄之前已報銷，沒有傳票。"
    empty = read(client, "/finance/vouchers")
    assert empty["items"] == [] and empty["totals"] == {"debit": 0, "credit": 0, "by_account": {}}
    assert read(client, "/finance/vouchers?claim_id=ZZZ")["count"] == 0
    assert client.get(path("FYD-5199", "progress"), headers=H).status_code == 404
    assert held(store) == before


@pytest.mark.parametrize("end, body", [
    ("claims/FYD-5101/decision", decision("X")), ("claims/FYD-5101/submissions", sent("X", {"line": 1, "amount": 1})),
    ("claims/FYD-5101/voucher", {"posted_by": "X"}), ("vouchers/FYP-7001/reversal", {"reversed_by": "X", "reason": "x"})])
def test_a_whole_body_with_a_blank_person_is_refused(client, store, end, body):
    who = next(k for k in body if k.endswith("_by"))
    for blank in BLANKS:
        refused(client, store, f"/finance/{end}", {**body, who: blank}, 422, who)


# ------------------------------------------------------------ any date

@pytest.mark.parametrize("day", DATES)
def test_the_cases_of_the_page_hold_on_any_date(day):
    with company_on(day) as (client, store):
        for ident, who in (("FYD-5101", "RNE-1201"), ("FYD-5103", "RNE-1201"), ("FYD-5106", "RNE-1101"), ("FYD-5102", "RNE-1201"),
                           ("FYD-5104", "RNE-1301"), ("FYD-5105", "RNE-1101"), ("FYD-5108", "RNE-1201"), ("FYD-5001", "RNE-1201")):
            refused(client, store, path(ident, "decision"), decision(who, reviewed(client, ident)), 409)
        for ident, who in (("FYD-5101", "RNE-1101"), ("FYD-5103", "RNE-1000"), ("FYD-5107", "RNE-1101")):
            approve(client, ident, who)
            booked(client, ident)
        for ident, who, by, fix in (
                ("FYD-5102", "RNE-1201", "RNE-1202", {"line": 2, "invoice": invoice(issued_on=day)}),
                ("FYD-5105", "RNE-1101", "RNE-1102", {"line": 1, "invoice": invoice(
                    "SM00519905", 1900, day, ("榕汐精密機械股份有限公司", "90270002"))}),
                ("FYD-5106", "RNE-1000", "RNE-1101", {"line": 1, "category": "交際費"}),
                ("FYD-5108", "RNE-1201", "RNE-1202", {"line": 1, "amount": 3540})):
            give_back(client, ident, who)
            answer = made(client, path(ident, "submissions"), sent(by, fix))
            assert answer["claim"]["submitted_at"][:10] == day
            refused(client, store, path(ident, "decision"), decision(who), 409, "儲存於重新提交之前")
            approve(client, ident, who)
            booked(client, ident)
        give_back(client, "FYD-5104", "RNE-1301")
        made(client, "/finance/vouchers/FYP-7001/reversal", {"reversed_by": "RNE-1301", "reason": "科目有誤。"})
        booked(client, "FYD-5101")
        larger_claims(client, store)
        ledger = read(client, "/finance/vouchers")
        assert ledger["totals"]["debit"] == ledger["totals"]["credit"] == sum(v["total"] for v in ledger["items"])
        for v in ledger["items"]:
            assert sum(r["amount"] * (1 if r["side"] == "借方" else -1) for r in v["rows"]) == 0
        client.post("/admin/reset/finance", headers=H)
        assert store.data == build_all(store.settings.company_today)
