"""The second reading of the record sets for the search of the Zendesk door. This file holds no test, reads no query and
imports nothing of the door's package: FINDS says in plain Python, beside each query, which records it must find, as ids.
The ids of the four types never meet, so one set holds them all."""

import re

import named_zendesk_second as second
from named_zendesk_second import (ADMIN, CHANNEL, FIELD_ROWS, STATUS, by_whom, comments, custom_values, gid, latest, num, oid,
                                  people, secs, staff, uid)

RANK = {"low": 1, "normal": 2, "high": 3, "urgent": 4}
PLACE = {word: place for place, word in enumerate(("new", "open", "pending", "hold", "solved", "closed"))}


# ------------------------------------------------------------------ texts
def flat(text):
    """A text as its words in small letters, one space between two and one at each end."""
    return " " + " ".join(re.sub(r"[\W_]", " ", (text or "").lower()).split()) + " "


def whole(text, words):
    return f" {words} " in flat(text)


def begun(text, words):
    """The last of the words may go on."""
    return f" {words}" in flat(text)


def said(d, key):
    return [one["body"] for one in comments(d, key)]


# ------------------------------------------------------------------ who fits, by type
def tickets(d, holds=lambda one: True):
    return {num(key) for key, one in d["su_tickets"].items() if holds(one)}


def users(d, holds=lambda key: True):
    return {uid(key) for key in people(d) if holds(key)}


def organizations(d, holds=lambda one: True):
    return {oid(key) for key, one in d["rg_customers"].items() if holds(one)}


def groups(d, holds=lambda one: True):
    return {gid(key) for key, one in d["su_teams"].items() if holds(one)}


def everything(d):
    return tickets(d) | users(d) | organizations(d) | groups(d)


def name(d, key):
    return (d["su_contacts"].get(key) or d["rg_employees"][key])["name"]


def details(d, key):
    return d["su_contacts"][key]["role"] if key.startswith("CNT") else d["rg_employees"][key]["title"]


def email(d, key):
    return d["su_contacts"][key]["email"] if key.startswith("CNT") else None


def teams(d, key):
    return sorted(num(one["id"]) for one in d["su_teams"].values() if key in [one["team_leader_id"], *one["advisers"]])


def customers(d, key):
    return d["su_contacts"][key]["customer_ids"] if key.startswith("CNT") else []


def in_team(d, key, number):
    return teams(d, key)[:1] == [number]


def word(d, words, fits=begun):
    """What a free word (fits=begun) or a phrase (fits=whole) finds."""
    domain = {one["customer_id"]: one["email_domain"] for one in d["su_service_profiles"].values()}
    return (tickets(d, lambda one: any(fits(text, words) for text in [one["subject"], *said(d, one["id"])]))
            | users(d, lambda key: any(fits(text, words) for text in (name(d, key), email(d, key), details(d, key))))
            | organizations(d, lambda one: fits(one["name"], words) or fits(domain.get(one["id"]), words))
            | groups(d, lambda one: fits(one["name"], words)))


def any_field(one, words, value):
    """A drop-down that shows this value, or another field with the words."""
    kinds = {row[0]: row[2] for row in FIELD_ROWS}
    return any(held["value"] == value if kinds[held["id"]] == "tagger" else whole(held["value"], words)
               for held in custom_values(one))


def writers(d, one):
    return {held["author_id"] for held in comments(d, one["id"])}


def T(holds):
    return lambda d: tickets(d, holds)


def on_the_day(*names, day="2026-11-25"):
    """The tickets that hold a time of this day under one of the names. No names: none of them."""
    return T(lambda one: any((one[name] or "").startswith(day) for name in names))


def U(holds):
    return lambda d: users(d, lambda key: holds(d, key))


