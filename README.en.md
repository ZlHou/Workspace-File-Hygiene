<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/ZlHou/Workspace-File-Hygiene@main/skills/workspace-file-hygiene/assets/icon-readme.png" alt="Workspace File Hygiene icon" width="128" height="128" />
</p>

<p align="center">
  <a href="README.md">中文</a> | English
</p>

# Workspace File Hygiene (v3.2.4)

A **filesystem-first** workspace and documentation hygiene plugin / Agent Skill for AI-assisted coding (works with or without Git). It covers the prompt layer (nested `AGENTS.md` rules), verification layer (`pre-commit` / `--json` CI gates), and enforcement layer (3-hook setup guide). It blocks pure-numeric names (`1.py`, `2.md`), `tmpclaude-*`, leading/trailing sequence numbers, duplicate copies (`report(1).md`), temporary files, polluted output layers, root-level stray files, and excessive nesting depth, while reporting structured warnings for empty directories, duplicate file content, and low-cohesion folders.

**Compatible with**: DeepSeek Harness (**DSH**), **Claude Code**, **Codex**, **Antigravity (`agy`)**, and **OpenCode** (plus guidance for GitHub Copilot and Cursor rules).

## Repository Layout

```text
workspace-file-hygiene/
├── .claude-plugin/
│   └── plugin.json                        # Claude Code & DSH Marketplace manifest (v3.2.4)
├── package.json                           # DSH npm bundle manifest (dsh.bundle.patch)
├── cordis.patch.yml                       # DSH Cordis insert patch layer
├── lib/
│   └── index.js                           # Zero-dependency ESM Cordis plugin entry
├── scripts/
│   └── test_dsh_compat.mjs                # Multi-version DSH compatibility test runner
├── skills/
│   └── workspace-file-hygiene/
│       ├── SKILL.md                       # Cross-host Agent Skill instructions (v3.2.2)
│       ├── scripts/
│       │   └── check_file_hygiene.py      # Zero-dependency filesystem-first checker (v3.2.2)
│       └── assets/
│           ├── AGENTS_hygiene_snippet.md  # Project-level persistent rule snippet
│           ├── icon-readme.png            # 256×256 lightweight icon (~33 KiB, used by npm/DSH metadata & README)
│           └── icon.png                   # 1024×1024 high-res master icon
├── README.md
├── README.en.md
└── LICENSE
```

## Installation

- **DSH (npm bundle plugin, recommended)**: `dsh plugin add workspace-file-hygiene` (or target a profile: `dsh plugin --profile <name> add workspace-file-hygiene`). Local tarball install: `dsh plugin add ./workspace-file-hygiene-3.2.4.tgz`.
- **DSH (Plugin UI)**: Plugins → Add plugin, and paste the repository URL or local path (recognizes `.claude-plugin/plugin.json`, `package.json`, and `skills/`).
- **DSH / Codex / Antigravity (`agy`) (Skill)**: copy into `<project>/.agents/skills/workspace-file-hygiene` to share across all three tools.
- **Claude Code**: `claude --plugin-dir ./workspace-file-hygiene` or copy into `~/.claude/skills/workspace-file-hygiene`.
- **OpenCode**: copy into `.opencode/skills/workspace-file-hygiene` or `~/.config/opencode/skills/workspace-file-hygiene`.

## Publishing to npm & DSH Compatibility Testing

This repository uses GitHub Actions **npm Trusted Publishing (OIDC + Provenance)** ([.github/workflows/publish.yml](.github/workflows/publish.yml)). Creating a new GitHub Release (e.g. `v3.2.4`) automatically publishes to npm.

```bash
# Pack locally and inspect tarball contents
npm pack

# Manual publish (if ever needed)
npm login
npm publish --access public

# Run representative DSH compatibility matrix (install -> plugin add -> --dump-config -> SkillRegistry mount/dispose)
node scripts/test_dsh_compat.mjs

# Sweep every @deepseek-ai/dsh version published on npm
node scripts/test_dsh_compat.mjs --all
```

