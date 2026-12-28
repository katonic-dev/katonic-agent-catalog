"""The nineteen saves of the marketing system and the texts they need: a text that shows nothing is refused with the field
named and nothing saved, and a blank author is kept as agent."""
import copy

import pytest

from conftest import H

P = "/marketing"
BLANKS = [" ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "\u2800", " \u200d\u3164 "]
T = "Written for the test."
# path, a body the save takes, the needed texts as the places they stand at in the body
SAVES = [
    ("/content-briefs/CBF-7801/drafts", {"text": T}, [("text",)]),
    ("/research-requests/RRS-7501/reports", {"title": T, "findings": [{"text": T, "sources": []}]},
     [("title",), ("findings", 0, "text")]),
    ("/campaigns/CMP-7901/summaries", {"text": T}, [("text",)]),
    ("/audience-cohorts", {"brief_id": "CBF-7801"}, []),
    ("/draft-assets/DAS-8801/checks", {"verdict": "nothing to correct", "text": T}, [("text",)]),
    ("/campaign-requests/CRQ-8901/briefs", {"key_messages": [T, T], "what_will_be_counted": T, "text": T},
     [("key_messages", 1), ("what_will_be_counted",), ("text",)]),
    ("/launches/LCH-9001/messaging-packs", {"positioning": T, "messages": [{"text": T}]},
     [("positioning",), ("messages", 0, "text")]),
    ("/visibility-reports", {"text": T}, [("text",)]),
    ("/battlecards/BCD-9202/updates", {"summary": T, "sections": [{"section": "prices", "text": T}]},
     [("summary",), ("sections", 0, "text")]),
    ("/paid-media/CMP-7901/reviews", {"text": T}, [("text",)]),
    ("/source-assets/SAS-9701/variant-sets", {"variants": [{"channel": "VSP-2", "text": T}]}, [("variants", 0, "text")]),
    ("/sequence-requests/SQR-9801/sequences", {"emails": [{"day": 0, "subject": T, "body": T}]},
     [("emails", 0, "subject"), ("emails", 0, "body")]),
    ("/search-content-plans", {"text": T}, [("text",)]),
    ("/account-signal-digests", {"text": T}, [("text",)]),
    ("/proposal-requests/RFP-6401/drafts", {"answers": [{"question": 1, "text": T}]}, [("answers", 0, "text")]),
    ("/case-study-requests/CSQ-6602/drafts", {"text": T}, [("text",)]),
    ("/faq-requests/FQR-6001/drafts", {"answers": [{"question_id": "BQN-5901", "text": T}]}, [("answers", 0, "text")]),
    ("/localisation-requests/LOC-5803/drafts", {"text": T}, [("text",)]),
    ("/events/EVN-5603/packs", {"run_of_show": [{"item": T, "minutes": 30}]}, [("run_of_show", 0, "item")]),
]


def with_text(body, place, text):
    out = copy.deepcopy(body)
    at = out
    for step in place[:-1]:
        at = at[step]
    at[place[-1]] = text
    return out


def test_every_save_of_the_marketing_system_is_in_the_list(client):
    paths = client.get(P + "/openapi.json").json()["paths"]
    drafts = [path for path, item in paths.items() if item.get("post", {}).get("x-effect") == "draft"]
    assert len(drafts) == len(SAVES) == 19


@pytest.mark.parametrize("path,body,places", SAVES, ids=[s[0].split("/")[1] for s in SAVES])
def test_a_text_that_shows_nothing_is_refused_and_a_blank_author_is_agent(client, path, body, places):
    for place in places:
        for blank in BLANKS + [""]:
            r = client.post(P + path, headers=H, json=with_text(body, place, blank))
            assert r.status_code == 422 and r.json()["applied"] is False, (place, blank)
            assert "body." + ".".join(str(x) for x in place) in r.json()["detail"], (place, blank)
            assert not blank or "Nothing was saved." in r.json()["detail"]
    assert client.get("/admin/changes", headers=H).json()["changed"] is False
    for author, kept in (("\u3164", "agent"), (" ", "agent"), ("", "agent"), ("EMP-3472", "EMP-3472")):
        r = client.post(P + path, headers=H, json={**body, "drafted_by": author})
        assert r.status_code == 200, r.text
        assert r.json()["draft"]["drafted_by"] == kept


def test_a_blank_part_of_an_event_pack_is_a_part_left_out(client):
    r = client.post(P + "/events/EVN-5603/packs", headers=H, json={"outline": "\u3164", "speaker_brief": T})
    assert r.json()["check"]["parts_held"] == ["speaker_brief"]
    assert "The pack does not hold the outline (EPK-1)." in r.json()["check"]["points"]
