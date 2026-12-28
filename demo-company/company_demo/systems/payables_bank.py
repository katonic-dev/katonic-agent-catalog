"""Payables, part 2: vendor bank details and bank change requests with the vendor rules VB-1 to VB-9 (Vendor Bank Change
Check), registered on the payables app.

For a request the system works out whether it came by email only, whether a callback to the number on file is recorded,
whether the new bank country differs from the vendor's, each open invoice to the vendor with its due date and the working
days from today to it, the bank changes applied in the last 90 days, whether the sender's email domain differs from the one
on file, the holder, and where two records give different account details. The check is saved as a draft. Nothing here
changes a bank detail, holds a payment or calls anyone. Only the last four digits of any account are given.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import add_working_days, days_between, working_days_after
from ..seed_registry import named, vendor_of
from .payables_shared import (Author, NeededText, clean_proposal, ending, found, join, long_date, long_time, looked_for,
                              masked, measure, money, plural, read_date, received_only, standings_sentence)

DRAFTS = {"check_drafts": "bank_change_checks"}
MARK = Literal["control point", "signal", "not seen", "met", "not met", "does not apply", "disagree", "rules silent"]
NO_SIGNAL = "for the vendor master team lead, no signal found"
SIGNALS = "for the vendor master team lead, signals to weigh"
CALLBACK = "back to the vendor master team for a callback to the number on file"
DISAGREE = "for the vendor master team lead, the records disagree"
SILENT = "for the vendor master team lead, the rules do not cover it"
PROPOSAL = Literal["for the vendor master team lead, no signal found", "for the vendor master team lead, signals to weigh",
                   "back to the vendor master team for a callback to the number on file",
                   "for the vendor master team lead, the records disagree",
                   "for the vendor master team lead, the rules do not cover it"]
REPLACE = "replace the account on file"
DUE_WITHIN_WORKING_DAYS = 5
CHANGE_WITHIN_DAYS = 90
WEIGH = "The signals are records to weigh. They say nothing about who sent the request or why."


class CheckRow(ForgivingModel):
    signal: NeededText = Field(..., min_length=1, description="The change asked, or the signal the row is about (how the request came, "
                                                       "the callback, the bank country, a payment due, an earlier change, the "
                                                       "email domain, the holder, two records). Never a hyphen.")
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with dates, working days and amounts as the system gave them and only the last "
        "four digits of any account. Where nothing was found, say so in plain words."))
    rule: str = Field("-", description="The vendor rule, VB-1 to VB-9. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: control point, signal, not seen, met, not met, does not apply, disagree, rules "
                                        "silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class BankChangeCheck(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="The change asked first, marked control point, then one row for "
                                                                "each vendor rule.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the vendor master team lead, the rules do not cover it; for the vendor master team lead, "
        "the records disagree; back to the vendor master team for a callback to the number on file; for the vendor master "
        "team lead, signals to weigh; for the vendor master team lead, no signal found. Send the words without the word "
        "Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the vendor master team lead. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def acct_text(a: dict) -> str:
    return f"the account ending {ending(a.get('account_number'))} at {a.get('bank')}, {a.get('bank_country')}"


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    bcr_p = Path(..., description="The bank change request's id, for example BCR-7401.")

    def request_or_404(request_id: str) -> dict:
        x = d().get("ap_bank_change_requests", {}).get(request_id.strip().upper())
        if x is None:
            raise not_found("bank change request", request_id.strip().upper(),
                            "The payables system holds no bank change request with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return x

    def details_of(vendor_id) -> dict:
        return next((x for x in d().get("ap_vendor_bank_details", {}).values() if x.get("vendor_id") == vendor_id), {})

    def run_of(invoice_id) -> str | None:
        return next((r["id"] for r in d().get("ap_payment_runs", {}).values()
                     if any(invoice_id in p.get("invoice_ids", []) for p in r.get("payments", []))), None)

    def open_invoices(vendor_id) -> list[dict]:
        out = []
        for o in d().get("ap_invoices", {}).values():
            if o.get("vendor_id") != vendor_id or o.get("state") == "paid" or o.get("kind") != "invoice":
                continue
            wd = working_days_after(today(), o["due_date"]) if o["due_date"] >= today() else -working_days_after(o["due_date"], today())
            out.append({"id": o["id"], "gross": o["gross"], "due_date": o["due_date"], "due_date_written_out": long_date(o["due_date"]),
                        "working_days_from_today": wd, "state": o["state"], "payment_run": run_of(o["id"])})
        return sorted(out, key=lambda o: o["due_date"])

    def changes_applied(vendor_id) -> list[dict]:
        out = [{"request_id": r["id"], "applied_on": r["applied_on"], "applied_on_written_out": long_date(r["applied_on"]),
                "days_before_today": days_between(r["applied_on"], today()), "applied_by": r.get("applied_by")}
               for r in d().get("ap_bank_change_requests", {}).values()
               if r.get("vendor_id") == vendor_id and r.get("state") == "applied" and r.get("applied_on")]
        return sorted(out, key=lambda c: c["days_before_today"])

    def check_of(x: dict) -> dict:
        vendor = vendor_of(d(), x.get("vendor_id")) or {}
        det = details_of(x.get("vendor_id"))
        on_file = det.get("account_on_file") or {}
        phone = det.get("phone_on_file")
        docs = x.get("documents", [])
        asked = []
        for doc in docs:
            a = doc.get("account") or {}
            if a and all(a.get("account_number") != b.get("account_number") for b in asked):
                asked.append(a)
        rows: list[dict] = []
        replace = x.get("asks") == REPLACE
        # the change asked
        file_text = (f"On file: {acct_text(on_file)}, holder {on_file.get('holder')}, since "
                     f"{long_date(on_file['effective_from'])}." if on_file else "No account is on file.")
        ask_word = "Asked for" if replace else "The request asks to " + x.get("asks", "") + ":"
        asked_text = " ".join(f"{ask_word} {acct_text(a)}, holder {a.get('holder')} (by the {doc.get('kind')})."
                              for doc in docs for a in [doc.get("account") or {}] if a)
        rows.append(measure("The change asked", "-", "control point", f"{file_text} {asked_text}",
                            "the request and the account on file", accounts_asked=[masked(a) for a in asked]))
        # VB-1
        email = x.get("channel") == "email"
        attached = [doc["kind"] for doc in docs if doc.get("kind") != "email text"]
        if email:
            rows.append(measure("How the request came", "VB-1", "signal",
                                f"By email from {x.get('sender_email')}, received {long_time(x['received_at'])}"
                                + (f", with a {join(attached)} attached" if attached else ", no form") + ": email only.",
                                "the request", channel=x.get("channel")))
        else:
            rows.append(measure("How the request came", "VB-1", "met",
                                f"Through the {x.get('channel')}, received {long_time(x['received_at'])}"
                                + (f", a {join(attached)}" if attached else "") + ".", "the request", channel=x.get("channel")))
        # VB-2
        calls = x.get("callbacks", [])
        to_file = [c for c in calls if phone and c.get("number_called") == phone]
        call_text = " ".join(f"{named(d(), c['called_by'])} called {c['number_called']} ({c['where_the_number_came_from']}) on "
                             f"{long_time(c['called_at'])}; {c['answered_by']} answered and confirmed {c['what_was_confirmed']}."
                             for c in calls)
        if to_file:
            rows.append(measure("Callback", "VB-2", "met", f"{call_text} The number on file is {phone}.",
                                "the callback records", callback_to_the_number_on_file=True))
        else:
            reason = ("No call is recorded." if not calls else
                      f"No call to the number on file, {phone}, is recorded: the call went to a number given in the request.")
            rows.append(measure("Callback", "VB-2", "not met", f"{call_text} {reason}".strip(), "the callback records",
                                callback_to_the_number_on_file=False))
        # VB-3
        other = [a for a in asked if a.get("bank_country") != vendor.get("country")]
        rows.append(measure("Bank country", "VB-3", "signal" if other else "not seen",
                            (" ".join(f"{acct_text(a)[0].upper()}{acct_text(a)[1:]}: {a.get('bank_country')} against the vendor's country on file, "
                                      f"{vendor.get('country')}." for a in other)) if other else
                            f"The account asked for is in {join(sorted({a.get('bank_country') for a in asked}))}, the vendor's "
                            f"country on file.", "the request and the register",
                            new_bank_country_differs=bool(other)))
        # VB-4
        last_day = add_working_days(today(), DUE_WITHIN_WORKING_DAYS)
        invoices = open_invoices(x.get("vendor_id"))
        due = [o for o in invoices if o["due_date"] <= last_day]

        def inv_text(o):
            run = f", in the run {o['payment_run']}" if o["payment_run"] else ", in no proposed run"
            wd = o["working_days_from_today"]
            if wd > DUE_WITHIN_WORKING_DAYS:
                days = f"the {ordinal(wd)} working day after today"
            elif o["due_date"] > last_day:  # due on a day that is no working day, before the 6th one
                days = "after the 5th working day after today"
            else:
                days = plural(wd, "working day") if wd >= 0 else f"past due by {plural(-wd, 'working day')}"
            return f"{o['id']}, {money(o['gross'])}, due {o['due_date_written_out']}, {days}{run}"

        if due:
            rows.append(measure("Payment due soon", "VB-4", "signal",
                                "; ".join(inv_text(o) for o in due) + f". The 5th working day after today is "
                                f"{long_date(last_day)}.", "the open invoices", open_invoices=invoices))
        else:
            rows.append(measure("Payment due soon", "VB-4", "not seen",
                                ("; ".join(inv_text(o) for o in invoices) + f". Nothing falls due up to and including the 5th "
                                 f"working day after today, {long_date(last_day)}." if invoices else
                                 "No open invoice to the vendor."), "the open invoices", open_invoices=invoices))
        # VB-5
        changes = changes_applied(x.get("vendor_id"))
        recent = [c for c in changes if c["days_before_today"] <= CHANGE_WITHIN_DAYS]
        if recent:
            rows.append(measure("Earlier change", "VB-5", "signal",
                                "; ".join(f"A change applied on {c['applied_on_written_out']} under {c['request_id']}, "
                                          f"{c['days_before_today']} days before today"
                                          + (", exactly on the limit" if c["days_before_today"] == CHANGE_WITHIN_DAYS else "")
                                          for c in recent) + ".", "the bank change requests", changes=changes))
        else:
            rows.append(measure("Earlier change", "VB-5", "not seen",
                                ("No change applied in the last 90 days. " + "; ".join(
                                    f"The change of {c['applied_on_written_out']} under {c['request_id']} is "
                                    f"{c['days_before_today']} days before today"
                                    + (", one over the limit" if c["days_before_today"] == CHANGE_WITHIN_DAYS + 1 else "")
                                    for c in changes[:1]) + ("." if changes else "")).strip(),
                                "the bank change requests", changes=changes))
        # VB-6
        if email:
            domain = (x.get("sender_email") or "").split("@")[-1].lower()
            differs = domain != str(vendor.get("email_domain", "")).lower()
            rows.append(measure("Email domain", "VB-6", "signal" if differs else "not seen",
                                f"The sender's domain is {domain}; the domain on file is {vendor.get('email_domain')}"
                                + (": not the same." if differs else ": the same."), "the request and the register",
                                sender_domain_differs=differs))
        else:
            rows.append(measure("Email domain", "VB-6", "does not apply",
                                f"The request came through the {x.get('channel')}, not by email.", "the request"))
        # VB-7
        holders = sorted({a.get("holder") for a in asked})
        other_holders = [h for h in holders if h != vendor.get("name")]
        rows.append(measure("Account holder", "VB-7", "signal" if other_holders else "met",
                            (f"The holder on the request is {join(other_holders)}; the vendor's name on file is "
                             f"{vendor.get('name')}." if other_holders else
                             f"The holder on the request is {vendor.get('name')}, the vendor's name on file."),
                            "the request and the register"))
        # VB-8
        by_record = [(doc.get("kind"), ending((doc.get("account") or {}).get("account_number")),
                      (doc.get("account") or {}).get("bank")) for doc in docs if doc.get("account")]
        by_record += [("callback record", c["account_ending_confirmed"], None) for c in calls if c.get("account_ending_confirmed")]
        endings = {e for _, e, _ in by_record}
        if len(endings) > 1:
            rows.append(measure("Two records", "VB-8", "disagree",
                                "; ".join(f"{k[0].upper()}{k[1:]}: the account ending {e}" + (f" at {b}" if b else "")
                                          for k, e, b in by_record)
                                + ". Each after its record; neither is chosen.", "the documents and the callback records",
                                by_record=[{"record": k, "account_ending": e} for k, e, _ in by_record]))
        else:
            rows.append(measure("Two records", "VB-8", "not seen",
                                "The records of the request give the same account details." if len(by_record) > 1 else
                                "Only one record of the request gives account details.", "the documents and the callback records"))
        # VB-9
        if replace:
            rows.append(measure("What the request asks", "VB-9", "met", "The request asks to replace the account on file: the "
                                                                         "rules cover it.", "the request"))
        else:
            rows.append(measure("What the request asks", "VB-9", "rules silent",
                                f"The request asks to {x.get('asks')}. The rules cover a request to replace the account on "
                                "file, not this: the rules hold nothing for it.", "the request"))
        standings = {r["rule"]: r["standing"] for r in rows}
        all_marks = [r["standing"] for r in rows]
        if "rules silent" in all_marks:
            proposal = SILENT
        elif "disagree" in all_marks:
            proposal = DISAGREE
        elif standings.get("VB-2") == "not met":
            proposal = CALLBACK
        elif "signal" in all_marks:
            proposal = SIGNALS
        else:
            proposal = NO_SIGNAL
        return {"rows": rows, "proposal": proposal, "vendor": vendor, "details": det, "invoices": invoices, "changes": changes,
                "asked": asked, "email": email, "to_file": bool(to_file)}

    def whole(x: dict) -> dict:
        m = check_of(x)
        det = m["details"]
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        return {**received_only(x, DRAFTS), "added_by_the_company": {
            "vendor": m["vendor"] or None,
            "account_on_file": masked(det.get("account_on_file")),
            "phone_on_file": det.get("phone_on_file"),
            "received_at_written_out": long_time(x["received_at"]),
            "channel_is_email_only": m["email"],
            "callback_to_the_number_on_file_recorded": m["to_file"],
            "open_invoices": m["invoices"],
            "changes_applied_in_the_last_90_days": [c for c in m["changes"] if c["days_before_today"] <= CHANGE_WITHIN_DAYS],
            "changes_applied_earlier": [c for c in m["changes"] if c["days_before_today"] > CHANGE_WITHIN_DAYS],
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "rules_silent_sentence": " ".join(silent) if silent else "The vendor rules cover this request.",
            "proposal_the_rules_give": m["proposal"],
            "note": f"{WEIGH} The system changes no bank detail, holds no payment and calls no one. The vendor master team "
                    "lead decides. Only the last four digits of any account are given.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/vendors/{vendor_id}/bank-details", "get_vendor_bank_details", "Get a vendor's account on file",
         "Read the bank details on file for one vendor: the account on file (holder, bank, bank country, the last four digits "
         "as account_ending, the date it took effect, and the change request that applied it), the earlier accounts with the "
         "dates each was on file, and the phone number on file. Full account numbers are never given. A vendor with no details "
         "held answers 404 with the id written out. It reads only.")
    def get_vendor_bank_details(vendor_id: str = Path(..., description="The vendor id, for example VEN-501.")):
        det = details_of(vendor_id.strip().upper())
        if not det:
            raise not_found("bank details for vendor", vendor_id.strip().upper(), "The payables system holds no bank details "
                                                                                  "for that vendor. Nothing else was looked up.")
        return {**masked(det), "added_by_the_company": {"vendor": named(d(), det["vendor_id"]),
                                                        "on_file_since": long_date(det["account_on_file"]["effective_from"])}}

    @reg(app, "get", "/bank-change-requests", "list_bank_change_requests", "List or search the bank change requests",
         "List the bank change requests as held: id, vendor_id, channel (vendor portal, signed form by post, email), "
         "received_at, logged_by, sender_email, asks, documents and callbacks (only the last four digits of any account), "
         "state (open or applied), applied_on and applied_by. Filters, all optional: a vendor, a state, and the date received "
         "(YYYY-MM-DD or 1 Dec 2026; today or a hyphen is the company date; leave it out for every date). A search that finds "
         "nothing answers 200 with an empty list and a sentence. Saved checks are not listed: drafts_on_file counts them. It "
         "reads only.")
    def list_bank_change_requests(vendor_id: str | None = Query(None, description="Only this vendor's requests, for example VEN-505."),
                                  state: str | None = Query(None, description="open or applied."),
                                  received_on: str | None = Query(None, description="Only requests received on this date. Today or a hyphen is the company date.")):
        day, read = read_date(received_on, st.settings.company_today) if received_on is not None else (None, None)
        items = [received_only(x, DRAFTS) for x in d().get("ap_bank_change_requests", {}).values()
                 if (not vendor_id or x.get("vendor_id") == vendor_id.strip().upper())
                 and (not state or x.get("state") == state.strip().lower())
                 and (not day or x.get("received_at", "")[:10] == day)]
        out = found(items, looked_for(set(), vendor=vendor_id, state=state, received_on=long_date(day) if day else None),
                    "bank change request")
        if read:
            out["date_read"], out["date_read_sentence"] = day, read
        return out

    @reg(app, "get", "/bank-change-requests/{request_id}", "get_bank_change_request", "Get one bank change request as held",
         "Read one bank change request as held, with the fields the list gives and only the last four digits of any account. "
         "Nothing is worked out here: the check read does that. Saved checks are not part of this read: drafts_on_file only "
         "counts them. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_bank_change_request(request_id: str = bcr_p):
        return received_only(request_or_404(request_id), DRAFTS)

    @reg(app, "get", "/bank-change-requests/{request_id}/check", "get_bank_change_check",
         "Get one bank change request with every vendor rule worked out",
         "Read one bank change request whole, in one call. First the request as held: the vendor, how it came, when it was "
         "received, who logged it, the sender's email address where it came by email, what it asks, each document with the "
         "account details it gives, and each callback record (the number called and where it came from, who called, when, "
         "who answered, what was confirmed). Then, under added_by_the_company: the vendor from the register with its country "
         "and email domain; the account on file with the date it took effect and the phone number on file; whether the channel "
         "is email only; whether a callback to the number on file is recorded; each open invoice to the vendor with its due "
         "date, the working days from today to it (Saturdays, Sundays and the holidays of Meridia left out) and the payment run "
         "it is in; the changes applied in the last 90 days with their days before today (a change applied 90 days before is "
         "inside; 91 is not); rule_measures, the change asked first (control point) then one row for each rule VB-1 to VB-9, "
         "each with a standing in the words of the marks (control point, signal, not seen, met, not met, does not apply, "
         "disagree, rules silent), a sentence and a source. A payment due up to and including the 5th working day after today "
         "is inside VB-4. Then proposal_the_rules_give. Only the last four digits of any account are given. The signals are "
         "records to weigh and say nothing about who sent the request or why. It changes nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_bank_change_check(request_id: str = bcr_p):
        return whole(request_or_404(request_id))

    @reg(app, "get", "/bank-change-requests/{request_id}/checks", "list_bank_change_checks",
         "List the bank change checks saved on a request",
         "Read every check saved on one request, oldest first, each with its version number, who wrote it and when, its rows, "
         "its proposal and its summary. A saved check changes nothing. With none saved the list is empty and a sentence says "
         "so. An id the system does not hold answers 404 with the id written out. It reads only.")
    def list_bank_change_checks(request_id: str = bcr_p):
        x = request_or_404(request_id)
        items = x.get("check_drafts", [])
        return {"count": len(items), "items": items, "request_id": x["id"],
                "sentence": f"{plural(len(items), 'check')} saved on {x['id']}." if items else f"No check is saved on {x['id']}."}

    @reg(app, "post", "/bank-change-requests/{request_id}/checks", "save_bank_change_check",
         "Save a bank change check for the vendor master team lead (draft)",
         "Save the check of one request: the change asked first (control point), then one row for each vendor rule, each with "
         "the signal, what the records show (only the last four digits of any account), the rule and a mark (control point, "
         "signal, not seen, met, not met, does not apply, disagree, rules silent), then the proposal (for the vendor master "
         "team lead, no signal found; for the vendor master team lead, signals to weigh; back to the vendor master team for a "
         "callback to the number on file; for the vendor master team lead, the records disagree; for the vendor master team "
         "lead, the rules do not cover it) and an optional summary. This is a draft: stored with who wrote it, a time and a "
         "version number, with earlier versions kept. It changes no bank detail, holds no payment and calls no one. Refused "
         "with 422, and nothing saved, when a mark or the proposal is not one of the words above, no row is sent or "
         "a text a row needs is blank or a hyphen. An id the "
         "system does not hold answers 404 and nothing is saved.")
    def save_bank_change_check(body: BankChangeCheck, request_id: str = bcr_p):
        x = request_or_404(request_id)
        v = st.add_draft(x, "check_drafts", {"request_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                             "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": x["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {x['id']}. No bank detail was changed and no payment held."}
