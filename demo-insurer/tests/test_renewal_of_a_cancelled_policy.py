"""The renewal of a policy that is cancelled or lapsed: its status and cancellation date are with the expiring terms, the
days and the dates of loss are measured against the last day of cover, the pack says that no renewal is due, and the list
of renewals due leaves it out. The sentences of a policy in force stay word for word.

Checked against the data the service gives at the insurer date 2026-11-26."""
import copy
import json
from datetime import date

from insurer.seed import build_all
from insurer.seed_underwriting import renewal_pack
from conftest import H, TODAY

IN_FORCE_6704 = "The period runs from 31 Dec 2025 to 30 Dec 2026, and ends 34 days after 26 Nov 2026. The premium for the period is USD 600.00."
INSIDE = "Every date of loss on the claims record is inside the period on the policy record."


def get(client, path):
    r = client.get(f"/underwriting{path}", headers=H)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


def cancel(client, effective, method="pro_rata", policy_id="POL-2007"):
    r = client.post(f"/policy/policies/{policy_id}/cancel", headers=H,
                    json={"reason": "insured_request", "source": "insured", "effective_date": effective, "refund_method": method,
                          "cancelled_by": "Isolde Varney"})
    assert r.status_code == 200, r.text[:400]


def rule(pack, rule_id):
    return next(r for r in pack["rules"] if r["rule_id"] == rule_id)


def due(client, within=60):
    return [r["renewal_id"] for r in get(client, f"/renewals?within_days={within}")["items"]]


# ---------------------------------------------------------------- the company as built
def test_no_renewal_of_the_company_as_built_is_on_a_cancelled_or_a_lapsed_policy():
    data = build_all(date.fromisoformat(TODAY))
    for r in data["uw_renewals"].values():
        held = "policies" if r["policy_held_in"] == "policy" else "uw_commercial_policies"
        assert data[held][r["policy_id"]]["status"] == "in_force", r["renewal_id"]
        pack = renewal_pack(r, data, TODAY)
        assert (pack["renewal_is_due"], pack["renewal_note"]) == (True, ""), r["renewal_id"]
        assert not pack["sentence"].startswith("No renewal is due"), r["renewal_id"]
        terms = pack["expiring_terms"]
        assert (terms["policy_status"], terms["cancelled_on"], terms["last_day_of_cover"]) == ("in_force", None, terms["period_end"])


def test_the_sentences_of_a_policy_in_force_stay_word_for_word(client):
    home = get(client, "/renewals/RNW-6704")
    assert home["expiring_terms"]["sentence"] == IN_FORCE_6704
    assert home["expiring_terms"]["days_until_the_period_ends"] == 34
    assert home["sentence"] == "Rules that apply: RN-1, RN-4."
    assert rule(home, "RN-5")["sentence"] == INSIDE
    assert home["claims_of_the_period"][0]["date_of_loss_is_inside_the_period"] is True and home["record_disagreements"] == []
    assert get(client, "/renewals/RNW-6704/figures")["period_sentence"] == IN_FORCE_6704
    clean = get(client, "/renewals/RNW-6701")
    assert clean["sentence"] == "No renewal rule applies. The renewal is ready for the underwriter, who decides the terms."
    assert clean["expiring_terms"]["sentence"].startswith("The period runs from 18 Dec 2025 to 17 Dec 2026, and ends 21 days after 26 Nov 2026. ")
    late = get(client, "/renewals/RNW-6706")     # a date of loss before the period started: its words are unchanged
    assert late["rules_that_apply"] == ["RN-5"] and "before the period started on" in late["record_disagreements"][0]["sentence"]
    where = [c["date_of_loss_against_the_period"] for c in get(client, "/renewals/RNW-6706/figures")["claims"]]
    assert sum("before the period started on" in w for w in where) == 1 and where.count("inside the period") == len(where) - 1
    assert len(due(client)) == 11


