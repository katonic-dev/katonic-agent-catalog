"""Legal, Regulatory Change Impact Note: rule changes RGC-5401 to RGC-5405 (lg_rule_changes) and the policy register
PLR-5451 to PLR-5458 (lg_policy_register), with the topic list and the rules RG-1 to RG-7. Every record is simulated: no
law, regulator, court, registry or person here is real. Every date is written as it reads for 30 Nov 2026 and built the
same number of days from the company date, so the data moves with the company date."""

from __future__ import annotations

from datetime import date

from .seed_legal_common import COMMERCIAL, GENERAL, LEGAL_OPS, PARALEGAL, PRIVACY, w

RG_RULES = [
    ("RG-1", "The topic list: data protection; records retention; anti-bribery; gifts and hospitality; health and safety; "
             "competition; employment; whistleblowing; export control. Each section of a rule change and each policy of "
             "the register names its topics from this list."),
    ("RG-2", "A policy is touched by a rule change when it shares a topic with a section of the change. Each section that "
             "touches it is named, with the policy's owner and its next review date."),
    ("RG-3", "A section whose topic is on the list and that no policy of the register covers is named: no policy."),
    ("RG-4", "Within 90 days: an in-force date on or after today and on or before today plus 90 days. Exactly 90 days "
             "ahead is within; 91 is not. Later: more than 90 days ahead. In force: before today."),
    ("RG-5", "A rule change whose in-force date is not recorded: when it applies cannot be told. Not recorded."),
    ("RG-6", "A section whose topic is not on the list: the rules hold nothing on it, and no policy is matched."),
    ("RG-7", "The note lists; the general counsel decides what changes and who changes it. No policy is changed."),
]
RULES = RG_RULES

TOPICS = ["data protection", "records retention", "anti-bribery", "gifts and hospitality", "health and safety",
          "competition", "employment", "whistleblowing", "export control"]


def policy_register(today: date) -> dict:
    def p(pid, title, owner, topics, review):
        return {"id": pid, "title": title, "owner_id": owner, "topics": topics, "next_review": w(today, review)}

    rows = [
        p("PLR-5451", "Data protection policy", PRIVACY, ["data protection"], "30 Jun 2027"),
        p("PLR-5452", "Records retention policy", LEGAL_OPS, ["records retention", "data protection"], "31 Mar 2027"),
        p("PLR-5453", "Anti-bribery policy", GENERAL, ["anti-bribery", "gifts and hospitality"], "30 Sep 2027"),
        p("PLR-5454", "Gifts and hospitality procedure", "EMP-3058", ["gifts and hospitality"], "31 Jan 2027"),
        p("PLR-5455", "Health and safety policy", "EMP-3028", ["health and safety"], "31 May 2027"),
        p("PLR-5456", "Competition law policy", COMMERCIAL, ["competition"], "31 Oct 2027"),
        p("PLR-5457", "Export control procedure", "EMP-3020", ["export control"], "30 Apr 2027"),
        p("PLR-5458", "Employment handbook", "EMP-3014", ["employment"], "31 Aug 2027"),
    ]
    return {x["id"]: x for x in rows}


def rule_changes(today: date) -> dict:
    def g(gid, title, regulator, published, in_force, sections, in_force_words=None):
        return {"id": gid, "title": title, "regulator": regulator, "published_on": w(today, published),
                "in_force_on": w(today, in_force) if in_force else None, "in_force_words": in_force_words,
                "sections": [{"ref": ref, "title": t, "topics": topics} for ref, t, topics in sections],
                "logged_by": PARALEGAL}

    rows = [
        g("RGC-5401", "Personal Data (Retention) Regulations", "the Meridia Data Commission", "20 Nov 2026", "1 Jul 2027",
          [("section 2", "Retention periods for personal data", ["records retention"]),
           ("section 3", "Requests for access to personal data", ["data protection"])]),
        g("RGC-5402", "Gifts to Public Officials Order", "the Meridia Integrity Office", "18 Nov 2026", "28 Feb 2027",
          [("article 1", "Gifts and hospitality to public officials", ["gifts and hospitality"])]),
        g("RGC-5403", "Workplace Reporting Act", "the Meridia Labour Inspectorate", "13 Nov 2026", "1 Sep 2027",
          [("section 4", "Protection of people who report wrongdoing", ["whistleblowing"]),
           ("section 5", "Records of working hours", ["employment"])]),
        g("RGC-5404", "Health and Safety (Racking) Rules", "the Meridia Safety Executive", "16 Nov 2026", None,
          [("rule 3", "Inspection of warehouse racking", ["health and safety"])],
          in_force_words="on a day the minister appoints"),
        g("RGC-5405", "Digital Asset Services Rules", "the Meridia Financial Authority", "25 Nov 2026", "1 Apr 2027",
          [("section 2", "Digital asset service providers", ["digital assets"])]),
    ]
    return {x["id"]: x for x in rows}


def build_regulatory(today: date) -> dict:
    return {"lg_rule_changes": rule_changes(today), "lg_policy_register": policy_register(today)}


def counts(d: dict) -> dict:
    return {"rule changes logged": len(d.get("lg_rule_changes", {}))}
