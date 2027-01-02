# The Intercom door of the support system

This door gives the company's support records the tool list of Intercom's own hosted MCP server. An agent built
for that product can be pointed at it and tested on the simulated company.

It plays the product for a simulated company. It is not the product, and it is not affiliated with or endorsed by
its vendor. It calls nothing outside this service. The "workspace" is the company's own support records, shown in
the product's shape: the same tickets, emails, calls, chats, contacts, customers and help articles that the plain
door of the support system reads (`support/mcp`).

The nine rules every named door keeps to are in `../README.md`. The recorded tool list is `../specs/intercom.json`,
read from the vendor's public pages on 28 December 2026.

## Addresses

| Server | The vendor's address | Address here | Tools |
|---|---|---|---|
| Intercom MCP Server | `https://mcp.intercom.com/mcp` | `support/intercom/mcp` | all 26 |

The address takes streamable HTTP; add `/sse` for SSE. `?effects=read` lists and runs only the 18 tools that read.
`GET support/intercom` says what the door is. The key is the company's own key. The product signs people in with
OAuth; the door does not play that part.

## Before the first call

- **Who the door acts as.** The product acts as the signed-in teammate. Here the address names the teammate:
  `?user=EMP-3386`. Without it the door acts as `EMP-3384`, Bryony Lisle, an adviser for orders and deliveries.
  The teammates of the workspace are the 19 employees of the company's customer service. Anyone else is refused
  on every tool with `unauthorized`.
- **A conversation is one of five kinds of record.** The company keeps tickets, emails, calls, chats and service
  conversations apart. The door shows all 112 of them as conversations, and a ticket also has its `ticket` part.
- **Ids are the product's, not the company's keys.** The table below gives them. The company's key (`TKT-4101`)
  is not an id; a call that gives one is refused, and the refusal gives the right id. Every record carries its
  key in `custom_attributes.company_key`, and the query text of `search` can look for it.
- **Times are Unix seconds**, the company's times read as UTC. Today is the company's date, not the clock of the
  machine: the company has a date and no clock.
- **What the company does not hold is null or empty**, not made up: the email of a teammate, the phone number of a
  contact (the company holds its last four digits only), tags, segments, audiences. The company holds survey
  scores, but not which conversation each is about, so `conversation_rating` is null.
- **An argument a tool does not have is refused**, never ignored.

| Record | The company's key | The id here | How it is made |
|---|---|---|---|
| a ticket | `TKT-4101` | `1004101` | 1 and the number in six digits |
| an email | `EML-4201` | `2004201` | 2 and the number |
| a call | `CALL-4301` | `3004301` | 3 and the number |
| a chat | `CHT-4401` | `4004401` | 4 and the number |
| a service conversation | `CNV-4901` | `5004901` | 5 and the number |
| a part of a conversation | none | `1004101002` | the conversation's id and the part's place, from 001 |
| a contact | `CNT-2601` | `636f6e740000000000002601` | 24 characters, ending in the number |
| a company | `CUS-601` | `636f6d700000000000000601` | 24 characters, ending in the number |
| an article | `KB-12` | `12` | the number |
| a collection | `TP-3` | `800003` | 800000 and the number of the help topic |
| a teammate | `EMP-3384` | `3384` | the number |
| a team | `TEAM-1` | `5000001` | 5000000 and the number |

An argument for a conversation takes the number, `conversation_<number>`, or a web address that ends in the
number. A contact and a company are taken with or without the prefix `contact_` or `company_`. `fetch` takes all
of these.

## The records

Every record is given with every field of the vendor's layout (its public REST API, version 2.19), in the vendor's
order. A field that is not in a table below is null, or an empty list in the vendor's list layout: the company
holds nothing for it. `workspace_id`, and `app_id` of a company, are `tarnwell-simulated`. Reading changes nothing.

### Conversations: 44 tickets, 27 emails, 13 calls, 22 chats, 6 service conversations

A list is in the order of `updated_at`, newest first, then the id, highest first. A conversation in a list is whole
but for its parts.

