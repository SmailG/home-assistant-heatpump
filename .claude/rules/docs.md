# Writing the project's documents

Loads every session (no `paths`): docs are written with shell heredocs and scripts, which do not trigger a path-scoped rule (code.claude.com/docs/en/memory § Path-specific rules: only Read, Write, Edit or a single-file `cat`/`head` loads one).

- **Reference docs state what is true now; corrections replace the wrong text.** The reference docs are `docs/heatpump_manuals_and_parameters.md`,
  the tracker `docs/heatpump_potential_optimisations.md`, the plan `docs/heatpump_configuration_plan_2026-12-04.md` and `CLAUDE.md`. Facts about how the pump behaves live in the reference doc, instructions live in
  `.claude/rules/`, and `CLAUDE.md` only routes to them.
- **The findings log `docs/heatpump_findings_2026-12-04_cycling.md` is append-only and timestamped;** a test gets its predictions written
  before the data.
- **Mark each claim's evidence in the reference doc:** ✔ confirmed (a change test or the app label), ≈ by matching defaults, ? guess.
- **Items that need someone at the pump go in the reference doc's `## Open` section;** open work goes in the tracker, never in the findings log.
- **Every document lives in `docs/`, in the repo only** (reference doc, findings log, plans, design docs, tracker, timeline, manuals, photos
  `heatpump_nameplate_*.jpg`, `heatpump_factory_params_app_*.png`); `config/` holds only what Home Assistant reads (owner, 2026-12-09). Open
  items are listed in `TODO.md` at the root with a link to where each is tracked; the tracker holds the detail.
- **Write order:** findings entry, then the state lines in `CLAUDE.md`, then the reference or design doc and `TODO.md`, then commit. Documents
  are not deployed; only `config/` files are (`.claude/rules/odroid-sync-deploy.md`).
- **After any recompute, grep the reference docs and the tracker for the old figure.** A rule withdrawn is withdrawn everywhere in the same
  commit.
- **Numbers go in tables, not sentences.** No em-dashes in new prose. Name a parameter by its full name with the code in brackets in prose.

What triggered this: `docs/heatpump_findings_2026-12-04_cycling.md` entry 2026-12-07 18:20 (figures stated, then corrected).
