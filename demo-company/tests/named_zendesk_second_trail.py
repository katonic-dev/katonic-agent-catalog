"""The second mapping of the Zendesk door, continued: the audits of a ticket with their events, its metric, the views with
the tickets in them, and the SLA policy. This file holds no test and imports nothing of the door's package."""

from named_zendesk_second import (M, STATUS, audit_ids, by_whom, comments, gid, latest, link, num, oid,
                                  option_value, people, secs, t, uid, via)

AUDIT_KEYS = set("author_id created_at events id metadata ticket_id via".split())
COMMENT_EVENT_KEYS = set("id type body html_body plain_body public author_id attachments audit_id created_at".split())
CHANGE_EVENT_KEYS = set("id type field_name value previous_value".split())
METRIC_KEYS = set(
    "agent_wait_time_in_minutes on_hold_time_in_minutes requester_wait_time_in_minutes assigned_at assignee_stations "
    "group_stations assignee_updated_at created_at updated_at custom_status_updated_at first_resolution_time_in_minutes "
    "full_resolution_time_in_minutes id initially_assigned_at latest_comment_added_at reopens replies reply_time_in_minutes "
    "requester_updated_at solved_at status_updated_at ticket_id url".split())
VIEW_KEYS = set("active conditions title created_at updated_at default description execution id position restriction".split())
POLICY_KEYS = set("created_at updated_at description filter id policy_metrics position title url".split())
FIELD_IDS = {"category": "5000101", "impact": "5000102", "order_id": "5000103", "invoice_number": "5000104",
             "site_address": "5000105", "job_number": "5000106", "asset_tag": "5000107", "topic_id": "5000108"}
COLUMNS = [("nice_id", "ID"), ("status", "Status"), ("priority", "Priority"), ("description", "Subject"),
           ("created", "Requested"), ("updated", "Updated"), ("assignee", "Assignee"), ("group", "Group")]


# ------------------------------------------------------------------ audits
def text(ident):
    return None if ident is None else str(ident)


def known(d, key):
    """The id of a person as an answer gives it: only for a user of the account."""
    return uid(key) if key in people(d) else None


def states(entry):
    old, new = entry["from"], entry["to"]
    word = ("5000110", option_value(new), option_value(old))
    return [word] if STATUS[old] == STATUS[new] else [("status", STATUS[new], STATUS[old]), word]


def change_rows(d, entry):
    """(field_name, value, previous_value) for each change that an entry says."""
    what, both = entry["what"], "from" in entry and "to" in entry
    if what == "resolved":
        return states(entry) if both else [("status", "solved", None)]
    if what == "reopened":
        return states(entry) if both else [("status", "open", None)]
    if what in ("state changed", "snoozed"):
        return states(entry)
    if what == "priority set":
        return [("priority", entry["to"], None)]
    if what == "priority changed":
        return [("priority", entry["to"], entry["from"])]
    if what == "assigned":
        team = {one["name"]: gid(key) for key, one in d["su_teams"].items()} | {None: None}
        rows = [("assignee_id", known(d, entry["owner_to"]), known(d, entry["owner_from"])),
                ("group_id", team[entry["team_to"]], team[entry["team_from"]])]
        return [(name, text(new), text(old)) for name, new, old in rows if new != old] + (states(entry) if both else [])
    if what == "requester changed":
        rows = [("requester_id", known(d, entry["contact_now"]), known(d, entry["contact_was"])),
                ("organization_id", oid(entry["customer_now"]), oid(entry["customer_was"]))]
        return [(name, text(new), text(old)) for name, new, old in rows if new != old]
    if what == "subject changed":
        return [("subject", entry["now"], entry["was"])]
    if what == "tags changed":
        return [("tags", entry["now"], entry["was"])]
    assert what == "field changed", what
    was, now = entry["was"], entry["now"]
    if entry["field"] in ("category", "impact"):
        was, now = (option_value(one) if one else None for one in (was, now))
    return [(FIELD_IDS[entry["field"]], now, was)]


def audits(d, key):
    """The audits of a ticket, by time and then id."""
    held, said = d["su_tickets"][key], {one["id"]: one for one in comments(d, key)}
    base, made = num(key) * M, {}
    for (where, place), ident in audit_ids(held).items():
        entry = held[where][place - 1]
        author = by_whom(held, entry.get("entered_by") or entry["by" if where == "history" else "from"], entry["at"])
        one = made.setdefault(ident, {
            "id": ident, "ticket_id": num(key), "created_at": t(entry["at"]), "author_id": known(d, author), "events": [],
            "metadata": {"system": {}, "custom": {}}, "via": via("web form")})
        comment = None
        if where == "messages":
            comment = base + 100000 + place
            if entry["from"].startswith("CNT"):
                one["via"] = via(held["channel"])
        elif entry["what"] == "opened":
            comment, one["via"] = base + 100000, via(held["channel"])
        elif entry["what"] == "note":
            comment = base + 200000 + place
        if comment:
            one["events"].append({name: said[comment][name] for name in COMMENT_EVENT_KEYS})
            continue
        for name, value, before in change_rows(d, entry):
            one["events"].append({"id": ident * 100 + len(one["events"]) + 1, "type": "Change", "field_name": name,
                                  "value": value, "previous_value": before})
    return sorted(made.values(), key=lambda one: (one["created_at"], one["id"]))


def audits_with(d, key, *types):
    """The audits of a ticket as filter_events shows them: each with its events of these types, and none without one."""
    rows = [{**one, "events": [event for event in one["events"] if event["type"] in types]} for one in audits(d, key)]
    return [one for one in rows if one["events"]]


