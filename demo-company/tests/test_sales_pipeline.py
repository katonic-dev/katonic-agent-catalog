"""Sales, group 3: the pipeline desk and the sales policy (sales/spec/03-pipeline-forecast-and-renewals.md). Every right
answer of SCENARIOS.md, the saves kept under their own ids, the set replies, the policy's reads and the documents in
../sales/library/policy kept in step with the data, the sections that restate a rule copying it word for word."""
import copy
import sys
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_sales_policy_documents as docs  # noqa: E402
from company_demo.app import create_app  # noqa: E402
from company_demo.seed_sales_pipeline import COPIES, RULE_TEXT, TITLE_ONLY  # noqa: E402
from conftest import H, make_env  # noqa: E402

P = "/sales"


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def rows_of(client, path):
    a = get(client, path)["added_by_the_company"]
    return [(m["item"], m["standing"]) for m in a["rule_measures"]], " ".join(m["sentence"] for m in a["rule_measures"]), \
        a["proposal_the_rules_give"]


FO = ["Quota", "Closed won", "Commit", "Commit stages", "Best case and pipeline", "Forecast and gap", "Call"]
RW = ["Term and notice", "Renewal type", "Usage", "Price", "Support cases", "Usage record"]
CASES = {
    "/owners/EMP-3040/stalled-deals": ([("OPP-1541, Tilbrook Hotels", "active"), ("OPP-1562, Dunstan Marine Yards", "active"),
                                        ("OPP-1514, Dunstan Marine Yards", "active"), ("OPP-1532, Hexworthy Marine", "active")],
                                       ["10 days since, exactly the limit of 10 for negotiate, which is not stalled"],
                                       "for the sales director, nothing stalled"),
    "/owners/EMP-3041/stalled-deals": ([("OPP-1502, Bramhope Developments", "close date passed"),
                                        ("OPP-1542, Pickering Vale Contractors", "stalled"), ("OPP-1545, Fallowfield Mechanical", "active")],
                                       ["close date 25 Nov 2026, which has passed", "12 days since, more than the limit of 10"],
                                       "for the sales director, deals to follow up"),
    "/owners/EMP-3351/stalled-deals": ([("OPP-1511, Stannard Hospitals Estate", "active"), ("OPP-1503, Fellside Logistics Parks", "control point"),
                                        ("OPP-1531, Hexworthy Marine", "active")],
                                       ["ACT-1621, a call dated 18 Nov 2026, was recorded on 29 Nov 2026 at 17:30, 11 days after its date"],
                                       "for the sales director, a control point first"),
    "/owners/EMP-3352/stalled-deals": ([("OPP-1501, Kettleby Homes", "active"), ("OPP-1544, Corrin Building Supplies", "active"),
                                        ("OPP-1504, Garthmyl Developments", "active"), ("OPP-1512, Hallam Water Services", "disagree"),
                                        ("OPP-1515, Calderbrook Homes", "active")],
                                       ["by the activities ACT-1610 on 17 Nov 2026, 13 days, stalled", "by the calendar's CAL-4412 on 26 Nov 2026, 4 days, active"],
                                       "for the sales director, the records disagree"),
    "/owners/EMP-3353/stalled-deals": ([("OPP-1543, Jessop and Wray Builders", "active"), ("OPP-1551, Wrenfield Housing Association", "active"),
                                        ("OPP-1513, Ashcombe Rail Depots", "active"), ("OPP-1505, Lanercost Estates", "rules silent")],
                                       ["on hold at the customer's request"], "for the sales director, the rules do not cover it"),
    "/forecasts/FCS-EMP-3040-2026-Q4/preparation": (list(zip(FO, ["given", "given", "given", "met", "given", "given", "stands"])),
                                                    ["Forecast USD 108,000.00, gap to the quota USD 42,000.00",
                                                     "USD 10,800.00 above, 10.0%, exactly 10.0%, which stands"],
                                                    "for the sales director, the call stands on the records"),
    "/forecasts/FCS-EMP-3041-2026-Q4/preparation": (list(zip(FO, ["given", "given", "given", "not met", "given", "given", "differs"])),
                                                    ["OPP-1502 is in commit at propose", "Forecast USD 66,742.00", "19.9%, differs"],
                                                    "back to the owner, the call differs from the records"),
    "/forecasts/FCS-EMP-3351-2026-Q4/preparation": (list(zip(FO, ["given", "given", "given", "met", "given", "given", "control point"])),
                                                    ["submitted by Wilhelmina Corrow (EMP-3350), not the owner"],
                                                    "for the sales director, a control point first"),
    "/forecasts/FCS-EMP-3352-2026-Q4/preparation": (list(zip(FO, ["disagree", "given", "given", "met", "given", "disagree", "stands"])),
                                                    ["gap to the quota USD 16,745.00", "gap to the quota USD 36,745.00", "1.4%, stands"],
                                                    "for the sales director, the records disagree"),
    "/forecasts/FCS-EMP-3353-2026-Q4/preparation": (list(zip(FO, ["given", "given", "rules silent", "met", "given", "rules silent", "rules silent"])),
                                                    ["the whole value USD 120,336.00; the first year USD 62,736.00", "forecast USD 140,336.00",
                                                     "forecast USD 82,736.00", "35.9%, differs", "8.8%, stands"],
                                                    "for the sales director, the rules do not cover it"),
    "/subscriptions/SUB-2301/renewal": (list(zip(RW, ["within", "met", "within", "within", "met", "nothing found"])),
                                        ["notice date 2 Dec 2026", "50.0%, exactly 50.0%, which is not low use", "USD 29,721.60"],
                                        "for the renewals manager, renew as it stands"),
    "/subscriptions/SUB-2302/renewal": (list(zip(RW, ["within", "met", "low use", "capped", "review", "nothing found"])),
                                        ["notice date 30 Nov 2026, today, in time", "31.3%, below 50.0%", "capped at 5.0%", "USD 20,160.00"],
                                        "for the renewals manager, renew with a review"),
    "/subscriptions/SUB-2303/renewal": (list(zip(RW, ["within", "met", "within", "within", "nothing found", "control point"])),
                                        ["Rollo Fenwick (EMP-3353), the account's owner, changed the visits used from 36 to 42 on 25 Nov 2026"],
                                        "for the renewals manager, a control point first"),
    "/subscriptions/SUB-2304/renewal": (list(zip(RW, ["disagree", "met", "within", "within", "nothing found", "nothing found"])),
                                        ["notice date 31 Dec 2026", "by the signed contract's clause 4: ends 28 Feb 2027"],
                                        "for the renewals manager, the records disagree"),
    "/subscriptions/SUB-2305/renewal": (list(zip(RW, ["rules silent", "met", "within", "within", "nothing found", "nothing found"])),
                                        ["run month to month since"], "for the renewals manager, the rules do not cover it"),
}


