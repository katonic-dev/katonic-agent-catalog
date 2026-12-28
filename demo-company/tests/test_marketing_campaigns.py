"""Marketing, part 4: the campaigns, their figures, the deals the records link to them, the totals and the summary drafts.
Every right answer of SCENARIOS.md: each planted campaign with its figures and cautions, the totals and the refusals."""
from datetime import date, timedelta

import pytest

from company_demo.seed_marketing_campaigns import campaigns
from company_demo.seed_marketing_content import months_ended
from conftest import H

P = "/marketing"


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def save(client, campaign, text, status=200, **extra):
    r = client.post(P + f"/campaigns/{campaign}/summaries", headers=H, json={"text": text, **extra})
    assert r.status_code == status, r.text
    return r.json()


def test_twelve_campaigns_are_held_and_the_filters_work(client):
    every = get(client, "/campaigns")
    assert [c["id"] for c in every["items"]] == [f"CMP-{n}" for n in range(7901, 7913)]
    by_status = {s: [c["id"] for c in get(client, f"/campaigns?status={s}")["items"]]
                 for s in ("finished", "running", "planned")}
    assert by_status == {"finished": ["CMP-7901", "CMP-7902", "CMP-7903", "CMP-7905", "CMP-7906", "CMP-7908", "CMP-7909",
                                      "CMP-7912"],
                         "running": ["CMP-7904", "CMP-7910"], "planned": ["CMP-7907", "CMP-7911"]}
    assert [c["id"] for c in get(client, "/campaigns?channel=paid search")["items"]] == ["CMP-7901", "CMP-7910"]
    assert [c["id"] for c in get(client, "/campaigns?product_id=prd-1701")["items"]] == ["CMP-7902", "CMP-7911"]
    assert [c["id"] for c in get(client, "/campaigns?channel=webinar&status=running")["items"]] == ["CMP-7904"]
    assert "holds no campaign" in get(client, "/campaigns?channel=billboard")["sentence"]
    products = set(get(client, "/product-messaging")["items"][n]["product_id"] for n in range(9))
    for c in every["items"]:
        assert c["product_id"] in products and c["owner"] in ("EMP-3470", "EMP-3471", "EMP-3472")
        assert c["status"] in ("finished", "running", "planned") and c["currency"] == "USD"
        assert not any("target" in k for k in c), "a campaign holds no target"


def test_a_lead_is_a_count_and_no_person_or_contact_is_held(client, store):
    for c in store.data["mk_campaigns"].values():
        assert set(c) == {"id", "name", "channel", "product_id", "owner", "starts_on", "ends_on", "budget", "currency",
                          "status", "purpose", "monthly", "source_of_opportunities"}
        for m in c["monthly"]:
            assert set(m) <= {"month", "spend", "leads", "leads_sales_count"} and isinstance(m["leads"], int)
            assert "2026-05" <= m["month"] <= "2026-10"
    one = get(client, "/campaigns/CMP-7901")
    for deal in one["deals"]:
        assert not any("contact" in k or "owner" in k for k in deal)


# id: (spend, percent of budget, leads, cost for each lead, days since it ended, number of cautions)
FIGURES = {"CMP-7901": (23400.00, 97.5, 29, 806.90, 122, 0), "CMP-7902": (33500.00, 111.7, 34, 985.29, 172, 1),
           "CMP-7903": (8500.00, 94.4, 0, None, 122, 1), "CMP-7904": (5500.00, 45.8, 16, 343.75, None, 1),
           "CMP-7905": (5700.00, 95.0, 25, 228.00, 61, 1), "CMP-7906": (4700.00, 94.0, 40, 117.50, 153, 1),
           "CMP-7907": (0.00, 0.0, 0, None, None, 1), "CMP-7908": (1200.00, 80.0, 4, 300.00, 122, 1),
           "CMP-7909": (7500.00, 93.8, 15, 500.00, 91, 0), "CMP-7910": (3400.00, 34.0, 8, 425.00, None, 1),
           "CMP-7911": (0.00, 0.0, 0, None, None, 1), "CMP-7912": (2900.00, 96.7, 6, 483.33, 107, 0)}


def test_every_campaign_has_its_figures_worked_out(client):
    listed = {c["id"]: c for c in get(client, "/campaigns")["items"]}
    for cid, (spend, pct, leads, cost, days, cautions) in FIGURES.items():
        c = get(client, f"/campaigns/{cid}")
        w = c["worked_out"]
        assert (w["spend_total"], w["spend_against_budget"]["percent_of_budget"], w["leads_total"], w["cost_per_lead"],
                w["days_since_ended"], len(c["cautions"])) == (spend, pct, leads, cost, days, cautions), cid
        assert w["spend_total"] == round(sum(m["spend"] for m in c["monthly"]), 2)
        assert w["leads_total"] == sum(m["leads"] for m in c["monthly"])
        row = listed[cid]
        assert (row["spend_total"], row["leads_total"], row["cost_per_lead"], row["cautions"]) == \
            (spend, leads, cost, c["cautions"]), cid
        assert "monthly" not in row