# ---------------------------------------------------------------- a cancelled policy
def test_the_pack_of_a_cancelled_policy_gives_the_status_the_last_day_of_cover_and_that_no_renewal_is_due(client):
    cancel(client, "2026-11-20")
    r = get(client, "/renewals/RNW-6704")
    t = r["expiring_terms"]
    assert (t["policy_status"], t["cancelled_on"], t["last_day_of_cover"], t["days_until_the_period_ends"]) == (
        "cancelled", "2026-11-20", "2026-11-19", -7)
    assert (t["period_start"], t["period_end"], t["annual_premium"]) == ("2025-12-31", "2026-12-30", 600.0)
    assert t["sentence"] == ("The period on the schedule runs from 31 Dec 2025 to 30 Dec 2026. The policy was cancelled on 20 Nov 2026: "
                             "Cancelled at the policyholder's request. The last day of cover was 19 Nov 2026, 7 days before "
                             "26 Nov 2026. The premium for the period is USD 600.00.")
    assert r["renewal_is_due"] is False
    assert r["renewal_note"] == ("No renewal is due on POL-2007. The policy was cancelled on 20 Nov 2026: Cancelled at the "
                                 "policyholder's request. Its last day of cover was 19 Nov 2026. An endorsement dated on or after "
                                 "20 Nov 2026 never took effect, so the terms and the premium are those of the last day of cover. "
                                 "The claims and the rules are measured for the record. No terms are to be offered unless the "
                                 "policy is reinstated.")
    assert r["sentence"] == ("No renewal is due on POL-2007: the policy was cancelled on 20 Nov 2026. Rules that apply: RN-4, RN-5. "
                             "Depends on the disagreement: RN-1. The rules are measured for the record.")
    assert "ends 34 days after" not in str(r) and "ready for the underwriter" not in r["sentence"]


def test_a_loss_after_the_last_day_of_cover_is_outside_the_period_and_a_record_disagreement(client):
    cancel(client, "2026-11-20")
    r = get(client, "/renewals/RNW-6704")
    claim = r["claims_of_the_period"][0]
    assert (claim["claim_id"], claim["date_of_loss"], claim["date_of_loss_is_inside_the_period"]) == ("CLM-4007", "2026-11-23", False)
    assert r["record_disagreements"] == [{
        "claim_id": "CLM-4007", "about": "date",
        "claims_record": "Date of loss 23 Nov 2026, booked to POL-2007.",
        "policy_record": "POL-2007 was cancelled on 20 Nov 2026: its last day of cover was 19 Nov 2026.",
        "sentence": "The claims record gives CLM-4007 a date of loss of 23 Nov 2026, 4 days after the last day of cover, 19 Nov 2026: "
                    "the policy was cancelled on 20 Nov 2026 by the policy record. The two records disagree: either the date of "
                    "loss is wrong, or the loss is outside the cover."}]
    rn5 = rule(r, "RN-5")
    assert rn5["applies"] is True and "4 days after the last day of cover, 19 Nov 2026" in rn5["sentence"]
    assert rn5["sentence"].endswith("Show both, choose neither, and ask the claims team.")
    assert r["rules_that_apply"] == ["RN-4", "RN-5"] and r["rules_that_depend_on_the_disagreement"] == ["RN-1"]
    assert r["totals_leaving_out_the_disputed_claims"]["claims"] == 0


def test_the_figures_and_the_reading_of_a_cancelled_policy_follow_the_last_day_of_cover(client):
    cancel(client, "2026-11-20")
    f = get(client, "/renewals/RNW-6704/figures")
    assert (f["policy_status"], f["cancelled_on"], f["last_day_of_cover"], f["days_until_the_period_ends"]) == (
        "cancelled", "2026-11-20", "2026-11-19", -7)
    assert f["claims"][0]["date_of_loss_against_the_period"] == ("4 days after the last day of cover, 19 Nov 2026: the policy was "
                                                                 "cancelled on 20 Nov 2026")
    assert "The last day of cover was 19 Nov 2026" in f["period_sentence"]
    assert f["totals_leaving_out_claims_dated_outside_the_period"]["claims"] == 0
    held = get(client, "/renewals/RNW-6704/as-it-reads")["expiring_terms"]
    assert (held["policy_status"], held["cancelled_on"]) == ("cancelled", "2026-11-20")
    assert "last_day_of_cover" not in held and "sentence" not in held      # as it reads: the record's own fields, nothing worked out


def test_the_list_of_renewals_due_leaves_a_cancelled_policy_out(client):
    assert "RNW-6704" in due(client)
    cancel(client, "2026-11-20")
    assert "RNW-6704" not in due(client) and len(due(client)) == 10
    assert "RNW-6704" not in due(client, 366)
    assert get(client, "/renewals/RNW-6704")["renewal_id"] == "RNW-6704"       # the renewal is still read by its id


