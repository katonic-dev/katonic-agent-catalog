# Named doors

A named door is a second address on a system the company already holds, with up to two faces. The MCP face has
the tool list of a named product's own MCP server: the same tool names, the same argument names, types and
required flags, as the vendor's public pages give them. The API face answers a recorded part of the product's own
public API. An agent or a program built for that product can be pointed at the door and tested on the simulated
company.

The plain door of every system stays as it is (`<system>/mcp`, built from the system's OpenAPI document). A named
door adds addresses. It changes none.

## What every named door keeps to

1. **The tool list is the recorded one.** It is read from `specs/<door>.json`, which records what the vendor
   publishes, with the pages it was read from and the day. Nothing is added to it and nothing is left out. A tool
   the company's data cannot serve well still stands in the list and answers honestly (an empty result, or a plain
   refusal that says what the company does not hold).
2. **Arguments are refused, never dropped.** An argument the tool does not have, a missing required argument or a
   value of the wrong type is refused with a message that names it. Nothing is guessed. A text that holds half of
   a character pair (an emoji cut in two) is not text and is refused the same way, at any depth of the arguments:
   stored, it could not be written out again. A message that holds the company's key (of 8 characters or more, in
   any case of letters) in a name or a text, or that is sent to an address whose query holds it, is refused
   before anything of it is read, and nothing that was sent is repeated: a tool as for a bad argument, any other
   message with the protocol's error for invalid params. Rule 3 of the API face says how the key is looked for. A
   message over 5 MB is refused before that, with the protocol's error for a bad request and without an id.
3. **Answers come from the company's records, in the product's shape.** The same accounts, contacts, deals,
   tickets and people the plain door reads. Field names, ids and the layout of a result follow the product.
   Where the vendor does not publish the result of an MCP tool, the result follows the product's public API and
   the spec says so.
