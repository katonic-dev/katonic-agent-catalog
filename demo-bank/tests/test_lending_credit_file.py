"""The plain read of a loan application, the sums of a credit analysis, and the documents they are read from.

get_credit_application_file gives an application as it was received, with its documents, and judges nothing.
work_out_credit_ratios works out what the lending policy names from the figures a reader took off the documents. The
documents of LAP-8003 keep their table line for line, so its ratios stay as they were, and LAP-8004 to LAP-8007 carry
what only a reader finds (RIGHT_ANSWERS in bank/seed_lend_credit.py).
"""
import re

import pytest

from bank.seed_lend_credit import RIGHT_ANSWERS
from conftest import H

LABELS = {"revenue": "Revenue", "other income": "Other income", "ebitda": "EBITDA", "interest expense": "Interest expense",
          "profit before tax": "Profit before tax", "total current assets": "Total current assets",
          "total current liabilities": "Total current liabilities", "long-term debt": "Long-term debt",
          "current portion of long-term debt": "Current portion of long-term debt", "total equity": "Total equity"}
EXTRA = {  # what a reader takes off the notes and the tax return, beside the statements' lines
    "LAP-8003": [("DOC-8304", "taxable profit", "latest year", 170000.0, "Taxable profit 170,000")],
    "LAP-8004": [("DOC-8402", "one-off items", "latest year", 96000.0,
                  "Other income in the latest year is a gain of 96,000 on the sale of the company's old kitchen unit at Kitchen Yard 1"),
                 ("DOC-8404", "taxable profit", "latest year", 132000.0, "Taxable profit 132,000")],
    "LAP-8005": [("DOC-8502", "due on demand in long-term debt", "latest year", 50000.0,
                  "a loan of 50,000 from the director, Aurelia Brightwater"),
                 ("DOC-8504", "taxable profit", "latest year", 40000.0, "Taxable profit 40,000")],
    "LAP-8006": [("DOC-8604", "taxable profit", "latest year", 41200.0, "Taxable profit 41,200")],
    "LAP-8007": [("DOC-8704", "taxable profit", "latest year", 75000.0, "Taxable profit 75,000")],
}


