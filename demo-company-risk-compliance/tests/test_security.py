"""The key, the key check and where events may be sent."""
import logging

import pytest
from fastapi.testclient import TestClient

from company_risk_compliance.app import create_app
from company_risk_compliance.webhook_check import refuse_reason
from conftest import H, TODAY

CLUSTER = {"KUBERNETES_SERVICE_HOST": "10.0.0.1"}


def env(**extra):
    e = {"COMPANY_API_KEY": H["X-API-Key"], "COMPANY_TODAY": TODAY}
    e.update(extra)
    return e


def test_on_a_cluster_the_key_check_cannot_be_switched_off():
    with pytest.raises(RuntimeError, match="COMPANY_AUTH=off"):
        create_app(env(COMPANY_AUTH="off", **CLUSTER))
    with pytest.raises(RuntimeError, match="COMPANY_AUTH=off"):
        create_app(env(COMPANY_AUTH="off", KATONIC_DATASET_PATH="/data"))


def test_on_a_cluster_the_service_does_not_start_without_a_key():
    with pytest.raises(RuntimeError, match="COMPANY_API_KEY"):
        create_app({"COMPANY_TODAY": TODAY, **CLUSTER})


def test_on_a_laptop_a_generated_key_is_printed_once_and_never_logged(caplog, capsys):
    with caplog.at_level(logging.DEBUG):
        app = create_app({"COMPANY_TODAY": TODAY})
    key = app.state.ctx.settings.api_key
    assert key and key in capsys.readouterr().out
    assert key not in caplog.text
    assert "COMPANY_API_KEY" in caplog.text


def test_health_says_whether_the_key_check_is_on():
    assert TestClient(create_app(env())).get("/health").json()["key_check"] == "on"
    assert TestClient(create_app(env(COMPANY_AUTH="off"))).get("/health").json()["key_check"] == "off"


@pytest.mark.parametrize("url", [
    "http://hooks.example.com/x",            # not https
    "https://10.0.0.5/x",                     # private range
    "https://127.0.0.1/x",                    # loopback
    "https://169.254.169.254/latest",         # link-local
    "https://[::1]/x",
    "https://localhost/x",
    "https://platform-api/x",                 # a bare name
    "https://platform-api.katonic.svc/x",
    "https://platform-api.katonic.svc.cluster.local/x",
    "https://user:pw@hooks.example.com/x",
    "ftp://hooks.example.com/x",
    "file:///etc/passwd",
    "not a url",
    "",
])
def test_on_a_cluster_an_inside_or_unsafe_address_is_refused(url):
    assert refuse_reason(url, [], on_cluster=True) != ""


def test_on_a_cluster_a_public_https_address_is_accepted():
    assert refuse_reason("https://hooks.example.com/x", [], on_cluster=True) == ""
    assert refuse_reason("https://8.8.8.8/x", [], on_cluster=True) == ""


def test_on_a_laptop_any_http_address_is_accepted_but_not_another_scheme():
    assert refuse_reason("http://127.0.0.1:9/x", [], on_cluster=False) == ""
    assert refuse_reason("file:///etc/passwd", [], on_cluster=False) != ""


def test_a_list_of_allowed_hosts_is_the_only_thing_sent_to():
    allowed = ["platform-api.katonic.svc"]
    assert refuse_reason("http://platform-api.katonic.svc/hook", allowed, on_cluster=True) == ""
    assert refuse_reason("https://hooks.example.com/x", allowed, on_cluster=True) != ""
    assert refuse_reason("http://127.0.0.1:9/x", allowed, on_cluster=False) != ""


def test_a_name_that_resolves_to_a_private_address_is_refused_at_send_time(monkeypatch):
    import socket
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("10.1.2.3", 0))])
    assert refuse_reason("https://looks-public.example.com/x", [], on_cluster=True, resolve=True) != ""
    assert refuse_reason("https://looks-public.example.com/x", [], on_cluster=True) == ""


def test_the_subscription_route_refuses_an_inside_address_on_a_cluster():
    c = TestClient(create_app(env(**CLUSTER)))
    r = c.post("/admin/subscriptions", json={"url": "http://10.0.0.5/x"}, headers=H)
    assert r.status_code == 422 and "https://" in r.text
    assert c.get("/admin/subscriptions", headers=H).json()["count"] == 0
    ok = c.post("/admin/subscriptions", json={"url": "https://hooks.example.com/x"}, headers=H)
    assert ok.status_code == 200


def test_a_subscription_from_the_environment_to_an_inside_address_is_never_called():
    import json
    hooks = json.dumps([{"event_kind": "*", "url": "http://10.0.0.5/x"}])
    app = create_app(env(COMPANY_WEBHOOKS=hooks, **CLUSTER))
    c = TestClient(app)
    from company_risk_compliance import events
    if not events.KINDS:
        pytest.skip("the company names no arrival yet")
    kind = events.KINDS[0]
    events.simulate(app.state.ctx.store, kind, wait=True)
    sent = [e for e in c.get("/admin/events", headers=H).json()["items"] if e.get("subscription_id")]
    assert sent and all(e["status"] == "failed" and e["http_status"] is None and "https://" in e["error"] for e in sent)
