"""The shapes the parts of the Salesforce door share: a field, a child relationship, an object.

objects.py builds these from the company's records. soql.py, sosl.py, tools.py and changes.py read them.
An org is anything that has what OrgLike names.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol

# The field types the product's describe uses that this org needs.
TYPES = ("id", "string", "textarea", "picklist", "boolean", "int", "double", "currency", "percent", "date",
         "datetime", "email", "phone", "url", "reference")
TEXT_TYPES = ("id", "string", "textarea", "picklist", "email", "phone", "url", "reference")
NUMBER_TYPES = ("int", "double", "currency", "percent")


@dataclass(frozen=True)
class Field:
    name: str                     # the API name, exact: "StageName", "External_Id__c"
    label: str
    type: str                     # one of TYPES
    reference_to: tuple = ()      # object names, for a reference
    relationship_name: str = ""   # "Account" for AccountId, "Owner" for OwnerId
    nillable: bool = True
    createable: bool = False
    updateable: bool = False
    picklist: tuple = ()          # the allowed values, for a picklist
    filterable: bool = True
    sortable: bool = True
    name_field: bool = False      # the object's Name field
    help: str = ""                # one plain sentence, ours

    @property
    def custom(self) -> bool:
        return self.name.endswith("__c")


@dataclass(frozen=True)
class ChildRelationship:
    name: str    # "Contacts", "OpportunityLineItems"
    child: str   # the child object's name
    field: str   # the reference field on the child: "AccountId"


@dataclass(frozen=True)
class SObject:
    name: str
    label: str
    label_plural: str
    key_prefix: str
    description: str              # one or two plain sentences, ours
    fields: dict                  # field name -> Field, in the order of the schema
    children: dict                # relationship name -> ChildRelationship
    custom: bool = False
    createable: bool = False
    updateable: bool = False
    deletable: bool = False
    searchable: bool = True
    guidance: tuple = ()          # plain sentences an administrator of this company would write for an agent

    def field(self, name: str) -> Field | None:
        """A field by its API name. Case does not matter."""
        found = self.fields.get(name)
        if found is not None:
            return found
        low = name.lower()
        for key, value in self.fields.items():
            if key.lower() == low:
                return value
        return None

    def parent(self, relationship: str) -> Field | None:
        """The reference field behind a parent relationship name ("Account" -> the field AccountId)."""
        low = relationship.lower()
        for value in self.fields.values():
            if value.relationship_name and value.relationship_name.lower() == low:
                return value
        return None

    def child(self, relationship: str) -> ChildRelationship | None:
        """A child relationship by its name. Case does not matter."""
        low = relationship.lower()
        for key, value in self.children.items():
            if key.lower() == low:
                return value
        return None

    @property
    def name_field(self) -> str:
        for value in self.fields.values():
            if value.name_field:
                return value.name
        return "Id"


class OrgLike(Protocol):
    """The company's records as the product's objects, for one call."""

    today: date    # the company's date: what TODAY means in a query
    user_key: str  # the employee the door runs as, in the company's own key: "EMP-3351"

    def names(self) -> list:
        """The names of the objects, in a fixed order."""

    def sobject(self, name: str) -> SObject | None:
        """An object by its API name. Case does not matter."""

    def rows(self, name: str) -> list:
        """Every record of an object: a list of {field name: value}, with Id first."""

    def row(self, name: str, record_id: str) -> dict | None:
        """One record by its id, of 15 or of 18 characters, or None."""
