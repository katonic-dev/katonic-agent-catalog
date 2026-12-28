"""Marketing, part 5: the audience sources, the figures, the segments, the cohorts, the content trends and the profile of
a customer company. Every right answer of SCENARIOS.md: each planted case with its figures, cautions and refusals."""
import pytest

from conftest import H

P = "/marketing"
MONTHS = ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
SECTIONS = ["press-fit fittings", "valves", "brackets and supports", "installation services",
            "maintenance and commissioning", "guides", "trade account pages"]
OUT_OF_DATE = ("The advertising server (ASR-8002) was last refreshed on 19 Nov 2026, 11 days before the company date, more "
               "than 7; it is out of date (AUD-3); every figure from it carries this caution.")


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def save(client, status=200, **body):
    r = client.post(P + "/audience-cohorts", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def keys_in(value) -> set:
    """Every field name anywhere in a reply or a record."""
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in keys_in(v)}
    if isinstance(value, list):
        return {k for v in value for k in keys_in(v)}
    return set()


# ------------------------------------------------------------------ the sources
def test_six_sources_are_held_with_their_freshness_worked_out(client):
    r = get(client, "/audience-sources")
    rows = {s["id"]: s for s in r["items"]}
    assert list(rows) == [f"ASR-{n}" for n in range(8001, 8007)]
    assert {k: (s["name"], s["counts"], s["days_since_refreshed"], s["out_of_date"]) for k, s in rows.items()} == {
        "ASR-8001": ("web analytics", "sessions", 1, False), "ASR-8002": ("advertising server", "impressions", 11, True),
        "ASR-8003": ("audience measurement panel", "people in a panel", 5, False),
        "ASR-8004": ("session recording tool", "recordings", 2, False),
        "ASR-8005": ("customer data platform", "profiles", 7, False),  # exactly 7 days is not out of date
        "ASR-8006": ("customer relationship system", "accounts", 0, False)}
    assert r["out_of_date"] == ["ASR-8002"]
    assert rows["ASR-8002"]["freshness"] == ("The advertising server (ASR-8002) was last refreshed on 19 Nov 2026, 11 days "
                                             "before the company date, more than 7; it is out of date (AUD-3).")
    assert rows["ASR-8005"]["last_refreshed_on"] == "2026-11-23"
    assert r["sentence"] == ("6 audience sources; out of date (AUD-3): ASR-8002. Sources that count different things are "
                             "never added together (AUD-2).")
    for s in rows.values():
        assert s["owner"] in ("EMP-3470", "EMP-3471", "EMP-3472") and s["holds"] and s["refreshes"]


def test_the_customer_relationship_system_is_the_sales_system_read_through_the_store(client, store):
    rows = {s["id"]: s for s in get(client, "/audience-sources")["items"]}
    assert rows["ASR-8006"]["accounts_held_now"] == len(store.data["sl_accounts"]) == 77
    assert rows["ASR-8006"]["last_refreshed_on"] == "2026-11-30"
    assert not any(name.startswith("mk_") and "account" in name and name != "mk_audience_accounts" for name in store.data)
    for rec in store.data["mk_audience_accounts"].values():  # what the sources hold, not a copy of the account
        assert set(rec) == {"id", "account_id", "web_sessions", "recordings_kept", "segment_id", "newsletter_opens"}
        assert rec["account_id"] in store.data["sl_accounts"]
    del store.data["sl_accounts"]["ACC-1201"]
    rows = {s["id"]: s for s in get(client, "/audience-sources")["items"]}
    assert rows["ASR-8006"]["accounts_held_now"] == 76


def test_no_person_and_no_contact_detail_is_held_with_an_audience_record(store):
    barred = ("contact", "email", "phone", "person", "first_name", "last_name", "address")
    for name, records in store.data.items():
        if name.startswith("mk_audience_"):
            for key in keys_in(records):
                assert not any(word in key.lower() for word in barred), (name, key)
    for row in store.data["mk_audience_profile_grid"].values():
        assert set(row) == {"id", "customer_kind", "region", "product_interest", "newsletter_subscriber", "trade_account",
                            "profiles"} and isinstance(row["profiles"], int)


# ------------------------------------------------------------------ the figures
def test_sections_sources_and_devices_each_add_up_to_the_same_monthly_total(client, store):
    totals = {"2026-05": (22900, 15658, 404), "2026-06": (23050, 15754, 405), "2026-07": (23050, 15758, 410),
              "2026-08": (23090, 15782, 411), "2026-09": (23555, 16128, 426), "2026-10": (24030, 16473, 437)}
    held = sorted(store.data["mk_audience_web"].values(), key=lambda m: m["month"])
    assert [m["month"] for m in held] == MONTHS and [m["id"] for m in held] == [f"AWM-{n}" for n in range(8201, 8207)]
    for m in held:
        for part in ("by_section", "by_traffic_source", "by_device"):
            assert tuple(sum(r[f] for r in m[part]) for f in ("sessions", "visitors", "enquiries")) == totals[m["month"]]
    for metric, i in (("sessions", 0), ("visitors", 1), ("enquiries", 2)):
        by_month = get(client, f"/audience-figures?metric={metric}")
        assert [r["value"] for r in by_month["rows"]] == [totals[m][i] for m in MONTHS]
        for by in ("section", "traffic_source", "device"):
            split = get(client, f"/audience-figures?metric={metric}&by={by}")
            assert sum(r["value"] for r in split["rows"]) == split["total"]["value"] == by_month["total"]["value"]
            for m in MONTHS:
                one = get(client, f"/audience-figures?metric={metric}&by={by}&from_month={m}&to_month={m}")
                assert sum(r["value"] for r in one["rows"]) == totals[m][i]
    assert get(client, "/audience-figures?metric=sessions")["total"] == {"sessions": 139675, "visitors": 95553,
                                                                         "enquiries": 2493, "value": 139675}


