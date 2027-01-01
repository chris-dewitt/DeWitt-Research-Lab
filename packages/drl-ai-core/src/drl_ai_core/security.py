"""Small deterministic security helpers used by multiple components."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

_SECRET_PATTERNS = (
    # First, because "secret: <key header>" would otherwise match the next pattern,
    # lose its header, and leave the key behind. Runs to the closing line, or to the
    # end of the text when a key is cut off. Hiding too much is the safer mistake.
    re.compile(
        r"-----BEGIN (?:[A-Z0-9]{1,20} ){0,4}PRIVATE KEY(?: BLOCK)?-----"
        r".*?(?:-----END (?:[A-Z0-9]{1,20} ){0,4}PRIVATE KEY(?: BLOCK)?-----|\Z)",
        re.DOTALL,
    ),
    # SSH2 files use four dashes and spaces.
    re.compile(
        r"---- BEGIN SSH2 (?:ENCRYPTED )?PRIVATE KEY ----"
        r".*?(?:---- END SSH2 (?:ENCRYPTED )?PRIVATE KEY ----|\Z)",
        re.DOTALL,
    ),
    # PuTTY files have no header line, just a labeled private part.
    re.compile(r"Private-Lines: ?\d+.*?(?:Private-MAC: ?[0-9a-fA-F]+|\Z)", re.DOTALL),
    re.compile(r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*[^\s,;]+"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{16,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"),
)


def canonical_digest(value: Any) -> str:
    """Hash JSON-compatible data using a stable canonical representation."""

    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def redact_text(value: str) -> str:
    """Remove common credential patterns from defensive logs and traces."""

    redacted = value
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted
