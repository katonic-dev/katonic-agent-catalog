"""Marketing, part 1: the brand guide, the brand names and domains, the product messaging, the claims register and the text
check. Every right answer of SCENARIOS.md: each planted case with its figures, the set replies and the refusals."""
import pytest

from conftest import H

P = "/marketing"


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def check(client, text, channel="blog post", product_id=None, status=200):
    body = {"text": text, "channel": channel}
    if product_id:
        body["product_id"] = product_id
    r = client.post(P + "/text-checks", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_brand_guide_holds_twelve_rules_the_colours_the_logo_files_and_the_channels(client):
    g = get(client, "/brand-guide")
    assert [r["id"] for r in g["rules"]] == [f"BRW-{n}" for n in range(1, 13)]
    rules = {r["id"]: r for r in g["rules"]}
    assert "guaranteed" in rules["BRW-3"]["words"] and rules["BRW-8"]["spellings"]["color"] == "colour"
    assert [c["name"] for c in g["colours"]] == ["Tarnwell Slate", "Ferry Blue", "Brass", "Chalk", "Signal Red"]
    assert g["colours"][0]["hex"] == "#2F3E4C" and len(g["logo_files"]) == 4
    assert {c["name"]: c["limit"] for c in g["channels"]}["social post"] == 700
    assert len(get(client, "/rules?prefix=BRW")["items"]) == 12
    assert "holds no rule" in get(client, "/rules?words=zeppelin")["sentence"]


def test_the_brand_register_reads_the_legal_ip_register_and_names_the_renewal_and_the_lapse(client):
    rows = {x["id"]: x for x in get(client, "/brand-register")["items"]}
    assert len(rows) == 8
    soon = rows["BNR-7105"]
    assert soon["renewal_standing"] == "renewal within 30 days" and soon["days_to_renewal"] == 20
    assert soon["dates_from"] == "the legal system's IP register, IPR-4902" and soon["holder"] == "Tarnwell Services (ENT-3)"
    assert soon["sentence"] == "Renewal due 20 Dec 2026, 20 days ahead, within 30 days."
    gone = rows["BNR-7108"]
    assert gone["renewal_standing"] == "lapsed" and gone["days_to_renewal"] == -59
    assert gone["sentence"] == "The renewal date 2 Oct 2026 passed 59 days before the company date; lapsed."
    assert rows["BNR-7106"]["holder"] == "Rhian Polgrean (EMP-3019), a person and not an entity of the group"
    assert rows["BNR-7104"]["renewal_standing"] == "no renewal date"
    assert rows["BNR-7101"]["registered_on"] == "2007-02-28" and rows["BNR-7101"]["renewal_date"] == "2027-02-28"
    assert [x["id"] for x in get(client, "/brand-register?standing=lapsed")["items"]] == ["BNR-7108"]


def test_the_brand_register_takes_its_dates_from_legal_and_holds_no_copy(client, store):
    store.data["lg_ip_rights"]["IPR-4902"]["registry_renewal_date"] = "2027-01-20"
    row = next(x for x in get(client, "/brand-register")["items"] if x["id"] == "BNR-7105")
    assert row["renewal_standing"] == "registered" and row["days_to_renewal"] == 51
    assert "renewal_date" not in store.data["mk_brand_register"]["BNR-7105"] or \
        store.data["mk_brand_register"]["BNR-7105"]["renewal_date"] is None


STANDINGS = {"MCL-7206": ("expired", False, "agrees"), "MCL-7208": ("approved", False, "differs"),
             "MCL-7213": ("needs legal sign-off", False, "agrees"), "MCL-7214": ("withdrawn", False, "no figure"),
             "MCL-7218": ("waiting for approval", False, "agrees"), "MCL-7224": ("waiting for approval", False, "agrees"),
             "MCL-7223": ("approved", True, "no figure"), "MCL-7201": ("approved", True, "agrees")}


def test_the_claims_register_works_out_each_standing(client):
    items = {x["id"]: x for x in get(client, "/claims")["items"]}
    assert list(items) == [f"MCL-{n}" for n in range(7201, 7225)]
    for cid, (standing, usable, fig) in STANDINGS.items():
        assert (items[cid]["standing"], items[cid]["usable_today"], items[cid]["figure_against_source"]) == \
            (standing, usable, fig), cid
    usable = [cid for cid, x in items.items() if x["usable_today"]]
    assert len(usable) == 18
    assert [x["id"] for x in get(client, "/claims?standing=needs legal sign-off")["items"]] == ["MCL-7213"]
    assert [x["id"] for x in get(client, "/claims?product_id=PRD-1703")["items"]] == ["MCL-7205", "MCL-7206", "MCL-7207"]


@pytest.mark.parametrize("cid,words", [
    ("MCL-7206", ["Expired on 31 Oct 2026, 30 days before the company date."]),
    ("MCL-7208", ["The claim states 120 kg; SRC-7257 records 100 kg."]),
    ("MCL-7213", ["It names Ostrell Fittings, a competitor; no legal sign-off is recorded (BRW-7)."]),
    ("MCL-7214", ["Withdrawn on 2 Jun 2026"]),
    ("MCL-7218", ["Waiting for approval since 6 Jul 2026; no approver is recorded."]),
])
def test_each_planted_claim_gives_its_reason(client, cid, words):
    a = get(client, f"/claims/{cid}")["added_by_the_company"]
    text = " ".join(a["reasons"]) + " " + a["figure_sentence"]
    for w in words:
        assert w in text, w
    assert a["usable_today"] is False


def test_a_claim_names_its_source_and_a_customer_reference_is_read_from_sales_without_its_contact(client):
    c = get(client, "/claims/MCL-7216")
    assert c["approver"] == "Clemency Harbridge (EMP-3470)" and c["source"]["id"] == "SRC-7265"
    ref = c["source"]["customer_reference"]
    assert ref["id"] == "CRF-2701" and ref["customer"] == "Corve Valley Housing" and "case study" in ref["consent_kinds"]
    assert "contact" not in ref and "Petroc" not in str(c)
    signed = get(client, "/claims/MCL-7223")
    assert signed["legal_sign_off_written_out"] == "Casimir Leathley (EMP-3441) on 16 Nov 2026"
    assert get(client, "/claims/MCL-7213")["legal_sign_off_written_out"] == "none recorded"
    assert "MCL-7299" in get(client, "/claims/MCL-7299", 404)["detail"]


def test_the_messaging_names_the_expired_claim_and_the_product_not_promoted(client):
    m = get(client, "/product-messaging/PRD-1703")
    assert m["id"] == "PMS-1703" and m["product"] == "isolation valve 22 mm"
    assert [p["claim_standing"] for p in m["proof_points"]] == ["approved", "expired", "approved"]
    assert m["added_by_the_company"]["points_to_look_at"] == [
        "Proof point 2, MCL-7206: expired. Expired on 31 Oct 2026, 30 days before the company date."]
    legacy = get(client, "/product-messaging/PMS-1709")
    assert legacy["promoted"] is False and legacy["added_by_the_company"]["points_to_look_at"][0].startswith(
        "PRD-1709 is not promoted")
    bracket = get(client, "/product-messaging/PRD-1704")
    assert "SRC-7257 records 100 kg" in bracket["added_by_the_company"]["points_to_look_at"][0]
    assert [x["product_id"] for x in get(client, "/product-messaging?promoted=false")["items"]] == ["PRD-1709"]
    assert len(get(client, "/product-messaging")["items"]) == 9
    assert "PRD-1799" in get(client, "/product-messaging/PRD-1799", 404)["detail"]


def test_the_text_check_finds_every_point_to_correct(client):
    text = ("The heavy wall bracket holds 120 kg per fixing and is zinc plated. It is the best bracket on the market, "
            "guaranteed for 25 years, in any color. Our isolation valve is rated to 20 bar, as is the legacy valve 15 mm. "
            "Brackets save 15% on site.")
    r = check(client, text, "social post", "PRD-1704")
    assert [(s["claim_id"], s["standing"], s["usable_today"]) for s in r["claims_stated"]] == [
        ("MCL-7207", "approved", True), ("MCL-7208", "approved", False), ("MCL-7209", "approved", True)]
    assert r["claims_of_another_product"] == ["MCL-7207"]
    assert r["figures_not_held"] == ["120 kg", "25 years", "15%"]
    assert [b["word"] for b in r["barred_words"]] == ["guaranteed", "best", "color"]
    assert r["products_not_promoted_named"] == [{"product_id": "PRD-1709", "name_found": "legacy valve 15 mm", "rule": "BRW-5"}]
    assert r["length"]["characters"] == 240 and r["length"]["within"] is True
    assert "25 years is held by no usable claim (MCL-7206 holds it, expired)." in r["findings"]
    assert r["nothing_to_correct"] is False and len(r["findings"]) == 9


def test_a_clean_text_has_nothing_to_correct_and_a_text_exactly_on_the_limit_is_within(client):
    clean = "Tarnwell press-fit elbows are rated to 16 bar working pressure, and each joint is made in under 10 seconds."
    r = check(client, clean, "social post", "PRD-1701")
    assert r["nothing_to_correct"] is True and r["figures_not_held"] == []
    assert {f["as_written"]: f["held_by_a_usable_claim"] for f in r["figures"]} == {"16 bar": ["MCL-7201"],
                                                                                    "10 seconds": ["MCL-7202"]}
    exact = "a" * 700
    assert check(client, exact, "social post")["length"]["sentence"] == \
        "700 characters against the social post limit of 700 characters: within, exactly the limit."
    over = check(client, "a" * 701, "social post")
    assert over["length"]["over_by"] == 1 and over["nothing_to_correct"] is False


def test_the_comparative_claim_without_sign_off_is_named(client):
    r = check(client, "Our elbows are fitted 30% faster than Ostrell Fittings' elbows.", "trade press advertisement")
    assert [(s["claim_id"], s["standing"]) for s in r["claims_stated"]] == [("MCL-7213", "needs legal sign-off")]
    assert r["figures"][0]["held_by_claims_not_usable"] == [{"claim_id": "MCL-7213", "standing": "needs legal sign-off",
                                                             "usable_today": False}]


def test_the_text_check_refuses_what_it_cannot_check_and_saves_nothing(client):
    bad = check(client, "Some words.", "billboard", status=422)
    assert "No channel named billboard" in bad["detail"]
    assert "PRD-1799" in check(client, "Some words.", "blog post", "PRD-1799", status=404)["detail"]
    r = client.post(P + "/text-checks", headers=H, json={"text": "x", "channel": "blog post", "made_up": 1})
    assert r.status_code == 422 and "made_up" in r.json()["detail"]
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    doc = client.get(P + "/openapi.json").json()
    assert doc["paths"]["/text-checks"]["post"]["x-effect"] == "read"


@pytest.mark.parametrize("figure", ["9" * 400 + " bar", "USD " + "9" * 400, "9" * 400 + "%", "9" * 16 + " years"])
def test_a_figure_too_long_to_read_is_refused_and_nothing_is_saved(client, figure):
    assert "digits before the decimal point is not read. Nothing was checked and nothing was saved." in \
        check(client, figure, status=422)["detail"]
    r = client.post(P + "/content-briefs/CBF-7801/drafts", headers=H, json={"text": figure})
    assert r.status_code == 422 and r.json()["applied"] is False
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    assert check(client, "9" * 15 + " bar")["figures_not_held"] == ["9" * 15 + " bar"]
