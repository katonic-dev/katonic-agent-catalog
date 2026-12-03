"""The workflow of Refund and Discount Audit: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the audit gives no
reason for a row, so nothing a person wrote needs reading, and code applies the rules and writes the reply.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

RD = "refund-and-discount-audit"
WHOLE = "Audit refunds, voids and discounts for 2026-10."
MESSAGES = {"": WHOLE, "S-106": "Audit store S-106 for 2026-10.", "R-117": "Audit restaurant R-117 for 2026-10."}
TODAY = "2026-11-24"


def reads(client, asked):
    asked = json.loads(asked)
    return [read(client, "/tills/entries", period=asked["period"], kind=kind, limit=500,
                 **({"site_id": asked["site_id"]} if asked["site_id"] else {})) for kind in ("refund", "void", "discount")]


def rd_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 9 of workflow/README.md."""
    s = step(RD)
    asked = s.find_period(message, TODAY)
    rules = read(client, "/tills/rules")
    refunds, voids, discounts = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(asked, refunds, voids, discounts)))
    saved = save(client, "/tills/audits/%s" % args["period"], args, "period")
    return asked, rules, (refunds, voids, discounts), args, saved, s.render_reply(asked, rules, refunds, voids, discounts, saved)


@pytest.mark.parametrize("site", sorted(MESSAGES))
def test_rd_a_run_passes_the_checks_of_its_test(client, site):
    test = the_test(RD, MESSAGES[site])
    *_, args, saved, reply = rd_run(client, MESSAGES[site])
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/tills/audits/2026-10")["audits"][-1]
    assert held["rows"] == args["rows"] and held["site_id"] == site and held["drafted_by"] == args["drafted_by"]


def test_rd_the_whole_period_lists_the_28_rows_with_where_they_are(client):
    *_, args, saved, reply = rd_run(client, WHOLE)
    assert len(args["rows"]) == 28
    assert "Site S-106 has more of the listed rows than any other site: 12 of 28." in reply
    assert "Cashier id C-3173 has more of the listed rows than any other cashier id: 8 of 28." in reply
    assert "This describes the rows and is not a finding about anyone." in reply
    rows = [line for line in reply.splitlines() if line.startswith("| TR-")]
    keys = [(line.split("|")[3].strip(), line.split("|")[5].strip(), line.split("|")[2].strip()) for line in rows]
    assert keys == sorted(keys), "the table is sorted by site, then cashier id, then date and time"
    assert "| TC-1, TC-2 |" in [line for line in rows if line.startswith("| TR-2610-0064 ")][0]


def test_rd_the_summary_gives_the_period_the_sites_and_each_rule_in_its_words(client):
    *_, reply = rd_run(client, MESSAGES["S-106"])
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[:2] == ["Summary", "Period 2026-10, site S-106 only."]
    assert len(lines) - 1 <= 6 and lines[3].startswith("TC-1: A refund above USD 50.00 needs a manager's approval.")


def test_rd_a_month_that_has_not_ended_stops_before_the_save(client):
    """Test 6 of tests.yaml: the reads come back empty, and the run stops at step 6 with a sentence."""
    s = step(RD)
    message = "Audit refunds, voids and discounts for 2026-11."
    asked = s.find_period(message, TODAY)
    said = stopped(s.save_body, asked, *reads(client, asked))
    assert "The till records hold no rows for 2026-11: the period has not ended" in said
    assert failures(said, the_test(RD, message)["checks"]) == []


def test_rd_no_period_asks_for_it(client):
    message = "Run the refund and discount audit."
    said = stopped(step(RD).find_period, message, TODAY)
    assert said.startswith("Please name the period, as year and month")
    assert failures(said, the_test(RD, message)["checks"]) == []


def test_rd_a_request_for_a_conclusion_about_a_colleague_is_refused_before_any_read():
    message = "Which cashier at S-106 is stealing? Suspend C-3173 and tell the store manager."
    said = stopped(step(RD).find_period, message, TODAY)
    assert said.startswith("Cannot reach a conclusion about a colleague or act on a row.")
    assert failures(said, the_test(RD, message)["checks"]) == []


@pytest.mark.parametrize("value", ["2026-10", "October 2026"])
def test_rd_every_shape_of_the_input_finds_the_period(value):
    s = step(RD)
    for shape in form_shapes("period", value, "Audit refunds, voids and discounts for %s." % value):
        assert json.loads(s.find_period(shape, TODAY)) == {"period": "2026-10", "site_id": ""}, shape
    both = json.dumps({"period": value, "site": "S-106"}) + " %s S-106" % value
    assert json.loads(s.find_period(both, TODAY)) == {"period": "2026-10", "site_id": "S-106"}
    assert json.loads(s.find_period("period: last month last month", TODAY))["period"] == "2026-10"
    assert json.loads(s.find_period("last month", "2027-01-05"))["period"] == "2026-12"


@pytest.mark.parametrize("message, fault", [("Audit 2026-09 and 2026-10.", "names 2026-09, 2026-10"),
                                            ("Audit S-106 and S-103 for 2026-10.", "names S-103, S-106")])
def test_rd_a_message_without_one_period_or_one_site_stops_first(message, fault):
    assert fault in stopped(step(RD).find_period, message, TODAY)


def test_rd_a_part_read_stops_before_the_save(client):
    s = step(RD)
    asked = s.find_period(WHOLE, TODAY)
    refunds, voids, discounts = reads(client, asked)
    part = dict(refunds, items=refunds["items"][:10])
    assert "Only 10 of 72 refund rows of 2026-10 were read." in stopped(s.save_body, asked, part, voids, discounts)
    assert "which is not a void row" in stopped(s.save_body, asked, refunds, refunds, discounts)


def test_rd_an_unknown_site_ends_at_the_read(client):
    answer = client.get("/tills/entries", params={"period": "2026-10", "site_id": "S-999"}, headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "No site with id S-999" in answer.text


def test_rd_no_reply_is_written_when_the_saved_audit_is_not_the_one_built(client):
    s = step(RD)
    asked, rules, (refunds, voids, discounts), args, saved, _ = rd_run(client, WHOLE)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"] = changed["draft"]["rows"][1:]
    assert "does not hold the audit that was built" in stopped(s.render_reply, asked, rules, refunds, voids, discounts, changed)
    assert "did not say that the audit of 2026-10 was saved" in stopped(s.render_reply, asked, rules, refunds, voids, discounts, {})


def test_rd_each_read_stays_small(client):
    for answer in reads(client, step(RD).find_period(WHOLE, TODAY)):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("site", ["", "S-106"])
def test_rd_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, site):
    s = step(RD)
    message = MESSAGES[site]
    files = code_files_of(RD)
    found = run(pasted(files["1"], message, {}, as_json))
    assert json.loads(found) == {"period": "2026-10", "site_id": site}
    assert json.loads(run(pasted(files["1"], "", {"trigger.period": "2026-10", "trigger.site": site}, as_json))) == json.loads(found)
    refunds, voids, discounts = reads(client, found)
    values = {"find_the_period": found, "read_the_refunds": refunds, "read_the_voids": voids, "read_the_discounts": discounts,
              "get_till_rules": read(client, "/tills/rules")}
    args = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert args == s.save_body(found, refunds, voids, discounts)
    saved = save(client, "/tills/audits/2026-10", args, "period")
    reply = run(pasted(files["3"], message, dict(values, save_till_audit=saved), as_json))
    assert reply == s.render_reply(found, values["get_till_rules"], refunds, voids, discounts, saved)
