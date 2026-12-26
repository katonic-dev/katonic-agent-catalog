"""The two records that the legal system and the office system both read when a contract is sealed.

The legal system writes the release (核准用印) into lg_seal_approvals, one for each contract, under the contract's id. The
office system writes the entry of the seal register (用印登記) into of_seals, under its own WSS- id. Each system writes
only its own set and reads the other's here, so the shape of both is fixed in this file.
"""

from __future__ import annotations

APPROVALS, SEALS = "lg_seal_approvals", "of_seals"
CONTRACT_SEAL, COMPANY_SEALS = "合約專用章", "公司大小章"


def seal_approval(contract_id: str, approved_by: str, approved_on: str, reply_version: int, note: str = "") -> dict:
    """A release for the seal. Kept as lg_seal_approvals[contract_id]; a contract is released once."""
    return {"contract_id": contract_id, "approved_by": approved_by, "approved_on": approved_on,
            "reply_version": reply_version, "note": note}


def seal_approval_of(d: dict, contract_id: str) -> dict | None:
    """The release of a contract, or None while the legal system has not released it."""
    return d.get(APPROVALS, {}).get(contract_id)


def seal_entry(ident: str, sealed_on: str, contract_title: str, department_id: str, handled_by: str, seal: str,
               copies: int, registered_by: str, contract_id: str | None = None) -> dict:
    """An entry of the seal register. Kept as of_seals[ident]. contract_id is None for a contract that the legal system
    does not hold. department_id is the department that asked for the seal and handled_by its employee."""
    return {"id": ident, "contract_id": contract_id, "contract_title": contract_title, "sealed_on": sealed_on,
            "department_id": department_id, "handled_by": handled_by, "seal": seal, "copies": copies,
            "registered_by": registered_by}


def seal_entry_of(d: dict, contract_id: str) -> dict | None:
    """The entry of the seal register for a contract, or None while there is none."""
    return next((s for s in d.get(SEALS, {}).values() if s["contract_id"] == contract_id), None)
