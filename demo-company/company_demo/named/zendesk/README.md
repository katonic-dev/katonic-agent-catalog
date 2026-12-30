# The Zendesk door of the support system

This door gives the company's support records the tool list of Zendesk's own plugin and a recorded part of the
product's public API. An agent or a program built for that product can be pointed at it and tested on the simulated
company.

## What it plays

The 34 tool names are those of Zendesk's plugin, as its public listing showed them on 28 December 2026. Nobody
publishes what the tools take or answer. Here each tool takes and answers what the operation of Zendesk's public API
does that its name stands for. The API side answers a recorded part of that public API: the same paths, parameters,
field names, paging and error layouts, on simulated records.

It is not Zendesk, and it is not affiliated with or endorsed by Zendesk, Inc.
It plays the product for a simulated company, and it calls nothing outside this service. The "account" is the
company's own support records in the product's shape: the same tickets, chats, contacts, customers and help articles
that the plain door of the support system reads (`support/mcp`) and that the Intercom door shows in its own way.

31 of the 34 tools are routes of the API side. The code of the route answers both sides, and the answer of the tool is
the body of the route's answer. Three tools have code of their own: `C_incidents_list_active_incidents`,
`check_execution` and `resolve_tool_schema`.

The rules every named door keeps to are in `../README.md`. What is recorded of the product, with the pages it was read
from, is in `../specs/zendesk.json`.

## Addresses

| Side | Address |
|---|---|
| MCP, the one server | `support/zendesk/mcp`, or `support/zendesk/integrations/mcp` as in the vendor's address |
| MCP over SSE | `support/zendesk/integrations/mcp/sse`, or `support/zendesk/sse` |
| API, everything | `support/zendesk/rest/api/v2/...` |
| API, reading only | `support/zendesk/rest-read/api/v2/...` |

The vendor's own address is `https://mcp.zendesk.com/integrations/mcp`. It is never called. `?effects=read` on an MCP
address lists and runs the 29 tools that read and refuses the 5 that change. `GET support/zendesk` says what the door
is, without a key and without showing one.

**The vendor's Ruby library** (`zendesk_api_client_rb`) takes `<base>/api/v2` as its address, where `<base>` is the
address that ends in `rest`. Set `allow_http` to true for an http address. The library adds `/token` to the user name
itself, so give it the employee's id alone. It follows the addresses inside answers, and every address in an answer
leads back to the door. All of them open but one kind: the `url` of an option of a drop-down field, whose route is not
served and answers 404. The option stands whole in the field.

**The vendor's PHP library** (`zendesk_api_client_php`) takes a host and no path. It cannot be pointed at this door.

### The tools

| Tool | Route | Effect |
|---|---|---|
| `C_helpcenter_createArticle` | `CreateArticle` | changes |
| `C_helpcenter_listArticles` | `ListArticlesByLocale`, `ListArticles` | reads |
| `C_helpcenter_listCategories` | `ListCategoriesByLocale`, `ListCategories` | reads |
| `C_helpcenter_listSections` | `ListSectionsByLocale`, `ListSections` | reads |
| `C_helpcenter_showArticle` | `ShowArticleByLocale`, `ShowArticle` | reads |
| `C_helpcenter_updateArticle` | `UpdateArticleByLocale`, `UpdateArticle` | changes |
| `C_helpcenter_updateTranslation` | `UpdateTranslation` | changes |
| `C_incidents_list_active_incidents` | none | reads |
| `C_tickets_createTicket` | `CreateTicket` | changes |
| `C_tickets_getTicketById` | `ShowTicket` | reads |
| `C_tickets_updateTicket` | `UpdateTicket` | changes |
| `C_users_getUserById` | `ShowUser` | reads |
| `C_zendesk-public-api_get_chat` | `ShowChat` | reads |
| `C_zendesk-public-api_get_talk_account_overview` | `ShowAccountOverview` | reads |
| `C_zendesk-public-api_get_talk_current_queue_activity` | `ShowCurrentQueueActivity` | reads |
| `C_zendesk-public-api_list_chats` | `ListChats` | reads |
| `C_zendesk-public-api_list_groups` | `ListGroups` | reads |
| `C_zendesk-public-api_list_macros` | `ListMacros` | reads |
| `C_zendesk-public-api_list_organizations` | `ListOrganizations` | reads |
| `C_zendesk-public-api_list_queues` | `ListQueues` | reads |
| `C_zendesk-public-api_list_requests` | `ListRequests` | reads |
| `C_zendesk-public-api_list_satisfaction_ratings` | `ListSatisfactionRatings` | reads |
| `C_zendesk-public-api_list_search_results` | `ListSearchResults` | reads |
| `C_zendesk-public-api_list_slapolicies` | `ListSLAPolicies` | reads |
| `C_zendesk-public-api_list_ticket_audits` | `ListTicketAudits` | reads |
| `C_zendesk-public-api_list_ticket_metrics` | `ListTicketMetrics` | reads |
| `C_zendesk-public-api_list_tickets` | `ListTickets` | reads |
| `C_zendesk-public-api_list_tickets_from_view` | `ListTicketsFromView` | reads |
| `C_zendesk-public-api_list_users` | `ListUsers` | reads |
| `C_zendesk-public-api_list_views` | `ListViews` | reads |
| `C_zendesk-public-api_show_request` | `ShowRequest` | reads |
| `C_zendesk-public-api_show_ticket_metrics` | `ShowTicketMetrics` | reads |
| `check_execution` | none | reads |
| `resolve_tool_schema` | none | reads |

### The routes

The API side has 58 routes: 52 that read and 6 that change. Each path stands below `api/v2/`, and `.json` at its end
changes nothing. 36 routes answer the 31 tools, because five tools have two routes each. The other 22 are there so
that a caller can follow an id that an answer gave, learn the language of the help centre, or try a credential.