# ------------------------------------------------------------------ what each query finds
FINDS = {
    # words and phrases
    "valve": lambda d: word(d, "valve"), "VALV": lambda d: word(d, "valv"), "alve": lambda d: set(),
    '"valve"': lambda d: word(d, "valve", whole), '"valv"': lambda d: set(), "leak": lambda d: word(d, "leak"),
    "refund": lambda d: word(d, "refund"), "ORD-4512": lambda d: word(d, "ord 4512"), "ORD-45": lambda d: word(d, "ord 45"),
    '"ORD-45"': lambda d: set(), '"delivery charge"': lambda d: word(d, "delivery charge", whole),
    '"charge delivery"': lambda d: set(), "corrin-building.example": lambda d: word(d, "corrin building example"),
    "Bryony": lambda d: {2003384}, "4101": lambda d: {4101}, '"4101"': lambda d: set(), "410": lambda d: set(),
    "1002601": lambda d: set(), "zebra": lambda d: set(),
    # type
    "type:ticket": lambda d: tickets(d), "type:user": lambda d: users(d), "type:organization": lambda d: organizations(d),
    "type:group": lambda d: groups(d), "TYPE:Group": lambda d: groups(d), "type:group type:user": lambda d: groups(d) | users(d),
    "-type:user": lambda d: everything(d) - users(d), "type:user -type:user": lambda d: set(),
    # status and priority, with every sign
    **{f"status:{one}": T(lambda held, one=one: STATUS[held["state"]] == one) for one in PLACE},
    "status<solved": T(lambda one: one["state"] not in ("resolved", "closed")),
    "status<=pending": T(lambda one: PLACE[STATUS[one["state"]]] <= 2),
    "status>open": T(lambda one: PLACE[STATUS[one["state"]]] > 1),
    "status>=solved": T(lambda one: one["state"] in ("resolved", "closed")), "status<new": lambda d: set(),
    'STATUS:"New"': T(lambda one: one["state"] == "new"),
    **{f"priority:{one}": T(lambda held, one=one: held["priority"] == one) for one in RANK},
    "priority<normal": T(lambda one: one["priority"] == "low"), "priority<=normal": T(lambda one: RANK[one["priority"]] <= 2),
    "priority>normal": T(lambda one: RANK[one["priority"]] > 2), "priority>=urgent": T(lambda one: one["priority"] == "urgent"),
    "priority>urgent": lambda d: set(),
    # dates
    "created:2026-11-30": T(lambda one: one["opened_at"][:10] == "2026-11-30"), "created:2025-11-30": lambda d: set(),
    "created<2026-11-28": T(lambda one: one["opened_at"] < "2026-11-28"),
    "created<=2026-11-28": T(lambda one: one["opened_at"] < "2026-11-29"),
    "created>2026-11-28": T(lambda one: one["opened_at"] >= "2026-11-29"),
    "created>=2026-11-28": T(lambda one: one["opened_at"] >= "2026-11-28"),
    "created:2026-11-28T10:00:00Z": lambda d: {4114, 4141}, "created:2026-11-28T14:00:59.999+04:00": lambda d: {4114, 4141},
    "created:2026-11-28T05:00-05:00": lambda d: {4114, 4141}, "created:2026-11-28T10:01:00Z": lambda d: set(),
    "created>2026-11-30T09:30:00Z": T(lambda one: one["opened_at"] > "2026-11-30T09:30"),
    "created>=2026-11-30T09:30:00Z": T(lambda one: one["opened_at"] >= "2026-11-30T09:30"),
    "created<2026-11-10T08:30:00z": T(lambda one: one["opened_at"] < "2026-11-10T08:30"),
    "created<=2026-11-10T08:30:00z": T(lambda one: one["opened_at"] <= "2026-11-10T08:30"),
    "updated:2026-11-30": lambda d: {num(key) for key in d["su_tickets"] if latest(d, key)[:10] == "2026-11-30"},
    "updated<2026-11-20": lambda d: {num(key) for key in d["su_tickets"] if latest(d, key) < "2026-11-20"},
    "updated>2026-11-30": lambda d: set(),
    "solved:2026-11-25": lambda d: {4191}, "solved>2026-11-25": lambda d: {4116, 4195, 4196},
    "solved<2026-12-31": T(lambda one: one["resolved_at"]), "solved<2026-11-01": lambda d: set(),
    # spans back from 2026-11-30T11:07
    "created>120minutes": T(lambda one: one["opened_at"] > "2026-11-30T09:07"),
    "created>4hours": T(lambda one: one["opened_at"] > "2026-11-30T07:07"),
    "created>1hour": lambda d: {4120, 4126}, "created>1minute": lambda d: set(), "created>7MINUTES": lambda d: set(),
    "created>8minutes": lambda d: {4126}, "created<9days": T(lambda one: one["opened_at"] < "2026-11-21T11:07"),
    "created<2weeks": T(lambda one: one["opened_at"] < "2026-11-16T11:07"), "created<1month": lambda d: set(),
    "created>1month": lambda d: tickets(d), "created>1year": lambda d: tickets(d), "created<2years": lambda d: set(),
    "updated>1hours": lambda d: {num(key) for key in d["su_tickets"] if latest(d, key) > "2026-11-30T10:07"},
    # people
    "assignee:none": T(lambda one: one["owner_id"] is None), "assignee:2003384": T(lambda one: one["owner_id"] == "EMP-3384"),
    'assignee:"Bryony Lisle"': T(lambda one: one["owner_id"] == "EMP-3384"),
    "assignee:brYony": T(lambda one: one["owner_id"] == "EMP-3384"), "assignee:bryo": lambda d: set(),
    "assignee:bryo*": T(lambda one: one["owner_id"] == "EMP-3384"), "assignee:me": lambda d: set(),
    "assignee:9999999": lambda d: set(), "assignee:nobody": lambda d: set(),
    "assignee:2003044": T(lambda one: one["owner_id"] == "EMP-3044"),
    "requester:none": lambda d: {4105}, "requester:1002627": T(lambda one: one["contact_id"] == "CNT-2627"),
    "requester:dafydd.pryor@upholland-agri.example": T(lambda one: one["contact_id"] == "CNT-2627"),
    "requester:pryor": T(lambda one: one["contact_id"] == "CNT-2627"),
    "requester:nobody@upholland-agri.example": lambda d: set(),
    "submitter:2003385": T(lambda one: one["opened_by"] == "EMP-3385"),
    "submitter:1002603": T(lambda one: by_whom(one, one["opened_by"], one["opened_at"]) == "CNT-2603"),
    "submitter:none": lambda d: set(),
    "commenter:2003385": lambda d: tickets(d, lambda one: 2003385 in writers(d, one)),
    "commenter:1002627": lambda d: tickets(d, lambda one: 1002627 in writers(d, one)), "commenter:3000601": lambda d: set(),
    # groups and organizations
    'group:"Returns and refunds"': lambda d: tickets(d, lambda one: one["team"] == "Returns and refunds") | users(
        d, lambda key: in_team(d, key, 2)),
    "group:4000004": lambda d: tickets(d, lambda one: one["team"] == "Accounts and invoices") | users(
        d, lambda key: in_team(d, key, 4)),
    "group:compl*": lambda d: tickets(d, lambda one: one["team"] == "Complaints") | users(d, lambda key: in_team(d, key, 5)),
    "group:none": lambda d: tickets(d, lambda one: one["team"] is None) | users(d, lambda key: not teams(d, key)),
    "group:4000099": lambda d: set(), "group:compl": lambda d: set(),
    "organization:3000602": lambda d: tickets(d, lambda one: one["customer_id"] == "CUS-602") | {1002603},
    "organization:3000644": lambda d: {1002635, 1002650}, 'organization:"tilbrook hotels"': lambda d: {4147, 1002650},
    "organization:none": lambda d: {uid(key) for key in staff(d)}, "organization:nowhere": lambda d: set(),
    # texts of a ticket
    "subject:valve": T(lambda one: whole(one["subject"], "valve")), "subject:valv": lambda d: set(),
    "subject:valv*": T(lambda one: begun(one["subject"], "valv")),
    'subject:"late deliv*"': T(lambda one: begun(one["subject"], "late deliv")),
    "description:arrived": T(lambda one: whole(one["description"], "arrived")), "description:zebra": lambda d: set(),
    "comment:address": lambda d: tickets(d, lambda one: any(whole(text, "address") for text in said(d, one["id"]))),
    "comment:zebra": lambda d: set(),
    "tags:vip": lambda d: set(), "tags:none": lambda d: tickets(d) | users(d) | organizations(d),
    "type:user tags:vip": lambda d: set(), "type:user tags:none": lambda d: users(d),
    **{f"via:{shown}": T(lambda one, held=held: one["channel"] == held) for held, shown in CHANNEL.items()},
    # ticket fields
    "custom_field_5000101:returns_and_refunds": T(lambda one: one["category"] == "returns and refunds"),
    'custom_field_5000101:"Returns and refunds"': T(lambda one: one["category"] == "returns and refunds"),
    "custom_field_5000102:a_s*": T(lambda one: one["impact"] in ("a safety risk", "a site stopped")),
    "custom_field_5000110:waiting_on_us": T(lambda one: one["state"] == "waiting on us"),
    "custom_field_5000103:ORD-4502": T(lambda one: one["order_id"] == "ORD-4502"), "custom_field_5000103:ORD-1": lambda d: set(),
    "custom_field_5000105:ferry": T(lambda one: whole(one["site_address"], "ferry")),
    # a time is shown as 2026-11-25T09:00:00Z, and a whole day finds every time of it
    "custom_field_5000111:2026-11-25": on_the_day("first_response_at"),
    'custom_field_5000112:"2026-11-25"': on_the_day("resolved_at"),
    "custom_field_5000113:2026-11-16": on_the_day("closed_at", day="2026-11-16"), "-custom_field_5000112:2026-11-25": lambda d: tickets(d) - {4191},
    "custom_field_5000112:2026-11": on_the_day("resolved_at", day="2026-11"),
    "custom_field_5000112:2026-11-2*": on_the_day("resolved_at", day="2026-11-2"),
    "custom_field_5000103:2026-11-25": on_the_day(), "fieldvalue:2026-02-30": on_the_day(),
    "fieldvalue:2026-11-25": on_the_day("first_response_at", "resolved_at", "closed_at"),
    "custom_field_5000112:2026-11-25": lambda d: {4191}, "custom_field_5000112:2026-11-25*": lambda d: {4191},
    "custom_field_5000115:valve*": T(lambda one: begun(",".join(one["attachments"]), "valve")),
    "fieldvalue:ORD-4502": T(lambda one: any_field(one, "ord 4502", "ord-4502")),
    "fieldvalue:delivery": T(lambda one: any_field(one, "delivery", "delivery")),
    'fieldvalue:"a site stopped"': T(lambda one: any_field(one, "a site stopped", "a_site_stopped")),
    "fieldvalue:zebra": lambda d: set(),
    # people, organizations and groups themselves
    "name:returns": lambda d: groups(d, lambda one: whole(one["name"], "returns")),
    "name:heating": lambda d: organizations(d, lambda one: whole(one["name"], "heating")),
    "name:wilf": lambda d: {1002621, 2003105},
    "name:wil": lambda d: set(), "email:hester.lanyon@brightwell-plumbing.example": lambda d: {1002601},
    'email:"HESTER.LANYON@brightwell-plumbing.example"': lambda d: {1002601},
    "email:hester@brightwell-plumbing.example": lambda d: set(),
    "email:none": lambda d: {uid(key) for key in staff(d)}, "role:end-user": U(lambda d, key: key.startswith("CNT")),
    "role:agent": U(lambda d, key: key.startswith("EMP") and key != ADMIN), "role:admin": lambda d: {2003043},
    "details:buyer": U(lambda d, key: whole(details(d, key), "buyer")), "details:astronaut": lambda d: set(),
    "external_id:CNT-2601": lambda d: {1002601}, "external_id:cus-601": lambda d: {3000601}, "external_id:none": lambda d: set(),
    "external_id:TKT-4101": lambda d: set(),
    # terms joined
    "status:new status:pending": T(lambda one: one["state"] in ("new", "pending customer")),
    "status:new status:open status<open": T(lambda one: one["state"] == "new"), "status:new status>new": lambda d: set(),
    "assignee:none assignee:2003384": T(lambda one: one["owner_id"] in (None, "EMP-3384")),
    "created>=2026-11-24 created<2026-11-27": T(lambda one: "2026-11-24" <= one["opened_at"] < "2026-11-27"),
    "type:ticket -status:closed": T(lambda one: one["state"] != "closed"),
    "-status:solved": T(lambda one: one["state"] != "resolved"),
    "-status:solved -status:closed": T(lambda one: one["state"] not in ("resolved", "closed")),
    "-solved<2026-12-31": T(lambda one: one["resolved_at"] is None), "-status<solved": lambda d: {4116, 4131, 4191, 4195, 4196},
    "-valve type:ticket": lambda d: tickets(d) - word(d, "valve"), '-"late delivery" type:ticket': lambda d: tickets(d) - word(
        d, "late delivery", whole), "-4101 type:ticket": lambda d: tickets(d) - {4101}, "-zebra": lambda d: everything(d),
    "valve ORD": lambda d: word(d, "valve") & word(d, "ord"), "  valve \t leak\n": lambda d: word(d, "valve") & word(d, "leak"),
    'status<solved priority>normal group:"Installation and maintenance"': T(
        lambda one: one["state"] not in ("resolved", "closed") and one["priority"] in ("high", "urgent")
        and one["team"] == "Installation and maintenance"),
    "name:a* tags:none": lambda d: users(d, lambda key: begun(name(d, key), "a")) | organizations(
        d, lambda one: begun(one["name"], "a"))}


