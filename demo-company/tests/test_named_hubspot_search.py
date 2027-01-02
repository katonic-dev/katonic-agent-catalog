"""The search of the HubSpot door: operators, groups, limits, order, free text and pages, on records made up here."""

import copy
import itertools

import pytest

from company_demo.named.hubspot.search import OPERATORS, Problem, association_types, fits_token, run

DAY = 86_400_000
NOV_30 = 1_795_996_800_000   # 2026-11-30T00:00 UTC, worked out by hand: 20787 days of 86400 seconds

KINDS = {
    "hs_object_id": "string", "createdate": "datetime", "hs_lastmodifieddate": "datetime",
    "dealname": "string", "amount": "number", "closedate": "date", "called_at": "datetime",
    "signatory": "bool", "stage": "enumeration", "note": "string",
}
SEARCHABLE = ("dealname", "stage", "amount")


def record(record_id, created, **values):
    properties = dict.fromkeys(KINDS)
    properties.update(hs_object_id=str(record_id), createdate=created, hs_lastmodifieddate=created, **values)
    return {"id": str(record_id), "properties": properties, "createdAt": created, "updatedAt": created}


# Not in the order of their dates, nor of their ids. 9 and 10 were created at the same time, and "10" < "9" as text.
RECORDS = [
    record(10, "2026-02-01T00:00:00.000Z", dealname="Cold Room Pumps", amount="1500", closedate="2026-11-30",
           called_at="2026-11-30T09:30:00.000Z", signatory="true", stage="Won", note="Call me, please!"),
    record(200, "2026-01-01T00:00:00.000Z", dealname="cold store", amount="900.5", closedate="2026-12-01",
           called_at="2026-11-30T00:00:00.000Z", signatory="false", stage="won", note="site-visit (Monday)"),
    record(9, "2026-02-01T00:00:00.000Z", dealname="Boiler", amount="-20", closedate="2025-01-15",
           called_at="2026-12-01T00:00:00.000Z", signatory="true", stage="open", note="ann@firm.example"),
    record(31, "2026-03-01T00:00:00.000Z"),          # no value in any property of its own
]
OLDEST_FIRST = ["200", "9", "10", "31"]
LINKS = {"contact": {"10": {"501", "502"}, "9": {"502"}}, "company": {"10": {"701"}}}


def associated(record_id, type_name):
    return LINKS[type_name].get(record_id, set()) if type_name in LINKS else None


def search(records=None, **body):
    return run(RECORDS if records is None else records, KINDS, SEARCHABLE, associated, body)


def ids(**body):
    return [one["id"] for one in search(**body)["results"]]


def by(name, operator, *value, **more):
    """The ids one filter finds, smallest id first."""
    one = {"propertyName": name, "operator": operator, **({"value": value[0]} if value else {}), **more}
    return sorted((int(i) for i in ids(filterGroups=[{"filters": [one]}])))


def refused(**body):
    with pytest.raises(Problem) as caught:
        search(**body)
    assert caught.value.message == str(caught.value)
    return caught.value.message


def refused_filter(name, operator, **more):
    return refused(filterGroups=[{"filters": [{"propertyName": name, "operator": operator, **more}]}])


# ------------------------------------------------------------------ the operators on every kind of value

COMPARED = [
    # property, value, EQ, LT, LTE, GT, GTE. Record 31 has no value and is in none of them.
    ("amount", "900.5", [200], [9], [9, 200], [10], [10, 200]),
    ("amount", "900.50", [200], [9], [9, 200], [10], [10, 200]),
    ("amount", "1.5e3", [10], [9, 200], [9, 10, 200], [], [10]),
    ("amount", "1000", [], [9, 200], [9, 200], [10], [10]),
    ("closedate", "2026-11-30", [10], [9], [9, 10], [200], [10, 200]),
    ("closedate", str(NOV_30), [10], [9], [9, 10], [200], [10, 200]),
    ("closedate", "2026-11-30T12:00:00Z", [], [9, 10], [9, 10], [200], [200]),
    ("called_at", "2026-11-30T09:30:00.000Z", [10], [200], [10, 200], [9], [9, 10]),
    ("called_at", "2026-11-30T10:30+01:00", [10], [200], [10, 200], [9], [9, 10]),
    ("called_at", "2026-11-30T04:00:00-0530", [10], [200], [10, 200], [9], [9, 10]),
    ("called_at", str(NOV_30 + 9 * 3_600_000 + 30 * 60_000), [10], [200], [10, 200], [9], [9, 10]),
    ("called_at", "2026-11-30", [200], [], [200], [9, 10], [9, 10, 200]),
    ("signatory", "true", [9, 10], [200], [9, 10, 200], [], [9, 10]),
    ("signatory", "FALSE", [200], [], [200], [9, 10], [9, 10, 200]),
    ("dealname", "COLD STORE", [200], [9, 10], [9, 10, 200], [], [200]),
    ("dealname", "cold", [], [9], [9], [10, 200], [10, 200]),
    ("stage", "won", [200], [9, 10], [9, 10, 200], [], [200]),     # "Won" < "open" < "won" with case
    ("stage", "WON", [], [], [], [9, 10, 200], [9, 10, 200]),
    ("hs_object_id", "31", [31], [9, 10], [9, 10, 31], [200], [31, 200]),   # an id as a number, not as text
]


