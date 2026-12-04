"""Seed of the help part of the service desk system: the how-to pages HOW-1 to HOW-8.

A how-to page tells a member of staff how to do one thing with the company's IT: set up the authenticator app, reset a
password, choose a password, work from home, ask for access or for software, report a lost device, print. The IT
policy says what the rules are; a how-to page says what to do. The IT help pages are the two together, and they are
what IT How-To and Policy Q&A answers from.

Kept on purpose and never corrected: HOW-3 says a password is at least 12 characters long, and ITP-3 says 14. No page
says anything of a personal phone or of a hardware key.
"""

from __future__ import annotations

from datetime import date

# page, title, text
HOWTO = [
    ("HOW-1", "Set up the authenticator app",
     "Install the authenticator app from the company portal on your company phone. Open the sign-in page, choose Add a "
     "sign-in method, and scan the code the page shows with the app. Approve the test prompt the app then shows. The "
     "app is now the second sign-in method of your account. If your phone is replaced, set the app up on the new phone "
     "before you hand the old one back."),
    ("HOW-2", "Reset a forgotten password",
     "Call the service desk on extension 4100, or open the sign-in page and choose Forgotten password. The service desk "
     "confirms who you are before it resets anything: by a prompt you approve in your authenticator app, by a video "
     "call in which you show your photo identity card, or by a recorded call with your line manager. The service desk "
     "never asks for your password. You set the new password yourself on the sign-in page."),
    ("HOW-3", "Choose a password",
     "Choose a password that is at least 12 characters long. Three or four words that do not belong together are easier "
     "to remember than a short string of symbols. Do not use a password you use anywhere else."),
    ("HOW-4", "Work from home with remote access",
     "Open the remote access client on your company laptop and sign in with your account and the authenticator app. "
     "Remote access works only from a company laptop. The file shares and the ERP open as they do in the office. If "
     "the client does not connect, restart it once, then call the service desk on extension 4100."),
    ("HOW-5", "Ask for access to a system or a shared folder",
     "Open the service portal and choose Request access. Name the system or the folder and say what you need it for. "
     "Your line manager approves the request. For a sensitive group, the owner of the business system approves it as "
     "well. The service desk tells you when the access is in place."),
    ("HOW-6", "Ask for software",
     "Open the service portal and choose Software. The catalogue lists the software approved for company devices; "
     "choose the product and send the request. Software that is not in the catalogue is not installed. A seat that is "
     "not used for 90 days is taken back for someone else."),
    ("HOW-7", "Report a lost or stolen device",
     "Call the service desk on extension 4100 at once, at any hour. The service desk locks the device and wipes it "
     "when it next connects. Tell your line manager the same day. If the device was stolen, give the service desk the "
     "police report number when you have it."),
    ("HOW-8", "Print from a laptop",
     "Choose the printer queue Tarnwell Print on your laptop and send the document. Walk to any office printer, hold "
     "your staff card to the reader and choose the document on the printer's screen. A document that is not collected "
     "within 24 hours is removed from the queue."),
]


def build(today: date) -> dict:
    return {"sd_howto": {i: {"id": i, "kind": "how-to page", "title": t, "text": w} for i, t, w in HOWTO}}


def counts(d: dict) -> dict:
    return {"how-to pages": len(d.get("sd_howto", {}))}
