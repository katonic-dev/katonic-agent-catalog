"""The ids of the Zendesk door: the formula of every record type, the way back, and that no id means two things."""

import copy

import pytest

from company_demo.named.zendesk import ids
from company_demo.named.zendesk.tickets import audits
from conftest import create_app, make_env
from named_zendesk_second import audit_ids, num, people, staff

SETS = {"ticket": "su_tickets", "metric": "su_tickets", "organization": "rg_customers", "group": "su_teams",
        "section": "su_topics", "article": "su_articles", "translation": "su_articles", "chat": "su_chats"}
START = {"ticket": 0, "metric": 8_000_000, "organization": 3_000_000, "group": 4_000_000, "section": 9_000_000,
         "article": 12_000_000, "translation": 13_000_000}
WAYS = {kind: (getattr(ids, f"{kind}_id"), getattr(ids, f"{kind}_key")) for kind in (*SETS, "user")}


@pytest.fixture(scope="module")
def app():
    return create_app(make_env())


@pytest.fixture()
def store(app):
    app.state.ctx.store.reset()
    return app.state.ctx.store


def keys(store, kind):
    return people(store.data) if kind == "user" else list(store.data[SETS[kind]])


def all_ids(store):
    """Every id of the starting data as (what it is, the id), from the door's own functions."""
    out = [(kind, make(key)) for kind, (make, _) in WAYS.items() if kind != "chat" for key in keys(store, kind)]
    out += [("section", ids.section_id(ids.OWN_SECTION)), ("policy", ids.SLA_POLICY), ("category", ids.CATEGORY),
            ("permission group", ids.PERMISSION_GROUP)]
    out += [("field", ids.field_id(number)) for number in (1, 2, 3, *range(101, 116))]
    out += [("option", ids.option_id(field, place)) for field, count in ((101, 6), (102, 4), (110, 6))
            for place in range(1, count + 1)]
    out += [("view", ids.view_id(number)) for number in range(1, 9)]
    for key, ticket in store.data["su_tickets"].items():
        out += [("comment", ids.comment_id(key, place)) for place in range(len(ticket["messages"]) + 1)]
        for audit in audits(ticket):
            out.append(("audit", audit.id))
            out += [("event", ids.event_id(audit.id, place)) for place in range(1, len(audit.history) + len(audit.messages) + 1)]
    return out


@pytest.mark.parametrize("made, ident", [
    (lambda: ids.ticket_id("TKT-4101"), 4101), (lambda: ids.user_id("CNT-2601"), 1002601),
    (lambda: ids.user_id("EMP-3043"), 2003043), (lambda: ids.organization_id("CUS-601"), 3000601),
    (lambda: ids.group_id("TEAM-1"), 4000001), (lambda: ids.field_id(101), 5000101), (lambda: ids.view_id(1), 6000001),
    (lambda: ids.SLA_POLICY, 7000001), (lambda: ids.metric_id("TKT-4101"), 8004101), (lambda: ids.section_id("TP-3"), 9000003),
    (lambda: ids.section_id(ids.OWN_SECTION), 9900000), (lambda: ids.CATEGORY, 10000001),
    (lambda: ids.PERMISSION_GROUP, 11000001), (lambda: ids.article_id("KB-5"), 12000005),
    (lambda: ids.translation_id("KB-5"), 13000005), (lambda: ids.option_id(101, 1), 14001001),
    (lambda: ids.comment_id("TKT-4101", 0), 4101100000), (lambda: ids.comment_id("TKT-4101", 2), 4101100002),
    (lambda: ids.note_id("TKT-4101", 2), 4101200002), (lambda: ids.audit_id("TKT-4101", ids.HISTORY, 1), 4101300001),
    (lambda: ids.audit_id("TKT-4101", ids.MESSAGES, 1), 4101400001), (lambda: ids.event_id(4101300001, 1), 410130000101),
    (lambda: ids.chat_id("CHT-4401"), "CHT-4401"),
])
def test_the_example_of_every_row(made, ident):
    assert made() == ident


def test_all_ids_of_the_starting_data_are_different(store):
    made = [ident for _, ident in all_ids(store)]
    assert len(set(made)) == len(made) and max(made) < 2 ** 53
    counts = {kind: sum(1 for held, _ in all_ids(store) if held == kind) for kind in ("comment", "audit", "event", "user")}
    assert counts == {"comment": 75, "audit": 81, "event": 82, "user": 50}


@pytest.mark.parametrize("kind", list(WAYS))
def test_there_and_back_for_every_record(store, kind):
    make, back = WAYS[kind]
    for key in keys(store, kind):
        ident = make(key)
        if kind in START:
            assert ident == START[kind] + num(key)
        assert back(store, ident) == key and (kind == "chat" or back(store, str(ident)) == key)
    assert back(store, "CHT-1" if kind == "chat" else make(keys(store, kind)[0]) + 77_777) is None


