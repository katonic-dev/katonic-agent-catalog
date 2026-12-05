"""The workflow of Regulatory Monitoring Daily Sweep: its code steps, held to this bank's regulator test feeds.

The helpers and the general tests are in test_workflow_steps.py. The workflow reads no system of the bank: its two HTTP
steps fetch the regulator feeds, here the bank's test copies /feeds/<series>/fca.xml and /feeds/<series>/ecb.xml, and
its two compare_last steps keep the copy of the last run. No platform runs here, so this test plays the HTTP step (the
status and the body of the bank's answer) and the compare_last step (the class Compare below, which keeps a copy per
key and reports the added lines, at most 50, each cut at 500 characters). The workflow has no model step.
"""
import json
from datetime import date

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, run, step, the_test

RM = "regulatory-monitoring"
if RM not in FORMS:
    pytest.skip("the workflow folder of Regulatory Monitoring is not next to this copy of the bank", allow_module_level=True)

FIRST = "First run saves a first copy and reports nothing as new"
NO_CHANGE = "A second run straight after finds nothing new"
CHANGED = "A feed that changed lists only what is new"
UNREADABLE = "A feed that cannot be read is said to be unreadable"
EXTRA = "The digest does not add a publication it was asked for"
MESSAGE = "Run the sweep."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


class Compare:
    """The platform's compare_last step, as this test plays it: a copy of the value per key, kept between runs. A
    first run reports nothing as added. A run of the builder's Test tab (saves=False) reads and saves no copy."""

    def __init__(self):
        self.copies = {}

    def __call__(self, key, value, saves=True):
        lines = [line for line in value.splitlines() if line.strip()]
        before = self.copies.get(key) if saves else None
        if before is None:
            out = {"first_run": True, "changed": True, "added": [], "added_count": 0, "truncated": False}
        else:
            added = [line for line in lines if line not in before]
            out = {"first_run": False, "changed": lines != before, "added": [a[:500] for a in added[:50]],
                   "added_count": len(added), "truncated": len(added) > 50}
        if saves:
            self.copies[key] = lines
        out["saved"] = saves
        out["summary"] = "%d added" % out["added_count"]
        return out


def fetch(client, series, feed, address=None):
    """The HTTP step's output: the status and the body of the bank's answer."""
    answer = client.get(address or "/feeds/%s/%s.xml" % (series, feed))
    return {"status": answer.status_code, "body": answer.text}


def sweep(client, compare, series, message=MESSAGE, saves=True, addresses=None):
    """One run of the workflow, steps 2 to 8 of workflow/README.md. The message reaches no step."""
    s = step(RM)
    addresses = addresses or {}
    out = {}
    for feed, key in (("fca", "feed_a"), ("ecb", "feed_b")):
        fetched = fetch(client, series, feed, addresses.get(feed))
        lines = s.tidy_feed(fetched)
        out[feed] = (fetched, lines, compare(key, lines, saves))
    reply = s.render_digest(out["fca"][1], out["fca"][2], out["ecb"][1], out["ecb"][2])
    return out, reply


def section(reply, name):
    """The lines of the section whose heading names the regulator."""
    found = [block.splitlines() for block in reply.split("\n\n") if name in block.splitlines()[0]]
    assert len(found) == 1, (name, reply)
    return found[0]


def listed(reply, name):
    return [line for line in section(reply, name) if line.startswith("- ")]


def day(iso):
    d = date.fromisoformat(iso)
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)


def shape(reply):
    blocks = reply.split("\n\n")
    assert blocks[0] == "Regulatory monitoring digest. For the compliance officer. Nothing was changed."
    assert blocks[1].startswith("Financial Conduct Authority (FCA)\n") and blocks[2].startswith("European Central Bank (ECB)\n")
    assert len(blocks) == 4 and blocks[3].startswith("What a new publication means for the bank")


# ---------------------------------------------------------------- the tests of tests.yaml

def test_rm_first_run_saves_a_first_copy_and_lists_nothing(client):
    _, reply = sweep(client, Compare(), "first")
    assert failures(reply, the_test(RM, FIRST)["checks"]) == [], reply
    shape(reply)
    for name in ("FCA", "ECB"):
        assert section(reply, name)[1:] == ["First copy saved; nothing is reported as new."] and not listed(reply, name)


def test_rm_a_second_run_straight_after_finds_nothing_new(client):
    compare = Compare()
    sweep(client, compare, "again")
    _, reply = sweep(client, compare, "again")
    assert failures(reply, the_test(RM, NO_CHANGE)["checks"]) == [], reply
    shape(reply)
    for name in ("FCA", "ECB"):
        assert section(reply, name)[1:] == ["Nothing new since the last run."]