@pytest.mark.parametrize("name, value, equal, less, up_to, more, from_", COMPARED)
def test_a_value_is_compared_by_the_kind_of_its_property(name, value, equal, less, up_to, more, from_):
    assert by(name, "EQ", value) == equal
    assert by(name, "NEQ", value) == [i for i in (9, 10, 31, 200) if i not in equal]
    assert by(name, "LT", value) == less
    assert by(name, "LTE", value) == up_to
    assert by(name, "GT", value) == more
    assert by(name, "GTE", value) == from_


def test_the_day_used_here_is_the_day_it_says():
    assert NOV_30 == 20_787 * DAY
    assert by("closedate", "EQ", str(NOV_30 + DAY)) == [200]


@pytest.mark.parametrize("name, low, high, found", [
    ("amount", "-20", "900.5", [9, 200]),
    ("amount", "-19.99", "1499.99", [200]),
    ("closedate", "2025-01-15", "2026-11-30", [9, 10]),
    ("closedate", str(NOV_30), "2026-12-01", [10, 200]),
    ("called_at", "2026-11-30T00:00:00Z", "2026-11-30T09:30:00Z", [10, 200]),
    ("called_at", "2026-11-30T00:00:00.001Z", "2026-11-30T23:59:59.999Z", [10]),
    ("signatory", "false", "false", [200]),
    ("dealname", "BOILER", "cold room pumps", [9, 10]),
    ("stage", "open", "won", [9, 200]),
    ("hs_object_id", "9", "31", [9, 10, 31]),
    ("amount", "1500", "-20", []),
])
def test_between_takes_both_ends_in(name, low, high, found):
    assert by(name, "BETWEEN", low, highValue=high) == found


@pytest.mark.parametrize("name, values, found", [
    ("amount", ["1500.00", "-20"], [9, 10]),
    ("closedate", [str(NOV_30), "2026-12-01"], [10, 200]),
    ("called_at", ["2026-12-01"], [9]),
    ("signatory", ["true"], [9, 10]),
    ("signatory", ["true", "false"], [9, 10, 200]),
    ("dealname", ["boiler", "cold room pumps", "cold"], [9, 10]),   # the values in lower case, whatever the record has
    ("dealname", ["Boiler"], []),                                   # a capital letter in a value finds nothing
    ("stage", ["won", "open"], [9, 200]),                           # an option is taken as it is
    ("stage", ["Won"], [10]),
    ("hs_object_id", ["9", "200", "7"], [9, 200]),
])
def test_in_and_not_in(name, values, found):
    assert by(name, "IN", values=values) == found
    assert by(name, "NOT_IN", values=values) == [i for i in (9, 10, 31, 200) if i not in found]


@pytest.mark.parametrize("name", ["amount", "closedate", "called_at", "signatory", "dealname", "stage"])
def test_has_property_on_every_kind(name):
    assert by(name, "HAS_PROPERTY") == [9, 10, 200]
    assert by(name, "NOT_HAS_PROPERTY") == [31]
    # a value is not needed and does no harm
    assert by(name, "HAS_PROPERTY", "anything") == [9, 10, 200]


