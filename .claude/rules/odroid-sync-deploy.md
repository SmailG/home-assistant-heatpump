# Odroid sync and deploy

Loads every session (no `paths`): files are edited and copied with shell commands, which do not trigger a path-scoped rule (code.claude.com/docs/en/memory § Path-specific rules), and a missed deploy is lost: the sync mirrors `config/` with `--delete`.

- **The Odroid is what runs; the repo follows it.** Start with `tools/sync_from_odroid.sh` and commit whatever it shows. Edit in the repo, push
  the file to the Odroid, verify there, then commit.
- **Deploy every edited or NEW file before the next sync:** `scp config/<file> odroid:/srv/nvme/docker-apps/homeassistant/config/<file>`. The
  sync mirrors `config/` with `--delete`, so a new repo file not yet on the Odroid is removed.
- **Verify each deploy** by comparing `md5 -q <file>` locally with `md5sum` on the Odroid.
- **Never copy `secrets.yaml` or `.storage/` into the repo:** `.gitignore` alone does not stop rsync, which is why the script carries its own
  exclude list.
- **A Python or `configuration.yaml` change** is applied by the config check, then `docker restart homeassistant`; expect "attached to tuya MQ"
  in the log 20-60 s after start (commands: `CLAUDE.md` § Commands).
- **Card or dashboard edits under `config/www/hp-compare/` need no restart:** bump `?v=N` on the resource URL in `configuration.yaml` and call
  `lovelace.reload_resources`. `/local` is cached for 31 days and every card module imports the others with that same `?v=`.
- **Rollback is git:** commit the synced state before editing. Older `.bak-YYYYMMDD` copies and `backup-pw_heatpump-20261203/` stay on the
  Odroid only.

What triggered this: `config/heatpump_tuya_device_and_hosting.md` (hosting and rollback copies); `tools/sync_from_odroid.sh` (the exclude list).