def test_an_ordinary_finished_campaign_fires_no_caution(client):
    c = get(client, "/campaigns/CMP-7901")
    w = c["worked_out"]
    assert c["cautions"] == [] and w["figures_final"] is True
    assert [m["month"] for m in c["monthly"]] == ["2026-05", "2026-06", "2026-07"]
    assert w["spend_against_budget"] == {"budget": 24000.0, "spend": 23400.0, "left": 600.0, "over_by": 0.0,
                                         "percent_of_budget": 97.5, "over_budget": False}
    assert w["deals_won"] == {"deals": 2, "amount": 70000.0} and w["deals_lost"] == {"deals": 0, "amount": 0.0}
    assert w["deals_open"] == {"deals": 1, "amount": 26880.0}
    assert [(x["opportunity_id"], x["result"], x["amount"]) for x in c["deals"]] == [
        ("OPP-1511", "open", 26880.0), ("OPP-1564", "won", 50000.0), ("OPP-1566", "won", 20000.0)]
    assert c["sentence"] == ("CMP-7901, Heavy wall bracket search advertisements: finished. Spend USD 23,400.00 of a "
                             "budget of USD 24,000.00 (97.5%); 29 leads; cost for each lead USD 806.90; deals the records "
                             "link to it: 2 won (USD 70,000.00), 0 lost (USD 0.00), 1 open (USD 26,880.00). No caution. A "
                             "result is what was counted, not what caused it (CPR-1).")
    assert c["owner_named"] == "Lysander Moult (EMP-3471)" and c["product"] == "heavy wall bracket, box of 20 (PRD-1704)"


@pytest.mark.parametrize("cid,caution", [
    ("CMP-7902", "Spend of USD 33,500.00 is USD 3,500.00 over the budget of USD 30,000.00 (111.7% of the budget)."),
    ("CMP-7903", "USD 8,500.00 was spent and no lead was counted; no cost for each lead is given (CPR-4)."),
    ("CMP-7904", "CMP-7904 is running to 31 Dec 2026; its figures are not final (CPR-2)."),
    ("CMP-7905", "CMP-7905 ended on 30 Sep 2026, 61 days before the company date; it is not judged on deals before 90 "
                 "days after it ended (CPR-6)."),
    ("CMP-7906", "The channel reported 40 leads and the sales system counts 23, a difference of 17; both are given and "
                 "neither is chosen (CPR-5)."),
    ("CMP-7907", "CMP-7907 is planned to start on 1 Feb 2027 and holds no figures; there is no result to report."),
    ("CMP-7908", "PRD-1709 is not promoted: the brand guide does not name it (BRW-5) and no content is written for it "
                 "(CNR-3)."),
])
def test_each_planted_campaign_has_its_one_caution(client, cid, caution):
    assert get(client, f"/campaigns/{cid}")["cautions"] == [caution]


def test_the_planted_campaigns_in_figures(client):
    over = get(client, "/campaigns/CMP-7902")["worked_out"]["spend_against_budget"]
    assert (over["over_budget"], over["over_by"], over["left"]) == (True, 3500.0, 0.0)
    none = get(client, "/campaigns/CMP-7903")["worked_out"]
    assert none["leads_total"] == 0 and none["cost_per_lead"] is None
    running = get(client, "/campaigns/CMP-7904")["worked_out"]
    assert (running["figures_final"], running["days_since_ended"], running["days_to_end"]) == (False, None, 31)
    early = get(client, "/campaigns/CMP-7905")
    assert early["worked_out"]["deals_won"]["deals"] == 0 and early["worked_out"]["deals_lost"]["deals"] == 0
    assert early["worked_out"]["deals_open"] == {"deals": 1, "amount": 22000.0}
    two = get(client, "/campaigns/CMP-7906")
    assert two["worked_out"]["lead_counts"]["channel_count"] == 40
    assert two["worked_out"]["lead_counts"]["sales_system_count"] == 23
    assert two["worked_out"]["lead_counts"]["difference"] == 17 and two["worked_out"]["lead_counts"]["disagree"] is True
    assert (two["worked_out"]["cost_per_lead"], two["worked_out"]["cost_per_lead_by_the_sales_system_count"]) == \
        (117.5, 204.35)
    assert [m["leads_sales_count"] for m in two["monthly"]] == [13, 10]
    planned = get(client, "/campaigns/CMP-7907")
    assert planned["monthly"] == [] and planned["worked_out"]["days_to_start"] == 63
    assert planned["sentence"].startswith("CMP-7907, Commissioning visit webinar: planned. No figures are held. 1 caution.")
    assert get(client, "/campaigns/CMP-7909")["worked_out"]["days_since_ended"] == 91  # 90 days or more: no caution


