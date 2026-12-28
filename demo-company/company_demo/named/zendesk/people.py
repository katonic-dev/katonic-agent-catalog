"""The people of the Zendesk door: users, organizations and groups, each from the company's own records.

Users are the contacts of the customers and the employees of customer service. Every answer is built from named fields:
no record is copied, so nothing of a customer travels that this file does not name.
"""

from __future__ import annotations

from . import ids
from .shared import DEFAULT_USER, teammates


# ------------------------------------------------------------------ who there is, by id
def users(store) -> list[str]:
    """The keys of all users, by id: the contacts, then the employees of customer service."""
    return sorted([*store.data["su_contacts"], *teammates(store)], key=ids.user_id)


def organizations(store) -> list[str]:
    return sorted(store.data["rg_customers"], key=ids.organization_id)


def groups(store) -> list[str]:
    return sorted(store.data["su_teams"], key=ids.group_id)


def is_user(store, key) -> bool:
    return bool(key) and (key in store.data["su_contacts"] or key in teammates(store))


def user_ref(store, key) -> int | None:
    """The id of a person for an answer: null for nobody, and for someone who is no user of the account."""
    return ids.user_id(key) if is_user(store, key) else None


def organization_ref(store, key) -> int | None:
    return ids.organization_id(key) if key in store.data["rg_customers"] else None


def person(store, key: str) -> dict:
    """The company's record of a user."""
    return store.data["su_contacts"].get(key) or store.data["rg_employees"][key]


# ------------------------------------------------------------------ what they are to each other
def role_of(store, key: str) -> str:
    if key in store.data["su_contacts"]:
        return "end-user"
    return "admin" if key == DEFAULT_USER else "agent"


def customers_of(store, key: str) -> list[str]:
    """The keys of the customers a contact belongs to, the first one first. An employee has none."""
    return list((store.data["su_contacts"].get(key) or {}).get("customer_ids") or [])


def teams_of(store, key: str) -> list[str]:
    """The keys of the teams an employee leads or advises in, by number."""
    return [team for team in groups(store) if key in members(store, team)]


def members(store, team: str) -> list[str]:
    """The keys of the leader and the advisers of a team, each once."""
    held = store.data["su_teams"][team]
    return list(dict.fromkeys([held["team_leader_id"], *held["advisers"]]))


def _profiles(store) -> list[dict]:
    return list(store.data["su_service_profiles"].values())


# ------------------------------------------------------------------ the records
def user(call, key: str) -> dict:
    """The full form of a user."""
    store = call.store
    held, contact, ident = person(store, key), key in store.data["su_contacts"], ids.user_id(key)
    of, teams = customers_of(store, key), [] if contact else teams_of(store, key)
    if contact:
        fields = {
            "phone_ending": held["phone_ending"],
            "authorised_contact": any(key in profile["authorised_contacts"] for profile in _profiles(store)),
            "preferred_contact": any(key == profile["preferred_contact_id"] for profile in _profiles(store)),
            "organization_ids": ",".join(str(ids.organization_id(customer)) for customer in of)}
    else:
        fields = {"team_leader": any(key == team["team_leader_id"] for team in store.data["su_teams"].values())}
    return {
        "id": ident, "url": call.link(f"/api/v2/users/{ident}.json"), "name": held["name"],
        "email": held["email"] if contact else None, "external_id": key, "role": role_of(store, key),
        "role_type": 4 if key == DEFAULT_USER else None, "custom_role_id": None,
        "organization_id": ids.organization_id(of[0]) if of else None,
        "default_group_id": ids.group_id(teams[0]) if teams else None,
        "details": held["role"] if contact else held["title"], "user_fields": fields, "tags": [], "active": True,
        "created_at": None, "updated_at": None, "last_login_at": None, "alias": None, "notes": None, "photo": None,
        "signature": None, "phone": None, "shared_phone_number": None, "locale": None, "locale_id": None,
        "time_zone": None, "iana_time_zone": None, "suspended": None, "suspension_details": None, "verified": None,
        "two_factor_auth_enabled": None, "ticket_restriction": None, "chat_only": False, "moderator": False,
        "only_private_comments": False, "report_csv": False, "restricted_agent": False, "shared": False,
        "shared_agent": False}


def organization(call, key: str) -> dict:
    """The full form of an organization. Of a customer's terms of payment only the words travel, not the figures."""
    store = call.store
    held, ident = store.data["rg_customers"][key], ids.organization_id(key)
    profile = next((kept for kept in _profiles(store) if kept["customer_id"] == key), {})
    preferred, authorised = profile.get("preferred_contact_id"), profile.get("authorised_contacts") or []
    return {
        "id": ident, "url": call.link(f"/api/v2/organizations/{ident}.json"), "name": held["name"], "external_id": key,
        "domain_names": [profile["email_domain"]] if profile.get("email_domain") else [],
        "organization_fields": {
            "tier": profile.get("tier"), "country": held["country"], "terms": held["terms"], "buys_from": held["buys_from"],
            "preferred_contact": str(ids.user_id(preferred)) if preferred else None,
            "authorised_contacts": ",".join(str(ids.user_id(contact)) for contact in authorised) or None},
        "tags": [], "children_count": 0, "group_id": None, "details": None, "notes": None, "ticket_restriction": None,
        "shared_comments": None, "shared_tickets": None, "created_at": None, "updated_at": None}


def group(call, key: str) -> dict:
    """The full form of a group. Its description begins with the company's key: a group has no outside id."""
    held, ident = call.store.data["su_teams"][key], ids.group_id(key)
    mailbox = f" Mailbox: {held['mailbox_of_its_own']}." if held.get("mailbox_of_its_own") else ""
    return {
        "id": ident, "url": call.link(f"/api/v2/groups/{ident}.json"), "name": held["name"],
        "description": f"{key}. Led by {held['team_leader_id']}.{mailbox}", "default": False, "deleted": False,
        "is_public": True, "created_at": None, "updated_at": None}


# ------------------------------------------------------------------ side data
_SHOWN = {"users": (user, ids.user_id), "groups": (group, ids.group_id), "organizations": (organization, ids.organization_id)}


def beside(call, names: list, keys: dict) -> dict:
    """Side data: for each name that was asked the list of its records, each once, by id.

    keys holds for each name the company's keys that are referred to; one that is null is passed over.
    """
    out = {}
    for name in dict.fromkeys(names):
        show, ident = _SHOWN[name]
        out[name] = [show(call, key) for key in sorted({key for key in keys[name] if key}, key=ident)]
    return out


def side_data_of_users(call, keys: list[str], names: list) -> dict:
    """Beside users: the organization of organization_id and the group of default_group_id."""
    return beside(call, names, {"organizations": [key for user_ in keys for key in customers_of(call.store, user_)[:1]],
                                "groups": [key for user_ in keys for key in teams_of(call.store, user_)[:1]]})


def side_data_of_groups(call, keys: list[str], names: list) -> dict:
    """Beside groups: their leaders and advisers."""
    return beside(call, names, {"users": [key for team in keys for key in members(call.store, team)
                                          if is_user(call.store, key)]})
