<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/ZlHou/Workspace-File-Hygiene@main/skills/workspace-file-hygiene/assets/icon-readme.png" alt="Workspace File Hygiene icon" width="128" height="128" />
</p>

<p align="center">
  <a href="README.md">中文</a> | English
</p>

<h1 align="center">Workspace File Hygiene (v3.2.8)</h1>

<p align="center">
  <a href="https://www.npmjs.com/package/workspace-file-hygiene"><img src="https://img.shields.io/npm/v/workspace-file-hygiene?style=flat-square&color=0969da" alt="npm version" height="20" /></a>
  <a href="https://www.npmjs.com/package/workspace-file-hygiene"><img src="https://img.shields.io/npm/dt/workspace-file-hygiene?style=flat-square&color=1a7f37" alt="npm downloads" height="20" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/npm/l/workspace-file-hygiene?style=flat-square&color=0969da" alt="license" height="20" /></a>
  <a href="https://github.com/ZlHou/Workspace-File-Hygiene/commits/main"><img src="https://img.shields.io/github/last-commit/ZlHou/Workspace-File-Hygiene?style=flat-square&color=8250df" alt="last commit" height="20" /></a>
  <br />
  <img src="https://img.shields.io/badge/dependencies-0-1a7f37?style=flat-square" alt="zero dependencies" height="20" />
  <img src="https://img.shields.io/badge/DSH-59%2F63%20versions-0969da?style=flat-square" alt="DSH compatibility" height="20" />
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-57606a?style=flat-square" alt="supported platforms" height="20" />
  <a href="https://dsh-plugin.org/plugins/zlhou/workspace-file-hygiene"><img src="https://dsh-plugin.org/badges/listed.svg" alt="Listed on dsh-plugin.org" height="20" /></a>
</p>

A **filesystem-first** workspace and documentation hygiene plugin / Agent Skill for AI-assisted coding (works with or without Git). It covers the prompt layer (nested `AGENTS.md` rules), verification layer (`pre-commit` / `--json` CI gates), and enforcement layer (3-hook setup guide). It blocks pure-numeric names (`1.py`, `2.md`), `tmpclaude-*`, leading/trailing sequence numbers, duplicate copies (`report(1).md`), temporary files, polluted output layers, root-level stray files, and excessive nesting depth, while reporting structured warnings for empty directories, duplicate file content, and low-cohesion folders.

**Compatible with**: DeepSeek Harness (**DSH**), **OpenClaw**, **Claude Code**, **Codex**, **Antigravity (`agy`)**, and **OpenCode** (plus guidance for GitHub Copilot and Cursor rules).

## Trust Signals

| Signal | Details |
| --- | --- |
| **Install command** | DSH: `dsh plugin add workspace-file-hygiene` (or target a profile: `dsh plugin --profile web add workspace-file-hygiene`)<br>OpenClaw: `openclaw plugins install npm:workspace-file-hygiene` |
| **Supported profiles** | Any DSH profile mounting `ctx.skills` (e.g. `web`, `headless`, `default`, or custom profiles); contributes only this skill without modifying other plugins |
| **License** | [MIT](LICENSE) |
| **Security & dependencies** | **Zero runtime dependencies**, no install-time build scripts, unminified readable code |
| **Permissions** | - DSH / OpenClaw plugin runtime: **no filesystem reads/writes, no network requests, no subprocesses, and no environment variable reads**; registers static skill instructions only<br>- Checker script [check_file_hygiene.py](skills/workspace-file-hygiene/scripts/check_file_hygiene.py): runs only when explicitly invoked by the user, agent, or hook; performs **read-only** directory/name scanning and never deletes or modifies files |
| **Screenshots** | Headless skill/rules bundle with no custom Web UI panels (the plugin marketplace icon is shown above) |
| **Compatibility notes** | - DSH: tested across **63 published versions** (`0.0.1-rc.1` – `0.4.1-alpha.2`), **59 / 63 passed completely** (see table below)<br>- OpenClaw: native `openclaw.plugin.json` manifest + `lib/openclaw.js` (`skills: ["./skills"]`)<br>- Node.js: no host version lock declared by this plugin; `engines.node` below comes from `@deepseek-ai/dsh`<br>- Other hosts: Claude Code, Codex, Antigravity (`agy`), OpenCode<br>- Checker script: Windows / Linux / macOS, stdlib-only Python |

## Installation

### Option 1: Install via Agent Conversation (Recommended)

Send the following prompt to your AI agent (DSH, OpenClaw, Claude Code, Codex, Antigravity, OpenCode, etc.) to install automatically:

```text
Please install the workspace-file-hygiene plugin (https://github.com/ZlHou/Workspace-File-Hygiene). If DSH plugins are supported, run `dsh plugin add workspace-file-hygiene`; if OpenClaw is used, run `openclaw plugins install npm:workspace-file-hygiene`; otherwise install it as a Skill under `.agents/skills/`.
```

### Option 2: Install via npm / CLI

```bash
# Install as a DSH plugin (recommended)
dsh plugin add workspace-file-hygiene
# Or target a specific profile
dsh plugin --profile web add workspace-file-hygiene

# Install as a native OpenClaw plugin
openclaw plugins install npm:workspace-file-hygiene

# Or install the package directly from npm
npm install workspace-file-hygiene
```

> DSH users can also open **Plugins → Add plugin** and enter `workspace-file-hygiene` or the repository URL.

## DSH Compatibility

Tested across **63 published versions** (`0.0.1-rc.1` – `0.4.1-alpha.2`, Node `v22.23.5`):
- **59 / 63 passed completely** (install, load, config composition, and skill registration all passed).
- Only **4 historical releases** failed due to host-side issues (none caused by this plugin):
  - `0.0.1-rc.1`: host dependency resolution failed during install
  - `0.0.1-rc.2`: host install failed with `No authorization header was set for the request.`
  - `0.1.6-alpha.1`: host `dsh plugin add` crashed (`lib/bin.js:168:23`)
  - `0.2.3-alpha.1`: host `dsh plugin add` crashed (`lib/bin.js:25:33`)

Representative milestone versions:

| DSH Version | DSH `engines.node` | Status |
| --- | --- | --- |
| `0.0.1-rc.5` | - | pass |
| `0.1.0-rc.8` | - | pass |
| `0.2.0-rc.2` | - | pass |
| `0.2.2-rc.5` | `>=24.9.0` | pass |
| `0.2.3-alpha.4` | `^24.22.3 \|\| >=26.13.1` | pass |
| `0.3.0-rc.4` | `^24.22.3 \|\| >=26.13.1` | pass |
| `0.3.0-rc.5` | `^24.22.3 \|\| >=26.13.1` | pass |
| `0.4.0-alpha.1` | `^24.22.3 \|\| >=26.13.1` | pass |
| `0.4.0-alpha.3` (`alpha`) | `^24.22.3 \|\| >=26.13.1` | pass |
| `0.4.0-rc.1` (`latest` / `next`) | `^24.22.3 \|\| >=26.13.1` | pass |

> Note: This plugin is zero-dependency pure ESM JavaScript and does not pin `@deepseek-ai/*` version ranges. The `engines.node` constraint above comes from the `@deepseek-ai/dsh` host itself.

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

## DSH Plugin Listing

This project authorizes [DSH Plugin](https://dsh-plugin.org/) (`https://dsh-plugin.org/`) to list this repository and display its plugin information.