4. **Changes are real, and a refusal is one the product itself could give.** A tool that creates, changes or
   deletes writes to the company's own record sets, so `GET /admin/changes` shows it and
   `POST /admin/reset/<system>` puts it back. A refusal changes nothing. A door refuses a change for the reasons
   the product itself would: a malformed call, a record that is not there, a value the field cannot hold. Where
   the product lets an organisation put its own conditions on a record, as validation rules do, the company's
   written rules that are such conditions are applied the same way: a change that breaks one is refused in the
   product's own error shape, and the message names the rule. Where the product has no such means, a door does
   not invent one: the change is applied, and it is written so that the company's own checks show what was done
   and by whom. No door writes a record that the company's own code cannot read. And where the company's record
   of a thing has no place for a value the product would keep (the product keeps a telephone number of a contact,
   the company's sales records keep none), a door refuses the change: with the product's own error where it has
   one that fits (a field the organisation does not have), otherwise in a plain sentence that says what the
   records hold. It never drops the value. A door may keep a value in a key of its own on the company's record
   only when all three of these hold: the product keeps that value on every record of the type (it is not a
   setting of one organisation), the company's own code reads the record unchanged, and the door plays everything
   the value does in the product. So a door may keep the tags of a ticket, a snooze time, or who entered an update,
   and may not keep a field that only some organisations have. Each door's page lists the rules it refuses by and
   the ones it does not, what the records have no place for, and every key of its own.
5. **Every call is recorded with the door's name.** `GET /admin/calls` lists it with `door` set to the door's key
   (`salesforce`), `server` set to the product server that was called, the tool as `operation`, its effect and
   what came of it (`answered`, `applied` or `refused`). A call of a tool that the door has on another of its
   servers is unknown to the server that was called, as in the product, and is listed as refused.
   `applied` says that a tool that changes answered and did not refuse; it does not say that a record changed
   (closing a conversation that is closed is applied and changes nothing). `GET /admin/changes` says what changed.
   A call of the API face is listed with `server` set to `api`; rule 11 of the API face says how, and how a batch
   and a repeated write are listed.
6. **Narrower addresses work the same way.** `?effects=read` lists and runs only the tools that read. A named
   door has no drafts, so `read,draft` lists the same tools as `read`.
7. **It says what it is.** The `instructions` of `initialize` carry the company's simulated notice and one
   sentence: this address plays the product for a simulated company and is not the product, and is not
   affiliated with or endorsed by its vendor. Every result of the MCP face carries `_meta: {"demo_data": true}`
   and every HTTP answer the header `X-Demo-Data: simulated`. A body of the API face carries nothing of ours.
8. **Nothing leaves the company.** No named door calls the vendor, or anything else outside this service.
9. **Words are ours.** Tool names, argument names, enum values and field names are the product's own, exactly.
   Every description is written in our own words. No vendor text is copied.

## The API face

A door may also answer a recorded part of the product's own public API: the same paths, methods, parameters,
field names, paging and error layouts as the vendor's reference prints them. A program written for the
product's API is given another base address and the company's key, and works. The two faces of a door work
on the same records with the same code.

**The route's code comes first.** A tool of the MCP face either IS a route, or ASKS routes and words their
answer as the tool does. No route ever calls a tool's code. A change made through either face is the same
change in the company's records.

1. **The routes are the recorded ones.** `specs/<door>.json` records them under `api`, each with the page of
   the vendor's reference it was read from and the day. Nothing is served that is not recorded. A path that
   fits no recorded route gets the product's own answer for a route it does not have, and the door's page
   says that the API face is a part of the product's API and names what it holds. A recorded route without
   code, or code without a recorded route, stops the service at start.
2. **Paths are the product's, matched as they were sent.** Case matters. One trailing slash is ignored. An
   empty segment, `.` or `..` fits nothing. A recorded suffix (`.json`) is taken off before matching. Only
   templates with the same number of segments are compared: a fixed segment beats a name; among the
   templates of the method that was asked, a name whose recorded pattern or list of words fits beats a plain
   name, and of two whose patterns both fit, the one recorded first wins. A pattern is compared with the
   text as it was sent. A pattern never hides another method: a path that fits templates of other methods
   only gets the product's answer for a wrong method, and its `Allow` names the methods of every template
   with the same fixed segments. HEAD is answered as the GET of the path, without a body. A value in a path
   that does not fit its recorded schema is refused as a bad value, or as a record that is not there where
   the route says so.
3. **The key is the company's own.** It is read from `X-API-Key`, then `Authorization: Bearer`, then, only
   where the spec records it, `Authorization: Basic` with the key as the password; the first that is present
   decides. A key in the query or in a body is never a credential: a parameter that would carry one is refused by
   name, without its value. No sign-in is played, and no route hands out a token. A missing key and a wrong key
   are refused in the product's layout, never in the company's own. A call with a good key that holds the key
   anywhere else as well (the path, the query, a header the door reads, the user part of Basic, the body) is
   refused as a bad value, with 400 and without the value: the refusal names only the place. The host name of the
   address is not looked at: it is the service's own name and no secret. The path and the query are looked at as
   they were sent and with their percent signs read. A text of a body or of a message that holds `<` or `&` is
   looked at as it was sent and as a record would hold it, without its tags and with its entities as signs. The
   `=` signs at the end of a key may be missing, when 8 characters or more are left without them. As the
   credential only the whole key is good. A key that is cut in pieces over two texts, or changed on purpose, is
   not found. All this holds for a key of 8 characters or more, in any case of letters, so a key should be a
   random text that no call holds by chance. A shorter key could stand inside an ordinary word. A call that holds
   it is read, a refusal writes it as `***`, and the links of a list repeat it as it was sent. The server's own
   log of the addresses that were called (the logger `uvicorn.access`) writes a key of any length as `***`.
4. **Who is calling.** The spec says whether the API acts as one person or as the account, names the door's
   default employee and says whom the door accepts. Another employee is chosen by `?user=<employee id>`, by
   the header `X-Demo-User`, or by the user part of Basic where the product's form names a user. An id the
   door does not accept is refused, on a route, on a tool that is a route and on a tool that asks a route
   alike. No email address of an employee is made up.
5. **Answers are the product's.** A body holds exactly the fields of the product's answer and nothing of
   ours: no `demo_data`, no `_meta`. Every answer, refusals and faults included, carries the header
   `X-Demo-Data: simulated`. The company's own key of a record travels in the place the product has for an
   outside id, where it has one. A list with nothing in it is answered as the product answers it.
6. **An address inside an answer leads back to the door.** It is built from the address the caller used, or,
   where the product gives links from the root of its host and the spec says so, it is the product's own
   text. A link to another page of a list carries `user` and `effects` again when the caller sent them in
   the address; the address of a record never does. A list in a link is written in the form the route
   records for that name. No answer holds the vendor's host in a field a client follows.
7. **Parameters are served or refused by name, in the path, the query, the headers and the body.** For every
   served route, every parameter of its reference page is either served or recorded as not served, with the
   one value that is let through, if any. Nothing is dropped without a word: a name that comes twice where
   it may come once is refused, and so is an empty value where the schema asks for one. A query name the
   reference does not know is ignored and named in the list of calls; a body field it does not know is
   refused by name, also on a route that reads. A body is read as JSON on every method but GET and HEAD;
   over 5 MB it is refused in the product's layout.
8. **Paging, sorting and filtering are the product's.** A route records the styles of paging it takes, its
   sizes and what a size over the largest gets. A cursor is ours in content and says nothing but a place in
   a list; one that is not ours is refused.
9. **Effects.** Every route is recorded as one that reads or one that changes. A route that reads writes
   nothing at all, no record set and no counter, and a test holds every such route and tool to it.
   `rest-read`, and `?effects=read` on a `rest` address, serve the routes that read and refuse the others as
   the product refuses a credential that may only read. An `effects` that is sent empty counts as not sent.
   One that holds only commas serves nothing, and one with an unknown word is refused. This is so on both
   faces. A call that reads does not wait behind a writer.
10. **A repeated write.** Where the product has an idempotency key, the same key with the same body is
    answered from the first answer and writes nothing; with another body it gets the product's refusal. An
    empty key is no key. The keys are kept in memory, the last 1,000 of them, never among the company's
    records; a reset and a restart forget them. The time a key lasts in the product is not played.
11. **Every call is recorded with the door's name.** An entry of `GET /admin/calls` for a route has `server`
    set to `api`, the recorded id of the route as `operation`, the method, the path as called, the status,
    the effect and what came of it. A tool that is a route, or asks routes, is listed once, as the tool. A
    batch is refused only when every input was refused. A repeated write that was answered from the first
    answer is listed as answered, with `repeated`, through either face. A call without a good key is not
    listed. Wherever the company's key stands in an entry, whole, in part or encoded, it is written as `***`.
12. **Versions.** The spec records where the product's version travels, the version the door records and the
    ones it accepts. A version that is accepted and is not the recorded one is answered in the recorded
    layout, and the entry in the list of calls says which was asked.
13. **What is not played.** Sign-in and tokens. Limits on the number of calls. Uploads and downloads of
    files, unless a door's page says otherwise. Webhooks and other calls outward. Calls without a
    credential. Jobs that are polled, until a door serves the route that reads the job as well. Cross-origin
    answers. Each door's page lists what it does not serve.
14. **It says what it is, and the words are ours.** The door's page says that the API face plays a part of
    the product's API for a simulated company, is not the product, and is not affiliated with or endorsed by
    its vendor. Paths, parameter names, field names and enumeration values are the product's own, exactly.
    Every summary, and every sentence of an error that the reference does not print, is in our own words.

## Addresses

A door is mounted on its system, under its own key:

    <system>/<door>/<server path>          streamable HTTP (POST), stateless, JSON replies
    <system>/<door>/<server path>/sse      SSE (GET), then POST <system>/<door>/messages?session_id=...
    <system>/<door>/mcp                    the door's default server (streamable HTTP)
    <system>/<door>/sse                    the door's default server (SSE)
    <system>/<door>                        GET: what the door is, as JSON (needs no key, shows no key)
    <system>/<door>/rest/<the vendor's path>        the API face, where the door has one
    <system>/<door>/rest-read/<the vendor's path>   the same, serving only the routes that read

`<server path>` is the path of the vendor's own address, so only the host differs from the real product. For
example the vendor serves `https://api.salesforce.com/platform/mcp/v1/platform/sobject-all`, and the door serves
`<system>/salesforce/platform/mcp/v1/platform/sobject-all`.

The words `messages`, `rest` and `rest-read` are taken below a door: no server of a door may have a path that
starts with one of them, and no server may have the id `api`.

The key is the company's own (`X-API-Key`, or `Authorization: Bearer`; on the API face also `Authorization: Basic`
where the spec records it). The products sign people in with OAuth; a door does not play that part.

