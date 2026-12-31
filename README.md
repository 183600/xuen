# xuen

**随机灵感词 × 外部 agent 研究循环**（TUI 模式 / 纯终端）

xuen 通过「从领域词库中纯随机抽取灵感词」＋「由外部 agent 思考」的方式，
模拟人类研究者的迭代研究流程。xuen 本身不调用任何模型，
仅负责循环组织、状态持久化、TUI 展示与轮次守卫。每一轮的思考内容
由外部 agent（如 opencode、claude、aider 等）根据提示词完成。

> **注意**：xuen 本身不调用任何 LLM。所有思考由外部 agent 完成。
> xuen 只负责循环组织、状态持久化、TUI 展示与轮次守卫。

## 核心概念

| 概念 | 说明 |
|---|---|
| **任务** | 整轮研究的总目标，可来自位置参数、`--task-file` 或交互输入 |
| **灵感词** | 每轮从领域词库中纯随机抽取的术语；抽样过程不调用模型 |
| **想法区** | `research.md` 中跨轮保留的 `IDEA` 区块，记录研究思路 |
| **产物区** | `research.md` 中跨轮保留的 `ARTIFACT` 区块，记录方案、伪代码、推导、实验设计等 |
| **外部 agent** | 由 `agent.command` 指定的 shell 命令，负责每轮的实际思考 |
| **轮次守卫** | 可选的进度保护层：每轮先保存候选快照，验证通过后才晋升为「当前最佳」 |

## 快速开始

1. **安装运行时依赖**：

   ```bash
   python -m pip install -r requirements.txt
   ```

2. **复制配置文件**：

   ```bash
   cp config.example.yaml config.yaml
   # 编辑 config.yaml，至少设置 `agent.command` 为实际使用的外部 agent 命令
   ```

3. **启动 xuen**：

   - **TUI 模式**（默认，带图形界面）：

     ```bash
     python main.py "你的研究任务"
     ```

   - **纯终端模式**（无需 textual）：

     ```bash
     python main.py "你的研究任务" --no-tui
     ```

   安装为命令行工具后直接使用：

   ```bash
   python -m pip install -e .
   xuen "你的研究任务"
   # 或
   python -m xuen "你的研究任务"
   ```

### 配置文件查找顺序

优先级（由高到低）：

1. `-c/--config` 指定的路径
2. 当前目录下的 `config.yaml`

配置文件自身必须存在。除 `agent.command` 外，其余字段均可省略。
若配置文件缺失，程序会提示并退出（退出码 2）。

**生效优先级**：命令行参数 > 配置文件 > 内置默认值。

最小可用配置：

```yaml
agent:
  command: 'opencode run "$prompt_file"'
```

完整字段请参考 `config.example.yaml`。

### 提示词占位符

`agent.command` 必须包含一个会被实际替换的占位符。xuen 在每轮启动 agent 之前，
会把任务、灵感词、当前想法区/产物区等信息拼成完整的提示词，并通过占位符
替换进 agent 的命令模板。占位符必须出现在实际执行命令的位置（而非仅出现在
注释、heredoc 正文或其他无法被 shell 安全展开的语境中），否则配置校验会报错。

可用的占位符：

- `$prompt`：整段提示词按 shell 语境转义后直接替换。
  - 受系统单参数长度限制（Linux 约 128KB），提示词随轮次增长时可能触达上限。
- `$prompt_file`：提示词写入工作区内的 `.prompt.XXXXXX.md` 临时文件，
  占位符替换为该文件的绝对路径。
  - 跨平台（Windows/macOS/Linux）行为一致。
  - 不受单参数长度限制，推荐使用此方式。
  - 运行结束后文件会被自动清理。

推荐配置：

```yaml
agent:
  # 推荐：提示词写入工作区临时文件，命令只接收路径
  command: "opencode run $prompt_file"
  # 可选：直接传入整段提示词（受系统单参数长度限制）
  # command: 'opencode run "$prompt"'
```