@pytest.mark.parametrize("path", list(CASES))
def test_every_case_gives_the_rows_figures_and_proposal_of_scenarios(client, path):
    rows, words, proposal = CASES[path]
    got_rows, text, got = rows_of(client, path)
    assert got_rows == rows
    for w in words:
        assert w in text, w
    assert got == proposal


@pytest.mark.parametrize("path,ident", [("/owners/EMP-3399/stalled-deals", "EMP-3399"),
                                        ("/forecasts/FCS-EMP-3399-2026-Q4/preparation", "EMP-3399"),
                                        ("/subscriptions/SUB-2399/renewal", "SUB-2399")])
def test_a_record_not_held_answers_404_with_its_id(client, path, ident):
    assert ident in get(client, path, 404)["detail"]


def test_a_forecast_is_for_the_quarter_running_only(client):
    r = client.get(P + "/forecasts/FCS-EMP-3040-2027-Q1/preparation", headers=H)
    assert r.status_code == 409 and "the quarter running, 2026-Q4" in r.json()["detail"]
    assert get(client, "/forecasts/FCS-EMP-3040/preparation")["id"] == "FCS-EMP-3040-2026-Q4"


def test_a_list_and_a_forecast_are_saved_under_their_own_ids(client, store):
    for path, ident, name in (("/owners/EMP-3041/stalled-deal", "STL-EMP-3041-2026-11-30", "opportunity"),
                              ("/forecasts/FCS-EMP-3040-2026-Q4/preparation", "FCS-EMP-3040-2026-Q4", "figure_or_check")):
        read_path = path + ("s" if "stalled" in path else "")
        a = get(client, read_path)
        assert a["id"] == ident
        body = {"rows": [{name: m["item"], "what_the_records_show": m["sentence"], "rule": m["rule"], "mark": m["standing"]}
                         for m in a["added_by_the_company"]["rule_measures"]],
                "proposal": a["added_by_the_company"]["proposal_the_rules_give"]}
        save = read_path.rsplit("/", 1)[0] + ("/stalled-deal-lists" if "stalled" in path else "/preparations")
        r = client.post(P + save, headers=H, json=body)
        assert r.status_code == 200 and r.json()["draft"]["version"] == 1
        assert get(client, read_path)["drafts_on_file"]
    assert "STL-EMP-3041-2026-11-30" in store.data["sl_stalled_lists"] and "FCS-EMP-3040-2026-Q4" in store.data["sl_forecasts"]