## The spec file

`specs/<door>.json` is a record of facts. One file per door:

    {
      "door": "salesforce",                 the key in the address
      "product": "Salesforce",
      "vendor": "Salesforce, Inc.",
      "system": "sales",                    the system of the company the door sits on
      "follows": "...",                     which of the vendor's servers the door follows, in one sentence
      "checked_on": "2026-12-27",           the day the vendor's pages were read
      "sources": ["https://..."],           the vendor's own pages the facts come from
      "default_server": "sobject-all",
      "servers": [
        {
          "id": "sobject-all",
          "name": "SObject All",            the vendor's name for the server
          "real_address": "https://...",    the vendor's address. Shown to people. Never called.
          "path": "platform/mcp/v1/platform/sobject-all",
          "server_info": {"name": "...", "version": "..."},
          "server_info_published": false,   false: the vendor publishes none, so the values are ours
          "tools": ["getObjectSchema", "soqlQuery"]      names, in the vendor's order
        }
      ],
      "tools": {
        "soqlQuery": {
          "effect": "read",                 read or change (create, update and delete are all changes)
          "title": null,                    the vendor's display name, where it publishes one
          "description": "...",             ours
          "inputSchema": { ... },           JSON Schema with the vendor's argument names, types, required flags
          "annotations": {"readOnlyHint": true},   only where the vendor publishes the hints of the tool
          "published": {"arguments": "full", "result": "described"},
          "result_follows": "...",          where the shape of the result comes from, in one sentence
          "sources": ["https://..."]
        }
      },
      "not_published": ["..."],             what the vendor does not publish and we therefore set ourselves
      "not_served": ["..."]                 what the product has and the door does not play, each with the reason
    }