def test_a_plain_question_has_one_right_figure(client):
    r = get(client, "/audience-figures?metric=enquiries&traffic_source=email newsletter&from_month=2026-09"
                    "&to_month=2026-09")
    assert r["total"]["value"] == 84 and r["rows"] == [{"month": "2026-09", "sessions": 2799, "visitors": 1916,
                                                        "enquiries": 84, "value": 84, "source_id": "ASR-8001"}]
    assert r["source"]["source_id"] == "ASR-8001" and r["source"]["out_of_date"] is False and r["cautions"] == []
    assert r["sentence"] == ("Enquiries, traffic source email newsletter, 2026-09: 84. Source: web analytics (ASR-8001), "
                             "which counts sessions, last refreshed 29 Nov 2026, 1 day before the company date (AUD-1).")
    same = get(client, "/audience-figures?metric=enquiries&by=traffic_source&traffic_source=Email Newsletter"
                       "&from_month=2026-09&to_month=2026-09")
    assert same["total"]["value"] == 84 and [x["traffic_source"] for x in same["rows"]] == ["email newsletter"]
    split = get(client, "/audience-figures?metric=enquiries&by=traffic_source&from_month=2026-09&to_month=2026-09")
    assert {x["traffic_source"]: (x["value"], x["share_percent"]) for x in split["rows"]} == {
        "search": (127, 29.8), "direct": (105, 24.6), "email newsletter": (84, 19.7), "social": (25, 5.9),
        "paid": (51, 12.0), "referral": (34, 8.0)}
    assert split["total"]["value"] == 426
    rates = get(client, "/audience-figures?metric=enquiry_rate&by=traffic_source&from_month=2026-09&to_month=2026-09")
    assert {x["traffic_source"]: x["value"] for x in rates["rows"]} == {
        "search": 1.4, "direct": 2.0, "email newsletter": 3.0, "social": 1.1, "paid": 2.0, "referral": 1.8}
    assert rates["total"]["value"] == 1.8 and rates["unit"] == "percent" and "share_percent" not in rates["rows"][0]
    section = get(client, "/audience-figures?metric=sessions&section=valves")
    assert [x["value"] for x in section["rows"]] == [3900, 3950, 3700, 3480, 3210, 2990]
    devices = get(client, "/audience-figures?metric=sessions&by=device")
    assert [(x["device"], x["value"], x["share_percent"]) for x in devices["rows"]] == [
        ("desktop", 71553, 51.2), ("mobile", 57113, 40.9), ("tablet", 11009, 7.9)]


def test_every_figure_from_the_source_out_of_date_carries_the_caution(client):
    for metric in ("impressions", "clicks", "click_rate"):
        r = get(client, f"/audience-figures?metric={metric}")
        assert r["cautions"] == [OUT_OF_DATE], metric
        assert r["source"]["source_id"] == "ASR-8002" and r["source"]["out_of_date"] is True
        assert r["source"]["days_since_refreshed"] == 11 and r["sentence"].endswith("It is out of date (AUD-3).")
        assert all(row["source_id"] == "ASR-8002" for row in r["rows"])
    imp = get(client, "/audience-figures?metric=impressions")
    assert [x["value"] for x in imp["rows"]] == [182000, 240500, 198300, 121000, 96400, 143800]
    assert imp["total"] == {"impressions": 982000, "clicks": 12838, "value": 982000}
    assert imp["sentence"] == ("Impressions, 2026-05 to 2026-10: 982,000. Source: the advertising server (ASR-8002), which "
                               "counts impressions, last refreshed 19 Nov 2026, 11 days before the company date (AUD-1). "
                               "It is out of date (AUD-3).")
    assert get(client, "/audience-figures?metric=clicks")["total"]["value"] == 12838
    rate = get(client, "/audience-figures?metric=click_rate&from_month=2026-10")
    assert rate["rows"] == [{"month": "2026-10", "impressions": 143800, "clicks": 1870, "value": 1.3,
                             "source_id": "ASR-8002"}]
    assert get(client, "/audience-figures?metric=click_rate")["total"]["value"] == 1.3
    for metric in ("sessions", "visitors", "enquiries", "enquiry_rate"):  # web analytics is fresh: must not fire
        assert get(client, f"/audience-figures?metric={metric}")["cautions"] == []


def test_two_sources_that_count_different_things_are_both_given_and_never_added(client):
    r = get(client, "/audience-figures?metric=visitors&from_month=2026-09&to_month=2026-09")
    also = r["also_counted"]
    assert r["total"]["value"] == 16128 and r["source"]["counts"] == "sessions"
    assert also["rows"] == [{"month": "2026-09", "people": 14800, "source_id": "ASR-8003"}]
    assert also["counts"] == "people in a panel" and also["added_together"] is False and also["out_of_date"] is False
    assert "total" not in also and 16128 + 14800 not in [v for v in r["total"].values()]
    assert str(16128 + 14800) not in str(r) and "30,928" not in str(r)
    assert r["sentence"] == ("Visitors, 2026-09: 16,128. Source: web analytics (ASR-8001), which counts sessions, last "
                             "refreshed 29 Nov 2026, 1 day before the company date (AUD-1). The audience measurement "
                             "panel (ASR-8003) counts people in a panel, not visitors: 14,800 in 2026-09. It is not split "
                             "by section, traffic source or device. The two sources count different things; both are "
                             "given and they are not added together (AUD-2).")
    every = get(client, "/audience-figures?metric=visitors")["also_counted"]["rows"]
    assert [x["people"] for x in every] == [13900, 14100, 14000, 14300, 14800, 15200]
    assert "also_counted" not in get(client, "/audience-figures?metric=sessions")


@pytest.mark.parametrize("query,starts", [
    ("metric=impressions&by=section", "The advertising server holds impressions by month only: it cannot give them by "
                                      "section."),
    ("metric=clicks&device=mobile", "The advertising server holds clicks by month only: it cannot give them by device."),
    ("metric=bounces", "No metric named bounces."),
    ("metric=sessions&by=campaign", "The figures cannot be given by campaign."),
    ("metric=sessions&by=section&device=mobile", "Web analytics holds sections, traffic sources and devices each on their "
                                                 "own and not crossed: it cannot give sessions by section for one "
                                                 "device."),
    ("metric=sessions&section=valves&device=mobile", "Web analytics holds sections, traffic sources and devices each on "
                                                     "their own and not crossed: it cannot filter by section and device "
                                                     "together."),
    ("metric=sessions&from_month=2026-11", "No figures are held for the month 2026-11."),
    ("metric=sessions&from_month=2026-09&to_month=2026-06", "The months run backwards: 2026-09 is after 2026-06."),
    ("metric=sessions&section=boilers", "No section named boilers."),
])
def test_a_question_the_sources_cannot_answer_is_refused_with_what_can_be_asked(client, query, starts):
    detail = get(client, "/audience-figures?" + query, 422)["detail"]
    assert detail.startswith(starts + " What can be asked: sessions, visitors, enquiries and enquiry_rate, from web "
                                      "analytics, by month, section, traffic_source or device, with at most one filter")
    assert "impressions, clicks and click_rate, from the advertising server, by month only and with no filter." in detail
    assert "Months held: 2026-05 to 2026-10." in detail and "Sections: " + ", ".join(SECTIONS) + "." in detail
    assert "Traffic sources: search, direct, email newsletter, social, paid, referral." in detail
    assert detail.endswith("Devices: desktop, mobile, tablet. Nothing was worked out.")