| Route | Method and path | Effect |
|---|---|---|
| `ListTickets` | `GET tickets` | reads |
| `CreateTicket` | `POST tickets` | changes |
| `ShowTicket` | `GET tickets/{ticket_id}` | reads |
| `UpdateTicket` | `PUT tickets/{ticket_id}` | changes |
| `ListTicketComments` | `GET tickets/{ticket_id}/comments` | reads |
| `ListAuditsForTicket` | `GET tickets/{ticket_id}/audits` | reads |
| `ShowTicketAudit` | `GET tickets/{ticket_id}/audits/{ticket_audit_id}` | reads |
| `ShowTicketMetricsByTicket` | `GET tickets/{ticket_id}/metrics` | reads |
| `ListTicketAudits` | `GET ticket_audits` | reads |
| `ListTicketMetrics` | `GET ticket_metrics` | reads |
| `ShowTicketMetrics` | `GET ticket_metrics/{ticket_metric_id}` | reads |
| `ListTicketFields` | `GET ticket_fields` | reads |
| `ShowTicketField` | `GET ticket_fields/{ticket_field_id}` | reads |
| `ListUsers` | `GET users` | reads |
| `ShowUser` | `GET users/{user_id}` | reads |
| `ShowCurrentUser` | `GET users/me` | reads |
| `ListOrganizations` | `GET organizations` | reads |
| `ShowOrganization` | `GET organizations/{organization_id}` | reads |
| `ListGroups` | `GET groups` | reads |
| `ShowGroupById` | `GET groups/{group_id}` | reads |
| `ListViews` | `GET views` | reads |
| `ShowView` | `GET views/{view_id}` | reads |
| `ListTicketsFromView` | `GET views/{view_id}/tickets` | reads |
| `ListMacros` | `GET macros` | reads |
| `ListSLAPolicies` | `GET slas/policies` | reads |
| `ShowSLAPolicy` | `GET slas/policies/{sla_policy_id}` | reads |
| `ListQueues` | `GET queues` | reads |
| `ListRequests` | `GET requests` | reads |
| `ShowRequest` | `GET requests/{request_id}` | reads |
| `ListSatisfactionRatings` | `GET satisfaction_ratings` | reads |
| `ListSearchResults` | `GET search` | reads |
| `ListArticles` | `GET help_center/articles` | reads |
| `ListArticlesByLocale` | `GET help_center/{locale}/articles` | reads |
| `ShowArticle` | `GET help_center/articles/{article_id}` | reads |
| `ShowArticleByLocale` | `GET help_center/{locale}/articles/{article_id}` | reads |
| `UpdateArticle` | `PUT help_center/articles/{article_id}` | changes |
| `UpdateArticleByLocale` | `PUT help_center/{locale}/articles/{article_id}` | changes |
| `CreateArticle` | `POST help_center/{locale}/sections/{section_id}/articles` | changes |
| `ListSections` | `GET help_center/sections` | reads |
| `ListSectionsByLocale` | `GET help_center/{locale}/sections` | reads |
| `ShowSection` | `GET help_center/sections/{section_id}` | reads |
| `ShowSectionByLocale` | `GET help_center/{locale}/sections/{section_id}` | reads |
| `ListCategories` | `GET help_center/categories` | reads |
| `ListCategoriesByLocale` | `GET help_center/{locale}/categories` | reads |
| `ShowCategory` | `GET help_center/categories/{category_id}` | reads |
| `ShowCategoryByLocale` | `GET help_center/{locale}/categories/{category_id}` | reads |
| `ListArticlesInSection` | `GET help_center/sections/{section_id}/articles` | reads |
| `ListArticlesInSectionByLocale` | `GET help_center/{locale}/sections/{section_id}/articles` | reads |
| `ListTranslations` | `GET help_center/articles/{article_id}/translations` | reads |
| `ShowTranslation` | `GET help_center/articles/{article_id}/translations/{locale}` | reads |
| `ListHelpCenterLocales` | `GET help_center/locales` | reads |
| `ListPermissionGroups` | `GET guide/permission_groups` | reads |
| `ListUserSegments` | `GET help_center/user_segments` | reads |
| `ListChats` | `GET chat/chats` | reads |
| `ShowChat` | `GET chat/chats/{chat_id}` | reads |
| `ShowAccountOverview` | `GET channels/voice/stats/account_overview` | reads |
| `ShowCurrentQueueActivity` | `GET channels/voice/stats/current_queue_activity` | reads |
| `UpdateTranslation` | `PUT help_center/articles/{article_id}/translations/{locale}` | changes |

## Before the first call

- **Who the door acts as.** The product acts as the user who signed in. Here it is `EMP-3043`, the customer service
  lead, unless the caller names another of the 19 employees of customer service: `?user=EMP-3384` in the address, the
  header `X-Demo-User: EMP-3384` on the API side, or the user part of Basic. A contact of a customer is not accepted,
  and neither is an employee of another department. The Intercom door acts as `EMP-3384` when nobody is named: another
  default, on the same records.
- **What depends on who acts.** Every employee sees the same records. Four things differ: what is for the
  administrator, the word `me` in a search, `GET users/me`, and whose name a change carries. `EMP-3043` is the one
  administrator. The other 18 are agents.
- **For the administrator only** are eight routes: `ListTicketAudits`, `ListSLAPolicies`, `ShowSLAPolicy`,
  `ListQueues`, `ListSatisfactionRatings`, `ListChats`, `ShowChat` and `ListPermissionGroups`, and the value
  `access=agents` of `ListMacros`. An agent gets 403 there, also for a record that does not exist.
- **The key is the company's own**, as `Authorization: Bearer <key>`, as `X-API-Key: <key>`, or as Basic. Basic needs
  the user part EMP-3043/token, with an employee's id before the slash, and the key as password. Nothing before
  `/token` is `EMP-3043`. The chat routes take a Bearer token only; `X-API-Key` passes there too. The product tells a
  caller with a wrong Basic key nothing but "Couldn't authenticate you", and so does the door. The sentence that says
  what was wrong with the form goes to the log of the service. A call that holds the key anywhere else as well, in the
  address, a header, a body or an argument, is refused with 400, and nothing of it is repeated. The host name of the
  address is not looked at. A key that HTML writes with entities or cuts with tags is found too, and so is one without
  the `=` signs at its end. The server's own log writes the key in an address as `***`. A key under 8 characters is
  not refused: the page of all named doors says what holds for it.
- **An id is a whole number**, and a chat's id is a text. The company's key (`TKT-4101`) is not an id. It stands in
  `external_id` of a ticket, a user and an organization, and first in the `description` of a group and a section. An
  id of one type is never found as another type.
- **Times are the company's minutes, read as UTC**: `2026-11-30T08:30` is written `2026-11-30T08:30:00Z`. Today is the
  company's date, not the clock of the machine. The company has a date and no clock.
- **Null is what the company does not hold**, and 0 says that there was none. No date is held of a user, an
  organization, a group, a section or a view. No email is held of an employee, and of a phone number only the last
  digits.
- **The help centre has one language, `en-gb`**: the company writes British English. Another language is not found,
  `EN-GB` in capitals too. A `locale` in the query of a path that names the language already is passed over.
- **A card number is cut to its last digits** in every text by or about a customer. A mark that a customer is
  vulnerable never travels, in no field and in no search. A text with a card number in it is not taken.
- **Nothing is dropped without a word.** An argument a tool does not have is refused, and so is a field that a body does
  not have. A parameter of the reference that the door does not serve is refused by name. A name the reference does not
  print is passed over, as in the product, and stands under `ignored` in `GET /admin/calls`. Inside `page[...]` an
  unknown name is refused on a list that pages by cursor, and every name on a list with numbered pages only. Of two
  equal names in one object of a body the last one counts, as in any reader of JSON.

