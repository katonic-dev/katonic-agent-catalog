"""The second mapping of the Zendesk door, continued: the help centre, the chats and the two figures of the voice channel.
This file holds no test and imports nothing of the door's package."""

from named_zendesk_second import M, as_html, link, num, secs, t, uid

ARTICLE_KEYS = set(
    "id url html_url title body locale source_locale author_id section_id user_segment_id user_segment_ids label_names "
    "content_tag_ids outdated_locales permission_group_id draft promoted outdated position comments_disabled vote_count "
    "vote_sum upvote_count downvote_count created_at edited_at updated_at".split())
SECTION_KEYS = set(
    "id url html_url parent_section_id theme_template created_at updated_at name description locale source_locale category_id "
    "position outdated".split())
CATEGORY_KEYS = set("id url html_url created_at updated_at name description locale source_locale position outdated".split())
TRANSLATION_KEYS = set(
    "id url html_url locale title body draft outdated created_at updated_at source_id source_type created_by_id "
    "updated_by_id".split())
CHAT_KEYS = set(
    "id type timestamp duration visitor session agent_ids agent_names department_id department_name history count tags rating "
    "comment triggered triggered_response started_by missed unread conversions webpath response_time zendesk_ticket_id".split())
LINE_KEYS = set("type timestamp channel name nick msg options".split())
SESSION_KEYS = set(
    "id start_date end_date browser city country_code country_name ip platform region user_agent".split())
OWN = 9 * M + 900000
CATEGORY = {
    "id": 10000001, "url": link("/help_center/en-gb/categories/10000001"), "html_url": None, "created_at": None,
    "updated_at": None, "name": "Help centre (category of this door)",
    "description": "Supplied by the door: the company has help topics and nothing above them.", "locale": "en-gb",
    "source_locale": "en-gb", "position": 0, "outdated": False}
PERMISSION_GROUP = {"id": 11000001, "name": "Everyone who writes articles (group of this door)", "edit": [], "publish": [],
                    "built_in": True, "created_at": None, "updated_at": None}


# ------------------------------------------------------------------ the help centre
def aid(key):
    return 12 * M + num(key)


def sid(key):
    return OWN if key is None else 9 * M + num(key)


def article_keys(d):
    return sorted(d["su_articles"], key=num)


def topic_of(d, key):
    """The key of the topic an article is filed under, None for the section of the door."""
    held = d["su_articles"][key]["topics"]
    return held[0] if held else None


def last_change(held):
    """A review counts from the midnight of its date."""
    return max([held["reviewed_on"] + "T00:00", *([held["changed_at"]] if "changed_at" in held else [])], key=secs)


def article(d, key):
    held = d["su_articles"][key]
    return {
        **dict.fromkeys(("html_url", "user_segment_id", "vote_count", "vote_sum", "upvote_count", "downvote_count")),
        **{name: [] for name in ("user_segment_ids", "label_names", "content_tag_ids", "outdated_locales")},
        **dict.fromkeys(("promoted", "outdated"), False), **dict.fromkeys(("locale", "source_locale"), "en-gb"),
        "id": aid(key), "url": link(f"/help_center/en-gb/articles/{aid(key)}"), "title": held["title"],
        "body": as_html(held["text"]), "author_id": uid(held["owner_id"]), "section_id": sid(topic_of(d, key)),
        "permission_group_id": 11000001, "draft": held["published"] is False, "position": 0, "comments_disabled": True,
        "created_at": t(held.get("created_at")), "edited_at": t(held.get("changed_at")), "updated_at": t(last_change(held))}


def translation(d, key):
    held, whole = d["su_articles"][key], article(d, key)
    same = {name: whole[name] for name in ("locale", "title", "body", "draft", "outdated", "created_at", "updated_at")}
    return {**same, "id": 13 * M + num(key), "url": link(f"/help_center/articles/{aid(key)}/translations/en-gb"),
            "html_url": None, "source_id": aid(key), "source_type": "Article", "created_by_id": uid(held.get("created_by")),
            "updated_by_id": uid(held.get("changed_by"))}


def section(d, key):
    """A help topic, or the section of the door for None."""
    out = {**dict.fromkeys(("html_url", "parent_section_id", "theme_template", "created_at", "updated_at")),
           "id": sid(key), "url": link(f"/help_center/en-gb/sections/{sid(key)}"), "locale": "en-gb",
           "source_locale": "en-gb", "category_id": 10000001, "outdated": False}
    if key is None:
        return {**out, "name": "Not filed under a topic (section of this door)", "position": 1000,
                "description": "Supplied by the door for articles the company files under no topic."}
    return {**out, "name": d["su_topics"][key]["title"], "description": key, "position": num(key)}