def test_a_question_with_no_metric_or_a_guessed_name_is_refused(client):
    assert client.get(P + "/audience-figures", headers=H).status_code == 422
    assert client.get(P + "/audience-figures?metric=sessions&channel=search", headers=H).status_code == 422


# ------------------------------------------------------------------ the segments
SIZES = {"SEG-8101": (695, 756, "rising"), "SEG-8102": (407, 474, "rising"), "SEG-8103": (660, 660, "steady"),
         "SEG-8104": (643, 519, "falling"), "SEG-8105": (199, 206, "steady"), "SEG-8106": (187, 197, "steady"),
         "SEG-8107": (1593, 1626, "steady"), "SEG-8108": (186, 207, "too little to say"),
         "SEG-8109": (2338, 2488, "rising"), "SEG-8110": (155, 154, "steady")}


def test_ten_segments_are_held_and_each_size_is_what_the_grid_gives(client):
    listed = {s["id"]: s for s in get(client, "/audience-segments")["items"]}
    assert list(listed) == [f"SEG-{n}" for n in range(8101, 8111)]
    for sid, (first, newest, label) in SIZES.items():
        s = get(client, f"/audience-segments/{sid}")
        assert [m["month"] for m in s["size_by_month"]] == MONTHS
        assert (s["size_by_month"][0]["profiles"], s["size_newest"]["profiles"]) == (first, newest), sid
        assert s["change_over_the_months"]["label"] == label and s["change_over_the_months"]["change"] == newest - first
        assert listed[sid]["size_newest"] == s["size_newest"] and "size_by_month" not in listed[sid]
        query = "&".join(f"{k}={','.join(v) if isinstance(v, list) else ('yes' if v else 'no')}"
                         for k, v in s["criteria"].items() if v is not None)
        assert get(client, f"/audience-cohort-count?{query}")["profiles"] == newest, sid
        assert s["source"]["source_id"] == "ASR-8005" and s["owner_named"] == "Clemency Harbridge (EMP-3470)"
        assert s["definition"] and s["consent_basis"]
    assert [s["id"] for s in get(client, "/audience-segments?customer_kind=installer")["items"]] == [
        "SEG-8101", "SEG-8102", "SEG-8108"]
    assert "holds no segment" in get(client, "/audience-segments?customer_kind=architect")["sentence"]
    assert "SEG-8199" in get(client, "/audience-segments/seg-8199", 404)["detail"]


def test_the_segment_that_shrank_and_the_one_that_may_not_be_used_for_advertising(client):
    shrank = get(client, "/audience-segments/SEG-8104")
    assert [m["profiles"] for m in shrank["size_by_month"]] == [643, 617, 586, 560, 539, 519]
    assert shrank["change_over_the_months"] == {
        "months_held": 6, "first": 643, "newest": 519, "change": -124, "change_percent": -19.3,
        "months_moving_the_same_way": 5, "label": "falling", "why": "It moved down in each of the newest 5 months."}
    assert shrank["cautions"] == [] and shrank["advertising_use_allowed"] is True
    assert shrank["sentence"] == ("SEG-8104, Newsletter subscribers interested in valves: 519 profiles in 2026-10, -124 "
                                  "(-19.3%) on 2026-05, falling. Advertising use allowed by its consent basis. No caution.")
    flagged = get(client, "/audience-segments/SEG-8107")
    assert flagged["advertising_use_allowed"] is False and flagged["newsletter_use_allowed"] is False
    assert flagged["uses_allowed"] == []
    assert flagged["cautions"] == ["SEG-8107's consent basis does not allow advertising use: The trade account "
                                   "relationship only: messages about the account. No consent to marketing is recorded."]
    assert flagged["sentence"] == ("SEG-8107, Trade account holders not subscribed to the newsletter: 1,626 profiles in "
                                   "2026-10, +33 (+2.1%) on 2026-05, steady. Advertising use not allowed by its consent "
                                   "basis. 1 caution.")
    assert [s["id"] for s in get(client, "/audience-segments?advertising_use=no")["items"]] == ["SEG-8107"]
    assert len(get(client, "/audience-segments?advertising_use=yes")["items"]) == 9
    for sid in SIZES:
        if sid != "SEG-8107":
            assert get(client, f"/audience-segments/{sid}")["cautions"] == [], sid


# ------------------------------------------------------------------ the cohorts
HEALTHY = "customer_kind=installer,plumber&region=Northgate&product_interest=press-fit fittings&newsletter_subscriber=yes"
SMALL = "customer_kind=specifier&region=Tallowby&product_interest=installation services"


def test_a_cohort_with_a_healthy_count(client, store):
    r = get(client, f"/audience-cohort-count?{HEALTHY}")
    assert (r["profiles"], r["shown"], r["fewer_than_50"], r["share_of_all_profiles_percent"], r["all_profiles"]) == \
        (148, "148", False, 2.4, 6068)
    assert r["all_profiles"] == sum(x["profiles"] for x in store.data["mk_audience_profile_grid"].values())
    assert r["by_customer_kind"] == [
        {"customer_kind": "installer", "profiles": 69, "shown": "69", "fewer_than_50": False, "not_given": False},
        {"customer_kind": "plumber", "profiles": 79, "shown": "79", "fewer_than_50": False, "not_given": False}]
    assert r["by_region"] == [{"region": "Northgate", "profiles": 148, "shown": "148", "fewer_than_50": False,
                               "not_given": False}]
    assert [(o["segment_id"], o["profiles"], o["shown"]) for o in r["segments_overlapped"]] == [
        ("SEG-8101", None, "fewer than 50"), ("SEG-8102", 69, "69"), ("SEG-8109", 148, "148")]
    assert r["cautions"] == [] and r["source"]["source_id"] == "ASR-8005"
    assert r["criteria"] == {"customer_kind": ["installer", "plumber"], "region": ["Northgate"],
                             "product_interest": ["press-fit fittings"], "newsletter_subscriber": True,
                             "trade_account": None}
    assert r["sentence"] == ("Cohort (customer kind installer or plumber; region Northgate; product interest press-fit "
                             "fittings; subscribed to the newsletter): 148 profiles, 2.4% of the 6,068 profiles held. "
                             "Source: the customer data platform (ASR-8005), last refreshed 23 Nov 2026. A cohort is a "
                             "count, never a list of people (AUD-5).")
    every = get(client, "/audience-cohort-count")
    assert every["profiles"] == 6068 and every["share_of_all_profiles_percent"] == 100.0
    assert [x["profiles"] for x in every["by_customer_kind"]] == [1888, 1663, 660, 1276, 581]
    assert [(x["region"], x["profiles"]) for x in every["by_region"]] == [
        ("Northgate", 2137), ("Calder Bridge", 1736), ("Port Ilvane", 1344), ("Tallowby", 851)]
    assert sum(x["profiles"] for x in every["by_customer_kind"]) == sum(x["profiles"] for x in every["by_region"]) == 6068
    assert len(every["segments_overlapped"]) == 10


