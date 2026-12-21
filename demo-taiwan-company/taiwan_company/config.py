"""Settings read from the environment. Nothing here touches the disk."""

from __future__ import annotations

import json
import logging
import os
import secrets
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

log = logging.getLogger("demo-taiwan-company")

COMPANY_NAME = "榕汐集團"
COMPANY_NAME_EN = "Rongxi Group"
SIMULATED_NOTICE = (
    "榕汐集團是模擬的公司，本服務中的每一名員工、每一家往來單位、每一份合約、每一宗爭議和每一條記錄都是模擬的，"
    "不描述任何真實的公司、產品、機構或個人。"
)
SIMULATED_NOTICE_EN = (
    "Rongxi Group is simulated, and so is every employee, counterparty, contract, dispute and record in this service. "
    "Nothing here describes a real company, a real product, a real body or a real person."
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
        return Path(dataset) / "demo-taiwan-company-state"
    return None


def load_settings(env: dict | None = None) -> Settings:
    env = dict(os.environ if env is None else env)
    raw_date = env.get("TAIWAN_TODAY", "").strip()
    today = date.fromisoformat(raw_date) if raw_date else date.today()
    key = env.get("TAIWAN_API_KEY", "").strip()
    generated = False
    if not key:
        key = secrets.token_urlsafe(24)
        generated = True
    auth_off = env.get("TAIWAN_AUTH", "on").strip().lower() == "off"
    on_cluster = bool(env.get("KUBERNETES_SERVICE_HOST", "").strip() or env.get("KATONIC_DATASET_PATH", "").strip())
    if on_cluster and auth_off:
        raise RuntimeError("TAIWAN_AUTH=off is refused on a cluster: the service would answer anyone who can reach it. "
                           "Remove the setting and set TAIWAN_API_KEY as a secret.")
    if on_cluster and generated:
        raise RuntimeError("TAIWAN_API_KEY is not set. On a cluster the service does not make up a key, because it would "
                           "have to write it to the log. Set TAIWAN_API_KEY as a secret setting and start again.")
    hosts = [h.strip().lower() for h in env.get("TAIWAN_WEBHOOK_HOSTS", "").split(",") if h.strip()]
    hooks: list[dict] = []
    raw_hooks = env.get("TAIWAN_WEBHOOKS", "").strip()
    if raw_hooks:
        try:
            parsed = json.loads(raw_hooks)
            if isinstance(parsed, list):
                hooks = [h for h in parsed if isinstance(h, dict)]
        except ValueError:
            log.warning("TAIWAN_WEBHOOKS is not valid JSON and was ignored")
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
