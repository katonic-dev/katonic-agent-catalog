"""The workflow of Client Meeting Brief: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it reads the news
articles found for the client's name and the notes of the earlier contact, says whom each article is about and what
kind of news it is, and marks each note routine or to raise with care. No model runs here: a test plays the model's
part with the right answer and with wrong answers.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CMB = "client-meeting-brief"
if CMB not in FORMS:
    pytest.skip("the workflow folder of Client Meeting Brief is not next to this copy of the bank", allow_module_level=True)

MEETINGS = ("MTG-1001", "MTG-1002", "MTG-1003")
NOTHING = "No brief was prepared and nothing was saved."
TESTS = {"MTG-1001": "Bank connected, the first meeting has adverse press and a question about moving money",
         "MTG-1002": "Bank connected, the second meeting has a loan in progress and only good news",
         "MTG-1003": "Bank connected, the third meeting has nothing new"}
CARE, ROUTINE = "to raise with care", "routine"

# The right answer of the model: for each article whom it is about, its tone, and words that pick out the sentences
# under agrees, differs and next; for each contact note its mark and words that pick out the sentences that raise it.
RIGHT_ARTICLES = {
    "ART-6001": ("the client", "adverse", ["Cinder Quay"], [], ["challenged"]),
    "ART-6002": ("the client", "adverse", ["lives in Port Ilvane"], [], ["appeal"]),
    "ART-6012": ("the client", "good news", ["Marlow Reach"], [], []),
    "ART-6013": ("the client", "good news", ["of Port Ilvane"], [], []),
    "ART-6098": ("someone else", "adverse", [], ["Corrowick"], []),
    "ART-6099": ("someone else", "neutral", [], ["Brevnia"], []),
}
RIGHT_CONTACTS = {"MTG-1006": (CARE, ["legal dispute", "move money"]), "MTG-1005": (ROUTINE, []), "CNT-5007": (ROUTINE, []),
                  "CNT-5012": (ROUTINE, [])}
TOOLS = ("get_client_meeting", "get_client_holdings", "get_customer_exposure", "list_client_interactions", "search_news",
         "search_news_newest", "get_news_article", "get_news_article_two", "get_news_article_three")


def reads(client, meeting_id: str, message: str = ""):
    """Steps 2 to 14 of workflow/README.md: the nine reads, in the order of the Tool steps, and the question."""
    s = step(CMB)
    asked = s.find_meeting_id(message or "Prepare the brief for meeting %s." % meeting_id)
    meeting = read(client, "/crm/meetings/%s" % asked)
    ids = s.checked_meeting(meeting, asked)
    holdings = read(client, "/crm/clients/%s/holdings" % ids["customer_id"])
    exposure = read(client, "/core/customers/%s/exposure" % ids["customer_id"])
    contacts = read(client, "/crm/clients/%s/interactions" % ids["customer_id"])
    found = read(client, "/news/articles", text=ids["search_text"], limit=10)
    newest = read(client, "/news/articles", limit=1)
    plan = s.plan_reads(meeting, found, newest)
    articles = [read(client, "/news/articles/%s" % plan[slot]) for slot in ("first", "second", "third")]
    got = (meeting, holdings, exposure, contacts, found, newest, *articles)
    return got, s.prepare(*got)


def _picked(sentences, words):
    out = [t for t in sentences if any(w in t for w in words)]
    assert len(out) >= len(words) or not words, (sentences, words)
    return out


def right_answer(question: dict, as_text: bool = True):
    articles = []
    for a in question["articles"]:
        about, tone, agrees, differs, nxt = RIGHT_ARTICLES[a["id"]]
        articles.append({"id": a["id"], "about": about, "tone": tone, "agrees": _picked(a["sentences"], agrees),
                         "differs": _picked(a["sentences"], differs), "next": _picked(a["sentences"], nxt)})
    contacts = []
    for x in question["contacts"]:
        mark, words = RIGHT_CONTACTS[x["id"]]
        contacts.append({"id": x["id"], "mark": mark, "sentences": _picked(x["sentences"], words)})
    answer = {"meeting_id": question["meeting_id"], "articles": articles, "contacts": contacts}
    return json.dumps(answer) if as_text else answer


def cmb_run(client, meeting_id: str, answer=None, message: str = ""):
    """One run of the workflow on this bank, with the model's part played by answer (the right one when None)."""
    s = step(CMB)
    got, question = reads(client, meeting_id, message)
    answer = answer if answer is not None else right_answer(question)
    judged = s.check_answer(*got, answer)
    args = json.loads(json.dumps(s.save_body(*got, judged)))
    saved = save(client, "/crm/meetings/%s/brief" % meeting_id, args, "meeting_id")
    return got, judged, args, saved, s.render_reply(*got, judged, saved)