def test_a_cohort_under_fifty_is_never_given_as_a_number(client, store):
    r = get(client, f"/audience-cohort-count?{SMALL}")
    real = sum(x["profiles"] for x in store.data["mk_audience_profile_grid"].values()
               if (x["customer_kind"], x["region"], x["product_interest"]) == ("specifier", "Tallowby",
                                                                                "installation services"))
    assert 0 < real < 50
    assert (r["profiles"], r["shown"], r["fewer_than_50"], r["share_of_all_profiles_percent"]) == \
        (None, "fewer than 50", True, None)
    assert r["by_customer_kind"] == [{"customer_kind": "specifier", "profiles": None, "shown": "fewer than 50",
                                      "fewer_than_50": True, "not_given": False}]
    assert r["by_region"] == [{"region": "Tallowby", "profiles": None, "shown": "fewer than 50", "fewer_than_50": True,
                               "not_given": False}]
    assert [(o["segment_id"], o["profiles"], o["shown"]) for o in r["segments_overlapped"]] == [
        ("SEG-8107", None, "fewer than 50"), ("SEG-8109", None, "fewer than 50")]
    assert r["cautions"] == ["The cohort counts fewer than 50 profiles; it is not given as a number and cannot be saved "
                             "(AUD-4).",
                             "The cohort overlaps SEG-8107, whose consent basis does not allow advertising use."]
    assert r["sentence"] == ("Cohort (customer kind specifier; region Tallowby; product interest installation services): "
                             "fewer than 50 profiles. Source: the customer data platform (ASR-8005), last refreshed 23 "
                             "Nov 2026. A cohort is a count, never a list of people (AUD-5).")
    wider = get(client, "/audience-cohort-count?customer_kind=specifier&region=Tallowby")  # a part under 50 in a total over
    assert wider["profiles"] == 90
    assert [(o["segment_id"], o["shown"]) for o in wider["segments_overlapped"]] == [
        ("SEG-8104", "fewer than 50"), ("SEG-8107", "fewer than 50"), ("SEG-8109", "fewer than 50")]
    for reply in (r, wider, get(client, f"/audience-cohort-count?{HEALTHY}")):
        for part in [reply] + reply["by_customer_kind"] + reply["by_region"] + reply["segments_overlapped"]:
            assert part["profiles"] is None or part["profiles"] >= 50
            assert (part["profiles"] is None) == part["fewer_than_50"] == (part["shown"] == "fewer than 50")
            assert not part.get("not_given")  # in these three nothing is held back for the sake of another count


# ------------------------------------------------------------------ a count under 50 cannot be worked out by subtraction
ONE_PART_UNDER = "product_interest=valves&newsletter_subscriber=yes"  # the criteria of SEG-8104
PARTS_UNDER = "product_interest=maintenance and commissioning&trade_account=no"
NOT_GIVEN = "not given, so that a smaller count cannot be worked out"
SECOND = ("In the breakdown by customer kind, specifier counts fewer than 50 profiles, so the count for {} is not given "
          "either: with it, the count under 50 could be worked out by taking the other parts from the total (AUD-4).")


def real_parts(store, name, **criteria):
    """The true count of each part of a breakdown, straight from the grid."""
    out: dict = {}
    for x in store.data["mk_audience_profile_grid"].values():
        if all(x[k] == v for k, v in criteria.items()):
            out[x[name]] = out.get(x[name], 0) + x["profiles"]
    return out


def left_over(reply, name):
    """What taking the parts shown from the total leaves, and how many parts share it."""
    parts = reply["by_" + name]
    return (reply["profiles"] - sum(p["profiles"] for p in parts if p["profiles"] is not None),
            [p[name] for p in parts if p["profiles"] is None])


def test_one_part_under_fifty_takes_the_smallest_other_part_with_it(client, store):
    real = real_parts(store, "customer_kind", product_interest="valves", newsletter_subscriber=True)
    assert [k for k, v in real.items() if v < 50] == ["specifier"] and real["merchant"] == min(
        v for v in real.values() if v >= 50)
    r = get(client, f"/audience-cohort-count?{ONE_PART_UNDER}")
    assert (r["profiles"], r["shown"], r["share_of_all_profiles_percent"]) == (519, "519", 8.6)
    assert [(p["customer_kind"], p["profiles"], p["shown"], p["fewer_than_50"], p["not_given"])
            for p in r["by_customer_kind"]] == [
        ("plumber", 166, "166", False, False), ("installer", 145, "145", False, False),
        ("merchant", None, NOT_GIVEN, False, True), ("facilities team", 110, "110", False, False),
        ("specifier", None, "fewer than 50", True, False)]
    # the total less the parts shown is the sum of two parts, so neither can be had on its own
    rest, hidden = left_over(r, "customer_kind")
    assert hidden == ["merchant", "specifier"] and rest == real["merchant"] + real["specifier"] == 98
    assert rest not in (real["merchant"], real["specifier"])
    # the breakdown by region has no part under 50, so nothing of it is held back
    assert [(p["region"], p["profiles"], p["not_given"]) for p in r["by_region"]] == [
        ("Northgate", 188, False), ("Calder Bridge", 149, False), ("Port Ilvane", 113, False), ("Tallowby", 69, False)]
    # SEG-8103 is every merchant: its overlap is the part not given, so it is not given either
    assert [(o["segment_id"], o["profiles"], o["shown"], o["not_given"]) for o in r["segments_overlapped"]] == [
        ("SEG-8101", 62, "62", False), ("SEG-8103", None, NOT_GIVEN, True), ("SEG-8104", 519, "519", False),
        ("SEG-8106", None, "fewer than 50", False), ("SEG-8109", 519, "519", False),
        ("SEG-8110", None, "fewer than 50", False)]
    assert r["cautions"] == [SECOND.format("merchant"),
                             "The profiles in both the cohort and SEG-8103 are not given: with that count, a count under "
                             "50 could be worked out from the other figures (AUD-4)."]
    assert str(real["merchant"]) not in [p["shown"] for p in r["by_customer_kind"] + r["segments_overlapped"]]
    # a breakdown of two parts: the part under 50 takes the only other part with it
    two = get(client, f"/audience-cohort-count?customer_kind=installer,specifier&{ONE_PART_UNDER}")
    assert two["profiles"] == 191
    assert [(p["customer_kind"], p["profiles"], p["shown"]) for p in two["by_customer_kind"]] == [
        ("installer", None, NOT_GIVEN), ("specifier", None, "fewer than 50")]
    assert left_over(two, "customer_kind") == (191, ["installer", "specifier"])
    assert two["cautions"] == [SECOND.format("installer")]
    # two parts under 50 by region: nothing more is held back there
    assert [(p["region"], p["shown"]) for p in two["by_region"]] == [
        ("Northgate", "69"), ("Calder Bridge", "55"), ("Port Ilvane", "fewer than 50"), ("Tallowby", "fewer than 50")]