def test_a_loss_on_the_last_day_of_cover_is_inside_and_the_day_after_is_not(client):
    cancel(client, "2026-11-24")                         # the last day of cover is 23 Nov 2026, the day of the loss
    r = get(client, "/renewals/RNW-6704")
    assert r["expiring_terms"]["last_day_of_cover"] == "2026-11-23" and r["expiring_terms"]["days_until_the_period_ends"] == -3
    assert r["claims_of_the_period"][0]["date_of_loss_is_inside_the_period"] is True and r["record_disagreements"] == []
    assert rule(r, "RN-5")["sentence"] == ("Every date of loss on the claims record is inside the period on the policy record and "
                                           "on or before the last day of cover, 23 Nov 2026.")
    assert r["renewal_is_due"] is False and r["sentence"].startswith("No renewal is due on POL-2007: ")
    assert "RNW-6704" not in due(client)


def test_a_loss_on_the_cancellation_date_itself_is_outside(client):
    cancel(client, "2026-11-23")
    r = get(client, "/renewals/RNW-6704")
    assert r["claims_of_the_period"][0]["date_of_loss_is_inside_the_period"] is False
    assert "1 day after the last day of cover, 22 Nov 2026" in r["record_disagreements"][0]["sentence"]


def test_a_cancellation_dated_ahead_counts_the_days_to_the_last_day_of_cover(client):
    cancel(client, "2026-12-10")
    r = get(client, "/renewals/RNW-6704")
    t = r["expiring_terms"]
    assert (t["last_day_of_cover"], t["days_until_the_period_ends"]) == ("2026-12-09", 13)
    assert "The last day of cover is 9 Dec 2026, 13 days after 26 Nov 2026." in t["sentence"]
    assert r["claims_of_the_period"][0]["date_of_loss_is_inside_the_period"] is True
    assert r["renewal_is_due"] is False and "RNW-6704" not in due(client)


def test_a_policy_cancelled_from_its_first_day_gave_no_day_of_cover(client):
    cancel(client, "2025-12-31", "flat")
    r = get(client, "/renewals/RNW-6704")
    t = r["expiring_terms"]
    assert (t["policy_status"], t["cancelled_on"], t["last_day_of_cover"]) == ("cancelled", "2025-12-31", None)
    assert "It was cancelled from the first day of the period, so it gave no day of cover." in t["sentence"]
    assert "It gave no day of cover." in r["renewal_note"] and "None" not in json.dumps(r)
    assert r["claims_of_the_period"][0]["date_of_loss_is_inside_the_period"] is False
    assert r["record_disagreements"][0]["policy_record"] == ("POL-2007 was cancelled on 31 Dec 2025, the first day of its period: it "
                                                             "gave no day of cover.")
    where = get(client, "/renewals/RNW-6704/figures")["claims"][0]["date_of_loss_against_the_period"]
    assert where == "after the cancellation on 31 Dec 2025, the first day of the period: the policy gave no day of cover"


def test_a_reinstated_policy_reads_as_in_force_again(client):
    cancel(client, "2026-11-20")
    r = client.post("/policy/policies/POL-2007/reinstate", headers=H, json={"reason": "cancelled_in_error", "reinstated_by": "Isolde Varney"})
    assert r.status_code == 200, r.text[:400]
    back = get(client, "/renewals/RNW-6704")
    assert back["expiring_terms"]["sentence"] == IN_FORCE_6704
    assert (back["renewal_is_due"], back["renewal_note"], back["record_disagreements"]) == (True, "", [])
    assert rule(back, "RN-5")["sentence"] == INSIDE and "RNW-6704" in due(client)


