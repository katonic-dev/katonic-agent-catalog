"""Documents and delivery: the next step the delivery rules give, and each change and refusal."""

import pytest

from conftest import H


def get(client, path, status=200):
    r = client.get("/documents" + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post("/documents" + path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


NEXT = {"OUT-9901": ("none", "DR-6"), "OUT-9902": ("none", "DR-6"), "OUT-9903": ("none", "DR-6"), "OUT-9904": ("none", "DR-6"),
        "OUT-9905": ("check_the_address_then_resend", "DR-3"), "OUT-9906": ("none", "DR-6"), "OUT-9907": ("resend_by_post", "DR-1"),
        "OUT-9908": ("resend_for_signature", "DR-5"), "OUT-9909": ("none", "DR-6"), "OUT-9910": ("wait", "DR-5"),
        "OUT-9911": ("refer_to_the_handler", "DR-5"), "OUT-9912": ("resend_by_post", "DR-2"), "OUT-9913": ("wait", "DR-3"),
        "OUT-9914": ("none", "DR-3")}


@pytest.mark.parametrize("doc", sorted(NEXT))
def test_each_document_gives_the_step_the_rules_give(client, doc):
    m = get(client, f"/documents/{doc}")["measured"]
    assert (m["next_step"], m["rule"]) == NEXT[doc]


def test_the_rules_the_list_and_its_filters(client):
    assert [r["rule_id"] for r in get(client, "/rules")["rules"]] == [f"DR-{n}" for n in range(1, 7)]
    assert get(client, "/documents")["total"] == 14 and get(client, "/documents?limit=5")["next_offset"] == 5
    acting = get(client, "/documents?needs_action=true")["items"]
    assert sorted(r["document_id"] for r in acting) == ["OUT-9905", "OUT-9907", "OUT-9908", "OUT-9911", "OUT-9912"]
    assert [r["document_id"] for r in get(client, "/documents?about=DLQ-9306")["items"]] == ["OUT-9905"]
    assert get(client, "/documents?customer_id=CUS-6006")["total"] == 2
    get(client, "/documents/OUT-0000", 404)


def test_an_undelivered_notice_of_cancellation_is_for_the_billing_team(client):
    m = get(client, "/documents/OUT-9905")["measured"]
    assert m["tell_the_billing_team"] is True and m["delivered"] is False and "DR-4" in m["reason"]
    assert get(client, "/documents/OUT-9903")["measured"]["tell_the_billing_team"] is False
    # Billing does not know: its own next step on the delinquency is as it was.
    assert client.get("/billing/delinquencies/DLQ-9306", headers=H).json()["measured"]["next_step"] == "wait_for_the_notice_period"


def test_the_day_counts_are_on_the_limit(client, store):
    docs = store.data["dc_documents"]
    docs["OUT-9913"]["sent_on"] = "2026-11-21"   # 5 days: taken as delivered
    assert get(client, "/documents/OUT-9913")["measured"]["next_step"] == "none"
    docs["OUT-9912"]["sent_on"] = "2026-11-24"   # 2 days: still within the wait
    assert get(client, "/documents/OUT-9912")["measured"]["next_step"] == "wait"
    docs["OUT-9908"]["sent_on"] = "2026-11-12"   # 14 days: still open
    assert get(client, "/documents/OUT-9908")["measured"]["next_step"] == "wait"


def test_a_review_is_a_draft(client, store):
    saved = post(client, "/documents/OUT-9905/reviews", {"finding": "Returned on 20 Nov 2026.", "rule_id": "DR-3",
                                                         "proposal": "check_the_address_then_resend", "tell": "Billing: DLQ-9306."})
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1 and store.data["dc_documents"]["OUT-9905"]["replaced_by"] is None
    assert get(client, "/documents/OUT-9905")["review_drafts_on_file"] == 1 and get(client, "/documents/OUT-9905/drafts")["count"] == 1
    post(client, "/documents/OUT-9905/reviews", {"finding": "x", "proposal": "send it again"}, 422)


def test_sending_again(client):
    by = {"sent_by": "Nell Arkwright"}
    assert "DR-3" in post(client, "/documents/OUT-9905/resend", {"channel": "post", **by}, 409)["detail"]
    done = post(client, "/documents/OUT-9905/resend", {"channel": "post", "address_confirmed_with_the_customer": True, **by})
    assert done["document"]["document_id"] == "OUT-9951" and done["document"]["outcome"] == "sent" and done["tell_the_billing_team"] is True
    assert done["document"]["replaces"] == "OUT-9905" and done["document"]["measured"]["next_step"] == "wait"
    old = get(client, "/documents/OUT-9905")
    assert old["replaced_by"] == "OUT-9951" and old["measured"]["next_step"] == "none"
    post(client, "/documents/OUT-9905/resend", {"channel": "post", "address_confirmed_with_the_customer": True, **by}, 409)
    assert "paperless" in post(client, "/documents/OUT-9907/resend", {"channel": "email", **by}, 409)["detail"]
    assert "give post" in post(client, "/documents/OUT-9912/resend", {"channel": "email", **by}, 409)["detail"]
    post(client, "/documents/OUT-9903/resend", {"channel": "post", **by}, 409)
    post(client, "/documents/OUT-9911/resend", {"channel": "email", **by}, 409)
    signed = post(client, "/documents/OUT-9908/resend", {"channel": "email", **by})["document"]
    assert signed["document_id"] == "OUT-9952" and signed["signature"] == {"asked": True, "status": "sent", "status_on": "2026-11-26"}


def test_recording_an_outcome(client):
    by = {"recorded_by": "Nell Arkwright"}
    post(client, "/documents/OUT-9913/outcome", {"outcome": "bounced", "detail": "x", **by}, 409)
    post(client, "/documents/OUT-9913/outcome", {"outcome": "returned", **by}, 409)
    done = post(client, "/documents/OUT-9913/outcome", {"outcome": "returned", "detail": "Gone away.", **by})
    assert done["document"]["measured"]["next_step"] == "check_the_address_then_resend"
    post(client, "/documents/OUT-9913/outcome", {"outcome": "delivered", **by}, 409)
    assert post(client, "/documents/OUT-9912/outcome", {"outcome": "delivered", **by})["document"]["measured"]["next_step"] == "none"
