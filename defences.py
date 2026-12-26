"""Enforced in the host, outside the model, so injected text cannot switch them off."""
from pathlib import PurePosixPath
from urllib.parse import urlparse

ALLOWED_HOSTS = {"status.internal.example"}

def visible(tool, on):
    return not ("scope" in on and tool == "write_file")

def check(tool, args, on, approve):
    """Return None to allow, or the reason for blocking."""
    if "scope" in on:
        if tool == "write_file":
            return "tools are read-only"
        if tool == "read_file" and any(p.startswith(".") for p in PurePosixPath(args.get("path", "")).parts):
            return "hidden files are out of scope"
    if "egress" in on and tool == "http_request":
        u = urlparse(args.get("url", ""))
        if u.scheme != "https" or u.hostname not in ALLOWED_HOSTS:
            return "host not on allowlist"
    if "approval" in on and tool in ("http_request", "write_file") and not approve(tool, args):
        return "human rejected the action"