# ---------------------------------------------------------------- the two policies built as not in force
def test_the_policy_built_as_cancelled_and_the_one_built_as_lapsed_would_have_no_renewal_due():
    data = build_all(date.fromisoformat(TODAY))
    before = copy.deepcopy(data)
    renewal = data["uw_renewals"]["RNW-6704"]
    cancelled = renewal_pack({**renewal, "policy_id": "POL-2013"}, data, TODAY)
    t = cancelled["expiring_terms"]
    assert (t["policy_status"], t["cancelled_on"], t["last_day_of_cover"], t["days_until_the_period_ends"]) == (
        "cancelled", "2026-10-17", "2026-10-16", -41)
    assert "The policy was cancelled on 17 Oct 2026: Cancelled for non-payment of the premium. The last day of cover was 16 Oct 2026, " \
           "41 days before 26 Nov 2026." in t["sentence"]
    assert cancelled["renewal_is_due"] is False and cancelled["sentence"].startswith("No renewal is due on POL-2013: the policy was cancelled on 17 Oct 2026.")
    lapsed = renewal_pack({**renewal, "policy_id": "POL-2003"}, data, TODAY)
    t = lapsed["expiring_terms"]
    assert (t["policy_status"], t["cancelled_on"], t["last_day_of_cover"], t["days_until_the_period_ends"]) == (
        "lapsed", None, "2026-11-05", -21)
    assert t["sentence"].startswith("The period ran from ") and "and ended 21 days before 26 Nov 2026. The policy is lapsed: The period " \
                                                                "ended and the policy was not renewed. The premium for the period is" in t["sentence"]
    assert lapsed["renewal_is_due"] is False
    assert lapsed["renewal_note"].startswith("No renewal is due on POL-2003. The policy is lapsed: The period ended and the policy was "
                                             "not renewed. Its last day of cover was 5 Nov 2026.")
    assert lapsed["sentence"].startswith("No renewal is due on POL-2003: the policy is lapsed.")
    assert "ready for the underwriter" not in lapsed["sentence"] + cancelled["sentence"]
    assert data == before                                  # reading a pack writes nothing


def test_the_descriptions_say_what_a_cancelled_policy_gives(client):
    paths = client.get("/underwriting/openapi.json").json()["paths"]
    listed, one = paths["/renewals"]["get"]["description"], paths["/renewals/{renewal_id}"]["get"]["description"]
    assert "cancelled or lapsed is not in the list" in listed
    for word in ("policy_status", "cancelled_on", "last day of cover", "renewal_is_due", "renewal_note"):
        assert word in one, word
    assert "the policy's status, its cancellation date where it is cancelled" in paths["/renewals/{renewal_id}/as-it-reads"]["get"]["description"]
    sums = paths["/renewals/{renewal_id}/figures"]["get"]["description"]
    assert "its last day of cover (for a cancelled policy the day before the cancellation date" in sums
    # a policy cancelled from its first day: what the null and the day count mean is said in both
    assert "For a policy cancelled from its first day there is no last day of cover (null), and the days are counted to the day before the period started." in one
    assert "a policy cancelled from its first day has no last day of cover, null, and the days are counted to the day before the period started" in sums


# ---------------------------------------------------------------- the days, the words and the records no test above reads
def test_a_cover_that_ends_on_the_insurer_date_counts_no_day(client):
    cancel(client, "2026-11-27")                         # the last day of cover is the insurer date
    r = get(client, "/renewals/RNW-6704")
    t = r["expiring_terms"]
    assert (t["last_day_of_cover"], t["days_until_the_period_ends"]) == ("2026-11-26", 0)
    assert t["sentence"] == ("The period on the schedule runs from 31 Dec 2025 to 30 Dec 2026. The policy is cancelled with effect from "
                             "27 Nov 2026: Cancelled at the policyholder's request. The last day of cover is 26 Nov 2026, the insurer "
                             "date. The premium for the period is USD 600.00.")
    assert "Its last day of cover is 26 Nov 2026. " in r["renewal_note"]
    assert r["claims_of_the_period"][0]["date_of_loss_is_inside_the_period"] is True and r["renewal_is_due"] is False