### Verified DSH Compatibility Matrix (Node `v22.23.5`, all 57 published versions)

Running `node scripts/test_dsh_compat.mjs --all` across all **57 versions** (`0.0.1-rc.1` – `0.4.0-alpha.1`) on npm:
- **53 / 57 passed completely** (`install`, `dsh plugin add`, `--dump-config`, and `SkillRegistry` mount/get/dispose all passed).
- Only **4 historical host releases** failed on the DSH side (none caused by this plugin):
  - `0.0.1-rc.1`: dependency resolution failed during `install`
  - `0.0.1-rc.2`: `install` failed with `No authorization header was set for the request.`
  - `0.1.6-alpha.1`: `dsh plugin add` crashed at `@deepseek-ai/dsh/lib/bin.js:168:23`
  - `0.2.3-alpha.1`: `dsh plugin add` crashed at `@deepseek-ai/dsh/lib/bin.js:25:33`

Representative milestone versions:

| DSH Version | DSH `engines.node` | Install | `plugin add` | `--dump-config` | Runtime Mount |
| --- | --- | --- | --- | --- | --- |
| `0.0.1-rc.5` | - | pass | pass | pass | pass |
| `0.1.0-rc.8` | - | pass | pass | pass | pass |
| `0.2.0-rc.2` | - | pass | pass | pass | pass |
| `0.2.2-rc.5` | `>=24.9.0` | pass | pass | pass | pass |
| `0.2.3-alpha.4` | `^24.22.3 \|\| >=26.13.1` | pass | pass | pass | pass |
| `0.3.0-rc.4` (`latest`) | `^24.22.3 \|\| >=26.13.1` | pass | pass | pass | pass |
| `0.3.0-rc.5` (`next`) | `^24.22.3 \|\| >=26.13.1` | pass | pass | pass | pass |
| `0.4.0-alpha.1` (`alpha`) | `^24.22.3 \|\| >=26.13.1` | pass | pass | pass | pass |

> Note: This plugin is zero-dependency pure ESM JavaScript (no `prepare` build script) and does not pin `@deepseek-ai/*` peer version ranges. The `engines.node` constraint above comes from the `@deepseek-ai/dsh` host itself.

## Checker Script Usage (Windows / Linux / macOS)

> Note: `--scan`, `--worktree`, `--staged`, and `--check-path` are **mutually exclusive**; pass only one per run.

```bash
# Full scan of the current directory (filesystem-first, works with or without Git)
python skills/workspace-file-hygiene/scripts/check_file_hygiene.py

# Scan a target directory and output a structured JSON report (duplicate check applies to files >= 64 bytes with path + related_paths)
python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --scan path/to/project --json

# Incremental worktree scan (falls back to lightweight file scan without Git, skipping empty-dir/duplicate-content noise)
python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --worktree

# Git pre-commit hook (checks only newly added/copied staged files)
python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --staged

# Single-path pre-write check (for PreToolUse hooks)
python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --check-path src/auth/1.py
```

### Rule Severities & Strict Modes

- **Blocking by default (`error`, exit 1)**: `root-stray`, `temp-file`, `output-layer-polluted`, `pure-numeric`, `copy-parens`, `leading-number`, `version-suffix`, `max-depth`.
- **Warning by default (`warning`, exit 0)**: `cohesion-cluster`, `cohesion-mixed-languages`, `empty-dir`, `duplicate-content` (files `>= 64` bytes only, ignoring `__init__.py` / `.gitkeep` / `.keep`), `gitignore-missing`, `gitignore-incomplete`.
- **`--strict-flat`**: **enables** blocking `docs-flat` checks and promotes `cohesion-cluster` and `cohesion-mixed-languages` to `error`.
- **`--strict-all`**: **includes `--strict-flat`** and promotes **all** `warning` rules (including `empty-dir`, `duplicate-content`, `cohesion-*`, `gitignore-*`) to `error`. Passing both flags behaves as `--strict-all`.

Exit codes: `0` pass (or warnings only), `1` blocking errors found, `2` target path missing/not a directory or invalid arguments.

## License

MIT