| Field | Ticket | Email | Call, chat | Service conversation |
|---|---|---|---|---|
| `title`, `source.subject` | the subject | the subject, card numbers masked | null | null |
| `source.type` | phone: `phone_call`; email: `email`; chat, web form: `conversation` | `email` | `phone_call`; `conversation` | by its channel |
| `source.body` | the description | the body, card numbers masked | the first line the customer speaks | the same |
| `source.author` | the contact, else the reporter's words as the name | the contact with that address, else the address alone | the contact | the one contact of that customer with that name, else the name alone |
| `source.recipients` | null | one `to`: the mailbox | null | null |
| `source.attachments` | file names, type from the ending | the same | none | none |
| `created_at` | when it was opened | when it was received | when it started | when it started |
| `updated_at` | the latest thing that happened, never a time still to come | when it was received | when it ended | start plus length |
| `state` | `closed` when closed; `snoozed` while a snooze time has not passed; else `open` | `open` | `closed` | `closed` |
| `priority` | low, medium (the company's normal), high, urgent | none | none | none |
| `admin_assignee_id` | the owner, else 0 | 0 | the adviser | 0 |
| `team_assignee_id` | the team, else 0 | the team that has the mailbox | the first team that lists the adviser | 0 |
| `waiting_since` | when the customer last spoke, the opening counted, if no reply of a teammate is as late; the company's first response counts as a reply | null | null | null |
| `sla_applied` | first response, see below | null | null | null |
| `ticket` | the ticket details, see below | null | null | null |
| `custom_attributes` (after `company_key`) | `company_state`, `category`, `impact`, `opened_by`; where held `order_id`, `invoice_number`, `site_address`, `job_number`, `asset_tag`, `resolved_at` (a time), `promised_updates` | `mailbox` | `wrap_up`, `asked_not_to_keep`, `articles_sent`, `events`; where held `promised_callback_on` | `recording_gap` |

On every kind: `company` is the short form (type, id, name, company_id). `contacts` are the people on the record
that the company holds as contacts. `teammates` are the employees who wrote, handled or hold it. `topics` is the
help topic of the record. `linked_objects` ties a call or a chat to its ticket, an email to the ticket named in
square brackets in its subject, and the ticket back to them. `channel` is the company's own word. Once a tool of
this door has written `state`, `snoozed_until`, the owner or the team on a record, what it wrote is read in place
of the defaults above.

**Service level.** `sla_applied` is the first response by the company's rules SV-1 to SV-3, measured by the
company's own function at the priority the ticket holds. `hit`: answered in time. `missed`: answered late, or not
answered and the time has passed. `active`: not answered and the time has not passed.

**Ticket details.** `id` is the conversation's id. `state`: the company's new is `submitted`; open and waiting on
us are `in_progress`; pending customer is `waiting_on_customer`; resolved and closed are `resolved`. The two state
labels are the company's own word. `ticket_type` is the company's category. The attributes are `order_id`,
`invoice_number`, `site_address`, `job_number`, `asset_tag` and `impact`. In the query text of `search` the two
are the fields `ticket_state` and `ticket_type`.

**Statistics.** Only what the record holds. The company records no assignment times, so every field on
assignments is null; an assignment made through this door shows as a part and is not counted here. On a ticket the customer's first word is the opening and a teammate's first reply is the
company's first response. The last ones are the latest message of each side, and never earlier than the first
ones: a ticket with a first response and no message of a teammate has that response as its last reply too. So
`waiting_since` and the replies in the same answer agree. A close comes from the closing time; the time a ticket
was marked resolved, which the product has no field for, is `custom_attributes.resolved_at`. On a call or a chat
they come from the lines and the end. When a
closed ticket is opened again through this door, the time it was closed stays known: `first_close_at` and
`last_close_at` keep it, and `count_reopens` counts the opening.

### Parts

Parts come in the order of time; at one time, what was said comes before the history. A part never changes its
place: a new entry comes last. On a call, a chat and a service conversation the first line the customer speaks is
the `source` and is not repeated as a part. On a ticket the `source` is the description and every message is a
part, also a first message that repeats the description (`TKT-4152`).

| On the record | `part_type` | What it carries |
|---|---|---|
| a message of a ticket; a line of a call, chat or service conversation | `comment` | the text |
| reopened; unsnoozed; state changed from closed | `open` | |
| state changed to closed | `close` | |
| snoozed | `snoozed` | |
| a note; a note that ended a snooze | `note`; `note_and_unsnooze` | the text |
| assigned; assigned while closed | `assignment`; `assign_and_reopen` | `assigned_to`: the teammate, else the team |
| priority set, priority changed | `conversation_attribute_updated_by_admin` | the priority, in the product's word |
| state changed, neither side closed | the same | the company's state word |
| resolved, acknowledged, any other word of the company | the same | the word |

The author is the contact (`user`), the employee (`admin`, with a null email), or for a word such as web form a
bot with that name. Two authors have a null id, because the company does not name them: a third party who speaks
on a call or in a service conversation is `user` with the name `third party`, and the adviser of a service
conversation is `admin` with the name `adviser`. So `user` is not always the customer. A promised update is a fact
on the ticket and stands in `custom_attributes`, not in the parts.

**What of a ticket is not shown.** When and by whom a promised update was recorded, and the call or chat it came
from. The company's marks on a message: that it is the acknowledgement of a complaint, or that the writer asks to
become the contact. The value a priority or a state had before a change (the part gives the new one). The plain
API of the support system has them: `GET /support/tickets/{key}`, with the company's key.

### Contacts (31)

| Field | From |
|---|---|
| `id`, `external_id` | the company's key |
| `name`, `email`, `email_domain` | the record; the part after the @ |
| `role` | `user`, always |
| `phone` | null: the company holds four digits only, in `custom_attributes.phone_ending` |
| `companies` | the customers the contact belongs to |
| `last_replied_at` | the last message, line or email from the contact |
| `last_contacted_at` | the last message, line or first response from a teammate |
| `custom_attributes` | `company_key`, `role_at_customer`, `phone_ending`, `authorised_contact`, `preferred_contact` |

### Companies (25)

| Field | From |
|---|---|
| `id`, `company_id` | the product's id; the customer's key (`CUS-601`) |
| `name` | the customer record |
| `user_count` | the contacts tied to it, counted |
| `custom_attributes` | `tier`, `email_domain`, `country`, `terms`, `buys_from`, `preferred_contact`, `authorised_contacts` (contact ids joined with commas) |

### Articles (40, of which 39 published)

| Field | From |
|---|---|
| `id`, `content_id` | the number of the key |
| `title`, `body`, `body_markdown` | the title; the text as HTML, one paragraph per paragraph; the text as held |
| `author_id` | who last wrote it through a door, else its owner |
| `state` | `published` or `draft` |
| `updated_at` | the later of the last change through a door and the day it was last confirmed as current |
| `created_at`, `created_by_id`, `updated_by_id`, `description` | only what a door wrote, else null |
| `parent_id`, `parent_ids`, `parent_type`, `parent_collection` | the help topic of the article, as a collection |
| the three availability flags | true, unless a door wrote another choice |
| `help_center_audience`, `default_locale`, `available_locales` | everyone; `en`; `en` only |

The company also keeps, for each article, whether it is written in full, which of its rules the text restates and
which figures it holds. The product has no field for these. They are on the plain door of the support system.

### Teammates and teams

The 19 employees of customer service, by id: `id`, `name`, `job_title`, `team_ids`. `email` is null (not held),
`away_mode_enabled` is false, `has_inbox_seat` is true for an adviser or the leader of a team (12 of them). The 5
teams: `id`, `name`, `admin_ids`, the leader first, each person once.

## The tools that read

| Tool | What it answers | Order and pages |
|---|---|---|
| `search` | `total_in_page`, `results` (short forms), `pages`, `_note` | conversations: latest change first, then highest id; contacts: by id. 5 to a page, 150 at most, by cursor |
| `fetch` | the whole record of a conversation, contact or company, and `url` null | one record |
| `search_conversations` | `total_in_page`, `conversations` (whole, without parts), `pages`, `_note` | as `search` |
| `get_conversation` | the conversation with every part | one record |
| `search_contacts` | `total_in_page`, `data` (whole contacts), `pages`, `_note` | by id, by cursor |
| `get_contact`, `get_company` | the whole record | one record |
| `list_companies` | `type`, `data`, `pages`, `total_count` | by id, 15 to a page, 60 at most, by page number |
| `list_articles` | `type`, `data`, `pages`, `total_count` | by id, 25 to a page, 150 at most, by page number |
| `search_articles` | `type`, `total_count`, `data` with `articles` and `highlights`, `pages` | most hits first, then id; all on one page |
| `get_article` | the article, its `available_locales` and its parent collection | one record |
| `list_audiences` | an empty list, `total_count` 0 | nothing to list |
| `list_admins` | `type`, `admins`, `total_count` | by id, no pages |
| `list_teams` | `type`, `teams`, `total_count` | by id, no pages |

A short conversation in `search` has its id with the prefix, `type`, `title`, `state`, `priority`, `created_at`,
`updated_at`, the two assignee ids, `source` (type, subject, the author's name and email) and `ticket` (state and
type, or null when it is no ticket). A short contact has its id with the prefix, `type`, `name`, `email`, `role`
and the names of its companies.

**Filters.**

- `search_conversations`: all filters must fit. A name fits on a part of it, an address only whole, both without
  regard to case. `source_type` takes the product's ten words (`conversation`, `email`, `facebook`, `instagram`,
  `phone_call`, `phone_switch`, `push`, `sms`, `twitter`, `whatsapp`), and `chat` is read as `conversation`. The
  records hold `conversation`, `email` and `phone_call`: the other words find nothing, and a word that is none of
  the ten is refused. 0 as team or teammate means nobody. The company
  records no assignment times, so `statistics_time_to_assignment` finds nothing.
