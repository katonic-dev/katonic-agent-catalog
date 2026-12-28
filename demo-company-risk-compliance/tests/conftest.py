import socket
import sys
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from company_risk_compliance.app import create_app  # noqa: E402

KEY = "test-key-123"
TODAY = "2026-11-30"
SYSTEMS: list[str] = ["compliance", "risk", "controls", "thirdparty", "audit", "privacy"]  # the built systems, in the order of the app
ALL_SYSTEMS = list(SYSTEMS)
H = {"X-API-Key": KEY}


def make_env(**extra):
    env = {"COMPANY_API_KEY": KEY, "COMPANY_TODAY": TODAY}
    env.update(extra)
    return env


@pytest.fixture()
def app():
    return create_app(make_env())


@pytest.fixture()
def client(app):
    return TestClient(app)


@pytest.fixture()
def store(app):
    return app.state.ctx.store


def long_row(label: str) -> str:
    """Words of a row that open a quoted run thousands of times and close none."""
    return f"{label}: " + " 'a" * 13_000


def took(call, *args, **kwargs) -> float:
    """The time of the processor a call takes, so that other work on the machine does not count."""
    began = time.process_time()
    call(*args, **kwargs)
    return time.process_time() - began


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def live_server():
    """A real server on a free port, for the MCP client tests."""
    app = create_app(make_env())
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(5)