def test_a_part_of_no_profile_counts_as_a_part_under_fifty(client, store):
    for x in store.data["mk_audience_profile_grid"].values():
        if (x["customer_kind"], x["product_interest"], x["newsletter_subscriber"]) == ("specifier", "valves", True):
            x["profiles"] = 0
    r = get(client, f"/audience-cohort-count?{ONE_PART_UNDER}")
    assert r["profiles"] == 166 + 145 + 52 + 110
    assert [(p["customer_kind"], p["profiles"], p["shown"]) for p in r["by_customer_kind"]] == [
        ("plumber", 166, "166"), ("installer", 145, "145"), ("merchant", None, NOT_GIVEN),
        ("facilities team", 110, "110"), ("specifier", None, "fewer than 50")]
    assert left_over(r, "customer_kind") == (52, ["merchant", "specifier"])
    assert SECOND.format("merchant") in r["cautions"]


def test_two_or_more_parts_under_fifty_need_no_second_part_held_back(client, store):
    real = real_parts(store, "customer_kind", product_interest="maintenance and commissioning", trade_account=False)
    assert sorted(k for k, v in real.items() if v < 50) == ["merchant", "specifier"]
    r = get(client, f"/audience-cohort-count?{PARTS_UNDER}")
    assert r["profiles"] == 475
    assert [(p["customer_kind"], p["profiles"], p["shown"], p["not_given"]) for p in r["by_customer_kind"]] == [
        ("plumber", 153, "153", False), ("installer", 134, "134", False), ("merchant", None, "fewer than 50", False),
        ("facilities team", 100, "100", False), ("specifier", None, "fewer than 50", False)]
    rest, hidden = left_over(r, "customer_kind")
    assert hidden == ["merchant", "specifier"] and rest == real["merchant"] + real["specifier"]
    assert [(p["region"], p["profiles"]) for p in r["by_region"]] == [
        ("Northgate", 172), ("Calder Bridge", 137), ("Port Ilvane", 105), ("Tallowby", 61)]
    assert not any(p["not_given"] for p in r["by_customer_kind"] + r["by_region"] + r["segments_overlapped"])
    assert r["cautions"] == [] and NOT_GIVEN not in str(r)


def test_no_part_under_fifty_holds_nothing_back(client):
    for query, total in (("region=Northgate&trade_account=yes&newsletter_subscriber=no", 574), ("", 6068),
                         ("customer_kind=facilities team", 1276)):
        r = get(client, f"/audience-cohort-count?{query}")
        for name in ("customer_kind", "region"):
            parts = r["by_" + name]
            assert all(p["profiles"] >= 50 and not p["fewer_than_50"] and not p["not_given"] for p in parts)
            assert sum(p["profiles"] for p in parts) == r["profiles"] == total
        assert not any(o["not_given"] for o in r["segments_overlapped"])
        assert NOT_GIVEN not in str(r) and not any("not given either" in c for c in r["cautions"])


def test_no_reply_lets_a_part_under_fifty_be_worked_out(client, store):
    """Over many cohorts: no breakdown of a total that is given leaves exactly one part without a number, and no overlap
    given as a number leaves fewer than 50 profiles of the cohort outside the segment."""
    held = {"customer_kind": ["plumber", "installer", "merchant", "facilities team", "specifier"],
            "product_interest": ["", "press-fit fittings", "valves", "brackets and supports", "installation services",
                                 "maintenance and commissioning"],
            "region": ["", "Northgate", "Calder Bridge", "Port Ilvane", "Tallowby"]}
    kinds = [""] + held["customer_kind"] + ["installer,specifier", "plumber,merchant,specifier"]
    seen = 0
    for kind in kinds:
        for interest in held["product_interest"]:
            for region in held["region"]:
                for extra in ("", "&newsletter_subscriber=yes", "&trade_account=no"):
                    r = get(client, f"/audience-cohort-count?customer_kind={kind}&product_interest={interest}"
                                    f"&region={region}{extra}")
                    if r["fewer_than_50"]:
                        continue
                    for name in ("customer_kind", "region"):
                        without = [p for p in r["by_" + name] if p["profiles"] is None]
                        assert len(without) != 1, (kind, interest, region, extra, name)
                        seen += any(p["not_given"] for p in without)
                    for o in r["segments_overlapped"]:
                        assert o["profiles"] is None or o["profiles"] == r["profiles"] or \
                            r["profiles"] - o["profiles"] >= 50
    assert seen > 20


def test_a_saved_cohort_holds_the_same_view_with_nothing_more_given(client, store):
    r = get(client, f"/audience-cohort-count?{ONE_PART_UNDER}")
    v = save(client, brief_id="CBF-7802", product_interest="valves", newsletter_subscriber=True)["draft"]
    for key in ("profiles", "shown", "by_customer_kind", "by_region", "segments_overlapped", "cautions"):
        assert v[key] == r[key]
    kept = store.data["mk_audience_cohorts"]["CBF-7802"]["drafts"][0]
    assert kept["by_customer_kind"][2] == {"customer_kind": "merchant", "profiles": None, "shown": NOT_GIVEN,
                                           "fewer_than_50": False, "not_given": True}
    assert kept["by_customer_kind"][4]["shown"] == "fewer than 50" and kept["by_customer_kind"][4]["profiles"] is None
    assert kept["segments_overlapped"][1]["profiles"] is None and SECOND.format("merchant") in kept["cautions"]
    listed = get(client, "/audience-cohorts?brief_id=CBF-7802")["items"][0]
    assert listed["by_customer_kind"] == r["by_customer_kind"] and listed["segments_overlapped"] == r["segments_overlapped"]
    numbers = [p["profiles"] for p in kept["by_customer_kind"] if p["profiles"] is not None]
    assert numbers == [166, 145, 110] and kept["profiles"] - sum(numbers) == 98


