"""Seed data, part 1: policy wordings with numbered clauses, and policies with their schedules and endorsements."""

from __future__ import annotations

from .company import C

import copy
from datetime import date, timedelta

HOME_COUNTRY = C.country


def d_ago(today: date, n: int) -> str:
    return (today - timedelta(days=n)).isoformat()


def d_ahead(today: date, n: int) -> str:
    return (today + timedelta(days=n)).isoformat()


def years_from(day: date, years: int) -> date:
    """The same day so many years on, or so many years back when the number is below zero. From 29 February it is
    28 February when that year has no 29 February, so every insurer date builds the company."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return day.replace(year=day.year + years, day=28)


def long_date(iso: str) -> str:
    day = date.fromisoformat(iso)
    month = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")[day.month - 1]
    return f"{day.day} {month} {day.year}"


def _clauses(rows):
    return [{"clause": number, "section": section, "heading": heading, "text": text} for number, section, heading, text in rows]


WORDINGS = {
    "TMI-MOT-01": {
        "wording_id": "TMI-MOT-01", "title": "Private Motor Policy Wording", "version": "3", "product": "private_motor",
        "how_to_read": "Section 1 says what is covered. Section 2 says what is not covered. Section 3 gives the most that is paid. "
                       "Section 4 gives the deductible. Section 5 gives the conditions. Amounts in the policy schedule apply where a "
                       "clause says so. The wording covers nothing it does not name.",
        "clauses": _clauses([
            ("1.1", "What is covered", "Loss or damage", "We pay for accidental loss of or damage to the insured vehicle."),
            ("1.2", "What is covered", "Theft", "We pay for loss of or damage to the insured vehicle by theft or attempted theft."),
            ("1.3", "What is covered", "Damage to other people's property",
             "We pay what you are legally liable to pay for damage to another person's property caused by an accident involving the "
             "insured vehicle, up to the third party property limit in the schedule."),
            ("1.4", "What is covered", "Windscreen and glass", "We pay to repair or replace broken glass in the windscreen or windows of the insured vehicle."),
            ("1.5", "What is covered", "Hire car",
             "While the insured vehicle is being repaired after loss or damage we cover, or after its theft, we pay for a hire car."),
            ("1.6", "What is covered", "Personal belongings",
             "We pay for loss of or damage to personal belongings in the insured vehicle caused by an accident, fire, theft or attempted theft."),
            ("1.7", "What is covered", "Injury to other people",
             "We pay what you are legally liable to pay for the death of, or injury to, another person caused by an accident involving "
             "the insured vehicle."),
            ("2.1", "What is not covered", "No valid licence", "Loss or damage while the insured vehicle is driven by a person who does not hold a valid driving licence."),
            ("2.2", "What is not covered", "Wear and tear",
             "Wear and tear, mechanical or electrical breakdown, and damage to tyres by braking, punctures, cuts or bursts."),
            ("2.3", "What is not covered", "Hire or reward", "Loss or damage while the insured vehicle is used for hire or reward, or for racing or pace-making."),
            ("2.4", "What is not covered", "Alcohol or drugs", "Loss or damage while the driver is over the legal limit for alcohol or is under the influence of drugs."),
            ("2.5", "What is not covered", "Cleaning and servicing", "The cost of cleaning, valeting and routine servicing."),
            ("2.6", "What is not covered", "Loss of value", "Any loss of value of the insured vehicle after it has been repaired."),
            ("3.1", "The most we pay", "The vehicle",
             "The most we pay for the insured vehicle is its market value at the date of the loss, and never more than the sum insured in the schedule."),
            ("3.2", "The most we pay", "Windscreen and glass", f"The most we pay under clause 1.4 is {C.money(500, 0)} for any one claim."),
            ("3.3", "The most we pay", "Personal belongings", f"The most we pay for personal belongings in the insured vehicle is {C.money(300, 0)} for any one claim."),
            ("3.4", "The most we pay", "Hire car", f"The most we pay under clause 1.5 is {C.money(40, 0)} a day, for up to 10 days, for any one claim."),
            ("4.1", "The deductible", "The deductible", "The deductible in the schedule is taken once from each claim."),
            ("4.2", "The deductible", "Young driver", f"A further {C.money(300, 0)} is taken when the driver at the time of the loss is under 25 years of age."),
            ("5.1", "Conditions", "Telling us", f"You must tell us about a loss within {C.loss_notice_days} days of the date it happened."),
            ("5.2", "Conditions", "The police",
             "Theft, attempted theft, and any accident in which a person is injured must be reported to the police. You must send us the police report."),
        ]),
    },
    "TMI-HOM-02": {
        "wording_id": "TMI-HOM-02", "title": "Home Buildings and Contents Policy Wording", "version": "2", "product": "home",
        "how_to_read": "Section 1 says what is covered. Section 2 says what is not covered. Section 3 gives the most that is paid. "
                       "Section 4 gives the deductible. Section 5 gives the conditions. Amounts in the policy schedule apply where a "
                       "clause says so. The wording covers nothing it does not name.",
        "clauses": _clauses([
            ("1.1", "What is covered", "Fire", "We pay for loss or damage caused by fire, lightning or explosion."),
            ("1.2", "What is covered", "Storm or flood", "We pay for loss or damage caused by storm or flood."),
            ("1.3", "What is covered", "Escape of water",
             "We pay for loss or damage caused by the sudden and accidental escape of water from a fixed water pipe, tank or appliance."),
            ("1.4", "What is covered", "Theft",
             "We pay for loss or damage caused by theft or attempted theft following forcible and violent entry to or exit from the home."),
            ("1.5", "What is covered", "Alternative accommodation",
             "When the home cannot be lived in after loss or damage we cover, we pay the reasonable cost of somewhere else to live."),
            ("1.6", "What is covered", "Trace and access",
             "We pay the cost of finding the source of an escape of water we cover, and of making good the damage done in finding it."),
            ("2.1", "What is not covered", "Gradual damage",
             "Water that escapes gradually, seepage, rising damp, and any damage that happened over a period of time."),
            ("2.2", "What is not covered", "Unoccupied home", "Loss or damage that happens after the home has been unoccupied for more than 60 days in a row."),
            ("2.3", "What is not covered", "Theft without forced entry", "Theft where there was no forcible and violent entry to or exit from the home."),
            ("2.4", "What is not covered", "Wear and tear", "Wear and tear, and damage caused by pets or vermin."),
            ("2.5", "What is not covered", "Improvements", "The cost of improving the home beyond its condition immediately before the loss."),
            ("3.1", "The most we pay", "Buildings and contents", "The most we pay is the sum insured for buildings and the sum insured for contents in the schedule."),
            ("3.2", "The most we pay", "Single items", f"The most we pay for any one item of contents is {C.money(2500, 0)}, unless the item is listed in the schedule."),
            ("3.3", "The most we pay", "Alternative accommodation", "The most we pay under clause 1.5 is 10 percent of the sum insured for buildings."),
            ("3.4", "The most we pay", "Trace and access", f"The most we pay under clause 1.6 is {C.money(1500, 0)} for any one claim."),
            ("4.1", "The deductible", "The deductible", "The deductible in the schedule is taken once from each claim."),
            ("4.2", "The deductible", "Escape of water", f"For a claim under clause 1.3 the deductible is {C.money(500, 0)}, in place of the deductible in the schedule."),
            ("5.1", "Conditions", "Telling us", f"You must tell us about a loss within {C.loss_notice_days} days of the date it happened."),
            ("5.2", "Conditions", "The police", "Theft or attempted theft must be reported to the police. You must send us the police report."),
            ("5.3", "Conditions", "Damaged items", "Keep damaged items until we have had the chance to see them."),
        ]),
    },
}


def _dated(row: dict, today: date) -> dict:
    """A row of build_policies with its dates worked out from the insurer date: the period, the effective date of each
    endorsement and, for a policy built as cancelled, the first day without cover (cancelled_ago days before the insurer
    date, 40 when the row does not say). That day is inside the period and not after the insurer date, or the build stops:
    the build writes the cancellation as one for non-payment, which takes effect only on a date that has come. A period has at least one
    day, or the build stops: no premium can be worked out for the days of a period that has none."""
    term = row.pop("_term")
    if term < 1:
        raise ValueError(f"{row['policy_id']} is built with a period of {term} days. Give the row a term of at least one day.")
    start = today - timedelta(days=row.pop("_start_ago"))
    end = start + timedelta(days=term) - timedelta(days=1)
    row["period_start"], row["period_end"] = start.isoformat(), end.isoformat()
    cancelled_ago = row.pop("_cancelled_ago")
    row["cancelled_on"] = d_ago(today, cancelled_ago) if row["status"] == "cancelled" else None
    if row["cancelled_on"] and not row["period_start"] <= row["cancelled_on"] <= row["period_end"]:
        raise ValueError(f"{row['policy_id']} is built as cancelled with effect from {row['cancelled_on']}, which is outside its "
                         f"period, {row['period_start']} to {row['period_end']}. Give the row a cancelled_ago inside the period.")
    if row["cancelled_on"] and cancelled_ago < 0:
        raise ValueError(f"{row['policy_id']} is built as cancelled with effect from {row['cancelled_on']}, after the insurer "
                         f"date. The build writes the cancellation as one for non-payment, which takes effect only on a "
                         f"date that has come: give the row a cancelled_ago of 0 or more.")
    for e in row["endorsements"]:
        e["effective"] = d_ago(today, e.pop("_effective_ago"))
    row["currency"] = C.currency
    return row


def _motor(pid, holder, address, vehicle, registration, sum_insured, deductible, start_ago, *, status="in_force", term=365,
           named_drivers=None, endorsements=None, note="", cancelled_ago=40):
    return {"policy_id": pid, "product": "private_motor", "wording_id": "TMI-MOT-01", "wording_version": "3",
            "holder": holder, "address": address, "status": status, "_start_ago": start_ago, "_term": term, "status_note": note,
            "_cancelled_ago": cancelled_ago,
            "schedule": {"insured_vehicle": vehicle, "registration": registration, "sum_insured": float(sum_insured),
                         "deductible": float(deductible), "third_party_property_limit": 1000000.0,
                         "named_drivers": named_drivers or [], "currency": C.currency},
            "endorsements": endorsements or []}


def _home(pid, holder, address, buildings, contents, deductible, start_ago, *, status="in_force", term=365, listed_items=None,
          endorsements=None, note="", cancelled_ago=40):
    return {"policy_id": pid, "product": "home", "wording_id": "TMI-HOM-02", "wording_version": "2",
            "holder": holder, "address": address, "status": status, "_start_ago": start_ago, "_term": term, "status_note": note,
            "_cancelled_ago": cancelled_ago,
            "schedule": {"insured_home": address, "buildings_sum_insured": float(buildings), "contents_sum_insured": float(contents),
                         "deductible": float(deductible), "alternative_accommodation_limit": accommodation_limit(buildings),
                         "listed_items": listed_items or [], "currency": C.currency},
            "endorsements": endorsements or []}


def build_policies(today: date) -> dict:
    rows = [
        _motor("POL-2001", "Corwin Ashgrove", f"14 Larchfield Row, Marlow Reach, {C.country}", "Tarn Vale 1.6 saloon, 2022", "MR-4417-K", 16500, 250, 210),
        _home("POL-2002", "Elspeth Marrowdene", f"3 Weavers Yard, Tallowby, {C.country}", 310000, 45000, 300, 150),
        # The period ended 20 days before the insurer date and the policy was not renewed.
        _motor("POL-2003", "Dariusz Kellhaven", f"88 Saltmarsh Lane, Port Ilvane, {C.country}", "Orrin Bay 2.0 estate, 2019", "PI-2086-T", 10500, 400,
               385, status="lapsed", note="The period ended and the policy was not renewed."),
        _motor("POL-2004", "Odalys Fenwright", f"27 Cobblers Rise, Port Ilvane, {C.country}", "Halden Crest 1.8 hatchback, 2023", "PI-9031-C", 15000, 400, 95),
        _motor("POL-2005", "Bram Tollermoor", f"5 Quarry Bank, Marlow Reach, {C.country}", "Vesper Lane 1.4 hatchback, 2021", "MR-7720-B", 12000, 300, 260),
        _home("POL-2006", "Henrietta Quillby", f"61 Thistledown Close, Tallowby, {C.country}", 265000, 38000, 250, 120),
        _home("POL-2007", "Aldous Pennicott", f"9 Ferrymans Walk, Port Ilvane, {C.country}", 240000, 30000, 250, 330),
        _motor("POL-2008", "Marisol Underhay", f"40 Hawthorn Steps, Marlow Reach, {C.country}", "Tarn Vale 1.2 hatchback, 2020", "MR-3358-D", 9000, 350, 175,
               named_drivers=["Marisol Underhay", "Piers Underhay"],
               endorsements=[{"endorsement_id": "END-2008-1", "title": "Named drivers only", "_effective_ago": 175,
                              "text": "Cover under clauses 1.1 and 1.2 applies only while the insured vehicle is driven by a person named as a "
                                      "driver in the schedule. This endorsement changes the wording for this policy."}]),
        _home("POL-2009", "Teodor Brackwell", f"12 Millpond Court, Tallowby, {C.country}", 285000, 42000, 300, 240),
        _home("POL-2010", "Yvaine Corrimond", f"2 Heron Wharf, Port Ilvane, {C.country}", 355000, 50000, 300, 290),
        _motor("POL-2011", "Isaura Venn", f"33 Candlewick Street, Marlow Reach, {C.country}", "Halden Crest 1.6 saloon, 2024", "MR-6104-H", 19500, 300, 60),
        _home("POL-2012", "Elric Stannaway", f"7 Otterburn Gardens, Tallowby, {C.country}", 298000, 40000, 250, 200),
        # Cancelled for non-payment 40 days before the insurer date.
        _motor("POL-2013", "Ludovic Harrowell", f"19 Tanners Row, Port Ilvane, {C.country}", "Orrin Bay 1.6 saloon, 2018", "PI-5570-M", 8200, 400, 190,
               status="cancelled", note="Cancelled for non-payment of the premium."),
        _motor("POL-2014", "Ansel Whitlocke", f"52 Beacon Hill, Marlow Reach, {C.country}", "Vesper Lane 2.0 estate, 2022", "MR-8842-P", 17800, 300, 130),
        # The five policies of the settlement claims CLM-4011 to CLM-4015. POL-2015 carries a sub-limit in an
        # endorsement that the wording does not hold. The claims system applies an endorsement's limit_amount only to a
        # line a reader names under that endorsement.
        _home("POL-2015", "Isolde Farrowmere", f"4 Kestrel Mews, Tallowby, {C.country}", 330000, 46000, 300, 200,
              endorsements=[{"endorsement_id": "END-2015-1", "title": "Outbuildings limit", "_effective_ago": 200,
                             "limit_amount": 1000.0,
                             "text": "The most we pay for loss or damage to a shed, greenhouse, summer house or other outbuilding in "
                                     f"the grounds of the home is {C.money(1000, 0)} for any one claim. This endorsement changes the wording "
                                     "for this policy."}]),
        _home("POL-2016", "Caspian Holloway", f"18 Saddlers Walk, Marlow Reach, {C.country}", 276000, 39000, 300, 160),
        _home("POL-2017", "Ottoline Pembrey", f"27 Lantern Row, Port Ilvane, {C.country}", 248000, 35000, 250, 230),
        _motor("POL-2018", "Rufus Tregarth", f"9 Copper Beech Lane, Marlow Reach, {C.country}", "Orrin Bay 1.6 hatchback, 2021", "MR-5268-L",
               11000, 300, 140),
        _motor("POL-2019", "Philippa Sandercock", f"61 Gull Terrace, Port Ilvane, {C.country}", "Halden Crest 1.4 estate, 2020", "PI-7745-R",
               9500, 350, 300),
        # The five policies of the coverage claims CLM-4016 to CLM-4020. POL-2021 is left out on purpose: the loss report
        # LR-3002 gives that number, and the insurer holds no such policy. POL-2020 carries an endorsement that writes
        # back cover clause 2.2 of the home wording takes away. POL-2022 started the day after its claim's loss.
        _home("POL-2020", "Wendeline Ashcombe", f"15 Rookery Lane, Tallowby, {C.country}", 302000, 44000, 300, 250,
              endorsements=[{"endorsement_id": "END-2020-1", "title": "Longer unoccupancy", "_effective_ago": 250,
                             "text": "For this policy clause 2.2 applies only after the home has been unoccupied for more than "
                                     "120 days in a row, in place of 60 days. This endorsement changes the wording for this policy."}]),
        _motor("POL-2022", "Gideon Farrance", f"8 Wicker Lane, Marlow Reach, {C.country}", "Vesper Lane 1.6 saloon, 2024", "MR-2290-S",
               18500, 300, 6),
        _home("POL-2023", "Barnaby Quenell", f"22 Glovers Row, Port Ilvane, {C.country}", 262000, 36000, 250, 180),
        _home("POL-2024", "Marguerite Dallow", f"3 Chandlers Quay, Tallowby, {C.country}", 318000, 41000, 250, 140),
        _motor("POL-2025", "Hollis Varden", f"70 Lamplighter Way, Port Ilvane, {C.country}", "Orrin Bay 1.8 estate, 2022", "PI-6318-V",
               13500, 300, 210),
        # The five policies of the summary claims CLM-4021 to CLM-4025. Each was in force on every date its claim's file gives.
        _home("POL-2026", "Rosalind Thackery", f"11 Tidewater Row, Port Ilvane, {C.country}", 276000, 38000, 250, 200),
        _home("POL-2027", "Perpetua Wrayburn", f"6 Lindenfold Crescent, Tallowby, {C.country}", 289000, 40000, 300, 170),
        _home("POL-2028", "Lucan Ferriby", f"31 Brackenhurst Road, Marlow Reach, {C.country}", 254000, 36000, 250, 230),
        _motor("POL-2029", "Evander Pollock", f"14 Fallowmere Street, Port Ilvane, {C.country}", "Tarn Vale 1.4 hatchback, 2019", "PI-3381-W",
               8800, 400, 150),
        _home("POL-2030", "Cressida Ormsby", f"2 Saltings Close, Tallowby, {C.country}", 271000, 39000, 250, 120),
        # A second policy held by the name Barnaby Quenell, for a second home. The loss report LR-3006 gives that name, no
        # policy number and no address, so the report cannot tell the two policies apart.
        _home("POL-2031", "Barnaby Quenell", f"9 Mallow Court, Tallowby, {C.country}", 214000, 28000, 250, 90),
        # The five policies of the sorting claims CLM-4026 to CLM-4030. Each was in force on every date its claim's file gives.
        _motor("POL-2032", "Tamsin Rookwood", f"21 Slipway Terrace, Tallowby, {C.country}", "Halden Crest 1.4 hatchback, 2021", "TB-5512-N",
               10800, 300, 160),
        _home("POL-2033", "Winifred Alderidge", f"5 Orchard Steps, Marlow Reach, {C.country}", 236000, 31000, 250, 280),
        _motor("POL-2034", "Corentin Halloway", f"17 Brindle Lane, Marlow Reach, {C.country}", "Tarn Vale 1.2 hatchback, 2019", "MR-6630-J",
               7400, 300, 110),
        _motor("POL-2035", "Margery Hartwell", f"3 Linnet Close, Tallowby, {C.country}", "Vesper Lane 1.4 hatchback, 2018", "TB-2047-E",
               6900, 250, 240),
        _motor("POL-2036", "Desmond Arkle", f"48 Pier Road, Port Ilvane, {C.country}", "Orrin Bay 2.0 saloon, 2022", "PI-8126-G",
               17200, 350, 190),
        # The five policies of the pack claims CLM-4031 to CLM-4035. Each was in force on every date its claim's file gives.
        _motor("POL-2037", "Linnea Brightwater", f"9 Kingfisher Row, Marlow Reach, {C.country}", "Vesper Lane 1.6 hatchback, 2020", "MR-3318-P",
               11800, 300, 200),
        _motor("POL-2038", "Osric Penhallow", f"26 Gannet Street, Port Ilvane, {C.country}", "Orrin Bay 1.8 saloon, 2021", "PI-4462-B",
               14300, 400, 230),
        _home("POL-2039", "Hester Quarrington", f"8 Ropewalk Close, Tallowby, {C.country}", 258000, 37000, 250, 150),
        _home("POL-2040", "Rowena Castellane", f"12 Saltpan Row, Port Ilvane, {C.country}", 296000, 41000, 300, 260),
        _home("POL-2041", "Fabian Whitcombe", f"40 Larkspur Avenue, Marlow Reach, {C.country}", 243000, 34000, 250, 180),
        # The ten policies of the servicing cases. The schedule is the schedule at the start of the period: an endorsement
        # with a 'changes' part changes it from the endorsement's effective date (servicing's policy_as_it_stands applies it).
        _motor("POL-2801", "Ottoline Merrivale", f"11 Pilchard Steps, Port Ilvane, {C.country}", "Tarn Vale 1.6 saloon, 2021", "PI-3318-R",
               11500, 300, 140, named_drivers=["Ottoline Merrivale"]),
        _home("POL-2802", "Cordelia Ravenscar", f"30 Glasswort Lane, Marlow Reach, {C.country}", 205000, 28000, 250, 100),
        _motor("POL-2803", "Florian Tredwell", f"27 Bellfounders Lane, Marlow Reach, {C.country}", "Vesper Lane 1.4 hatchback, 2020", "MR-2291-C",
               9800, 300, 214),
        _motor("POL-2811", "Jocasta Wimberry", f"45 Netmakers Row, Port Ilvane, {C.country}", "Halden Crest 1.8 hatchback, 2022", "PI-8053-J",
               14500, 300, 170),
        _home("POL-2812", "Leopold Quenningbrook", f"8 Foxglove Rise, Marlow Reach, {C.country}", 232000, 34000, 250, 44),
        _home("POL-2813", "Philomena Ashcombe", f"21 Tollgate Mews, Marlow Reach, {C.country}", 248000, 31000, 300, 205),
        _home("POL-2814", "Wystan Harcastle", f"2 Shepherds Fold, Tallowby, {C.country}", 276000, 37000, 250, 160),
        _home("POL-2821", "Seraphina Dunmallow", f"13 Lapwing Close, Tallowby, {C.country}", 225000, 32000, 250, 90),
        _home("POL-2822", "Barnabas Thrupp", f"6 Kittiwake Row, Tallowby, {C.country}", 220000, 35000, 250, 120,
              endorsements=[{"endorsement_id": "END-2822-1", "title": "Increase in the contents sum insured", "_effective_ago": 30,
                             "changes": {"contents_sum_insured": 50000.0},
                             "text": f"From the effective date of this endorsement the sum insured for contents is {C.money(50000, 2)} in "
                                     f"place of {C.money(35000, 2)}. All other terms of the policy are unchanged."}]),
        # The wording TMI-MOT-01 holds no waiver of rights of recovery. This policy's endorsement adds one, from the start
        # of the period: only a reader of the endorsement finds it (CRQ-7408).
        _motor("POL-2823", "Perpetua Hallowell", f"17 Mooring Lane, Port Ilvane, {C.country}", "Tarn Vale 1.4 hatchback, 2023", "PI-4471-H",
               13200, 300, 100,
               endorsements=[{"endorsement_id": "END-2823-1", "title": "Waiver of rights of recovery, Gullhaven Marina Ltd",
                              "_effective_ago": 100, "waiver_in_favour_of": "Gullhaven Marina Ltd",
                              "text": f"{C.name} waives its rights of recovery against Gullhaven Marina Ltd for loss of "
                                      "or damage to the insured vehicle while it is parked at Gullhaven Marina. This endorsement "
                                      "changes the wording for this policy."}]),
        # The thirty policies of the investigations cases: the closed claims of the leakage review, the new claims of the
        # fraud check and the claims referred to the investigations desk are on them.
        # Leakage review.
        _motor("POL-2701", "Fenwick Aldergrove", f"6 Tidewater Lane, Port Ilvane, {C.country}", "Orrin Bay 2.0 estate, 2023", "PI-6120-A", 21000, 350, 200),
        _home("POL-2702", "Ignatius Corbrook", f"15 Saddlers Court, Marlow Reach, {C.country}", 270000, 36000, 250, 180),
        _motor("POL-2703", "Sunniva Marchbank", f"22 Lantern Hill, Tallowby, {C.country}", "Halden Crest 1.6 saloon, 2022", "TB-3307-L", 14000, 300, 250),
        _motor("POL-2704", "Rosamund Kettleby", f"17 Mill Lane, Tallowby, {C.country}", "Orrin Bay 1.6 saloon, 2021", "TB-5512-R", 14500, 300, 250),
        _home("POL-2705", "Ottoline Brackenbury", f"8 Mallow Court, Port Ilvane, {C.country}", 340000, 60000, 250, 220,
              listed_items=[f"Gold wristwatch, Halvard Marine automatic, valued at {C.money(3800, 2)}"]),
        _home("POL-2706", "Winifred Ashcombe", f"21 Copperbeech Road, Tallowby, {C.country}", 260000, 35000, 250, 230),
        _motor("POL-2707", "Leopold Varnham", f"40 Ringway Close, Port Ilvane, {C.country}", "Halden Crest 2.0 estate, 2023", "PI-6631-V", 18500, 300, 240),
        _home("POL-2708", "Cressida Fairweather", f"6 Linnet Row, Marlow Reach, {C.country}", 290000, 38000, 250, 210),
        # New claims for the fraud check.
        _motor("POL-2711", "Perpetua Hollowell", f"3 Gullwing Terrace, Tallowby, {C.country}", "Tarn Vale 1.4 hatchback, 2021", "TB-1184-G", 13000, 300, 300),
        _motor("POL-2712", "Lorcan Whitmarsh", f"18 Ferry Road, Port Ilvane, {C.country}", "Vesper Lane 1.6 saloon, 2020", "PI-7302-W", 12000, 300, 41),
        _motor("POL-2713", "Benedikt Farrowdale", f"9 Cinder Path, Marlow Reach, {C.country}", "Halden Crest 2.0 estate, 2022", "MR-5519-F", 16000, 350, 20),
        _home("POL-2714", "Clementine Durrow", f"41 Orchard Rise, Tallowby, {C.country}", 280000, 35000, 250, 320),
        _motor("POL-2715", "Rafferty Coombe", f"2 Netmakers Row, Port Ilvane, {C.country}", "Orrin Bay 1.6 saloon, 2021", "PI-4460-R", 14500, 300, 205),
        _home("POL-2716", "Marguerite Ashdown", f"5 Swallowfield, Tallowby, {C.country}", 300000, 40000, 250, 265),
        _motor("POL-2717", "Thaddeus Wren", f"30 Quayside Steps, Port Ilvane, {C.country}", "Vesper Lane 2.0 estate, 2024", "PI-8077-T", 18000, 400, 14),
        _motor("POL-2718", "Gideon Marlowe", f"12 Hazel Bank, Marlow Reach, {C.country}", "Tarn Vale 1.6 saloon, 2023", "MR-2291-G", 15500, 300, 150),
        # New claims whose documents say more than any indicator measures.
        _motor("POL-2728", "Rowena Castellan", f"22 Gannet Rise, Port Ilvane, {C.country}", "Halden Crest 1.6 saloon, 2026", "PI-9120-R", 24000, 300, 17),
        _motor("POL-2729", "Barnaby Thistlewood", f"7 Wheelwright Lane, Marlow Reach, {C.country}", "Tarn Vale 1.6 saloon, 2020", "MR-6604-B", 11000, 300, 200),
        _home("POL-2730", "Imogen Brackley", f"15 Ropemakers Close, Tallowby, {C.country}", 240000, 30000, 250, 150),
        _motor("POL-2731", "Tobiah Wenlock", f"4 Fennel Court, Tallowby, {C.country}", "Orrin Bay 1.4 hatchback, 2022", "TB-3391-W", 12500, 300, 240),
        _motor("POL-2732", "Cordelia Ashbury", f"9 Brine Wharf, Port Ilvane, {C.country}", "Vesper Lane 1.4 hatchback, 2017", "PI-1175-C", 6000, 300, 310),
        # Claims referred to the investigations desk.
        _motor("POL-2721", "Osric Fenn", f"8 Tannery Close, Port Ilvane, {C.country}", "Orrin Bay 1.6 saloon, 2020", "PI-3345-O", 14000, 300, 30),
        _motor("POL-2722", "Dagny Rookhope", f"53 Milldam Street, Marlow Reach, {C.country}", "Halden Crest 1.8 hatchback, 2021", "MR-9016-D", 15000, 300, 220),
        _motor("POL-2723", "Ulric Staveley", f"19 Barley Mow Lane, Tallowby, {C.country}", "Vesper Lane 1.4 hatchback, 2022", "TB-6621-U", 17000, 350, 31),
        _motor("POL-2724", "Evander Pryce", f"4 Rope Walk, Port Ilvane, {C.country}", "Tarn Vale 1.2 hatchback, 2019", "PI-1408-E", 12500, 300, 280),
        _motor("POL-2725", "Leofric Tansley", f"27 Mariners Row, Port Ilvane, {C.country}", "Orrin Bay 1.6 saloon, 2019", "PI-5593-L", 13000, 300, 25),
        _motor("POL-2726", "Wilhelmina Orrell", f"11 Foxglove Court, Tallowby, {C.country}", "Halden Crest 1.6 saloon, 2023", "TB-7740-W", 16500, 300, 190),
        _motor("POL-2727", "Cuthbert Lyle", f"36 Lower Wharf, Port Ilvane, {C.country}", "Vesper Lane 1.4 hatchback, 2018", "PI-2256-C", 11000, 300, 140),
        _motor("POL-2733", "Ferdinand Hollis", f"12 Saltings Way, Tallowby, {C.country}", "Orrin Bay 1.4 hatchback, 2021", "TB-5807-F", 13500, 300, 30),
        _motor("POL-2734", "Marisol Penwarden", f"5 Kittiwake Row, Port Ilvane, {C.country}", "Tarn Vale 1.4 hatchback, 2020", "PI-4418-M", 12000, 300, 25),
    ]
    policies = {row["policy_id"]: _dated(row, today) for row in rows}
    # A lender named on the schedule (CRQ-7409 asks for it under a slightly different name).
    policies["POL-2821"]["schedule"]["interested_parties"] = ["Otterbank Home Loans Ltd"]
    return policies


def cover_on(policy: dict, on_iso: str) -> dict:
    """Whether the policy was in force on a date, with the reason in plain words. The system works out the days."""
    on = date.fromisoformat(on_iso)
    start, end = date.fromisoformat(policy["period_start"]), date.fromisoformat(policy["period_end"])
    pid = policy["policy_id"]
    if on < start:
        days = (start - on).days
        return {"policy_id": pid, "on": on_iso, "in_force": False,
                "reason": f"The policy period started on {long_date(policy['period_start'])}. {long_date(on_iso)} is {days} "
                          f"day{'s' if days != 1 else ''} before the start."}
    if policy.get("cancelled_on") and on >= date.fromisoformat(policy["cancelled_on"]):
        days = (on - date.fromisoformat(policy["cancelled_on"])).days
        return {"policy_id": pid, "on": on_iso, "in_force": False,
                "reason": f"The policy was cancelled on {long_date(policy['cancelled_on'])}: {policy['status_note']} {long_date(on_iso)} is "
                          f"{days} day{'s' if days != 1 else ''} after the cancellation."}
    if on > end:
        days = (on - end).days
        return {"policy_id": pid, "on": on_iso, "in_force": False,
                "reason": f"The policy period ended on {long_date(policy['period_end'])} and the policy was not renewed. "
                          f"{long_date(on_iso)} is {days} day{'s' if days != 1 else ''} after the end."}
    return {"policy_id": pid, "on": on_iso, "in_force": True,
            "reason": f"The policy period runs from {long_date(policy['period_start'])} to {long_date(policy['period_end'])}, and "
                      f"{long_date(on_iso)} is inside it."}


def _premium_with(policy: dict, changed: dict) -> float:
    """The annual premium of a policy whose schedule has these changes. A policy issued from a quote is charged what the
    quote was rated at, and keeps the factors it was rated with: a change moves its premium in step with the premium the
    rate gives for the sums insured."""
    def by_the_rate(sched: dict) -> float:
        if policy["product"] == "private_motor":
            return float(round(sched["sum_insured"] * 0.04 + 150))
        return float(round(sched["buildings_sum_insured"] * 0.0015 + sched["contents_sum_insured"] * 0.008))

    rated = policy.get("rated_premium")
    if rated is None:
        return by_the_rate({**policy["schedule"], **changed})
    then, now = by_the_rate(policy["schedule"]), by_the_rate({**policy["schedule"], **changed})
    if now == then:
        return rated
    return float(round(rated * now / then)) if then else float(rated + now - then)


def endorsements_that_change(policy: dict) -> list[dict]:
    """The endorsements that change the schedule in the policy period, in the order they took effect. One dated before the
    period start changes nothing, because the schedule is the schedule at the start of the period. One dated after the
    period end changes nothing in this period."""
    return [e for e in sorted(policy["endorsements"], key=lambda x: x["effective"])
            if e.get("changes") and policy["period_start"] <= e["effective"] <= policy["period_end"]]


def overtaken(policy: dict, endorsement: dict) -> bool:
    """Whether a cancellation overtook an endorsement: one dated on or after the day a cancelled policy stopped never
    took effect."""
    return policy.get("status") == "cancelled" and bool(policy.get("cancelled_on")) and endorsement["effective"] >= policy["cancelled_on"]


def in_effect(policy: dict, endorsement: dict, on: str) -> bool:
    """Whether an endorsement is in effect on a date."""
    return endorsement["effective"] <= on and not overtaken(policy, endorsement)


def changes_on(policy: dict, on: str | None) -> dict:
    """What endorsements have changed in the schedule by a date. With no date, nothing: the schedule at the start of the
    period."""
    changed = {}
    for e in endorsements_that_change(policy):
        if on is not None and in_effect(policy, e, on):
            changed.update(e["changes"])
    return changed


def annual_premium(policy: dict, on: str | None = None) -> float:
    """The annual premium of one policy. One figure for the whole insurer: billing and the policy transactions both use it.

    Without a date it is the premium the policy was issued at. With a date it is the annual premium on that date: an
    endorsement in effect by then that changes a sum insured changes the premium with it."""
    return _premium_with(policy, changes_on(policy, on))


ACCOMMODATION_SHARE = 0.10   # clause 3.3: the most paid for alternative accommodation, as a share of the buildings sum insured


def accommodation_share_in_words() -> str:
    """The clause 3.3 share as the sentences give it, read from ACCOMMODATION_SHARE each time."""
    return f"{ACCOMMODATION_SHARE * 100:g} percent"


def accommodation_limit(buildings_sum_insured: float) -> float:
    """The alternative accommodation limit that clause 3.3 works out from a buildings sum insured."""
    return round(float(buildings_sum_insured) * ACCOMMODATION_SHARE, 2)


def accommodation_limit_set_by(policy: dict, on: str | None) -> str | None:
    """The endorsement whose own figure is the alternative accommodation limit on a date, or None when the limit follows
    the buildings sum insured by clause 3.3. Of the endorsements in effect on the date, the latest that changes the
    buildings sum insured or the limit decides: one that names the limit sets it; one that changes only the buildings sum
    insured puts the limit back to the clause 3.3 share of the new figure."""
    by = None
    for e in endorsements_that_change(policy):
        if on is not None and in_effect(policy, e, on):
            if "alternative_accommodation_limit" in e["changes"]:
                by = e["endorsement_id"]
            elif "buildings_sum_insured" in e["changes"]:
                by = None
    return by


def schedule_on(policy: dict, on: str) -> dict:
    """The schedule of one policy on a date: the schedule at the start of the period with the changes of every endorsement in
    effect on that date, which are the changes the premium on that date is rated on. The policy system, servicing, a renewal
    and a settlement all read it, so they hold one schedule. A limit that is worked out from a sum insured follows that sum
    insured: the alternative accommodation limit is the clause 3.3 share of the buildings sum insured unless the latest
    endorsement that changes either names the limit (accommodation_limit_set_by)."""
    sched, changed = copy.deepcopy(policy["schedule"]), changes_on(policy, on)
    sched.update(copy.deepcopy(changed))
    if "buildings_sum_insured" in changed and "alternative_accommodation_limit" in sched \
            and accommodation_limit_set_by(policy, on) is None:
        sched["alternative_accommodation_limit"] = accommodation_limit(sched["buildings_sum_insured"])
    return sched


def _before_its_cancellation(policy: dict) -> dict:
    """A cancelled policy as it read before it was cancelled: in force, so that no endorsement is overtaken. Any other
    policy as it is."""
    if policy.get("status") == "cancelled":
        return {**policy, "status": "in_force", "cancelled_on": None}
    return policy


def parties_to_tell(policy: dict, last_day_of_cover: str | None, made_on: str) -> list[str]:
    """The parties a cancellation names, from its last day of cover and the day it is made: interested_parties gives the
    rule. Servicing takes the day a customer asks for as the last day of cover, so it reads the list here. With no last
    day of cover, for a request that names no date, only the schedule on the day the cancellation is made is read. Each
    schedule is read on the first day of the period when its day is before that: the schedule as issued."""
    before, start = _before_its_cancellation(policy), policy["period_start"]
    days = ([] if last_day_of_cover is None else [last_day_of_cover]) + [made_on]
    named = []
    for day in days:
        for party in schedule_on(before, max(day, start)).get("interested_parties") or []:
            if party not in named:
                named.append(party)
    return named


def interested_parties(policy: dict, effective: str, made_on: str) -> list[str]:
    """A lender or another party who must be told of a cancellation that takes effect on a date and is made on a day. Two
    schedules decide, and a party on either is named once: the parties the schedule names on the last day of cover, the
    day before the cancellation date, and after them any other party the schedule names on the day the cancellation is
    made. So a cancellation dated back to before an endorsement added a party still names that party when the schedule
    names it on the day the cancellation is made, and a party named on the last day of cover stays on the list whatever a
    later endorsement says. A cancellation from the first day of the period has no day of cover: in place of the last day
    of cover it reads the schedule as issued, which is the schedule on the first day with the endorsements dated on that
    day. A policy that has not started on the day its cancellation is made is read as issued for that day too. A party
    that neither of the two schedules names is not listed, even one the schedule named between them. Both schedules are
    read as they were before the cancellation: the cancellation overtakes an endorsement only after the list is made. The
    company holds no notice period for such a party and records no notice to it: a cancellation takes effect on its date,
    and the answer names the party so that a person tells it."""
    last_day_of_cover = (date.fromisoformat(effective) - timedelta(days=1)).isoformat()
    return parties_to_tell(policy, last_day_of_cover, made_on)


def parties_of_the_cancellation_made(transactions: dict, policy: dict) -> list[str]:
    """The parties named by the cancellation that stopped a policy: the list on its cancellation transaction, the latest
    on the policy by the number in its id. It is read and not worked out again, because who is named depends on the day
    the cancellation was made. Empty when that transaction carries no list, or an empty one."""
    made = [t for t in transactions.values() if t["policy_id"] == policy["policy_id"] and t["type"] == "cancellation"]
    if not made:
        return []
    last = max(made, key=lambda t: int(t["transaction_id"].rsplit("-", 1)[1]))
    return list(last.get("interested_parties_to_notify") or [])


def told_to(parties: list[str]) -> str:
    """The sentence a cancellation adds when it names a party who must be told of it; empty when none. It says the party is
    named on the policy, not on the schedule: the list can name a party that the schedule on the day of reading does not
    show: one an endorsement took off after the last day of cover, one an overtaken endorsement had added, or one an
    endorsement not yet in effect adds."""
    if not parties:
        return ""
    if len(parties) == 1:
        return f" {parties[0]} is named on the policy as an interested party and must be told of the cancellation."
    return (f" {', '.join(parties[:-1])} and {parties[-1]} are named on the policy as interested parties and must be told of "
            "the cancellation.")


def term_days(policy: dict) -> int:
    return (date.fromisoformat(policy["period_end"]) - date.fromisoformat(policy["period_start"])).days + 1


def endorsement_premiums(policy: dict) -> list[dict]:
    """The premium each endorsement moved. An endorsement that changes a sum insured changes the annual premium from its
    effective date, and the difference is charged or returned pro rata for the days left in the period, the effective date
    and the last day both included (the rule servicing uses for a change, SR-6). Each endorsement is measured against the
    schedule as the earlier ones left it, so two on one day are each charged once. An endorsement dated outside the policy
    period moves nothing. What was charged stays charged: a later cancellation does not change this list."""
    out, days, end, changed = [], term_days(policy), date.fromisoformat(policy["period_end"]), {}
    for e in endorsements_that_change(policy):
        before = _premium_with(policy, changed)
        changed = {**changed, **e["changes"]}
        after = _premium_with(policy, changed)
        remaining = (end - date.fromisoformat(e["effective"])).days + 1
        amount = _cents((after - before) * remaining / days)
        if amount:
            out.append({"endorsement_id": e["endorsement_id"], "effective": e["effective"], "annual_premium_before": before,
                        "annual_premium_after": after, "days_remaining": remaining, "days_in_the_period": days,
                        "premium_change": amount})
    return out


def premium_charged(policy: dict) -> float:
    """The premium charged for the policy period: the premium the policy was issued at and every endorsement premium. Each
    endorsement premium is rounded to the cent on its own, so on a premium of a few cents the sum can fall a cent below
    zero."""
    return round(annual_premium(policy) + sum(m["premium_change"] for m in endorsement_premiums(policy)), 2) + 0.0


def _cents(amount: float) -> float:
    """An amount to the cent by its size: a half cent goes away from zero, and no amount is a negative zero. Servicing
    rounds the size of an amount with a half cent up, so the two agree on every figure each gives. A binary float holds
    some exact half cents just under the half."""
    cents = round(abs(amount) + 1e-9, 2)
    return -cents if amount < 0 and cents else cents


def _as_one_sum(amounts: list[float]) -> str:
    """Amounts written as one sum: 409.45 + 80.55, or 459.59 - 453.56."""
    text = C.n(amounts[0], 2)
    for amount in amounts[1:]:
        text += f" {'+' if amount >= 0 else '-'} {C.n(abs(amount), 2)}"
    return text


def return_premium(policy: dict, effective_iso: str, refund_method: str) -> dict:
    """The premium earned up to a cancellation date and the premium returned, with the working. Cover ends at the start
    of the cancellation date, so that day is not a day on risk.

    Every amount charged for the period is returned for the days after the cancellation: of the premium at issue the part
    for those days, and of each endorsement premium the part for those days, which is the whole of it when the endorsement
    had not started. Each part is an amount of its own, worked out to the cent with a half cent rounded up. What is earned
    is the premium charged less what is unearned: each day on risk at the annual premium in force on that day, to within
    a cent for each amount charged. A short rate keeps 10 percent of the unearned premium of the cover that ran. The
    premium of an endorsement that had not started, added or returned, is left out of that 10 percent, so such an
    endorsement leaves what is kept as it was, unless a limit below binds: a reduction that had not started and returns more
    than that 90 percent leaves a return of 0.00, so the insurer keeps less than 10 percent, and the outer limits on what
    is unearned can move what is kept by a cent. No less than nothing and no more than the premium charged is unearned, and
    nothing below zero and nothing above the unearned premium is returned. The limits apply to the cover that ran, and the
    premium of an endorsement that had not started is added after them. They are guards for a premium of a few dollars:
    where the premium charged is itself a cent below zero, nothing is unearned and nothing is returned.
    annual_premium in the answer is the annual premium on the last day of cover, or the premium at issue when no day was
    covered."""
    days, start, stop = term_days(policy), date.fromisoformat(policy["period_start"]), date.fromisoformat(effective_iso)
    on_risk = (stop - start).days
    left = days - on_risk                      # the days from the cancellation date to the last day of the period
    issued, moved, charged = annual_premium(policy), endorsement_premiums(policy), premium_charged(policy)
    in_force = {}
    for e in endorsements_that_change(policy):
        if e["effective"] < effective_iso:     # in effect on the last day of cover; none when no day was covered
            in_force.update(e["changes"])
    rate = _premium_with(policy, in_force)
    charged_line = ([f"Premium charged for the period, with {', '.join(m['endorsement_id'] for m in moved)}: {C.n(charged, 2)}"]
                    if moved else [])
    if refund_method == "flat":
        unearned = returned = max(0.0, charged) + 0.0        # nothing below zero, even by the cents of rounded endorsements
        earned = round(charged - unearned, 2) + 0.0
        below = (["The premium charged is below zero by the cents each endorsement premium was rounded to, so nothing is "
                  "returned: 0.00"] if charged < 0 else [])
        working = ["Flat cancellation: the policy is cancelled from its first day, so no day is on risk.", *charged_line, *below,
                   f"Return premium: {C.money(returned, 2)}"]
    elif not moved:
        # No endorsement moved the premium: one annual premium for every day. What is returned is rounded, a half cent up,
        # and what is earned is the rest.
        unearned = _cents(issued * left / days)
        earned = round(charged - unearned, 2) + 0.0
        returned = unearned if refund_method == "pro_rata" else _cents(unearned * 0.9)
        working = [f"Days on risk: {on_risk} of {days}",
                   f"Unearned premium: {C.n(issued, 2)} x {left} / {days} = {C.n(unearned, 2)}",
                   f"Earned premium: {C.n(charged, 2)} - {C.n(unearned, 2)} = {C.n(earned, 2)}",
                   f"Pro rata: the whole unearned premium is returned: {C.money(returned, 2)}" if refund_method == "pro_rata" else
                   f"Short rate: 90 percent of the unearned premium is returned: {C.n(unearned, 2)} x 0.90 = {C.n(returned, 2)}"]
    else:
        # Amount by amount: what each amount charged holds for the days after the cancellation date.
        parts = [_cents(issued * left / days)]
        lines = [f"Unearned of the premium at issue: {C.n(issued, 2)} x {left} / {days} = {C.n(parts[0], 2)}"]
        never_started = []
        for m in moved:
            if m["effective"] >= effective_iso:     # it never covered a day, so all of its premium is unearned
                parts.append(m["premium_change"])
                lines.append(f"Unearned of {m['endorsement_id']}, which had not started: the whole {C.n(m['premium_change'], 2)}")
                never_started.append(m)
            else:
                difference = m["annual_premium_after"] - m["annual_premium_before"]
                parts.append(_cents(difference * left / days))
                lines.append(f"Unearned of {m['endorsement_id']}: {C.n(difference, 2)} x {left} / {days} = {C.n(parts[-1], 2)}")
        in_all = round(sum(parts), 2) + 0.0         # outside the limits only by the cents the parts were rounded by
        not_started = round(sum(m["premium_change"] for m in never_started), 2) + 0.0
        # The limits hold the unearned premium of the cover that ran between nothing and what that cover was charged; the
        # premium of an endorsement that had not started is added after them, so, short of the zero floor, it leaves what is kept as it was.
        ran = round(in_all - not_started, 2) + 0.0
        on_cover = max(0.0, min(round(charged - not_started, 2), ran)) + 0.0
        unearned = max(0.0, min(charged, round(on_cover + not_started, 2))) + 0.0
        earned = round(charged - unearned, 2) + 0.0
        short = _cents(on_cover * 0.9 + not_started)
        returned = unearned if refund_method == "pro_rata" else min(unearned, max(0.0, short))
        if unearned == in_all:
            limit = ""
        elif charged < 0:
            limit = (f". The premium charged is below zero by the cents each endorsement premium was rounded to, so nothing "
                     f"is unearned: 0.00")
        elif in_all < 0 and unearned == 0:
            limit = ". No premium below zero is unearned: 0.00"
        elif unearned == charged and in_all > charged:
            limit = f". No more than the premium charged is unearned: {C.n(unearned, 2)}"
        else:   # the cover that ran sums below zero, and an endorsement that had not started added premium
            limit = (f". No premium below zero is unearned for the cover that ran, and the premium of "
                     f"{' and '.join(m['endorsement_id'] for m in never_started)}, which had not started, is added to it: "
                     f"{C.n(unearned, 2)}")
        working = [f"Days on risk: {on_risk} of {days}", *charged_line, *lines,
                   f"Unearned premium: {_as_one_sum(parts)} = {C.n(in_all, 2)}" + limit,
                   f"Earned premium: {C.n(charged, 2)} - {C.n(unearned, 2)} = {C.n(earned, 2)}"]
        if refund_method == "pro_rata":
            working.append(f"Pro rata: the whole unearned premium is returned: {C.money(returned, 2)}")
        elif not never_started:
            working.append(f"Short rate: 90 percent of the unearned premium is returned: {C.n(unearned, 2)} x 0.90 = {C.n(returned, 2)}")
        else:
            working.append(
                f"Short rate: 90 percent of the unearned premium is returned. The premium of "
                f"{' and '.join(m['endorsement_id'] for m in never_started)}, which had not started, is left out of the "
                f"10 percent that is kept: {C.n(on_cover, 2)} x 0.90 {'+' if not_started >= 0 else '-'} {C.n(abs(not_started), 2)} "
                f"= {C.n(short, 2)}"
                + (". No return premium is below zero: 0.00" if short < 0 else
                   f". No more than the unearned premium is returned: {C.n(unearned, 2)}" if short > unearned else ""))
    return {"annual_premium": rate, "days_in_the_period": days, "days_on_risk": 0 if refund_method == "flat" else on_risk,
            "premium_charged": charged, "earned_premium": earned, "unearned_premium": unearned, "return_premium": returned,
            "refund_method": refund_method, "working": working}


def build_policy_transactions(today: date, policies: dict) -> dict:
    """The transactions on each policy: how it came to be as it is. One new business transaction for each policy, the
    non-renewal of POL-2003, the cancellation of POL-2013, and one endorsement transaction for each endorsement that
    moved the premium. Those of a policy that is not cancelled come last, so the other transactions keep their numbers.
    Those of a policy built as cancelled come just before its cancellation, because they were written before it: one
    added there moves the number of that cancellation and of every later transaction up by one. An endorsement a
    cancellation overtook was charged when it was written and comes back whole in the return premium. The renewal that was
    not taken up carries the annual premium on the day it was offered."""
    out, n = {}, 5001

    def add(policy, kind, status, effective, **more):
        nonlocal n
        tid = f"PTX-{n}"
        n += 1
        out[tid] = {"transaction_id": tid, "policy_id": policy["policy_id"], "type": kind, "status": status,
                    "effective_date": effective, "created_on": more.pop("created_on", effective), "term": 1,
                    "premium_change": more.pop("premium_change", 0.0),
                    "annual_premium_after": more.pop("annual_premium_after", annual_premium(policy, effective)),
                    "reason": more.pop("reason", None), "source": more.pop("source", None),
                    "refund_method": more.pop("refund_method", None), "note": more.pop("note", ""),
                    "by": {"role": more.pop("role", "policy administration")}, "currency": C.currency}

    def endorse(policy, moved, created_on):
        add(policy, "endorsement", "issued", moved["effective"], premium_change=moved["premium_change"], created_on=created_on,
            annual_premium_after=moved["annual_premium_after"], reason="change_of_sum_insured", source="insured",
            note=f"{moved['endorsement_id']}: the annual premium goes from {C.n(moved['annual_premium_before'], 2)} to "
                 f"{C.n(moved['annual_premium_after'], 2)}. {C.n(abs(moved['annual_premium_after'] - moved['annual_premium_before']), 2)} x "
                 f"{moved['days_remaining']} / {moved['days_in_the_period']} = {C.n(abs(moved['premium_change']), 2)} "
                 f"{'charged' if moved['premium_change'] > 0 else 'returned'} for the rest of the period.")

    for p in policies.values():
        premium = annual_premium(p)
        # An endorsement on the first day that moves no premium is part of the issue. One that moves the premium, on the
        # first day or later, has a transaction of its own.
        moving = {m["endorsement_id"] for m in endorsement_premiums(p)}
        at_issue = sum(1 for e in p["endorsements"] if e["effective"] == p["period_start"] and e["endorsement_id"] not in moving)
        add(p, "new_business", "issued", p["period_start"], premium_change=premium, annual_premium_after=premium,
            note="Issued with " + (f"{at_issue} endorsement{'s' if at_issue != 1 else ''}" if at_issue else "no endorsement") + ".")
        if p["status"] == "lapsed":
            # offered 30 days before the period ended, or on its first day when the period is shorter than that
            offered = max(p["period_start"], (date.fromisoformat(p["period_end"]) - timedelta(days=30)).isoformat())
            add(p, "renewal", "not_taken", (date.fromisoformat(p["period_end"]) + timedelta(days=1)).isoformat(),
                created_on=offered, annual_premium_after=annual_premium(p, offered), reason="no_reply_to_the_renewal_offer",
                source="insured",
                note=("A renewal was offered 30 days before the period ended." if offered != p["period_start"] else
                      "A renewal was offered on the first day of the period.") + " It was not taken up, so the policy lapsed.")
        if p["status"] == "cancelled":
            for moved in endorsement_premiums(p):   # written before the cancellation, also one the cancellation overtook
                endorse(p, moved, min(moved["effective"], p["cancelled_on"], today.isoformat()))
            figures = return_premium(p, p["cancelled_on"], "pro_rata")
            made_on = min(p["cancelled_on"], today.isoformat())   # the build writes the cancellation on the day it takes effect
            add(p, "cancellation", "issued", p["cancelled_on"], premium_change=-figures["return_premium"] + 0.0,
                created_on=made_on,
                annual_premium_after=figures["annual_premium"], reason="non_payment",
                source="insurer", refund_method="pro_rata", role="billing supervisor",
                note="Cancelled for non-payment of the premium, after a notice of cancellation from the billing system.")
            parties = interested_parties(p, p["cancelled_on"], made_on)
            if parties:   # as the operation writes it: only the cancellation of a policy with a named party says so
                out[f"PTX-{n - 1}"]["interested_parties_to_notify"] = parties
    for p in policies.values():
        if p["status"] != "cancelled":
            for moved in endorsement_premiums(p):
                endorse(p, moved, min(moved["effective"], today.isoformat()))   # one asked for ahead of its date is written when asked
    return out