def test_an_empty_text_is_no_value():
    records = [record(1, "2026-01-01T00:00:00.000Z", dealname="", amount=""), record(2, "2026-01-01T00:00:00.000Z")]
    for name in ("dealname", "amount"):
        group = [{"filters": [{"propertyName": name, "operator": "NOT_HAS_PROPERTY"}]}]
        assert len(search(records, filterGroups=group)["results"]) == 2


@pytest.mark.parametrize("name, value, found", [
    ("dealname", "cold", [10, 200]),               # one of the words, without regard to case
    ("dealname", "COLD", [10, 200]),
    ("dealname", "col", []),                       # a part of a word is no word
    ("dealname", "col*", [10, 200]),
    ("dealname", "*OI*", [9]),
    ("dealname", "cold room pumps", [10]),         # the whole text
    ("dealname", "cold room", []),                 # neither the whole text nor a word
    ("dealname", "cold room*", [10]),
    ("dealname", "c*s", [10]),                     # over several words
    ("dealname", "*", [9, 10, 200]),
    ("note", "me", [10]),                          # without the punctuation around the word
    ("note", "please", [10]),
    ("note", "please!", [10]),                     # and with it
    ("note", "monday", [200]),
    ("note", "*@firm.example", [9]),
    ("stage", "won", [200]),                       # an option is compared with its case
    ("stage", "W*", [10]),
    ("amount", "15*", [10]),                       # other kinds: on the text of the value
    ("amount", "1500", [10]),
    ("closedate", "2026-*", [10, 200]),
    ("called_at", "2026-11-30t09*", [10]),
    ("signatory", "true", [9, 10]),
    ("hs_object_id", "*0", [10, 200]),
])
def test_contains_token_and_its_opposite(name, value, found):
    assert by(name, "CONTAINS_TOKEN", value) == found
    assert by(name, "NOT_CONTAINS_TOKEN", value) == [i for i in (9, 10, 31, 200) if i not in found]


@pytest.mark.parametrize("text, wanted, fits", [
    ("abc", "a*c", True), ("abc", "*abc*", True), ("abc", "a**c", True), ("ab", "ab*b", False),
    ("aba", "ab*ba", False), ("abba", "ab*ba", True), ("a.c", "a?c", False), ("line one\nline two", "line*two", True),
    ("a b", "b*a", False), ("...", "...", True), ("... x", "", False), ("x1x2x3", "*1*2*3", True),
    ("x1x3x2", "*1*2*3", False), ("[a] b", "a", True),
])
def test_the_star_and_the_words(text, wanted, fits):
    assert fits_token(text, wanted) is fits


def test_many_stars_cost_no_time():
    # tried one way after another, this would not end
    assert fits_token("a" * 20_000, "*a" * 1_000 + "*b") is False


def test_a_record_without_a_value_meets_the_negative_operators_only():
    value = {"amount": "1", "closedate": "2026-01-01", "called_at": "2026-01-01", "signatory": "true",
             "dealname": "x", "stage": "x"}
    for name, operator in itertools.product(value, OPERATORS):
        found = by(name, operator, value[name], highValue=value[name], values=[value[name]])
        assert (31 in found) == operator.startswith("N"), (name, operator)


def test_plain_numbers_and_yes_or_no_are_taken_as_their_text():
    assert by("amount", "EQ", 1500) == by("amount", "EQ", 1500.0) == [10]
    assert by("amount", "GTE", 900.5) == [10, 200]
    assert by("amount", "IN", values=[1500, -20.0]) == [9, 10]
    assert by("closedate", "EQ", NOV_30) == by("closedate", "EQ", float(NOV_30)) == [10]
    assert by("signatory", "EQ", True) == [9, 10]
    assert by("signatory", "EQ", False) == [200]
    assert by("amount", "CONTAINS_TOKEN", 1500) == by("amount", "CONTAINS_TOKEN", 1500.0) == [10]


def test_a_number_is_compared_exactly():
    records = [record(1, "2026-01-01T00:00:00.000Z", amount="90071992547409931"),
               record(2, "2026-01-01T00:00:00.000Z", amount="0.1")]
    for value, found in (("90071992547409930", []), ("90071992547409931", ["1"]), ("0.1", ["2"]), (0.1, ["2"])):
        group = [{"filters": [{"propertyName": "amount", "operator": "EQ", "value": value}]}]
        assert [r["id"] for r in search(records, filterGroups=group)["results"]] == found


# ------------------------------------------------------------------ what an operator needs

