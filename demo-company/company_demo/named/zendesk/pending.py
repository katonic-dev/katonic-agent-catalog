"""What the spec records and nobody has built yet. The service does not start with a route or a tool without code, so
each name here answers 501 in the layout of a fault. No door is published in this state.

A stage that builds a route takes its name out of its tuple and puts its function into ROUTES of routes.py. A tool with
a handler goes from STAGE_D into HANDLERS of tools.py. The tests run over these tuples and shrink with them.
"""

from __future__ import annotations

from ..routes import RouteError, call_of_tool, fault_of

STAGE_B1 = (  # trail.py, desk.py
    "ListAuditsForTicket", "ShowTicketAudit", "ShowTicketMetricsByTicket", "ListTicketAudits", "ListTicketMetrics",
    "ShowTicketMetrics", "ListViews", "ShowView", "ListTicketsFromView", "ListMacros", "ListSLAPolicies", "ShowSLAPolicy",
    "ListQueues", "ListRequests", "ShowRequest", "ListSatisfactionRatings")
STAGE_B2 = (  # helpcentre.py, channels.py
    "ListArticles", "ListArticlesByLocale", "ShowArticle", "ShowArticleByLocale", "ListSections", "ListSectionsByLocale",
    "ShowSection", "ShowSectionByLocale", "ListCategories", "ListCategoriesByLocale", "ShowCategory",
    "ShowCategoryByLocale", "ListArticlesInSection", "ListArticlesInSectionByLocale", "ListTranslations",
    "ShowTranslation", "ListHelpCenterLocales", "ListPermissionGroups", "ListUserSegments", "ListChats", "ShowChat",
    "ShowAccountOverview", "ShowCurrentQueueActivity")
STAGE_C = ("ListSearchResults",)  # search.py
STAGE_D = ("C_incidents_list_active_incidents", "check_execution", "resolve_tool_schema")  # tools.py: handlers of tools
PART_TWO = ("CreateTicket", "UpdateTicket", "CreateArticle", "UpdateArticle", "UpdateArticleByLocale", "UpdateTranslation")

LATER = "This route is not built yet."
IN_PART_TWO = "This route is part two and is not built yet."


def _stub(sentence: str, of_a_tool: bool = False):
    def answer(call):
        refused = fault_of(call_of_tool(call) if of_a_tool else call, "fault", sentence)
        raise RouteError(501, refused.payload, refused.reason)

    return answer


ROUTES = {**{name: _stub(LATER) for name in (*STAGE_B1, *STAGE_B2, *STAGE_C)}, **{name: _stub(IN_PART_TWO) for name in PART_TWO}}
HANDLERS = {name: _stub(LATER, of_a_tool=True) for name in STAGE_D}