def sections(d):
    return [section(d, key) for key in [*sorted(d["su_topics"], key=num), None]]


# ------------------------------------------------------------------ chats
def half_up(total, count):
    whole, rest = divmod(total, count)
    return whole + (1 if rest * 2 >= count else 0)


def waits(lines):
    """The seconds from the first line of each run of the caller to the line of the adviser that follows the run."""
    out = []
    for place, line in enumerate(lines):
        first = line["speaker"] == "caller" and (place == 0 or lines[place - 1]["speaker"] == "adviser")
        answers = [one["at_second"] for one in lines[place:] if one["speaker"] == "adviser"]
        if first and answers:
            out.append(answers[0] - line["at_second"])
    return out


def later(moment, seconds):
    """A time so many seconds after one of the company, within the same day."""
    whole = secs(moment) % 86400 + seconds
    return f"{moment[:10]}T{whole // 3600:02d}:{whole // 60 % 60:02d}:{whole % 60:02d}Z"


def chat(d, key):
    held = d["su_chats"][key]
    contact, agent = d["su_contacts"][held["contact_id"]], d["rg_employees"][held["adviser_id"]]["name"]
    visitor, adviser = str(uid(held["contact_id"])), str(uid(held["adviser_id"]))
    lines, times = held["lines"], waits(held["lines"])
    spoke = {who: len([one for one in lines if one["speaker"] == who]) for who in ("adviser", "caller")}
    history = [{"type": "chat.msg", "timestamp": later(held["started_at"], one["at_second"]), "channel": "#" + key,
                "name": agent if one["speaker"] == "adviser" else contact["name"],
                "nick": f"agent:{adviser}" if one["speaker"] == "adviser" else f"visitor:{visitor}", "msg": one["text"],
                "options": ""} for one in lines]
    unknown = ("browser", "city", "country_code", "country_name", "ip", "platform", "region", "user_agent")
    return {
        **dict.fromkeys(("department_id", "department_name", "rating", "comment", "triggered", "triggered_response",
                         "started_by")),
        "id": key, "type": "chat", "timestamp": t(held["started_at"]),
        "duration": secs(held["ended_at"]) - secs(held["started_at"]),
        "visitor": {"id": visitor, "name": contact["name"], "email": contact["email"] or "", "phone": "", "notes": ""},
        "session": {**dict.fromkeys(unknown), "id": key, "start_date": t(held["started_at"]), "end_date": t(held["ended_at"])},
        "agent_ids": [adviser], "agent_names": [agent], "history": history,
        "count": {"agent": spoke["adviser"], "visitor": spoke["caller"], "total": len(lines)},
        "tags": ["asked-not-to-keep"] if held["asked_not_to_keep"] else [], "missed": False, "unread": False,
        "conversions": [], "webpath": [],
        "response_time": {"first": times[0], "avg": half_up(sum(times), len(times)), "max": max(times)} if times else
                         {"first": None, "avg": None, "max": None},
        "zendesk_ticket_id": num(held["ticket_id"]) if held["ticket_id"] else None}


def newest_chats(d):
    """The keys of the chats, the newest first; of two at one time the higher key first."""
    return [key for _, key in sorted(((secs(one["started_at"]), key) for key, one in d["su_chats"].items()), reverse=True)]


# ------------------------------------------------------------------ the voice channel
def overview(d, day):
    calls = [one for one in d["su_calls"].values() if one["started_at"].startswith(day)]
    talk = sum(secs(one["ended_at"]) - secs(one["started_at"]) for one in calls)
    hold = 0
    for one in calls:
        hold += sum(event["at_second"] * {"hold ended": 1, "hold started": -1}.get(event["kind"], 0) for event in one["events"])
    out = dict.fromkeys((
        "average_callback_wait_time", "average_queue_wait_time", "average_time_to_answer", "average_wrap_up_time",
        "max_calls_waiting", "max_queue_wait_time", "total_callback_calls", "total_calls_abandoned_in_queue",
        "total_calls_outside_business_hours", "total_calls_with_exceeded_queue_wait_time",
        "total_calls_with_requested_voicemail", "total_embeddable_callback_calls", "total_textback_requests",
        "total_voicemails", "total_wrap_up_time"))
    return {**out, "total_calls": len(calls), "total_inbound_calls": len(calls), "total_outbound_calls": 0,
            "total_call_duration": talk, "average_call_duration": half_up(talk, len(calls)) if calls else 0,
            "total_hold_time": hold, "average_hold_time": half_up(hold, len(calls)) if calls else 0}
