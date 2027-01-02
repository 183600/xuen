# xuen

**随机灵感词 × 外部 agent 研究循环**（TUI / 纯终端）

xuen 通过「从领域词库中纯随机抽取灵感词」＋「由外部 agent 思考」的方式，
模拟人类研究者的迭代研究流程。xuen 本身不调用任何模型，
仅负责循环组织、状态持久化、TUI 展示与轮次守卫。每一轮的思考内容
（包括领域词库的生成）都由外部 agent（如 opencode、claude、aider 等）
根据提示词完成。

## 目录

- [核心概念](#核心概念)
- [快速开始](#快速开始)
- [配置文件](#配置文件)
- [提示词占位符](#提示词占位符)
- [常用命令](#常用命令)
- [工作流程](#工作流程)
- [TUI 界面](#TUI-界面)
- [轮次守卫](#轮次守卫)
- [持久化文件](#持久化文件)
- [退出码](#退出码)
- [目录结构](#目录结构)
- [开发与测试](#开发与测试)
- [3,000 行门禁](#3000-行门禁)
- [功能对照](#功能对照)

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

### 1. 安装依赖

```bash
python -m pip install -r requirements.txt
```

### 2. 准备配置

```bash
cp config.example.yaml config.yaml
# 编辑 config.yaml，至少设置 `agent.command` 为实际使用的外部 agent 命令
```

### 3. 启动研究

**TUI 模式**（默认，带图形界面）：

```bash
python main.py "你的研究任务"
```

**纯终端模式**（无需 textual）：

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

## 配置文件

### 查找顺序

优先级由高到低：

1. `-c/--config` 指定的路径
2. 当前目录下的 `config.yaml`

配置文件必须存在。除 `agent.command` 外，其余字段均可省略。
缺失时程序提示并退出（退出码 2）。

### 生效优先级

命令行参数 > 配置文件 > 内置默认值

### 最小可用配置

```yaml
agent:
  command: 'opencode run "$prompt_file"'
```

完整字段请参考 `config.example.yaml`。提示两点：

- `loop.iterations` 只接受正整数；需要无限循环时用命令行
  `--iterations inf`（配置文件里写 `inf` 会因校验失败被拒绝）。
- Windows 下 `agent.command` 必须使用 `$prompt_file`，见下文占位符说明。

## 提示词占位符

`agent.command` 必须包含一个会被实际替换的占位符。xuen 在每轮启动 agent 前，
把任务、灵感词、当前想法区/产物区等信息拼成完整提示词，通过占位符替换进
命令模板。占位符必须出现在实际执行命令的位置（而非仅出现在注释、heredoc
正文或其他无法被 shell 安全展开的语境），否则配置校验报错。

可用占位符：

| 占位符 | 说明 |
|---|---|
| `$prompt` | 整段提示词按 shell 语境转义后直接替换。受系统单参数长度限制（Linux 约 128KB），提示词随轮次增长可能触达上限。 |
| `$prompt_file` | 提示词写入工作区 `.prompt.XXXXXX.md` 临时文件，占位符替换为该文件绝对路径。**推荐使用**：跨平台行为一致、不受单参数长度限制、运行后自动清理。 |

注意：

- 占位符必须是「完整词」（前后不能紧贴单词字符）；`$$prompt` 中的 `$$`
  会被 shell 当作 PID，不算占位符。
- **Windows（cmd.exe）下只能使用 `$prompt_file`**：cmd 无法安全接收
  内嵌多行的 `$prompt`，配置校验会直接拒绝含 `$prompt` 的命令。

推荐配置：

```yaml
agent:
  command: "opencode run $prompt_file"
  # 备选：command: 'opencode run "$prompt"'
```

## 常用命令

```bash
# TUI 模式（默认）
python main.py "设计一个新的优化器"

# 纯终端输出
python main.py "设计一个新的优化器" --no-tui

# 无限循环（TUI：输入框为空按 q 结束；纯终端：Ctrl+C 中断）
python main.py "设计一个新的优化器" --iterations inf --pick 3

# 忽略旧词库，重新生成
python main.py "设计一个新的优化器" --regen-words

# 从任务文件读取（支持 UTF-8-BOM）
python main.py --task-file task.md --no-tui

# 启用轮次守卫，AI 评分阈值设为 8
python main.py "设计一个新的优化器" --rounds-verify ai --rounds-score 8

# 关闭轮次守卫（每轮直接覆盖，不做快照/验证/还原）
python main.py "设计一个新的优化器" --no-rounds

# 自定义配置文件
python main.py "设计一个新的优化器" -c my-config.yaml

# 查看帮助
python main.py --help
```

任务可通过位置参数直接给出，或用 `--task-file` 从 UTF-8 文件读取
（兼容 UTF-8-BOM）；两者不可同时使用。未提供任务时从 stdin 交互询问。

### 最小示例

```bash
python examples/minimal_demo.py
```

示例用 `examples/mock_agent.py` 模拟外部 agent，演示完整流程：
随机抽词 → 提示词渲染 → 候选快照 → 验证 → 晋升最佳。详见 `examples/README.md`。

## 工作流程

```text
python main.py "任务"
    │
    ├─ ① 解析命令行 → 读取配置 → 覆盖 → 校验
    ├─ ② 准备工作区：research.md + write_section.py 写入助手
    ├─ ③ 构建 ShellAgent：按 agent.command 模板渲染占位符
    ├─ ④ 启动轮次守卫：建立/恢复最佳基线
    │
    ├─ ⑤ 准备领域词库（仅 words.pick > 0 时）
    │      words.txt 存在且 reuse=true → 直接复用
    │      否则 → 外部 agent 分批生成 → 解析/清洗/去重 → 原子保存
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

- **① 解析配置**：命令行参数覆盖配置文件字段，最终以内置默认值为底线
- **② 准备工作区**：`research.md` 跨轮保留 IDEA/ARTIFACT 两区块；
  `write_section.py` 供外部 agent 通过 shell 调用写入区块
- **③ 构建 ShellAgent**：按 `agent.command` 模板渲染 `$prompt` / `$prompt_file`
- **④ 启动轮次守卫**：首轮建立基线最佳；后续按 `rounds.verify` 模式验证或等待评分
- **⑤ 准备领域词库**：`words.txt` 为跨轮持久化术语库。首次由外部 agent 分批生成，
  之后 `reuse=true` 直接复用，`--regen-words` 强制重生成
- **⑥ 研究循环**：每轮含随机抽词、收集用户输入、拼提示词、调用 agent、
  读取状态变化、轮次守卫快照/验证/晋升/还原决策

## TUI 界面

默认界面（textual 实现，未安装或非终端时自动降级）：

```text
┌─ 修改想法区 ──────────────────────────────┐
│ [修改想法区]                              │
│ <想法区最新内容>                          │
├─ 修改产物区 ──────────────────────────────┤
│ [修改产物区]                              │
│ <产物区最新内容>                          │
├─ 输出日志 ────────────────────────────────┤
│ 外部 agent stdout/stderr 与循环消息       │
│ （自动滚动）                              │
├───────────────────────────────────────────┤
│ 状态栏                                    │
├───────────────────────────────────────────┤
│ 输入框                                    │
├───────────────────────────────────────────┤
│ 快捷键栏（q / Ctrl+C）                    │
└───────────────────────────────────────────┘
```

行为：

- 想法区/产物区被覆盖后显示 `[修改想法区]` / `[修改产物区]` 标题及新内容
- 底部输入框：回车提交后入队，下一轮提示词以「【用户输入】」形式带给 agent
- 输入框为空时按 `q` 退出；`Ctrl+C` 中断循环（退出码 130）
- 无 `textual`、非终端、或 `--no-tui` 时自动降级为纯终端输出

## 轮次守卫

外部 agent 每轮**整体覆盖**想法区/产物区。守卫在覆盖后保存候选快照，
仅验证通过的内容晋升为「当前最佳」；失败或待评分则还原 `research.md` 为最佳。

### 候选生命周期

```mermaid
stateDiagram-v2
    direction TB
    Best: 当前最佳（快照为权威）
    Cand: 候选快照（rounds/cand-<id>.md）
    Pend: 挂起（等待 verdicts.txt 补分）

    [*] --> Best: 启动时建立/恢复基线
    Best --> Cand: 本轮有改动 → 落盘快照
    Cand --> Best: 验证通过 → 前进式晋升
    Cand --> Best: 验证失败 → 拒绝并还原最佳
    Cand --> Pend: 无结论/待评分 → 先还原最佳
    Pend --> Best: 补分达阈值 → 前进式晋升
    Pend --> Best: 补分低阈值 → 记为拒绝
    Pend --> Pend: 评分不可解析 → 保持挂起
```

### 验证模式

| `rounds.verify` | 行为 |
|---|---|
| `auto` | 有可运行测试套件则跑测试；否则用 `rounds.fallback` 指定的评分者 |
| `tests` | 仅跑测试；无套件或无法运行时挂起等待用户评分 |
| `user` | 仅用户评分：在 `<workspace>/rounds/verdicts.txt` 异步补分 |
| `ai` | 仅 AI 评分：复用外部 agent 作为评审员 |
| `off` | 不验证：快照照存，最新即最佳（退化为「防丢失」模式） |

### 用户评分

在 `<workspace>/rounds/verdicts.txt` 追加行，格式：

```text
<候选id> <0-10分> [评语]
```

示例：

```text
20261017-031037-r5 8 想法区更有深度，产物区伪代码可落地
20261018-014512-r12 6
```

评分会在守卫启动时、每轮结束后与收尾时兑现：
- 达到 `adopt_score`（默认 7）→「前进式」晋升为最佳，写回 `research.md` 但不改历史
- 低于阈值 → 记为拒绝，`research.md` 保持最佳

### AI 评审

```yaml
rounds:
  verify: ai
  judge_command: 'opencode run -m opencode/deepseek-v4.1-flash-free "$prompt_file"'
  judge_timeout: 600
```

评审员看到候选快照与当前最佳，分数达 `adopt_score` 才采纳。

## 持久化文件

工作区（默认 `./workspace`，可通过配置或 `--workspace` 覆盖）：

| 文件 | 说明 |
|---|---|
| `research.md` | 想法区/产物区，核心跨轮状态 |
| `words.txt` | 领域词库，外部 agent 生成或复用 |
| `write_section.py` | 区块写入助手，供外部 agent 通过 shell 调用 |
| `rounds/cand-*.md` | 每轮候选快照（仅有改动时产生） |
| `rounds/best.md` / `best.json` | 当前最佳内容镜像与元数据 |
| `rounds/history.jsonl` | 审计日志（快照、验证、评分等事件） |
| `rounds/verdicts.txt` | 用户评分，每行 `<候选id> <0-10分> [评语]` |

此外每轮调用 agent 时可能短暂出现 `.prompt.XXXXXX.md` 提示词临时文件
（使用 `$prompt_file` 占位符时），运行结束即自动清理。

## 退出码

| 码 | 含义 |
|---|---|
| `0` | 正常结束（轮次完成或用户主动停止） |
| `1` | 循环中止（轮次失败、TUI 启动失败、agent 连续失败等） |
| `2` | 配置/参数错误（缺必填项、文件读取失败等） |
| `130` | `Ctrl+C` 中断 |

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
    ├── __init__.py      # 包初始化，含 __version__
    ├── __main__.py      # `python -m xuen` 入口
    ├── cli.py           # 命令行参数解析
    ├── config.py        # 配置加载、解析与校验
    ├── tui.py           # textual TUI 界面
    ├── sink.py          # 输出通道抽象（ConsoleSink / TuiSink）
    ├── ui.py            # 纯终端输出与 ANSI 颜色
    ├── atomic_io.py     # 原子写文件工具
    ├── section_markers.py  # 区块标记常量与正则（state 与写入助手共用）
    ├── section_utils.py    # 区块解析/更新核心逻辑（state 与写入助手共用）
    ├── state.py         # research.md 维护（区块读写/更新）
    ├── words.py         # 领域词库：生成、解析、抽样
    ├── procs.py         # 跨平台进程工具（进程树终止）
    ├── agents.py        # ShellAgent：通过 shell 调用外部 agent
    ├── rounds.py        # 轮次守卫（快照、验证、晋升/还原）
    └── runner.py        # 主流程编排（词库 → 研究循环）
```

## 开发与测试

```bash
python -m pip install -r requirements.txt       # 运行时依赖
python -m pip install -e ".[dev]"              # 开发安装（含 pytest 等）
python -m pytest -q                             # 运行测试
python -m pytest --cov=xuen --cov-report=term-missing  # 覆盖率报告
```

默认分支：`master`

## 3,000 行门禁

单文件超 3,000 行会打印路径并以非零码退出。`scripts/check_file_size.py` 扫描仓库。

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
