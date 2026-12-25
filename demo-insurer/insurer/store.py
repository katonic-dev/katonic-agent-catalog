"""In-memory state. Written to one JSON file only when a data directory is given."""

from __future__ import annotations

import copy
import hashlib
import json
import logging
import os
import tempfile
import threading
import uuid
from datetime import datetime, timezone

from .config import SEED, Settings
from .seed import build_all
from .seed_underwriting import renewal_is_due

log = logging.getLogger("demo-insurer")
STATE_FILE = "demo-insurer-state.json"
SHARED_COUNTERS = {"event"}  # numbers the whole insurer shares: they go back only with a full reset


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def digest(value) -> str:
    return hashlib.sha1(json.dumps(value, default=str).encode("utf-8")).hexdigest()


def sharing_groups(data: dict) -> list[set]:
    """Sets of record sets that hold some of the same objects, and so must be put back together."""
    owner: dict = {}
    parent = {name: name for name in data}

    def root(name):
        while parent[name] != name:
            name = parent[name]
        return name

    def walk(obj, name):
        if not isinstance(obj, (dict, list)):
            return
        first = owner.setdefault(id(obj), name)
        if first != name:
            parent[root(name)] = root(first)
            return
        for child in (obj.values() if isinstance(obj, dict) else obj):
            walk(child, name)

    for name, value in data.items():
        walk(value, name)
    groups: dict = {}
    for name in data:
        groups.setdefault(root(name), set()).add(name)
    return [g for g in groups.values() if len(g) > 1]


_ABSENT = object()


def plain(value):
    """The value as JSON holds it, so that what was read back from a state file compares equal to what was built."""
    return json.loads(json.dumps(value, default=str))


def _label(item, index: int) -> str:
    """What a record of a list is called in the differences: its id when it has one, else its place in the list."""
    if isinstance(item, dict) and item.get("id") not in (None, ""):
        return str(item["id"])
    return f"#{index}"


def differences(was, now, values: bool = False) -> dict:
    """How one record set differs from what it held at the start: the records added, removed and changed.

    A changed record gives the fields that differ. With values, each of those fields gives what it held and
    holds, and each added record is given whole.
    """
    if isinstance(was, list) and isinstance(now, list):
        was = {_label(item, i): item for i, item in enumerate(was)}
        now = {_label(item, i): item for i, item in enumerate(now)}
    if not isinstance(was, dict) or not isinstance(now, dict):
        was, now = {"value": was}, {"value": now}
    added = [key for key in now if key not in was]
    removed = [key for key in was if key not in now]
    changed: dict = {}
    for key, held in was.items():
        holds = now.get(key, _ABSENT)
        if holds is _ABSENT or holds == held:
            continue
        if isinstance(held, dict) and isinstance(holds, dict):
            fields = sorted(f for f in set(held) | set(holds) if held.get(f, _ABSENT) != holds.get(f, _ABSENT))
            changed[key] = {f: {"was": held.get(f), "now": holds.get(f)} for f in fields} if values else fields
        else:
            changed[key] = {"value": {"was": held, "now": holds}} if values else []
    out = {"added": added, "removed": removed, "changed": changed}
    if values:
        out["added_records"] = {key: now[key] for key in added}
    return out


