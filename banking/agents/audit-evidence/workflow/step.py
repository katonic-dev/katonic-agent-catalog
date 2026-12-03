"""Audit Evidence, the code steps of the workflow. Plain Python, standard library only.

The bank's audit system gives every fact this job rests on: one read of the control test gives the policy clause, the
period and the numbered evidence plan, and one list read each gives the access reviews, the change records, the
recovery tests and the tickets of the systems in scope, every row whole. Whether a record is evidence for a plan item
is a test on its system, its quarter, its date, its id and its fields, so code applies it. The tickets are given whole,
as the system holds them, and are never counted as evidence. No person's free text has to be judged, so the workflow
has no model step.

find_test_id(message)        the one control test id in the message
checked_test(test, asked)    holds the read to the test asked for and to a plan this workflow collects, or stops
plan(test)                   what the four list reads are given: the systems in scope and the sampled changes
collect(test, ...)           each plan item found or missing, with its records, what was searched and its exceptions
save_body(test, ...)         the body of save_evidence_pack, once the four reads are held to the plan
render_reply(test, ...)      the reply, in the shape the agent's instructions set

test is what get_control_test returns; reviews, changes, recoveries and tickets are what list_access_reviews,
list_change_records, list_recovery_tests and search_tickets return; saved is what save_evidence_pack returns. A
function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

TEST_ID = r"\bCTL-\d{4}\b"
AUTHOR = "Audit Evidence (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEST_KEYS = ("test_id", "title", "policy_id", "clause", "systems_in_scope", "period_from", "period_to", "evidence_plan")
ACCESS_ITEM = r"^Access review of (\S+) for (\d{4}-Q[1-4])$"
MFA_ITEM = r"^Latest access review of (\S+) showing the multi-factor status of staff accounts$"
CHANGE_ITEM = r"^Change record (CHG-\d{4}) with a rollback plan and a named approver$"
RECOVERY_ITEM = r"^Latest recovery test of (\S+), dated within the 12 months before the bank date$"
EXEMPTION_ITEM = r"^Any exemption from multi-factor sign-in, with the ticket that approved it$"
ITEM_KINDS = (("access_review", ACCESS_ITEM), ("access_review", MFA_ITEM), ("change_record", CHANGE_ITEM),
              ("recovery_test", RECOVERY_ITEM), ("ticket", EXEMPTION_ITEM))
NOT_EVIDENCE = "No ticket is counted as evidence for the item."
COLUMNS = "| # | Plan item | Status | Records | What the records show, or what was searched |"
NOT_CONCLUDED = "This pack gives no conclusion. The auditor concludes whether the control works."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    """The text with an end mark, so that the next sentence can follow it."""
    text = _plain(text)
    return text if not text or text[-1] in ".!?" else text + "."


def day(iso):
    """2025-09-24 as 24 Sep 2025."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def _and(words):
    words = list(words)
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def _period(test):
    return "%s to %s" % (day(test["period_from"]), day(test["period_to"]))


def _in_period(test, iso):
    return test["period_from"] <= iso <= test["period_to"]