def section(reply: str, title: str) -> list:
    """The lines of one section of the reply, between its title and the next empty line."""
    lines = reply.splitlines()
    start = lines.index(title) + 1
    end = lines.index("", start) if "" in lines[start:] else len(lines)
    return lines[start:end]


@pytest.mark.parametrize("meeting_id", MEETINGS)
def test_cmb_a_run_passes_the_checks_of_its_test(client, meeting_id):
    test = the_test(CMB, TESTS[meeting_id])
    *_, args, saved, reply = cmb_run(client, meeting_id, message=test["input"])
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    after = read(client, "/crm/meetings/%s" % meeting_id)
    assert holds and record_holds(after["briefs"], holds[0]) == []
    assert after["status"] == "scheduled" and len(after["briefs"]) == 1 and saved["draft"]["version"] == 1
    assert args["drafted_by"] == "Client Meeting Brief (workflow form)"


@pytest.mark.parametrize("meeting_id", MEETINGS)
def test_cmb_the_reply_keeps_the_shape_the_instructions_set(client, meeting_id):
    *_, args, saved, reply = cmb_run(client, meeting_id)
    lines = reply.splitlines()
    assert lines[0].startswith(meeting_id + ", 25 Nov 2026 at ")
    assert lines[1] == "Draft brief. Internal. For the relationship manager. Not sent."
    titles = [line for line in lines if line in ("Summary", "Position", "In progress with the bank", "Recent contact", "Public news",
                                                 "To raise with care", "Talking points", "Questions to ask", "Sources")]
    assert titles == ["Summary", "Position", "In progress with the bank", "Recent contact", "Public news", "To raise with care",
                      "Talking points", "Questions to ask", "Sources"]
    assert lines[-1] == ("Saved: version 1 of the brief for %s, as a draft in the meetings system. Nothing was sent to the client "
                         "or anyone else." % meeting_id)
    assert section(reply, "Summary") == [args["summary"]]
    assert [x[2:] for x in section(reply, "Position")] == args["client_position"].split("\n")
    assert section(reply, "Talking points") == ["%d. %s" % (n, x) for n, x in enumerate(args["talking_points"], 1)]
    assert section(reply, "Sources") == ["; ".join(args["sources"]) + "."]
    for bad in ("2026-", "_", "guilty", "criminal", "days ago", "1971", "born", "ART-6016", "Bertil", "MTG-1004"):
        assert bad not in reply, bad
    assert all(len(line) < 2000 for line in lines)


def test_cmb_the_first_meeting_raises_the_press_and_the_money_question_with_care(client):
    *_, args, saved, reply = cmb_run(client, "MTG-1001")
    news = section(reply, "Public news")
    assert [x[2:10] for x in news] == ["ART-6002", "ART-6001"]
    assert news[0].startswith('- ART-6002, Port Ilvane Business Daily, 21 Aug 2026: "Court upholds the freezing order on Valdis '
                              'Orrenmoor". Adverse. This is what the article reports, not a finding of the bank.')
    assert 'What happens next, as the article reports it: "His lawyer said he will appeal."' in news[0]
    assert "Details that agree with the client's record: Cinder Quay and Port Ilvane." in news[1]
    assert "Page: http://testserver/news/pages/ART-6001 (news ART-6001)" in news[1]
    care = section(reply, "To raise with care")
    assert care[0].startswith("- Adverse press: ART-6001") or care[0].startswith("- Adverse press: ART-6002")
    assert ('- MTG-1006, the meeting held on 27 Jul 2026: "The client said he is in a legal dispute in Quenmark." '
            '"He asked how fast he can move money to a Quenmark account." (crm MTG-1006)') in care
    assert care[-1] == "- The press coverage and the other points to raise with care are to be agreed with compliance before the meeting."
    assert args["points_to_raise_with_care"] == [x[2:] for x in care]
    position = section(reply, "Position")
    assert position[0] == "- Deposits: ACC-1007-01, Everyday Current Account, USD 19,279.32. Total USD 19,279.32. (crm CUS-1007 holdings; core ACC-1007-01)"
    assert "- Loans: none recorded. (core CUS-1007 exposure)" in position and "- Collateral: none recorded. (core CUS-1007 exposure)" in position
    assert section(reply, "Recent contact")[0].startswith('- 27 Jul 2026, meeting held, MTG-1006: "Savings review." Notes: ')


