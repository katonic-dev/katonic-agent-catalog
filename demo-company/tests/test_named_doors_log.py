"""The server's own log and the company's key: one filter on uvicorn.access (company_demo/named/access_log.py).

The test client starts no server, so the filter is tried on records of the shape that uvicorn writes.
"""

import logging
import re
from urllib.parse import quote

import pytest
from uvicorn.logging import AccessFormatter

from company_demo.named.access_log import KeyFilter
from conftest import KEY as USUAL
from conftest import create_app, make_env
from named_key_outside import KEY, SHORT, WITH_COMMA, piece_of

PATH = "/support/zendesk/rest/api/v2/tickets"
KEYS = (KEY, KEY, WITH_COMMA, SHORT, USUAL, "Sk%41ds7Pq9xyz")


def filters():
    return [one for one in logging.getLogger("uvicorn.access").filters if isinstance(one, KeyFilter)]


@pytest.fixture(scope="module", autouse=True)
def services():
    return [create_app(make_env(COMPANY_API_KEY=key)) for key in KEYS]


@pytest.fixture()
def lines():
    """What a handler with uvicorn's own form of a line writes."""
    class Kept(logging.Handler):
        def emit(self, record):
            written.append(self.format(record))

    written, logger, handler = [], logging.getLogger("uvicorn.access"), Kept()
    handler.setFormatter(AccessFormatter('%(client_addr)s - "%(request_line)s" %(status_code)s', use_colors=False))
    level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    yield written
    logger.removeHandler(handler)
    logger.setLevel(level)


def write(address, status=400):
    """As uvicorn's two protocols write it."""
    logging.getLogger("uvicorn.access").info('%s - "%s %s HTTP/%s" %d', "127.0.0.1:5000", "GET", address, "1.1", status)


def test_one_filter_for_every_service_of_the_process(services):
    assert len(services) == len(KEYS) and len(filters()) == 1
    held = filters()[0].keys
    assert set(KEYS) <= set(held) and len(held) == len(set(held))


@pytest.mark.parametrize("key", [KEY, WITH_COMMA, SHORT, USUAL])
def test_the_key_in_an_address_is_written_as_stars(lines, key):
    small = re.sub("%[0-9A-F]{2}", lambda found: found[0].lower(), quote(key, safe=""))
    for held in (key, key.lower(), key.upper(), quote(key), quote(key, safe=""), small):
        for address in (f"{PATH}?api_key={held}", f"{PATH}/{held}", f"{PATH}/{held}?user={held}&a=b"):
            write(address)
            assert lines[-1] == f'127.0.0.1:5000 - "GET {address.replace(held, "***")} HTTP/1.1" 400 Bad Request'
            assert not piece_of(key, lines[-1])


def test_a_key_with_a_percent_escape(lines):
    for held in ("Sk%41ds7Pq9xyz", "Sk%2541ds7Pq9xyz", "SkAds7Pq9xyz"):  # as pasted, encoded, and decoded
        write(f"{PATH}/{held}")
        assert lines[-1] == f'127.0.0.1:5000 - "GET {PATH}/*** HTTP/1.1" 400 Bad Request'


def test_any_other_line_stays_as_it_is(lines):
    for address in (PATH, f"{PATH}?query=a%20b&page[size]=5", "/"):
        write(address, 200)
        assert lines[-1] == f'127.0.0.1:5000 - "GET {address} HTTP/1.1" 200 OK'
    record = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, f"plain text with {KEY}", None, None)
    assert filters()[0].filter(record) is True and record.getMessage() == "plain text with ***"