- The three timing filters take a number of seconds (equal to), a text such as `"<=3600"`, or
  `{"operator": "<=", "value": 3600}`. The operators are `<`, `>`, `=`, `!=`, `<=`, `>=`. A conversation that
  holds no such timing fits none of them, `!=` included.
- `search_contacts`: `name` and `email` fit on a part, `email_domain` only whole. `phone` fits when the four digits
  the company holds end the number given, or the digits given end those four. `custom_attributes` takes
  `company_key`, `role_at_customer`, `phone_ending` (texts), `authorised_contact` and `preferred_contact` (true or
  false).
- `search_articles`: every word of the phrase must be in the title or the text. Without `state`, only published
  articles are looked at; `state` `draft` finds the drafts. `highlight` true gives, per article, the title and each
  sentence of the text that holds a word, cut into pieces marked `highlight` or `plain`.
- `list_companies`: a name that fits no company gives an empty list; a `company_id` that no company has is refused.
- An empty filter (an empty text, an empty list) is refused: it would find everything or nothing without saying why.

## The query text of `search`

The vendor prints the form of a query and a few examples, not the full list of fields and operators. The form is
the vendor's. The lists are ours, built from the search of its public API.

A query is a row of terms with spaces between them. A term is `name:value` or `name:operator:value`. A value with
a space, a colon or a dot is in double quotes, and `\"` inside quotes is a quote. An empty value is written `""`.
Nothing is skipped: what cannot be read is refused, and the message names the term.

