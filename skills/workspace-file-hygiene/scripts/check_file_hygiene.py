#!/usr/bin/env python3
"""Cross-platform, filesystem-first, cohesion-aware file-hygiene checker (v3.2.2).

Default mode (no flag):
  Full directory scan of current directory (works with or without Git).

Mutually exclusive modes (pick at most one):
  --scan [DIR]          Full audit of any directory (must exist and be a directory)
  --worktree            Check untracked/new Git files (in non-Git dirs, falls back to
                        lightweight file-rule scan without empty-dir/duplicate noise)
  --staged              Check newly added/copied staged Git files (--diff-filter=AC)
  --check-path <paths>  Pre-write check for candidate file path(s) before creating them

Options:
  --json                Emit structured JSON report (summary + typed findings) to stdout
  --strict-flat         Enable docs-flat check (blocking non-index *.md directly in docs/)
                        and promote cohesion-cluster / cohesion-mixed-languages to errors
  --strict-all          Includes --strict-flat AND promotes ALL warnings (empty-dir,
                        duplicate-content, cohesion-*, gitignore-*) to errors
                        (passing both --strict-flat and --strict-all equals --strict-all)
  --max-depth N         Maximum directory depth below root in --scan mode (default: 5)

Environment variables:
  AGENT_TMP_DIR         Project-local temporary directory (default convention: .agent_tmp/)
  AGENT_OUTPUT_DIR      Output/artifacts directory checked for layer purity
  ALLOW_FILE_HYGIENE=1  One-off bypass for genuine exceptions

Exit codes:
  0  Clean (or warnings only)
  1  Blocking hygiene errors found
  2  Invalid target path or invocation error (e.g., directory does not exist)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import Any

VERSION = "3.2.2"

ROOT_ALLOWED_EXACT = {
    "README.md",
    "README.en.md",
    "README.zh-CN.md",
    "AGENTS.md",
    "CLAUDE.md",
    "CLAUDE.local.md",
    "GEMINI.md",
    "CHANGELOG.md",
    "LICENSE",
    "Makefile",
    "CMakeLists.txt",
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    ".gitignore",
    ".gitattributes",
    ".cursorignore",
    ".editorconfig",
    ".env.example",
    ".pre-commit-config.yaml",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "requirements.txt",
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "cordis.patch.yml",
    "openclaw.plugin.json",
    "tsconfig.json",
    "Cargo.toml",
    "Cargo.lock",
    "go.mod",
    "go.sum",
}

ROOT_ALLOWED_PREFIXES = (".github", ".gitlab", ".clang-", ".claude", ".cursor")
DOCS_ROOT_ALLOWED = {"README.md", "index.md", "SUMMARY.md"}

EXEMPT_PATH_PREFIXES = (
    "migrations/",
    "alembic/",
    "docs/adr/",
    "patches/",
)

IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
    ".scratch",
    ".agent_tmp",
}

TEMP_SUFFIXES = (
    ".tmp",
    ".temp",
    ".bak",
    ".old",
    ".orig",
    ".swp",
    ".swo",
    ".log",
    ".dump",
    "~",
)
TEMP_PREFIX_RE = re.compile(
    r"^(?:tmpclaude-|tmp[_-]|temp[_-]|scratch[_-]|debug[_-])",
    re.IGNORECASE,
)

PURE_NUMERIC_RE = re.compile(r"^\d+$")
COPY_PARENS_RE = re.compile(r"(?:\s*\(\d+\)|\s*-\s*copy(?:\s*\d+)?)$", re.IGNORECASE)
LEADING_NUMBER_RE = re.compile(r"^(\d+)[_-](.+)$")
ORDERED_DOC_PREFIX_RE = re.compile(r"^\d{2,}[_-][A-Za-z\u4e00-\u9fff]")
TIMESTAMP_NAME_RE = re.compile(r"^\d{8}[_-][A-Za-z0-9\u4e00-\u9fff]")
TRAILING_BAD_SUFFIX_RE = re.compile(
    r"(?:[_-](?:v?\d{1,3}|rev\d+|copy\d*|bak\d*|tmp\d*|temp\d*|old\d*|new\d*|final\d*|draft\d*|wip))$",
    re.IGNORECASE,
)

FLAT_DIR_INSPECT_MIN_FILES = 7
CLUSTER_MIN_FILES = 3
MIXED_CODE_LANG_MIN_KINDS = 3

# Duplicate-content threshold and placeholder exclusions
MIN_DUPLICATE_BYTES = 64
MAX_DUPLICATE_BYTES = 50 * 1024 * 1024  # 50 MB streaming cap
HASH_CHUNK_BYTES = 65536
DUPLICATE_IGNORED_NAMES = {"__init__.py", ".gitkeep", ".keep"}

GENERIC_PREFIXES = {
    "test",
    "spec",
    "get",
    "set",
    "base",
    "abstract",
    "index",
    "main",
    "init",
    "util",
    "utils",
    "helper",
    "helpers",
    "common",
    "shared",
    "config",
    "type",
    "types",
}

CODE_LANG_MAP = {
    ".py": "python",
    ".h": "c_cpp",
    ".hpp": "c_cpp",
    ".c": "c_cpp",
    ".cc": "c_cpp",
    ".cpp": "c_cpp",
    ".ts": "js_ts",
    ".tsx": "js_ts",
    ".js": "js_ts",
    ".jsx": "js_ts",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".kt": "kotlin",
    ".sh": "shell",
    ".ps1": "powershell",
    ".sql": "sql",
}

TRACKED_EXTENSIONS = set(CODE_LANG_MAP.keys()) | {".md", ".json", ".yaml", ".yml"}


def _get_output_layer_names() -> set[str]:
    names = {"output", "artifacts"}
    env_out = os.environ.get("AGENT_OUTPUT_DIR", "").strip()
    if env_out:
        first_part = PurePosixPath(env_out.replace("\\", "/").strip("./")).parts
        if first_part:
            names.add(first_part[0])
    return names


def is_git_repo(root: Path) -> bool:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=str(root),
            capture_output=True,
            text=True,
        )
        return res.returncode == 0 and res.stdout.strip() == "true"
    except OSError:
        return False


def get_staged_new_files(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=AC", "-z"],
        cwd=str(root),
        check=True,
        capture_output=True,
    )
    raw = result.stdout.decode("utf-8", errors="surrogateescape")
    return [p for p in raw.split("\0") if p]


def get_worktree_new_files(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z"],
        cwd=str(root),
        check=True,
        capture_output=True,
    )
    raw = result.stdout.decode("utf-8", errors="surrogateescape")
    entries = raw.split("\0")
    files: list[str] = []
    i = 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        status = entry[:2]
        path = entry[3:]
        if status == "??" or status[0] in ("A", "C"):
            files.append(path)
        if status[0] in ("R", "C") and i < len(entries):
            i += 1
    return files


def walk_directory(root: Path) -> tuple[list[str], list[str]]:
    files: list[str] = []
    empty_dirs: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS)
        rel_dir = Path(dirpath).relative_to(root)
        if rel_dir != Path(".") and not dirnames and not filenames:
            empty_dirs.append(rel_dir.as_posix())
        for fname in sorted(filenames):
            rel_file = (rel_dir / fname).as_posix() if rel_dir != Path(".") else fname
            files.append(rel_file)
    return files, empty_dirs


def _stem_without_extensions(name: str) -> str:
    if "." in name and not name.startswith("."):
        return name.split(".", 1)[0]
    return name


def _normalize_rel_path(rel_path: str) -> str:
    normalized = rel_path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.lstrip("/")


def check_file(
    rel_path: str,
    *,
    strict_flat: bool = False,
    max_depth: int = 5,
    check_depth: bool = False,
) -> list[dict[str, Any]]:
    normalized = _normalize_rel_path(rel_path)
    if normalized.startswith(EXEMPT_PATH_PREFIXES):
        return []

    path = PurePosixPath(normalized)
    name = path.name
    stem = _stem_without_extensions(name)
    lower_name = name.lower()
    output_layers = _get_output_layer_names()
    findings: list[dict[str, Any]] = []

    is_temp = lower_name.endswith(TEMP_SUFFIXES) or bool(TEMP_PREFIX_RE.search(name))

    if path.parts and path.parts[0] in output_layers and is_temp:
        findings.append(
            {
                "path": normalized,
                "severity": "error",
                "rule": "output-layer-polluted",
                "message": f"Temporary/log file found inside deliverable layer '{path.parts[0]}/'; keep temp files in .agent_tmp/ (or $AGENT_TMP_DIR).",
            }
        )
    elif is_temp:
        findings.append(
            {
                "path": normalized,
                "severity": "error",
                "rule": "temp-file",
                "message": "Temporary/debug file detected (including tmpclaude-*); move to gitignored .agent_tmp/ (or $AGENT_TMP_DIR).",
            }
        )

    if len(path.parts) == 1:
        if name not in ROOT_ALLOWED_EXACT and not name.startswith(ROOT_ALLOWED_PREFIXES):
            hint = (
                "docs/<topic>/ or .agent_reports/"
                if name.lower().endswith(".md")
                else "src/<domain>/, scripts/<purpose>/, or docs/<topic>/"
            )
            findings.append(
                {
                    "path": normalized,
                    "severity": "error",
                    "rule": "root-stray",
                    "message": f"Stray file at repository root; place under a secondary folder ({hint}).",
                }
            )

    if (
        strict_flat
        and len(path.parts) == 2
        and path.parts[0] == "docs"
        and name.lower().endswith(".md")
        and name not in DOCS_ROOT_ALLOWED
    ):
        findings.append(
            {
                "path": normalized,
                "severity": "error",
                "rule": "docs-flat",
                "message": "Place documentation under a topic subfolder (e.g., docs/architecture/, docs/api/, docs/guides/, docs/reports/).",
            }
        )

    if PURE_NUMERIC_RE.match(stem):
        findings.append(
            {
                "path": normalized,
                "severity": "error",
                "rule": "pure-numeric",
                "message": "Pure numeric filename (e.g., 1.py, 2.md); use a descriptive semantic name.",
            }
        )
    elif COPY_PARENS_RE.search(stem):
        findings.append(
            {
                "path": normalized,
                "severity": "error",
                "rule": "copy-parens",
                "message": "Duplicate copy pattern (e.g., report(1).md, foo - copy.py); merge or keep only the canonical file.",
            }
        )
    else:
        lead_match = LEADING_NUMBER_RE.match(stem)
        if lead_match:
            is_ordered_doc = (
                path.parts[0] == "docs"
                and name.lower().endswith(".md")
                and ORDERED_DOC_PREFIX_RE.match(stem) is not None
            )
            is_timestamped_name = TIMESTAMP_NAME_RE.match(stem) is not None
            if not is_ordered_doc and not is_timestamped_name:
                findings.append(
                    {
                        "path": normalized,
                        "severity": "error",
                        "rule": "leading-number",
                        "message": "Leading sequential number in filename (e.g., 3_model.py); use a descriptive name (YYYYMMDD_project_type or docs/ NN_topic.md are allowed).",
                    }
                )
        if TRAILING_BAD_SUFFIX_RE.search(stem):
            findings.append(
                {
                    "path": normalized,
                    "severity": "error",
                    "rule": "version-suffix",
                    "message": "Sequential/version/draft suffix detected; edit the canonical file in place and rely on Git history.",
                }
            )

    if check_depth and (len(path.parts) - 1) > max_depth:
        findings.append(
            {
                "path": normalized,
                "severity": "error",
                "rule": "max-depth",
                "message": f"Directory depth {len(path.parts) - 1} exceeds max_depth={max_depth}; flatten unnecessary nesting.",
            }
        )

    return findings


def _extract_prefix(name: str) -> str | None:
    stem = _stem_without_extensions(name)
    parts = re.split(r"[_-]", stem)
    if len(parts) < 2:
        return None
    prefix = parts[0].lower()
    if len(prefix) < 2 or prefix in GENERIC_PREFIXES or prefix.isdigit():
        return None
    return prefix


def analyze_dir_cohesion(parent: Path, display_path: str) -> list[dict[str, Any]]:
    siblings = [
        item
        for item in parent.iterdir()
        if item.is_file()
        and item.suffix.lower() in TRACKED_EXTENSIONS
        and item.name != "__init__.py"
    ]
    if len(siblings) <= FLAT_DIR_INSPECT_MIN_FILES:
        return []

    findings: list[dict[str, Any]] = []
    prefixes = Counter(
        p for item in siblings if (p := _extract_prefix(item.name)) is not None
    )
    clusters = sorted(
        (prefix, count)
        for prefix, count in prefixes.items()
        if count >= CLUSTER_MIN_FILES
    )
    if clusters:
        cluster_summary = ", ".join(f"{p}_* ({c})" for p, c in clusters)
        findings.append(
            {
                "path": f"{display_path}/",
                "severity": "warning",
                "rule": "cohesion-cluster",
                "message": f"{len(siblings)} files with sub-domain cluster(s): {cluster_summary}; consider grouping into matching subdirectories.",
            }
        )

    code_langs = {
        CODE_LANG_MAP[item.suffix.lower()]
        for item in siblings
        if item.suffix.lower() in CODE_LANG_MAP
    }
    if len(code_langs) >= MIXED_CODE_LANG_MIN_KINDS:
        lang_summary = ", ".join(sorted(code_langs))
        findings.append(
            {
                "path": f"{display_path}/",
                "severity": "warning",
                "rule": "cohesion-mixed-languages",
                "message": f"Mixes {len(code_langs)} distinct programming languages ({lang_summary}); consider separating by layer/responsibility.",
            }
        )

    return findings


def check_low_cohesion_dirs(root: Path, rel_paths: list[str]) -> list[dict[str, Any]]:
    checked: set[str] = set()
    issues: list[dict[str, Any]] = []
    for rel_path in rel_paths:
        normalized = _normalize_rel_path(rel_path)
        if normalized.startswith(EXEMPT_PATH_PREFIXES):
            continue
        parent_rel = PurePosixPath(normalized).parent.as_posix()
        if parent_rel in (".", "") or parent_rel in checked:
            continue
        parent_abs = root / parent_rel
        if not parent_abs.is_dir():
            continue
        checked.add(parent_rel)
        issues.extend(analyze_dir_cohesion(parent_abs, parent_rel))
    return issues


def find_duplicate_files(root: Path, rel_paths: list[str]) -> list[dict[str, Any]]:
    by_size: dict[int, list[str]] = defaultdict(list)
    for rel_path in rel_paths:
        p = root / rel_path
        if not p.is_file() or p.name in DUPLICATE_IGNORED_NAMES:
            continue
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if MIN_DUPLICATE_BYTES <= size <= MAX_DUPLICATE_BYTES:
            by_size[size].append(rel_path)

    findings: list[dict[str, Any]] = []
    for candidates in by_size.values():
        if len(candidates) < 2:
            continue
        by_hash: dict[str, list[str]] = defaultdict(list)
        for rel_path in candidates:
            try:
                h = hashlib.sha256()
                with (root / rel_path).open("rb") as fh:
                    while chunk := fh.read(HASH_CHUNK_BYTES):
                        h.update(chunk)
                digest = h.hexdigest()
            except OSError:
                continue
            by_hash[digest].append(rel_path)
        for dup_group in by_hash.values():
            if len(dup_group) >= 2:
                sorted_group = sorted(dup_group)
                findings.append(
                    {
                        "path": sorted_group[0],
                        "related_paths": sorted_group[1:],
                        "severity": "warning",
                        "rule": "duplicate-content",
                        "message": f"Identical content (>= {MIN_DUPLICATE_BYTES} bytes) across {len(sorted_group)} files; review whether deduplication is needed.",
                    }
                )
    return findings


def check_gitignore(root: Path) -> list[dict[str, Any]]:
    if not is_git_repo(root):
        return []
    gi = root / ".gitignore"
    recommended = [
        ".agent_tmp",
        "tmpclaude-*",
        "*.tmp",
        "*.log",
        "*.bak",
        "CLAUDE.local.md",
        "settings.local.json",
    ]
    if not gi.is_file():
        return [
            {
                "path": ".gitignore",
                "severity": "warning",
                "rule": "gitignore-missing",
                "message": "Missing .gitignore; add rules for: " + ", ".join(recommended),
            }
        ]
    content = gi.read_text(encoding="utf-8", errors="ignore")
    missing = [pat for pat in recommended if pat not in content]
    if missing:
        return [
            {
                "path": ".gitignore",
                "severity": "warning",
                "rule": "gitignore-incomplete",
                "message": f".gitignore does not exclude: {', '.join(missing)}",
            }
        ]
    return []


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Filesystem-first, cohesion-aware file hygiene checker (works with or without Git)."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--scan",
        nargs="?",
        const=".",
        metavar="DIR",
        help="Full directory health audit (default mode; mutually exclusive with --worktree/--staged/--check-path).",
    )
    mode.add_argument(
        "--worktree",
        action="store_true",
        help="Scan untracked/new Git files (in non-Git dirs, falls back to lightweight file-rule scan).",
    )
    mode.add_argument(
        "--staged",
        action="store_true",
        help="Check newly added/copied staged Git files (for pre-commit hooks).",
    )
    mode.add_argument(
        "--check-path",
        nargs="+",
        metavar="PATH",
        help="Validate candidate file path(s) before creating them.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output structured JSON report to stdout.",
    )
    parser.add_argument(
        "--strict-flat",
        action="store_true",
        help="Enable docs-flat check and promote cohesion-cluster / cohesion-mixed-languages to errors.",
    )
    parser.add_argument(
        "--strict-all",
        action="store_true",
        help="Includes --strict-flat and promotes ALL warnings (empty-dir, duplicate-content, cohesion-*, gitignore-*) to errors.",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=5,
        help="Maximum allowed directory depth below root in --scan mode (default: 5).",
    )
    return parser.parse_args()


def _emit_error(message: str, *, as_json: bool) -> int:
    if as_json:
        print(json.dumps({"error": message, "exit_code": 2}, ensure_ascii=False, indent=2))
    else:
        print(f"[file-hygiene] Error: {message}", file=sys.stderr)
    return 2


def main() -> int:
    if os.environ.get("ALLOW_FILE_HYGIENE") == "1":
        return 0

    args = parse_args()
    default_scan = not (args.worktree or args.staged or args.check_path or args.scan is not None)
    full_scan = args.scan is not None or default_scan
    target_arg = args.scan if args.scan is not None else "."
    root = Path(target_arg).expanduser().resolve()

    if full_scan:
        if not root.exists():
            return _emit_error(f"Target path does not exist: {target_arg}", as_json=args.json)
        if not root.is_dir():
            return _emit_error(f"Target path is not a directory: {target_arg}", as_json=args.json)

    active_mode = "scan"
    files: list[str] = []
    empty_dirs: list[str] = []

    if args.check_path:
        active_mode = "check-path"
        files = args.check_path
    elif full_scan:
        active_mode = "scan"
        files, empty_dirs = walk_directory(root)
    elif args.worktree:
        if is_git_repo(root):
            active_mode = "worktree"
            files = get_worktree_new_files(root)
        else:
            if not args.json:
                print(
                    "[file-hygiene] Not a Git repo; falling back to lightweight file-rule scan (skipping empty-dir/duplicate audit).",
                    file=sys.stderr,
                )
            active_mode = "worktree-fallback"
            files, _ = walk_directory(root)
    elif args.staged:
        active_mode = "staged"
        if not is_git_repo(root):
            return _emit_error(
                "Not a Git repository. Omit --staged (or use --scan [DIR]) to audit plain folders.",
                as_json=args.json,
            )
        files = get_staged_new_files(root)

    strict_flat_active = args.strict_flat or args.strict_all

    all_findings: list[dict[str, Any]] = []
    for rel_path in files:
        all_findings.extend(
            check_file(
                rel_path,
                strict_flat=strict_flat_active,
                max_depth=args.max_depth,
                check_depth=full_scan,
            )
        )

    if not args.check_path and files:
        cohesion_findings = check_low_cohesion_dirs(root, files)
        if strict_flat_active:
            for item in cohesion_findings:
                item["severity"] = "error"
        all_findings.extend(cohesion_findings)

    if full_scan:
        for ed in empty_dirs:
            all_findings.append(
                {
                    "path": f"{ed}/",
                    "severity": "warning",
                    "rule": "empty-dir",
                    "message": "Empty directory detected; remove or add .gitkeep/.keep if intentionally reserved.",
                }
            )
        all_findings.extend(find_duplicate_files(root, files))
        all_findings.extend(check_gitignore(root))

    if args.strict_all:
        for item in all_findings:
            if item["severity"] == "warning":
                item["severity"] = "error"

    errors = [f for f in all_findings if f["severity"] == "error"]
    warnings = [f for f in all_findings if f["severity"] == "warning"]
    exit_code = 1 if errors else 0

    summary = {
        "scanned_files": len(files),
        "errors": len(errors),
        "warnings": len(warnings),
        "by_rule": dict(Counter(f["rule"] for f in all_findings)),
    }

    if args.json:
        payload = {
            "version": VERSION,
            "mode": active_mode,
            "root": str(root),
            "summary": summary,
            "findings": all_findings,
            "exit_code": exit_code,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return exit_code

    if not all_findings:
        print(
            f"[file-hygiene] Checked {len(files)} file(s) in {active_mode} mode: 0 error(s), 0 warning(s).",
            file=sys.stderr,
        )
        return 0

    print(
        f"\n[file-hygiene] Checked {len(files)} file(s) in {active_mode} mode: "
        f"{len(errors)} error(s), {len(warnings)} warning(s).\n",
        file=sys.stderr,
    )
    for f in all_findings:
        marker = "x" if f["severity"] == "error" else "!"
        print(f"  {marker} [{f['rule']}] {f['path']}", file=sys.stderr)
        print(f"      -> {f['message']}", file=sys.stderr)
        if f.get("related_paths"):
            print(f"      -> related: {', '.join(f['related_paths'])}", file=sys.stderr)

    if exit_code == 1:
        print(
            "\nBypass once if genuinely needed: ALLOW_FILE_HYGIENE=1 git commit ...\n",
            file=sys.stderr,
        )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
