from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from safe_diagnostics import safe_diagnostic


def test_redacts_oauth_tokens_secrets_and_authorization_headers():
    raw = (
        'refresh_token="refresh-secret" access_token=access-secret '
        'client_secret: client-secret password=pw-secret '
        'Authorization: Bearer header-secret '
        'https://example.test/?key=query-secret&code=code-secret&oauth_token=oauth-secret '
        'ya29.google-secret-token 1//google-refresh-secret-1234567890 '
        '-----BEGIN PRIVATE KEY-----\nprivate-key-secret\n-----END PRIVATE KEY-----'
    )
    result = safe_diagnostic(raw)
    for secret in (
        "refresh-secret", "access-secret", "client-secret", "pw-secret",
        "header-secret", "query-secret", "code-secret", "oauth-secret",
        "ya29.google-secret-token", "google-refresh-secret-1234567890", "private-key-secret",
    ):
        assert secret not in result
    assert "[REDACTED]" in result
    assert "[REDACTED_GOOGLE_TOKEN]" in result


def test_limits_output_to_tail_and_preserves_final_exception():
    value = "x" * 3000 + "\nPermissionError: credentials unavailable"
    result = safe_diagnostic(value, limit=256)
    assert len(result) <= 256
    assert result.endswith("PermissionError: credentials unavailable")
    assert "x" * 1000 not in result
