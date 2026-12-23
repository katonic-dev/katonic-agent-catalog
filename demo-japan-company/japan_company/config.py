"""Settings read from the environment. Nothing here touches the disk."""

from __future__ import annotations

import json
import logging
import os
import secrets
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

log = logging.getLogger("demo-japan-company")

COMPANY_NAME = "湊葉グループ"
COMPANY_NAME_EN = "Minatoba Group"
COMPANY_NAME_WITH_READING = "湊葉（みなとば）グループ"  # the first mention in the body of a page gives the reading once
SIMULATED_NOTICE = (
    "湊葉グループは架空の企業グループであり、本サービスに登場する社員、取引先、契約書、経費精算、稟議書、文書、"
    "問い合わせをはじめ、すべての記録は模擬データです。"
)
SIMULATED_NOTICE_EN = (
    "Minatoba Group is a fictional group: every employee, counterparty, contract, expense claim, ringi request, "
    "document, enquiry and other record in this service is simulated data."
)
SEED = 20261201


@dataclass
class Settings:
    company_today: date
    api_key: str
    key_was_generated: bool
    auth_enabled: bool
    data_dir: Path | None
    webhooks: list[dict] = field(default_factory=list)
    on_cluster: bool = False
    webhook_hosts: list[str] = field(default_factory=list)


def _resolve_data_dir(env: dict) -> Path | None:
    explicit = env.get("DATA_DIR", "").strip()
    if explicit:
        return Path(explicit)
    dataset = env.get("KATONIC_DATASET_PATH", "").strip()
    if dataset:
        return Path(dataset) / "demo-japan-company-state"
    return None


def load_settings(env: dict | None = None) -> Settings:
    env = dict(os.environ if env is None else env)
    raw_date = env.get("JAPAN_TODAY", "").strip()
    today = date.fromisoformat(raw_date) if raw_date else date.today()
    key = env.get("JAPAN_API_KEY", "").strip()
    generated = False
    if not key:
        key = secrets.token_urlsafe(24)
        generated = True
    auth_off = env.get("JAPAN_AUTH", "on").strip().lower() == "off"
    on_cluster = bool(env.get("KUBERNETES_SERVICE_HOST", "").strip() or env.get("KATONIC_DATASET_PATH", "").strip())
    if on_cluster and auth_off:
        raise RuntimeError("JAPAN_AUTH=off is refused on a cluster: the service would answer anyone who can reach it. "
                           "Remove the setting and set JAPAN_API_KEY as a secret.")
    if on_cluster and generated:
        raise RuntimeError("JAPAN_API_KEY is not set. On a cluster the service does not make up a key, because it would "
                           "have to write it to the log. Set JAPAN_API_KEY as a secret setting and start again.")
    hosts = [h.strip().lower() for h in env.get("JAPAN_WEBHOOK_HOSTS", "").split(",") if h.strip()]
    hooks: list[dict] = []
    raw_hooks = env.get("JAPAN_WEBHOOKS", "").strip()
    if raw_hooks:
        try:
            parsed = json.loads(raw_hooks)
            if isinstance(parsed, list):
                hooks = [h for h in parsed if isinstance(h, dict)]
        except ValueError:
            log.warning("JAPAN_WEBHOOKS is not valid JSON and was ignored")
    return Settings(
        company_today=today,
        api_key=key,
        key_was_generated=generated,
        auth_enabled=not auth_off,
        data_dir=_resolve_data_dir(env),
        webhooks=hooks,
        on_cluster=on_cluster,
        webhook_hosts=hosts,
    )
