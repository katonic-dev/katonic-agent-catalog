import socket
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlencode

import pytest
import uvicorn
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from japan_company.app import create_app  # noqa: E402
from japan_company.systems import discovered  # noqa: E402

KEY = "test-key-123"
TODAY = "2026-11-30"
SYSTEMS: list[str] = [m.KEY for m in discovered()]  # every system of systems/, in the order of their ORDER
ALL_SYSTEMS = list(SYSTEMS)
H = {"X-API-Key": KEY}


def make_env(**extra):
    env = {"JAPAN_API_KEY": KEY, "JAPAN_TODAY": TODAY}
    env.update(extra)
    return env


def each(items, what):
    """The parameters of a test that runs once for each of items. With none, one run that is skipped and says why, so
    the test is listed and starts to check the moment the first item is there."""
    items = list(items)
    return items or [pytest.param(None, marks=pytest.mark.skip(reason=f"there is no {what}"))]


def sample_read(client, system):
    """The read every system names as its SAMPLE_READ, as a path to GET: (path, the id it reads, the operation)."""
    module = next(m for m in discovered() if m.KEY == system)
    operation, args, _, _ = module.SAMPLE_READ
    doc = client.get(f"/{system}/openapi.json").json()
    path = next(p for p, item in doc["paths"].items() for op in item.values() if op.get("operationId") == operation)
    query = {}
    for name, value in args.items():
        if "{" + name + "}" in path:
            path = path.replace("{" + name + "}", str(value))
        else:
            query[name] = value
    ident = next(str(v) for v in args.values())
    return f"/{system}{path}" + (f"?{urlencode(query)}" if query else ""), ident, operation


@pytest.fixture()
def app():
    return create_app(make_env())


@pytest.fixture()
def client(app):
    return TestClient(app)


@pytest.fixture()
def store(app):
    return app.state.ctx.store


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
