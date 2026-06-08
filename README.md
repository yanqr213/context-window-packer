# context-window-packer

`context-window-packer` 是一个离线 CLI，用来为 Codex、Claude Code、Cursor、ChatGPT 等 AI coding agent 生成“上下文窗口打包计划”。它不会把文件简单拼接起来，而是扫描仓库或文件清单，在 token/字符预算内选择更值得交给 agent 的文件片段，并解释为什么选择或排除。

它适合那些你已经知道“上下文很重要”，但不想每次手工挑文件、浪费 token、误把生成物或敏感信息贴给远程模型的场景。

## 适用场景

- 给 AI agent 准备一次代码审查、重构、迁移或 bug 修复的上下文。
- 在 CI 中检查某个仓库能否安全地生成上下文计划。
- 为大型仓库生成可解释的“先给哪些文件”的建议。
- 用 manifest 只分析变更文件、核心模块或人工挑选的候选文件。
- 在提交给远程模型前发现明显的 secret 或个人信息。

## 快速开始

```bash
python -m pip install -e .
context-window-packer . --budget 8000 --format markdown --output reports/context-plan.md
```

也可以不安装命令，直接使用模块入口：

```bash
python -m context_window_packer . --budget 8000 --format manifest --output reports/context.manifest.txt
```

生成 JSON：

```bash
context-window-packer . --budget 12000 --format json --output reports/context-plan.json
```

生成可直接贴给 agent 的上下文包：

```bash
context-window-packer . --budget 8000 --format agent --output reports/agent-context-pack.md
```

生成标准 JSON context bundle，方便交给 `prompt-context-gate` 或其他工具继续检查：

```bash
context-window-packer . --budget 8000 --format bundle --output reports/context-bundle.json
```

生成可复用 manifest，用于下一轮精确打包：

```bash
context-window-packer . --budget 8000 --format manifest --output reports/context.manifest.txt
context-window-packer . --manifest reports/context.manifest.txt --budget 12000 --format bundle --output reports/context-bundle.json
```

只扫描清单中的文件：

```bash
context-window-packer . --manifest examples/manifest.txt --budget 6000
```

在 CI 或本地检查中使用：

```bash
context-window-packer . --config examples/rules.json --budget 8000 --check
```

`--check` 会在以下情况返回非零退出码：

- 发现 secret 或 PII。
- 没有选中任何文件。
- 候选文件总体超过预算，说明报告里存在被预算排除的内容。

## 规则配置

配置文件是 JSON。默认规则会跳过 `.git`、`node_modules`、`dist`、`build`、`cache`、`__pycache__` 等目录，并拒绝常见二进制和构建产物。

示例：

```json
{
  "allow": ["src/**", "tests/**", "README.md", "pyproject.toml"],
  "deny": ["*.png", "*.lock", "dist/**"],
  "important": ["src/**/cli.py", "src/**/selector.py"],
  "extension_weights": {
    ".py": 1.4,
    ".md": 1.0
  },
  "path_weights": {
    "src/**": 1.4,
    "tests/**": 1.0
  },
  "duplicate_threshold": 0.9,
  "max_file_bytes": 256000,
  "summary_items": 5
}
```

字段说明：

- `allow`：如果设置，只有匹配这些 glob 的路径会进入候选。
- `deny`：匹配后排除，适合二进制、生成物、锁文件或本地配置。
- `important`：命中后提高权重，适合 CLI 入口、核心业务模块、协议定义等。
- `extension_weights`：按扩展名调整权重。
- `path_weights`：按路径 glob 调整权重。
- `duplicate_threshold`：近重复压制阈值，默认 `0.9`。
- `max_file_bytes`：单文件最大字节数。
- `summary_items`：摘要最多提取多少个定义或关键行。
- `excerpt_chars`：报告中为选中文件展示的短摘片段字符数。

## 预算策略

工具使用无 tokenizer 依赖的粗略估算：结合词/符号数量和字符数估计 token。选择阶段会按“重要性得分 / token 成本”排序，优先选择高价值、低成本的文件；如果文件放不进剩余预算，会被排除并记录原因。