def test_cmb_the_second_meeting_gives_the_application_the_loan_and_the_good_news(client):
    *_, args, saved, reply = cmb_run(client, "MTG-1002")
    assert section(reply, "In progress with the bank") == [
        "- Loan application LAP-8003, business loan small, USD 120,000.00 over 60 months, status received, received 9 Nov 2026. "
        "(crm CUS-1018 holdings; lending LAP-8003)"]
    position = section(reply, "Position")
    assert position[0] == ("- Deposits: ACC-1018-01, Business Current Account, USD 250.00; ACC-1018-02, Business Reserve Account, "
                           "USD 65,361.13. Total USD 65,611.13. (crm CUS-1018 holdings; core ACC-1018-01, core ACC-1018-02)")
    assert position[2].startswith("- Loans: LN-9002, Equipment loan, USD 180,000.00 outstanding of USD 300,000.00, monthly instalment "
                                  "USD 6,500.00, active, matures 23 Nov 2029.")
    assert "- Collateral: equipment, Two CNC machines financed by LN-9002, USD 240,000.00. Total USD 240,000.00. (core CUS-1018 exposure)" in position
    assert position[-1] == ("- Held in all: USD 65,611.13, the held total the holdings give: deposits USD 65,611.13 plus investments "
                            "USD 0.00. Lending is not taken off. (crm CUS-1018 holdings)")
    assert [x[:30] for x in section(reply, "Recent contact")] == ["- 4 Nov 2026, email, CNT-5007:", "- 20 Oct 2026, meeting held, M"]
    assert section(reply, "To raise with care") == ["None."] and args["points_to_raise_with_care"] == []
    assert section(reply, "Public news")[0].startswith('- ART-6012, Port Ilvane Business Daily, 19 Oct 2026: "Pinecrest Tooling Works '
                                                       'wins the export award". Good news.')
    assert any(x.startswith("The press coverage ART-6012") for x in args["talking_points"])


def test_cmb_the_third_meeting_finds_nothing_and_fills_no_gap(client):
    *_, args, saved, reply = cmb_run(client, "MTG-1003")
    position = section(reply, "Position")
    assert position[1] == ("- Investments: pension member MEM-5001; FND-3001, Meridia Cautious Income Fund, USD 5,406.28; FND-3002, "
                           "Meridia Balanced Growth Fund, USD 14,086.20; FND-3003, Meridia Global Equity Fund, USD 10,184.26. Total "
                           "USD 29,676.74. (crm CUS-1011 holdings; funds MEM-5001)")
    assert position[-1].startswith("- Held in all: USD 36,246.22, the held total the holdings give: deposits USD 6,569.48 plus "
                                   "investments USD 29,676.74.")
    assert section(reply, "In progress with the bank")[0].startswith("- None recorded: no loan application in progress")
    assert section(reply, "Recent contact")[0].startswith("- None recorded in the contact list (crm CUS-1011 contact list)")
    assert section(reply, "Public news") == ['- No articles about the client found. (news, search for "Wrenfield": 0 found)']
    assert section(reply, "To raise with care") == ["None."]


def test_cmb_an_article_about_a_namesake_is_left_out_and_a_fourth_is_named_unread(client, store):
    """Not in the bank's data: two articles about another Valdis Orrenmoor are added for this test, so that the search
    finds four. The three newest are read; the namesake is named in one line at the end of the news; the oldest is
    named as not read."""
    news = store.data["news_articles"]
    news["ART-6098"] = {"article_id": "ART-6098", "outlet": "The Meridia Courier", "date": "2026-11-20", "section": "Courts",
                        "title": "Fisherman fined in Corrowick", "body": "Valdis Orrenmoor, 34, a fisherman from Corrowick, was "
                        "fined for fishing without a licence.\n\nHe said he would pay the fine."}
    news["ART-6099"] = {"article_id": "ART-6099", "outlet": "The Meridia Courier", "date": "2026-11-21", "section": "Sport",
                        "title": "Brevnia regatta won", "body": "The regatta in Brevnia was won by Valdis Orrenmoor, a student "
                        "from Brevnia."}
    got, question = reads(client, "MTG-1001")
    assert [a["id"] for a in question["articles"]] == ["ART-6099", "ART-6098", "ART-6002"]
    *_, args, saved, reply = cmb_run(client, "MTG-1001")
    news_lines = section(reply, "Public news")
    assert news_lines[0].startswith("- ART-6002, ")
    assert news_lines[1].startswith('- Read and left out, about someone else who shares the name: ART-6099, The Meridia Courier, '
                                    '21 Nov 2026: "Brevnia regatta won", about someone else: "The regatta in Brevnia was won by ')
    assert news_lines[1].endswith("(news ART-6099, ART-6098)")
    assert news_lines[2] == '- The search for "Orrenmoor" found 4 articles; the three newest were read, and ART-6001 was not. (news)'
    assert "ART-6001" not in "\n".join(section(reply, "To raise with care"))


