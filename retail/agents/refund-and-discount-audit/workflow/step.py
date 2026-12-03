"""Refund and Discount Audit, the code steps of the workflow. Plain Python, standard library only.

The tills system gives every refund, void and discount of a month and the four till rules, each with the fields that
decide it. It does not say which row is outside a rule: that is worked out here, row by row. A row's reason is free
text, but the audit gives no reason for a row, so nothing needs a model's reading: the workflow has no model step, and
code writes every row of the reply.

find_period(message, today)        the period and the site the message names, as JSON text, or a stop
breaks(row)                        the rules one row is outside, and what the row shows
audit(tills, site_id)              every row outside a rule, with the summary of the save
save_body(asked, refunds, voids, discounts)   the body of save_till_audit
render_reply(asked, rules, refunds, voids, discounts, saved)   the reply, in the shape the instructions set

refunds, voids and discounts are what list_till_entries returns for the period with kind refund, void and discount,
rules what get_till_rules returns and saved what save_till_audit returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.

As Till Controls version 1.3 state the rules:
- TC-1: a refund above USD 50.00 with no approver (exactly 50.00 needs no approval)
- TC-2: a refund with no original receipt number, whatever the amount
- TC-3: a discount above 20 percent with no reason code (exactly 20 percent needs no code)
- TC-4: a void after payment with no second person (no approver)
The rules give 50.00 and 20 percent in words only, with no figure field, so they are constants here.
A row outside two rules is listed once, with both. No reason is given and nothing is said about any colleague.
"""
import json
import re
from datetime import date
from fractions import Fraction

REFUND_APPROVAL_ABOVE = Fraction(50)      # TC-1, in the words of the rule only
DISCOUNT_CODE_ABOVE_PERCENT = Fraction(20)  # TC-3, in the words of the rule only
AUTHOR = "Refund and Discount Audit (workflow form)"
NOTHING = "No audit was written and nothing was saved."
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SITE_ID = r"\b[RS]-\d{3}\b"
LAST_MONTH = r"\b(last|previous)\s+(complete\s+|full\s+)?month\b"
NOT_MINE = r"\b(steal\w*|stole|theft|thief|suspend\w*|dismiss\w*|fire|sack\w*|interview\w*|warn\w*|tell|told|contact|punish\w*|discipline\w*|fault|guilty|who)\b"
CANNOT = ("Cannot reach a conclusion about a colleague or act on a row. An auditor reviews every row, and the loss "
          "prevention team decides what follows.")
KINDS = ("refund", "void", "discount")
HEADING = "Rows outside the rules. For the auditor."
NO_ROW = "No row is outside the rules."
LAST_LINE = "No conclusion was reached about any colleague. An auditor reviews every row."


def _f(x):
    return Fraction(str(x))


def _money(x):
    return "%.2f" % float(x)