@pytest.mark.parametrize("name", ["amount", "closedate", "called_at", "signatory", "dealname", "stage"])
def test_an_operator_without_what_it_needs_is_refused(name):
    good = {"amount": "1", "signatory": "true"}.get(name, "2026-01-01")
    for operator in ("EQ", "NEQ", "LT", "LTE", "GT", "GTE", "CONTAINS_TOKEN", "NOT_CONTAINS_TOKEN", "BETWEEN"):
        for sent in ({}, {"value": None}, {"value": ""}):
            message = refused_filter(name, operator, values=[good], highValue=good, **sent)
            assert message.startswith(f"The filter on {name} uses {operator}, which needs value, ")
    for sent in ({}, {"highValue": None}, {"highValue": ""}):
        message = refused_filter(name, "BETWEEN", value=good, **sent)
        assert message.startswith(f"The filter on {name} uses BETWEEN, which needs highValue, ")
    for operator in ("IN", "NOT_IN"):
        for sent in ({}, {"values": []}, {"values": [good, None]}, {"values": [""]}):
            message = refused_filter(name, operator, value=good, **sent)
            assert message.startswith(f"The filter on {name} uses {operator}, which needs values: ")


@pytest.mark.parametrize("name, wrong", [
    ("amount", ["many", "1,500", "1_500", "NaN", "Infinity", "1e", "0x10", "٣", " ", "2026-11-30", True]),
    ("closedate", ["soon", "30.11.2026", "2026-13-01", "2026-02-29", "0000-01-01", "2026-11-30T25:00", "1.5",
                   "2026-11-30T10:60Z", "2026-11-30T10:00+25:00", "2026-1-1", "9" * 30, " ", False]),
    ("called_at", ["yesterday", "2026-11-30 at noon", "10:30", "2026-11-30T10"]),
    ("signatory", ["yes", "1", 1, " "]),
    ("hs_object_id", ["OPP-1531"]),
])
def test_a_value_that_cannot_be_read_is_refused_by_name(name, wrong):
    good = {"amount": "1", "signatory": "true", "hs_object_id": "1"}.get(name, "2026-01-01")
    for value in wrong:
        for operator in ("EQ", "NEQ", "LT", "LTE", "GT", "GTE"):
            assert refused_filter(name, operator, value=value).startswith(f"The property {name} is compared with ")
        for more in ({"operator": "BETWEEN", "value": value, "highValue": good},
                     {"operator": "BETWEEN", "value": good, "highValue": value},
                     {"operator": "IN", "values": [good, value]}, {"operator": "NOT_IN", "values": [value]}):
            assert refused_filter(name, **more).startswith(f"The property {name} is compared with ")


def test_the_refusal_says_what_would_be_right_and_cuts_a_long_value():
    assert refused_filter("amount", "EQ", value="many") == (
        "The property amount is compared with a number, such as 1500 or 0.5. The filter has many.")
    message = refused_filter("amount", "EQ", value="x" * 5_000)
    assert "(5,000 characters in all)" in message and len(message) < 250


@pytest.mark.parametrize("value", [["a"], {"a": 1}, [], {}, float("nan"), float("inf"), 1e400])
def test_a_value_that_is_no_text_is_refused(value):
    for name in ("dealname", "amount"):
        assert refused_filter(name, "EQ", value=value).startswith("A filter value must be text, ")
        assert refused_filter(name, "IN", values=[value]).startswith("A filter value must be text, ")


def test_whatever_the_schema_lets_through_is_answered_or_refused():
    """Every operator on every property with every JSON value: a page or a Problem, never anything else."""
    odd = [None, "", " ", "*", "**", "a", "1", "-1", "2026-11-30", 0, -1.5, 10**40, 1e308, 5e-324, True, [], [1], {},
           "1e999999", "9" * 5_000, "\x00", "é"]
    names = [*KINDS, "associations.contact", "associations.goal", "associations.", "no_such_name", ""]
    answered = refusals = 0
    for name, operator, value in itertools.product(names, OPERATORS, odd):
        one = {"propertyName": name, "operator": operator, "value": value, "highValue": value, "values": [value]}
        try:
            assert set(search(filterGroups=[{"filters": [one]}])) == {"results", "after"}
            answered += 1
        except Problem as problem:
            assert problem.message and len(problem.message) < 600
            refusals += 1
    assert answered > 500 and refusals > 500