| Term | What it does |
|---|---|
| `object_type:conversations` or `object_type:contacts` | Must be there, once |
| `q:"words"` | Every word must be found, as a word or a part of one. Conversations: the title, the subject, the first message and every part. Contacts: the name and the email. Markup is not text |
| `limit:20` | The page size, 1 to 150, 5 when left out |
| `starting_after:<cursor>` | The next page |

These four take no operator. All other terms name a field. All terms must fit, and a field given twice must fit
twice.

| Kind of field | Operators | A value |
|---|---|---|
| text | `eq`, `neq`, `contains`, `starts_with`, `ends_with` | Compared without regard to case. The body of a message is compared without its markup |
| number | `eq`, `neq`, `gt`, `lt`, `gte`, `lte` | `42` |
| time | as a number | Unix seconds. A date is refused, and the message gives the number for the start of that day (UTC) |
| true or false | `eq`, `neq` | `true` or `false`, in small letters |
| list of ids | `eq`, `neq` | `eq`: the value is one of the ids. `neq`: it is none of them |
| phone | `eq`, `neq` | A number or its last digits |

`eq` is meant when no operator is given. A field that holds nothing fits `neq` and no other operator. A word that
is also the name of an operator must be in quotes: `source_subject:"contains"` looks for the word, while
`source_subject:contains` is refused, because the value seems to be missing. Every field can be written with `_`
or with the dots of the public API: `source_type` or `source.type`.

