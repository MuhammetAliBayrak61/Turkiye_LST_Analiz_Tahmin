"""Reset the local Airflow SimpleAuthManager admin password without echoing it."""

from __future__ import annotations

import getpass
import json
import os
from pathlib import Path
import sys
import tempfile

from airflow.configuration import conf


def _configured_usernames() -> set[str]:
    raw = conf.get("core", "simple_auth_manager_users")
    return {item.strip().split(":", 1)[0] for item in raw.split(",") if item.strip()}


def _password_path() -> Path:
    airflow_home = Path(os.environ.get("AIRFLOW_HOME", "/opt/airflow")).resolve()
    configured = conf.get("core", "simple_auth_manager_passwords_file", fallback=None)
    path = Path(configured) if configured else airflow_home / "simple_auth_manager_passwords.json.generated"
    if not path.is_absolute():
        path = airflow_home / path
    path = path.resolve()
    if not path.is_relative_to(airflow_home):
        raise RuntimeError("Configured password file is outside AIRFLOW_HOME; no change made")
    return path


def main() -> int:
    username = "admin"
    if username not in _configured_usernames():
        print("The configured SimpleAuthManager users do not include 'admin'; no change made.")
        return 2

    path = _password_path()
    if path.exists():
        try:
            passwords = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            print("The Airflow password file could not be read safely; no change made.")
            return 2
        if not isinstance(passwords, dict) or any(not isinstance(value, str) for value in passwords.values()):
            print("The Airflow password file has an unexpected format; no change made.")
            return 2
    else:
        passwords = {}

    first = getpass.getpass("Set a new Airflow admin password (input hidden): ")
    second = getpass.getpass("Repeat the new password (input hidden): ")
    if first != second:
        print("Passwords did not match; no change made.")
        return 2
    if len(first) < 16:
        print("Use at least 16 characters; no change made.")
        return 2

    passwords[username] = first
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".airflow-password-", suffix=".tmp", dir=path.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(passwords, handle, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        os.chmod(path, 0o600)
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            os.unlink(temporary)
        except OSError:
            pass
        print("The password update failed; the password value was not displayed.")
        return 2

    print("Airflow admin password updated. Password value was not displayed.")
    print("Restart only the Airflow service to load the new credential.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