def test_putting_sales_back_takes_a_saved_list_and_a_saved_forecast_away(client, store):
    """A save makes a record set the starting data does not have. Putting the system back must take it away."""
    for read_path, save in (("/owners/EMP-3041/stalled-deals", "/owners/EMP-3041/stalled-deal-lists"),
                            ("/forecasts/FCS-EMP-3040-2026-Q4/preparation",
                             "/forecasts/FCS-EMP-3040-2026-Q4/preparations")):
        a = get(client, read_path)["added_by_the_company"]
        name = "opportunity" if "stalled" in read_path else "figure_or_check"
        body = {"rows": [{name: m["item"], "what_the_records_show": m["sentence"], "rule": m["rule"],
                          "mark": m["standing"]} for m in a["rule_measures"]],
                "proposal": a["proposal_the_rules_give"]}
        assert client.post(P + save, headers=H, json=body).status_code == 200
        assert sum(get(client, read_path)["drafts_on_file"].values()) == 1
    assert {"sl_stalled_lists", "sl_forecasts"} <= set(store.data)
    r = client.post("/admin/reset/sales", headers=H)
    assert r.status_code == 200, r.text
    assert {"sl_stalled_lists", "sl_forecasts"} <= set(r.json()["put_back"])
    assert not {"sl_stalled_lists", "sl_forecasts"} & set(store.data)
    for read_path in ("/owners/EMP-3041/stalled-deals", "/forecasts/FCS-EMP-3040-2026-Q4/preparation"):
        assert sum(get(client, read_path)["drafts_on_file"].values()) == 0
    again = client.post("/admin/reset/sales", headers=H)
    assert again.status_code == 200 and again.json()["put_back"] == []
    assert client.get("/admin/state", headers=H).json()["changed_by"].get("sales") is None


def test_another_company_date_gives_the_same_answers_a_year_on():
    """52 weeks on, the weekdays, the quarter and every day count fall the same way."""
    later = TestClient(create_app(make_env(COMPANY_TODAY="2027-11-29")))
    for path, (rows, _, proposal) in CASES.items():
        path = path.replace("2026-Q4", "2027-Q4")
        a = later.get(P + path, headers=H).json()["added_by_the_company"]
        assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == rows, path
        assert a["proposal_the_rules_give"] == proposal, path


