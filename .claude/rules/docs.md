# Writing the project's documents

Loads every session (no `paths`): docs are written with shell heredocs and scripts, which do not trigger a path-scoped rule (code.claude.com/docs/en/memory § Path-specific rules: only Read, Write, Edit or a single-file `cat`/`head` loads one).

- **Reference docs state what is true now; corrections replace the wrong text.** The reference docs are `config/heatpump_manuals_and_parameters.md`,
  the tracker `config/heatpump_potential_optimisations.md`, the plan `config/heatpump_configuration_plan_2026-12-04.md` and `CLAUDE.md`. Facts about how the pump behaves live in the reference doc, instructions live in
  `.claude/rules/`, and `CLAUDE.md` only routes to them.
- **The findings log `config/heatpump_findings_2026-12-04_cycling.md` is append-only and timestamped;** a test gets its predictions written
  before the data.
- **Mark each claim's evidence in the reference doc:** ✔ confirmed (a change test or the app label), ≈ by matching defaults, ? guess.
- **Items that need someone at the pump go in the reference doc's `## Open` section;** open work goes in the tracker, never in the findings log.
- **Screenshots and photos sit next to the reference doc in `config/`** (`heatpump_nameplate_*.jpg` and the `.heic` original,
  `heatpump_factory_params_app_*.png`).
- **Write order:** findings entry, then the state lines in `CLAUDE.md`, then the reference or design doc, then deploy with the md5 check
  (`.claude/rules/odroid-sync-deploy.md`), then commit.
- **After any recompute, grep the reference docs and the tracker for the old figure.** A rule withdrawn is withdrawn everywhere in the same
  commit.
- **Numbers go in tables, not sentences.** No em-dashes in new prose. Name a parameter by its full name with the code in brackets in prose.

What triggered this: `config/heatpump_findings_2026-12-04_cycling.md` entry 2026-12-07 18:20 (figures stated, then corrected).
