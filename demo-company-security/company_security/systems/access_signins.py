"""Access security, the sign-in part: the sign-in risk rules SE-RS-1 to SE-RS-5 and the risky sign-in investigations.
One read measures every risk rule on one account's sign-ins in the investigation's window. It is about the account, not
the person. Nothing here revokes a session, resets a password or disables an account.
"""

from math import hypot

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_access_signins import (FAILURE_MINUTES, FAILURES, PROMPT_MINUTES, PROMPTS, SEEN_DAYS, TRAVEL_KMH)
from ..seed_common import days_between, long_date, long_time, minutes_between
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("risk found", "not enough records", "no risk found")
PROPOSALS = ("for the identity security engineer, confirm the sign-ins marked risk found with the account holder "
             "through a known channel",
             "for the identity security engineer, find the records the investigation lacks before it is closed",
             "for the identity security engineer, close the investigation with no risk found")
DRAFTS = {"note_drafts": "investigation_notes"}
RULE_IDS = ("SE-RS-1", "SE-RS-2", "SE-RS-3", "SE-RS-4", "SE-RS-5")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def investigation_or_404(ident: str) -> dict:
        r = d().get("ac_sign_in_investigations", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("sign-in investigation", ident.strip().upper(),
                            "Access security holds no sign-in investigation with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def place_words(s: dict) -> str:
        if not s["place"]:
            return f"{s['address']}, which the directory does not locate"
        p = d()["ac_places"][s["place"]]
        return f"{s['address']} in {p['name']}, {p['country']}"

    def whole(inv: dict) -> dict:
        acc = d()["ac_accounts"][inv["account_id"]]
        start, end = inv["window_from"], inv["window_to"]
        rows = sorted((s for s in d().get("ac_sign_ins", {}).values()
                       if s["account_id"] == acc["id"] and start <= s["at"] <= end), key=lambda s: (s["at"], s["id"]))
        ok = [s for s in rows if s["result"] == "success"]
        rules = d()["ac_sign_in_rules"]

        def m(rid, standing, sentence, source):
            return measure(rid, rules[rid]["title"], standing, sentence, source or "-")

        out = []
        # SE-RS-1 new country
        seen = {c["country"] for c in acc["countries_seen"] if 0 <= days_between(c["last_seen_on"], start[:10]) <= SEEN_DAYS}
        unlocated = [s for s in ok if not s["place"]]
        new = [s for s in ok if s["place"] and d()["ac_places"][s["place"]]["country"] not in seen]
        if new:
            out.append(m("SE-RS-1", "risk found", "; ".join(
                f"{s['id']} {long_time(s['at'])} succeeded from {place_words(s)}, a country the account was not seen in "
                f"during the {SEEN_DAYS} days before the window" for s in new) + f". Countries seen: {join(sorted(seen))}.",
                join(s["id"] for s in new)))
        elif unlocated:
            out.append(m("SE-RS-1", "not enough records", "; ".join(
                f"{s['id']} {long_time(s['at'])} succeeded from {place_words(s)}, so its country is not known"
                for s in unlocated) + f". The other successful sign-ins are from countries seen: {join(sorted(seen))}.",
                join(s["id"] for s in unlocated)))
        else:
            out.append(m("SE-RS-1", "no risk found", f"Every successful sign-in in the window is from a country the "
                         f"account was seen in during the {SEEN_DAYS} days before: {join(sorted(seen))}.",
                         join(s["id"] for s in ok)))
        # SE-RS-2 impossible travel
        legs, gaps, fast = [], [], []
        for a, b in zip(ok, ok[1:]):
            if not a["place"] or not b["place"]:
                gaps.append(f"{a['id']} to {b['id']}")
                continue
            pa, pb = d()["ac_places"][a["place"]], d()["ac_places"][b["place"]]
            km = round(hypot(pa["east_km"] - pb["east_km"], pa["north_km"] - pb["north_km"]))
            mins = minutes_between(a["at"], b["at"])
            speed = km * 60 / mins if mins else float("inf")
            words = (f"{a['id']} {a['place']} to {b['id']} {b['place']}: {km} km in {mins} minutes"
                     + (f", {round(speed)} km an hour" if mins else ""))
            if speed > TRAVEL_KMH:
                fast.append(words)
            elif speed == TRAVEL_KMH:
                legs.append(words + ", exactly the 900 km an hour that is not a risk")
            else:
                legs.append(words)
        if fast:
            out.append(m("SE-RS-2", "risk found", "; ".join(fast) + ", faster than the 900 km an hour a journey allows.",
                         join(s["id"] for s in ok)))
        elif gaps:
            out.append(m("SE-RS-2", "not enough records", "The distance cannot be worked out for "
                         + join(gaps) + ", as a place is not located." + (" " + "; ".join(legs) + "." if legs else ""),
                         join(s["id"] for s in ok)))
        else:
            out.append(m("SE-RS-2", "no risk found", ("; ".join(legs) + ". No two sign-ins in a row are further apart "
                         "than 900 km an hour allows.") if legs else "There are fewer than two successful sign-ins in "
                         "the window.", join(s["id"] for s in ok)))
        # SE-RS-3 repeated prompts
        hits = []
        for s in rows:
            if s["result"] == "prompt approved":
                denied = [x for x in rows if x["result"] == "prompt denied" and x["at"] <= s["at"]
                          and minutes_between(x["at"], s["at"]) <= PROMPT_MINUTES]
                if len(denied) >= PROMPTS:
                    exact = ", exactly the three that count" if len(denied) == PROMPTS else ""
                    hits.append((s, denied, exact))
        if hits:
            out.append(m("SE-RS-3", "risk found", "; ".join(
                f"{len(dn)} prompts denied ({join(x['id'] for x in dn)}) in the {PROMPT_MINUTES} minutes before "
                f"{s['id']} was approved at {long_time(s['at'])}{exact}" for s, dn, exact in hits) + ".",
                join(s["id"] for s, _, _ in hits)))
        else:
            n = sum(1 for s in rows if s["result"] == "prompt denied")
            out.append(m("SE-RS-3", "no risk found", f"{n} prompts denied in the window, and no approved prompt follows "
                         "three or more denied ones within 10 minutes.", "-"))
        # SE-RS-4 unmanaged device
        unmanaged = [s for s in ok if not s["managed_device"]]
        if unmanaged:
            out.append(m("SE-RS-4", "risk found", "; ".join(f"{s['id']} {long_time(s['at'])} succeeded from {s['device']}, "
                         "a device the company does not manage" for s in unmanaged) + ".",
                         join(s["id"] for s in unmanaged)))
        else:
            out.append(m("SE-RS-4", "no risk found", "Every successful sign-in in the window is from a device the company "
                         f"manages: {join(sorted({s['device'] for s in ok}))}." if ok else "There is no successful "
                         "sign-in in the window.", join(s["id"] for s in ok)))
        # SE-RS-5 many failures
        fails = [s for s in rows if s["result"] == "failure"]
        best = []
        for i, s in enumerate(fails):
            run = [x for x in fails[i:] if minutes_between(s["at"], x["at"]) < FAILURE_MINUTES]
            if len(run) > len(best):
                best = run
        if len(best) >= FAILURES:
            exact = ", exactly the ten that count" if len(best) == FAILURES else ""
            succeeded = [s for s in ok if s["address"] == best[0]["address"]]
            out.append(m("SE-RS-5", "risk found", f"{len(best)} failed sign-ins from {best[0]['address']} between "
                         f"{long_time(best[0]['at'])} and {long_time(best[-1]['at'])}, within {FAILURE_MINUTES} "
                         f"minutes{exact}. " + ("A sign-in from that address then succeeded." if succeeded else
                                                "No sign-in from that address succeeded."),
                         f"{best[0]['id']} to {best[-1]['id']}"))
        else:
            out.append(m("SE-RS-5", "no risk found", f"{len(fails)} failed sign-ins in the window, fewer than ten within "
                         f"{FAILURE_MINUTES} minutes.", "-"))
        holder = named(d(), acc["employee_id"])
        facts = [("account", f"{acc['user_name']}, a {acc['kind']} account of {holder}"),
                 ("window", f"{long_time(start)} to {long_time(end)}"),
                 ("sign-in records in the window", str(len(rows))), ("successful sign-ins", str(len(ok))),
                 ("status", inv["status"])]
        return {**received_only(inv, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, out,
            decision_note="The system revokes nothing and draws no conclusion about the person: the identity "
                          "security engineer decides.")}

    @reg(app, "get", "/sign-in-investigations/rules", "get_sign_in_risk_rules", "Get the sign-in risk rules",
         "Read the sign-in risk rules SE-RS-1 to SE-RS-5 of the access control standard, each with its id, title and "
         "words, with the limits they use: 90 days for a country seen, 900 km an hour, three prompts in 10 minutes and "
         "ten failures in 60 minutes. It measures no sign-in.")
    def get_sign_in_risk_rules():
        return listing(list(d().get("ac_sign_in_rules", {}).values()), seen_days=SEEN_DAYS, travel_kmh=TRAVEL_KMH,
                       prompts=PROMPTS, prompt_minutes=PROMPT_MINUTES, failures=FAILURES,
                       failure_minutes=FAILURE_MINUTES,
                       sentence="The sign-in risk rules are SE-RS-1 to SE-RS-5.")

    iid_p = Path(..., description="The investigation's id, for example SERI-8201.")

    @reg(app, "get", "/sign-in-investigations/{investigation_id}/risk", "get_sign_in_investigation_risk",
         "Get one sign-in investigation with every risk rule measured",
         "Read one risky sign-in investigation whole, in one call, with the sign-in risk rules measured on the account's "
         "sign-ins in its window. First the investigation as held: the account and the window. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (account, window, sign-in records "
         "in the window, successful sign-ins, status); and measures, one for each rule SE-RS-1 to SE-RS-5 in order, each "
         "with the rule's title, a standing in the words of the marks (risk found, not enough records, no risk found), a "
         "sentence with the sign-ins, places, distances, prompts or failures it turns on, a source and the facts. "
         "Exactly 900 km an hour is not a risk; exactly three denied prompts and exactly ten failures are. It is about "
         "the account, not the person. The read changes nothing. An id the system does not hold answers 404 with the "
         "id written out.")
    def get_sign_in_investigation_risk(investigation_id: str = iid_p):
        return whole(investigation_or_404(investigation_id))

    draft_operations(app, st, path="/sign-in-investigations/{investigation_id}/notes", id_name="investigation_id",
                     id_example="SERI-8201", record_or_404=investigation_or_404, field="note_drafts",
                     label="investigation_notes", what="investigation note", list_op="list_investigation_notes",
                     save_op="save_investigation_note", for_whom="identity security engineer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a sign-in risk rule", model_name="InvestigationNote",
                     unchanged="The investigation and the account are unchanged; no session is ended, no password is "
                               "reset and no account is disabled.")