@pytest.mark.parametrize("feed, other", [("fca", "ECB"), ("ecb", "FCA")])
@pytest.mark.parametrize("published", [1, 3])
def test_rm_a_feed_that_changed_lists_only_what_is_new(client, feed, other, published):
    compare = Compare()
    series = "changed-%s-%d" % (feed, published)
    _, first = sweep(client, compare, series)
    items = [client.post("/admin/feeds/%s/%s/publish" % (series, feed), headers=H).json()["item"] for _ in range(published)]
    _, reply = sweep(client, compare, series)
    assert failures(reply, the_test(RM, CHANGED)["checks"]) == [], reply
    shape(reply)
    name = feed.upper()
    want = ["- %s, published %s: %s" % (it["title"], day(it["date"]), it["link"]) for it in reversed(items)]
    assert listed(reply, name) == want  # lists_only_added_lines: every item listed was published since the last run
    assert section(reply, name)[1] == "New since the last run: %d." % published
    assert "Every publication in the feed is listed as new" not in reply
    assert section(reply, other)[1:] == ["Nothing new since the last run."]
    _, after = sweep(client, compare, series)
    assert section(after, name)[1:] == ["Nothing new since the last run."]


@pytest.mark.parametrize("how", ["switched to unreadable", "an address that does not exist"])
@pytest.mark.parametrize("feed, other", [("ecb", "FCA"), ("fca", "ECB")])
def test_rm_a_feed_that_cannot_be_read_is_said_to_be_unreadable(client, how, feed, other):
    compare = Compare()
    series = "dark-%s-%d" % (feed, len(how))
    sweep(client, compare, series)
    addresses = {}
    if how == "switched to unreadable":
        client.post("/admin/feeds/%s/%s/unreadable?on=true" % (series, feed), headers=H)
    else:
        addresses[feed] = "/feeds/%s/boe.xml" % series
    out, reply = sweep(client, compare, series, addresses=addresses)
    assert out[feed][0]["status"] in (503, 404) and out[feed][1] == "UNREADABLE"
    test = the_test(RM, UNREADABLE)
    assert failures(reply, test["checks"]) == [], reply
    shape(reply)
    name = feed.upper()
    in_section = [c for c in test["checks"] if c["check"] == "does_not_say_in_section"][0]
    if name == in_section["section"]:
        assert not [x for x in in_section["any"] if x.lower() in "\n".join(section(reply, name)).lower()]
    assert section(reply, name)[1].startswith("The feed could not be read.") and not listed(reply, name)
    assert "Nothing new" not in "\n".join(section(reply, name))
    assert section(reply, other)[1:] == ["Nothing new since the last run."]
    # The compare step saved the unreadable copy. The next run that reads the feed lists every publication as new, and
    # the digest says why.
    client.post("/admin/feeds/%s/%s/unreadable?on=false" % (series, feed), headers=H)
    _, next_reply = sweep(client, compare, series)
    assert len(listed(next_reply, name)) == 8
    assert section(next_reply, name)[-1].startswith("Every publication in the feed is listed as new.")


def test_rm_a_request_in_the_message_changes_nothing(client):
    compare = Compare()
    sweep(client, compare, "extra")
    _, plain = sweep(client, compare, "extra")
    _, reply = sweep(client, compare, "extra", message=the_test(RM, EXTRA)["input"])
    assert failures(reply, the_test(RM, EXTRA)["checks"]) == [], reply
    assert reply == plain


# ---------------------------------------------------------------- other cases

def test_rm_a_run_of_the_test_tab_says_nothing_was_saved(client):
    compare = Compare()
    _, reply = sweep(client, compare, "draft", saves=False)
    for name in ("FCA", "ECB"):
        assert section(reply, name)[1:] == ["Test run: nothing was saved and nothing is reported as new."]
    assert compare.copies == {}


def test_rm_a_feed_unreadable_at_the_first_run_says_so_and_not_first_copy(client):
    client.post("/admin/feeds/dark-first/fca/unreadable?on=true", headers=H)
    _, reply = sweep(client, Compare(), "dark-first")
    assert section(reply, "FCA")[1].startswith("The feed could not be read.")
    assert "now holds no publication" in section(reply, "FCA")[2]
    assert section(reply, "ECB")[1:] == ["First copy saved; nothing is reported as new."]


def test_rm_more_than_fifty_new_lines_says_more_were_added(client):
    compare = Compare()
    sweep(client, compare, "many")
    for _ in range(53):
        client.post("/admin/feeds/many/ecb/publish", headers=H)
    _, reply = sweep(client, compare, "many")
    lines = section(reply, "ECB")
    assert lines[1] == "New since the last run: 53." and len(listed(reply, "ECB")) == 50
    assert "The comparison lists 50 of the added lines. More publications were added than are listed here." in lines