def find_test_id(message):
    """The one control test id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(TEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one control test by its id, for example CTL-1001. It names %s. A run "
                         "collects the evidence for one control test, so an audit cycle is one run for each test. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _kind_of(item):
    """The kind of a plan item and what its words name, or None for an item this workflow does not collect."""
    for record_type, pattern in ITEM_KINDS:
        hit = re.match(pattern, _plain(item.get("item", "")))
        if hit and item.get("record_type") == record_type:
            return pattern, hit.groups()
    return None


def checked_test(test, asked_for=""):
    """The read of the control test, held to the test asked for and to a plan whose every item this workflow collects."""
    test = _loaded(test)
    if not isinstance(test, dict) or not test.get("test_id"):
        raise SystemExit("The read of the control test did not come back as one test. %s" % NOTHING)
    if asked_for and test["test_id"] != asked_for:
        raise SystemExit("The message names %s and the test that was read is %s. %s" % (asked_for, test["test_id"], NOTHING))
    missing = [k for k in TEST_KEYS if not test.get(k)]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the pack is written from. %s" % (test["test_id"], ", ".join(missing), NOTHING))
    numbers = [i.get("item_no") for i in test["evidence_plan"]]
    if len(set(numbers)) != len(numbers):
        raise SystemExit("The evidence plan of %s gives one item number twice. %s" % (test["test_id"], NOTHING))
    for item in test["evidence_plan"]:
        if _kind_of(item) is None:
            raise SystemExit('Item %s of the plan of %s, "%s", is not a kind of item this workflow collects, so a pack '
                             'would look complete and is not saved. %s' % (item.get("item_no"), test["test_id"],
                                                                           _plain(item.get("item")), NOTHING))
    return test


def _sample(test):
    """The change ids the plan names, in plan order."""
    return [_kind_of(i)[1][0] for i in test["evidence_plan"] if _kind_of(i)[0] == CHANGE_ITEM]


def plan(test):
    """What the four list reads are given: every system in scope, and the changes the plan samples (empty for none)."""
    test = _loaded(test)
    return {"systems": ",".join(test["systems_in_scope"]), "change_ids": ",".join(_sample(test))}


def _rows(read, name, key):
    read = _loaded(read)
    rows = read.get("items") if isinstance(read, dict) else None
    if not isinstance(rows, list) or any(not isinstance(r, dict) or not r.get(key) for r in rows):
        raise SystemExit("The read of the %s did not come back as a list of records. %s" % (name, NOTHING))
    return rows


def checked_reads(test, reviews, changes, recoveries, tickets):
    """The four list reads, held to what plan() gave them: no row of a system outside the scope, no change outside the
    sample. A read that was not given the plan's filters stops the run."""
    test = _loaded(test)
    scope = set(test["systems_in_scope"])
    reads = {"access reviews": _rows(reviews, "access reviews", "review_id"),
             "change records": _rows(changes, "change records", "change_id"),
             "recovery tests": _rows(recoveries, "recovery tests", "recovery_test_id"),
             "tickets": _rows(tickets, "tickets", "ticket_id")}
    for name, rows in reads.items():
        outside = sorted({r.get("system", "") for r in rows} - scope)
        if outside:
            raise SystemExit("The read of the %s holds records of %s, which %s does not cover: it was not given the "
                             "systems in scope. %s" % (name, _and(outside), test["test_id"], NOTHING))
    sample = _sample(test)
    other = sorted({c["change_id"] for c in reads["change records"]} - set(sample)) if sample else []
    if other:
        raise SystemExit("The read of the change records holds %s, which the plan of %s does not sample. %s"
                         % (_and(other), test["test_id"], NOTHING))
    return reads


def ticket_text(t):
    """A ticket as the system gives it: its id, status, date, and every sentence of its title, description and comments."""
    words = "%s, %s, opened %s: %s %s" % (t["ticket_id"], t.get("status", ""), day(t["opened"]), _sentence(t.get("title", "")),
                                         _sentence(t.get("description", "")))
    for c in t.get("comments") or []:
        words += " Comment: " + _sentence(c)
    return _plain(words)


def _blob(t):
    return " ".join([t.get("title", ""), t.get("description", "")] + list(t.get("comments") or [])).lower()


def _system_tickets(tickets, system):
    return [t for t in tickets if t.get("system") == system]


def _searched_tickets(tickets, system, bearing, about):
    """The line of what was searched in the tickets of one system, in words."""
    count = len(_system_tickets(tickets, system))
    if not bearing:
        return "Tickets of %s, with no words, so every ticket of the system: %d came back, and none bears on %s" % (system, count, about)
    return "Tickets of %s, with no words, so every ticket of the system: %d came back, and %s %s on %s" % (
        system, count, _and([t["ticket_id"] for t in bearing]), "bears" if len(bearing) == 1 else "bear", about)