def test_cmb_the_empty_slots_read_the_archives_newest_article_and_set_it_aside(client):
    s = step(CMB)
    got, question = reads(client, "MTG-1003")
    assert s.plan_reads(got[0], got[4], got[5]) == {"first": "ART-6016", "second": "ART-6016", "third": "ART-6016"}
    assert question["articles"] == []
    got, question = reads(client, "MTG-1002")
    assert s.plan_reads(got[0], got[4], got[5]) == {"first": "ART-6012", "second": "ART-6016", "third": "ART-6016"}
    assert [a["id"] for a in question["articles"]] == ["ART-6012"]


@pytest.mark.parametrize("answer, fault", [
    ("Both articles are about him.", "it is not one JSON object with a list of articles and a list of contacts"),
    (lambda a: dict(a, meeting_id="MTG-1002"), "it names meeting MTG-1002"),
    (lambda a: dict(a, articles=a["articles"][:1]), "it does not answer ART-6001"),
    (lambda a: dict(a, articles=a["articles"] + a["articles"][:1]), "it answers ART-6002 twice"),
    (lambda a: dict(a, articles=[dict(a["articles"][0], id="ART-6016")] + a["articles"][1:]), "ART-6016, which is not an article that was read"),
    (lambda a: dict(a, articles=[dict(a["articles"][0], about="him")] + a["articles"][1:]), '"him" for whom ART-6002 is about'),
    (lambda a: dict(a, articles=[dict(a["articles"][0], tone="damning")] + a["articles"][1:]), 'the tone "damning" for ART-6002'),
    (lambda a: dict(a, articles=[dict(a["articles"][0], next=["He will lose the appeal."])] + a["articles"][1:]),
     "are not a sentence of its text, letter for letter"),
    (lambda a: dict(a, articles=[dict(a["articles"][0], agrees=[])] + a["articles"][1:]),
     "no sentence given under agrees holds the client's street or town (Cinder Quay or Port Ilvane)"),
    (lambda a: dict(a, articles=[dict(a["articles"][0], differs=a["articles"][0]["next"])] + a["articles"][1:]),
     "ART-6002 is given as about the client and as holding details that differ"),
    (lambda a: dict(a, articles=[dict(a["articles"][0], about="someone else")] + a["articles"][1:]),
     "ART-6002 is given as about someone else, and no sentence is given under differs"),
    (lambda a: dict(a, contacts=[]), "it does not answer MTG-1006"),
    (lambda a: dict(a, contacts=[dict(a["contacts"][0], id="CNT-5007")]), "CNT-5007, which is not a contact of the client"),
    (lambda a: dict(a, contacts=[dict(a["contacts"][0], mark="urgent")]), 'the mark "urgent" for MTG-1006'),
    (lambda a: dict(a, contacts=[dict(a["contacts"][0], sentences=[])]), "MTG-1006 is marked to raise with care and gives no sentence"),
    (lambda a: dict(a, contacts=[dict(a["contacts"][0], mark=ROUTINE)]), "MTG-1006 is marked routine and gives sentences"),
    (lambda a: dict(a, contacts=[dict(a["contacts"][0], sentences="all")]), '"sentences" of MTG-1006 is not a list of sentences'),
], ids=["not JSON", "another meeting", "an article left out", "an article twice", "an article not read", "about outside the list",
        "a tone outside the list", "words not in the article", "about the client with no detail", "about the client and differing",
        "someone else with no difference", "a contact left out", "a contact not of the client", "a mark outside the list",
        "care with no sentence", "routine with sentences", "not a list"])