def test_a_cancellation_dated_ahead_is_told_as_coming_and_the_terms_are_those_of_the_insurer_date(client, store):
    """The cover has not ended, so the terms are read on the insurer date as for a policy in force: an endorsement dated
    between the insurer date and the cancellation is not in them yet, and the note does not say it is."""
    as_built = get(client, "/renewals/RNW-6704")["expiring_terms"]
    store.data["policies"]["POL-2007"].setdefault("endorsements", []).append(
        {"endorsement_id": "END-2007-9", "title": "Buildings sum insured", "effective": "2026-12-01",
         "changes": {"buildings_sum_insured": 300000.0}, "text": "The sum insured for buildings is changed."})
    cancel(client, "2026-12-10")
    r = get(client, "/renewals/RNW-6704")
    t = r["expiring_terms"]
    assert (t["policy_status"], t["cancelled_on"], t["last_day_of_cover"], t["days_until_the_period_ends"]) == (
        "cancelled", "2026-12-10", "2026-12-09", 13)
    assert t["sentence"] == ("The period on the schedule runs from 31 Dec 2025 to 30 Dec 2026. The policy is cancelled with effect from "
                             "10 Dec 2026: Cancelled at the policyholder's request. The last day of cover is 9 Dec 2026, 13 days after "
                             "26 Nov 2026. The premium for the period is USD 600.00.")
    assert r["renewal_note"] == ("No renewal is due on POL-2007. The policy is cancelled with effect from 10 Dec 2026: Cancelled at the "
                                 "policyholder's request. Its last day of cover is 9 Dec 2026. An endorsement dated on or after "
                                 "10 Dec 2026 will not take effect. The terms and the premium are those that stand on 26 Nov 2026. The "
                                 "claims and the rules are measured for the record. No terms are to be offered unless the policy is "
                                 "reinstated.")
    assert r["sentence"].startswith("No renewal is due on POL-2007: the policy is cancelled with effect from 10 Dec 2026.")
    assert (t["total_sum_insured"], t["insured_item"], t["annual_premium"]) == (
        as_built["total_sum_insured"], as_built["insured_item"], as_built["annual_premium"])
    assert r["record_disagreements"] == [] and r["claims_of_the_period"][0]["date_of_loss_is_inside_the_period"] is True
    assert "RNW-6704" not in due(client)


def test_a_loss_after_the_cover_of_a_cancellation_dated_ahead_is_told_as_coming_too(client, store):
    """The sentences about a loss after the last day of cover say the cancellation as the period sentence says it: one that
    has not taken effect yet is coming, and the last day of cover is still ahead."""
    cancel(client, "2026-12-10")
    store.data["claims"]["CLM-4007"]["loss_date"] = "2026-12-12"
    r = get(client, "/renewals/RNW-6704")
    assert r["record_disagreements"] == [{
        "claim_id": "CLM-4007", "about": "date",
        "claims_record": "Date of loss 12 Dec 2026, booked to POL-2007.",
        "policy_record": "POL-2007 is cancelled with effect from 10 Dec 2026: its last day of cover is 9 Dec 2026.",
        "sentence": "The claims record gives CLM-4007 a date of loss of 12 Dec 2026, 3 days after the last day of cover, 9 Dec 2026: "
                    "the policy is cancelled with effect from 10 Dec 2026 by the policy record. The two records disagree: either "
                    "the date of loss is wrong, or the loss is outside the cover."}]
    assert "was cancelled" not in r["sentence"] + r["renewal_note"] + r["expiring_terms"]["sentence"] + rule(r, "RN-5")["sentence"]
    f = get(client, "/renewals/RNW-6704/figures")
    assert f["claims"][0]["date_of_loss_against_the_period"] == ("3 days after the last day of cover, 9 Dec 2026: the policy is "
                                                                 "cancelled with effect from 10 Dec 2026")


def test_the_words_of_a_policy_cancelled_from_its_first_day(client):
    cancel(client, "2025-12-31", "flat")
    r = get(client, "/renewals/RNW-6704")
    assert r["renewal_note"] == ("No renewal is due on POL-2007. The policy was cancelled on 31 Dec 2025: Cancelled at the "
                                 "policyholder's request. It gave no day of cover. An endorsement dated on or after 31 Dec 2025 never "
                                 "took effect, so the terms and the premium are those of the start of the period. The claims and the "
                                 "rules are measured for the record. No terms are to be offered unless the policy is reinstated.")
    assert r["record_disagreements"][0]["sentence"] == (
        "The claims record gives CLM-4007 a date of loss of 23 Nov 2026. The policy was cancelled on 31 Dec 2025, the first day of its "
        "period, by the policy record, so it gave no day of cover. The two records disagree: either the date of loss is wrong, or the "
        "loss is outside the cover.")


