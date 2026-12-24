# Internet deployment template

## v8 local staging

The v8 staging compose overlay enables Airflow at 06:00 UTC after the successful manual rehearsal. On Windows, start the isolated stack with `./deploy/start-v8-staging.ps1`. It checks the existing local Earth Engine credential directory, database test password and external staging API secret. The DAG reads public MODIS STAC metadata and prepares a candidate. The internet facing profile and production connection remain inactive. See [the v8 evidence report](../docs/V8_OPERASYON_2026_12_13.md).

## Production API reader

The public compose template expects a separate API Docker Secret. Before production setup, inspect effective grants for the actual database owner and PUBLIC role. Take and verify a backup. Connect `psql` as an approved database owner to the intended `lst` database and run `deploy/provision-api-reader.sql`. Its `\\password` prompt hides the new secret. Provision a separate secret file outside the repository and restrict its filesystem ACL before setting `LST_API_DB_PASSWORD_FILE`. Never reuse the staging password. v8 made no production database changes.

This directory contains prepared configuration only. The internet-facing Caddy profile, the Airflow automation profile, and the bootstrap seed were not started. Production scheduling, candidate activation, and public exposure remain explicit operator actions.

## Network and secrets

- Only Caddy publishes ports 80 and 443. The API and PostGIS have no host ports. Airflow is bound to loopback port 8082 for local or SSH-tunnel administration and does not share a network with the database.
- PostGIS and the API use a Docker secret file. Keep `LST_POSTGRES_PASSWORD_FILE` outside the repository. The app reads it at startup; connection strings and passwords are not written to the update status file.
- Airflow uses a fresh `province-v2` scene-cache namespace. Its scene directory and content hashes are committed atomically, so prior cache formats remain intact and a task can safely reuse a completed source period after restart.
- Set `LST_STATUS_DIR` and `LST_BACKUP_DIR` to absolute directories outside the checkout. Airflow writes the small status ledger; the API mounts it read-only. Backups are stored on the host directory mounted only into PostGIS.
- Set `LST_DOMAIN` to a DNS name that already resolves to the host. Caddy obtains and renews HTTPS certificates when its `public` profile is deliberately started and ports 80/443 are reachable.
- The API container runs as UID 10001, has a read-only root filesystem, drops Linux capabilities, and cannot write into the status directory. The database remains private on an internal Docker network.

## Bootstrap and start

Create the password and status directories outside Git, write a strong database password to the secret file, and prepare the environment values above in a protected local environment file. Do not put secret values in this repository or share them in chat.

Review `release/snapshot.json` and the target database before the one-time `bootstrap` profile. On a new empty database, that profile creates the first active release. Its `seed_only` guard returns the existing active release if one is already present. Obtain the normal production approval before running bootstrap against a production database.

After approved bootstrap, `docker compose -f deploy/compose.internet.example.yaml --profile public up -d app caddy` exposes the application through HTTPS. The database remains private. This command has not been run as part of this work.

## Scheduled updates

Airflow is an optional, private `automation` profile. Its DAG creates a versioned candidate, checks source/data coverage, evaluates frozen models on new observations, and prepares a candidate snapshot. It does not train models, connect to PostGIS, or move the active release pointer. `LST_AIRFLOW_SCHEDULE` is blank by default, which keeps the DAG manual-only. Set a reviewed schedule only after the owner approves it; no schedule is enabled here.

Candidate activation is a separate operation. Review its source and model hashes, latest-period coverage, evaluation, and candidate manifest before invoking the existing publication workflow. The API distinguishes the active release from a prepared candidate.

## Backups

With the production compose stack deliberately running, set `LST_BACKUP_DIR` to the mounted host backup directory and run:

```powershell
pwsh -File deploy/backup.ps1
```

The script writes a timestamped custom-format `pg_dump` to a partial name, checks that it is nonempty, then renames it to its final name without replacing an existing backup. It does not prune older backups. Before public launch, configure encrypted off-host copies and rehearse restoring a dump into a separate disposable PostGIS volume; neither operation was performed here.

## Local integration test

`compose.platform-test.yaml` is an isolated stack with its own named database volume and loopback-only port 5275. It mounts only the v6 status evidence read-only into the API. Use a disposable test password file and `LST_TEST_DB_PASSWORD_FILE`; do not point it at a production database or secret.