def test_a_campaign_not_held_answers_404_with_the_id_written_out(client):
    for path in ("/campaigns/CMP-7999", "/campaigns/cmp-7999/summaries"):
        assert "CMP-7999" in get(client, path, 404)["detail"]
    assert "CMP-7999" in save(client, "CMP-7999", "x", status=404)["detail"]


def test_the_deals_are_read_from_the_sales_system_as_they_stand(client, store):
    before = {k: dict(v) for k, v in store.data["sl_opportunities"].items()}
    store.data["mk_campaigns"]["CMP-7909"]["source_of_opportunities"] = ["OPP-1639", "OPP-1999"]
    c = get(client, "/campaigns/CMP-7909")
    assert c["worked_out"]["deals_lost"] == {"deals": 1, "amount": 16000.0}
    assert c["deals"][0]["result"] == "lost" and c["deals"][1]["held"] is False
    assert c["cautions"] == ["OPP-1999 is not held by the sales system."]
    assert store.data["sl_opportunities"] == before


def test_the_totals_by_channel_and_by_month(client):
    t = get(client, "/campaign-totals")
    assert t["campaigns_without_figures"] == ["CMP-7907", "CMP-7911"] and len(t["campaigns_with_figures"]) == 10
    assert t["totals"] == {"campaigns": 10, "budget": 108500.0, "spend": 96300.0, "leads": 177, "cost_per_lead": 544.07,
                           "percent_of_budget": 88.8, "deals_won": {"deals": 2, "amount": 70000.0},
                           "deals_lost": {"deals": 0, "amount": 0.0}, "deals_open": {"deals": 6, "amount": 166935.0}}
    channels = {x["channel"]: (x["campaigns"], x["spend"], x["leads"], x["cost_per_lead"]) for x in t["by_channel"]}
    assert channels == {"blog post": (["CMP-7912"], 2900.0, 6, 483.33), "case study": (["CMP-7909"], 7500.0, 15, 500.0),
                        "email newsletter": (["CMP-7905", "CMP-7908"], 6900.0, 29, 237.93),
                        "paid search": (["CMP-7901", "CMP-7910"], 26800.0, 37, 724.32),
                        "social post": (["CMP-7906"], 4700.0, 40, 117.5),
                        "trade press advertisement": (["CMP-7903"], 8500.0, 0, None),
                        "trade show": (["CMP-7902"], 33500.0, 34, 985.29), "webinar": (["CMP-7904"], 5500.0, 16, 343.75)}
    months = [(x["month"], x["spend"], x["leads"], x["cost_per_lead"]) for x in t["by_month"]]
    assert months == [("2026-05", 16400.0, 31, 529.03), ("2026-06", 44500.0, 69, 644.93), ("2026-07", 17000.0, 22, 772.73),
                      ("2026-08", 6600.0, 17, 388.24), ("2026-09", 5400.0, 21, 257.14), ("2026-10", 6400.0, 17, 376.47)]
    assert sum(x["spend"] for x in t["by_channel"]) == sum(x["spend"] for x in t["by_month"]) == t["totals"]["spend"]
    assert sum(x["leads"] for x in t["by_channel"]) == sum(x["leads"] for x in t["by_month"]) == t["totals"]["leads"]
    assert t["figures_not_final"] == ["CMP-7904", "CMP-7910"]
    assert t["lead_counts_that_disagree"] == [{"campaign_id": "CMP-7906", "channel_count": 40, "sales_system_count": 23}]
    assert t["sentence"] == ("10 campaigns with figures: spend USD 96,300.00 of budgets of USD 108,500.00; 177 leads as "
                             "the channels reported them; cost for each lead USD 544.07; deals the records link to them: "
                             "2 won (USD 70,000.00), 0 lost (USD 0.00), 6 open (USD 166,935.00). Not final (CPR-2): "
                             "CMP-7904, CMP-7910. The sales system counts differently (CPR-5): CMP-7906. A result is what "
                             "was counted, not what caused it (CPR-1).")


def test_the_campaign_rules_are_in_the_rules_read(client):
    rules = get(client, "/rules?prefix=CPR")["items"]
    assert [r["id"] for r in rules] == [f"CPR-{n}" for n in range(1, 7)]
    assert "90 days" in rules[5]["text"] and "what was counted" in rules[0]["text"]
    every = [r["id"] for r in get(client, "/rules")["items"]]
    assert len(every) == 131 and every[27:35] == ["CNR-8"] + [f"CPR-{n}" for n in range(1, 7)] + ["AUD-1"]