### Pages

- **Numbered pages.** `page` counts from 1, and `per_page` is 100 when left out, 30 in the help centre. The answer
  holds `count` of the whole list, `next_page` and `previous_page`. Numbered pages reach page 100 and record 10,000;
  in the search they reach record 1,000.
- **Pages by cursor.** `page[size]` from 1 to 100 turns them on. The answer holds `meta` and `links` and no `count`.
  On the first page `links.prev` is null, and on the last `links.next`. An empty page has no cursor, `next` or `prev`.
  A cursor is good for the same list with the same parameters and size.
- **`has_more` speaks of the way the caller goes.** On a page asked with `page[before]` it says whether records stand
  before the page. On every other page it says whether records follow.
- **The help centre** gives `links.last` as well, the address of the last page. It stays on an empty page while the
  list holds records. The header `Link` is not sent.
- **In a tool** `page` is a whole number, or an object such as `{"size": 20, "after": "..."}` for a page by cursor.
  The search takes the number only, and `C_zendesk-public-api_list_ticket_audits` the object only.
- `ListTicketAudits` pages by cursor only, with four fields at the top of the answer: `after_url`, `after_cursor`,
  `before_url` and `before_cursor`. `page` and `per_page` are passed over there. `ListTicketFields` gives all fields
  in one answer, or pages by cursor. `ListSearchResults` has numbered pages only: `page[size]` is refused there, and so
  is any other name inside `page[...]`.

### Order

- Where a route has both `sort` and `sort_by`, `sort` goes with pages by cursor and `sort_by` with numbered pages. The
  other way round is refused, and the refusal says what to send. The same holds for `sort` and `sort_order` on the
  comments and the audits of a ticket.
- `sort_order=desc` without `sort_by` turns the usual order round. In a view it does nothing, because the view has an
  order of its own. In the help centre it is the direction of `position`. Every article has the position 0, so it does
  not turn the articles.
- A null comes last in both directions. Equal values stand by id, ascending. Text is sorted with capitals and small
  letters alike.

### Refusals

A refusal has the product's layout for its case. Where the product prints a short text and no reason, the reason
stands in `GET /admin/calls`. A tool is refused with the body of its route. Three things are said to a tool in a plain
sentence instead: an argument it does not have, an id it needs and did not get, and a change at an address that only
reads.

| Case | Status | When | Body |
|---|---|---|---|
| `no_key` | 401 | no credential | `{"error":{"title":"Unauthorized","message":"<sentence>"}}` |
| `wrong_key` | 401 | a wrong key | `{"error":"Couldn't authenticate you"}`, or `invalid_token` for a Bearer token |
| `unknown_user` | 401 | a person who has no seat | `{"error":"Couldn't authenticate you"}` |
| `no_route` | 404 | a path that is not served | `{"error":"InvalidEndpoint","description":"Not found"}` |
| `wrong_method` | 404 | a method the path does not take | `{"error":"InvalidEndpoint","description":"Not found"}` |
| `read_only` | 403 | a change where only reading is open | `{"error":{"title":"Forbidden","message":"<sentence>"}}` |
| `not_permitted` | 403 | for the administrator only | `{"error":"Forbidden","description":"<sentence>"}` |
| `not_found` | 404 | no such record | `{"error":"RecordNotFound","description":"Not found"}` |
| `bad_value` | 400 | a bad value | `{"error":"Invalid <name> parameter: <value>","description":"<sentence>"}` |
| `bad_page` | 400 | bad paging or order | `{"errors":[{"code":"InvalidPaginationParameter","title":"<sentence>"}]}` |
| `bad_cursor` | 400 | a cursor that is not of this list | as `bad_page`, with the title `page[after] is not valid` |
| `not_served` | 400 | a parameter the door does not serve | as `bad_value` |
| `missing` | 422 | a needed part that is missing | as `invalid`; in the query as `bad_value`, with 400 |
| `unknown_field` | 422 | a field the body does not have | as `invalid` |
| `invalid` | 422 | a ticket that is not valid | see below |
| `closed_ticket` | 422 | an update of a closed ticket | as `invalid`, under `status`, with the product's short text |
| `conflict` | 409 | a safe update that comes too late | `{"error":"UpdateConflict","description":"<sentence>"}` |
| `repeated_key` | 400 | a key sent again with another body | see below |
| `not_json` | 400 | a body that is no JSON | `{"error":{"title":"Invalid JSON","message":"<sentence>"}}` |
| `too_large` | 413 | a body that is too long | `{"error":{"title":"Request too large","message":"<sentence>"}}` |
| `bad_search` | 422 | a search the door cannot serve | `{"error":"invalid","description":"<sentence>"}` |
| `past_the_search` | 422 | a page too far back | `{"error":"Insufficient Resource Error","description":"<sentence>"}` |
| `help_centre` | 400 | a bad value at the help centre | `{"errors":{"<name>":["<sentence>"]}}` |
| `fault` | 500 | a fault of the door | `{"error":{"title":"Internal error","message":"<sentence>"}}` |

`bad_value` in the body of a ticket has the layout and the status of `invalid`. That layout names each field with its
faults:

    {"error": "RecordInvalid", "description": "Record validation errors",
     "details": {"priority": [{"type": "blank", "description": "<sentence>"}]}}

`type` is `blank` for what is needed and missing, and `invalid` for what does not fit. The body of `repeated_key` is

    {"error": "IdempotentRequestError", "description": "Request parameters don't match the given idempotency key"}

`help_centre` is the layout of the help centre routes, with 400, for a value that does not fit, a parameter that is not
served, a field the body does not have, and what is missing. A field stands there under its own name, without `article.`
or `translation.` in front. `check_execution` and `resolve_tool_schema` refuse in the layout of `not_found`, with our
sentence as the description.

## What stands as what

There are 23 types of record: 17 with something to show and 6 that are empty. The counts are those of the starting data.

| Type of the product | What it stands on here | Count |
|---|---|---|
| ticket | the support tickets | 44 |
| comment | the description and the messages of a ticket, and notes in its history | 75 (44 and 31, no note) |
| ticket audit | the history and the messages of a ticket | 81, with 83 events |
| ticket metric | worked out from a ticket | 44 |
| ticket field | three of the product, fifteen of the company | 18 |
| user | contacts of customers, employees of customer service | 50 (31 and 19) |
| organization | the customers | 25 |
| group | the teams of customer service | 5 |
| view | three by the product's titles, one for each team | 8 |
| SLA policy | two service times of the company's rules | 1, with 8 metrics |
| article | the help articles | 40 (39 published, 1 draft: `KB-38`) |
| translation | the same articles, in their one language | 40 |
| section | the help topics, and one section of the door | 21 (20 and 1) |
| category | one, supplied by the door | 1 |
| permission group | one, supplied by the door | 1 |
| chat | the finished chats | 22 |
| voice figures | the calls of the company's date | 5 of 13 calls |
| macro | nothing | 0 |
| queue | nothing | 0 |
| satisfaction rating | nothing | 0 |
| request | nothing | 0 |
| user segment | nothing | 0 |
| incident | nothing | 0 |

