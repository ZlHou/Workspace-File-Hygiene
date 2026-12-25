---
name: workspace-file-hygiene
description: AI代码文件结构规范（Workspace File Hygiene）：文件系统优先、兼容无 Git 目录与 JSON 报告的 AI 代码与文档目录卫生规范，在编码全过程中实时约束并监督代理，拦截纯数字命名（1.py、2.md）、tmpclaude-*、序号/副本后缀、临时文件、产物层污染、根目录散落、空目录与过深层级，并提供三层目录、多 Agent 隔离、DryRun 缓冲清理、Hook 三件套与跨宿主兼容（DSH、Claude Code、Codex、agy、OpenCode）。
metadata:
  version: "3.2.2"
---

# AI代码文件结构规范（Workspace File Hygiene v3.2.2）

在 AI 辅助开发与文档产出全过程中实时约束并监督文件结构，**文件系统优先**（有无 Git 均可运行），结合**提示层 + 验证层 + 强制层（Hook 三件套）**，兼顾**三层目录隔离**、**内聚性智能判定**、**防上下文污染**与**安全清理**。

## 核心治理原则（官方 Best Practices 准则）

- **确定性升级原则**：Prompt / `AGENTS.md` / Skill 属于非确定性指令（实测遵从率约 70-90%）；**同一条规则若反复强调仍被忽略，必须升级为 Hook 或 CI 硬拦截**；仅为偏好的 Hook 应降级回提示词。
- **跨工具指令文件**：仓库根放一份精炼（1-2 页内）的 `AGENTS.md`（monorepo 可在子目录放嵌套 `AGENTS.md`，就近优先）；按需补充 `.github/copilot-instructions.md`、`CLAUDE.md` / `.claude/rules/`、`.cursor/rules/*.mdc`（规则文件必须提交 Git，且 `.gitignore` 不拦截上下文读取，敏感文件需配 `.cursorignore`）。
- **路径显式注入，禁用系统临时目录**：临时目录、产物目录优先读取环境变量（如 `AGENT_TMP_DIR`、`AGENT_OUTPUT_DIR`），默认落项目内已 gitignore 的 `.agent_tmp/`；**禁止写入桌面、`C:\temp` 或系统临时目录**。

## 三层目录约定与隔离规则

| 层级 | 目录约定 | 内容 | 硬规则 |
| --- | --- | --- | --- |
| **temp 临时层** | `.agent_tmp/`（或 `$AGENT_TMP_DIR`） | 调试脚本、中间切片、日志、截图 | 保留 7 天（日志 30 天），必须 gitignore |
| **output 产物层** | `output/` 或 `artifacts/`（或 `$AGENT_OUTPUT_DIR`） | 最终交付物（一任务一目录） | **只写不改**；严禁混入 `.log`/`.tmp`/`.bak`；跨层用复制不用移动 |
| **archive 归档层** | `archive/` | 按项目/日期归档的长期资料 | 长期保留，不作为活跃工作区 |

- **过程性文档不落根目录**：`plan.md`、`todo.md`、`final_report.md` 留在对话内或 `.agent_reports/`，禁止污染仓库根目录。
- **报告命名与防覆盖**：阶段报告/交付物推荐 `YYYYMMDD_<项目名>_<类型>`（如 `20261224_PM_layout.md`）；**写入前检查是否存在，同名不静默覆盖**。
- **多 Agent 隔离与防上下文污染**：并行 Agent 使用 Git worktree 或独立 workspace（`<workspace>/<agentId>`）；默认私有原则（新文件先放最窄范围，确认复用再晋升共享）；共享可写区里**避免无差别写入“遵循仓库现有风格”**，改为显式引用白名单规范。

## 三道实时监督门（工作期间强制执行）

### 1. 写前门（Pre-Write Gate）

每次新建文件（含 shell 重定向）前检查：

1. **刷新目录树（长会话防遗忘）**：超过 5 轮未看过结构时，先执行 `find . -maxdepth 2 -type d -not -path '*/.*'`（Windows：`Get-ChildItem -Directory -Depth 1 | Select-Object FullName`）。
2. **归属与防覆盖检查**：是否已有负责同一职责的文件？源码原地修改；产物文件同名则递增或内嵌时间戳，不静默覆盖。
3. **命名检查**：
   - 禁纯数字命名：`1.py`、`2.md`
   - 禁代码里的开头序号：`3_model.py`（放行 `YYYYMMDD_project_type`、`docs/` 下两位补零 `NN_topic.md` 及豁免目录 `migrations/`、`alembic/`、`docs/adr/`、`patches/`）
   - 禁副本与草稿后缀：`report(1).md`、`foo - copy.py`、`foo_1.py`、`bar_v2.ts`、`fix_final.py`、`*_old.*`、`*_new.*`、`*_draft.*`、`*_wip.*`
   - 禁临时文件落工作区：`tmpclaude-*`、`tmp_*`、`temp_*`、`scratch_*`、`debug_*`、`*.tmp`、`*.bak`、`*.log`、`*.swp`
