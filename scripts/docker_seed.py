"""One-time bootstrap for a deliberately empty deployment database."""
import json
import os
from pathlib import Path

import psycopg
from psycopg.conninfo import make_conninfo

from publish import publish_snapshot


def main():
    password_file = Path(os.environ["LST_DB_PASSWORD_FILE"])
    password = password_file.read_text(encoding="utf-8").rstrip("\r\n")
    connection = make_conninfo(
        host=os.environ.get("LST_DB_HOST", "db"),
        port=int(os.environ.get("LST_DB_PORT", "5432")),
        dbname=os.environ.get("LST_DB_NAME", "lst"),
        user=os.environ.get("LST_DB_USER", "lst"),
        password=password,
    )
    snapshot_path = Path(os.environ.get("LST_BOOTSTRAP_SNAPSHOT", "release/snapshot.json")).resolve()
    project_root = Path(os.environ.get("LST_PROJECT_ROOT", ".")).resolve()
    if not snapshot_path.is_relative_to(project_root) or not snapshot_path.is_file():
        raise ValueError("Bootstrap snapshot must be an existing file inside the mounted project")
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    release_id = publish_snapshot(snapshot, connection=connection, initialize=True, seed_only=True)
    print(json.dumps({"bootstrap": "complete", "release_id": release_id, "activated_only_if_database_was_empty": True}))


if __name__ == "__main__":
    main()