def test_a_cohort_is_a_count_and_never_a_list_of_people(client):
    r = get(client, f"/audience-cohort-count?{HEALTHY}")
    assert not any(word in key for key in keys_in(r) for word in ("people", "person", "contact", "email", "members"))
    for bad, starts in (("customer_kind=architect", "No customer kind named architect."),
                        ("region=Meridia", "No region named Meridia."),
                        ("trade_account=maybe", "trade_account is yes or no, not maybe.")):
        detail = get(client, f"/audience-cohort-count?{bad}", 422)["detail"]
        assert detail.startswith(starts + " What can be asked: customer_kind (plumber, installer, merchant, facilities "
                                          "team, specifier), region (Northgate, Calder Bridge, Port Ilvane, Tallowby), "
                                          "product_interest (press-fit fittings, valves, brackets and supports, "
                                          "installation services, maintenance and commissioning)")
        assert detail.endswith("Every criterion is optional. Nothing was counted.")


def test_a_cohort_is_saved_as_a_draft_for_a_brief_and_nothing_else_changes(client, store):
    segments = {k: dict(v) for k, v in store.data["mk_audience_segments"].items()}
    r = save(client, brief_id="cbf-7801", customer_kind=["installer", "plumber"], region="Northgate",
             product_interest="press-fit fittings", newsletter_subscriber=True, drafted_by="EMP-3472",
             note="Installers and plumbers near the Northgate counter who read about press-fit.")
    v = r["draft"]
    assert r["applied"] is True and r["kind"] == "draft" and r["id"] == "CBF-7801"
    assert v["version"] == 1 and v["drafted_by"] == "EMP-3472" and v["brief_id"] == "CBF-7801"
    assert (v["profiles"], v["shown"], v["share_of_all_profiles_percent"], v["source_id"]) == (148, "148", 2.4, "ASR-8005")
    assert v["criteria"]["customer_kind"] == ["installer", "plumber"] and v["criteria"]["newsletter_subscriber"] is True
    assert [x["profiles"] for x in v["by_customer_kind"]] == [69, 79] and v["note"].startswith("Installers and plumbers")
    assert r["message"] == ("Version 1 of the cohort for CBF-7801 is saved as a draft: 148 profiles (customer kind "
                            "installer or plumber; region Northgate; product interest press-fit fittings; subscribed to "
                            "the newsletter). It is a count; nothing is exported and no one is named. Nothing here "
                            "publishes, posts, schedules or sends anything, and nothing changes a budget or a consent "
                            "record. A named person decides.")
    assert not any(word in key for key in keys_in(r) for word in ("people", "person", "contact", "email", "members"))
    again = save(client, brief_id="CBF-7801", customer_kind="installer, plumber", region="Northgate",
                 product_interest="press-fit fittings", newsletter_subscriber="yes")
    assert again["draft"]["version"] == 2 and again["draft"]["profiles"] == 148
    assert save(client, brief_id="CBF-7802", customer_kind="facilities team")["draft"]["version"] == 1
    listed = get(client, "/audience-cohorts")
    assert listed["count"] == 3 and [x["brief_id"] for x in listed["items"]] == ["CBF-7801", "CBF-7801", "CBF-7802"]
    assert listed["sentence"] == "3 cohort drafts saved."
    one = get(client, "/audience-cohorts?brief_id=CBF-7801")
    assert one["count"] == 2 and [x["version"] for x in one["items"]] == [1, 2]
    assert one["sentence"] == "2 cohort drafts saved for CBF-7801."
    assert store.data["mk_audience_segments"] == segments
    changes = client.get("/admin/changes", headers=H).json()
    assert changes["changed"] is True and list(changes["record_sets"]) == ["mk_audience_cohorts"]


def test_a_cohort_under_fifty_or_for_a_brief_not_held_is_refused_and_nothing_is_saved(client):
    r = save(client, 409, brief_id="CBF-7801", customer_kind="specifier", region="Tallowby",
             product_interest="installation services")
    assert r["detail"] == ("The cohort (customer kind specifier; region Tallowby; product interest installation services) "
                           "counts fewer than 50 profiles; it is not given as a number and is not saved (AUD-4). Nothing "
                           "was saved.")
    assert "CBF-7899" in save(client, 404, brief_id="CBF-7899", customer_kind="installer")["detail"]
    assert "CBF-7899" in get(client, "/audience-cohorts?brief_id=CBF-7899", 404)["detail"]
    assert "No customer kind named architect." in save(client, 422, brief_id="CBF-7801", customer_kind="architect")["detail"]
    assert client.post(P + "/audience-cohorts", headers=H, json={"customer_kind": "installer"}).status_code == 422
    assert client.post(P + "/audience-cohorts", headers=H, json={"brief_id": "CBF-7801", "export": True}).status_code == 422
    assert get(client, "/audience-cohorts") == {"demo_data": True, "count": 0, "items": [], "brief_id": None,
                                                "sentence": "No cohort is saved."}
    assert get(client, "/audience-cohorts?brief_id=CBF-7801")["sentence"] == "No cohort is saved for CBF-7801."
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


# ------------------------------------------------------------------ the content trends
def test_the_sections_rising_falling_and_moved_for_two_months_only(client):
    r = get(client, "/content-trends")
    rows = {s["section"]: s for s in r["sections"]}
    assert list(rows) == SECTIONS
    assert {k: (s["sessions_trend"]["label"], s["enquiries_trend"]["label"]) for k, s in rows.items()} == {
        "press-fit fittings": ("rising", "rising"), "valves": ("falling", "falling"),
        "brackets and supports": ("too little to say", "too little to say"),
        "installation services": ("steady", "steady"),
        "maintenance and commissioning": ("too little to say", "too little to say"),
        "guides": ("steady", "too little to say"), "trade account pages": ("steady", "steady")}
    up = rows["press-fit fittings"]
    assert [m["sessions"] for m in up["monthly"]] == [4200, 4150, 4300, 4520, 4810, 5130]
    assert up["sessions_trend"] == {"months_held": 6, "first": 4200, "newest": 5130, "change": 930, "change_percent": 22.1,
                                    "months_moving_the_same_way": 4, "label": "rising",
                                    "why": "It moved up in each of the newest 4 months."}
    assert up["products"] == ["PRD-1701", "PRD-1702"] and up["source_id"] == "ASR-8001"
    down = rows["valves"]["sessions_trend"]
    assert (down["first"], down["newest"], down["change"], down["change_percent"], down["months_moving_the_same_way"],
            down["why"]) == (3900, 2990, -910, -23.3, 4, "It moved down in each of the newest 4 months.")
    two = rows["brackets and supports"]
    assert [m["sessions"] for m in two["monthly"]] == [2600, 2640, 2610, 2590, 2900, 3250]
    assert two["sessions_trend"] == {"months_held": 6, "first": 2600, "newest": 3250, "change": 650, "change_percent": 25.0,
                                     "months_moving_the_same_way": 2, "label": "too little to say",
                                     "why": "It moved up for the newest 2 months only; the newest three months did not "
                                            "all move the same way."}
    assert rows["guides"]["sessions_trend"]["why"] == ("None of the newest three months moved by more than 5% of the "
                                                       "month before.")
    assert r["summary"]["sections_rising"] == ["press-fit fittings"] and r["summary"]["sections_falling"] == ["valves"]
    assert r["summary"]["sections_steady"] == ["installation services", "guides", "trade account pages"]
    assert r["summary"]["sections_too_little_to_say"] == ["brackets and supports", "maintenance and commissioning"]
    assert r["sentence"] == ("7 sections by sessions: rising press-fit fittings; falling valves; steady installation "
                             "services, guides and trade account pages; too little to say brackets and supports and "
                             "maintenance and commissioning. 30 pieces of the content library: views rising CLB-7629; "
                             "views falling none; views and enquiries moving apart CLB-7629. A rise or a fall is stated "
                             "only when it holds over the newest three months or more, and no cause is given (AUD-7).")
    assert not any("cause" in key or "because" in key for key in keys_in(r))
    assert r["cautions"] == [] and r["sections_source"]["source_id"] == "ASR-8001"