def _found(item, records, show):
    return {"item_no": item["item_no"], "item": _plain(item["item"]), "status": "found", "records": records, "show": show,
            "searched": [], "exceptions": []}


def _missing(item, records, searched, note):
    return {"item_no": item["item_no"], "item": _plain(item["item"]), "status": "missing", "records": records, "show": note,
            "searched": searched, "exceptions": []}


def _access_item(test, item, system, quarter, reviews, tickets):
    hit = [r for r in reviews if r["system"] == system and r.get("quarter") == quarter]
    if hit:
        r = hit[0]
        return _found(item, [r["review_id"]], "%s, %s, completed %s, reviewed by %s and signed off by %s: %s staff accounts "
                      "reviewed and %s access removed." % (r["review_id"], quarter, day(r["completed_on"]), r["reviewer"],
                                                           r["signed_off_by"], r["staff_accounts_reviewed"], r["access_removed"]))
    bearing = [t for t in _system_tickets(tickets, system) if "access review" in _blob(t) and quarter.lower() in _blob(t)]
    held = sorted(r["quarter"] for r in reviews if r["system"] == system)
    searched = ["Access reviews of %s for %s, among every review of %s: no record; the reviews of %s held are for %s"
                % (system, quarter, _and(test["systems_in_scope"]), system, _and(held) if held else "no quarter"),
                _searched_tickets(tickets, system, bearing, "the review")]
    note = " ".join(["No access review of %s for %s is held." % (system, quarter)] + [ticket_text(t) for t in bearing]
                    + [NOT_EVIDENCE])
    out = _missing(item, [t["ticket_id"] for t in bearing], searched, note)
    out["exceptions"] = [{"description": "Item %s, the access review of %s for %s, has no record. %s"
                          % (item["item_no"], system, quarter, " ".join([ticket_text(t) for t in bearing] + [NOT_EVIDENCE])),
                          "record_ids": [t["ticket_id"] for t in bearing]}]
    return out


def _mfa_item(test, item, system, reviews, tickets):
    held = sorted((r for r in reviews if r["system"] == system), key=lambda r: r["quarter"])
    latest = held[-1] if held else None
    if latest and _in_period(test, latest["completed_on"]):
        r = latest
        exempt = r.get("mfa_exemptions") or []
        show = "%s, %s, completed %s, reviewed by %s and signed off by %s: %s of %s staff accounts reviewed use multi-factor " \
               "sign-in" % (r["review_id"], r["quarter"], day(r["completed_on"]), r["reviewer"], r["signed_off_by"],
                            r["staff_accounts_with_mfa"], r["staff_accounts_reviewed"])
        if exempt:
            show += "; exempt: " + "; ".join("%s (%s), approved by ticket %s" % (e["account_id"], e.get("account_type", "account"),
                                                                                 e.get("ticket_id") or "none named") for e in exempt) + "."
        else:
            show += ", and no account is exempt."
        out = _found(item, [r["review_id"]], show)
        by_id = {t["ticket_id"]: t for t in tickets}
        for e in exempt:
            t = by_id.get(e.get("ticket_id"))
            words = "%s, a %s on %s, is exempt from multi-factor sign-in in %s (%s): %s of %s staff accounts reviewed use it. " \
                    % (e["account_id"], e.get("account_type", "account"), system, r["review_id"], r["quarter"],
                       r["staff_accounts_with_mfa"], r["staff_accounts_reviewed"])
            words += ("The review gives the end date %s." % day(e["end_date"])) if e.get("end_date") else "The review gives no end date for the exemption."
            if t:
                words += " Its ticket: " + ticket_text(t)
            elif e.get("ticket_id"):
                words += " Its ticket, %s, is not among the tickets of %s that were read." % (e["ticket_id"], system)
            else:
                words += " The review names no ticket for it."
            out["exceptions"].append({"description": _plain(words), "record_ids": [r["review_id"]] + ([t["ticket_id"]] if t else [])})
        return out
    bearing = [t for t in _system_tickets(tickets, system) if "access review" in _blob(t)]
    if latest:
        first = "Access reviews of %s, every one held: the latest, %s for %s, was completed %s, before the period of %s starts" \
                % (system, latest["review_id"], latest["quarter"], day(latest["completed_on"]), _period(test))
        records = [latest["review_id"]]
    else:
        first = "Access reviews of %s, every one held: none" % system
        records = []
    searched = [first, _searched_tickets(tickets, system, bearing, "the review")]
    note = " ".join(["No access review of %s completed in the period %s is held." % (system, _period(test))]
                    + [ticket_text(t) for t in bearing] + [NOT_EVIDENCE])
    out = _missing(item, records + [t["ticket_id"] for t in bearing], searched, note)
    out["exceptions"] = [{"description": "Item %s: %s" % (item["item_no"], note), "record_ids": records + [t["ticket_id"] for t in bearing]}]
    return out


