<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/ZlHou/Workspace-File-Hygiene@main/skills/workspace-file-hygiene/assets/icon-readme.png" alt="AI代码文件结构规范 icon" width="128" height="128" />
</p>

<p align="center">
  中文 | <a href="README.en.md">English</a>
</p>

<h1 align="center">AI代码文件结构规范（Workspace File Hygiene v3.2.8）</h1>

<p align="center">
  <a href="https://www.npmjs.com/package/workspace-file-hygiene"><img src="https://img.shields.io/npm/v/workspace-file-hygiene?style=flat-square&color=0969da" alt="npm version" height="20" /></a>
  <a href="https://www.npmjs.com/package/workspace-file-hygiene"><img src="https://img.shields.io/npm/dt/workspace-file-hygiene?style=flat-square&color=1a7f37" alt="npm downloads" height="20" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/npm/l/workspace-file-hygiene?style=flat-square&color=0969da" alt="license" height="20" /></a>
  <a href="https://github.com/ZlHou/Workspace-File-Hygiene/commits/main"><img src="https://img.shields.io/github/last-commit/ZlHou/Workspace-File-Hygiene?style=flat-square&color=8250df" alt="last commit" height="20" /></a>
  <br />
  <img src="https://img.shields.io/badge/dependencies-0-1a7f37?style=flat-square" alt="zero dependencies" height="20" />
  <img src="https://img.shields.io/badge/DSH-58%2F62%20versions-0969da?style=flat-square" alt="DSH compatibility" height="20" />
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-57606a?style=flat-square" alt="supported platforms" height="20" />
  <a href="https://dsh-plugin.org/plugins/zlhou/workspace-file-hygiene"><img src="https://dsh-plugin.org/badges/listed.svg" alt="Listed on dsh-plugin.org" height="20" /></a>
</p>

AI 代码与文档目录卫生规范插件 / Agent Skill（**文件系统优先**，有无 Git 均可直接运行）。覆盖提示层（`AGENTS.md` 嵌套规则）、验证层（`pre-commit` / `--json` CI 门禁）与强制层（Hook 三件套说明），拦截纯数字命名（`1.py`、`2.md`）、`tmpclaude-*`、开头/后缀序号、重复副本（`report(1).md`）、临时文件、产物层污染、根目录散落与过深层级，并对空目录、重复内容与低内聚目录给出结构化提示。

**同时兼容**：DeepSeek Harness (**DSH**)、**OpenClaw**、**Claude Code**、**Codex**、**Antigravity (`agy`)**、**OpenCode**，并附 GitHub Copilot / Cursor 规则接入说明。

## Trust Signals（安装、权限与可信信息）

| 维度 | 说明 |
| --- | --- |
| **安装命令（Install）** | DSH：`dsh plugin add workspace-file-hygiene`（指定 profile：`dsh plugin --profile web add workspace-file-hygiene`）<br>OpenClaw：`openclaw plugins install npm:workspace-file-hygiene` |
| **支持 Profile（Supported Profiles）** | 支持任意挂载 `ctx.skills` 服务的 DSH profile（如 `web`、`headless`、`default` / 自定义 profile）；仅注入本技能，不影响其他插件 |
| **许可证（License）** | [MIT](LICENSE) |
| **安全与依赖** | **0 运行时依赖**、无安装期构建脚本、无压缩/混淆代码 |
| **权限边界（Permissions）** | - DSH / OpenClaw 插件运行时：**无文件读取/写入、无网络请求、无子进程调用、无环境变量读取**，仅注册静态技能说明<br>- 校验脚本 [check_file_hygiene.py](skills/workspace-file-hygiene/scripts/check_file_hygiene.py)：仅在用户、Agent 或 Hook 显式调用时执行**只读**目录遍历与命名检查，不会自动删除或修改文件 |
| **界面截图（Screenshots）** | 本插件为无界面（headless）Skill / 规则插件，不注入自定义 Web UI 面板（顶部图标即插件商店图标） |
| **兼容性说明（Compatibility）** | - DSH：已实测 `0.0.1-rc.1` ~ `0.4.1-alpha.1` 共 **62 个已发布版本**，**58 / 62 完全通过**（详见下方兼容性表）<br>- OpenClaw：提供原生 `openclaw.plugin.json` 与 `lib/openclaw.js`（`skills: ["./skills"]`）<br>- 宿主 Node 要求：本插件无硬性版本锁，表中的 `engines.node` 来自 `@deepseek-ai/dsh` 宿主<br>- 其他宿主：兼容 Claude Code、Codex、Antigravity (`agy`)、OpenCode<br>- 校验脚本：兼容 Windows / Linux / macOS，纯标准库 Python |