Only support tickets are tickets. In this company a mail is sorted before it becomes a ticket, so the 27 emails, the
13 calls, the 22 chats and the 6 service conversations are not tickets here. Both this door and the Intercom door
count 44 at the start.

### Ids

| Record | Id | Example |
|---|---|---|
| ticket | the number of the key | `TKT-4101` is `4101` |
| user, a contact | 1,000,000 and the number | `CNT-2601` is `1002601` |
| user, an employee | 2,000,000 and the number | `EMP-3043` is `2003043` |
| organization | 3,000,000 and the number | `CUS-601` is `3000601` |
| group | 4,000,000 and the number | `TEAM-1` is `4000001` |
| ticket field | 5,000,000 and a number | Category is `5000101` |
| view | 6,000,000 and a number | Unassigned tickets is `6000001` |
| SLA policy | one | `7000001` |
| ticket metric | 8,000,000 and the ticket's number | that of `TKT-4101` is `8004101` |
| section | 9,000,000 and the number | `TP-3` is `9000003`; the door's own is `9900000` |
| category, permission group | one each | `10000001` and `11000001` |
| article | 12,000,000 and the number | `KB-5` is `12000005` |
| translation | 13,000,000 and the number | that of `KB-5` is `13000005` |
| option of a ticket field | 14,000,000, the field and the place | the first category is `14001001` |
| comment | the ticket, 1 and the place | the description of `TKT-4101` is `4101100000` |
| internal note | the ticket, 2 and the place in the history | `4101200002` |
| audit | the ticket, 3 for the history or 4 for the messages, and the place | `4101300001` |
| event of an audit | the audit and the place in it; a comment keeps its own id | `415530000201` |
| chat | the company's key, as text | `CHT-4401` |

The place is the position in the record's own list, which only grows at its end. An id is worked out and never stored,
so it survives a restart and a reset. The first message of a ticket has place 1, and the description place 0.

### The words of a ticket

| In the company | `status` | Tickets at the start |
|---|---|---|
| new | `new` | 6 |
| open | `open` | 27 |
| waiting on us | `open` | 5 |
| pending customer | `pending` | 1 |
| resolved | `solved` | 4 |
| closed | `closed` | 1 |

No state of the company is `hold`. `priority` has the company's own four words, which are the product's. `via.channel`
is `web` for a web form, `mail` for an email, `chat` for a chat and `phone_call_inbound` for a phone call. `type` is
null: the company sorts by category, which is a ticket field.

### The ticket fields

Three fields are the product's own: `5000001` Subject, `5000002` Status and `5000003` Priority. Fifteen carry what the
company holds and the product has no place for. They stand in `custom_fields` of every ticket.

| Id | Title | Type | Who can edit it |
|---|---|---|---|
| `5000101` | Category | `tagger` | an agent |
| `5000102` | Impact | `tagger` | an agent |
| `5000103` | Order | `text` | an agent |
| `5000104` | Invoice | `text` | an agent |
| `5000105` | Site address | `text` | an agent |
| `5000106` | Job number | `text` | an agent |
| `5000107` | Asset tag | `text` | an agent |
| `5000108` | Help topic | `text` | an agent |
| `5000109` | Reported by | `text` | nobody |
| `5000110` | State in the company | `tagger` | nobody |
| `5000111` | First response | `text` | nobody |
| `5000112` | Resolved | `text` | nobody |
| `5000113` | Closed | `text` | nobody |
| `5000114` | Promised updates | `textarea` | nobody |
| `5000115` | Files named | `text` | nobody |

A drop-down shows the company's words in small letters with `_` for every space.

### People, organizations and groups

- **A user** is a contact of a customer (`end-user`) or an employee of customer service (`agent`, `admin`). `details`
  holds the role or the title. `user_fields` holds `phone_ending`, `authorised_contact`, `preferred_contact` and
  `organization_ids` of a contact, and `team_leader` of an employee. One contact, `CNT-2650`, belongs to two
  customers: `organization_id` is the first, and `organization_ids` names both.
- **An organization** is a customer. `organization_fields` holds `tier`, `country`, `terms`, `buys_from`,
  `preferred_contact` and `authorised_contacts`.
- **A group** is a team. Its `description` gives the key, the leader and the mailbox of its own, if it has one.
- The requester of `TKT-4105` is null: a person who is no contact reported it. The field Reported by says who.

### The views

| Id | Title | Tickets at the start | Whose title |
|---|---|---|---|
| `6000001` | Unassigned tickets | 6 | the product's |
| `6000002` | All unsolved tickets | 39 | the product's |
| `6000003` | Pending tickets | 1 | the product's |
| `6000011` | Unsolved: Orders and deliveries | 13 | ours |
| `6000012` | Unsolved: Returns and refunds | 6 | ours |
| `6000013` | Unsolved: Installation and maintenance | 5 | ours |
| `6000014` | Unsolved: Accounts and invoices | 4 | ours |
| `6000015` | Unsolved: Complaints | 5 | ours |

## What is the product's, what is modelled, what is ours

**The product's.** The 34 tool names. The paths, the parameters, the field names, the values and the error layouts of
the API side, as the reference prints them.

**Modelled**, because the vendor prints no answer to it. `not_published` in the spec, and on the page
`GET support/zendesk`, holds every such point.

- What each tool takes and answers. Ten of the names were read on public pages that captured the listing, not on the
  listing itself.
- Which operation a name stands for, for these six: `C_tickets_getTicketById`, `C_users_getUserById`,
  `C_incidents_list_active_incidents`, `C_zendesk-public-api_get_chat`,
  `C_zendesk-public-api_get_talk_account_overview` and `C_zendesk-public-api_get_talk_current_queue_activity`.
- Which path a help centre tool calls. With `locale` it is the path with the language, without it the other.
- The conditions of the three views whose titles are the product's.
- That the company's two service times stand as two of the product's SLA metrics.
- `filter_events` on the audits of a ticket cuts the events: an audit shows only its events of the types asked for,
  and one that holds none of them is not listed. An event keeps the id it has without the filter.
- `start_time` on a list of articles finds those with an `updated_at` at or after it.
- That a wrong path gets the body of a wrong method, and that the help centre, the chats and the voice figures refuse
  as the ticketing API does where nothing is printed for them.
- That durations of chats and calls are in seconds.
- The layout of a refused change at the help centre: that of the sections page.
- That a person without a seat in the group is not kept and nothing is refused. A public record points to it for
  a new ticket.
- That the time of an article moves only when something in it changes.