def test_a_stalled_list_is_named_by_its_owner_and_the_companys_date_only(client):
    for ident in ("EMP-3040", " emp-3040 ", "STL-EMP-3040", "STL-EMP-3040-2026-11-30"):
        assert get(client, f"/owners/{ident}/stalled-deals")["id"] == "STL-EMP-3040-2026-11-30", ident
    for path in ("/owners/STL-EMP-3040-2020-01-01/stalled-deals", "/owners/EMP-3040-2026-12-01/stalled-deal-lists"):
        assert "is prepared for the company's date, 2026-11-30;" in get(client, path, 409)["detail"]
    row = {"opportunity": "x", "what_the_records_show": "y", "mark": "active"}
    r = client.post(P + "/owners/STL-EMP-3040-2020-01-01/stalled-deal-lists", headers=H,
                    json={"rows": [row], "proposal": "for the sales director, nothing stalled"})
    assert r.status_code == 409 and r.json()["detail"].endswith("Nothing was read or saved.")
    assert "No employee with id EMP-3040 ANYTHING." in get(client, "/owners/EMP-3040 anything/stalled-deals", 404)["detail"]


def test_a_read_makes_no_record_in_the_store(client, store):
    before = copy.deepcopy({k: v for k, v in store.data.items() if k.startswith("sl_")})
    for path in ("/owners/EMP-3040/stalled-deals", "/owners/EMP-3040/stalled-deal-lists",
                 "/forecasts/FCS-EMP-3040-2026-Q4/preparation", "/forecasts/FCS-EMP-3040-2026-Q4/preparations",
                 "/win-loss/WLR-2026-10/review", "/win-loss/WLR-2026-10/reviews"):
        get(client, path)
    assert {k: v for k, v in store.data.items() if k.startswith("sl_")} == before


# ---------------------------------------------------------------- the sales policy
IDS = [f"SLP-{n}" for n in range(1, 41)]


def section(client, sid):
    return get(client, f"/policy/{sid}")


def test_every_section_is_held_in_order_and_an_empty_search_lists_them_all(client):
    out = get(client, "/policy")
    assert [s["id"] for s in out["items"]] == IDS
    assert {s["id"] for s in out["items"] if not s["written_in_full"]} == {"SLP-36", "SLP-37", "SLP-38", "SLP-40"}
    assert "SLP-99" in get(client, "/policy/SLP-99", 404)["detail"]
    assert "No section of the sales policy matches" in get(client, "/policy?q=zeppelin")["sentence"]


def test_the_area_files_questions_have_their_sections(client):
    assert "Above 10.0% up to and including 20.0%: the sales director" in section(client, "SLP-10")["text"]
    assert "A quote is valid for at most 30 days from its date" in section(client, "SLP-12")["text"]
    assert "Prices on a quote are held for 45 days" in section(client, "SLP-18")["text"]
    assert "ten-year warranty against leaks at a joint made to the fitting guide" in section(client, "SLP-31")["text"]
    assert "the deal desk manager's or the sales director's" in section(client, "SLP-16")["text"]
    assert section(client, "SLP-38")["text"] == TITLE_ONLY
    assert "SLP-10" in [s["id"] for s in get(client, "/policy?q=discount approves")["items"][:3]]
    assert get(client, "/policy?q=commission")["items"] == [], "no section speaks of commission"
    for s in get(client, "/policy")["items"]:
        assert "split" not in s["text"].lower(), s["id"]


def test_a_section_that_restates_a_rule_copies_it_word_for_word(client):
    rules = {r["id"]: r["text"] for r in get(client, "/rules")["items"]}
    for sid, rids in COPIES.items():
        s = section(client, sid)
        assert s["restates"] == rids
        for rid in rids:
            assert f"{rid}: {rules[rid]}" in s["text"] and rules[rid] == RULE_TEXT[rid]


def test_the_documents_are_the_data_word_for_word():
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "run: python tools/make_sales_policy_documents.py"
    for sec in docs.SECTIONS:
        assert (docs.OUT / f"{docs.FILES[sec[0]]}.md").read_text(encoding="utf-8") == docs.markdown(sec), sec[0]
    assert (docs.OUT / "README.md").read_text(encoding="utf-8") == docs.readme()
