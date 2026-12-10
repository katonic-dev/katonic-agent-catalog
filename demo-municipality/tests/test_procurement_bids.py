"""The procurement system, the bids part: each tender as published and the papers of its bids as text, the raw reads,
the evaluators' marks, the timetable and the figures. The papers say what the bids' fields say, so the figures worked out
from facts read off the papers give the scores and ranks the system's own evaluation gives; the five tenders whose right
answer only a reader finds hold the words their right answer turns on; the save refuses a quote that is not in the paper
it cites."""
import re

from municipality_demo import seed_procurement_bids as words
from conftest import H

TENDERS = ["TND-9101", "TND-9102", "TND-9103", "TND-9104", "TND-9105",
           "TND-9131", "TND-9132", "TND-9133", "TND-9134", "TND-9135"]
STAMP = re.compile(r"Received at the procurement office: (\d{1,2} \w+ \d{4} at \d{2}:\d{2})")
OFFER = re.compile(r"(?:for the sum of|the price the buyer fixed,) USD ([\d,]+\.\d{2})")
TOTAL = re.compile(r"Total of the pricing schedule: USD ([\d,]+\.\d{2})")
UNTIL = re.compile(r"open for acceptance until (\d{1,2} \w+ \d{4})")


def get(client, path, status=200):
    r = client.get(f"/procurement{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/procurement{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def facts_of(bid: dict) -> dict:
    """The facts a careful reader takes off a bid's papers: the price each paper states, the validity and the stamp."""
    out = {"bid_id": bid["bid_id"], "prices": []}
    for p in bid["papers"]:
        if p["kind"] == "form of tender":
            out["prices"].append({"paper_id": p["paper_id"], "amount_usd": float(OFFER.search(p["text"]).group(1).replace(",", ""))})
            out["valid_until"] = UNTIL.search(p["text"]).group(1)
            out["received_at"] = STAMP.search(p["text"]).group(1)
        if p["kind"] == "pricing schedule":
            out["prices"].append({"paper_id": p["paper_id"], "amount_usd": float(TOTAL.search(p["text"]).group(1).replace(",", ""))})
    return out


def figures(client, tid):
    pub = get(client, f"/tenders/{tid}/as-published?with_text=true")
    return post(client, f"/tenders/{tid}/figures", {"bids": [facts_of(b) for b in pub["bids"]]})


def test_the_raw_reads_hide_what_the_papers_say(client):
    pub = get(client, "/tenders/TND-9101/as-published")
    assert [b["bid_id"] for b in pub["bids"]] == [f"BID-920{n}" for n in range(1, 9)]
    assert [r["id"] for r in pub["lots"][0]["requirements"]] == ["RQ-9101-1", "RQ-9101-2"]
    assert [c["id"] for c in pub["lots"][1]["award_criteria"]] == ["AC-9101-5", "AC-9101-6", "AC-9101-7"]
    assert "Bids must be received at the procurement office by 20 November 2026 at 12:00." in pub["text"]
    assert "Variant bids are not allowed." in pub["text"]
    bid = pub["bids"][7]
    assert bid["bid_id"] == "BID-9208" and bid["kinds_not_held"] == []
    assert "Signed: ____" in get(client, "/bid-papers/BDP-9208-1")["text"]
    assert all("text" not in p for p in bid["papers"])
    for b in pub["bids"]:
        assert not {"price_usd", "received_at", "valid_until", "marks", "documents_missing", "value"} & set(b)
    assert "Variant bids" not in get(client, "/tenders/TND-9134/as-published")["text"]
    one = get(client, "/bids/BID-9205/papers?with_text=true")
    assert [p["paper_id"] for p in one["papers"]] == [f"BDP-9205-{n}" for n in range(1, 6)]
    assert "20 November 2026 at 12:04" in get(client, "/bid-papers/BDP-9205-1")["text"]
    get(client, "/bid-papers/BDP-9208-6", 404)
    get(client, "/bids/BID-9999/papers", 404)
    marks = get(client, "/tenders/TND-9105/marks")
    assert {"criterion": "functionality", "staff_id": "STF-420", "mark": 7} not in marks["items"][0]["bids"][2]["marks"]
    tt = get(client, "/tenders/TND-9101/timetable")
    assert tt["end"] == "2026-11-20T12:00" and tt["minimum_bid_validity_days"] == 90


def test_the_figures_from_the_papers_are_the_systems_own(client):
    for tid in TENDERS:
        mine = figures(client, tid)
        theirs = get(client, f"/tenders/{tid}/evaluation")["added_by_the_authority"]
        for a, b in zip(mine["lots"], theirs["lots"]):
            if tid == "TND-9132":  # the schedule's words give a second price the fields do not hold
                assert a["bids_with_two_prices"] == ["BID-9245"] and len(a["scenarios"]) == 2
                continue
            assert [s["account"] for s in a["scenarios"]] == [s["account"] for s in b.get("scenarios", [])] or not b.get("scenarios")
            for x, y in zip(a["scenarios"], b.get("scenarios", [])):
                assert [(r["bid_id"], r["weighted_score"], r["rank"]) for r in x["ranking"]] == \
                       [(r["bid_id"], r["weighted_score"], r["rank"]) for r in y["ranking"]], tid
                assert x["ranking_can_be_told"] == y["ranking_can_be_told"], tid
            for x in a["bids"]:
                y = next(z for z in b["bids"] if z["bid_id"] == x["bid_id"])
                assert x["received_after_the_end"] == y["received_after_the_end"]
                assert x["validity_days"] == y["validity_days_from_the_end_of_the_tender_period"]


def test_the_figures_mark_no_rule_and_refuse_what_is_not_of_the_tender(client):
    f = figures(client, "TND-9101")
    late = next(b for b in f["lots"][0]["bids"] if b["bid_id"] == "BID-9205")
    assert late["minutes_after_the_end"] == 4 and late["worked_out"] is False
    low = next(m for m in f["lots"][0]["scenarios"][0]["price_measures"] if m["bid_id"] == "BID-9204")
    assert low["more_than_20_percent_below_the_mean"] is True
    assert f["lots"][1]["fixed_price_usd"] == 96000.0 and f["lots"][1]["scenarios"][0]["price_measures"] == []
    text = str(f).lower()
    assert "'mark'" not in text and "'standing'" not in text and "'findings'" not in text
    post(client, "/tenders/TND-9101/figures", {"bids": [{"bid_id": "BID-9211", "prices": []}]}, 422)
    post(client, "/tenders/TND-9101/figures", {"bids": [{"bid_id": "BID-9201", "prices": [
        {"paper_id": "BDP-9202-1", "amount_usd": 1}]}]}, 422)
    post(client, "/tenders/TND-9101/figures", {"bids": [{"bid_id": "BID-9201", "valid_until": "some day"}]}, 422)
    get(client, "/tenders/TND-9199/as-published", 404)


def test_the_words_of_the_five(client):
    for tid, find in words.READER_FINDS.items():
        pub = get(client, f"/tenders/{tid}/as-published?with_text=true")
        texts = {p["paper_id"]: p["text"] for b in pub["bids"] for p in b["papers"]}
        for paper in ([find["paper"]] if "paper" in find else find["papers"]):
            assert find["quote"] in texts[paper], tid
        ev = get(client, f"/tenders/{tid}/evaluation")["added_by_the_authority"]
        assert all(x["standing"] in ("met", "worked out") for x in ev["findings"]), tid  # the fields are in order
    rq = "Requirement RQ-9131-2, emergency response"
    assert rq not in get(client, "/bid-papers/BDP-9243-3")["text"] and rq in get(client, "/bid-papers/BDP-9241-3")["text"]
    assert "Insured: Harbour Holdings Group plc" in get(client, "/bid-papers/BDP-9248-4")["text"]
    assert words.RIGHT_ANSWERS["TND-9132"]["open"] == {("TE-4", "BID-9245"): "disagree"}


def test_the_save_refuses_a_quote_not_in_its_paper(client):
    row = {"lot_and_bid": "LOT-9133-1 BID-9248", "check": "TE-1 documents", "what_the_records_show": "The insured is "
           "the parent company.", "worked_out": "-", "mark": "not met"}
    good = {"source": "BDP-9248-4", "words": "Insured: Harbour Holdings Group plc"}
    sentence = {"lot": "LOT-9133-1", "part": "rules", "text": "The certificate names another company.",
                "sources": ["BID-9248", "BDP-9248-4", "TE-1", "ROW-1"], "quotes": [good]}
    base = {"rows": [row], "proposal": "for the evaluation committee, flags to settle in moderation", "summary": "s",
            "drafted_by": "test"}
    post(client, "/tenders/TND-9133/evaluation-summaries", {**base, "rows": [{**row, "quotes": [
        {"source": "BDP-9248-4", "words": "Insured: Lumen Kiosk Systems"}]}]}, 422)
    post(client, "/tenders/TND-9133/evaluation-summaries", {**base, "sentences": [{**sentence, "sources": ["ROW-2"]}]}, 422)
    post(client, "/tenders/TND-9133/evaluation-summaries", {**base, "sentences": [{**sentence, "quotes": [
        {"source": "BDP-9201-1", "words": "FORM OF TENDER"}]}]}, 422)
    saved = post(client, "/tenders/TND-9133/evaluation-summaries", {**base, "rows": [{**row, "quotes": [good]}],
                                                                     "sentences": [sentence]})
    assert saved["draft"]["rows"][0]["quotes"] == [good] and saved["draft"]["sentences"][0]["sources"][0] == "BID-9248"
    plain = post(client, "/tenders/TND-9102/evaluation-summaries", {**base, "rows": [row]})
    assert "quotes" not in plain["draft"]["rows"][0] and "sentences" not in plain["draft"]
