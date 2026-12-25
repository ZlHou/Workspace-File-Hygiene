<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/ZlHou/Workspace-File-Hygiene@main/skills/workspace-file-hygiene/assets/icon-readme.png" alt="AI代码文件结构规范 icon" width="128" height="128" />
</p>

<p align="center">
  中文 | <a href="README.en.md">English</a>
</p>

# AI代码文件结构规范（Workspace File Hygiene v3.2.4）

AI 代码与文档目录卫生规范插件 / Agent Skill（**文件系统优先**，有无 Git 均可直接运行）。覆盖提示层（`AGENTS.md` 嵌套规则）、验证层（`pre-commit` / `--json` CI 门禁）与强制层（Hook 三件套说明），拦截纯数字命名（`1.py`、`2.md`）、`tmpclaude-*`、开头/后缀序号、重复副本（`report(1).md`）、临时文件、产物层污染、根目录散落与过深层级，并对空目录、重复内容与低内聚目录给出结构化提示。

**同时兼容**：DeepSeek Harness (**DSH**)、**Claude Code**、**Codex**、**Antigravity (`agy`)**、**OpenCode**，并附 GitHub Copilot / Cursor 规则接入说明。

## 目录结构

```text
workspace-file-hygiene/
├── .claude-plugin/
│   └── plugin.json                        # Claude Code 与 DSH Marketplace 通用清单 (v3.2.4)
├── package.json                           # DSH npm bundle 清单 (dsh.bundle.patch)
├── cordis.patch.yml                       # DSH Cordis insert 补丁层
├── lib/
│   └── index.js                           # 零依赖 ESM Cordis 插件入口
├── scripts/
│   └── test_dsh_compat.mjs                # 多版本 DSH 自动化兼容性测试脚本
├── skills/
│   └── workspace-file-hygiene/
│       ├── SKILL.md                       # 跨宿主标准 Agent Skill 主指令 (v3.2.2)
│       ├── scripts/
│       │   └── check_file_hygiene.py      # 零依赖、文件系统优先检查脚本 (v3.2.2)
│       └── assets/
│           ├── AGENTS_hygiene_snippet.md  # 项目常驻规则片段
│           ├── icon-readme.png            # 256×256 轻量图标 (~33 KiB，用于 npm/DSH 元信息与 README)
│           └── icon.png                   # 1024×1024 高清母图
├── README.md
├── README.en.md
└── LICENSE
```

## 多平台安装方式

- **DSH（npm bundle 插件，推荐）**：`dsh plugin add workspace-file-hygiene`（或指定 profile：`dsh plugin --profile <name> add workspace-file-hygiene`）。本地 tarball 安装：`dsh plugin add ./workspace-file-hygiene-3.2.4.tgz`。
- **DSH（插件 UI）**：Plugins → Add plugin，填入仓库 URL 或本地路径（原生识别 `.claude-plugin/plugin.json`、`package.json` 与 `skills/`）。
- **DSH / Codex / Antigravity (`agy`)（Skill）**：拷入 `<project>/.agents/skills/workspace-file-hygiene` 三端共用。
- **Claude Code**：`claude --plugin-dir ./workspace-file-hygiene` 或拷入 `~/.claude/skills/workspace-file-hygiene`。
- **OpenCode**：拷入 `.opencode/skills/workspace-file-hygiene` 或 `~/.config/opencode/skills/workspace-file-hygiene`。

## 发布到 npm 与 DSH 兼容性测试

本仓库已配置 GitHub Actions **npm Trusted Publishing（OIDC + Provenance）**（[.github/workflows/publish.yml](.github/workflows/publish.yml)），创建新的 GitHub Release（如 `v3.2.4`）即可自动发布到 npm。

```bash
# 本地打包并检查 tarball 内容
npm pack

# 手动发布（如需首次本地发布）
npm login
npm publish --access public

# 运行 DSH 代表性版本兼容矩阵（安装 -> plugin add -> --dump-config -> SkillRegistry 挂载与卸载）
node scripts/test_dsh_compat.mjs

# 扫描 npm 上全部已发布的 @deepseek-ai/dsh 版本
node scripts/test_dsh_compat.mjs --all
```

### 已实测 DSH 兼容性矩阵（Node `v22.23.5`，全量 57 个已发布版本）

全量执行 `node scripts/test_dsh_compat.mjs --all` 覆盖 npm 上 `0.0.1-rc.1` ~ `0.4.0-alpha.1` 共 **57 个版本**：
- **53 / 57 完全通过**（`install`、`dsh plugin add`、`--dump-config`、`SkillRegistry` 挂载/读取/卸载全部 `pass`）。
- 仅 **4 个历史版本**在宿主侧失败（均非本插件本身问题）：
  - `0.0.1-rc.1`：`install` 阶段依赖解析失败
  - `0.0.1-rc.2`：`install` 阶段报 `No authorization header was set for the request.`
  - `0.1.6-alpha.1`：`dsh plugin add` 在 `@deepseek-ai/dsh/lib/bin.js:168:23` 异常退出
  - `0.2.3-alpha.1`：`dsh plugin add` 在 `@deepseek-ai/dsh/lib/bin.js:25:33` 异常退出

代表性分水岭版本结果：

| DSH 版本 | DSH `engines.node` | Install | `plugin add` | `--dump-config` | Runtime Mount |
| --- | --- | --- | --- | --- | --- |
| `0.0.1-rc.5` | - | pass | pass | pass | pass |
| `0.1.0-rc.8` | - | pass | pass | pass | pass |
| `0.2.0-rc.2` | - | pass | pass | pass | pass |
| `0.2.2-rc.5` | `>=24.9.0` | pass | pass | pass | pass |
| `0.2.3-alpha.4` | `^24.22.3 \|\| >=26.13.1` | pass | pass | pass | pass |
| `0.3.0-rc.4` (`latest`) | `^24.22.3 \|\| >=26.13.1` | pass | pass | pass | pass |
| `0.3.0-rc.5` (`next`) | `^24.22.3 \|\| >=26.13.1` | pass | pass | pass | pass |
| `0.4.0-alpha.1` (`alpha`) | `^24.22.3 \|\| >=26.13.1` | pass | pass | pass | pass |

> 说明：本插件本身为零依赖纯 ESM JavaScript（无 `prepare` 构建脚本），且不锁定 `@deepseek-ai/*` peer 版本范围；上述 `engines.node` 约束来自 `@deepseek-ai/dsh` 宿主自身。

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