Fields of a conversation:

| Fields | Kind |
|---|---|
| `id` (also as `conversation_<number>`), `source_id`, `admin_assignee_id`, `team_assignee_id` | number (0 is nobody) |
| `type`, `state`, `priority`, `channel_initiated`, `ticket_state`, `ticket_type` | text |
| `source_type` (`chat` is read as `conversation`), `source_delivered_as`, `source_subject`, `source_body`, `source_url`, `source_author_id`, `source_author_type`, `source_author_name`, `source_author_email` | text |
| `custom_attributes_company_key` | text: `custom_attributes_company_key:TKT-4101` finds one ticket |
| `created_at`, `updated_at`, `waiting_since`, `snoozed_until` | time |
| `open`, `read`, `ai_agent_participated` | true or false |
| `contact_ids`, `teammate_ids`, `tag_ids` | list of ids |
| `statistics_` and `first_contact_reply_at`, `first_assignment_at`, `first_admin_reply_at`, `first_close_at`, `last_assignment_at`, `last_assignment_admin_reply_at`, `last_contact_reply_at`, `last_admin_reply_at`, `last_close_at` | time |
| `statistics_` and `time_to_assignment`, `time_to_admin_reply`, `time_to_first_close`, `time_to_last_close`, `median_time_to_reply`, `last_closed_by_id`, `count_reopens`, `count_assignments`, `count_conversation_parts`, `handling_time`, `adjusted_handling_time`, `assigned_team_first_response_time`, `assigned_team_first_response_time_in_office_hours` | number |
| the fields of `conversation_rating_` and of `ai_agent_` | known, always empty here |

Fields of a contact:

| Fields | Kind |
|---|---|
| `id` (with or without `contact_`), `external_id`, `role`, `name`, `email`, `email_domain` | text |
| `phone` | phone |
| `company_id` | the company's key of one of its companies (`CUS-601`), or the product's id of it |
| `last_contacted_at`, `last_replied_at` | time |
| `custom_attributes_company_key`, `custom_attributes_role_at_customer`, `custom_attributes_phone_ending` | text |
| `custom_attributes_authorised_contact`, `custom_attributes_preferred_contact` | true or false |
| `unsubscribed_from_emails`, `marked_email_as_spam`, `has_hard_bounced` | true or false |
| the other fields of the public API's contact search (owner, avatar, browser, location, device, tag and segment fields) | known, always empty here |

A field that is always empty is not an error. It finds nothing, except with `neq`, which finds every record. A
value that no record can have (`state:pending`) is not refused either: it finds nothing. The title of a
conversation is not a field: `q` finds it.

## Pages

**By cursor**: `search`, `search_conversations`, `search_contacts`. When everything fits on one page there is no
`pages`. Otherwise `pages` has `type`, `page`, `per_page`, `total_pages`, and `next` with `page` and
`starting_after`, except on the last page. The `_note` says what to send next. A cursor belongs to one tool and
one set of filters; the order of the terms does not matter, and the page size may change on the way. The same
search always gives the same cursor. The door keeps no copy of a list: when records change between two pages, a
record can be missed or come twice.

**By number**: `list_articles`, `list_companies`, `list_audiences`. In the first two, `pages` has `type`, `page`,
`per_page` and `total_pages`. `list_audiences` has no `pages`: it gives `page`, `per_page` and `total_pages` beside
`total_count`, as the vendor's guide names them. There is no `next`, because in the product it is a web address. A
page after the last one is empty.