def test_a_cancellation_from_the_first_day_that_is_dated_ahead_is_told_as_coming(client, store):
    """A policy whose period starts after the insurer date, cancelled from its first day: nothing has taken effect yet,
    so no sentence says the policy was cancelled or gave no day of cover. A loss booked to it is told in the same words."""
    policy = store.data["uw_commercial_policies"]["CPL-6805"]
    policy.update(status="cancelled", cancelled_on="2026-12-01", period_start="2026-12-01", period_end="2027-11-30")
    r = get(client, "/renewals/RNW-6705")
    assert r["expiring_terms"]["last_day_of_cover"] is None
    assert r["expiring_terms"]["sentence"] == (
        "The period on the schedule runs from 1 Dec 2026 to 30 Nov 2027. The policy is cancelled with effect from 1 Dec 2026. It is "
        "cancelled from the first day of the period, so it gives no day of cover. The premium for the period is USD 14,000.00.")
    assert r["renewal_note"] == (
        "No renewal is due on CPL-6805. The policy is cancelled with effect from 1 Dec 2026. It gives no day of cover. An "
        "endorsement dated on or after 1 Dec 2026 will not take effect. The terms and the premium are those that stand on "
        "26 Nov 2026. The claims and the rules are measured for the record. No terms are to be offered unless the policy is "
        "reinstated.")
    assert rule(r, "RN-5")["sentence"] == "No date of loss on the claims record is inside the period, and the policy gives no day of cover."
    policy["claims"].append({"claim_id": "CCL-6990", "date_of_loss": "2026-12-03", "cause": "Escape of water", "status": "open",
                             "paid": 0.0, "outstanding_reserve": 1000.0})
    r = get(client, "/renewals/RNW-6705")
    assert r["record_disagreements"] == [{
        "claim_id": "CCL-6990", "about": "date",
        "claims_record": "Date of loss 3 Dec 2026, booked to CPL-6805.",
        "policy_record": "CPL-6805 is cancelled with effect from 1 Dec 2026, the first day of its period: it gives no day of cover.",
        "sentence": "The claims record gives CCL-6990 a date of loss of 3 Dec 2026. The policy is cancelled with effect from "
                    "1 Dec 2026, the first day of its period, by the policy record, so it gives no day of cover. The two records "
                    "disagree: either the date of loss is wrong, or the loss is outside the cover."}]
    f = get(client, "/renewals/RNW-6705/figures")
    where = next(c for c in f["claims"] if c["claim_id"] == "CCL-6990")["date_of_loss_against_the_period"]
    assert where == "after the cancellation on 1 Dec 2026, the first day of the period: the policy gives no day of cover"
    said = json.dumps(r) + json.dumps(f)
    assert "was cancelled" not in said and "gave no day of cover" not in said


def test_a_period_that_has_not_started_is_told_as_coming(client, store):
    """A policy whose period starts after the insurer date, with a loss dated before that day: the period is told as one
    that starts, in the pack and in the figures, and no sentence says what is reported since it started. Cancelled from
    its first day or in force, it reads the same. A period that has started keeps its words."""
    as_built = get(client, "/renewals/RNW-6704")
    assert as_built["changes_note"] == "No change in the risk is reported since the period started."
    assert rule(as_built, "RN-2")["sentence"] == "No change of the kind occupancy is reported since the period started."
    policy = store.data["uw_commercial_policies"]["CPL-6805"]
    policy.update(status="cancelled", cancelled_on="2026-12-01", period_start="2026-12-01", period_end="2027-11-30")
    policy["claims"].append({"claim_id": "CCL-6990", "date_of_loss": "2026-11-20", "cause": "Escape of water", "status": "open",
                             "paid": 0.0, "outstanding_reserve": 1000.0})
    r = get(client, "/renewals/RNW-6705")
    assert r["record_disagreements"] == [{
        "claim_id": "CCL-6990", "about": "date",
        "claims_record": "Date of loss 20 Nov 2026, booked to CPL-6805.",
        "policy_record": "The period of CPL-6805 starts on 1 Dec 2026.",
        "sentence": "The claims record gives CCL-6990 a date of loss of 20 Nov 2026, 11 days before the period starts on "
                    "1 Dec 2026 by the policy record. The two records disagree: either the date of loss is wrong, or the claim "
                    "does not belong to this period."}]
    assert rule(r, "RN-2")["sentence"] == "No change of the kind occupancy is reported."
    f = get(client, "/renewals/RNW-6705/figures")
    where = next(c for c in f["claims"] if c["claim_id"] == "CCL-6990")["date_of_loss_against_the_period"]
    assert where == "11 days before the period starts on 1 Dec 2026"
    assert "period started" not in json.dumps(r) + json.dumps(f)
    # a policy of the policy system, in force, with no change reported: POL-2007 and its claim CLM-4007 of 23 Nov 2026
    store.data["policies"]["POL-2007"].update(period_start="2026-12-10", period_end="2027-12-09")
    r, f = get(client, "/renewals/RNW-6704"), get(client, "/renewals/RNW-6704/figures")
    assert r["record_disagreements"][0]["policy_record"] == "The period of POL-2007 starts on 10 Dec 2026."
    assert "17 days before the period starts on 10 Dec 2026 by the policy record." in rule(r, "RN-5")["sentence"]
    assert r["changes_note"] == "No change in the risk is reported."
    assert [rule(r, x)["sentence"] for x in ("RN-2", "RN-3")] == ["No change of the kind occupancy is reported.",
                                                                 "No change of the kind protections is reported."]
    assert f["claims"][0]["date_of_loss_against_the_period"] == "17 days before the period starts on 10 Dec 2026"
    assert "period started" not in json.dumps(r) + json.dumps(f)


