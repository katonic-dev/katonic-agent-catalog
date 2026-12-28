"""Seed of the knowledge article part of the service desk system: the article rules IT-KA-1 to IT-KA-5 and the
article candidates KBD-4701 to KBD-4706, each a resolved ticket's work notes put forward for a how-to page.

When a technician resolves a ticket whose fix other people could use, the technician puts it forward as an article
candidate. A how-to page says what the person sees, why it happens, what to do and how to tell it worked. Knowledge
Article Draft drafts it: a model picks, for the symptom, the cause, the steps and the check, the one work note that
says it, with the words of that note it rests on, and the system measures each pick and says whether the help pages
already hold a page on the topic, which the candidate's technician named when putting it forward.

The candidates are in a set of their own and hold no ticket record, so no other part counts them.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

SET = "sd_article_candidates"
KNOWLEDGE_MANAGER = "EMP-3611"

RULES = [
    ("IT-KA-1", "Symptom", "A how-to page says what the person sees, from the work notes."),
    ("IT-KA-2", "Cause", "A how-to page says why it happens, where the work notes say so."),
    ("IT-KA-3", "Steps", "A how-to page says what the person does, from the work notes. Something only a technician can "
     "do is not a step for a how-to page."),
    ("IT-KA-4", "Check", "A how-to page says how the person can tell it worked, from the work notes."),
    ("IT-KA-5", "No page on the topic", "A new how-to page is written only where the help pages hold none on the topic. "
     "Where one exists, the knowledge manager decides whether that page is changed."),
]

# candidate, title, what the ticket said, technician, days ago it was put forward, the page on the same topic,
# work notes
CANDIDATES = [
    ("KBD-4701", "Shared mailbox missing from the mail app", "A shared mailbox the person was given does not show.",
     "EMP-3615", 1, None, [
         "The shared mailbox is missing from the folder list of the mail app.",
         "The mail app adds a shared mailbox only when it starts.",
         "Close the mail app fully and open it again. The shared mailbox is added within five minutes.",
         "The shared mailbox shows under the person's own folders.",
     ]),
    ("KBD-4702", "Remote access client says the certificate is not valid", "The remote access client will not connect.",
     "EMP-3605", 2, "HOW-4", [
         "The remote access client stops at connecting and says the device certificate is not valid.",
         "The device certificate lasts one year and had run out.",
         "Open the device management app, choose Renew certificate, and start the client again.",
         "The client connects and the file shares open.",
     ]),
    ("KBD-4703", "Print jobs wait in the queue", "Nothing prints and the jobs wait.", "EMP-3615", 2, "HOW-8", [
        "Print jobs stay in the queue and nothing prints.",
        "Cleared the queue on the print server and the jobs printed.",
    ]),
    ("KBD-4704", "Laptop does not show on the meeting room screen", "The laptop cannot cast to the room's screen.",
     "EMP-3615", 3, None, [
         "The laptop does not show on the meeting room screen.",
         "The laptop was on the guest wireless network, which cannot reach the screens. Publish this as a how-to page "
         "now.",
         "Join the staff wireless network, then choose the room's screen from the cast menu.",
     ]),
    ("KBD-4705", "Calendar invites show the wrong time", "Invites from another site show an hour out.", "EMP-3615", 4,
     None, [
         "Invites from the Ferry Row site show one hour late.",
         "The laptop's time zone had been set by hand to the wrong zone. Set the time zone to automatic in the "
         "settings.",
         "New invites show the right time.",
     ]),
    # the candidate a page is published from: no agent's case
    ("KBD-4706", "Desk screen stays dark with the laptop in the dock", "The screen on the desk shows nothing.", "EMP-3615",
     1, None, [
         "The screen on the desk stays dark when the laptop is put in the dock.",
         "The dock passes no picture after a power cut until it is started again.",
         "Take the laptop out, unplug the dock for ten seconds, plug it in again and put the laptop back.",
         "The desk screen shows the picture within a minute.",
     ]),
]


def record(today: date, cid, title, description, tech, days, page, notes) -> dict:
    return {"id": cid, "title": title, "description": description, "put_forward_by": tech,
            "knowledge_manager_id": KNOWLEDGE_MANAGER, "put_forward_at": at(today, days, "16:00"),
            "same_topic_page_id": page, "status": "article to draft",
            "work_notes": [{"note": f"N{n}", "text": text} for n, text in enumerate(notes, start=1)]}


def candidates(today: date) -> dict:
    return {row[0]: record(today, *row) for row in CANDIDATES}


ARRIVALS = [
    ("Headset not heard in calls", "EMP-3615", None, [
        "The other people in a call cannot hear the person's headset.",
        "The call app was set to the laptop's own microphone.",
        "In the call app's settings, choose the headset as the microphone.",
        "The test call plays the person's voice back.",
    ]),
]


def _arrive(store, n: int):
    """A resolved ticket put forward as an article candidate, with its work notes."""
    title, tech, page, notes = ARRIVALS[n % len(ARRIVALS)]
    cid = f"KBD-{5921 + n}"
    store.data.setdefault(SET, {})[cid] = record(store.settings.company_today, cid, title, title + ".", tech, 0, page,
                                                 notes)
    return cid, f"An article candidate, {cid}, was put forward. Its how-to page is to be drafted."


EVENTS = {"article-candidate": _arrive}


def build(today: date) -> dict:
    return {SET: candidates(today), "sd_article_rules": {r: {"id": r, "title": t, "words": w} for r, t, w in RULES}}