`search_articles` has no argument for a page, so every hit comes on one page. Its `per_page` is 10, as in the
vendor's public API, or the number of hits when there are more.

## The four tools that change records

A change is a real change of the company's support records. `GET /admin/changes` shows it and
`POST /admin/reset/support` puts it back, the number of the next new article included. The teammate the address
names is the author of every change. Everything is checked first and written last: a refusal changes nothing and
uses no number.

**The time of a change.** The company keeps no clock. One call writes one time on everything it writes: the minute
after the last thing that happened on the record, or the start of the company's date when that is later. So a
change always comes last on its record, and two calls on one record are at least a minute apart.

### `add_internal_note`

- The note is written into the record's history, with its author and its time. It is never put among a ticket's
  messages: the company's complaint timeline would take it for a message to the customer.
- The text is kept as plain text: markup is taken off, paragraphs and line breaks stay. It is given back as HTML.
  A `<` that no tag follows is text and stays.
- On a conversation that is not a ticket, is snoozed and is with a teammate other than the one acting, the note
  ends the snooze. In every other case the state stays. A note never changes who holds the conversation.
- Answer: `conversation_id`, and `conversation_part` with `id`, `part_type` (`note` or `note_and_unsnooze`),
  `created_at` and `author`.

### `update_conversation`

| Action | The conversation now | What happens |
|---|---|---|
| `close` | a ticket that is not resolved | refused |
| `close` | closed | nothing is written; the answer gives the state as it is |
| `close` | a resolved ticket | it is closed, with its closing time |
| `close` | another kind, open or snoozed | it is closed |
| `open` | open | nothing is written; the answer gives the state as it is |
| `open` | snoozed | the snooze ends |
| `open` | a closed ticket | the ticket is resolved again, and the conversation is open |
| `open` | another kind, closed | it is open |
| `snooze` | open or snoozed | snoozed until the time given |
| `snooze` | closed | opened as above, then snoozed |
| `assign` | any | the owner and the team are written, and who held it before |

- `snooze` needs `snoozed_until`, in Unix seconds, later than the time of the call. A number after the year 9999 is
  refused: it is most likely milliseconds.
- `assign` needs `assignee_id`. A teammate's id keeps the team; a team's id clears the teammate; 0 clears both.
  A closed conversation is opened by it. A snoozed one stays snoozed. A teammate without an inbox seat cannot be
  assigned (`list_admins` shows who has one).
- Closing ends a snooze.
- Answer: `conversation_id`, `action`, `state`, `snoozed_until`, `admin_assignee_id`, `team_assignee_id`.
- On a ticket the tool touches the state (between resolved and closed only), the closing time, the snooze, the
  owner, the team and the history. No tool here resolves a ticket, sets its priority or answers the customer.

### `create_article` and `update_article`

| Argument | What is written |
|---|---|
| `title` | the title, without the spaces at its ends |
| `body` | the text, as plain text: it is read as HTML, and markup is taken off |
| `description` | the description, as it was sent: what looks like markup stays, spaces and empty lines are tidied |
| `state` | published or draft. Left out: a new article is a draft, a held one keeps its state |
| `parent_id` | the one help topic of that collection |
| `parent_type` | nothing: `parent_id` alone places the article |
| the three availability arguments | the choice |
| `audience_ids` | nothing. An empty list is taken, any id is refused: the workspace has no audiences |
| `locale` (update only) | nothing. `en` is taken, any other is refused: the help centre is in English only |

- New articles are numbered `KB-9001`, `KB-9002` and on, away from the starting data. The acting teammate is the
  owner and the author, and the company's date is the day the article was last confirmed as current.
- An update writes who changed the article and when. It never moves the day the article was confirmed as current,
  because a new text is not a review, and never its owner.
- When the text changes, the company's two lists for the article keep only what the new text still says: a rule
  whose words are still there, exactly, and a figure that still stands in the text as words of its own. Nothing is
  added to either list. A text sent back unchanged leaves both lists, and whether the article is written in full,
  as they are.