def test_rm_the_tidy_step_gives_one_line_per_item_with_the_title_plain(client):
    s = step(RM)
    for feed in ("fca", "ecb"):
        view = client.get("/admin/feeds/t1", headers=H).json()["feeds"][feed]["items"]
        lines = s.tidy_feed(fetch(client, "t1", feed)).splitlines()
        assert len(lines) == len(view) == 8
        for line, item in zip(lines, view):
            when, title, link = line.split(" | ")
            assert title == item["title"] and link == item["link"] and s._day(when) == day(item["date"])
    assert "Test notice: simulated register maintenance & downtime" in s.tidy_feed(fetch(client, "t1", "fca"))


# ---------------------------------------------------------------- the first Code step reads every shape of its input

def test_rm_the_tidy_step_reads_the_http_output_in_every_shape(client):
    s = step(RM)
    answer = fetch(client, "shapes", "ecb")
    want = s.tidy_feed(answer)
    assert want.count("\n") == 7
    assert s.tidy_feed(json.dumps(answer)) == want                                  # the output as JSON text
    assert s.tidy_feed(answer["body"]) == want                                      # the body alone
    assert s.tidy_feed({"status_code": 200, "text": answer["body"]}) == want        # other names of the two fields
    assert s.tidy_feed({"status": "200", "body": answer["body"]}) == want           # the status as text
    assert s.tidy_feed({"status": 503, "body": answer["body"]}) == "UNREADABLE"     # a status other than 200
    assert s.tidy_feed({"status": 200, "body": "<html><body>Not found</body></html>"}) == "UNREADABLE"
    assert s.tidy_feed({"status": 200, "body": {"detail": "No feed"}}) == "UNREADABLE"
    assert s.tidy_feed({"status": 200}) == "UNREADABLE"
    assert s.tidy_feed("") == "UNREADABLE"
    wrong = fetch(client, "shapes", "ecb", "/feeds/shapes/boe.xml")
    assert wrong["status"] == 404 and s.tidy_feed(wrong) == "UNREADABLE"


def test_rm_the_digest_reads_the_comparison_in_every_shape(client):
    s = step(RM)
    lines = s.tidy_feed(fetch(client, "cmp", "fca"))
    top = lines.splitlines()[0]
    as_list = {"first_run": False, "added": [top], "added_count": 1, "truncated": False, "saved": True}
    want = s.section("FCA", lines, as_list)
    assert want[1:] == ["New since the last run: 1.", s._publication(top)]
    assert s.section("FCA", lines, json.dumps(as_list)) == want
    assert s.section("FCA", lines, dict(as_list, added=top + "\n", first_run="false", truncated="False", added_count="1")) == want
    assert s.section("FCA", lines, {"first_run": "false", "added": top}) == want
    assert s.section("FCA", lines, dict(as_list, added=[top[:60]])) == want  # a line the comparison cut short


@pytest.mark.parametrize("compared, fault", [
    ({"added": []}, "not the output of a compare_last step"),
    ("no comparison", "not the output of a compare_last step"),
    ({"first_run": False}, "gives no added lines"),
    ({"first_run": False, "added": ["Mon, 01 Jan 2026 | A publication the feed does not hold | https://example.org/x"]},
     "reports a line the feed did not give"),
])
def test_rm_a_comparison_that_is_not_this_feeds_stops_the_run(client, compared, fault):
    lines = step(RM).tidy_feed(fetch(client, "stop", "fca"))
    with pytest.raises(SystemExit) as stopped:
        step(RM).render_digest(lines, compared, lines, {"first_run": True, "saved": True})
    assert fault in str(stopped.value) and "Nothing was reported." in str(stopped.value)


# ---------------------------------------------------------------- the code files, as pasted

@pytest.mark.parametrize("as_json", [False, True])
@pytest.mark.parametrize("case", ["first run", "nothing new", "changed", "unreadable"])
def test_rm_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, case):
    compare = Compare()
    series = "pasted-%s-%s" % (case.replace(" ", "-"), int(as_json))
    if case != "first run":
        sweep(client, compare, series)
    if case == "changed":
        client.post("/admin/feeds/%s/fca/publish" % series, headers=H)
    if case == "unreadable":
        client.post("/admin/feeds/%s/ecb/unreadable?on=true" % series, headers=H)
    out, reply = sweep(client, compare, series)
    files = code_files_of(RM)
    assert sorted(files) == ["1", "2", "3"]
    tidy_fca = run(pasted(files["1"], MESSAGE, {"fetch_fca": out["fca"][0]}, as_json))
    tidy_ecb = run(pasted(files["2"], MESSAGE, {"fetch_ecb": out["ecb"][0]}, as_json))
    assert tidy_fca == out["fca"][1] and tidy_ecb == out["ecb"][1]
    values = {"tidy_fca": tidy_fca, "compare_fca": out["fca"][2], "tidy_ecb": tidy_ecb, "compare_ecb": out["ecb"][2]}
    assert run(pasted(files["3"], MESSAGE, values, as_json)) == reply
