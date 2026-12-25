"""The changes of the catalogue and property systems that rest on a rule, and a valid call of each. change_tables.py says what each
table holds and joins them for the tests of the whole service."""

OPERATIONS = {"catalogue": {}, "property": {}}
CALLS = {}
PEOPLE = set()
WORDS = set()
DECIMALS = []
WHOLE = []


def first(client):
    """Save or change what the calls of this file rest on."""