class Store:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.lock = threading.RLock()
        self.data: dict = {}
        self.counters: dict = {}
        self.simulated: dict = {}
        self.changed: dict = {}  # system -> the record sets and counters its requests have changed
        self._marks: dict = {}
        self._counter_marks: dict = {}
        self.subscriptions: list[dict] = []
        self.events: list[dict] = []
        self.calls: list[dict] = []  # every operation called since the start or the last full reset
        self.calls_made = 0
        self.calls_dropped = 0
        self.run_mark: dict | None = None  # the point a tester set to compare from
        self.reset(clear_files=False)
        # The starting records of this build for this insurer date, as one figure. A state file is read only when it was
        # saved from the same starting records: one saved from others would be half one company and half another.
        self.built = digest(self._marks)
        self._load_file()
        self._mark()
        for hook in settings.webhooks:
            self.add_subscription(hook.get("event_kind", "*"), hook.get("url", ""),
                                  hook.get("header_name", ""), hook.get("secret_value", ""))

    # ----- state file (only when a writable directory is given)
    def _path(self):
        if self.settings.data_dir is None:
            return None
        return self.settings.data_dir / STATE_FILE

    def _load_file(self) -> None:
        path = self._path()
        if path is None or not path.exists():
            return
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            if (saved.get("insurer_today") == self.settings.insurer_today.isoformat() and saved.get("seed") == SEED
                    and saved.get("built") == self.built):
                self.data, self.counters = saved["data"], saved["counters"]
                self.simulated = saved.get("simulated", {})
                self.changed = saved.get("changed", {})
                self.calls = saved.get("calls", [])
                self.calls_made = saved.get("calls_made", len(self.calls))
                self.calls_dropped = saved.get("calls_dropped", 0)
                self.run_mark = saved.get("run_mark")
            else:
                log.warning("State file ignored: it was saved for another insurer date or from other starting records. "
                            "The service starts from the starting records.")
        except Exception as exc:  # a damaged file never stops the service
            log.warning("State file ignored: %s", exc)

    def save(self) -> None:
        path = self._path()
        if path is None:
            return
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = {"insurer_today": self.settings.insurer_today.isoformat(), "seed": SEED, "built": self.built,
                       "data": self.data,
                       "counters": self.counters, "simulated": self.simulated, "changed": self.changed,
                       "calls": self.calls, "calls_made": self.calls_made, "calls_dropped": self.calls_dropped,
                       "run_mark": self.run_mark}
            fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            os.replace(tmp, path)
        except Exception as exc:
            log.warning("Could not write state file: %s", exc)

    def reset(self, clear_files: bool = True) -> None:
        with self.lock:
            self.data = build_all(self.settings.insurer_today)
            self.counters = {}
            self.simulated = {}
            self.changed = {}
            self.calls, self.calls_made, self.calls_dropped, self.run_mark = [], 0, 0, None
            self._mark()
            if clear_files:
                self.events = []
                path = self._path()
                if path is not None and path.exists():
                    try:
                        path.unlink()
                    except OSError:
                        pass

    # ----- who changed what, so one system can be put back without the others
    def _mark(self) -> None:
        self._marks = {name: digest(value) for name, value in self.data.items()}
        self._counter_marks = dict(self.counters)

    def note_writes(self, system: str) -> None:
        """After a request that may have written: put the record sets and counters that changed down to this system."""
        with self.lock:
            now = {name: digest(value) for name, value in self.data.items()}
            sets = [name for name in now if now[name] != self._marks.get(name)]
            counters = [key for key in self.counters
                        if key not in SHARED_COUNTERS and self.counters[key] != self._counter_marks.get(key)]
            self._marks, self._counter_marks = now, dict(self.counters)
            if not sets and not counters:
                return
            mine = self.changed.setdefault(system, {"sets": [], "counters": []})
            mine["sets"] = sorted(set(mine["sets"]) | set(sets))
            mine["counters"] = sorted(set(mine["counters"]) | set(counters))
            self.save()

    def reset_system(self, system: str, kinds: tuple = ()) -> list[str]:
        """Put back what this one system has changed since the start or the last full reset. Returns the record sets put back."""
        with self.lock:
            mine = self.changed.pop(system, {"sets": [], "counters": []})
            sets = set(mine["sets"])
            if sets:
                fresh = build_all(self.settings.insurer_today)
                for group in sharing_groups(fresh):
                    if sets & group:
                        sets |= group
                for name in sets:
                    self.data[name] = fresh[name]
                    self._marks[name] = digest(fresh[name])
            for key in mine["counters"]:
                self.counters.pop(key, None)
                self._counter_marks.pop(key, None)
            for kind in kinds:
                self.simulated.pop(kind, None)
            for other in self.changed.values():  # what another system changed in the same record sets is gone as well
                other["sets"] = [name for name in other["sets"] if name not in sets]
                other["counters"] = [key for key in other["counters"] if key not in mine["counters"]]
            self.changed = {name: rec for name, rec in self.changed.items() if rec["sets"] or rec["counters"]}
            self.calls = [c for c in self.calls if c.get("system") != system]
            self.save()
            return sorted(sets)

    # ----- helpers used by the systems
    def next_number(self, key: str, start: int) -> int:
        with self.lock:
            n = self.counters.get(key, start)
            self.counters[key] = n + 1
            return n

    def next_free(self, key: str, start: int, taken, make) -> str:
        """The next id that is not in use: a number the starting data already holds is skipped, never overwritten."""
        with self.lock:
            while True:
                ident = make(self.next_number(key, start))
                if ident not in taken:
                    return ident

    def add_draft(self, item: dict, field: str, payload: dict, drafted_by: str) -> dict:
        with self.lock:
            versions = item.setdefault(field, [])
            version = {"version": len(versions) + 1, "drafted_by": drafted_by or "agent",
                       "drafted_at": now_iso(), **copy.deepcopy(payload)}
            versions.append(version)
            self.save()
            return version

    # ----- subscriptions (memory only, never saved)
    def add_subscription(self, kind: str, url: str, header: str, secret: str) -> dict:
        with self.lock:
            sub = {"subscription_id": f"SUB-{uuid.uuid4().hex[:8]}", "event_kind": kind or "*", "url": url,
                   "header_name": header, "secret_value": secret}
            self.subscriptions.append(sub)
            return sub

    # ----- what differs from the starting data, for a tester that marks a run by the records and not by the reply
    def changes(self, values: bool = False, since_mark: bool = False) -> dict:
        """Every record set that differs from the starting data, or from the mark, with the records added, removed and changed."""
        with self.lock:
            fresh = self.run_mark["data"] if since_mark else build_all(self.settings.insurer_today)
            out = {}
            for name in sorted(set(fresh) | set(self.data)):
                was, now = fresh.get(name, _ABSENT), self.data.get(name, _ABSENT)
                if was is _ABSENT:
                    was = type(now)() if isinstance(now, (dict, list)) else None
                if now is _ABSENT:
                    now = type(was)() if isinstance(was, (dict, list)) else None
                if digest(was) == digest(now):
                    continue
                found = differences(plain(was), plain(now), values)
                if found["added"] or found["removed"] or found["changed"]:
                    out[name] = found
            return out

    # ----- the calls made, and a mark to compare from
    CALLS_KEPT = 5000  # the oldest calls are dropped past this, and counted

    def note_call(self, call: dict) -> None:
        """Note one operation called, through the API or through MCP."""
        with self.lock:
            self.calls_made += 1
            self.calls.append({"n": self.calls_made, "at": now_iso(), **call})
            extra = len(self.calls) - self.CALLS_KEPT
            if extra > 0:
                del self.calls[:extra]
                self.calls_dropped += extra

    def set_mark(self) -> dict:
        """Keep a copy of the records as they are now, so the changes and the calls can be read from this point."""
        with self.lock:
            self.run_mark = {"set_at": now_iso(), "after_call": self.calls_made, "data": plain(self.data),
                             "arrivals": dict(self.simulated)}
            self.save()
            return {k: v for k, v in self.run_mark.items() if k != "data"}

    def counts(self) -> dict:
        d = self.data
        return {
            "policies": len(d["policies"]),
            "policies_in_force": sum(1 for p in d["policies"].values() if p["status"] == "in_force"),
            "wordings": len(d["wordings"]),
            "new_loss_reports": sum(1 for r in d["loss_reports"].values() if r["status"] == "new"),
            "claims": len(d["claims"]),
            "new_claims": sum(1 for c in d["claims"].values() if c["status"] == "new"),
            "claims_in_assessment": sum(1 for c in d["claims"].values() if c["status"] == "in_assessment"),
            "claims_decided": sum(1 for c in d["claims"].values() if c["status"] == "decided"),
            "health_members": len(d["health_members"]),
            "pre_authorisation_requests_received": sum(1 for r in d["pre_authorisations"].values() if r["status"] == "received"),
            "medical_claims_held": sum(1 for c in d["medical_claims"].values() if c["status"] == "held"),
            "provider_invoices_received": sum(1 for i in d["provider_invoices"].values() if i["status"] == "received"),
            "underwriting_submissions_received": sum(1 for s in d["uw_submissions"].values() if s["status"] == "received"),
            "underwriting_referrals_to_draft": len(d["uw_referrals"]),
            "renewals_due_for_review": sum(1 for r in d["uw_renewals"].values() if renewal_is_due(r, d)),
            "closed_claims_in_the_leakage_review": len(d["leakage_claims"]),
            "claims_waiting_for_the_fraud_check": sum(1 for c in d["investigation_claims"].values() if c["status"] == "new"),
            "claims_referred_to_investigations": sum(1 for c in d["investigation_claims"].values() if c["status"] == "flagged"),
            "change_requests_received": sum(1 for c in d["sv_change_requests"].values() if c["status"] == "received"),
            "certificate_requests_received": sum(1 for c in d["sv_certificate_requests"].values() if c["status"] == "received"),
            "broker_call_back_requests_saved": sum(len(b["call_back_requests"]) for b in d["sv_brokers"].values()),
            "complaints_new": sum(1 for c in d["cd_complaints"].values() if c["status"] == "new"),
            "regulatory_publications_new": sum(1 for p in d["cd_publications"].values() if p["status"] == "new"),
            "disputed_claims_to_be_sorted": len(d["cd_disputes"]),
            "bordereaux_received": sum(1 for b in d["ri_bordereaux"].values() if b["status"] == "received"),
            "paid_claims_for_treaty_recovery": len(d["ri_claims"]),
            "partners_to_review": len(d["ri_partners"]),
            "product_changes_proposed": sum(1 for c in d["pf_change_requests"].values() if c["status"] == "proposed"),
            "portfolio_questions_saved_for_a_person": len(d["pf_questions"]),
            "policy_transactions": len(d["policy_transactions"]),
            "billing_accounts": len(d["bl_accounts"]),
            "delinquencies_open": sum(1 for q in d["bl_delinquencies"].values() if q["status"] == "open"),
            "payments_returned": sum(1 for p in d["bl_payments"].values() if p["status"] == "returned"),
            "refunds_approved": len(d["bl_disbursements"]),
        }
