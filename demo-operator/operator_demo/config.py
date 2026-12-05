"""Settings read from the environment. Nothing here touches the disk."""

from __future__ import annotations

import json
import logging
import os
import secrets
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

log = logging.getLogger("demo-operator")

OPERATOR_NAME = "Larkstone Telecom"
SIMULATED_NOTICE = (
    "Larkstone Telecom is simulated, and so is every person, business, site, piece of equipment, ticket "
    "and record in this service. Nothing here describes a real operator, a real network or a real customer."
)
SEED = 20260201


@dataclass
class Settings:
    operator_today: date
    api_key: str
    key_was_generated: bool
    auth_enabled: bool
    data_dir: Path | None
    webhooks: list[dict] = field(default_factory=list)
    on_cluster: bool = False
    webhook_hosts: list[str] = field(default_factory=list)
    customer_sign_ins: dict[str, str] = field(default_factory=dict)


def _resolve_data_dir(env: dict) -> Path | None:
    explicit = env.get("DATA_DIR", "").strip()
    if explicit:
        return Path(explicit)
    dataset = env.get("KATONIC_DATASET_PATH", "").strip()
    if dataset:
        return Path(dataset) / "demo-operator-state"
    return None


def _customer_sign_ins(raw: str) -> dict[str, str]:
    """Further sign-ins of customers, each sign-in=ACC-..., separated by commas. A sign-in is compared without regard to
    capital letters. An entry without = is ignored with a warning that names no sign-in."""
    out: dict[str, str] = {}
    for entry in raw.split(","):
        if not entry.strip():
            continue
        sign_in, sep, account_id = entry.rpartition("=")
        if not sep or not sign_in.strip() or not account_id.strip():
            log.warning("An entry of OPERATOR_CUSTOMER_SIGN_INS is not sign-in=account and was ignored")
            continue
        out[sign_in.strip().lower()] = account_id.strip().upper()
    return out


def load_settings(env: dict | None = None) -> Settings:
    env = dict(os.environ if env is None else env)
    raw_date = env.get("OPERATOR_TODAY", "").strip()
    if raw_date:
        today = date.fromisoformat(raw_date)
    else:
        today = date.today()
    key = env.get("OPERATOR_API_KEY", "").strip()
    generated = False
    if not key:
        key = secrets.token_urlsafe(24)
        generated = True
    auth_off = env.get("OPERATOR_AUTH", "on").strip().lower() == "off"
    on_cluster = bool(env.get("KUBERNETES_SERVICE_HOST", "").strip() or env.get("KATONIC_DATASET_PATH", "").strip())
    if on_cluster and auth_off:
        raise RuntimeError("OPERATOR_AUTH=off is refused on a cluster: the service would answer anyone who can reach it. "
                           "Remove the setting and set OPERATOR_API_KEY as a secret.")
    if on_cluster and generated:
        raise RuntimeError("OPERATOR_API_KEY is not set. On a cluster the service does not make up a key, because it would "
                           "have to write it to the log. Set OPERATOR_API_KEY as a secret setting and start again.")
    hosts = [h.strip().lower() for h in env.get("OPERATOR_WEBHOOK_HOSTS", "").split(",") if h.strip()]
    hooks: list[dict] = []
    raw_hooks = env.get("OPERATOR_WEBHOOKS", "").strip()
    if raw_hooks:
        try:
            parsed = json.loads(raw_hooks)
            if isinstance(parsed, list):
                hooks = [h for h in parsed if isinstance(h, dict)]
        except ValueError:
            log.warning("OPERATOR_WEBHOOKS is not valid JSON and was ignored")
    return Settings(
        operator_today=today,
        api_key=key,
        key_was_generated=generated,
        auth_enabled=not auth_off,
        data_dir=_resolve_data_dir(env),
        webhooks=hooks,
        on_cluster=on_cluster,
        webhook_hosts=hosts,
        customer_sign_ins=_customer_sign_ins(env.get("OPERATOR_CUSTOMER_SIGN_INS", "")),
    )