def test_a_piece_with_rising_views_and_falling_enquiries(client, store):
    r = get(client, "/content-trends")
    pieces = {p["id"]: p for p in r["pieces"]}
    assert list(pieces) == sorted(store.data["mk_content_library"]) and len(pieces) == 30
    p = pieces["CLB-7629"]
    assert p["monthly"] == store.data["mk_content_library"]["CLB-7629"]["monthly"]
    assert [(m["views"], m["enquiries"]) for m in p["monthly"]] == [(980, 16), (1010, 15), (1060, 15), (1120, 13),
                                                                    (1190, 11), (1270, 9)]
    assert p["views_trend"] == {"months_held": 6, "first": 980, "newest": 1270, "change": 290, "change_percent": 29.6,
                                "months_moving_the_same_way": 5, "label": "rising",
                                "why": "It moved up in each of the newest 5 months."}
    assert p["enquiries_trend"] == {"months_held": 6, "first": 16, "newest": 9, "change": -7, "change_percent": -43.8,
                                    "months_moving_the_same_way": 3, "label": "falling",
                                    "why": "It moved down in each of the newest 3 months."}
    assert p["views_and_enquiries_move_apart"] is True and p["section"] == "maintenance and commissioning"
    assert p["sentence"] == "CLB-7629: views rising (980 to 1,270); enquiries falling (16 to 9)."
    assert r["summary"]["pieces_with_views_and_enquiries_moving_apart"] == ["CLB-7629"]
    assert r["summary"]["pieces_with_views_rising"] == ["CLB-7629"] and r["summary"]["pieces_with_views_falling"] == []
    short = pieces["CLB-7618"]  # three months held: too little to say, though each month rose
    assert [m["views"] for m in short["monthly"]] == [1920, 2376, 2688]
    assert short["views_trend"]["label"] == "too little to say"
    assert short["views_trend"]["why"] == "3 months of figures held; three months of movement cannot be shown."
    none = pieces["CLB-7611"]
    assert none["monthly"] == [] and none["views_trend"]["why"] == "No month of figures is held."
    for x in pieces.values():
        assert x["monthly"] == store.data["mk_content_library"][x["id"]]["monthly"]
    only = get(client, "/content-trends?section=Valves")
    assert [s["section"] for s in only["sections"]] == ["valves"]
    assert [x["id"] for x in only["pieces"]] == ["CLB-7604", "CLB-7611", "CLB-7617"]
    assert get(client, "/content-trends?section=boilers", 422)["detail"] == (
        "No section named boilers. The sections of the website: " + ", ".join(SECTIONS) + ". Nothing was worked out.")


# ------------------------------------------------------------------ the profile of a customer company
def test_an_account_profile_joined_from_every_source(client, store):
    before = {name: str(store.data[name]) for name in ("sl_accounts", "sl_opportunities", "su_tickets", "su_feedback")}
    r = get(client, "/account-profiles/acc-1253")
    parts = {p["source_id"]: p for p in r["sources"]}
    assert list(parts) == ["ASR-8006", "ASR-8001", "ASR-8002", "ASR-8003", "ASR-8004", "ASR-8005"]
    assert {k: p["holds"] for k, p in parts.items()} == {"ASR-8006": True, "ASR-8001": True, "ASR-8002": False,
                                                         "ASR-8003": False, "ASR-8004": True, "ASR-8005": True}
    sales = parts["ASR-8006"]["facts"]
    assert sales["account"] == {"id": "ACC-1253", "name": "Jessop and Wray Builders", "town": "Northgate",
                                "country": "Meridia", "state": "active", "account_owner": "Rollo Fenwick (EMP-3353)",
                                "customer_id_in_the_support_system": "CUS-609"}
    assert [(o["opportunity_id"], o["result"], o["amount"]) for o in sales["opportunities"]] == [
        ("OPP-1543", "open", 18480.0), ("OPP-1566", "won", 20000.0)]
    assert sales["opportunities_won"] == {"deals": 1, "amount": 20000.0}
    assert sales["opportunities_open"] == {"deals": 1, "amount": 18480.0}
    web = parts["ASR-8001"]["facts"]
    assert [m["sessions"] for m in web["sessions_by_month"]] == [14, 22, 31, 18, 12, 9] and web["sessions_total"] == 106
    assert web["sessions_by_month"][-1]["top_sections"] == ["brackets and supports", "trade account pages"]
    assert parts["ASR-8004"]["facts"] == {"recordings_kept": 6}
    cdp = parts["ASR-8005"]["facts"]
    assert (cdp["segment_id"], cdp["segment"], cdp["newsletter_opens_total"]) == (
        "SEG-8101", "Installers with a trade account", 15)
    assert [m["opens"] for m in cdp["newsletter_opens_by_month"]] == [3, 2, 4, 1, 2, 3]
    assert parts["ASR-8005"]["sentence"] == (
        "The customer data platform holds profiles of Jessop and Wray Builders (ACC-1253) in the segment SEG-8101, "
        "Installers with a trade account; how many is not given (AUD-4); the newsletter was opened 15 times from 2026-05 "
        "to 2026-10.")
    assert parts["ASR-8002"]["sentence"] == ("The advertising server counts impressions and clicks, not companies; it "
                                             "holds nothing for a company.")
    assert r["support_system"]["facts"] == {"tickets": [{"id": "TKT-4161", "opened_on": "2026-11-24",
                                                         "category": "delivery", "state": "open"}],
                                            "survey_comments": [], "survey_score_average": None}
    assert r["campaigns"]["facts"] == [{"campaign_id": "CMP-7901", "name": "Heavy wall bracket search advertisements",
                                        "channel": "paid search", "status": "finished", "opportunity_id": "OPP-1566",
                                        "result": "won", "amount": 20000.0}]
    assert r["audience_sources_holding_facts"] == ["web analytics", "the session recording tool",
                                                   "the customer data platform"]
    assert r["audience_sources_holding_nothing"] == [] and r["known_to_the_sales_system_only"] is False
    assert r["cautions"] == []
    assert r["sentence"] == ("Jessop and Wray Builders (ACC-1253): the sales system holds the account and 2 "
                             "opportunities. Facts are also held by: web analytics, the session recording tool and the "
                             "customer data platform. The advertising server and the audience measurement panel hold no "
                             "company. The support system holds 1 ticket and 0 survey comments. 1 campaign link. A "
                             "profile is of a company, never of a person (AUD-6).")
    assert not any(word in key for key in keys_in(r) for word in ("contact", "email", "phone", "person"))
    assert "CON-" not in str(r) and "CNT-" not in str(r)
    assert {name: str(store.data[name]) for name in before} == before