def test_there_and_back_for_what_is_no_record_of_the_company():
    for number in (1, 2, 3, *range(101, 116)):
        assert ids.field_number(ids.field_id(number)) == number
    assert [ids.view_number(ids.view_id(number)) for number in range(1, 9)] == list(range(1, 9))
    assert [ids.option_place(ids.option_id(field, place)) for field, place in ((101, 1), (102, 4), (110, 6))] == [
        (101, 1), (102, 4), (110, 6)]
    assert ids.option_place(14_000_001) is None and ids.option_place(14_001_000) is None
    assert ids.event_place(410130000101) == (4101300001, 1) and ids.event_place(410130000100) is None


def test_the_door_s_own_section_and_the_topics_do_not_meet(store):
    assert ids.section_key(store, 9900000) == ids.OWN_SECTION
    assert ids.section_key(store, 9000003) == "TP-3" and ids.section_key(store, 9000099) is None


def test_the_parts_of_every_ticket_there_and_back(store):
    for key, ticket in store.data["su_tickets"].items():
        for place in range(len(ticket["messages"]) + 1):
            assert ids.comment_place(store, ids.comment_id(key, place)) == (key, ids.MESSAGES, place)
        assert ids.comment_place(store, ids.comment_id(key, len(ticket["messages"]) + 1)) is None
        for where in (ids.HISTORY, ids.MESSAGES):
            for place in range(1, len(ticket[where]) + 1):
                assert ids.audit_place(store, ids.audit_id(key, where, place)) == (key, where, place)
            assert ids.audit_place(store, ids.audit_id(key, where, len(ticket[where]) + 1)) is None
        assert ids.comment_place(store, ids.note_id(key, 1)) is None  # the first entry is no note
        assert sorted({audit.id for audit in audits(ticket)}) == sorted(set(audit_ids(ticket).values()))


def test_an_id_of_one_type_is_not_found_as_any_other(store):
    backs = {kind: lambda given, back=back: back(store, given) for kind, (_, back) in WAYS.items()}
    backs |= {"field": ids.field_number, "view": ids.view_number, "option": ids.option_place,
              "comment": lambda given: ids.comment_place(store, given), "audit": lambda given: ids.audit_place(store, given)}
    for kind, ident in all_ids(store):
        found = {other for other, back in backs.items() if back(ident) is not None}
        assert found == ({kind} if kind in backs else set()), (kind, ident)


def test_an_employee_of_another_department_is_no_user(store):
    other = next(key for key, held in store.data["rg_employees"].items() if held["department_id"] != "DEP-21")
    assert ids.user_key(store, 2_000_000 + num(other)) is None
    assert ids.user_key(store, 2_000_000 + num(staff(store.data)[0])) == staff(store.data)[0]


@pytest.mark.parametrize("given", [0, -4101, True, None, "", "TKT-4101", "4101.0", " 4101", "+4101", 4101.0, "9" * 40, 10 ** 40])
def test_what_is_no_id_is_not_found(store, given):
    assert [back(store, given) for _, back in WAYS.values()] == [None] * len(WAYS)
    assert ids.comment_place(store, given) is None and ids.audit_place(store, given) is None
    assert ids.field_number(given) is None and ids.view_number(given) is None and ids.option_place(given) is None


def test_zeros_in_front_of_a_key_s_number_do_not_matter(store):
    store.data["su_topics"]["TP-077"] = copy.deepcopy(store.data["su_topics"]["TP-3"])
    assert ids.section_id("TP-077") == 9000077 and ids.section_key(store, 9000077) == "TP-077"


@pytest.mark.parametrize("made", [
    lambda: ids.ticket_id("CNT-2601"), lambda: ids.user_id("CUS-601"), lambda: ids.group_id(None),
    lambda: ids.ticket_id("TKT-1000000"), lambda: ids.article_id("KB-0"), lambda: ids.option_id(1, 1),
    lambda: ids.comment_id("TKT-4101", 100_000), lambda: ids.audit_id("TKT-4101", ids.HISTORY, 0),
    lambda: ids.note_id("TKT-4101", 0), lambda: ids.event_id(4101300001, 100)])
def test_an_id_that_could_meet_another_is_never_made(made):
    with pytest.raises(ValueError):
        made()


def test_ids_do_not_move_when_a_ticket_grows(store):
    before = all_ids(store)
    ticket = store.data["su_tickets"]["TKT-4157"]
    ticket["messages"].append({"at": "2026-11-20T00:00", "from": "EMP-3387", "direction": "out", "text": "An early time."})
    ticket["history"].append({"at": "2026-11-20T00:00", "by": "EMP-3386", "what": "note", "text": "A note."})
    after = all_ids(store)
    assert set(before) < set(after) and len({ident for _, ident in after}) == len(after)
    place = len(ticket["history"])
    assert ids.comment_place(store, ids.note_id("TKT-4157", place)) == ("TKT-4157", ids.HISTORY, place)
