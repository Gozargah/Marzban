"""Opt-in native SMProxy response metadata; user quota/HWID headers stay authoritative."""
import base64
import json
from pathlib import Path

_ALLOWED = frozenset(json.loads(Path(__file__).with_name("smproxy-headers.json").read_text()))
_TEXT = frozenset(("s-appearance", "s-actions", "s-layout", "s-fonts", "s-settings", "profile-title", "s-title",
                   "profile-description", "announce", "banner-text", "banner-button-text", "s-sitename",
                   "sub-info-text", "sub-info-button-text", "sub-expire-button-text", "subscription-name"))


def parse_smproxy_headers(raw: str) -> dict:
    """Validate operator configuration once at startup, rather than failing user responses."""
    if len(raw.encode("utf-8")) > 65536:
        raise ValueError("SMProxy metadata exceeds 64 KiB")
    values = json.loads(raw)
    if not isinstance(values, dict) or len(values) > 64:
        raise ValueError("SMProxy metadata must be an object with at most 64 headers")
    headers = {}
    for key, value in values.items():
        name = key.strip().lower()
        if name not in _ALLOWED or name in headers or not isinstance(value, str):
            raise ValueError("Invalid, duplicate or reserved SMProxy header")
        if len(value.encode("utf-8")) > 8192:
            raise ValueError("SMProxy header exceeds 8192 bytes")
        if name in _TEXT and not value.startswith("base64:") and any(ord(c) > 126 or c in "\r\n" for c in value):
            value = "base64:" + base64.b64encode(value.encode("utf-8")).decode("ascii")
        if any(ord(c) < 32 or ord(c) > 126 or ord(c) == 127 for c in value):
            raise ValueError("Invalid SMProxy header value")
        headers[name] = value
    return headers


def smproxy_response_headers(headers: dict, user_agent: str, configured: dict) -> dict:
    """Apply native overrides only to SMProxy, preserving absent and explicit empty values."""
    if not user_agent.lower().startswith("smproxy/"):
        return headers
    return {**headers, **configured}
