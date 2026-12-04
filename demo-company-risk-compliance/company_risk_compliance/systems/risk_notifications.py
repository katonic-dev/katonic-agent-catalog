"""Risk, the notifications part: the notification rules RX-NP-1 to RX-NP-5, the notification rule matrix (every regime
simulated) and the incident notification cases. One read gives the whole readiness pack: one line for each regime that
may apply, with each criterion against the facts held, the clock and when it runs out, the facts still missing, and the
regulator's form filled in from the facts. Nothing here decides to notify or sends anything.
"""

from datetime import datetime, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, usd
from ..seed_register import named
from ..seed_risk_notifications import ICT_CRITERIA
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("criteria met", "facts missing", "not met")
PROPOSALS = ("for the compliance officer, a regime's criteria are met on the facts held: decide whether to notify "
             "before its clock runs out",
             "for the incident owner, facts the criteria turn on are missing: find them before the clock runs out",
             "for the compliance officer, no regime's criteria are met on the facts held: confirm no notification is "
             "needed")
DRAFTS = {"pack_drafts": "notification_readiness_packs"}
TESTS = {"critical_service": lambda v: v is True, "clients_affected_pct": lambda v: v >= 10,
         "duration_hours": lambda v: v >= 24, "data_lost": lambda v: v is True,
         "economic_impact_usd": lambda v: v >= 100000, "territories": lambda v: v >= 2}
WORDS = {"critical_service": "critical service affected", "clients_affected_pct": "clients affected",
         "duration_hours": "duration", "data_lost": "data lost", "economic_impact_usd": "economic impact",
         "territories": "territories affected", "personal_data": "personal data involved",
         "records_affected": "records affected", "effect_on_people": "likely effect on the people"}


def shown(fact: str, v) -> str:
    if isinstance(v, bool):
        return "yes" if v else "no"
    if fact.endswith("_usd"):
        return usd(v)
    if fact.endswith("_pct"):
        return f"{v}%"
    if fact.endswith("_hours"):
        return f"{v} hours"
    return f"{v:,}" if isinstance(v, int) else str(v)


