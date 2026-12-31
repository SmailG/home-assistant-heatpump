# Odroid sync and deploy

Loads every session (no `paths`): files are edited and copied with shell commands, which do not trigger a path-scoped rule (code.claude.com/docs/en/memory § Path-specific rules), and a missed deploy is lost: the sync mirrors `config/` with `--delete`.

- **The Odroid is what runs; the repo follows it.** Start with `tools/sync_from_odroid.sh` and commit whatever it shows. Edit in the repo, push
  the file to the Odroid, verify there, then commit.
- **Documents are never deployed: `docs/` lives in the repo only** (owner, 2026-12-09); the sync excludes `heatpump_*` and `powerworld_*` at the source so an old copy on the Odroid cannot come back.
- **Deploy every edited or NEW `config/` file before the next sync, with `bash tools/hp_deploy.sh config [FILE...]`** (12-26). The sync mirrors `config/` with
  `--delete`, so a new repo file not yet on the Odroid is removed. The command refuses to overwrite a live change this branch does not contain, runs HA's
  config check on a copy before anything is replaced, keeps a backup, reads the files back, restarts when needed and reads the log and the automations.
  A file git does not track stops it: `git add` it, or name the files to deploy.
- **Code goes to the Odroid or to `main` only as an independent reviewer read it** (owner 12-31 06:25 "Review any code changes before pushing", findings 12-31
  06:42; the same on 12-26 and 12-29). Lines added after the review are reviewed too, or shown not to change what runs (12-31: tests and text only, the syntax
  trees of `api.py` equal without docstrings).
- **Pushing needs no question any more** (owner 12-31 14:03): documents are pushed when committed, code once its independent review has passed. A pump write still needs its own go
  each time, and a deploy or restart of Home Assistant is still asked for.
- **Never copy `secrets.yaml` or `.storage/` into the repo:** `.gitignore` alone does not stop rsync, which is why the script carries its own
  exclude list.
- **No restart from 3 min before to 2 min after the hour and half past:** the heating rule and the tariff meters run then, and a missed run is not made up. The command refuses it.
- **Card or dashboard edits under `config/www/hp-compare/` need no restart by themselves:** bump `?v=N` on the resource URL in `configuration.yaml`;
  `hp_deploy.sh config` restarts for that file, which loads it. `/local` is cached for 31 days and every card module imports the others with that same `?v=`.
- **Rollback:** `bash tools/hp_deploy.sh rollback <STAMP>` puts back what a deploy replaced; for the rest, git. Older `.bak-YYYYMMDD` copies and `backup-pw_heatpump-20261203/` stay on the
  Odroid only.

What triggered this: `docs/heatpump_tuya_device_and_hosting.md` (hosting and rollback copies); `tools/sync_from_odroid.sh` (the exclude list).

- **The installed `home-assistant-best-practices` skill (homeassistant-ai/skills, pinned in `skills-lock.json`) guides Home Assistant config
  choices; this rule decides the deploy path.** Where the skill says to edit through the UI or the File editor app, edit the file in the repo
  and deploy it as above. Its backup, restore and registry-removal steps are owner decisions here.