- An article keeps plain text: markup is not kept, so a body with a table or a picture loses them.
- Control signs are left out of a title, a body, a description and a note. A tab or a carriage return becomes a space.
  A line feed stays.
- Answer: the article in the layout of `get_article`.

### The company's rules

The door enforces one rule of the company by refusing: **EM-6, no card number is kept.** A note, a title, a body or
a description that holds a run of 13 to 19 digits is refused with `parameter_invalid`, and the message gives the
ending.

The company's other service rules are not enforced here: which team a category goes to, who decides a change of
owner, when an article is due for review, and so on. The product gives a workspace no means to hold a teammate to
such rules, so the door does not invent one. The change is written with its author and its time, and the company's
own checks show what was done.

### Where a change shows in the company's own system

A change of a ticket shows in the company's own read of the ticket, and in the timeline of its complaint when it
has one. Its new state also shows where the company reads the ticket for another record: in the review of a call
or a chat tied to it, and in the triage of an email that names it. Opening a closed ticket can turn the proposal of
that triage round, because the days then count from the time the ticket was resolved (the company's rule EM-2). A
snoozed ticket stays in the company's open lists and its targets keep running: the company's own state
word is not changed. A closed ticket opened again here is resolved, and the company's count of reopenings (rule
ES-7) does not move.

On an email, a call, a chat and a service conversation the door writes keys the company's record did not have: the
state, the snooze, the owner, the team and the history. Three reads of the company print the record whole and so
show them: the email triage, the call summary and the flag review. The company's quality review of a call or a
chat is read without the adviser's name; it leaves out the owner, the team and the history, so a change through
this door does not give the adviser away. It does show the state and the snooze. These are the answers a review
found to change; `GET /admin/changes` is the full account of what a change wrote.

## Tools that are listed and do not play

- **The five Fin Operator tools** (`send_operator_message`, `get_operator_response`, `get_proposal_details`,
  `apply_proposals`, `reject_proposals`): this workspace does not have the add-on. `send_operator_message` says
  what Operator is and how a workspace gets it. The other four say in one sentence that it is not available yet.
  These are plain sentences, not JSON, and not errors. `send_operator_message` still wants exactly one of
  `message`, `answers` and `approval`, and `chat_id` with the last two.
- **`query_reporting_metric` and `render_dashboard`** take any arguments and refuse with `action_forbidden`: the
  vendor does not publish how a figure is asked for or what comes back. Count from `search_conversations` instead.
- **`submit_mcp_feedback`** checks the vendor's printed rules for the summary and gives a receipt. The id is worked
  out from the arguments, so the same feedback has the same id. No record changes and nothing goes to the vendor.
  The call stands in `GET /admin/calls`; its text is not kept.

## Refusals