def all_audits(d):
    return sorted((one for key in d["su_tickets"] for one in audits(d, key)), key=lambda one: (one["created_at"], one["id"]))


# ------------------------------------------------------------------ metrics
def metric(d, key):
    held = d["su_tickets"][key]
    history, messages = held["history"], held["messages"]

    def last_of(times):
        return t(max(times, key=secs)) if times else None

    def pair(end):
        return {"calendar": None if end is None else (secs(end) - secs(held["opened_at"])) // 60, "business": None}

    given = [one for one in history if one["what"] == "assigned" and one["owner_to"]]
    ends = [one["at"] for one in history if one["what"] == "resolved"] + [
        one["was_resolved_at"] for one in history if one.get("was_resolved_at")]
    ends += [held["resolved_at"]] if held["resolved_at"] else []
    moves = [one["at"] for one in history if one["what"] in ("resolved", "reopened")
             or ("from" in one and one["from"] in STATUS and one["to"] in STATUS)]
    moves += [held[name] for name in ("resolved_at", "closed_at") if held[name]]
    mine = [one["at"] for one in history if one.get("entered_by", one["by"]) == held["owner_id"]]
    mine += [one["at"] for one in messages if one.get("entered_by", one["from"]) == held["owner_id"]]
    theirs = [one["at"] for one in history if one["by"].startswith("CNT")]
    theirs += [one["at"] for one in messages if one["from"].startswith("CNT")]
    theirs += [held["opened_at"]] if held["opened_by"] == "web form" else []
    nothing = {"calendar": None, "business": None}
    status = last_of(moves)
    if status is None and held["state"] == "new":
        status = t(held["opened_at"])
    ident = 8 * M + num(key)
    return {
        "id": ident, "url": link(f"/ticket_metrics/{ident}"), "ticket_id": num(key), "created_at": t(held["opened_at"]),
        "updated_at": t(latest(d, key)), "assigned_at": t(given[-1]["at"]) if given else None,
        "initially_assigned_at": t(given[0]["at"]) if given and given[0]["owner_from"] is None else None,
        "assignee_updated_at": last_of(mine) if held["owner_id"] else None, "requester_updated_at": last_of(theirs),
        "status_updated_at": status, "custom_status_updated_at": None,
        "latest_comment_added_at": comments(d, key)[-1]["created_at"], "solved_at": t(held["resolved_at"]),
        "reopens": len([one for one in history if one["what"] == "reopened"]),
        "replies": len([one for one in messages if one["direction"] == "out"]), "assignee_stations": None,
        "group_stations": None, "reply_time_in_minutes": pair(held["first_response_at"]),
        "first_resolution_time_in_minutes": pair(min(ends, key=secs) if ends else None),
        "full_resolution_time_in_minutes": pair(held["resolved_at"]), "agent_wait_time_in_minutes": nothing,
        "requester_wait_time_in_minutes": nothing, "on_hold_time_in_minutes": nothing}


# ------------------------------------------------------------------ views
def views(d):
    """[(the view, the keys of the tickets in it by id)] in the order of the views."""
    def unsolved(one):
        return one["state"] not in ("resolved", "closed")

    below = {"field": "status", "operator": "less_than", "value": "solved"}
    rows = [
        (1, "Unassigned tickets", [below, {"field": "assignee_id", "operator": "is", "value": ""}],
         lambda one: unsolved(one) and one["owner_id"] is None),
        (2, "All unsolved tickets", [below], unsolved),
        (3, "Pending tickets", [{"field": "status", "operator": "is", "value": "pending"}],
         lambda one: one["state"] == "pending customer")]
    for key in sorted(d["su_teams"], key=num):
        name = d["su_teams"][key]["name"]
        rows.append((10 + num(key), f"Unsolved: {name}", [below, {"field": "group_id", "operator": "is", "value": str(gid(key))}],
                     lambda one, name=name: unsolved(one) and one["team"] == name))
    out = []
    for position, (number, title, conditions, holds) in enumerate(rows, 1):
        shown = {
            "id": 6 * M + number, "title": title, "position": position, "active": True, "default": False,
            "description": "A view of this door. The company keeps none.", "conditions": {"all": conditions, "any": []},
            "execution": {"group_by": None, "group_order": None, "sort_by": "nice_id", "sort_order": "asc",
                          "sort": {"id": "nice_id", "title": "ID", "order": "asc"},
                          "columns": [{"id": ident, "title": name} for ident, name in COLUMNS]},
            "restriction": None, "created_at": None, "updated_at": None}
        out.append((shown, sorted((key for key, one in d["su_tickets"].items() if holds(one)), key=num)))
    return out


# ------------------------------------------------------------------ the SLA policy
def policy(first_response_hours, resolution_days):
    """The policy from the two constants of the company's code, which the test reads and hands over."""
    minutes = [("first_reply_time", word, first_response_hours[word] * 60) for word in ("urgent", "high", "normal", "low")]
    minutes += [("total_resolution_time", word, resolution_days[word] * 1440) for word in ("urgent", "high", "normal", "low")]
    return {"id": 7000001, "url": link("/slas/policies/7000001"), "title": "The company's service times",
            "description": "Rules SV-1 and SV-2 of the company, for every ticket.", "position": 1,
            "filter": {"all": [], "any": []}, "created_at": None, "updated_at": None,
            "policy_metrics": [{"metric": name, "priority": word, "target": target, "target_in_seconds": target * 60,
                                "business_hours": False} for name, word, target in minutes]}
