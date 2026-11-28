"""Partner Quality, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The reinsurance and partners system measures a partner against every service level
of its contract and every credential, gives a result and a sentence for each and an overall result, and the chat
form's instructions leave nothing to judge: every result, every figure and every count of days in a review is the
system's. So one run reviews one partner with tools and code alone:

find_partner_id(message)            the one partner id in the message
save_body(partner, asked_for)       checks the partner's read against itself and builds the body of save_partner_review
render_reply(partner, saved)        the reply, in the chat form's shape for one partner

partner is what get_partner returns and saved what save_partner_review returns. The code works out no rate,
compares no figure with a limit and counts no days. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

PARTNER_ID = r"\bPTN-\d{4}\b"
LEVEL_RESULTS = {"met": "met", "not_met": "not met", "cannot_tell": "cannot tell"}
CREDENTIAL_RESULTS = {"valid": "valid", "expires_within_the_notice_window": "warning", "expired": "expired"}
REPORT = "report_on_time"                       # the service level that is a date and not a figure
ON_THE_LIMIT = "exactly on the limit"           # the system's words for a figure that is on its limit and meets it
DECIMALS = {"days": 1, "percent": 2}            # how the system's sentences write a figure of each unit
DRAFT_FIELDS = ("overall", "needs_a_person", "suggested_step", "summary", "drafted_by")
MEASURE_FIELDS = ("overall", "not_met", "warnings", "cannot_tell", "needs_a_person")
AUTHOR = "Partner Quality (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def figure(value, unit):
    """A figure with its unit, written as the system's sentences write it. No digit is changed."""
    return "%.*f %s" % (DECIMALS[unit], value, unit) if unit in DECIMALS else "%s %s" % (value, unit)


def find_partner_id(message):
    """The one partner the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(PARTNER_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one partner by its id, for example PTN-8903. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_partner(partner, asked_for=""):
    """The partner's read as a Python value, or a stop. The measure must be the one for this partner, its contract,
    its period and its credentials, and it must agree with itself: this is what a wrongly wired step would break."""
    partner = _loaded(partner)
    m = partner.get("measured") if isinstance(partner, dict) else None
    if not isinstance(m, dict) or not partner.get("partner_id") or not isinstance(partner.get("contract"), dict) or not isinstance(partner.get("period"), dict):
        raise SystemExit("The partner was not read with its contract, its period and the system's measure. %s" % NOTHING)
    pid, contract, period = partner["partner_id"], partner["contract"], partner["period"]
    if asked_for and pid != asked_for:
        raise SystemExit("The message names %s and the partner that was read is %s. %s" % (asked_for, pid, NOTHING))
    if m.get("partner_id") != pid:
        raise SystemExit("The measure that was read is for %s and the partner is %s. %s" % (m.get("partner_id"), pid, NOTHING))
    faults = []
    if (m.get("period_start"), m.get("period_end")) != (period.get("period_start"), period.get("period_end")) or not m.get("measured_on"):
        faults.append("it is not for the period of the partner's figures, or gives no date it was taken on")
    levels = m.get("service_levels") if isinstance(m.get("service_levels"), list) else []
    agreed = [(x.get("term"), x.get("metric"), x.get("limit"), x.get("unit")) for x in contract.get("service_levels") or []]
    if not levels or [(x.get("term"), x.get("metric"), x.get("limit"), x.get("unit")) for x in levels] != agreed or len({a[0] for a in agreed}) != len(agreed):
        faults.append("its service levels are not those of the contract, each once, with the contract's limits")
    elif any(x.get("result") not in LEVEL_RESULTS or not x.get("metric_label") or not str(x.get("sentence") or "").startswith("%s:" % x["term"]) for x in levels):
        faults.append("a service level has no result of the system's three, or no sentence of its own")
    elif any((x["result"] == "cannot_tell") is not (x.get("measured") is None) for x in levels if x["metric"] != REPORT):
        faults.append("a service level that cannot be told carries a figure, or one that can be told carries none")
    elif any(not x.get("due_on") for x in levels if x["metric"] == REPORT):
        faults.append("the monthly report has no date it was due by")
    window = (contract.get("credentials_term") or {}).get("notice_window_days")
    term = (contract.get("credentials_term") or {}).get("term")
    held = [(c.get("credential_id"), c.get("expires_on")) for c in partner.get("credentials") or []]
    credentials = m.get("credentials") if isinstance(m.get("credentials"), list) else []
    if [(c.get("credential_id"), c.get("expires_on")) for c in credentials] != held or len({h[0] for h in held}) != len(held):
        faults.append("its credentials are not those of the partner, each once, with their expiry dates")
    elif any(c.get("result") not in CREDENTIAL_RESULTS or not c.get("sentence") or not c.get("kind_label") or not c.get("name")
             or c.get("term") != term or c.get("notice_window_days") != window for c in credentials) or (credentials and not _number(window)):
        faults.append("a credential has no result of the system's three, no sentence, or not the credentials term and the notice window of the contract")
    if not faults:
        not_met = [x["term"] for x in levels if x["result"] == "not_met"] + [c["credential_id"] for c in credentials if c["result"] == "expired"]
        cannot = [x["term"] for x in levels if x["result"] == "cannot_tell"]
        warnings = [c["credential_id"] for c in credentials if c["result"] == "expires_within_the_notice_window"]
        overall = "not_met" if not_met else "cannot_tell" if cannot else "warning" if warnings else "within"
        if [m.get("not_met"), m.get("cannot_tell"), m.get("warnings"), m.get("overall"), m.get("needs_a_person")] != [not_met, cannot, warnings, overall, bool(cannot)] or not m.get("overall_label"):
            faults.append("its overall result and its lists of items do not follow from its own results")
    if faults:
        raise SystemExit("The measure of %s was not accepted: %s. %s" % (pid, "; ".join(faults), NOTHING))
    return partner


def findings(measure):
    """One entry for each item the system lists as not met, as a warning or as one that cannot be told, in the system's
    order: the item, the result in the form the save asks for, and the system's sentence for it."""
    out = [(x["term"], x["result"], x["sentence"]) for x in measure["service_levels"] if x["result"] != "met"]
    out += [(c["credential_id"], "not_met" if c["result"] == "expired" else "warning", c["sentence"]) for c in measure["credentials"] if c["result"] != "valid"]
    return out