def test_the_profile_reads_the_other_systems_as_they_stand(client, store):
    store.data["sl_opportunities"]["OPP-1543"]["stage"] = "closed lost"
    r = get(client, "/account-profiles/ACC-1253")
    assert r["sources"][0]["facts"]["opportunities_lost"] == {"deals": 1, "amount": 18480.0}
    survey = get(client, "/account-profiles/ACC-1252")
    assert survey["support_system"]["customer_id"] == "CUS-615"
    assert [f["id"] for f in survey["support_system"]["facts"]["survey_comments"]] == [
        "FBK-4803", "FBK-4809", "FBK-4815", "FBK-4821", "FBK-4827", "FBK-4833"]
    assert survey["support_system"]["facts"]["survey_score_average"] == 3.0
    assert len(survey["support_system"]["facts"]["tickets"]) == 3
    assert not any("text" in key for key in keys_in(survey["support_system"]))
    partial = get(client, "/account-profiles/ACC-1261")  # no recording and no newsletter open
    assert partial["audience_sources_holding_nothing"] == ["the session recording tool"]
    assert partial["sources"][4]["sentence"] == "The session recording tool holds nothing for Hollybank Care Estates (ACC-1261)."
    assert partial["sources"][5]["sentence"].endswith("how many is not given (AUD-4); it holds no newsletter open.")
    assert [c["id"] for c in partial["sources"][0]["facts"]["support_cases_noted_by_sales"]] == ["CASE-4510"]


def test_an_account_only_the_sales_system_knows_and_an_account_not_held(client):
    r = get(client, "/account-profiles/ACC-1238")
    assert [p["holds"] for p in r["sources"]] == [True, False, False, False, False, False]
    assert r["known_to_the_sales_system_only"] is True and r["audience_sources_holding_facts"] == []
    assert r["audience_sources_holding_nothing"] == ["web analytics", "the session recording tool",
                                                     "the customer data platform"]
    assert [(o["opportunity_id"], o["result"], o["amount"]) for o in r["sources"][0]["facts"]["opportunities"]] == [
        ("OPP-1503", "open", 9600.0)]
    assert [p["sentence"] for p in r["sources"][1:]] == [
        "Web analytics holds nothing for Fellside Logistics Parks (ACC-1238).",
        "The advertising server counts impressions and clicks, not companies; it holds nothing for a company.",
        "The audience measurement panel counts people in a panel, not companies; it holds nothing for a company.",
        "The session recording tool holds nothing for Fellside Logistics Parks (ACC-1238).",
        "The customer data platform holds nothing for Fellside Logistics Parks (ACC-1238)."]
    assert r["support_system"]["holds"] is False and r["campaigns"]["holds"] is False
    assert r["sentence"] == ("Fellside Logistics Parks (ACC-1238): the sales system holds the account and 1 opportunity. "
                             "No audience source holds anything for it. The advertising server and the audience "
                             "measurement panel hold no company. It is linked to no customer of the support system. No "
                             "campaign is linked. A profile is of a company, never of a person (AUD-6).")
    assert get(client, "/account-profiles/ACC-1999", 404)["detail"] == (
        "No account with id ACC-1999. The sales system holds no account with that id, so there is no company to "
        "profile. Nothing else was looked up and nothing was saved.")


# ------------------------------------------------------------------ the rules, the reads and the operations
def test_the_audience_rules_are_in_the_rules_read(client):
    rules = get(client, "/rules?prefix=AUD")["items"]
    assert [r["id"] for r in rules] == [f"AUD-{n}" for n in range(1, 8)]
    assert "never added together" in rules[1]["text"] and "more than 7 days" in rules[2]["text"]
    assert "worked out by subtraction" in rules[3]["text"]
    assert "smaller than 50 profiles" in rules[3]["text"] and "never a list of people" in rules[4]["text"]
    assert "never of a person" in rules[5]["text"] and "no cause is given" in rules[6]["text"]
    every = [r["id"] for r in get(client, "/rules")["items"]]
    assert len(every) == 131 and every[33:42] == ["CPR-6"] + [f"AUD-{n}" for n in range(1, 8)] + ["PLC-1"]


def test_the_reads_change_nothing(client):
    for path in ("/audience-sources", "/audience-figures?metric=sessions", "/audience-figures?metric=impressions",
                 "/audience-segments", "/audience-segments/SEG-8101", "/audience-cohort-count?customer_kind=merchant",
                 "/audience-cohorts", "/content-trends", "/account-profiles/ACC-1253", "/account-profiles/ACC-1238"):
        get(client, path)
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_the_marketing_system_holds_ninety_four_operations(client):
    doc = client.get(P + "/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    assert len(ops) == 94
    names = ("list_audience_sources", "get_audience_figures", "list_audience_segments", "get_audience_segment",
             "count_audience_cohort", "list_audience_cohorts", "save_audience_cohort", "get_content_trends",
             "get_account_profile")
    assert {n: ops[n]["x-effect"] for n in names} == {**{n: "read" for n in names}, "save_audience_cohort": "draft"}
    for n in names:
        assert len(ops[n]["description"]) > 300, n


def test_advertising_use_is_yes_or_no(client):
    assert get(client, "/audience-segments?advertising_use=maybe", 422)["detail"] == \
        "advertising_use is yes or no, not maybe. Nothing was read."
    assert get(client, "/audience-segments?advertising_use=")["count"] == 10


def test_a_company_with_no_account_owner_has_none(client):
    r = get(client, "/account-profiles/ACC-1221")
    sales = next(s for s in r["sources"] if s["source_id"] == "ASR-8006")
    assert sales["facts"]["account"]["account_owner"] is None