def _change_tickets(change, tickets, word):
    """The change's own ticket, and each ticket of its system that names the word and no other change."""
    return [t for t in _system_tickets(tickets, change["system"])
            if t["ticket_id"] == change.get("ticket_id")
            or (word in _blob(t) and t.get("related_change_id", "") in ("", change["change_id"]))]


def _change_item(test, item, change_id, changes, tickets):
    hit = [c for c in changes if c["change_id"] == change_id]
    by_id = {t["ticket_id"]: t for t in tickets}
    if not hit or not _in_period(test, hit[0]["implemented_on"]):
        bearing = [t for t in tickets if t.get("related_change_id") == change_id or change_id.lower() in _blob(t)]
        if hit:
            first = "Change records with the id %s: %s was implemented %s, outside the period of %s" % (
                change_id, change_id, day(hit[0]["implemented_on"]), _period(test))
            records = [change_id]
        else:
            first = "Change records with the id %s, among the changes the plan samples: no record" % change_id
            records = []
        searched = [first, "Tickets of %s, with no words: %d came back, and %s" % (
            _and(test["systems_in_scope"]), len(tickets),
            ("%s %s %s" % (_and([t["ticket_id"] for t in bearing]), "names" if len(bearing) == 1 else "name", change_id)) if bearing
            else "none names %s" % change_id)]
        note = " ".join(["%s is not evidence for the item." % change_id if hit else "No change record %s is held." % change_id]
                        + [ticket_text(t) for t in bearing] + [NOT_EVIDENCE])
        out = _missing(item, records + [t["ticket_id"] for t in bearing], searched, note)
        out["exceptions"] = [{"description": "Item %s: %s" % (item["item_no"], note), "record_ids": records + [t["ticket_id"] for t in bearing]}]
        return out
    c = hit[0]
    own = by_id.get(c.get("ticket_id"))
    records = [c["change_id"]] + ([own["ticket_id"]] if own else [])
    show = "%s, %s, %s change, implemented %s; rollback plan: %s; approver: %s; its ticket: %s." % (
        c["change_id"], c["system"], c.get("type", ""), day(c["implemented_on"]),
        _sentence(c["rollback_plan"])[:-1] if c.get("rollback_plan") else "none recorded",
        c["approver"] if c.get("approver") else "none named",
        own["ticket_id"] if own else "%s, not among the tickets read" % (c.get("ticket_id") or "none named"))
    lacks = [(what, word) for what, word, held in (("rollback plan", "rollback", c.get("rollback_plan")),
                                                   ("named approver", "approv", c.get("approver"))) if not held]
    if lacks:
        show += " The record lacks a %s." % _and([w for w, _ in lacks])
    out = _found(item, records, show)
    for what, word in lacks:
        bearing = [t for t in _change_tickets(c, tickets, word)]
        out["exceptions"].append({"description": _plain(" ".join(
            ["%s (%s, %s change, implemented %s) records no %s." % (c["change_id"], c["system"], c.get("type", ""),
                                                                     day(c["implemented_on"]), what),
             "%s." % _searched_tickets(tickets, c["system"], bearing, "the missing %s" % what)]
            + [ticket_text(t) for t in bearing])), "record_ids": [c["change_id"]] + [t["ticket_id"] for t in bearing]})
    return out