# ------------------------------------------------------------------ the records and their order
def shown(d, ident):
    """The full form of what an id names, as the search shows it."""
    kinds = {0: ("ticket", second.ticket, "TKT"), 1: ("user", second.user, "CNT"), 2: ("user", second.user, "EMP"),
             3: ("organization", second.organization, "CUS"), 4: ("group", second.group, "TEAM")}
    word_, make, letters = kinds[ident // second.M]
    return {**make(d, f"{letters}-{ident % second.M}"), "result_type": word_}


def usual(d, found):
    """The order without a sort: tickets by opening and id, the last first; then everything else by id."""
    own = sorted((ident for ident in found if ident < second.M),
                 key=lambda ident: (d["su_tickets"][f"TKT-{ident}"]["opened_at"], ident))
    return own[::-1] + sorted(ident for ident in found if ident >= second.M)


def sorted_by(d, found, column, down):
    """The order by a column: what is no ticket comes last, and equal values stand by id."""
    def value(ident):
        one = d["su_tickets"][f"TKT-{ident}"]
        return {"created_at": secs(one["opened_at"]), "updated_at": secs(latest(d, one["id"])),
                "priority": RANK[one["priority"]],
                "status": PLACE[STATUS[one["state"]]], "commented": comments(d, one["id"])[-1]["created_at"]}[column]
    own = sorted(ident for ident in found if ident < second.M)
    out = []
    for held in sorted({value(ident) for ident in own}, reverse=down):
        out += [ident for ident in own if value(ident) == held]
    return out + sorted(ident for ident in found if ident >= second.M)
