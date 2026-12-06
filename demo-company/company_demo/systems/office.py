"""Office: the office pack's own system, record sets starting of_. The records every team works with, whatever its
department: meetings already held with their transcripts, documents sent for a second reading, and written progress
reports with the documents sent with them.

This file makes the app and lets each part register its operations on it:
- office_meetings: Meeting Notes and Actions.
- office_documents: Document Second Reader.
- office_reports: Report Claims Check.
The office system holds no rules. It numbers lines, paragraphs and sentences, names people from the register, adds up a
table of amounts and reads out the dates and figures a text holds. What a meeting decided, what a document lacks and
whether a statement is borne out are read by the agents. Nothing here sends notes, creates a task, changes or approves a
document, decides a payment or writes to anyone.
"""

from __future__ import annotations

from ..common import Ctx, make_subapp
from . import office_documents, office_meetings, office_reports

KEY = "office"
TITLE = "Office"
LINE = "Meetings with their transcripts, documents for a second reading, and progress reports with their attachments."

PARTS = [office_meetings, office_documents, office_reports]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The office system of the simulated Tarnwell Group: the records every team works with. It holds the meetings the "
        "meeting recorder kept, each with its invitation and its transcript; the documents sent for a second reading "
        "before they go out, each as numbered paragraphs under their headings; and the written progress reports the "
        "Tarnwell Community Fund received from the groups it funds, each with the documents sent with it. In a real "
        "installation these are the transcript store of the meeting tool, the document store and the grants system. It "
        "reads the register for the people it names. Each read gives one record whole; the system numbers it, adds up a "
        "table of amounts and reads out each date and figure with its value, and decides nothing. Each save is a draft "
        "kept on the record, refused when it does not hold to the record. Nothing here sends, creates a task, changes or "
        "approves a document, or decides a payment."))
    for part in PARTS:
        part.register(app, ctx)
    return app


__all__ = ["build", "KEY", "TITLE", "LINE"]
