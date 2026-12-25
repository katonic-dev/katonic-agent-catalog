"""The operations listed in the changes_*.py files, joined for the tests that look at the whole service.

Each of those files holds, for the systems it names:

- OPERATIONS: for each system, its operations and what each does to the data ("read", "draft" or "change"), in the
  order in which the system registers them, after every operation that is not in a table.
- CALLS: one valid call of each operation, as (method, path, body), in an order in which each one can be made. A body
  gives a new record of the change and no field that may be blank: a note is left out.
- first(client): what the calls rest on, such as a saved draft or an approval. It runs before every other call of the
  service. So it and the calls use records that no call of test_operations.py, bodies_1_3.py or bodies_1_4.py uses:
  those calls save more versions of their drafts, and a change rests on the latest version only.
- PEOPLE: the fields that name a person, and WORDS: the other fields that need words. A blank in any of them is refused.
- DECIMALS and WHOLE: the place of every number with decimals and of every whole number in the bodies, as
  (operation, field) or (operation, list, 0, field).
"""
import changes_catalogue_property
import changes_food_people_stock
import changes_orders
import changes_purchasing
import changes_stores_tills

TABLES = [changes_orders, changes_purchasing, changes_food_people_stock, changes_catalogue_property, changes_stores_tills]

BY_SYSTEM = {system: held for table in TABLES for system, held in table.OPERATIONS.items()}
OPERATIONS = {name: effect for held in BY_SYSTEM.values() for name, effect in held.items()}
CALLS = {name: call for table in TABLES for name, call in table.CALLS.items()}
FIRST = [table.first for table in TABLES]
PEOPLE = {field for table in TABLES for field in table.PEOPLE}
WORDS = {field for table in TABLES for field in table.WORDS}
DECIMALS = [place for table in TABLES for place in table.DECIMALS]
WHOLE = [place for table in TABLES for place in table.WHOLE]


def names_of(system: str) -> list[str]:
    return list(BY_SYSTEM.get(system, {}))


def count_of(system: str) -> int:
    return len(names_of(system))


def named(effect: str) -> set[str]:
    return {name for name, held in OPERATIONS.items() if held == effect}