4. **内聚性检查（不误伤正常模块）**：同职责文件超过 7 个或模块内同时放代码 + `.md` + `.json`/`.yaml` 均属正常；仅在出现 **3+ 同前缀子簇**（`cohesion-cluster`）或**混放 3+ 不同编程语言**（`cohesion-mixed-languages`）时提示警告。

### 2. 中途检查点（Mid-Task Checkpoint）

每新建或复制 **3 个文件**后运行 `python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --worktree`（Linux/macOS 可用 `python3`）。在无 Git 普通目录下，`--worktree` 会自动回退为**轻量文件规则扫描**（只跑命名/临时/根目录/内聚性，**跳过** `empty-dir`、`duplicate-content` 与 `max-depth`，避免过程巡检噪音）。

### 3. 收尾出口门（Pre-Completion Exit Gate）

汇报完成前运行 `python skills/workspace-file-hygiene/scripts/check_file_hygiene.py`（默认全量扫描；加 `--json` 输出结构化汇总），确认退出码为 `0` 且**交付物清单中每个路径真实可访问**。

## 规则名与级别清单（与脚本输出严格一致）

- **默认阻断（`error`，退出码 `1`）**：`root-stray`、`temp-file`、`output-layer-polluted`、`pure-numeric`、`copy-parens`、`leading-number`、`version-suffix`、`max-depth`（仅 `--scan`）。
- **默认提示（`warning`，退出码 `0`）**：`cohesion-cluster`、`cohesion-mixed-languages`、`empty-dir`（仅 `--scan`）、`duplicate-content`（仅 `--scan`，仅检查 `>= 64` 字节文件，排除 `__init__.py`/`.gitkeep`/`.keep`，JSON 中带 `path` 主路径和 `related_paths` 数组）、`gitignore-missing`、`gitignore-incomplete`。
- **严格模式差异**：
  - `--strict-flat`：**启用** `docs-flat` 阻断检查（拦截直接放在 `docs/` 根目录的非索引 `.md`），并将 `cohesion-cluster`、`cohesion-mixed-languages` 升为 `error`；`empty-dir` 与 `duplicate-content` 仍保持 `warning`。
  - `--strict-all`：**包含 `--strict-flat`**，并将**全部** `warning`（含 `empty-dir`、`duplicate-content`、`cohesion-*`、`gitignore-*`）升为 `error`；同时传入 `--strict-flat` 和 `--strict-all` 时以 `--strict-all` 为准。

## 脚本模式与互斥说明

四个运行模式**互相排斥，每次只能选一个**（同时传入会报参数错误）：

- **默认全量体检（有无 Git 均可）**：`python skills/workspace-file-hygiene/scripts/check_file_hygiene.py [--scan DIR] [--json]`
- **Git 工作区增量巡检**：`python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --worktree [--strict-flat | --strict-all]`（无 Git 时自动回退轻量文件扫描）
- **Git `pre-commit` 提交钩子**：`python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --staged [--strict-flat | --strict-all]`
- **写前单路径校验（`PreToolUse`）**：`python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --check-path <target-path>`

退出码：`0` 通过（或仅 warning）、`1` 存在阻断性 error、`2` 路径不存在或非目录/参数错误。

## Hook 三件套与存量安全整治

- **Hook 三件套**：`PreToolUse`（`--check-path` 写前硬拦截）+ `PostToolUse`（写后跑检查并回注错误自纠）+ `Stop`（确认退出码 `0` 且产物真实落盘）。
- **常用骨架**：Python 服务（`src/<domain>/`、`tests/<domain>/`、`scripts/<purpose>/`、`docs/{architecture,api,guides,reports}/`）；数据分析（`data/{raw,processed}/`、`notebooks/`、`src/`、`output/`）；前端（`src/{components,pages,services,hooks,types}/`、`public/`）；脚本集（`scripts/`、`lib/`、`configs/`）；纯文档（`docs/`、`assets/images/`、`templates/`）。
- **存量整治红线**：默认 DryRun（先 `--scan . --json` 输出映射表等确认）；待删文件先移入 `_trash_<YYYYMMDD>/` 缓冲次日再删；**严禁自动删除 git-tracked 文件与配置**；移动后修复全部 `import`/`#include`/Markdown 相对链接并重跑校验。
- **单次绕过**：POSIX `ALLOW_FILE_HYGIENE=1 git commit ...` ｜ PowerShell `$env:ALLOW_FILE_HYGIENE="1"; git commit ...`