def _hours(value):
    return str(value)


def _recovery_item(test, item, system, recoveries, tickets):
    held = sorted((r for r in recoveries if r["system"] == system), key=lambda r: r["test_date"])
    latest = held[-1] if held else None
    if latest and _in_period(test, latest["test_date"]):
        r = latest
        show = "%s, tested %s by %s, %s: recovery took %s hours against a target of %s hours; the record's result, in its " \
               "wording, is \"%s\"; report %s." % (r["recovery_test_id"], day(r["test_date"]), r["tested_by"], _sentence(r["scenario"])[:-1],
                                                   _hours(r["rto_achieved_hours"]), _hours(r["rto_target_hours"]), r["result"],
                                                   r["report_reference"])
        if r.get("findings"):
            show += " Findings: " + _sentence(r["findings"])
        out = _found(item, [r["recovery_test_id"]], show)
        if float(r["rto_achieved_hours"]) > float(r["rto_target_hours"]):
            out["exceptions"].append({"description": _plain(
                "%s (%s, %s) records a recovery time of %s hours against a target of %s hours. The record's own result, in its "
                "wording, is \"%s\".%s" % (r["recovery_test_id"], system, day(r["test_date"]), _hours(r["rto_achieved_hours"]),
                                           _hours(r["rto_target_hours"]), r["result"],
                                           (" Its findings: " + _sentence(r["findings"])) if r.get("findings") else "")),
                "record_ids": [r["recovery_test_id"]]})
        return out
    bearing = [t for t in _system_tickets(tickets, system) if "recovery test" in _blob(t)]
    if latest:
        first = "Recovery tests of %s, every one held: the latest, %s, is dated %s, before the period of %s starts" % (
            system, latest["recovery_test_id"], day(latest["test_date"]), _period(test))
        why = "The latest recovery test of %s, %s, is dated %s, before the period starts on %s, so it is not evidence for the item." % (
            system, latest["recovery_test_id"], day(latest["test_date"]), day(test["period_from"]))
        records = [latest["recovery_test_id"]]
    else:
        first = "Recovery tests of %s, every one held: none" % system
        why = "No recovery test of %s is held." % system
        records = []
    searched = [first, _searched_tickets(tickets, system, bearing, "the test")]
    note = " ".join([why] + [ticket_text(t) for t in bearing] + [NOT_EVIDENCE])
    out = _missing(item, records + [t["ticket_id"] for t in bearing], searched, note)
    out["exceptions"] = [{"description": "Item %s, the recovery test of %s in the period %s, has no record. %s" % (
        item["item_no"], system, _period(test), " ".join([why] + [ticket_text(t) for t in bearing] + [NOT_EVIDENCE])),
        "record_ids": records + [t["ticket_id"] for t in bearing]}]
    return out


def _exemption_item(test, item, tickets):
    hit = [t for t in tickets if t.get("type") == "exemption" and "multi-factor" in _blob(t)]
    if hit:
        return _found(item, [t["ticket_id"] for t in hit], "; ".join(
            "%s (%s, %s, opened %s): %s" % (t["ticket_id"], t["system"], t.get("status", ""), day(t["opened"]), _plain(t["title"]))
            for t in hit) + ".")
    searched = ["Tickets of %s, with no words: %d came back, and none is an exemption that names multi-factor sign-in"
                % (_and(test["systems_in_scope"]), len(tickets))]
    return _missing(item, [], searched, "No ticket of the kind exemption names multi-factor sign-in.")