`published.arguments` is one of `full` (names, types and required flags are on the vendor's page), `partial`
(some are) or `none` (the vendor names the tool and publishes no arguments: the arguments are then modelled on
the vendor's public API, and the description of each says so). `published.result` is `schema`, `described` or
`none`.

Every tool is listed with the MCP hints of its effect: a tool that reads as read-only, a tool that changes as not
read-only and destructive, and both as closed-world, since nothing leaves the company. Where the vendor publishes
the hints of a tool (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`), the spec records them
under `annotations` and the door gives the vendor's, because a client of the product is given those. A recorded
`readOnlyHint` must agree with `effect`: a spec in which they differ stops the service at start, so a narrower
address (`?effects=read`) never lists a tool the product calls a change.

A door with an API face records it under `api`, beside `tools`:

    "api": {
      "name": "...", "follows": "...",      the vendor's name for the API; which API and version, in one sentence
      "real_base": "https://host",          scheme and host. Shown to people. Never called.
      "checked_on": "2026-12-28", "sources": ["https://..."],
      "acts_as": "user",                    user or account
      "users": {"default": "EMP-3043", "accepted": "..."},
      "credential": {"bearer": true, "basic": null, "refused_parameters": ["hapikey"]},
      "suffixes": [".json"],
      "links": "full",                      full or from_base; "links_of" says it for single fields
      "version": null,                      or where the version travels, the recorded one and the accepted ones
      "unknown": {"query": "ignore", "body": "refuse"},
      "errors": {"<case>": {"status": 404, "layout": "...", "source": "https://..."}},
      "routes": {
        "<id>": {                           the product's own id of the operation where it has one
          "method": "GET", "path": "api/v2/tickets/{ticket_id}",
          "effect": "read", "answers": 200,
          "summary": "...",                 ours
          "params": { ... },                JSON Schema of the path values; a pattern decides the order (rule 2)
          "query": { ... }, "headers": { ... }, "body": null,
          "not_served": {"include": null},  parameters the reference has and the door does not serve
          "paging": {"styles": ["offset", "cursor"], "default": 100, "max": 100, "over": "cut"},
          "sources": ["https://..."]
        }
      },
      "not_published": ["..."], "not_served": ["..."]
    }

The cases of `errors` are the refusals the shared code can give for a door: `no_key`, `wrong_key`,
`unknown_user`, `no_route`, `wrong_method`, `read_only`, `not_json`, `too_large`, `not_served`, `unknown_field`,
`bad_value`, `missing`, `bad_cursor`, `not_found`, `conflict`, `repeated_key`, `not_acceptable`,
`retired_version`, `several_found`, `fault`. Each is recorded with its status, its layout and the page it was
read from. Where the reference prints no layout for a case, the product's general error layout is used with a
sentence of ours, and `not_published` says so.

A tool of the MCP face that is a route records `route` (the id, or a list of ids each with the arguments that
choose it under `when`), `arguments_to` (where each argument goes: the path, the query or the body, and in which
style a list is written) and `fixed` (values the tool always sends). A spec that cannot work stops the service at
start: a route of a tool that can never be reached, two arguments that go to one parameter, a credential form
the shared code does not know.

## The code of a door

    named/
      door.py            what every door shares: the protocol, the two transports, the key, narrower addresses,
                         checking arguments against the spec, recording calls, the notice
      checks.py          the checker of a value against its recorded schema, for both faces, and the search for
                         the company's key in what was sent
      texts.py           a body given as HTML as plain text, and a plain text as a record keeps it: no control sign
                         other than the line feed, and no half of a character pair
      access_log.py      the filter that keeps the company's key out of the server's own log
      support_records.py what the doors of the support system write into its records, one code for all of them
      api_spec.py        what the spec records of the API face, and the matching of a path
      api_http.py        serving a request of the API face: the key, the user, the version, the answer
      routes.py          a route's call and answer, the checks before a route runs, a tool that is a route
      spec_problems.py   what is wrong with a spec, said at start
      __init__.py        the doors there are, and install_named(system_key, sub_app, ctx)
      specs/<door>.json  the recorded tool list
      <door>/            one package per door: how the company's records become the product's records,
                         the product's own query language where it has one, the tools, the rules for changes

A door package exposes `DOOR`, built with `NamedDoor.from_spec("<door>", handlers={...})`. A handler takes one
`Call` (the context, the store, the server called, the tool and its checked arguments) and returns the value the
tool answers with. To refuse, it raises `DoorError(payload, reason)`: the payload is the product's own error
shape and the reason is one plain sentence for the list of calls. Where the product answers in several text blocks,
a handler returns `Blocks([...])` with one text per block. Where the product refuses with a text that is not JSON,
the payload is that text and it is shown as it is.

`door.py` checks, before a handler runs, that the tool is on the server and on the address, that every argument
is known, that required ones are there and that types fit the spec. A spec whose tool has no handler, or a
handler with no tool in the spec, stops the service at start: a door cannot list a tool it does not serve.

A door with an API face also gives its routes, its layout for refusals and whom it accepts:
`NamedDoor.from_spec("<door>", handlers={...}, routes={...}, refusal=..., accepts=...)`. The keys of `routes` are
the ids of the spec, exactly. A route takes one `RouteCall` (the checked path values, query, headers and body, the
user, and `link` to build an address that leads back to the door) and returns the body, or an `Answer` where the
status or the headers are its own. To refuse, it raises `RouteError`. What the shared code refuses before a route
runs it hands to the door's `refusal` as a `Fault`: its kind (one of the cases above), status, reason, the name it is
about, the place of that name (`path`, `query`, `header`, `body` or none), the form the credential came in, and the
value that was sent, as text of at most 200 characters with the key written as `***`. The key is taken out of texts
only. The names inside the detail of a refusal stay as the door wrote them. `refusal` gives the product's layout for
it. A request is checked in this order, and the first refusal wins: the key, the key outside its credential, the user,
the path and the method, the effect of the address, the version, the size of the body and that it is JSON, the
headers, the query, the fields of the body.

## Adding a door

1. Record the vendor's tool list in `specs/<door>.json` from the vendor's own pages. Keep the sources.
2. Write the door's package: records, queries, tools, rules.
3. Add tests in `tests/test_named_<door>.py`: the list served equals the spec; every tool answers; results come
   from the company's records; a change shows in `/admin/changes` and `/admin/calls` and is put back by a reset;
   a change the rules do not allow is refused; unknown arguments are refused; the plain door is unchanged.
4. For an API face: record the routes from the vendor's reference, write them, and cover them in the door's tests
   as the tools are covered. The guard that a reading tool or route writes nothing (`tests/named_guard.py`) runs
   in every test file whose name starts with `test_named_`, so a door's own tests hold its reads to rule 9.