## 常见用法

```bash
# TUI 模式（默认，带界面）
python main.py "设计一个新的优化器"

# 纯终端输出（无 TUI 依赖）
python main.py "设计一个新的优化器" --no-tui

# 无限循环（TUI 下输入框为空时按 q 结束；纯终端模式用 Ctrl+C 中断）
python main.py "设计一个新的优化器" --iterations inf --pick 3

# 忽略旧词库，重新生成
python main.py "设计一个新的优化器" --regen-words

# 从任务文件读取（支持 UTF-8-BOM）
python main.py --task-file task.md --no-tui

# 使用轮次守卫，AI 评分阈值设为 8
python main.py "设计一个新的优化器" --rounds-verify ai --rounds-score 8

# 关闭轮次守卫，每轮直接覆盖状态（不做快照、验证与还原）
python main.py "设计一个新的优化器" --no-rounds

# 自定义配置文件
python main.py "设计一个新的优化器" -c my-config.yaml

# 查看帮助
python main.py "设计一个新的优化器" --help
```

任务可以是位置参数，也可以通过 `--task-file` 从 UTF-8-BOM 文件读取：

```bash
python main.py --task-file task.md --no-tui
```

两者不能同时使用。未提供任务时会从 stdin 交互询问。

### 最小示例

```bash
python examples/minimal_demo.py
```

示例用 `examples/mock_agent.py` 扮演外部 agent，演示「随机抽词 → 提示词渲染 → 候选快照 → 验证 → 晋升最佳」的完整流程。详见 `examples/README.md`。

## 工作流程

```text
python main.py "任务"
    │
    ├─ ① 解析命令行 → 读取配置 → 覆盖 → 校验
    ├─ ② 准备工作区：research.md + write_section.py 写入助手
    ├─ ③ 构建 ShellAgent：按 agent.command 模板调用
    ├─ ④ 启动轮次守卫：建立/恢复最佳基线
    │
    ├─ ⑤ 准备领域词库（仅 words.pick > 0 时）
    │      words.txt 存在且 reuse=true → 直接复用
    │      否则 → 外部 agent 生成 → 解析/清洗/去重 → 原子保存
    │
    └─ ⑥ 研究循环 × N 轮
          1. 随机抽词（不调用模型）
          2. 收集底部输入框的累计用户输入
          3. 拼提示词：extra_notes + 任务 + 轮次 + 灵感词 + 用户输入
             + 想法区/产物区 + 写入指令
          4. 调用外部 agent
          5. 重读 research.md，展示变化
          6. 轮次守卫：快照 → 验证 → 晋升或还原
```

各环节说明：

- **① 解析配置**：命令行参数覆盖配置文件字段，最终以内置默认值为底线。
- **② 准备工作区**：`research.md` 跨轮保留 IDEA/ARTIFACT 两个区块；`write_section.py`
  是供外部 agent 通过 shell 调用的写入助手。
- **③ 构建 ShellAgent**：根据 `agent.command` 模板渲染占位符（$prompt /
  $prompt_file）生成实际的 shell 命令。
- **④ 启动轮次守卫**：在第一轮启动时建立基线最佳；后续轮次根据
  `rounds.verify` 模式自动验证或等待评分。
- **⑤ 准备领域词库**：`words.txt` 为跨轮持久化的术语库。首次运行由外部
  agent 分批生成，之后若 `reuse=true` 则直接复用，通过 `--regen-words`
  强制重生成。
- **⑥ 研究循环**：每轮流程包括随机抽词、收集用户输入、拼提示词、调用 agent，
  读取状态变化、以及轮次守卫的快照/验证/晋升/还原决策。

## TUI 界面

默认界面从上到下依次显示以下区块（textual 实现，未安装 textual
或非终端时自动降级为纯终端输出）：

