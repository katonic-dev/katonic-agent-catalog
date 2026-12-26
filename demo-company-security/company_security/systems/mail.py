"""Mail protection, the base. Mail protection: the mail gateway and the report box, with the approved reply wording for
each verdict. The base holds the reply wordings; each agent's part registers its own operations on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_mail import SET
from .shared import parts_of

KEY = "mail"
TITLE = "Mail protection"
LINE = (
    "Mail protection: the mail gateway and the report box, with the approved reply wording for each "
    "verdict.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The mail protection system of the simulated company: the mail gateway and the box employees report "
        "emails to. It holds the approved reply wording for each verdict. Beside it it holds the records each "
        "agent reads, under added_by_the_company with every rule measured. The saves are drafts for a named "
        "person. A verdict is confirmed and the replies are recorded as sent only by an operation marked (change), in "
        "the name of a member of staff: get_mail_authority_rules says who decides. No operation opens a link or an "
        "attachment, purges mail, blocks a sender or sends a real message."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/reply-wordings", "list_reply_wordings", "List the reply wordings",
         "List the reply wordings the mail protection system holds, each with these fields: id, verdict, wording. No filter. "
         "It reads only.")
    def list_reply_wordings():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} reply wordings.")

    @reg(app, "get", "/reply-wordings/{reply_wording_id}", "get_reply_wording", "Get one reply wording",
         "Read one reply wording with these fields: id, verdict, wording. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_reply_wording(reply_wording_id: str = Path(..., description="The reply wording id, for example SERW-1.")):
        record = d().get(SET, {}).get(reply_wording_id.strip().upper())
        if record is None:
            raise not_found("reply wording", reply_wording_id.strip().upper(),
                            "The reply wordings are SERW-1 to SERW-4.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