def test_the_reads_change_nothing(client):
    for path in ("/campaigns", "/campaigns/CMP-7901", "/campaign-totals", "/campaigns/CMP-7901/summaries"):
        get(client, path)
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    assert get(client, "/campaigns/CMP-7901/summaries")["sentence"] == "No summary is saved for CMP-7901."


def test_a_summary_is_saved_as_a_draft_with_the_figures_beside_it(client, store):
    budgets = {k: v["budget"] for k, v in store.data["mk_campaigns"].items()}
    text = "The trade show stand cost USD 33,500.00 against a budget of USD 30,000.00 and 34 companies enquired."
    r = save(client, "CMP-7902", text, drafted_by="EMP-3472", title="Trade show results")
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "CMP-7902"
    assert v["version"] == 1 and v["drafted_by"] == "EMP-3472" and v["text"] == text and v["title"] == "Trade show results"
    assert v["figures_when_saved"]["spend_total"] == 33500.0 and v["figures_when_saved"]["cost_per_lead"] == 985.29
    assert r["cautions"] == v["cautions_when_saved"] == ["Spend of USD 33,500.00 is USD 3,500.00 over the budget of USD "
                                                         "30,000.00 (111.7% of the budget)."]
    assert r["message"] == ("Version 1 of the summary for CMP-7902 is saved as a draft, with 1 caution on the campaign. "
                            "Nothing here publishes, posts, schedules or sends anything, and nothing changes a budget or "
                            "a consent record. A named person decides.")
    assert save(client, "CMP-7902", "A second draft.")["draft"]["version"] == 2
    listed = get(client, "/campaigns/CMP-7902/summaries")
    assert listed["count"] == 2 and listed["items"][0]["text"] == text
    assert get(client, "/campaigns/CMP-7902")["summaries_on_file"] == 2
    assert {k: v["budget"] for k, v in store.data["mk_campaigns"].items()} == budgets
    changes = client.get("/admin/changes", headers=H).json()
    assert changes["changed"] is True and list(changes["record_sets"]) == ["mk_campaign_summaries"]
    assert save(client, "CMP-7904", "The webinars are running; the figures are not final.")["draft"]["version"] == 1


def test_a_summary_for_a_planned_campaign_is_refused_and_nothing_is_saved(client):
    r = save(client, "CMP-7907", "The webinar is planned.", status=409)
    assert r["detail"] == ("CMP-7907 is planned and holds no figures; there is no result to summarise. Nothing was "
                           "saved.")
    assert get(client, "/campaigns/CMP-7907/summaries")["count"] == 0
    bad = client.post(P + "/campaigns/CMP-7901/summaries", headers=H, json={"text": "x", "publish": True})
    assert bad.status_code == 422
    assert client.post(P + "/campaigns/CMP-7901/summaries", headers=H, json={"title": "no text"}).status_code == 422
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_the_marketing_system_holds_ninety_four_operations(client):
    doc = client.get(P + "/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    assert len(ops) == 94
    effects = {name: ops[name]["x-effect"] for name in ("list_campaigns", "get_campaign", "get_campaign_totals",
                                                        "list_campaign_summaries", "save_campaign_summary")}
    assert effects == {"list_campaigns": "read", "get_campaign": "read", "get_campaign_totals": "read",
                       "list_campaign_summaries": "read", "save_campaign_summary": "draft"}


def test_the_figures_of_a_campaign_fall_within_its_own_dates_on_every_company_date():
    totals = None
    for n in range(0, 763):
        day = date(2026, 11, 30) + timedelta(days=n)
        held = campaigns(day)
        window = [m[0] for m in months_ended(day)]
        for c in held.values():
            months = [m["month"] for m in c["monthly"]]
            assert months == sorted(set(months)) and set(months) <= set(window), (day, c["id"])
            assert all(c["starts_on"][:7] <= m <= c["ends_on"][:7] for m in months), (day, c["id"], months)
        now = {c["id"]: (round(sum(m["spend"] for m in c["monthly"]), 2), sum(m["leads"] for m in c["monthly"]),
                         sum(m.get("leads_sales_count", 0) for m in c["monthly"])) for c in held.values()}
        totals = totals or now
        assert now == totals, day


def test_rows_of_figures_that_fall_in_one_month_are_added_together():
    stand = campaigns(date(2027, 3, 1))["CMP-7902"]
    assert (stand["starts_on"], stand["ends_on"]) == ("2026-08-17", "2026-09-10")
    assert stand["monthly"] == [{"month": "2026-09", "spend": 33500.0, "leads": 34}]