预算不是模型的精确上限。建议把 `--budget` 设置为真实上下文窗口的 60% 到 80%，给你的 prompt、agent 指令和交互余量留空间。

## 输出解释

Markdown、JSON、agent pack、bundle 和 manifest 输出都包含或保留：

- `budget` 与已使用 token。
- 选中文件、估算 token、得分、摘要、入选原因。
- 选中文件的短摘片段，方便快速判断是否值得把完整文件交给 agent。
- 排除文件与排除原因，例如 allow 未命中、deny 命中、重复、超预算、文件过大。
- secret/PII findings，片段会被基础脱敏。
- warnings，用于提示空选择、敏感发现、候选集超预算等状态。

这份报告的推荐用法是：先给 agent 选中文件，再按排除原因判断是否需要手动补充某个被预算排除的文件。

`--format agent` 会生成更紧凑的 Markdown，包括复制顺序、安全提醒、被预算排除但可能相关的文件，以及一段可直接给 Codex / Claude Code / Cursor 使用的 prompt starter。

`--format bundle` 会生成标准 JSON context bundle，包含已选文件的完整内容，以及预算、warnings 和安全 finding 元数据。它适合接到 `prompt-context-gate`：

```bash
context-window-packer . --manifest examples/manifest.txt --budget 8000 --format bundle --output reports/context-bundle.json
prompt-context-gate check reports/context-bundle.json -r context-rules.json -f markdown
```

`--format manifest` 会生成一份可直接复用的清单文件：非注释行是已选中的上下文文件；预算外但可能相关、近重复或有安全 finding 的文件会以注释保留，方便人工取消注释后进入下一轮打包。

## CI 用法

仓库内置 GitHub Actions 工作流，会在 Python 3.9 到 3.12 上运行测试：

```bash
python -m unittest discover -s tests
```

你也可以把 CLI 放进自己的 CI：

```bash
context-window-packer . --config examples/rules.json --budget 10000 --format json --output reports/context-plan.json --check
context-window-packer . --config examples/rules.json --budget 10000 --format agent --output reports/agent-context-pack.md
context-window-packer . --config examples/rules.json --budget 10000 --format bundle --output reports/context-bundle.json
context-window-packer . --config examples/rules.json --budget 10000 --format manifest --output reports/context.manifest.txt
```

`--check` 适合防止明显敏感内容进入上下文准备流程。它不是合规审计工具。

## 限制

- token 估算是近似值，不等同于任何具体模型 tokenizer。
- 当前版本按文件级别选择，不做 AST 级切片或函数级抽取。
- secret/PII 扫描是基础正则发现，不能覆盖所有凭据、密钥格式或地区性个人信息。
- 近重复压制基于文本 shingles，不能理解语义等价。
- 二进制文件不会被解析，图片、PDF、压缩包等默认排除。

## 维护说明

- 运行时优先使用 Python 标准库，减少安装阻力。
- 保持 Python 3.9 兼容，不使用仅在更新版本才适合运行时求值的类型提示语法。
- 修改选择策略或报告结构时，请同步更新测试和 README。
- 发布前运行 `python -m unittest discover -s tests`，并用 `examples/rules.json` 生成一次 Markdown 和 JSON 报告进行人工检查。

---

# English

`context-window-packer` is an offline CLI for building context window packing plans for AI coding agents such as Codex, Claude Code, Cursor, and ChatGPT. Instead of concatenating files, it scans a repository or manifest, selects the most useful files within a token or character budget, and explains why each file was selected or excluded.

## Use Cases

- Prepare focused context for code review, refactoring, migration, or bug fixing.
- Run a CI check before creating context for a remote model.
- Generate an explainable recommendation for which files to share first in a large repository.
- Analyze only changed files or hand-picked files through a manifest.
- Catch obvious secrets or personal data before sharing code with an agent.

## Quick Start