## 安装方式

### 方式一：通过 Agent 对话安装（推荐）

直接对你的 AI Agent（DSH、OpenClaw、Claude Code、Codex、Antigravity、OpenCode 等）发送以下指令即可自动完成安装：

```text
请帮我安装 workspace-file-hygiene 插件（https://github.com/ZlHou/Workspace-File-Hygiene），如果当前环境支持 DSH 插件请优先使用 dsh plugin add workspace-file-hygiene；如果是 OpenClaw 请使用 openclaw plugins install npm:workspace-file-hygiene；否则将其作为 Skill 安装到当前项目的 .agents/skills/ 目录。
```

### 方式二：通过 npm / CLI 安装

```bash
# DSH 插件安装（推荐）
dsh plugin add workspace-file-hygiene
# 或指定 profile
dsh plugin --profile web add workspace-file-hygiene

# OpenClaw 原生插件安装
openclaw plugins install npm:workspace-file-hygiene

# 直接通过 npm 下载包
npm install workspace-file-hygiene
```

> DSH 用户也可在 **Plugins → Add plugin** 中直接搜索/填入 `workspace-file-hygiene` 或本仓库地址。

## DSH 兼容性说明

覆盖 `0.0.1-rc.1` ~ `0.4.1-alpha.1` 共 **62 个已发布版本**（Node `v22.23.5`）：
- **58 / 62 完全通过**（安装、加载、配置合入与技能注册均正常）。
- 仅 **4 个历史版本**存在宿主侧已知问题（均非本插件本身问题）：
  - `0.0.1-rc.1`：宿主安装依赖解析失败
  - `0.0.1-rc.2`：宿主安装报 `No authorization header was set for the request.`
  - `0.1.6-alpha.1`：宿主 `dsh plugin add` 异常退出（`lib/bin.js:168:23`）
  - `0.2.3-alpha.1`：宿主 `dsh plugin add` 异常退出（`lib/bin.js:25:33`）

代表性版本结果：

| DSH 版本 | DSH `engines.node` | 状态 |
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

> 说明：本插件为零依赖纯 ESM JavaScript，不锁定 `@deepseek-ai/*` 版本范围；上表 `engines.node` 约束来自 `@deepseek-ai/dsh` 宿主自身。

## 校验脚本用法（兼容 Windows / Linux / macOS）

> 注意：`--scan`、`--worktree`、`--staged`、`--check-path` 四个模式**互相排斥**，每次只传一个。

```bash
# 默认全量体检当前目录（文件系统优先，有无 Git 均可）
python skills/workspace-file-hygiene/scripts/check_file_hygiene.py

# 指定目录体检并输出结构化 JSON 报告（重复文件仅检测 >= 64 字节且含 path + related_paths 数组）
python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --scan path/to/project --json

# 工作区增量巡检（无 Git 目录自动回退轻量文件扫描，跳过 empty-dir/duplicate-content 噪音）
python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --worktree

# Git pre-commit 钩子（仅检查本次新增/复制的暂存文件）
python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --staged

# 写前单路径校验（接入 PreToolUse 钩子）
python skills/workspace-file-hygiene/scripts/check_file_hygiene.py --check-path src/auth/1.py
```

### 规则级别与严格选项

- **默认阻断（`error`，exit 1）**：`root-stray`、`temp-file`、`output-layer-polluted`、`pure-numeric`、`copy-parens`、`leading-number`、`version-suffix`、`max-depth`。
- **默认提示（`warning`，exit 0）**：`cohesion-cluster`、`cohesion-mixed-languages`、`empty-dir`、`duplicate-content`（仅检测 `>= 64` 字节文件，忽略 `__init__.py` / `.gitkeep` / `.keep`）、`gitignore-missing`、`gitignore-incomplete`。
- **`--strict-flat`**：**启用** `docs-flat` 阻断检查，并将 `cohesion-cluster`、`cohesion-mixed-languages` 升为 `error`。
- **`--strict-all`**：**包含 `--strict-flat`**，并将**全部** `warning`（含 `empty-dir`、`duplicate-content`、`cohesion-*`、`gitignore-*`）升为 `error`（同时传入两者等同于 `--strict-all`）。

退出码：`0` 通过（或仅 warning）、`1` 存在阻断性 error、`2` 目标路径不存在或非目录/参数错误。

## License

MIT

## DSH Plugin Listing

This project authorizes [DSH Plugin](https://dsh-plugin.org/) (`https://dsh-plugin.org/`) to list this repository and display its plugin information.

本项目授权 [DSH Plugin](https://dsh-plugin.org/) 收录本仓库并展示插件信息。