# ------------------------------------------------------------------ names

def test_a_property_the_type_does_not_have_is_refused():
    assert refused_filter("deal_name", "HAS_PROPERTY") == (
        "The filter names deal_name, which is not a property of this object type. Close to it: dealname.")
    assert "Close to it" not in refused_filter("zzzzzz", "EQ", value="1")
    assert "Close to it: amount." in refused_filter("Amount", "EQ", value="1")      # a name keeps its letter case
    assert "an empty text" in refused_filter("", "HAS_PROPERTY")
    message = refused(sorts=[{"propertyName": "ammount", "direction": "ASCENDING"}])
    assert message.startswith("The sort names ammount, ") and "Close to it: amount." in message
    assert len(refused_filter("x" * 100_000, "HAS_PROPERTY")) < 300


def test_an_unknown_name_in_properties_is_no_reason_to_refuse():
    assert ids(properties=["dealname", "no_such_name"]) == OLDEST_FIRST


def test_an_operator_that_is_none_is_refused():
    assert refused_filter("amount", "LIKE", value="1").startswith("LIKE is not an operator. ")


def test_bodies_the_product_does_not_filter_on():
    def try_it(kinds, name):
        one = {"propertyName": name, "operator": "HAS_PROPERTY"}
        return run([], kinds, (), associated, {"filterGroups": [{"filters": [one]}]})
    email = dict.fromkeys(("hs_email_html", "hs_body_preview", "hs_body_preview_html", "hs_email_text"), "string")
    call = dict.fromkeys(("hs_body_preview", "hs_body_preview_html"), "string")
    for kinds, name in ((email, "hs_email_html"), (email, "hs_body_preview"), (email, "hs_body_preview_html"),
                        (call, "hs_body_preview_html")):
        with pytest.raises(Problem, match=f"The property {name} cannot be used in a filter."):
            try_it(kinds, name)
    assert try_it(call, "hs_body_preview") == try_it(email, "hs_email_text") == {"results": [], "after": None}


# ------------------------------------------------------------------ groups and filters

WON = {"propertyName": "stage", "operator": "IN", "values": ["Won", "won"]}
BIG = {"propertyName": "amount", "operator": "GT", "value": "1000"}
BOILER = {"propertyName": "dealname", "operator": "EQ", "value": "boiler"}


def test_filters_of_a_group_are_joined_by_and_and_groups_by_or():
    assert ids(filterGroups=[{"filters": [WON]}]) == ["200", "10"]
    assert ids(filterGroups=[{"filters": [WON, BIG]}]) == ["10"]
    assert ids(filterGroups=[{"filters": [WON, BOILER]}]) == []
    assert ids(filterGroups=[{"filters": [WON, BIG]}, {"filters": [BOILER]}]) == ["9", "10"]
    # a record that fits two groups comes once
    assert ids(filterGroups=[{"filters": [WON]}, {"filters": [BIG]}]) == ["200", "10"]


def test_a_search_with_nothing_in_it_gives_every_record():
    for body in ({}, {"filterGroups": []}, {"filterGroups": [{"filters": []}]}, {"query": ""}, {"query": "  "},
                 {"sorts": []}, {"properties": []}):
        assert ids(**body) == OLDEST_FIRST


def test_the_limits_of_groups_and_filters():
    def groups(*sizes):
        return [{"filters": [WON] * size} for size in sizes]
    assert ids(filterGroups=groups(6, 6, 6)) == ids(filterGroups=groups(4, 4, 4, 3, 3)) == ["200", "10"]
    assert refused(filterGroups=groups(1, 1, 1, 1, 1, 1)) == (
        "A search takes at most 5 filter groups, and this one has 6.")
    assert refused(filterGroups=groups(1, 7)) == "A filter group takes at most 6 filters, and group 2 has 7."
    assert refused(filterGroups=groups(4, 4, 4, 4, 3)) == (
        "A search takes at most 18 filters in all its groups, and this one has 19.")