```bash
python -m pip install -e .
python -m context_window_packer . --budget 8000 --format manifest --output reports/context.manifest.txt
context-window-packer . --budget 8000 --format markdown --output reports/context-plan.md
context-window-packer . --budget 12000 --format json --output reports/context-plan.json
context-window-packer . --budget 8000 --format agent --output reports/agent-context-pack.md
context-window-packer . --budget 8000 --format bundle --output reports/context-bundle.json
context-window-packer . --budget 8000 --format manifest --output reports/context.manifest.txt
context-window-packer . --manifest examples/manifest.txt --budget 6000
context-window-packer . --config examples/rules.json --budget 8000 --check
```

`--check` exits with a non-zero status when sensitive findings are present, no files are selected, or the candidate set exceeds the configured budget.

## Rule Configuration

Rules are provided as JSON. By default, the scanner skips directories such as `.git`, `node_modules`, `dist`, `build`, `cache`, and `__pycache__`, and denies common binary or generated file patterns.

Supported fields:

- `allow`: optional glob allowlist. When set, only matching paths are considered.
- `deny`: glob denylist.
- `important`: glob patterns that boost file priority.
- `extension_weights`: weight multipliers by file extension.
- `path_weights`: weight multipliers by path glob.
- `duplicate_threshold`: near-duplicate suppression threshold.
- `max_file_bytes`: maximum size for a single file.
- `summary_items`: maximum number of definitions or key lines in summaries.
- `excerpt_chars`: short selected-file excerpt length shown in reports.

See `examples/rules.json` for a complete configuration.

## Budget Strategy

The tool uses a dependency-free rough token estimate based on words, symbols, and character count. Selection ranks files by relevance score divided by estimated token cost. High-value, low-cost files are selected first. Files that do not fit the remaining budget are excluded with an explicit over-budget reason.

For real agent workflows, set `--budget` to around 60% to 80% of the model context you plan to use, leaving room for instructions, conversation, and follow-up context.

## Output Explanation

Markdown, JSON, agent pack, and bundle outputs include:

- Budget and used token estimate.
- Selected files with token estimate, score, summary, and inclusion reasons.
- Short excerpts for selected files, so you can quickly decide whether to provide the full file to an agent.
- Excluded files with reasons such as allow miss, deny match, duplicate, over budget, or too large.
- Secret and PII findings with basic redaction.
- Warnings for empty selection, sensitive findings, and over-budget candidate sets.

Use the selected list as the first context bundle for your agent, then inspect excluded reasons to decide whether to manually add anything.

`--format agent` produces a compact Markdown handoff with copy order, safety notes, over-budget files that may still matter, and a prompt starter for Codex, Claude Code, Cursor, or custom coding agents.

`--format bundle` produces a standard JSON context bundle with full selected-file contents plus budget, warning, and safety-finding metadata. It is designed to feed tools such as `prompt-context-gate`:

```bash
context-window-packer . --manifest examples/manifest.txt --budget 8000 --format bundle --output reports/context-bundle.json
prompt-context-gate check reports/context-bundle.json -r context-rules.json -f markdown
```

`--format manifest` writes a reusable manifest file. Non-comment lines are selected context files that can be passed back with `--manifest`; over-budget, near-duplicate, and safety-finding files are preserved as comments so a human can uncomment them for a second pass.

## CI Usage

The included workflow runs unit tests on Python 3.9 through 3.12:

```bash
python -m unittest discover -s tests
```

For your own repository:

```bash
context-window-packer . --config examples/rules.json --budget 10000 --format json --output reports/context-plan.json --check
context-window-packer . --config examples/rules.json --budget 10000 --format agent --output reports/agent-context-pack.md
context-window-packer . --config examples/rules.json --budget 10000 --format bundle --output reports/context-bundle.json
context-window-packer . --config examples/rules.json --budget 10000 --format manifest --output reports/context.manifest.txt
```

## Limitations

- Token estimates are approximate and are not tied to a specific model tokenizer.
- Selection is currently file-level, not AST-level or function-level.
- Secret and PII scanning is regex-based and cannot replace a dedicated security or compliance scanner.
- Near-duplicate suppression is text-based and does not detect semantic equivalence.
- Binary files are not parsed and are excluded by default.

## Maintenance

- Keep runtime dependencies light and standard-library first.
- Maintain Python 3.9 runtime compatibility.
- Update tests and documentation when changing selection behavior or report structure.
- Run the full unit test suite before release.
