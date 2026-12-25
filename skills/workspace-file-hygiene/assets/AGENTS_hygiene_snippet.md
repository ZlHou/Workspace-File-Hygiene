## File Placement & Hygiene Rules (Always Active)

Before creating any new file, check the existing tree and follow these hard rules:

- **Three-layer isolation (explicit paths, no system temp dirs):**
  - Temp layer: `.agent_tmp/` (or `$AGENT_TMP_DIR`, gitignored, 7-day retention)
  - Output layer: `output/` or `artifacts/` (or `$AGENT_OUTPUT_DIR`, one folder per task, write-once, **never** `.log`/`.tmp`/`.bak`)
  - Archive layer: `archive/` (long-term only)
- **No pure numeric, `tmpclaude-*`, copy, versioned, or draft filenames:** Never create `1.py`, `2.md`, `3_model.py`, `report(1).md`, `tmpclaude-*`, `*_1.*`, `*_v2.*`, `*_final.*`, `*_copy.*`, `*_old.*`, `*_new.*`, or `*_wip.*`. Check existence before writing (do not silently overwrite). Allowed: `YYYYMMDD_project_type` reports, zero-padded `NN_topic.md` in `docs/`, and exempt dirs (`migrations/`, `alembic/`, `docs/adr/`, `patches/`).
- **Strict root allowlist:** Keep only `README.md`, `CHANGELOG.md`, `AGENTS.md`, `CLAUDE.md`, `LICENSE`, and standard build/config files at root. Never dump `plan.md`, `todo.md`, or `final_report.md` at root.
- **Two-level, cohesion-first placement (customize to this repo):**
  - `src/<domain>/`: replace with actual domains
  - `tests/<domain>/`: mirrors `src/`
  - `scripts/<purpose>/`: reusable tooling only
  - `docs/<topic>/`: `architecture/`, `api/`, `guides/`, `reports/`
  - >7 peer files or code + `.md` + `.json` co-located in one module is normal.
- **Safe cleanup:** Default to DryRun; rename deletions to `_trash_<YYYYMMDD>` first; never auto-delete git-tracked files or configs.
- **Verify before finishing:** Run `python skills/workspace-file-hygiene/scripts/check_file_hygiene.py` (adjust path if installed under `.agents/skills/` or `~/.claude/skills/`; add `--json` for structured output, `--staged` in Git `pre-commit`, `--strict-flat` to enable `docs-flat` and block low-cohesion sprawl, or `--strict-all` to block all warnings).
