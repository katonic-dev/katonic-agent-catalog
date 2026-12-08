"""Seed of the support system, record sets starting su_. This file joins the three parts:

- seed_support_contacts (group 1): the service profiles, contacts, teams, categories and service levels every part reads,
  and the contacts desk's emails, tickets, calls and orders, with the rules SV-, EM-, TR-, CX- and CN-.
- seed_support_resolutions (group 2): the resolutions desk's tickets, orders, refund requests and complaints, with the rules
  RD-, ES-, CM- and RF-.
- seed_support_quality (group 3): the chats, the review samples, the topics, the help centre articles KB-1 to KB-40, the
  survey comments and themes, with the rules QR-, KG- and FB-.
- seed_support_service (group 4): the records of the service desk's later agents, each with its own rules.
- seed_support_intake: the model-led contacts desk, the emails, orders and call that Contact Triage and the widened Call
  Summary read beyond group 1's, the call codes, and the right answer of each of their cases (for the tests only).

Two parts may give the same record set (su_tickets, su_orders, su_calls, su_rules); their records are merged by id, and an
id held by two parts stops the build. The builders every part uses are in seed_support_common.
"""

from __future__ import annotations

import json
from datetime import date

from . import seed_support_contacts as contacts
from . import seed_support_intake as intake
from . import seed_support_quality as quality
from . import seed_support_resolutions as resolutions
from . import seed_support_service as service

PARTS = [(contacts, contacts.build_contacts), (resolutions, resolutions.build_resolutions), (quality, quality.build_quality),
         (service, service.build_service), (intake, intake.build_intake)]


def build_support(today: date) -> dict:
    data: dict = {}
    for module, build in PARTS:
        for name, records in build(today).items():
            held = data.setdefault(name, {})
            twice = set(held) & set(records)
            if twice:
                raise ValueError(f"{module.__name__} gives ids another support part holds in {name}: {sorted(twice)}")
            held.update(records)
    return json.loads(json.dumps(data))  # no record shares an object with another


def counts(d: dict) -> dict:
    out: dict = {}
    for module, _ in PARTS:
        out.update(module.counts(d))
    return out


EVENTS: dict = {}
for _module, _ in PARTS:
    EVENTS.update(getattr(_module, "EVENTS", {}))