**Traps of the product that the door keeps.**

- `page[after]` or `page[before]` without `page[size]` is not read. The answer is the numbered page that `page` names,
  and the first when it is left out. The list of calls says that the cursor was not read.
- An address that takes no such method answers 404 and not 405.
- `sort_by=title` and `sort_by=edited_at` on the articles need a language: the path with `en-gb`, or `locale=en-gb`.

**Ours.**

- The five team views. The category, the section for articles without a topic, and the permission group: the product
  wants them on every article, and the company has none. Their names say that they are the door's.
- The fifteen ticket fields with the company's values, and the tag `asked-not-to-keep` on a chat.
- The order of a search without a sort, and the refusal of a term that is not served.
- `per_page` over 100 is cut to 100. `page[size]` over 100 is refused with the product's printed text.
- A value that does not fit is refused before the door looks who may ask. So an agent who sends a bad value to a route
  of the administrator gets 400 and not 403.
- Two styles of paging in one call, or a `sort` with the wrong one, are refused.
- What is stricter than the product when something is changed, and the times that are written: see "Changes".
- The arguments and the answers of the two utilities. `resolve_tool_schema` takes `tool_name` and gives the schema of
  that tool, also of one that changes. `check_execution` takes `execution_id` and always refuses, because every call
  answers at once and nothing is left running.
- The name and the version that the server gives of itself, all descriptions, and every sentence of a refusal that the
  reference does not print.

## What is empty, and where the company's own records are read

An empty list is answered as the product answers one. Its parameters are checked first.

| Type | Route | Why it is empty | Where to look |
|---|---|---|---|
| macro | `ListMacros` | the company holds titles of reply templates, no text | `support/template-sets/{set_id}/audit` |
| queue | `ListQueues` | the company routes by hand | the list of tickets, or a view |
| satisfaction rating | `ListSatisfactionRatings` | the 36 survey scores name no ticket | `support/feedback-themes` |
| request | `ListRequests`, `ShowRequest` | the caller is an employee, who made none | the list of tickets |
| user segment | `ListUserSegments` | every article is for everyone | nothing to look for |
| incident | a tool only | it is about the vendor's service | a ticket, for a matter of a customer |

The list of requests is empty because the door acts as an employee. Use the list of tickets.

Incidents are disturbances of the vendor's service. A safety risk at a customer is a ticket.

The survey scores are numbers from 1 to 5 and not the product's words. The company's daily queue closes are something
else than a queue of the product.

## What the numbers mean

The counts in this section are those of the starting data.

- **The service times.** The one SLA policy holds the company's two targets, read from the company's own code. Both
  run from the opening of the ticket, day and night.

| Priority | `first_reply_time`, minutes | `total_resolution_time`, minutes |
|---|---|---|
| urgent | 120 | 2,880 |
| high | 480 | 7,200 |
| normal | 1,440 | 14,400 |
| low | 4,320 | 28,800 |

- **Where they differ from the product's.** The company counts every ticket for the first reply, also one that an
  employee opened. The product does not measure the first reply on a ticket that an agent makes with a public comment.
  The product does not count the time a ticket spent solved before it was opened again; the company counts it.
- **No `breached` stands anywhere.** By the company's rule SV-3 a time that is due today has not passed, and the
  product would count it by the minute.
- **An answer on the phone counts as the first response**, and it is no comment. So `replies` can be lower than the
  first reply suggests: 37 tickets have a first reply, and 30 of them have no reply in writing. All tickets together
  have 7 replies.
- **The first comment is the submitter's.** On a ticket that an employee opened it may tell what a customer said on
  the phone. On 12 tickets the first message has the minute of the opening and says the same at more length. Both are
  shown.
- **`via.source.rel` is `inbound`** for a ticket that came by phone.
- **The two halves of a time.** `calendar` is measured. `business` is null: the company holds no business hours.
- **`status_updated_at` is null on 31 tickets.** They are open, and nothing says when they stopped being new.
  `assignee_stations`, `group_stations` and the waiting times are null for the same reason: the trail does not hold
  them. Once the state of such a ticket changes, `status_updated_at` is the time of that change.
- **Audits.** An audit is what one person did to one ticket at one minute. There are 81 with 83 events. No first
  values are shown, because the trail does not hold them. For the 5 tickets that are solved or closed without an entry
  in the trail nothing is added.
- **`edited_at` of an article moves with a change of its section too**: the company holds one time of change.
  `updated_at` is the later of that time and the day of the last review.
- **The voice figures cover the company's date**: 5 of the 13 calls, 2,335 seconds in all. All are read as inbound,
  because the company holds no direction of a call. A figure it does not record, such as voicemail, callbacks,
  abandoned calls or waiting, is null. Zero would say that there was none.
- **A chat's `response_time`** runs from the first line of the customer to the adviser's next line, in seconds.

## What the door leaves out

- **Five views of the product's standard set.** "Your unsolved tickets", "Unsolved tickets in your groups" and "New
  tickets in your groups": their tickets depend on who asks. "Recently updated tickets" and "Recently solved tickets":
  no page says how recent.
- **The 27 emails and the 6 service conversations.** They are read through the company's own API or the Intercom door.
- **Calls one by one.** Only the figures of the day are here. The company's own API has each call.
- **Words of the trail that make no event**: `acknowledged`, `unsnoozed`, and `snoozed` unless the entry also moved
  the state.
- **The marks on messages**: that one is the acknowledgement of a complaint, or that its writer asks to become the
  contact. Who recorded a promised update, when, and from which call or line.
- **Files.** Three tickets name files. The names stand in the field Files named, and the files are not held.
- **Of an organization**: `discount_percent`, `discount_days` and `net_days`.
- **Of an article**: every topic after the first, `written_in_full`, `restates` and `figures`, and what only the
  Intercom door writes: `description` and the marks for its assistants.
- **Of a chat**: `wrap_up`, `topic_id`, `events`, `articles_sent` and `customer_id`. A note that the Intercom door
  adds to a chat is not shown.

An agent that reviews the quality of answers can see here who the adviser was, which the company's own review hides.

## The search

`GET search`, and the tool `C_zendesk-public-api_list_search_results`, look through 124 records: 44 tickets, 50 users,
25 organizations and 5 groups at the start. Help centre articles are not among them. A term that is not served is
refused, never skipped: the whole search is refused and the term is named.

**A query** is a row of terms with spaces between them. Capitals and small letters are alike.

| Term | What it finds |
|---|---|
| `valve` | a word, or the beginning of a longer word |
| `"some words"` | these words one after the other, each whole |
| `keyword:value` | see the table below; a value with a space stands in quotes |
| `keyword<value` | also `<=`, `>` and `>=`: only `status`, `priority`, `created`, `updated` and `solved` |
| `-term` | any of these with a minus in front: it must not hold |

