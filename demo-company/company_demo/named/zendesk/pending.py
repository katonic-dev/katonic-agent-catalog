"""What the spec records and nobody has built yet. The service does not start with a route or a tool without code, so
each name here answers 501 in the layout of a fault. No door is published in this state.

All that reads is built, and so are the two routes that change a ticket: only the four routes of the help centre that
change something are left. Whoever builds one takes its name out of its tuple and puts its function into ROUTES of
routes.py. The tests run over these tuples and shrink with them.
"""

from __future__ import annotations

from ..routes import RouteError, fault_of

STAGE_B1 = ()  # built: trail.py, desk.py
STAGE_B2 = ()  # built: helpcentre.py, channels.py
STAGE_C = ()  # built: search.py, terms.py
STAGE_D = ()  # built: tools.py
PART_TWO = ("CreateArticle", "UpdateArticle", "UpdateArticleByLocale", "UpdateTranslation")

LATER = "This route is not built yet."
IN_PART_TWO = "This route is part two and is not built yet."


def _stub(sentence: str):
    def answer(call):
        refused = fault_of(call, "fault", sentence)
        raise RouteError(501, refused.payload, refused.reason)

    return answer


ROUTES = {**{name: _stub(LATER) for name in (*STAGE_B1, *STAGE_B2, *STAGE_C)}, **{name: _stub(IN_PART_TWO) for name in PART_TWO}}