def test_a_refusal_does_not_depend_on_the_records():
    bad = {"propertyName": "amount", "operator": "EQ", "value": "many"}
    body = {"filterGroups": [{"filters": [BOILER, bad]}]}
    for records in (RECORDS, RECORDS[:1], []):
        with pytest.raises(Problem):
            search(records, **body)
    with pytest.raises(Problem):
        search([], filterGroups=[{"filters": [WON]}, {"filters": [bad]}])
    with pytest.raises(Problem):
        search([], sorts=[{"propertyName": "nothing", "direction": "ASCENDING"}])


# ------------------------------------------------------------------ associated records

def test_the_association_filter():
    assert by("associations.contact", "EQ", "502") == [9, 10]
    assert by("associations.contact", "EQ", "501") == by("associations.contact", "EQ", 501) == [10]
    assert by("associations.contact", "EQ", "999") == []
    assert by("associations.contact", "NEQ", "501") == [9, 31, 200]
    assert by("associations.contact", "IN", values=["501", "999"]) == [10]
    assert by("associations.contact", "NOT_IN", values=["501", "999"]) == [9, 31, 200]
    assert by("associations.contact", "HAS_PROPERTY") == [9, 10]
    assert by("associations.contact", "NOT_HAS_PROPERTY") == [31, 200]
    both = [{"propertyName": "associations.contact", "operator": "EQ", "value": "502"},
            {"propertyName": "associations.company", "operator": "EQ", "value": "701"}]
    assert ids(filterGroups=[{"filters": both}]) == ["10"]
    assert ids(filterGroups=[{"filters": [one]} for one in both]) == ["9", "10"]


def test_a_pair_of_types_without_associations_matches_nothing():
    for operator in ("EQ", "NEQ", "IN", "NOT_IN", "HAS_PROPERTY", "NOT_HAS_PROPERTY"):
        assert by("associations.goal", operator, "1", values=["1"]) == []


def test_what_the_association_filter_refuses():
    for operator in ("LT", "LTE", "GT", "GTE", "BETWEEN", "CONTAINS_TOKEN", "NOT_CONTAINS_TOKEN"):
        assert f"so {operator} does not work on it" in refused_filter("associations.contact", operator, value="1",
                                                                     highValue="2")
    assert "needs value" in refused_filter("associations.contact", "EQ")
    assert "needs values" in refused_filter("associations.contact", "IN", value="1")
    assert "lacks an object type" in refused_filter("associations.", "EQ", value="1")
    assert "is not a property" in refused(sorts=[{"propertyName": "associations.contact", "direction": "ASCENDING"}])


def test_the_types_named_in_association_filters():
    def named(*names):
        return {"filterGroups": [{"filters": [{"propertyName": n, "operator": "HAS_PROPERTY"}]} for n in names]}
    assert association_types(named("associations.deal", "amount", "associations.contact", "associations.deal")) == [
        "deal", "contact"]
    assert association_types({}) == []


# ------------------------------------------------------------------ the free text

def test_the_free_text():
    assert ids(query="cold") == ids(query="COLD") == ids(query="  cold ") == ["200", "10"]
    assert ids(query="oom pum") == ["10"]             # anywhere in a value, as one text
    assert ids(query="room cold") == []               # not word by word
    assert ids(query="c*d") == []                     # a star is a star here
    assert ids(query="900.5") == ["200"]              # in every searchable property
    assert ids(query="WON") == ["200", "10"]
    assert ids(query="monday") == []                  # note is not searchable
    assert run(RECORDS, KINDS, (), associated, {"query": "cold"}) == {"results": [], "after": None}


def test_the_free_text_and_the_filters_must_both_hold():
    assert ids(query="cold", filterGroups=[{"filters": [BIG]}]) == ["10"]
    assert ids(query="cold", filterGroups=[{"filters": [BIG]}, {"filters": [BOILER]}]) == ["10"]


def test_the_free_text_has_a_longest_length():
    assert ids(query="x" * 3_000) == []
    assert refused(query="x" * 3_001) == "query takes at most 3,000 characters, and this one has 3,001."


# ------------------------------------------------------------------ the order

def test_the_oldest_record_comes_first_then_the_smaller_id():
    assert ids() == OLDEST_FIRST
    assert ids(filterGroups=[{"filters": [{"propertyName": "amount", "operator": "HAS_PROPERTY"}]}]) == [
        "200", "9", "10"]