**Joining.** Different terms must all hold. The same keyword with `:` more than once is a choice:
`status:new status:open`. With `<` or `>` more than once it is a range. Brackets and the words `AND`, `OR` and `NOT`
in capitals are refused. A query takes at most 64 terms and at most 10,000 characters: both limits are ours. A keyword
narrows the search to the types that have it, so `status:open` alone looks at tickets only.

**Free words** are looked for in the subject and every comment of a ticket, internal notes too; in the name, the email
and the details of a user; in the name and the domain of an organization; in the name of a group. A number alone also
finds the ticket with that id. `fieldvalue:` looks in the ticket fields.

| Keyword | Of | Value |
|---|---|---|
| `type` | all | `ticket`, `user`, `organization`, `group` |
| `status` | tickets | `new`, `open`, `pending`, `hold`, `solved`, `closed`, in this order |
| `priority` | tickets | `low`, `normal`, `high`, `urgent`, in this order |
| `created` | tickets | a date |
| `updated` | tickets | a date |
| `solved` | tickets | a date, on the field Resolved |
| `assignee` | tickets | a person or `none` |
| `requester` | tickets | a person or `none` |
| `submitter` | tickets | a person or `none` |
| `commenter` | tickets | a person who wrote a comment, the submitter too |
| `group` | tickets, users | an id, words of the name, or `none` |
| `organization` | tickets, users | an id, words of the name, or `none` |
| `subject` | tickets | words |
| `description` | tickets | words of the first comment |
| `comment` | tickets | words of any comment |
| `tags` | tickets, users, organizations | a tag or `none` |
| `via` | tickets | `web`, `mail`, `chat`, `phone_call_inbound` |
| `fieldvalue` | tickets | as `custom_field_<id>`, in any of the 15 fields |
| `name` | users, organizations, groups | words |
| `email` | users | the whole address, or `none` |
| `role` | users | `end-user`, `agent`, `admin` |
| `details` | users | words |
| `external_id` | users, organizations | the company's key, whole, or `none` |
| `custom_field_<id>` | tickets | the value of an option, its name in quotes, or words of a text field |
| `order_by`, `sort` | all | `created`, `commented`, `priority` or `status`; `asc` or `desc` |

- `*` stands only at the end of a keyword's value: `subject:deliv*`. In a drop-down field it fits the beginning of an
  option: `custom_field_5000102:a_s*`.
- **A person** is `me`, an id, a whole email address, or words of the name. A company key there is refused, and the
  sentence gives the id.
- **A date** is a day (`2026-11-28`), a time with its zone (`2026-11-28T10:00:00Z`), or a span behind `<` or `>`
  (`created>4hours` is less than 4 hours ago). A span counts back from the minute after the latest moment on any
  ticket. Local forms of a date (`11/28/2026`), which the product takes, are refused: which form applies depends on
  the account.
- **The times in ticket fields** First response, Resolved and Closed are texts. A whole day finds every time of that
  day: `custom_field_5000111:2026-11-25`, and `fieldvalue:2026-11-25` in any of the three. With `*` at the end the
  beginning of a time is enough: `custom_field_5000111:2026-11-2*`. For Resolved there is `solved:` as well, which
  also takes `<` and `>`.
- **The order without a sort**: tickets first, the newest first, then users, organizations and groups by id. The
  product orders by relevance and does not say how. `sort_order=desc` alone changes nothing, because it is the
  default, and `sort_order=asc` alone turns this order round.
- **Side data** names its type: `include=tickets(users,groups),users(organizations)`.
- A search reaches its first 1,000 records. A page behind them is refused with 422.

**Keywords of the product that are refused**, each with its reason: `cc`, `due_date`, `custom_status_id`,
`ticket_type`, `support_type`, `brand`, `form`, `recipient`, `satisfaction`, `has_attachment`, `phone`, `notes`,
`is_verified`, `is_suspended` and `whatsapp`, because the company holds no such thing. The fields of users and
organizations, such as `tier` and `country`: the search does not look at them, and the lists show them. `created` with
users, organizations or groups: no such date is held. `external_id` with tickets: the list of tickets takes it.

## What is not served

No sign-in is played: the key is the company's own. Rate limits are not played. No answer has more than the routes
above give.

Of the plugin and the vendor's other servers:

- The five ticket tools another assistant's listing shows (C_tickets_createTicketStandardFields,
  C_tickets_getTicketByIdStandardFields, C_tickets_getTicketFields, C_tickets_updateCustomTicketField,
  C_tickets_updateTicketStandardFields): another tool set, and a door plays one.
- The vendor's full MCP server: no public page prints the name of a tool.
- Sign-in, tokens and calls without a credential.

Of the API:

- Deleting, merging, marking as spam and redacting.
- Operations on many records and the jobs they answer with.
- Settings, apps, webhooks and every call outward.
- Triggers and automations; writing SLA policies, views, macros, groups, users and organizations.
- Uploads and attachments.
- The incremental exports and the export of a search.
- Side conversations and custom objects.
- Chat and voice beyond the operations the tools stand for.
- Lists that the search answers: the tickets of a user or an organization, the users of a group or an organization,
  the counts.
- Show routes of types this company has none of: a macro, a queue, a satisfaction rating, a user segment.
- Brands, forms, custom statuses: no answer names one.
- The help centre searches, labels, and creating an article without a locale in the address.
- Rate limits.
- Values a ticket has no place for here: type, problem, due date, brand, form, custom status, followers, copies,
  collaborators, macros, metadata of an update.
- Side data of tickets: brands, custom_statuses, last_audits, metric_sets, dates, sharing_agreements, comment_count,
  incident_counts, ticket_forms, metric_events, slas.
- Side data of users: abilities, roles, identities, open_ticket_count.
- Side data of organizations: abilities.
- Side data of ticket fields: users.
- Side data of sections: translations; on the route of one section also categories.
- Side data of categories: translations.
- Side data of views: app_installation, permissions.
- The header Link of the help centre lists; their links stand in the body.
- Columns of a view that sort_by does not take: updated_by_type (the records do not keep it as a value of the ticket);
  subject and submitter (the page says that they cannot be sorted by).

Parameters of a served route that are refused by name, with the one value that passes because it asks for nothing:

- `active_forms_count` (passes with `false`): `ListTicketFields`.
- `async` (passes with `false`): `CreateTicket`.
- `creator` (passes with `false`): `ListTicketFields`, `ShowTicketField`.
- `include`: `ListTicketFields`, `ShowOrganization`, `ListViews`, `ShowView`, `ListMacros`, `ShowSection`,
  `ShowSectionByLocale`, `ListCategories`, `ListCategoriesByLocale`, `ShowCategory`, `ShowCategoryByLocale`,
  `ListTranslations`.