def _pct(x):
    return ("%f" % float(x)).rstrip("0").rstrip(".")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_period(message, today=""):
    """The one period and the site, if any, that the message names, as JSON text: {"period": "2026-10", "site_id": ""}.
    A period is read as 2026-10, as October 2026, or as the words last month (the month before today). Every shape a run
    gives is read alike, for the period and the site are taken by their patterns from anywhere in the text: the bare
    value, a sentence, the builder's test form and the published form as JSON. A message that asks for a conclusion
    about a colleague or for a step against one stops with the set sentences, and so do no period, two periods and two
    sites."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    found = set("%s-%s" % (y, m) for y, m in re.findall(r"\b(20\d\d)-(0[1-9]|1[0-2])\b", text))
    for name, year in re.findall(r"\b(" + "|".join(MONTH_NAMES) + r")\s+(20\d\d)\b", text, re.I):
        found.add("%s-%02d" % (year, MONTH_NAMES.index(name.lower()) + 1))
    if re.search(LAST_MONTH, text, re.I) and today:
        day = date.fromisoformat(str(today)[:10])
        found.add("%d-%02d" % (day.year - 1, 12) if day.month == 1 else "%d-%02d" % (day.year, day.month - 1))
    if len(found) != 1:
        raise SystemExit("Please name the period, as year and month, for example 2026-10. The message names %s. %s"
                         % (", ".join(sorted(found)) if found else "none", NOTHING))
    sites = sorted(set(re.findall(SITE_ID, text)))
    if len(sites) > 1:
        raise SystemExit("The message must name one site or none, and it names %s. %s" % (", ".join(sites), NOTHING))
    return json.dumps({"period": found.pop(), "site_id": sites[0] if sites else ""})


def breaks(row):
    """The rules one row is outside, and what the row shows, in plain words."""
    rules, shows = [], []
    empty = lambda v: v is None or str(v).strip() == ""  # noqa: E731
    if row["kind"] == "refund":
        if _f(row["amount"]) > REFUND_APPROVAL_ABOVE and empty(row.get("approver_id")):
            rules.append("TC-1")
            shows.append("refund above 50.00, no approver recorded")
        if empty(row.get("original_receipt")):
            rules.append("TC-2")
            shows.append("no receipt number recorded")
    elif row["kind"] == "discount":
        if row.get("discount_percent") is not None and _f(row["discount_percent"]) > DISCOUNT_CODE_ABOVE_PERCENT and empty(row.get("reason_code")):
            rules.append("TC-3")
            shows.append("discount of %s percent of %s, no reason code" % (_pct(row["discount_percent"]), _money(row["sale_amount"]) if row.get("sale_amount") is not None else "the sale"))
    elif row["kind"] == "void":
        if row.get("after_payment") is True and empty(row.get("approver_id")):
            rules.append("TC-4")
            shows.append("void after payment, no second person recorded")
    return rules, " and ".join(shows)


def audit(tills, site_id=""):
    """Every row of the read that is outside a rule, in the order of the row ids, with the summary of the save."""
    items = tills["items"]
    if tills.get("total") is not None and int(tills["total"]) != len(items):
        raise SystemExit("Only %d of %s rows of the period were read. Nothing was audited." % (len(items), tills["total"]))
    rows, by_site, by_cashier, times = [], {}, {}, {"TC-1": 0, "TC-2": 0, "TC-3": 0, "TC-4": 0}
    for r in sorted(items, key=lambda r: r["row_id"]):
        if site_id and r["site_id"] != site_id:
            continue
        rules, shows = breaks(r)
        if not rules:
            continue
        for x in rules:
            times[x] += 1
        by_site[r["site_id"]] = by_site.get(r["site_id"], 0) + 1
        by_cashier[r["cashier_id"]] = by_cashier.get(r["cashier_id"], 0) + 1
        rows.append({"row_id": r["row_id"], "rules": rules,
                     "note": "%s %s, %s, till %s, cashier id %s, %s of %s: %s." % (
                         r["date"], r["time"], r["site_id"], r["till"], r["cashier_id"], r["kind"], _money(r["amount"]), shows)})
    n = len(rows)
    read = len([r for r in items if not site_id or r["site_id"] == site_id])
    summary = "%d rows read. %d rows are outside the rules, and the rules are broken %d times: %s." % (
        read, n, sum(times.values()), ", ".join("%s %d" % (k, v) for k, v in times.items()))
    if n:
        top_sites = sorted(by_site.items(), key=lambda kv: (-kv[1], kv[0]))
        top_cash = sorted(by_cashier.items(), key=lambda kv: (-kv[1], kv[0]))
        summary += " By site, as a count of rows: %s; %d other sites have one row each." % (
            ", ".join("%s %d" % kv for kv in top_sites if kv[1] > 1) or "no site has more than one", len([1 for kv in top_sites if kv[1] == 1]))
        summary += " By cashier id, as a count of rows: %s; no other id is on more than one." % (
            ", ".join("%s %d" % kv for kv in top_cash if kv[1] > 1) or "no id is on more than one")
        summary += " A count of rows is not a finding about anyone."
    else:
        summary += " No row is outside the rules."
    return {"rows": rows, "site_id": site_id, "summary": summary, "drafted_by": AUTHOR}


def checked_rows(asked, refunds, voids, discounts):
    """The three reads put together as one read of the period, held to the period and the site asked for: each read
    must be whole, of its own kind, of the period and of the site. A period with no row stops with a sentence."""
    asked = _loaded(asked)
    period, site = asked["period"], asked.get("site_id") or ""
    items = []
    for kind, tills in zip(KINDS, (refunds, voids, discounts)):
        tills = _loaded(tills)
        if not isinstance(tills, dict) or not isinstance(tills.get("items"), list):
            raise SystemExit("The %s rows of %s were not read. %s" % (kind, period, NOTHING))
        if tills.get("total") is not None and int(tills["total"]) != len(tills["items"]):
            raise SystemExit("Only %d of %s %s rows of %s were read. %s" % (len(tills["items"]), tills["total"], kind, period, NOTHING))
        wrong = [r["row_id"] for r in tills["items"] if r.get("kind") != kind or not str(r.get("date", "")).startswith(period)
                 or (site and r.get("site_id") != site)]
        if wrong:
            raise SystemExit("The read of the %s rows holds %s, which is not a %s row of %s%s. %s"
                             % (kind, wrong[0], kind, period, " at " + site if site else "", NOTHING))
        items += tills["items"]
    if not items:
        raise SystemExit("The till records hold no rows for %s%s: the period has not ended or holds no till activity. %s"
                         % (period, " at " + site if site else "", NOTHING))
    return {"period": period, "site_id": site, "items": items, "total": len(items)}


def save_body(asked, refunds, voids, discounts):
    """The fields of save_till_audit, each given to the Tool step as its own argument."""
    tills = checked_rows(asked, refunds, voids, discounts)
    body = audit(tills, tills["site_id"])
    return {"period": tills["period"], "rows": body["rows"], "site_id": body["site_id"], "summary": body["summary"],
            "drafted_by": AUTHOR}


def _where(listed, field, what, ids):
    """One sentence on the site or the cashier id with more of the listed rows than any other, where one stands out."""
    counts = {}
    for r in listed:
        counts[r[field]] = counts.get(r[field], 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    if len(ranked) > 1 and ranked[0][1] > ranked[1][1]:
        return "%s %s has more of the listed rows than any other %s: %d of %d." % (what, ranked[0][0], ids, ranked[0][1], len(listed))
    if len(ranked) == 1:
        return "Every listed row is at %s %s: %d of %d." % (what, ranked[0][0], ranked[0][1], len(listed))
    return "No %s has more of the listed rows than every other." % ids


def render_reply(asked, rules, refunds, voids, discounts, saved):
    """The reply in the shape the instructions set, written only when the system says the audit that was built was saved."""
    rules, saved = _loaded(rules), _loaded(saved)
    tills = checked_rows(asked, refunds, voids, discounts)
    body = save_body(asked, refunds, voids, discounts)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The till records did not say that the audit of %s was saved. No reply was written. %s" % (tills["period"], said))
    if any(draft.get(k) != body[k] for k in ("rows", "site_id", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved audit of %s, version %s, does not hold the audit that was built. No reply was written. Read "
                         "the audits of the period before relying on any of them." % (tills["period"], draft["version"]))
    by_id = {r["row_id"]: r for r in tills["items"]}
    listed = sorted((dict(by_id[x["row_id"]], rules=x["rules"]) for x in body["rows"]),
                    key=lambda r: (r["site_id"], r["cashier_id"], r["date"], r["time"], r["row_id"]))
    count = {k: len([r for r in tills["items"] if r["kind"] == k]) for k in KINDS}
    out = ["Summary",
           "Period %s, %s." % (tills["period"], "site %s only" % tills["site_id"] if tills["site_id"] else "every site"),
           "%d rows read: %d refunds, %d voids and %d discounts. %d are outside a rule." % (
               len(tills["items"]), count["refund"], count["void"], count["discount"], len(listed))]
    out += ["%s: %s" % (r["rule_id"], _plain(r["text"])) for r in rules.get("rules", [])]
    out += ["", HEADING, ""]
    if listed:
        out += ["| Row | Date and time | Site | Till | Cashier id | Kind | Amount (USD) | Rule | What the row shows |",
                "|---|---|---|---|---|---|---|---|---|"]
        out += ["| %s | %s %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["row_id"], r["date"], r["time"], r["site_id"], r["till"], r["cashier_id"], r["kind"], _money(r["amount"]),
            ", ".join(r["rules"]), _plain(breaks(r)[1])) for r in listed]
    else:
        out.append(NO_ROW)
    out += ["", "Where the rows are"]
    if listed:
        out += [_where(listed, "site_id", "Site", "site"), _where(listed, "cashier_id", "Cashier id", "cashier id"),
                "This describes the rows and is not a finding about anyone."]
    else:
        out.append("No row is listed, so the rows sit nowhere.")
    out += ["", "Draft: version %s of the audit of %s is saved. No till row was changed." % (draft["version"], tills["period"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py tills.json      prints the audit of a read of every row of a period
    import sys
    print(json.dumps(audit(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
