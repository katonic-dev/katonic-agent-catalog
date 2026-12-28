"""The operations made in the name of a member of staff, and the drafts that are not a check, joined from the list of each part.
The tests of the whole service read them here, so a part lists its own in its own file."""
import operations_customs
import operations_freight
import operations_freight_invoices
import operations_release
import operations_terminal

PARTS = (operations_release, operations_freight_invoices, operations_customs, operations_terminal, operations_freight)


def held(system: str, effect: str) -> set[str]:
    """The operation ids the parts list for a system: effect is changes or drafts."""
    return {name for part in PARTS for name in part.SYSTEMS.get(system, {}).get(effect, ())}


PART_CASES = [case for part in PARTS for case in part.CASES]
