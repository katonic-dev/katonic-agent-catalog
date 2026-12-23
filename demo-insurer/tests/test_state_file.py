"""The state file: what the service writes with DATA_DIR set, and when it reads it at the next start."""
import json

from fastapi.testclient import TestClient

from conftest import H, create_app, make_env
from insurer.store import STATE_FILE

CANCEL = {"reason": "insured_request", "source": "insured", "effective_date": "2026-11-15", "refund_method": "pro_rata",
          "cancelled_by": "Test Clerk"}


def start(folder):
    app = create_app(make_env(DATA_DIR=str(folder)))
    return TestClient(app), app.state.ctx.store


def test_a_change_is_there_at_the_next_start(tmp_path):
    client, store = start(tmp_path)
    assert not (tmp_path / STATE_FILE).exists()                      # nothing is written before something changes
    assert client.post("/policy/policies/POL-2713/cancel", headers=H, json=CANCEL).status_code == 200
    saved = json.loads((tmp_path / STATE_FILE).read_text(encoding="utf-8"))
    assert saved["insurer_today"] == "2026-11-26" and saved["built"] == store.built and len(saved["built"]) == 40
    client, again = start(tmp_path)
    assert again.built == store.built                                # the same starting records, start after start
    assert again.data["policies"]["POL-2713"]["status"] == "cancelled"
    assert client.get("/investigations/claims/CLM-6203", headers=H).json()["policy"]["status"] == "cancelled"


def test_a_file_saved_from_other_starting_records_is_not_read(tmp_path, caplog, monkeypatch):
    """A file an earlier build left, or one saved before a starting record was changed, holds another company: fewer policies,
    other figures. Reading it would give a company that is half one and half the other, so the service starts from its
    own starting records."""
    client, store = start(tmp_path)
    assert client.post("/policy/policies/POL-2713/cancel", headers=H, json=CANCEL).status_code == 200
    path = tmp_path / STATE_FILE
    saved = json.loads(path.read_text(encoding="utf-8"))

    def left_by_another_build(**marker):
        old = json.loads(json.dumps(saved))
        old.pop("built")
        old.update(marker)
        for policy_id in [p for p in old["data"]["policies"] if p.startswith("POL-27")]:   # a company without the thirty
            del old["data"]["policies"][policy_id]
        path.write_text(json.dumps(old), encoding="utf-8")

    for marker in ({}, {"built": "0" * 40}):                         # no figure at all, and the figure of other records
        left_by_another_build(**marker)
        caplog.clear()
        client, fresh = start(tmp_path)
        assert len(fresh.data["policies"]) == 80 and fresh.data["policies"]["POL-2713"]["status"] == "in_force"
        assert client.get("/investigations/claims/CLM-6203", headers=H).status_code == 200
        assert client.get("/investigations/claims/CLM-6203/indicators", headers=H).status_code == 200
        assert "State file ignored" in caplog.text and "other starting records" in caplog.text

    # a starting record changed between two starts: another figure, so the saved file is not read
    path.write_text(json.dumps(saved), encoding="utf-8")
    import insurer.seed_billing as seed_billing
    monkeypatch.setattr(seed_billing, "INSTALMENT_FEE", seed_billing.INSTALMENT_FEE + 1.0)
    caplog.clear()
    client, changed = start(tmp_path)
    assert changed.built != store.built and changed.data["policies"]["POL-2713"]["status"] == "in_force"
    assert "State file ignored" in caplog.text and "other starting records" in caplog.text
    monkeypatch.undo()

    # another insurer date is another company too
    path.write_text(json.dumps(saved), encoding="utf-8")
    app = create_app(make_env(DATA_DIR=str(tmp_path), INSURER_TODAY="2026-11-27"))
    assert app.state.ctx.store.data["policies"]["POL-2713"]["status"] == "in_force"


def test_a_damaged_file_does_not_stop_the_start(tmp_path):
    (tmp_path / STATE_FILE).write_text("{ not json", encoding="utf-8")
    client, store = start(tmp_path)
    assert len(store.data["policies"]) == 80 and client.get("/policy/policies/POL-2713", headers=H).status_code == 200