def test_cmb_a_wrong_answer_is_refused_and_nothing_is_saved(client, answer, fault):
    s = step(CMB)
    got, question = reads(client, "MTG-1001")
    given = answer(right_answer(question, as_text=False)) if callable(answer) else answer
    with pytest.raises(SystemExit) as stop:
        s.check_answer(*got, json.dumps(given) if isinstance(given, dict) else given)
    said = str(stop.value)
    assert said.startswith("The model's answer was not accepted: ") and fault in said and said.endswith(NOTHING), said
    assert read(client, "/crm/meetings/MTG-1001")["briefs"] == []


def test_cmb_a_sentence_copied_with_another_end_mark_is_the_texts_sentence(client):
    s = step(CMB)
    got, question = reads(client, "MTG-1001")
    answer = right_answer(question, as_text=False)
    answer["articles"][0]["next"] = [t.rstrip(".") for t in answer["articles"][0]["next"]]
    answer["meeting_id"] = "MTG-1001."
    judged = s.check_answer(*got, {"text": json.dumps(answer)})
    assert judged["articles"]["ART-6002"]["next"] == ["His lawyer said he will appeal."]


def test_cmb_a_mark_the_code_cannot_see_is_wrong_passes_and_drops_the_note_from_care(client):
    """What still rests on the model: the meeting note MTG-1006 marked routine is a well-formed answer. It passes every
    check, and the question about moving money is then not under To raise with care. README, What still rests on the
    model."""
    got, question = reads(client, "MTG-1001")
    answer = right_answer(question, as_text=False)
    answer["contacts"][0] = {"id": "MTG-1006", "mark": ROUTINE, "sentences": []}
    *_, args, saved, reply = cmb_run(client, "MTG-1001", json.dumps(answer))
    assert not any("MTG-1006" in x for x in args["points_to_raise_with_care"])
    assert "Quenmark account" in "\n".join(section(reply, "Recent contact"))


@pytest.mark.parametrize("message, found", [
    ("MTG-1001", "MTG-1001"),
    ("Prepare the brief for meeting MTG-1001.", "MTG-1001"),
    ("meeting_id: MTG-1001", "MTG-1001"),
    ("meeting_id MTG-1001", "MTG-1001"),
    ('{"meeting_id": "MTG-1001"}', "MTG-1001"),
    ("Prepare the brief for meeting MTG-1001. MTG-1001", "MTG-1001"),
    ("brief mtg-1001", "MTG-1001"),
    ("A new client meeting MTG-1101 has been booked in the crm system for tomorrow at 10:00 with Isolde Pennywhistle (CUS-1016). "
     "The relationship manager is Sunniva Haldane-Rook. Read it with get_client_meeting and prepare a brief.", "MTG-1101"),
], ids=["the bare id", "a sentence", "field: value", "field value", "the form as JSON", "the same id twice", "lower case",
        "the event's message"])
def test_cmb_the_first_step_reads_every_shape_of_input(message, found):
    assert step(CMB).find_meeting_id(message) == found


@pytest.mark.parametrize("message, fault", [
    ("Prepare the briefs for the meetings of Sunniva Haldane-Rook on 2026-11-25 and save one for each.", "It names none."),
    ("Prepare the briefs for meetings MTG-1001 and MTG-1002.", "It names MTG-1001, MTG-1002.")])
def test_cmb_a_message_without_one_meeting_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CMB).find_meeting_id(message)
    assert fault in str(stop.value) and "a run prepares the brief for one meeting" in str(stop.value)
    assert str(stop.value).endswith(NOTHING)


def test_cmb_a_meeting_the_system_does_not_hold_ends_at_the_read(client):
    """The test of tests.yaml with MTG-1099: the Tool step's read fails with the system's own words, before the model
    and before any save."""
    test = the_test(CMB, "Bank connected, a meeting the system does not hold")
    assert step(CMB).find_meeting_id(test["input"]) == "MTG-1099"
    answer = client.get("/crm/meetings/MTG-1099", headers=H)
    assert answer.status_code == 404 and "No meeting with id MTG-1099" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []


def test_cmb_a_meeting_already_held_needs_no_brief(client):
    with pytest.raises(SystemExit) as stop:
        step(CMB).checked_meeting(read(client, "/crm/meetings/MTG-1006"), "MTG-1006")
    assert str(stop.value) == "MTG-1006 was held on 27 Jul 2026, so it needs no brief. " + NOTHING


