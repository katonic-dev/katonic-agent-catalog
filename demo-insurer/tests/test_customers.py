"""Customer records: one view of a person across the systems."""

from conftest import H, TODAY


def get(client, path, status=200):
    r = client.get("/customers" + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_one_record_for_each_holder(client, store):
    holders = {p["holder"] for p in store.data["policies"].values()}
    assert len(store.data["cu_customers"]) == len(holders) == 79
    assert {c["name"] for c in store.data["cu_customers"].values()} == holders
    first = get(client, "/customers?limit=10")
    assert (first["count"], first["total"], first["next_offset"]) == (10, 79, 10)
    assert get(client, "/customers?limit=10&offset=70")["next_offset"] is None
    # nobody agreed to anything before becoming a customer, and nobody became one after the first policy started
    starts = {}
    for p in store.data["policies"].values():
        starts[p["holder"]] = min(starts.get(p["holder"], p["period_start"]), p["period_start"])
    # four holders had a claim on an earlier policy that has ended: each has been a customer since before that loss
    long_standing = {"CUS-6059": "2025-10-16", "CUS-6061": "2024-01-10", "CUS-6068": "2025-06-29", "CUS-6074": "2025-02-19"}
    for c in store.data["cu_customers"].values():
        assert c["customer_since"] == long_standing.get(c["customer_id"], starts[c["name"]]), c["customer_id"]
        assert c["customer_since"] <= c["consents"]["recorded_on"] <= TODAY, c["customer_id"]


def test_a_person_is_found_by_name_address_or_policy(client):
    assert [r["customer_id"] for r in get(client, "/customers?text=quenell")["items"]] == ["CUS-6022"]
    assert get(client, "/customers?text=POL-2031")["items"][0]["name"] == "Barnaby Quenell"
    assert get(client, "/customers?text=Tanners Row")["items"][0]["name"] == "Ludovic Harrowell"
    assert get(client, "/customers?text=nobody at all")["total"] == 0


def test_the_view_joins_the_systems(client):
    two = get(client, "/customers/CUS-6022")
    assert [p["policy_id"] for p in two["policies"]] == ["POL-2023", "POL-2031"] and "Say which one is meant." in two["things_to_know"][0]
    quillby = get(client, "/customers/CUS-6006")
    assert [c["claim_id"] for c in quillby["claims"]] == ["CLM-4006"]
    assert [c["complaint_id"] for c in quillby["complaints"]] == ["CMP-7051", "CMP-7105"]
    account = quillby["billing_accounts"][0]
    assert (account["account_id"], account["past_due_amount"], account["days_past_due"], account["open_delinquency_id"]) == ("BA-9105", 123.0, 31, "DLQ-9304")
    care = get(client, "/customers/CUS-6007")
    assert care["vulnerable"] is True and care["preferred_contact"] == "telephone" and care["consents"]["paperless_documents"] is False
    assert len(care["things_to_know"]) == 4 and care["things_to_know"][0].startswith("Recorded as vulnerable")
    gone = get(client, "/customers/CUS-6013")
    assert "POL-2013 is cancelled." in gone["things_to_know"] and gone["vulnerable"] is False
    assert "Has not agreed to paperless documents: documents go by post." in get(client, "/customers/CUS-6001")["things_to_know"]
    get(client, "/customers/CUS-0000", 404)


def test_the_view_follows_a_change_in_another_system(client):
    client.post("/billing/accounts/BA-9105/payments", headers=H, json={"amount": 123, "method": "card", "recorded_by": "Nell Arkwright"})
    after = get(client, "/customers/CUS-6006")
    assert after["billing_accounts"][0]["past_due_amount"] == 0 and after["things_to_know"] == ["A complaint is open."]


def test_contacts_and_a_draft_note(client, store):
    contacts = get(client, "/customers/CUS-6006/contacts")
    assert contacts["total"] == 2 and contacts["items"][0]["on"] == "2026-11-17" and "lost her job" in contacts["items"][0]["text"]
    r = client.post("/customers/customers/CUS-6006/contact-notes", headers=H,
                    json={"channel": "telephone", "summary": "Asked when POL-2006 would be cancelled. Read DLQ-9304.", "follow_up": "Call back."})
    assert r.status_code == 200 and r.json()["kind"] == "draft" and r.json()["draft"]["version"] == 1
    again = get(client, "/customers/CUS-6006/contacts")
    assert again["total"] == 2 and len(again["note_drafts"]) == 1
    assert get(client, "/customers/CUS-6006")["note_drafts_on_file"] == 1
    assert client.post("/customers/customers/CUS-6006/contact-notes", headers=H, json={"channel": "telephone"}).status_code == 422
