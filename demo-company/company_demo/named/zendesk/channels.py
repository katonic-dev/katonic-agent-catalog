"""The chats of the Zendesk door and the figures of its voice channel.

A chat is a chat of the company with its lines. The figures are worked out from the company's phone calls. A figure the
company does not record is null, and 0 says that there was none.
"""

from __future__ import annotations

from . import ids
from .shared import administrator, from_unix, masked, not_found, unix, when

CHATS, CALLS = "su_chats", "su_calls"
_NOT_RECORDED = (
    "average_callback_wait_time", "average_queue_wait_time", "average_time_to_answer", "average_wrap_up_time",
    "max_calls_waiting", "max_queue_wait_time", "total_callback_calls", "total_calls_abandoned_in_queue",
    "total_calls_outside_business_hours", "total_calls_with_exceeded_queue_wait_time",
    "total_calls_with_requested_voicemail", "total_embeddable_callback_calls", "total_textback_requests",
    "total_voicemails", "total_wrap_up_time")
_QUEUE = ("agents_online", "ai_agent_calls", "average_wait_time", "callbacks_waiting", "calls_waiting",
          "embeddable_callbacks_waiting", "longest_wait_time")


def _mean(total: int, count: int) -> int:
    """The mean as a whole number, a half rounded up. 0 where there is nothing to divide."""
    return (2 * total + count) // (2 * count) if count else 0


def _length(record: dict) -> int:
    """The seconds from the start of a call or a chat to its end."""
    return unix(record["ended_at"]) - unix(record["started_at"])


# ------------------------------------------------------------------ chats
def _response_time(lines: list[dict]) -> dict:
    """How long the customer waited. A wait begins with the first line of the caller after the start or after the
    adviser, and ends with the adviser's next line. A wait that no line ends does not count."""
    waits, since = [], None
    for line in lines:
        if line["speaker"] == "caller":
            since = line["at_second"] if since is None else since
        elif since is not None:
            waits.append(line["at_second"] - since)
            since = None
    if not waits:
        return {"first": None, "avg": None, "max": None}
    return {"first": waits[0], "avg": _mean(sum(waits), len(waits)), "max": max(waits)}


def chat(call, key: str) -> dict:
    """The full form of a chat. A speaker the door does not know is a fault, never a line left out."""
    data = call.store.data
    held, start = data[CHATS][key], unix(data[CHATS][key]["started_at"])
    contact, adviser = data["su_contacts"][held["contact_id"]], data["rg_employees"][held["adviser_id"]]
    visitor_id, agent_id = str(ids.user_id(contact["id"])), str(ids.user_id(held["adviser_id"]))
    who = {"adviser": (adviser["name"], f"agent:{agent_id}"), "caller": (contact["name"], f"visitor:{visitor_id}")}
    history = []
    for line in held["lines"]:
        name, nick = who[line["speaker"]]
        history.append({"type": "chat.msg", "timestamp": when(from_unix(start + line["at_second"])),
                        "channel": f"#{ids.chat_id(key)}", "name": name, "nick": nick, "msg": masked(line["text"]),
                        "options": ""})
    from_agent = sum(line["speaker"] == "adviser" for line in held["lines"])
    ticket = held.get("ticket_id")
    return {
        "id": ids.chat_id(key), "type": "chat", "timestamp": when(held["started_at"]), "duration": _length(held),
        "visitor": {"id": visitor_id, "name": contact["name"], "email": contact["email"] or "", "phone": "", "notes": ""},
        "session": {
            "id": ids.chat_id(key), "start_date": when(held["started_at"]), "end_date": when(held["ended_at"]),
            "browser": None, "city": None, "country_code": None, "country_name": None, "ip": None, "platform": None,
            "region": None, "user_agent": None},
        "agent_ids": [agent_id], "agent_names": [adviser["name"]], "department_id": None, "department_name": None,
        "history": history,
        "count": {"agent": from_agent, "visitor": len(history) - from_agent, "total": len(history)},
        "tags": ["asked-not-to-keep"] if held.get("asked_not_to_keep") else [],
        "rating": None, "comment": None, "triggered": None, "triggered_response": None, "started_by": None,
        "missed": False, "unread": False, "conversions": [], "webpath": [],
        "response_time": _response_time(held["lines"]), "zendesk_ticket_id": ids.ticket_id(ticket) if ticket else None}


def list_chats(call):
    """All chats, the newest first. With ids the answer is a map of those that are there, in the order asked."""
    administrator(call)
    held = call.store.data[CHATS]
    if "ids" in call.query:
        found = [key for key in dict.fromkeys(ids.chat_key(call.store, given) for given in call.query["ids"]) if key]
        return {"docs": {ids.chat_id(key): chat(call, key) for key in found}, "count": len(found)}
    newest = sorted(held, key=lambda key: (unix(held[key]["started_at"]), ids.chat_id(key)), reverse=True)
    return {"chats": [chat(call, key) for key in newest], "count": len(newest), "next_url": None, "prev_url": None}


def show_chat(call):
    administrator(call)
    key = ids.chat_key(call.store, call.path["chat_id"])
    if key is None:
        raise not_found(call, f"There is no chat with the id {call.path['chat_id']}.")
    return chat(call, key)


# ------------------------------------------------------------------ the voice channel
def _on_hold(record: dict) -> int:
    """The seconds of a call on hold. A hold that no entry ends lasts until the end of the call."""
    started, total = None, 0
    for event in record["events"]:
        if event["kind"] == "hold started":
            started = event["at_second"]
        elif event["kind"] == "hold ended" and started is not None:
            total, started = total + event["at_second"] - started, None
    return total if started is None else total + _length(record) - started


def account_overview(call):
    """The calls that began on the company's date. All are read as inbound: the company holds no direction of a call."""
    held = [record for record in call.store.data[CALLS].values() if record["started_at"][:10] == str(call.today)[:10]]
    count, talked, on_hold = len(held), sum(map(_length, held)), sum(map(_on_hold, held))
    return {"account_overview": {
        **dict.fromkeys(_NOT_RECORDED), "total_calls": count, "total_inbound_calls": count, "total_outbound_calls": 0,
        "total_call_duration": talked, "average_call_duration": _mean(talked, count), "total_hold_time": on_hold,
        "average_hold_time": _mean(on_hold, count)}}


def current_queue_activity(call):
    """Nobody is calling a simulated line."""
    return {"current_queue_activity": dict.fromkeys(_QUEUE, 0)}