```text
┌─ 修改想法区 ──────────────────────────────┐
│ [修改想法区]                              │
│ <想法区最新内容>                          │
├─ 修改产物区 ──────────────────────────────┤
│ [修改产物区]                              │
│ <产物区最新内容>                          │
├─ 输出日志 ────────────────────────────────┤
│ 外部 agent 的 stdout/stderr 与循环消息    │
│ （自动滚动）                              │
├───────────────────────────────────────────┤
│ 状态栏                                    │
├───────────────────────────────────────────┤
│ 输入框                                    │
├───────────────────────────────────────────┤
│ 快捷键栏（q / Ctrl+C）                    │
└──────────────────────────────────────────┘
```

使用行为：

- 想法区/产物区被覆盖后，会显示 `[修改想法区]` / `[修改产物区]` 标题，
  紧随其后是该轮新写入的内容。
- 底部输入框：回车提交后内容入队，下一轮提示词中会以「【用户输入】」
  的形式带给外部 agent。
- 输入框为空时按 `q` 退出；`Ctrl+C` 会中断循环（退出码 130）。
- 未安装 `textual`，stdin/stdout 非终端，或显式指定 `--no-tui`，
  会自动降级为纯终端输出模式。

## 轮次守卫

外部 agent 每轮会**整体覆盖**想法区/产物区。轮次守卫在覆盖后保存
候选快照，只有验证通过的内容才晋升为「当前最佳」；
验证失败或待评分的候选会将 `research.md` 还原为当前最佳。

### 候选生命周期

```mermaid
stateDiagram-v2
    direction TB
    Best: 当前最佳（快照是权威）
    Cand: 候选快照（rounds/cand-<id>.md）
    Pend: 挂起（等待 verdicts.txt 补分）

    [*] --> Best: 启动时建立或恢复基线
    Best --> Cand: 本轮有改动，先落盘快照
    Cand --> Best: 验证通过 → 前进式晋升
    Cand --> Best: 验证失败 → 拒绝并还原最佳
    Cand --> Pend: 无结论或待评分 → 先还原最佳
    Pend --> Best: 补分达到阈值 → 前进式晋升
    Pend --> Best: 补分低于阈值 → 记为拒绝
    Pend --> Pend: 评分无法解析 → 保持挂起
```

### 验证方式

| `rounds.verify` | 行为 |
|---|---|
| `auto` | 有可运行的测试套件则执行测试；无可用套件时使用 `rounds.fallback` 指定的评分者 |
| `tests` | 仅运行测试；无套件或套件无法运行时，候选挂起等待用户评分 |
| `user` | 仅使用用户评分：在 `<workspace>/rounds/verdicts.txt` 中异步补分 |
| `ai` | 仅使用 AI 评分：复用外部 agent 作为评审员 |
| `off` | 不进行验证：快照照存，最新即最佳（退化为「防丢失」模式） |

### 用户评分

在 `<workspace>/rounds/verdicts.txt` 追加一行，格式为：

```text
<候选id> <0-10分> [评语]
```

例如：

```text
20261017-031037-r5 8 想法区更有深度，产物区伪代码可落地
20261018-014512-r12 6
```

每轮结束 / 开始 / 完成时，守卫会兑现待决评分：
- 评分达到 `adopt_score`（默认 7 分）则将候选「前进式」晋升为最佳，
  写回 `research.md` 但不改写任何历史记录。
- 评分低于阈值则记为拒绝，`research.md` 保持为最佳状态。

### AI 评审

```yaml
rounds:
  verify: ai
  judge_command: 'opencode run -m opencode/deepseek-v4.1-flash-free "$prompt_file"'
  judge_timeout: 600
```

评审员看到的是候选快照与当前最佳，评分达到 `adopt_score` 才采纳。

## 持久化文件

研究循环状态保存在工作区（默认 `./workspace`，可通过
`-c/--config` 的 `workspace` 字段或 `--workspace` 参数覆盖）：