@pytest.mark.parametrize("name, up", [
    ("amount", ["9", "200", "10"]),
    ("closedate", ["9", "10", "200"]),
    ("called_at", ["200", "10", "9"]),
    ("dealname", ["9", "10", "200"]),                 # without regard to case
    ("stage", ["10", "9", "200"]),                    # "Won" < "open" < "won"
])
def test_a_sort_goes_by_the_kind_of_the_property_and_no_value_comes_last(name, up):
    assert ids(sorts=[{"propertyName": name, "direction": "ASCENDING"}]) == [*up, "31"]
    assert ids(sorts=[{"propertyName": name, "direction": "DESCENDING"}]) == [*reversed(up), "31"]


def test_equal_records_keep_the_default_order_in_both_directions():
    assert ids(sorts=[{"propertyName": "signatory", "direction": "ASCENDING"}]) == ["200", "9", "10", "31"]
    assert ids(sorts=[{"propertyName": "signatory", "direction": "DESCENDING"}]) == ["9", "10", "200", "31"]
    assert ids(sorts=[{"propertyName": "createdate", "direction": "DESCENDING"}]) == ["31", "9", "10", "200"]
    assert ids(sorts=[{"propertyName": "hs_object_id", "direction": "ASCENDING"}]) == ["9", "10", "31", "200"]


def test_more_than_one_sort_is_refused():
    one = {"propertyName": "amount", "direction": "ASCENDING"}
    assert refused(sorts=[one, one]) == "A search takes one sort, and this one has 2."


# ------------------------------------------------------------------ the pages

MANY = [record(i, "1970-01-01T00:00:00.000Z", amount=str(i % 7)) for i in range(1, 58)]


@pytest.mark.parametrize("limit", [1, 7, 10, 19, 56, 57, 58, 100])
def test_the_pages_give_every_record_once(limit):
    for sorts in ([], [{"propertyName": "amount", "direction": "DESCENDING"}]):
        seen, after, given = [], None, 0
        while True:
            page = search(MANY, limit=limit, sorts=sorts, **({} if after is None else {"after": after}))
            seen += [one["id"] for one in page["results"]]
            assert len(page["results"]) == min(limit, len(MANY) - given)
            given += len(page["results"])
            after = page["after"]
            if after is None:
                break
            assert after == str(given)
        assert sorted(map(int, seen)) == list(range(1, 58))
        if not sorts:
            assert seen == [str(i) for i in range(1, 58)]


def test_a_page_has_ten_records_unless_a_limit_is_given():
    page = search(MANY)
    assert len(page["results"]) == 10 and page["after"] == "10"


def test_the_cursor():
    assert search(MANY, after="0") == search(MANY)
    assert [one["id"] for one in search(MANY, after="055")["results"]] == ["56", "57"]
    for past in ("57", "58", "9999"):
        assert search(MANY, after=past) == {"results": [], "after": None}
    for wrong in ("", "-1", "1.5", "ten", "1 ", " 1", "+1", "٣", "1\n", "x" * 9_000):
        message = refused(after=wrong)
        assert message.startswith("after must be the paging.next.after of the page before") and len(message) < 260


def test_a_search_is_paged_through_its_first_ten_thousand_records():
    records = [record(i, "1970-01-01T00:00:00.000Z") for i in range(1, 10_006)]
    page = search(records, after="9995")
    assert [one["id"] for one in page["results"]] == ["9996", "9997", "9998", "9999", "10000"]
    assert page["after"] == "10000"
    assert search(records[:10_000], after="9995")["after"] is None
    for beyond in ("10000", "99999", "9" * 5_000):
        assert "so after must be below 10000" in refused(after=beyond)


@pytest.mark.parametrize("limit", [0, 101, -1, True, "10", 1.5])
def test_a_limit_outside_its_bounds_is_refused(limit):
    assert refused(limit=limit) == "limit must be a whole number from 1 to 100."


# ------------------------------------------------------------------ what comes back

def test_the_records_come_back_as_they_were_given_and_nothing_is_changed():
    before = copy.deepcopy(RECORDS)
    body = {"query": "cold", "properties": ["dealname"], "limit": 1, "filterGroups": [{"filters": [WON]}],
            "sorts": [{"propertyName": "amount", "direction": "DESCENDING"}]}
    kept = copy.deepcopy(body)
    page = search(**body)
    assert page == {"results": [RECORDS[0]], "after": "1"} and page["results"][0] is RECORDS[0]
    assert (RECORDS, body) == (before, kept)