- `include_anonymous_availability` (passes with `false`): `ListTicketFields`.
- `include_boundary_indicators` (passes with `false`): `ListAuditsForTicket`, `ListTicketFields`, `ListUsers`,
  `ListOrganizations`, `ShowOrganization`, `ListGroups`.
- `include_inline_images` (passes with `false`): `ListTicketComments`.
- `include_item_cursors` (passes with `false`): `ListAuditsForTicket`, `ListTicketFields`, `ListUsers`,
  `ListOrganizations`, `ShowOrganization`, `ListGroups`.
- `limit`: `ListArticlesByLocale`.
- `locale` (passes with `en-gb`): `ListTicketFields`.
- `page`: `ShowArticleByLocale`.
- `permission_set`: `ListUsers`.
- `phone_number_ids`: `ShowAccountOverview`, `ShowCurrentQueueActivity`.
- `sort_order`: `ShowArticleByLocale`.

## Changes

Six routes change something, and five tools are these routes. Nothing is deleted or merged, and no job is left running.
At an address that only reads, all six are refused.

| Tool | Route |
|---|---|
| `C_helpcenter_createArticle` | `CreateArticle` |
| `C_helpcenter_updateArticle` | `UpdateArticleByLocale`, `UpdateArticle` |
| `C_helpcenter_updateTranslation` | `UpdateTranslation` |
| `C_tickets_createTicket` | `CreateTicket` |
| `C_tickets_updateTicket` | `UpdateTicket` |

### What holds for every change

- **Who.** Each of the 19 employees may make every change, the administrator and the agents alike. A change carries the
  name of the one the door acts as.
- **Whole or nothing.** The whole body is checked before the first write. A refused call changes no record and uses no
  number. The door's own checks of the fields name every fault in one answer, and of one field the first 100 at most. A
  field that the body does not have, or a value of another kind, is refused before them and alone.
- **Only what differs is written.** An update that holds what the record already has answers 200 and writes nothing. The
  time of the last change stays, and the `audit` of a ticket is null.
- **Times.** A change is written at the minute after the latest moment on its record, or at the start of the company's
  date where that is later. A new ticket takes the minute after the latest moment on any ticket. A new article takes the
  start of the company's date.
- **HTML** is `html_body` of a comment, and `body` of an article and of a translation. The text is kept and the tags are
  not. A text comes back as paragraphs.
- **Plain text** is every other text: `body` of a comment, `description`, the subject, the text fields, a title. It is
  kept as it is sent, also what looks like a tag or an entity, so a text that was read can be sent back. Spaces and
  empty lines are tidied. A subject and a text field become one line. Of a title only the spaces at its ends go.
- **Control signs** are left out of every text and every tag. A tab or a carriage return becomes a space. A line feed
  stays.
- **No rule of the company stops a change**, but for one. A card number in a text is refused, by the rule EM-6. Every
  other change is made, and the company's own reads show what it breaks.
- **Nothing goes out.** No mail is sent, and solving a ticket sends no survey.

### A new ticket

`CreateTicket` takes the fields under `ticket` and answers 201 with `ticket` and `audit`. `include` puts side data
beside them. This is the least it needs:

    {"ticket": {"comment": {"body": "Where is my order?"}, "requester_id": 1002603, "priority": "normal",
     "custom_fields": [{"id": 5000101, "value": "delivery"}, {"id": 5000102, "value": "one_order"}]}}

The first ticket made on the starting data is `TKT-4170`. The number comes from the company's own counter.

- **A retry.** With the header `Idempotency-Key` the same call again gives the first answer and writes nothing. The
  answer header `x-idempotency-lookup` says `miss` or `hit`. The same key with another body is refused, and another
  `include` counts as another body. A key belongs to the user who sends it, so the same key from another user makes a
  second ticket. A refused call keeps no key. The product keeps a key for two hours. Here it lasts until a reset or a
  restart, and the last 1,000 are held.

### An update of a ticket

`UpdateTicket` takes the fields under `ticket` and answers 200 with `ticket` and `audit`, the one audit of this call.

- **`Idempotency-Key` is not read here**, as in the product, which has it for a new ticket only. The same update sent
  twice writes twice: its comment then stands there two times. A value that the ticket has already is not written again.
- **The safe update** guards against that, and against a change by somebody else. Send `safe_update` with
  `updated_stamp`, the `updated_at` you last read. When the ticket has changed since, the call is refused with 409.
  `safe_update` as `false` does the same as `true`. `updated_stamp` alone is not looked at.
- **A closed ticket** refuses every update, also an empty one. The Intercom door can open it again as resolved.
- **A whole ticket cannot be sent back as it was read.** What only the product writes, such as `url` and `created_at`,
  is no field of the body.

### The fields of a ticket

| Field | A new ticket | An update |
|---|---|---|
| `comment` | needed; public and the submitter's | a public reply, or an internal note with `public` false |
| `description` | stands for `comment` where that is left out | refused: the first comment stays |
| `subject`, `raw_subject` | one line, which may be empty; `raw_subject` wins | the same |
| `requester_id`, `requester` | needed: a contact, by id or by address | another contact; the past stays |
| `organization_id` | needed only for a contact of two customers | a customer of the requester |
| `priority` | needed | one of the four words |
| `custom_fields` | Category and Impact are needed | the named fields change; null clears a text field |
| `status` | `new`, or `open` with an assignee | see "The status" |
| `assignee_id`, `group_id` | see "The person and the group" | the same |
| `tags` | the list | the list replaces the old one; null changes nothing |
| `submitter_id` | an employee, or the requester on a web form | only the present one |
| `via_id` | 0 web form, 4 email, 29 chat, 34 phone; 0 when left out | only the present one |
| `external_id` | refused: the company gives the key | only the present one |
| `support_type` | only `agent` | only `agent` |
| `safe_update`, `updated_stamp` | no field | the safe update |
| `assignee_email` | only null | only null |

These fields have no place in the company's records. They pass with null, `[]` or `{}`, and a value is refused: `type`,
`problem_id`, `due_at`, `brand_id`, `ticket_form_id`, `custom_status_id`, `forum_topic_id`, `recipient`, `followers`,
`email_ccs`, `collaborators`, `collaborator_ids`, `additional_collaborators`, `sharing_agreement_ids`, `macro_ids`,
`attribute_value_ids`, `via_followup_source_id`, `voice_comment`, `metadata` and `system_metadata`.

- **A comment** takes `body` or `html_body`, not both, and at most 65,536 bytes. It is public when `public` is left out.
  `author_id` on an update names another employee, or a contact of the ticket's customer for a public comment. `uploads`
  passes when it is empty. A ticket takes 5,000 comments.
- **Another requester** changes nothing of the past. The submitter stays, and so does the author of every earlier
  comment and audit.
