# find-my-session
> 🌐 [English README](README.md)

[![CI](https://github.com/SomeNoneAI/find-my-session/actions/workflows/ci.yml/badge.svg)](https://github.com/SomeNoneAI/find-my-session/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/SomeNoneAI/find-my-session/badge)](https://scorecard.dev/viewer.html?url=github.com/SomeNoneAI/find-my-session)
[![PyPI](https://img.shields.io/pypi/v/find-my-session.svg)](https://pypi.org/project/find-my-session/)
[![Python 3.9–3.14](https://img.shields.io/badge/python-3.9%E2%80%933.14-blue.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

面向编程 agent 的本地、只读会话查找与接力工具，以两种形态发布，共享同一个 `fms_lib` 核心：

- **find-my-session-skill** —— 面向 agent 的 skill（`fms` CLI）：跨 harness 找到目标会话，输出低 token 的接力摘要，而不是整份 transcript。
- **find-my-session-ui** —— 面向人类的浏览器面板，读取同一批会话存储。

某个 harness 的额度用完后，你通常还记得“在做什么”，却不记得会话存在哪里。`fms` 用一条紧凑命令回答这个问题。

![在终端中运行 fms search 与 fms show](docs/assets/demo.svg)

![对单个会话的用户输入计数并分页](docs/assets/prompts-paging.svg)

![find-my-session 浏览器面板，读取合成会话存储](docs/assets/ui.png)

截图使用合成 fixture 数据。

## 直接对 agent 说话

装好 skill 之后，不用记 `fms` 参数，直接用自然语言跟 agent 说就行：

- `/find-my-session 找到 claude-code 最近的一个会话，继续那个任务`
- `/find-my-session find the most recent claude-code session and continue that task`
- `/find-my-session 额度用完了，在 claude-code 里找昨天关于鉴权的那次会话并接力`
- `/find-my-session search my claude-code sessions about token refresh and show the handoff digest`
- `/find-my-session 列出这个项目最近一次 claude-code 会话里我提过的所有需求`

agent 会自己选 harness，跑 `search` / `latest` / `show` / `prompts`，然后继续干活。


## 支持的 harness

已有二十三个可用适配器，另有一个在计划中。实测版本、端与注意事项见[兼容矩阵](docs/compatibility.md)；各 harness 的存储细节见 [references/](skills/find-my-session/references/)。

| Harness | 引用前缀 | 默认目录 |
| --- | --- | --- |
| Qoder CN | `qoder-cn` | `~/.qoder-cn` |
| Qoder（国际版） | `qoder` | `~/.qoder` |
| Kimi Code | `kimi-code` | `~/.kimi-code` |
| Kiro | `kiro` | `~/.kiro/sessions` |
| ZCode | `zcode` | `~/.zcode` |
| CodeArts Agent | `codearts-agent` | `~/.codeartsdoer` |
| ChatGPT Codex | `codex` | `~/.codex` |
| DeepSeek Harness | `deepseek` | `~/.dsh` |
| Claude Code | `claude-code` | `~/.claude` |
| Cline | `cline` | `~/.cline` |
| Grok Build | `grok-build` | `~/.grok` |
| WorkBuddy AI | `workbuddy` | `~/.workbuddy-ai` |
| WorkBuddy（国内版） | `workbuddy-cn` | `~/.workbuddy` |
| Antigravity | `antigravity` | `~/.gemini/antigravity` |
| Antigravity CLI | `antigravity-cli` | `~/.gemini/antigravity-cli` |
| MiniMax Code | `minimax-code` | `~/.minimax/v2` |
| Cursor | `cursor` | `~/.cursor/projects` |
| OpenCode | `opencode` | `~/.local/share/opencode` |
| Gemini CLI | `gemini-cli` | `~/.gemini` |
| Qwen Code | `qwen` | `~/.qwen` |
| Pi | `pi` | `~/.pi/agent/sessions` |
| Oh My Pi | `omp` | `~/.omp/agent/sessions` |
| CodeBuddy CN（国内版） | `codebuddy-cn` | `CodeBuddy CN/codebuddy-sessions.vscdb` |
| Cline（VS Code 扩展） | `cline-vscode`（计划中） | VS Code globalStorage |

OpenCode 会话搜索与回读支持旧版和 V2 的 SQLite 消息表。

### 已验证无法支持的 harness

这些条目不是计划中的适配器，也不会出现在 `fms harnesses` 中。

| Harness | 已实测端与版本 | 无法支持的原因 |
| --- | --- | --- |
| Gemini 桌面端 | Gemini macOS `1.150.3.1601` | 没有可读取的明文会话数据源：`ChatInfo2.store` 中的标题和消息正文使用 AES-GCM 加密，密钥由 Keychain 管理；`~/.gemini/tasks/` 只有任务工作区、备份和计划产物，没有完整转录。因此无法可靠恢复标题、用户提示词和接力摘要。该存储与 Gemini CLI、Antigravity 相互独立。 |
| Trae | Trae macOS `3.6.13` | `ModularData/ai-agent/database.db` 没有 SQLite 文件头，熵约为 8.0，符合加密存储特征。`session_memory_*.jsonl` 只是生成的意图、操作和结果摘要，不是会话转录，因此无法还原完整的用户提示词和助手回复。 |
| Trae CN | Trae CN macOS `3.4.17` | `ModularData/ai-agent/database.db` 同样为加密形态。现有 JSONL 只是生成的记忆摘要，或仅含 ID 与摘要哈希的收件箱路由记录，不含消息正文，因此无法还原完整的用户提示词和助手回复。 |

## 环境要求

- Python 3.9 或更高版本；macOS 或 Linux。Python 3.9 已在上游停止维护，0.2 计划要求 3.10+（见 [ROADMAP.md](ROADMAP.md)）。
- 无第三方 Python 依赖
- 压缩存储（`codex` 的 `.jsonl.zst`、`deepseek` 的 `.zstd`）需要 zstd 解码器：Python 3.14+ 或 `zstd` 命令行；两者都没有时会跳过这些会话
- Windows 有实验性、非阻塞的 CI 任务，但尚不支持；见 [ROADMAP.md](ROADMAP.md)

## 安装

### CLI 与 UI 命令

`pipx install find-my-session` 会从 PyPI 安装 `fms`、`fms-ui` 与 `find-my-session` 三个命令。最后一个供 MCP 客户端和注册表按包名启动 MCP stdio server；人类用户日常使用 `fms` CLI。若要运行未发布的提交，改用 Git 安装：`pipx install git+https://github.com/SomeNoneAI/find-my-session.git`。用 `pipx upgrade find-my-session` 升级，用 `pipx uninstall find-my-session` 卸载。使用 `uv` 时，`uvx --from find-my-session fms ...` 可以直接运行 PyPI 版本而无需永久安装。

### 面向 agent：skill

1. **Release ZIP**：每个 GitHub Release 会发布 `find-my-session-skill.zip`。从 [latest release](https://github.com/SomeNoneAI/find-my-session/releases/latest) 下载后安装到你的 harness（例如解压到 `~/.claude/skills` 给 Claude Code 用，或链接到 harness 的 skills 目录）。
2. **源码检出**：

   ```bash
   git clone https://github.com/SomeNoneAI/find-my-session.git
   cd find-my-session
   ln -s "$PWD/skills/find-my-session" ~/.claude/skills/find-my-session   # Claude Code；其他 harness 请调整路径
   ```

   检出后也可以直接运行 `python3 skills/find-my-session/scripts/fms`，或运行 `python3 tools/build_artifacts.py` 自行构建 `dist/find-my-session-skill.zip`。删除 harness skills 目录中的软链即可卸载链接安装的 skill。

### 面向人类：UI 面板

1. **Release ZIP**：从 [latest release](https://github.com/SomeNoneAI/find-my-session/releases/latest) 下载 `find-my-session-ui.zip`，解压后在目录中运行 `python3 fms-ui`（若解压工具保留执行权限，也可运行 `./fms-ui`）。替换该目录即可升级，删除即可卸载。
2. **pipx**：上面的 pipx 安装同样提供 `fms-ui` 命令。
3. **源码检出**：直接运行 `fms_ui/fms-ui`（用 `--no-browser --port 8765` 可指定端口且不自动打开浏览器）。

面板会在 `127.0.0.1` 启动只读服务，提供关键词与元数据筛选、会话概览、用户输入分页、最近对话和可复制的会话引用。静态前端只走同源 JSON API，不需要 Node.js 或任何外部资源。界面默认跟随本机语言，也可显式切换中/英文；主题默认跟随系统浅色/深色偏好，也可手动切换，深色使用非纯黑配色。前端使用 Vue 3 + TypeScript + Vite 构建；Node.js 仅在开发 `fms_ui/frontend/` 源码时需要，运行面板本身不需要。

## 快速开始

```bash
fms harnesses                                   # 列出可用与计划中的 harness
fms search "额度 接力" --harness claude-code      # 按关键字查找会话
fms latest --harness claude-code --cwd .        # 当前仓库最近一次的会话
fms show claude-code:c1a0de01                   # 低 token 接力摘要
fms prompts claude-code:c1a0de01 --count        # 先统计用户输入，再用 --limit/--offset 分页
fms resume claude-code:e1a2b3c4 --exec          # 直接跳回某个会话
fms stats --since 7d                            # 跨 harness 的 token/费用汇总
```

搜索建议显式指定 `--harness`；省略 query 即列出最近会话。归档会话默认不参与 `search`/`latest`，除非传入 `--include-archived`。`show` 全程只读，并会输出原始文件路径；摘要不够时，agent 可以再去 grep 原文件。

## 命令

| 命令 | 用途 |
| --- | --- |
| `fms harnesses` | 列出可用、计划中的 harness、形态和目录。 |
| `fms search [query ...]` | 按关键字搜索会话元数据；省略 query 即列出最近会话。 |
| `fms latest` | 返回最近一个匹配会话。 |
| `fms show <ref>` | 输出单个会话的接力摘要。 |
| `fms prompts <ref>` | 列出单个会话的全部用户输入，支持计数、分页与排序。 |
| `fms mcp` | 在 stdio 上运行 Model Context Protocol 服务器：把 harnesses/search/latest/show/prompts/stats/doctor 暴露为只读 MCP 工具。见 [docs/mcp.md](docs/mcp.md)。 |
| `fms stats [--harness] [--since] [--json]` | 汇总各 harness 自身记录的 token/费用；未记录 usage 的显示 `-`。 |
| `fms resume <ref> [--exec]` | 输出（用 `--exec` 则直接运行）在该 harness 中重新打开此会话的命令；未验证续接命令时回退为接力摘要。 |
| `fms doctor [--harness] [--json] [--fingerprint]` | 检查本地环境与存储（解码器可用性、目录可读性、各 harness 健康状况）；`--fingerprint` 额外输出不含内容的存储形态摘要，便于上报格式漂移。 |

## 常用选项

| 选项 | 适用命令 | 含义 |
| --- | --- | --- |
| `--harness NAME[,NAME]` | search, latest, stats, resume, show, prompts, doctor | 限定 harness，推荐用于提速和减少误匹配。 |
| `--cwd PATH` | search, latest | 匹配工作目录与 PATH 相同、包含或被包含的会话。 |
| `--since 7d` / `--since 2026-10-01` | search, latest | 按最后更新时间过滤。 |
| `--limit N` | search, latest, prompts | 限制结果或用户输入条数；`0` 表示不限。 |
| `--offset N` | prompts | 跳过前 N 条用户输入。 |
| `--order oldest/newest` | prompts | 分页顺序；条目仍保留原始时间序号。 |
| `--count` | prompts | 只输出用户输入总数。 |
| `--deep` | search, latest | 额外扫描完整 transcript；更慢，输出仍只有元数据。 |
| `--explain` | search, latest | 在 stderr 输出逐词评分明细。 |
| `--timeout SECONDS` | search, latest | deep 扫描 N 秒后停止并给出部分结果；`0` 表示不限。 |
| `--include-archived` | search, latest | 纳入归档会话。默认关闭。 |
| `--verbose` | search, latest | 在 stderr 警告被跳过的会话，不改变 stdout。 |
| `--messages N` / `--chars N` / `--summary-chars N` | show | 限制对话轮数、单条字符数与摘要字符数。 |
| `--json` | harnesses, search, latest, stats, resume, prompts, doctor | 结构化输出；`show` 使用 `--format json`。字段约定见 [docs/json-output.md](docs/json-output.md)。 |

会话引用格式为 `harness:session-prefix`（例如 `claude-code:c1a0de01`）；也接受受支持 harness 下的原始 transcript 路径。

### 用 fzf 交互选择

所有列表都是纯 TSV，接一条管道即可交互操作：

```bash
fms search --limit 0 | fzf | cut -f1 | xargs -I{} fms show {}
fms search --limit 0 --include-archived | fzf --with-nth=2,4 | cut -f1 | xargs -I{} fms resume {}
```

第二条命令会把选中的会话直接在其原 harness 中续接（需该 harness 有已验证的续接命令，见 `fms resume --help`）。共用同一存储的桌面端与 CLI 属于同一个引用空间，哪些端已实测见[兼容矩阵](docs/compatibility.md)。

## 隐私与安全

- 全部在本地运行，CLI 不发起任何网络请求。
- CLI 只读取会话文件与数据库，并以只读方式打开 SQLite 存储，绝不修改或删除会话内容。
- 搜索结果只含元数据；`show` 与 `prompts` 可能打印会话内容，请把输出与原始 transcript 同等对待。

## 开发与文档

- [CONTRIBUTING.md](CONTRIBUTING.md) —— 环境搭建、测试，以及如何新增或实测一个 harness。
- [docs/compatibility.md](docs/compatibility.md) —— 详细的逐 harness 兼容矩阵。
- [docs/faq.md](docs/faq.md) —— 5 分钟上手与最常见的"会话去哪了"解答。
- [ROADMAP.md](ROADMAP.md) —— 近期计划。
- [SECURITY.md](SECURITY.md) —— 支持版本与私密漏洞上报。
- [skills/find-my-session/references/](skills/find-my-session/references/) —— 各 harness 的存储 schema 与验证方法；新增 harness 请先读 [extending.md](skills/find-my-session/references/extending.md)。

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q core fms_ui skills/find-my-session/scripts tools tests
python3 tools/build_artifacts.py   # 重新构建 dist/find-my-session-skill(.zip) 与 dist/find-my-session-ui(.zip)
```

## 许可证

MIT，见 [LICENSE](LICENSE)。