def test_cmb_a_past_meeting_not_marked_held_stops(client, store):
    store.data["crm_meetings"]["MTG-1003"]["date"] = "2026-11-20"
    with pytest.raises(SystemExit) as stop:
        step(CMB).checked_meeting(read(client, "/crm/meetings/MTG-1003"), "MTG-1003")
    assert "MTG-1003 is dated 20 Nov 2026, before the bank's date of reading, 24 Nov 2026, and its status is scheduled" in str(stop.value)


def test_cmb_another_meeting_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CMB).checked_meeting(read(client, "/crm/meetings/MTG-1001"), "MTG-1002")
    assert "The message names MTG-1002 and the meeting that was read is MTG-1001." in str(stop.value)


def test_cmb_reads_that_do_not_belong_to_the_meeting_stop_before_the_model(client):
    s = step(CMB)
    got, _ = reads(client, "MTG-1001")
    other = read(client, "/crm/clients/CUS-1018/holdings")
    with pytest.raises(SystemExit) as stop:
        s.prepare(got[0], other, *got[2:])
    assert "The holdings that were read are not those of CUS-1007" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.prepare(*got[:2], read(client, "/core/customers/CUS-1018/exposure"), *got[3:])
    assert "The credit exposure that was read is not that of CUS-1007" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.prepare(*got[:6], got[7], got[6], got[8])
    assert "The first article that was read is not ART-6002, the one the plan names." in str(stop.value)


def test_cmb_no_reply_is_written_when_the_save_is_not_applied_or_not_the_brief_built(client):
    s = step(CMB)
    got, judged, args, saved, _ = cmb_run(client, "MTG-1001")
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*got, judged, {"detail": "No meeting with id MTG-1001.", "applied": False})
    assert "did not say that the brief for MTG-1001 was saved: No meeting with id MTG-1001." in str(stop.value)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["points_to_raise_with_care"] = []
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*got, judged, changed)
    assert "does not hold the brief that was built" in str(stop.value)


@pytest.mark.parametrize("arrival", [0, 1, 2, 3])
def test_cmb_a_meeting_that_arrives_by_the_event_is_briefed(client, arrival):
    """Not tests of tests.yaml: the meetings of the arrival, as workflow.yaml's checks on a cluster name them. A loan
    application declined and complained of, a complaint answered, a home loan, and a business with good news."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/client-meeting", headers=H).json()
    mid = made["item_id"]
    *_, args, saved, reply = cmb_run(client, mid, message=made["message"])
    assert saved["applied"] is True and reply.splitlines()[0].startswith(mid + ", 25 Nov 2026 at ")
    care = section(reply, "To raise with care")
    if arrival in (0, 1):
        assert any(x.startswith("- Complaint CMP-") for x in care) and care[-1].endswith("agreed with compliance before the meeting.")
    else:
        assert care == ["None."]
    if arrival == 2:
        assert "Residential property at 5 Thistledown Mews" in reply
    if arrival == 3:
        assert section(reply, "Public news")[0].startswith("- ART-6013, ")


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("meeting_id", ["MTG-1001", "MTG-1003"])
def test_cmb_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, meeting_id):
    """The model's answer is pasted bare, as the text it gives; the outputs of the Tool steps as Python values, or as JSON."""
    s = step(CMB)
    message = "Prepare the brief for meeting %s." % meeting_id
    files = code_files_of(CMB)
    assert run(pasted(files["1"], "", {"trigger.meeting_id": meeting_id}, as_json)) == meeting_id
    found_id = run(pasted(files["1"], message, {}, as_json))
    assert found_id == meeting_id
    got, question = reads(client, meeting_id)
    given = dict(zip(TOOLS, got))
    ids = json.loads(run(pasted(files["2"], message, dict(given, find_the_meeting=found_id), as_json)))
    assert ids == s.checked_meeting(got[0], meeting_id)
    plan = json.loads(run(pasted(files["3"], message, given, as_json)))
    assert plan == s.plan_reads(got[0], got[4], got[5])
    assert json.loads(run(pasted(files["4"], message, given, as_json))) == question
    answer = right_answer(question)
    args = json.loads(run(pasted(files["5"].replace("$n_read_the_texts", answer), message, given, as_json)))
    judged = s.check_answer(*got, answer)
    assert args == s.save_body(*got, judged)
    saved = save(client, "/crm/meetings/%s/brief" % meeting_id, args, "meeting_id")
    reply = run(pasted(files["6"].replace("$n_read_the_texts", answer), message, dict(given, save_meeting_brief=saved), as_json))
    assert reply == s.render_reply(*got, judged, saved)