- **A drop-down** takes the value of an option, such as `returns_and_refunds`. The refusal lists the values. An order,
  an invoice, a site address, a job number and an asset tag are kept unchecked. Help topic takes a key such as `TP-3`.
- **A tag** holds letters and digits of any script, and `-`, `_`, `:` and `/`. Capitals are kept. The same tag twice is
  kept once.

### The status

What each status does to the state in the company:

| State in the company | `open` | `pending` | `solved` | `closed` |
|---|---|---|---|---|
| new | open | pending customer | resolved | closed |
| open | no change | pending customer | resolved | closed |
| waiting on us | no change | pending customer | resolved | closed |
| pending customer | open | no change | resolved | closed |
| resolved | open | pending customer | no change | closed |
| closed | refused | refused | refused | refused |

`hold` is refused, and so is `new` on a ticket that is no longer new. Two steps the product takes by itself, and so does
the door, unless `status` is sent in the same call:

- An assignee who is set on a new ticket makes it `open`.
- A public comment of the requester makes a pending or solved ticket `open`.

A public comment of another contact and a reply of an employee change no status: no page of the product says what they
do.

### The person and the group

A ticket goes to one of the 12 employees who have a seat in a group. Another employee is refused.

- `assignee_id` alone leaves the group as it is. Null takes the person away.
- `group_id` keeps the person only when that person has a seat in the group. This holds for the one who has the ticket
  and for one who is sent in the same call. Nothing is refused: the ticket goes to the group and to nobody in it.
- **A group the ticket already has changes nothing.** So `assignee_id` and `group_id` can be sent back as they were
  read, also on the 6 tickets that somebody from outside the group holds.
- `group_id` as null takes both away, unless the ticket has no group already. With an `assignee_id` that names a person
  beside it, that person has the ticket without a group.

### Articles and translations

| Field | `CreateArticle` | `UpdateArticle` | `UpdateTranslation` |
|---|---|---|---|
| `title` | needed | not here | the new title, not empty |
| `body` | the text; empty when left out | not here | the new text; it may be empty |
| `draft` | published unless `true` | not here | `false` publishes, `true` takes back |
| `locale` | needed, only `en-gb` | not here | only `en-gb` |
| `section_id` | only that of the address | the section to move to | no field |
| `author_id` | an employee; the caller when left out | only the present one | no field |
| `permission_group_id` | only `11000001` | only `11000001` | no field |
| `user_segment_id` | only null | only null | no field |
| `position` | only 0 | only 0 | no field |
| `promoted` | only `false` | only `false` | no field |
| `comments_disabled` | only `true` | only `true` | no field |
| `label_names`, `content_tag_ids`, `user_segment_ids` | only `[]` | only `[]` | no field |
| `translations` | only `[]` | no field | no field |
| `outdated` | no field | no field | only `false` |

- `CreateArticle` makes an article in the section of the address and answers 201 with `article`. The first one is
  `KB-9001`. `notify_subscribers`, beside `article`, passes as `false`. In the door's own section the article has no
  topic.
- `UpdateArticle`, and `UpdateArticleByLocale` with the language in the address, move an article to another section and
  do nothing else. `title`, `body`, `draft` and `locale` are refused there, and the refusal names `UpdateTranslation`.
  The article then stands under the topic of the new section alone.
- `UpdateTranslation` changes the title, the text and the draft mark, and answers 200 with `translation`. It drops the
  rules and the figures that the company has noted for the article and that the new text no longer says.
- **An edit is no review.** The day of the last review stays, so the company still lists an old article as due.
- **No guard.** The product has no safe update and no `Idempotency-Key` for an article. The same new article sent twice
  is two articles. The same update sent twice writes once.

### What a change is refused for

The table under "Refusals" gives the layouts. On a ticket each fault stands under its field in `details`, and a fault of
a ticket field of the company under `base`, with the id of the field. In the help centre each fault stands under its
field in `errors`, by its own name: `title`, and not `article.title`.

A call is refused at the first of these steps: the key and the user, the address, the form of the body, a record that is
not there, a closed ticket, the safe update, the fields.

**Stricter than the product:**

- A new ticket needs a requester who is a contact of a customer, a priority, a category and an impact. No contact is
  made. A contact of two customers needs `organization_id`.
- There is no `hold`, and no way back to `new`.
- A field without a place in the records is refused by name, and so are attachments.
- `description` on an update is refused. The product passes over it without a word.
- A comment over 64 kB is refused. The product cuts it.
- A tag with another character, a space included, is refused by name. The product drops it.
- The first comment is public and the submitter's.
- The channel `web_service` (5), which the product gives a ticket made by a program, is refused. Left out, it is a web
  form.
- `raw_subject` with a placeholder is refused, because none is filled.
- Title, text and draft mark of an article are changed through the translation only.

**What the product may do by itself and the door does not:** set a group together with an assignee, send mail and
surveys, run triggers and automations, add the value of a field to the tags.

### Where a change shows

- **At this door** at once, in every answer: the record, the lists, the views, the search, the audits, the metrics and
  the side data. One call that writes on a ticket makes one audit. Its author is the one the door acted as.
- **At the Intercom door**, because both write through the same code. A reply, a note, an assignment, a state and an
  article look there as its own do. Another change of a ticket is an update entry there. The other way round it is the
  same. The records are equal whichever door made the change, but for the steps each product takes by itself, and an
  article made without a word on its state: published here, a draft there.
- **In the company's own reads**: the timeline of a ticket, its triage, the service times and the escalations, and the
  help centre, which shows what is published.
- **In the lists of the service.** `GET /admin/changes` names the records, and `GET /admin/calls` every call. An update
  that wrote nothing is listed as `applied` too. `POST /admin/reset/support` puts everything back, the counters and the
  keys of repeated calls too.

### Keys and words of the door in the company's records

Two keys are the door's own, beside the keys the other doors keep:

- `zendesk_tags` on a ticket holds its tags. No ticket of the starting data has it, so `tags` is an empty list on all.
- `entered_by` on an entry of the history or on a message says who entered it for another. Where it stands, that
  person is the author of the audit.

The history of a ticket gets these words:

| Word | Keys beside the time and the person |
|---|---|
| `opened` | none: the first word of a new ticket |
| `assigned` | `owner_from`, `owner_to`, `team_from`, `team_to` |
| `state changed` | `from`, `to` |
| `resolved` | `from`, `to` |
| `reopened` | `from`, `to`, `was_resolved_at` |
| `priority changed` | `from`, `to` |
| `subject changed` | `was`, `now` |
| `requester changed` | `contact_was`, `contact_now`, `customer_was`, `customer_now` |
| `field changed` | `field`, `was`, `now` |
| `tags changed` | `was`, `now` |
| `note` | `text` |

`snoozed_until` is a value of the Intercom door. A change of the state here leaves it, and `closed` clears it. So a
snoozed ticket that is solved here is still snoozed there.