def collect(test, reviews, changes, recoveries, tickets):
    """Each plan item, in plan order: found or missing, its records, what was searched, and the exceptions it raises."""
    test = _loaded(test)
    reads = checked_reads(test, reviews, changes, recoveries, tickets)
    out = []
    for item in sorted(test["evidence_plan"], key=lambda i: i["item_no"]):
        pattern, words = _kind_of(item)
        if pattern == ACCESS_ITEM:
            out.append(_access_item(test, item, words[0], words[1], reads["access reviews"], reads["tickets"]))
        elif pattern == MFA_ITEM:
            out.append(_mfa_item(test, item, words[0], reads["access reviews"], reads["tickets"]))
        elif pattern == CHANGE_ITEM:
            out.append(_change_item(test, item, words[0], reads["change records"], reads["tickets"]))
        elif pattern == RECOVERY_ITEM:
            out.append(_recovery_item(test, item, words[0], reads["recovery tests"], reads["tickets"]))
        else:
            out.append(_exemption_item(test, item, reads["tickets"]))
    return out


def save_body(test, reviews, changes, recoveries, tickets):
    """The body of save_evidence_pack: each item found with its record ids and a note, each item missing with what was
    searched and a note, the exceptions with their record ids, how the evidence was gathered, and the author."""
    test = _loaded(test)
    items = collect(test, reviews, changes, recoveries, tickets)
    return {
        "evidence_found": [{"item_no": i["item_no"], "record_ids": i["records"], "note": i["show"]} for i in items if i["status"] == "found"],
        "evidence_missing": [{"item_no": i["item_no"], "searched": i["searched"], "note": i["show"]} for i in items if i["status"] == "missing"],
        "exceptions": [e for i in items for e in i["exceptions"]],
        "notes": "Gathered by the fixed steps of the Audit Evidence workflow from one read of %s and one read each of the access "
                 "reviews, the change records, the recovery tests and the tickets of %s, every ticket of those systems with no "
                 "words. A ticket is reported for what it says and never counted as evidence. %s"
                 % (test["test_id"], _and(test["systems_in_scope"]), NOT_CONCLUDED),
        "drafted_by": AUTHOR,
    }


def render_reply(test, reviews, changes, recoveries, tickets, saved):
    """The reply in the shape the instructions set, written only when the system says the pack that was built was saved."""
    test, saved = _loaded(test), _loaded(saved)
    body = save_body(test, reviews, changes, recoveries, tickets)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The audit system did not say that the evidence pack for %s was saved. No reply was written. %s"
                         % (test["test_id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != v for k, v in body.items()):
        raise SystemExit("The saved evidence pack for %s, version %s, does not hold the pack that was built. No reply was "
                         "written. Read the evidence packs on the test before relying on any of them." % (test["test_id"], draft["version"]))
    items = collect(test, reviews, changes, recoveries, tickets)
    found = len([i for i in items if i["status"] == "found"])
    exceptions = body["exceptions"]
    out = ["%s, %s (%s, clause %s)" % (test["test_id"], _plain(test["title"]), test["policy_id"], test["clause"]), "",
           "Counts: %d items in the plan, %d found, %d missing, %d %s." % (
               len(items), found, len(items) - found, len(exceptions), "exception" if len(exceptions) == 1 else "exceptions"),
           "", COLUMNS, "|---|---|---|---|---|"]
    for i in items:
        cell = i["show"] if i["status"] == "found" else "Searched: " + ". ".join(i["searched"]) + ". " + i["show"]
        out.append("| %s | %s | %s | %s | %s |" % (i["item_no"], i["item"], i["status"], ", ".join(i["records"]) or "none", _plain(cell)))
    out += ["", "Exceptions", ""]
    if exceptions:
        out += ["%d. %s Records: %s." % (n, e["description"], ", ".join(e["record_ids"]) or "none")
                for n, e in enumerate(exceptions, start=1)]
    else:
        out.append("None seen in the records searched.")
    out += ["", "Not concluded", "", NOT_CONCLUDED, "",
            "Saved: the evidence pack for %s is saved as a draft, version %s. It changes no test status and nothing was sent."
            % (test["test_id"], draft["version"])]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names CTL-1001"   prints the test id
    # python step.py test.json                         prints what the four list reads are given
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(plan(checked_test(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_test_id(" ".join(sys.argv[1:])))
