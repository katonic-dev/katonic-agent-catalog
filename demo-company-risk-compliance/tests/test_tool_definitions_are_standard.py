"""Every tool definition is standard JSON Schema, because a model provider refuses the whole request otherwise.

Found on 22 December 2026 by running an agent against the simulated bank through MCP. One model provider
answered "Invalid request parameters" as soon as one tool in the list wrote a limit the OpenAPI 3.0 way
("exclusiveMinimum": true), and another answered "True is not of type 'number'". The first also refused a
tool with a reference still in it. One such tool stops every call that carries its system's tool list.
"""

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from conftest import ALL_SYSTEMS, H
from company_risk_compliance.mcp_doors import build_tools

BY_NAME = ("properties", "patternProperties", "$defs", "definitions")
ONE = ("items", "additionalProperties", "not", "contains", "propertyNames", "if", "then", "else")
LIST = ("allOf", "anyOf", "oneOf", "prefixItems")


def keywords(schema, found=None):
    """Every keyword a schema uses, at any depth. The names of arguments are not keywords."""
    found = set() if found is None else found
    if isinstance(schema, dict):
        for k, v in schema.items():
            found.add(k)
            if k in BY_NAME and isinstance(v, dict):
                for sub in v.values():
                    keywords(sub, found)
            elif k in ONE:
                keywords(v, found)
            elif k in LIST and isinstance(v, list):
                for sub in v:
                    keywords(sub, found)
    return found


def test_every_tool_definition_is_standard_json_schema(client):
    problems, seen = [], 0
    for system in ALL_SYSTEMS:
        r = client.post(f"/{system}/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, headers=H)
        assert r.status_code == 200, r.text
        for tool in r.json()["result"]["tools"]:
            seen += 1
            schema, where = tool["inputSchema"], f"{system}.{tool['name']}"
            try:
                Draft202012Validator.check_schema(schema)
            except SchemaError as e:
                problems.append(f"{where}: {e.message}")
            used = keywords(schema)
            if "$ref" in used:
                problems.append(f"{where}: a reference is still in it")
            if "nullable" in used:
                problems.append(f"{where}: the OpenAPI word nullable is still in it")
            if schema.get("type") != "object":
                problems.append(f"{where}: the arguments are not an object")
    assert seen > 0
    assert not problems, "\n".join(problems)


def argument(argument_schema, components=None):
    """What the tool list says for one body argument of a smallest OpenAPI document."""
    doc = {
        "paths": {"/things": {"post": {
            "operationId": "save_thing", "summary": "Save a thing", "description": "Saves a thing.",
            "x-effect": "draft",
            "requestBody": {"content": {"application/json": {"schema": {
                "type": "object", "properties": {"x": argument_schema}}}}},
        }}},
        "components": {"schemas": components or {}},
    }
    return build_tools(doc)["save_thing"]["tool"]["inputSchema"]["properties"]["x"]


def test_more_than_is_written_the_standard_way():
    assert argument({"type": "number", "minimum": 0.0, "exclusiveMinimum": True}) == {
        "type": "number", "exclusiveMinimum": 0.0}
    assert argument({"type": "integer", "maximum": 10, "exclusiveMaximum": True}) == {
        "type": "integer", "exclusiveMaximum": 10}


def test_a_limit_that_is_not_exclusive_keeps_its_plain_form():
    assert argument({"type": "number", "minimum": 0, "exclusiveMinimum": False}) == {"type": "number", "minimum": 0}


def test_the_limit_is_rewritten_inside_lists_and_objects_too():
    inner = {"type": "number", "minimum": 0, "exclusiveMinimum": True}
    got = argument({"type": "array", "items": {"type": "object", "properties": {"amount": inner}}})
    assert got["items"]["properties"]["amount"] == {"type": "number", "exclusiveMinimum": 0}


def test_nullable_is_left_out_but_an_argument_named_nullable_stays():
    got = argument({"type": "object", "nullable": True,
                    "properties": {"nullable": {"type": "boolean"}, "minimum": {"type": "number", "nullable": True}}})
    assert got == {"type": "object", "properties": {"nullable": {"type": "boolean"}, "minimum": {"type": "number"}}}


def test_values_are_never_rewritten():
    value = {"nullable": True, "exclusiveMinimum": True, "minimum": 1}
    got = argument({"type": "object", "default": value, "enum": [value]})
    assert got["default"] == value and got["enum"] == [value]


def test_a_reference_is_resolved_however_deep_it_sits():
    deep = {"$ref": "#/components/schemas/Leaf"}
    for _ in range(12):
        deep = {"type": "array", "items": {"type": "object", "properties": {"inner": deep}}}
    got = argument(deep, {"Leaf": {"type": "object", "properties": {"words": {"type": "string"}}}})
    assert "$ref" not in keywords(got)
    node = got
    for _ in range(12):
        node = node["items"]["properties"]["inner"]
    assert node == {"type": "object", "properties": {"words": {"type": "string"}}}


def test_a_reference_that_leads_back_to_itself_ends():
    node = {"type": "object",
            "properties": {"children": {"type": "array", "items": {"$ref": "#/components/schemas/Node"}}}}
    got = argument({"$ref": "#/components/schemas/Node"}, {"Node": node})
    assert "$ref" not in keywords(got)
    assert got["properties"]["children"]["items"] == {"type": "object"}