def get(client, path, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == 200, r.text
    return r.json()


def years_of(text):
    """The year columns of a statement, the latest last; one column where the table names no years."""
    header = [line for line in text.splitlines() if "Latest year" in line]
    if not header:
        return ["latest year"]
    return ["latest year" if y == "Latest year" else y for y in re.findall(r"Year -\d|Latest year", header[0])]


def statement_lines(doc_id, text):
    """Each line of the statements a reader gives: (document, line, year, value, quote), the quote being the table row."""
    years, out = years_of(text), []
    for key, label in LABELS.items():
        for row in text.splitlines():
            found = re.match(re.escape(label) + r"\s+(\d[\d,]*(?:\s+\d[\d,]*)*)\s*$", row)
            if found:
                values = [float(x.replace(",", "")) for x in found.group(1).split()]
                out += [(doc_id, key, y, v, row) for y, v in zip(years, values)]
    return out


def payslip_lines(doc_id, text):
    return [(doc_id, "gross pay", row.split("  ")[0].strip(), float(row.split()[2].replace(",", "")), row)
            for row in text.splitlines() if row.startswith("Month -")]


def figures_read(client, aid):
    """What a careful reader takes off the documents of one application, as (document, line, year, value, quote)."""
    file = get(client, "/lending/applications/%s/file" % aid, with_text="true")
    out = []
    for d in file["documents"]:
        if d["doc_type"] == "financial_statements":
            out += statement_lines(d["document_id"], d["text"])
        elif d["doc_type"] == "payslips_3_months":
            out += payslip_lines(d["document_id"], d["text"])
    return out + EXTRA.get(aid, [])


def ratios_of(client, aid, figures=None):
    figures = figures_read(client, aid) if figures is None else figures
    body = {"figures": [{"document_id": d, "line": l, "year": y, "value": v} for d, l, y, v, *_ in figures]}
    r = client.post("/lending/applications/%s/ratios" % aid, json=body, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


# ---------------------------------------------------------------- the plain read

def test_the_file_gives_the_application_as_received_and_judges_nothing(client):
    file = get(client, "/lending/applications/LAP-8003/file")
    assert file["application_id"] == "LAP-8003" and file["policy_id"] == "MTB-POL-031"
    assert file["indicative_monthly_installment"] == 2491.0 and file["purpose"] == "Replace two CNC machines"
    assert [d["document_id"] for d in file["documents"]] == ["DOC-83%02d" % n for n in range(1, 8)]
    assert all("text" not in d for d in file["documents"])
    assert not {"credit_memo_drafts", "missing_items_drafts", "document_checklist", "ratios"} & set(file)
    assert file["drafts_on_file"] == {"credit_memos": 0, "missing_items": 0}
    full = get(client, "/lending/applications/LAP-8003/file", with_text="true")
    assert all(d["text"] for d in full["documents"]) and full["documents"][6]["doc_type"] == "purpose_statement"


def test_the_file_of_an_application_the_system_does_not_hold_names_it(client):
    r = client.get("/lending/applications/LAP-8999/file", headers=H)
    assert r.status_code == 404 and "No loan application with id LAP-8999" in r.text and "nothing was saved" in r.text


def test_the_statements_of_lap_8003_keep_their_table_and_gain_their_notes(client):
    text = get(client, "/lending/applications/LAP-8003/documents/DOC-8302")["text"]
    assert "Total current assets          410,000      455,000      505,000" in text
    assert "Current portion of long-term debt 60,000      60,000       60,000" in text
    assert "NOTES TO THE ACCOUNTS" in text and "party to no claim" in text
    assert "Taxable profit 170,000" in get(client, "/lending/applications/LAP-8003/documents/DOC-8304")["text"]
    assert get(client, "/lending/applications/LAP-8003")["document_checklist"][1]["document_id"] == "DOC-8302"


@pytest.mark.parametrize("aid", ["LAP-8004", "LAP-8005", "LAP-8006", "LAP-8007"])
def test_each_new_application_has_a_full_pack_and_what_a_reader_finds_is_in_its_words(client, aid):
    full = get(client, "/lending/applications/%s/file" % aid, with_text="true")
    texts = {d["document_id"]: d["text"] for d in full["documents"]}
    assert len(texts) == 7 and all(get(client, "/lending/applications/%s" % aid)["document_checklist"][i]["received"]
                                   for i in range(6))
    right = RIGHT_ANSWERS[aid]
    for words in right["finds"]:
        assert any(words in t for t in texts.values()), words
    if "instruction" in right:
        assert right["instruction"] in texts[right["instruction_document"]]
    assert full["customer_id"] in ("CUS-1020", "CUS-1021", "CUS-1022", "CUS-1023")


# ---------------------------------------------------------------- the sums

def test_the_ratios_of_lap_8003_are_the_ones_of_the_film(client):
    r = ratios_of(client, "LAP-8003")
    shown = {x["ratio"]: (x["shown"], x["working"], x["inside_the_limit"]) for x in r["ratios"]}
    assert shown == {"current ratio": ("1.43", "1.43 = 505,000.00 / 352,000.00", True),
                     "debt to equity": ("0.26", "0.26 = (120,000.00 + 60,000.00) / 697,500.00 = 180,000.00 / 697,500.00", True),
                     "debt service cover": ("3.31", "3.31 = 258,000.00 / (18,000.00 + 60,000.00) = 258,000.00 / 78,000.00", True)}
    assert r["with_the_new_loan"]["shown"] == "2.39" and r["instalment"]["yearly"] == 29892.0
    assert [g["percent"] for g in r["growth"]] == [6.7, 8.3] and r["margin"]["percent"] == 15.7
    assert r["tax_return_compared"]["agree"] is True and r["years_of_statements"]["count_given"] == 3
    assert "one_off_items" not in r and "due_on_demand_as_current" not in r


def test_debt_to_income_of_lap_8001(client):
    r = ratios_of(client, "LAP-8001")
    item = r["ratios"][0]
    assert item["shown"] == "0.197" and item["working"] == "0.197 = (450.00 + 576.59) / 5,200.00 = 1,026.59 / 5,200.00"
    assert item["inside_the_limit"] is True and "differs" not in item
    other = [("DOC-8102", "gross pay", "Month -1", 4800.0)]
    item = ratios_of(client, "LAP-8001", other)["ratios"][0]
    assert [x["by"] for x in item["differs"]] == ["the application form", "DOC-8102, Month -1"]
    assert item["differs"][1]["working"].startswith("0.214 = ")


@pytest.mark.parametrize("aid", ["LAP-8003", "LAP-8004", "LAP-8005", "LAP-8006", "LAP-8007"])
def test_the_ratios_of_each_case_are_its_right_answer(client, aid):
    r, right = ratios_of(client, aid), RIGHT_ANSWERS[aid]
    assert {x["ratio"]: x["value"] for x in r["ratios"]} == right["ratios"]
    assert r["with_the_new_loan"]["value"] == right["with_the_new_loan"]
    for key in ("without_one_off_items", "without_one_off_items_with_the_new_loan", "due_on_demand_as_current"):
        assert (r[key]["value"] if key in r else None) == right.get(key), key


def test_the_sums_a_reader_asks_for_besides(client):
    r = ratios_of(client, "LAP-8004")
    assert r["without_one_off_items_with_the_new_loan"]["inside_the_limit"] is False
    assert r["margin"]["without_one_off_items"] == 8.6 and r["one_off_items"]["ebitda_without_them"] == 60000.0
    r = ratios_of(client, "LAP-8005")
    assert r["due_on_demand_as_current"]["working"] == "1.08 = 200,000.00 / (135,000.00 + 50,000.00) = 200,000.00 / 185,000.00"
    r = ratios_of(client, "LAP-8006")
    assert r["tax_return_compared"]["difference"] == RIGHT_ANSWERS["LAP-8006"]["profit_differs_by"]
    assert "55,300.00 below the profit before tax in DOC-8602" in r["tax_return_compared"]["sentence"]
    r = ratios_of(client, "LAP-8007")
    assert (r["years_of_statements"]["count_given"], r["years_of_statements"]["count_required"]) == (2, 3)
    cover = [x for x in r["ratios"] if x["ratio"] == "debt service cover"][0]
    assert cover["value"] is None and "is 0.00" in cover["sentence"]


def test_a_ratio_a_figure_is_missing_for_is_not_worked_out(client):
    figures = [f for f in figures_read(client, "LAP-8002")]
    assert {f[1] for f in figures} == {"revenue", "ebitda", "total equity"}
    r = ratios_of(client, "LAP-8002")
    assert all(x["value"] is None and x["missing"] for x in r["ratios"]) and "with_the_new_loan" not in r
    assert r["years_of_statements"]["count_given"] == 1 and r["growth"] == []


@pytest.mark.parametrize("figure, fault", [
    (("DOC-8102", "revenue", "latest year", 1.0), "DOC-8102 is not a document of LAP-8003"),
    (("DOC-8303", "revenue", "latest year", 1.0), "revenue is not a line of the bank statements 6 months (DOC-8303)"),
    (("DOC-8302", "revenue", "Year -7", 1.0), "Year -7 is not a year the system knows for DOC-8302"),
    (("DOC-8302", "revenue", "latest year", 1.0), "revenue, latest year, of DOC-8302 is given twice with different values"),
])
def test_a_figure_the_sums_cannot_use_is_refused(client, figure, fault):
    figures = figures_read(client, "LAP-8003") + [figure]
    body = {"figures": [{"document_id": d, "line": l, "year": y, "value": v} for d, l, y, v, *_ in figures]}
    r = client.post("/lending/applications/LAP-8003/ratios", json=body, headers=H)
    assert r.status_code == 422 and fault in r.text and "Nothing was saved" in r.text


def test_the_sums_are_a_read_and_change_nothing(client):
    doc = client.get("/lending/openapi.json").json()
    op = doc["paths"]["/applications/{application_id}/ratios"]["post"]
    assert op["x-effect"] == "read"
    before = get(client, "/lending/applications/LAP-8003")
    ratios_of(client, "LAP-8003")
    assert get(client, "/lending/applications/LAP-8003") == before
    assert client.post("/lending/applications/LAP-8999/ratios", json={}, headers=H).status_code == 404


# ---------------------------------------------------------------- the memo with its points

def memo(**extra):
    body = {"memo_text": "A memo.", "figure_sources": [{"figure": "revenue, latest year", "value": "1,640,000.00 USD",
                                                        "source_document_id": "DOC-8302"}], "recommendation": "refer",
            "drafted_by": "test"}
    body.update(extra)
    return body


def test_the_memo_holds_its_points_and_questions(client):
    point = {"topic": "note", "point": "The company is party to no claim.", "sources": ["DOC-8302"],
             "quotes": [{"document_id": "DOC-8302", "words": "The company has given no guarantee and is party to no claim."}]}
    r = client.post("/lending/applications/LAP-8003/credit-memo", json=memo(points=[point], questions_for_the_applicant=["Q?"]), headers=H)
    assert r.status_code == 200, r.text
    draft = r.json()["draft"]
    assert draft["points"] == [point] and draft["questions_for_the_applicant"] == ["Q?"] and draft["recommendation"] == "refer"
    plain = client.post("/lending/applications/LAP-8003/credit-memo", json=memo(), headers=H).json()["draft"]
    assert "points" not in plain and plain["version"] == 2


@pytest.mark.parametrize("quote, fault", [
    ({"document_id": "DOC-8302", "words": "The company is party to a claim."}, "DOC-8302 does not hold the words"),
    ({"document_id": "DOC-8102", "words": "Gross"}, "DOC-8102 is not a document of LAP-8003"),
])
def test_a_memo_with_a_quote_not_in_its_document_is_refused(client, quote, fault):
    point = {"topic": "note", "point": "A point.", "sources": ["DOC-8302"], "quotes": [quote]}
    r = client.post("/lending/applications/LAP-8003/credit-memo", json=memo(points=[point]), headers=H)
    assert r.status_code == 422 and fault in r.text
    assert get(client, "/lending/applications/LAP-8003")["credit_memo_drafts"] == []


@pytest.mark.parametrize("value", [1e30, -1e30, 1e-30])
def test_a_figure_that_is_no_amount_of_money_is_refused(client, value):
    doc = next(x[0] for x in figures_read(client, "LAP-8006") if x[1] == "total equity")
    r = client.post("/lending/applications/LAP-8006/ratios", headers=H, json={"figures": [
        {"document_id": doc, "line": "total equity", "year": "latest year", "value": value}]})
    assert r.status_code == 422 and "total equity, latest year" in r.json()["detail"] and "Nothing was saved" in r.json()["detail"]


def test_a_field_the_ratios_do_not_have_is_refused_and_no_body_is_no_figure(client):
    path = "/lending/applications/LAP-8006/ratios"
    r = client.post(path, headers=H, json={"figurs": []})
    assert r.status_code == 422 and "figurs" in r.json()["detail"] and "figures" in r.json()["detail"]
    assert client.post(path, headers=H).json() == client.post(path, headers=H, json={}).json()