def later(iso: str, **delta) -> str:
    return (datetime.fromisoformat(iso) + timedelta(**delta)).isoformat(timespec="minutes")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def case_or_404(ident: str) -> dict:
        r = d().get("rk_notification_cases", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("incident notification case", ident.strip().upper(),
                            "The risk system holds no incident notification case with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def judge(c: dict, m: dict) -> tuple[str, list, list]:
        """The standing, the criteria in words, and the facts missing."""
        f = c["facts"]
        if m["id"] == "RXNM-1":
            parts = [("personal_data", f.get("personal_data"), f.get("personal_data") is True),
                     ("records_affected", f.get("records_affected"), (f.get("records_affected") or 0) > 0),
                     ("effect_on_people", f.get("effect_on_people"), f.get("effect_on_people") is not None)]
            said = [f"{WORDS[k]}: {shown(k, v) if v is not None else 'not known'}" for k, v, _ in parts]
            if f.get("personal_data") is False or f.get("records_affected") == 0:
                return "not met", said, []
            missing = [WORDS[k] for k, v, _ in parts if v is None]
            return ("facts missing" if missing else "criteria met"), said, missing
        if m["id"] == "RXNM-2":
            said, known, unknown = [], 0, []
            met = {}
            for label, k, words in ICT_CRITERIA:
                v = f.get(k)
                if v is None:
                    unknown.append(label)
                    said.append(f"{label}, {words}: not known")
                    continue
                met[label] = TESTS[k](v)
                said.append(f"{label}, {words}: {'met' if met[label] else 'not met'} ({shown(k, v)})")
            others = [lb for lb, _, _ in ICT_CRITERIA if lb != "C1"]
            worst = met.get("C1") is True and sum(1 for lb in others if met.get(lb)) >= 2
            best = met.get("C1", True) is not False and sum(1 for lb in others if met.get(lb, True)) >= 2
            said.append("major where C1 is met and at least two of C2 to C6")
            if worst:
                return "criteria met", said, []
            if not best:
                return "not met", said, []
            return "facts missing", said, [f"{lb} {w}" for lb, k, w in ICT_CRITERIA if lb in unknown]
        if m["id"] == "RXNM-3":
            days, danger = f.get("injury_days_off"), f.get("dangerous_occurrence")
            said = [f"more than 7 days off work: {days if days is not None else 'not known'}",
                    f"dangerous occurrence: {shown('x', danger) if danger is not None else 'not known'}"]
            if (days or 0) > 7 or danger is True:
                return "criteria met", said, []
            missing = [w for w, v in (("days off work", days), ("dangerous occurrence", danger)) if v is None]
            return ("facts missing" if missing else "not met"), said, missing
        loss = f.get("fraud_loss_usd")
        said = [f"a loss of USD 50,000.00 or more: {usd(loss) if loss is not None else 'not known'}"]
        if loss is None:
            return "facts missing", said, ["the loss"]
        return ("criteria met" if loss >= 50000 else "not met"), said, []

    def clock(c: dict, m: dict) -> str:
        if m["id"] == "RXNM-1":
            return f"from {long_time(c['aware_at'])}, it runs out on {long_time(later(c['aware_at'], hours=72))}"
        if m["id"] == "RXNM-2":
            last = later(c["aware_at"], hours=24)
            if c["classified_at"]:
                end = min(last, later(c["classified_at"], hours=4))
                return f"from classification on {long_time(c['classified_at'])}, it runs out on {long_time(end)}"
            return f"from {long_time(c['aware_at'])}, it runs out at the latest on {long_time(last)}"
        if m["id"] == "RXNM-3":
            return f"from {long_time(c['occurred_at'])}, it runs out on {long_time(later(c['occurred_at'], days=10))}"
        return f"from {long_time(c['aware_at'])}, it runs out on {long_time(later(c['aware_at'], days=5))}"

    def form(c: dict, m: dict) -> str:
        filled, blank = [], []
        for fl in m["form_fields"]:
            v = c["facts"].get(fl["fact"])
            if v is None:
                blank.append(fl["label"])
            else:
                filled.append(f"{fl['label']}: {shown(fl['fact'], v)}")
        return (f" Form filled: {'; '.join(filled)}." if filled else "") + \
            (f" Left blank: {join(blank)} (RX-NP-4)." if blank else " No field is blank (RX-NP-4).")

    def one(c: dict, m: dict) -> dict:
        standing, said, missing = judge(c, m)
        text = f"{m['regulator']}, {m['title']}. Criteria: {'; '.join(said)}."
        if standing == "not met":
            text += " Not met on the facts held."
        elif standing == "criteria met":
            text += f" Met on the facts held (RX-NP-2). The clock runs {m['clock']}: {clock(c, m)}." + form(c, m)
        else:
            text += (f" Facts missing: {join(missing)} (RX-NP-3). The clock runs {m['clock']}: {clock(c, m)}."
                     + form(c, m))
        return measure(m["id"], m["title"], standing, text, c["id"], missing=missing)

    def whole(c: dict) -> dict:
        regimes = [m for m in sorted(d()["rk_notification_matrix"].values(), key=lambda m: int(m["id"].split("-")[1]))
                   if set(m["kinds"]) & set(c["kinds"])]
        measures = [one(c, m) for m in regimes]
        facts = [("incident", f"{c['id']} {c['facts']['title']}"), ("reported by", c["department"]),
                 ("incident owner", named(d(), c["owner_id"])), ("occurred", long_time(c["occurred_at"])),
                 ("company aware", long_time(c["aware_at"])),
                 ("kinds", ", ".join(c["kinds"])), ("regimes looked at", str(len(measures))),
                 ("status", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system decides nothing and sends nothing: the compliance officer decides whether to "
                          "notify.")}

    @reg(app, "get", "/notifications/rules", "get_notification_rules", "Get the notification rules",
         "Read the notification rules RX-NP-1 to RX-NP-5, each with its id, title and words: the regimes looked at, "
         "criteria met, facts missing, the form, and that nothing is sent. It decides nothing.")
    def get_notification_rules():
        return listing(list(d().get("rk_notification_rules", {}).values()),
                       sentence="The notification rules are RX-NP-1 to RX-NP-5.")

    @reg(app, "get", "/notifications/matrix", "list_notification_matrix", "List the notification rule matrix",
         "List the notification rule matrix: one simulated regime each, with id, regulator, title, the kinds of incident "
         "it covers, its clock and its form fields. No filter. It reads only.")
    def list_notification_matrix():
        items = list(d().get("rk_notification_matrix", {}).values())
        return listing(items, sentence=f"The matrix holds {plural(len(items), 'regime')}.")

    cid_p = Path(..., description="The incident notification case's id, for example RXNC-9001.")

    @reg(app, "get", "/notification-cases/{notification_case_id}/review", "get_notification_case_review",
         "Get one incident notification case with every regime that may apply measured",
         "Read one incident notification case whole, in one call, with every regime of the matrix that may apply "
         "measured. First the case as reported: the department, the incident owner, the kinds of incident, when it "
         "occurred, when the company became aware and was classified, and the facts known so far. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (incident, reported by, incident "
         "owner, occurred, company aware, kinds, regimes looked at, status); and measures, one for each regime, each "
         "with a standing in the words of the marks (criteria met, facts missing, not met), a sentence with each "
         "criterion against the facts, the clock and when it runs out, the facts missing and the regulator's form "
         "filled in, and a source. The read decides nothing and sends nothing. An id the system does not hold answers "
         "404 with the id written out.")
    def get_notification_case_review(notification_case_id: str = cid_p):
        return whole(case_or_404(notification_case_id))

    draft_operations(app, st, path="/notification-cases/{notification_case_id}/packs", id_name="notification_case_id",
                     id_example="RXNC-9001", record_or_404=case_or_404, field="pack_drafts",
                     label="notification_readiness_packs", what="notification readiness pack",
                     list_op="list_notification_readiness_packs", save_op="save_notification_readiness_pack",
                     for_whom="compliance officer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a regime that may apply", model_name="NotificationReadinessPack",
                     unchanged="The incident and the matrix are unchanged; nothing is sent to any regulator.")
