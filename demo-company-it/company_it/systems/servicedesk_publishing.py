"""Service desk, the publishing part: the changes that publish a help page, open a problem record and send a major incident
update. The rules of who decides them, IT-AU-15 to IT-AU-17, are read with the others of the system, by
get_servicedesk_authority_rules in servicedesk_decisions.py. The helper of every change is decisions.py.
"""

from ..common import Ctx


def install(app, ctx: Ctx):
    """No operation is registered here."""
