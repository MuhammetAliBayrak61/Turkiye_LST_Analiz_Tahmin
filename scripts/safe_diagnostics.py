"""Bounded, secret-redacted subprocess diagnostics for staging tasks."""
from __future__ import annotations

import re


_ASSIGNMENT_SECRET = re.compile(
    r"(?i)([\"']?(?:access[_-]?token|refresh[_-]?token|client[_-]?secret|"
    r"password|passwd|credential|private[_-]?key|api[_-]?key)[\"']?\s*[:=]\s*[\"']?)"
    r"([^\"'\s,;}]+)"
)
_AUTH_HEADER = re.compile(r"(?i)(authorization\s*[:=]\s*(?:bearer|basic)\s+)[^\s,;]+")
_URL_SECRET = re.compile(
    r"(?i)([?&](?:token|key|code|signature|sig|access_token|refresh_token|oauth_token|oauth_verifier)=)[^&\s]+"
)
_GOOGLE_TOKEN = re.compile(r"\bya29\.[A-Za-z0-9._~+/-]+=*")
_GOOGLE_REFRESH_TOKEN = re.compile(r"\b1//[A-Za-z0-9._~-]{20,}")
_PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----[\s\S]*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
)
_ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def safe_diagnostic(*parts: str | None, limit: int = 2400) -> str:
    """Join, redact, and tail-limit subprocess output before it enters task logs."""
    if not isinstance(limit, int) or limit < 128:
        raise ValueError("Diagnostic limit must be an integer of at least 128 characters")
    value = "\n".join(part.strip() for part in parts if isinstance(part, str) and part.strip())
    value = _ANSI.sub("", value)
    value = _ASSIGNMENT_SECRET.sub(r"\1[REDACTED]", value)
    value = _AUTH_HEADER.sub(r"\1[REDACTED]", value)
    value = _URL_SECRET.sub(r"\1[REDACTED]", value)
    value = _GOOGLE_TOKEN.sub("[REDACTED_GOOGLE_TOKEN]", value)
    value = _GOOGLE_REFRESH_TOKEN.sub("[REDACTED_GOOGLE_REFRESH_TOKEN]", value)
    value = _PRIVATE_KEY_BLOCK.sub("[REDACTED_PRIVATE_KEY]", value)
    return value[-limit:].strip()