def suggested_step(measure):
    """The chat form's rule and no other: no action when the partner is within; ask for the missing figure when the
    overall result cannot be told; ask for the renewed credential on a warning, or when only credentials are not
    met; a review meeting when a service level is not met."""
    if measure["overall"] == "within":
        return "no_action"
    if measure["overall"] == "cannot_tell":
        return "ask_the_partner_for_the_missing_figure"
    if measure["overall"] == "warning" or not [x for x in measure["service_levels"] if x["result"] == "not_met"]:
        return "ask_for_the_renewed_credential"
    return "review_meeting_with_the_partner"


def first_line(partner):
    m = partner["measured"]
    return "%s: %s, %s, %s to %s, measured on %s." % (partner["partner_id"], partner.get("name", ""), partner.get("kind_label", ""),
                                                      long_date(m["period_start"]), long_date(m["period_end"]), long_date(m["measured_on"]))


def save_body(partner, asked_for=""):
    """The body of save_partner_review. The overall result, the findings and every sentence are the system's. A
    partner that is within has no findings and is saved like any other."""
    partner = checked_partner(partner, asked_for)
    m = partner["measured"]
    found = findings(m)
    return {"overall": m["overall"], "findings": [{"item": item, "result": result, "evidence": sentence} for item, result, sentence in found],
            "needs_a_person": "yes" if m["needs_a_person"] else "no", "suggested_step": suggested_step(m),
            "summary": " ".join([first_line(partner), "Overall: %s." % m["overall_label"]] + [sentence for _, _, sentence in found]),
            "drafted_by": AUTHOR}


def reason_line(partner):
    """Why, in the system's own sentences: each item not met, expired, warned or not told; or that everything is met,
    with each service level the system says is exactly on its limit."""
    m = partner["measured"]
    note = (partner["period"].get("note") or "").strip()
    parts = ["%s: %s" % ("Cannot tell" if x["result"] == "cannot_tell" else "Not met", x["sentence"] + (" " + note if x["result"] == "cannot_tell" and note else ""))
             for x in m["service_levels"] if x["result"] != "met"]
    parts += ["%s: %s, %s" % ("Expired" if c["result"] == "expired" else "Warning", c["credential_id"], c["sentence"]) for c in m["credentials"] if c["result"] != "valid"]
    if parts:
        return " ".join(parts)
    return "Every service level is met and every credential is valid." + "".join(
        " %s is exactly on the limit and is met." % x["term"] for x in m["service_levels"] if ON_THE_LIMIT in x["sentence"])


def proposal_line(partner):
    """The last line: one of the two the chat form allows for one partner."""
    m = partner["measured"]
    if m["overall"] == "within":
        return "Proposal: no action: %s is within its service levels and its credentials are valid" % partner["partner_id"]
    return "Proposal: for the supplier manager: %s; not met: %s; warning: %s; cannot tell, needs a person: %s" % (
        partner["partner_id"], ", ".join(m["not_met"]) or "none", ", ".join(m["warnings"]) or "none", ", ".join(m["cannot_tell"]) or "none")


def table_rows(partner):
    """The rows of the table for one partner, in two groups: the service levels, then the credentials. Each row:
    item, term, measured, limit, mark, note."""
    m, rows = partner["measured"], []
    note = (partner["period"].get("note") or "").strip()
    for x in m["service_levels"]:
        if x["metric"] == REPORT:
            measured = "received %s" % long_date(x["received_on"]) if x.get("received_on") else "not received"
            limit = "due by %s" % long_date(x["due_on"])
        else:
            measured = "not reported" if x["result"] == "cannot_tell" else figure(x["measured"], x["unit"])
            limit = figure(x["limit"], x["unit"])
        rows.append((x["metric_label"], x["term"], measured, limit, LEVEL_RESULTS[x["result"]],
                     x["sentence"] + (" " + note if x["result"] == "cannot_tell" and note else "")))
    for c in m["credentials"]:
        rows.append(("%s: %s (%s)" % (c["credential_id"], c["kind_label"], c["name"]), c["term"],
                     "%s %s" % ("expired" if c["result"] == "expired" else "expires", long_date(c["expires_on"])),
                     "notice window %s days" % c["notice_window_days"], CREDENTIAL_RESULTS[c["result"]], c["sentence"]))
    return rows


def render_reply(partner, saved):
    """The reply in the chat form's shape for one partner. It is written only when the system said the review was
    saved, and the system's own measure stored with the draft is the measure that was read."""
    partner, saved = checked_partner(partner), _loaded(saved)
    body, m = save_body(partner), partner["measured"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    pid = partner["partner_id"]
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The reinsurance and partners system did not say that the review of %s was saved. No reply was written." % pid)
    kept = [{k: f.get(k) for k in ("item", "result", "evidence")} for f in draft.get("findings") or [] if isinstance(f, dict)]
    own = draft.get("measured_by_the_system")
    if kept != body["findings"] or [draft.get(k) for k in DRAFT_FIELDS] != [body[k] for k in DRAFT_FIELDS] \
            or not isinstance(own, dict) or [own.get(k) for k in MEASURE_FIELDS] != [m[k] for k in MEASURE_FIELDS]:
        raise SystemExit("The saved review of %s, version %s, does not hold the results that were read, or the system's own measure stored with it "
                         "is not the measure that was read. No reply was written. Read the reviews saved on the partner before relying on any of them."
                         % (pid, draft["version"]))
    decide = {"within": "There is nothing for the supplier manager to decide.",
              "cannot_tell": "A person must get the missing figure before the service level can be measured. Nothing is assumed."}.get(
        m["overall"], "The supplier manager decides what follows from this review.")
    out = ["Summary", first_line(partner), "Overall: %s." % m["overall_label"], reason_line(partner), decide,
           "Saved: the review was saved as version %s." % draft["version"],
           "", "Draft partner review. For the supplier manager. Not issued.", "",
           "| # | Item | Term | Measured | Limit | Mark | Note |", "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s |" % (n, " | ".join(_plain(cell) for cell in row)) for n, row in enumerate(table_rows(partner), start=1)]
    return "\n".join(out + ["", proposal_line(partner)])


if __name__ == "__main__":
    # python step.py partner.json                       prints the body of the save
    # python step.py "a message that names PTN-8903"    prints the partner id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_partner_id(" ".join(sys.argv[1:])))