A refusal has the product's error layout, `{"type": "error.list", "request_id": null, "errors": [{"code": ...,
"message": ...}]}`, in an answer marked as an error. The codes are the product's; the messages are ours.

| Code | When |
|---|---|
| `unauthorized` | the person in `?user=` is no teammate; on every tool |
| `not_found` | an id of no record or of another kind; a `company_id` no company has; any `tag_id` or `segment_id`; an audience id; a teammate or a team that is not there; a locale other than `en` in `get_article` |
| `parameter_not_found` | `snoozed_until` or `assignee_id` missing for its action; a new article with an empty title |
| `parameter_invalid` | an empty filter; a `source_type`, timing or phone that cannot be read; an `email_domain` with an @; a custom attribute value of the wrong type; `search_articles` without any argument; a `limit` out of bounds in a query; an argument the action does not take; a snooze time that is not later than the call, or after the year 9999; an empty note; an empty title on update; no field to change; a `locale` with no field of the article beside it (only `parent_id`); a collection that is not there; a teammate without an inbox seat; closing a ticket that is not resolved; a card number; the rules of `send_operator_message` and `submit_mcp_feedback` |
| `data_invalid` | a locale other than `en` in `update_article`; a closed ticket that holds no time of its ending |
| `conversation_already_assigned_to_assignee` | the assignee already has it |
| `invalid_query`, `invalid_field`, `invalid_operator` | a query text that cannot be read; a field the object type does not have (the message lists the fields), also an unknown custom attribute; an operator that is unknown or does not go with the field |
| `invalid_help_center_id` | a `help_center_id` other than 1 |
| `client_error` | a cursor that is none, is of other filters or of another tool, or lies past the end |
| `action_forbidden` | the two reporting tools |

An argument that is unknown, missing, of the wrong type or outside the bounds of the tool list is refused before
the tool runs, with a plain sentence and no code. So is a text that holds half of a character pair.

Closing a closed conversation and opening an open one write nothing, and `GET /admin/calls` still lists them as
applied: applied says that the tool answered and did not refuse. `GET /admin/changes` says what changed.

## How the product is read here

**From the vendor's pages:** the names of the 26 tools and their arguments; the names inside the answers
(`total_in_page`, `results`, `conversations`, `data`, `pages`, `_note`, `total_count`); the page sizes; the form
of a query term, `object_type`, `q`, `limit`, `starting_after`, and the operators `eq`, `neq`, `gt`, `lt` and
`contains`; at least one argument for `search_articles`; a refusal that lists the languages for an unknown locale;
that a note on a snoozed conversation with another teammate opens it, and that a note on a ticket changes neither
its state nor its assignee; that a ticket can be closed only once it is resolved; that a snooze needs a time in the
future; that assigning a team clears the teammate, assigning a teammate keeps the team, and assigning a closed
conversation opens it; that a new article is a draft unless `state` says published, and that its writer is its
author; what Operator answers in a workspace without it; the rules of a feedback summary.

**From the vendor's public REST API (version 2.19), because its MCP pages print no layout:** the fields of a
conversation, a part, a contact, a company, an article, a teammate and a team, and their order; the error layout
and the codes; the search fields and which operators go with numbers, times and text; `published` as the state
looked at when an article search gives none.

**Our reading, because the vendor prints nothing or the company has no such thing:**

- The five kinds of record as conversations, and the ids.
- The short forms of `search`, the field `url` of `fetch` (always null), and the lists `admins`, `teams` and
  `data` of the three list tools.
- `gte`, `lte`, `starts_with` and `ends_with` as operators; the underscore names beyond the vendor's examples;
  `ticket_state`, `ticket_type`, `company_id` and `custom_attributes_company_key` as fields; `\"` inside quotes;
  what `q` looks into; how a timing filter is written; the text of a cursor.
- A refusal for an empty filter; 0 for nobody; an empty list for an unknown company name and a refusal for an
  unknown `company_id`; one page for `search_articles`; how highlights are cut.
- The time a door writes. A note in the history of the record. A snooze as a key of its own.
- A closed ticket opened again is resolved, not open, in the company's own words.
- Closing a closed conversation and opening an open one write nothing. Snoozing a closed conversation opens it
  first. A teammate without an inbox seat cannot be assigned.
- `note` and `assignment` as the part types of a plain note and a plain assignment: the vendor's pages print a part
  type for the two combined cases only.
- The two outer names of the answer of `add_internal_note`, `conversation_id` and `conversation_part`.
- An article as plain text; no translations; a new article confirmed as current on the company's date.
- The name `parent_collection` in `get_article`, and `parent_id` and `parent_type` beside `parent_ids`.
- With no hit, `search_articles` keeps `data` as an object with two empty lists, as the vendor's schema says; the
  vendor's sample shows an empty list there.

## What the vendor does not publish, and what is not played

The vendor publishes no JSON schema of any tool, no layout of an answer beyond a few field names, and neither the
name and version the server gives of itself nor the protocol version it speaks. The types of the arguments are set
here from the vendor's words and from its public REST API. `../specs/intercom.json` lists each such point under
`not_published`.

Not played: a second server of the vendor, in beta, that lets an outside agent talk to the vendor's own AI agent
(it reads and changes no record of a workspace); Fin Operator itself; reporting; tags, segments and audiences;
translations of articles; replies to a customer (the vendor's server has no tool for one either).
