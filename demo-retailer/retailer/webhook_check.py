"""Decides whether the service may send an event to an address.

A subscription is an address this service will POST to. Without a check, anyone who holds the key
could point it at an address inside the cluster. The rules:

- The address is http or https, names a host, and carries no user name or password.
- If a list of allowed hosts is set, the host must be on it. Nothing else is sent to.
- With no list, on a laptop any host will do.
- With no list, on a cluster the address must be https and the host must be a public one: not
  localhost, not a bare name, not a cluster-internal name, and not an address in a private,
  loopback or link-local range.

This file is the same in the simulated bank, the simulated insurer and the simulated retailer.
"""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlsplit

INTERNAL_ENDINGS = (".local", ".internal", ".svc", ".localhost", ".lan", ".home", ".corp")


def _is_public_address(text: str) -> bool:
    try:
        return ipaddress.ip_address(text).is_global
    except ValueError:
        return False


def refuse_reason(url: str, allowed_hosts: list[str], on_cluster: bool, resolve: bool = False) -> str:
    """The reason the address is refused, in a sentence. An empty string means it may be used."""
    try:
        parts = urlsplit(url or "")
        host = (parts.hostname or "").lower().rstrip(".")
    except ValueError:
        return "The address is not a valid URL."
    if parts.scheme not in ("http", "https"):
        return "The address must start with https:// or http://."
    if not host:
        return "The address names no host."
    if parts.username or parts.password:
        return "The address must not carry a user name or a password."
    if allowed_hosts:
        if host in allowed_hosts:
            return ""
        return f"The host {host} is not on the list of allowed webhook hosts."
    if not on_cluster:
        return ""
    if parts.scheme != "https":
        return "On a cluster the address must start with https://, or its host must be on the list of allowed webhook hosts."
    internal = "This service does not send to an address inside the cluster or on a private network, unless its host is on the list of allowed webhook hosts."
    try:
        ipaddress.ip_address(host)
        is_literal = True
    except ValueError:
        is_literal = False
    if is_literal:
        return "" if _is_public_address(host) else internal
    if host == "localhost" or "." not in host or host.endswith(INTERNAL_ENDINGS):
        return internal
    if resolve:
        try:
            found = {info[4][0] for info in socket.getaddrinfo(host, None)}
        except OSError:
            return ""  # the send itself will fail and say why
        if any(not _is_public_address(a) for a in found):
            return internal
    return ""