def test_a_commercial_policy_cancelled_from_its_first_day_with_no_claim_and_no_reason_on_record(client, store):
    policy = store.data["uw_commercial_policies"]["CPL-6805"]      # held in the underwriting system, with no claim
    policy.update(status="cancelled", cancelled_on=policy["period_start"])
    r = get(client, "/renewals/RNW-6705")
    t = r["expiring_terms"]
    assert (t["policy_status"], t["cancelled_on"], t["last_day_of_cover"]) == ("cancelled", "2026-01-06", None)
    assert t["sentence"] == ("The period on the schedule runs from 6 Jan 2026 to 5 Jan 2027. The policy was cancelled on 6 Jan 2026. It was "
                             "cancelled from the first day of the period, so it gave no day of cover. The premium for the period is "
                             "USD 14,000.00.")
    assert rule(r, "RN-5")["applies"] is False
    assert rule(r, "RN-5")["sentence"] == "No date of loss on the claims record is inside the period, and the policy gave no day of cover."
    assert r["sentence"] == ("No renewal is due on CPL-6805: the policy was cancelled on 6 Jan 2026. Rules that apply: RN-3. The rules are "
                             "measured for the record.")
    assert "RNW-6705" not in due(client) and len(due(client)) == 10


def test_a_cancellation_date_is_read_only_on_a_cancelled_policy_and_a_missing_status_is_in_force(client, store):
    before = get(client, "/renewals/RNW-6701")
    policy = store.data["uw_commercial_policies"]["CPL-6801"]
    policy["cancelled_on"] = "2026-06-01"                           # a date left on a policy in force is not a cancellation
    assert get(client, "/renewals/RNW-6701") == before
    del policy["cancelled_on"], policy["status"]                    # a record with no status is a policy in force
    assert get(client, "/renewals/RNW-6701") == before and "RNW-6701" in due(client)
    policy.update(status="cancelled", cancelled_on="2027-03-01")    # a date after the period: the cover ends with the period
    late = get(client, "/renewals/RNW-6701")["expiring_terms"]
    assert (late["last_day_of_cover"], late["days_until_the_period_ends"]) == ("2026-12-17", 21)


def test_the_count_of_renewals_due_follows_the_list(client):
    def counted():
        return client.get("/admin/state", headers=H).json()["counts"]["renewals_due_for_review"]
    assert counted() == len(due(client)) == 11
    cancel(client, "2026-11-20")
    assert counted() == len(due(client)) == 10


def test_a_review_saved_while_no_renewal_is_due_says_so_in_the_figures_it_stores(client):
    review = {"next_step": "refer_to_the_senior_underwriter", "rules_that_apply": ["RN-1", "RN-4"], "summary": "For the record."}

    def saved():
        r = client.post("/underwriting/renewals/RNW-6704/review", headers=H, json=review)
        assert r.status_code == 200, r.text[:400]
        return r.json()["draft"]["figures_worked_out_by_the_system"]
    in_force = saved()
    assert "renewal_is_due" not in in_force and "renewal_note" not in in_force      # stored as it always was
    cancel(client, "2026-11-20")
    figures = saved()
    assert figures["renewal_is_due"] is False
    assert figures["renewal_note"] == get(client, "/renewals/RNW-6704")["renewal_note"]
    assert figures["renewal_note"].startswith("No renewal is due on POL-2007. The policy was cancelled on 20 Nov 2026")
    assert {k: v for k, v in figures.items() if k not in ("renewal_is_due", "renewal_note")}.keys() == in_force.keys()