- `research.md`：想法区 / 产物区，跨轮保留的核心状态文件
- `words.txt`：领域词库，由外部 agent 生成或复用
- `rounds/cand-*.md`：每轮的候选快照，仅在有改动时产生
- `rounds/best.md` / `rounds/best.json`：当前最佳的内容镜像与元数据
- `rounds/history.jsonl`：审计日志，记录每轮的事件（快照、验证、评分等）
- `rounds/verdicts.txt`：用户评分文件，每行格式为 `<候选id> <0-10分> [评语]`

## 退出码

| 退出码 | 含义 |
|---|---|
| `0` | 正常结束（所有轮次按预期完成或用户主动停止） |
| `1` | 循环中止（轮次失败、TUI 启动失败、外部 agent 连续失败等） |
| `2` | 配置或参数错误（缺少必填项、文件读取失败等） |
| `130` | 被 `Ctrl+C` 中断 |

## 目录结构

```text
xuen/
├ main.py              # 入口脚本
├ requirements.txt     # 运行时依赖
├ requirements-ci.txt  # CI 固定依赖
├ requirements-dev.txt # 开发依赖
├ pyproject.toml       # 包元数据
├ config.example.yaml  # 配置示例
├ examples/            # 最小示例（mock_agent + minimal_demo）
├ scripts/check_file_size.py  # 单文件行数门禁（3000 行）
├ .github/             # CI 配置
├ tests/               # pytest 测试
└ xuen/
    ├── __init__.py      # 包初始化，包含 __version__
    ├── __main__.py      # `python -m xuen` 的入口
    ├── cli.py           # 命令行参数解析
    ├── config.py        # 配置加载、解析与校验
    ├── tui.py           # textual 实现的 TUI 界面
    ├── sink.py          # 输出通道抽象（ConsoleSink / TuiSink）
    ├── ui.py            # 纯终端输出与 ANSI 颜色
    ├── atomic_io.py     # 原子写文件工具
    ├── state.py         # research.md 维护（区块读写、更新）
    ├── words.py         # 领域词库：生成、解析、抽样
    ├── procs.py         # 跨平台进程工具（进程树杀持）
    ├── agents.py        # ShellAgent：通过 shell 调用外部 agent
    ├── rounds.py        # 轮次守卫（快照、验证、晋升/还原）
    └── runner.py        # 主流程编排（词库 → 研究循环）
```

## 开发与测试

```bash
python -m pip install -r requirements.txt       # 运行时依赖
python -m pip install -e ".[dev]"              # 开发安装（含 pytest 等）
python -m pytest -q                             # 运行测试
python -m pytest --cov=xuen --cov-report=term-missing  # 带覆盖率报告
```

默认分支为 `master`。

## 3,000 行门禁

单文件超过 3,000 行会打印路径并以非零码退出。`scripts/check_file_size.py` 扫描仓库。

## 功能对照

| 需求 | 实现 |
|---|---|
| 只调用外部 agent | `ShellAgent`；词库也由外部 agent 生成 |
| 配置 shell 命令调用 agent | `agent.command` + `$prompt` / `$prompt_file` |
| TUI | `textual` 实现，默认启用；不可用时自动降级 |
| 想法区/产物区变化展示 | TUI 面板显示 `[修改xx区]<内容>` |
| 底部输入框 | 输入入队，下一轮以「【用户输入】」带给 agent |
| 状态持久化 | `research.md` 标记区块；重跑自动续用 |
| 候选与最佳分离 | `rounds/cand-*.md` + `best.md` / `best.json` |
| 自动验证 | `rounds.repo` 目标目录的 pytest → make → npm → go 级联 |
| 用户/AI 评分 | `verdicts.txt` 异步补分 / 外部 agent 评审员 |
| 避免覆盖更好方案 | 失败/挂起即还原最佳；下一轮从最佳出发 |
| 提示词不无限增长 | `prompt.max_state_chars` 首尾截断 |
| CI 自动循环 | `continuous-loop.yml` + checkpoint 分支 |