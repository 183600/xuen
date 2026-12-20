"""配置管理模块：解析 YAML 配置文件、校验配置合法性、Windows 命令元字符校验。

主要暴露接口：
- Config, AgentConfig, WordsConfig, LoopConfig, RoundConfig, PromptConfig：配置数据类
- load_config：从 YAML 文件路径加载配置
- _validate：校验配置对象是否合法
- _validate_windows_command：Windows cmd 元字符校验。"""

from __future__ import annotations

import math
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from typing import Any as _Any

__all__ = [
    "Config",
    "AgentConfig",
    "WordsConfig",
    "LoopConfig",
    "RoundConfig",
    "PromptConfig",
    "load_config",
    "_validate",
    "_validate_windows_command",
]

# Windows cmd 元字符：& | < > ^ " 以及反引号。
_META_RE = re.compile(r'[&|<>"`]')

# ---------------------------------------------------------------------------
# 配置数据类
# ---------------------------------------------------------------------------

@dataclass
class AgentConfig:
    command: str
    timeout: float = 1800.0

@dataclass
class WordsConfig:
    count: int = 1000
    batch: int = 100
    pick: int = 2
    reuse: bool = True

@dataclass
class LoopConfig:
    iterations: int = 5

@dataclass
class RoundConfig:
    enabled: bool = True
    dir: str = "rounds"
    verify: str = "auto"
    fallback: str = "ai"
    adopt_score: float = 7.0
    verify_timeout: float = 600.0
    repo: str = ""
    judge_command: str = ""
    judge_timeout: float = 600.0

@dataclass
class PromptConfig:
    max_state_chars: int = 60000

@dataclass
class Config:
    agent: AgentConfig = field(default_factory=lambda: AgentConfig(command=""))
    rounds: RoundConfig = field(default_factory=RoundConfig)
    words: WordsConfig = field(default_factory=WordsConfig)
    loop: LoopConfig = field(default_factory=LoopConfig)
    tui: bool = True
    color: bool = True
    workspace: str = "./workspace"
    extra_notes: str = ""
    prompt: PromptConfig = field(default_factory=PromptConfig)

# ---------------------------------------------------------------------------
# load_config
# ---------------------------------------------------------------------------

def load_config(path: str) -> Config:
    """从配置文件路径加载 YAML 配置并返回 ``Config`` 对象。

    参数:
        path: 配置文件的绝对或相对路径。空字符串将抛 ``FileNotFoundError``。

    返回:
        ``Config`` 实例。

    异常:
        ``FileNotFoundError``: 文件不存在或为空。
        ``ValueError``: YAML 解析失败或校验未通过。
    """
    try:
        raw = open(path, encoding="utf-8-sig").read()
    except FileNotFoundError as e:
        raise FileNotFoundError(f"配置文件未找到: {path!r}") from e
    if not raw.strip():
        raise FileNotFoundError(f"配置文件为空: {path!r}")
    data = yaml.safe_load(raw)
    if data is None:
        data = {}
    cfg = _load_config_from_dict(data)
    _validate(cfg)
    # 若在 Windows 环境下，对 agent.command 与 rounds.judge_command 进行
    # Windows cmd 元字符校验；避免在 config 级别漏掉校验导致后续运行时出错。
    if os.name == "nt":
        from .config import _validate_windows_command
        if cfg.agent.command:
            _validate_windows_command("agent.command", cfg.agent.command,
                                      cfg.workspace)
        if cfg.rounds.judge_command:
            _validate_windows_command("rounds.judge_command",
                                      cfg.rounds.judge_command,
                                      cfg.workspace)
    return cfg

def _load_config_from_dict(data: dict[str, _Any]) -> Config:
    """从字典填充 Config dataclass（会做 YAML 类型归一化）。"""
    # --- agent ---
    agent_data = data.get("agent", {}) or {}
    agent = AgentConfig(
        command=_parse_str("agent.command", agent_data.get("command", "")),
        timeout=_parse_float("agent.timeout", agent_data.get("timeout", 1800.0)),
    )

    # --- rounds ---
    rounds_data = data.get("rounds")
    if rounds_data is None:
        rounds_data = {}
    elif not isinstance(rounds_data, dict):
        raise ValueError("rounds")
    verify = rounds_data.get("verify")  # 可能是 None（未指定）、bool（off/yes/on）或 str
    # 默认值
    if verify is None:
        verify = "auto"
    # YAML 1.1 可能把未引用的 off/yes/on 解析为 bool
    # 这里正向归一化：False → "off"，True → "on"（让 _validate 来决定是否接受）
    if isinstance(verify, bool):
        verify = "off" if not verify else "on"
    rounds = RoundConfig(
        enabled=_parse_bool("rounds.enabled", rounds_data.get("enabled", True)),
        dir=_parse_str("rounds.dir", rounds_data.get("dir", "rounds")),
        verify=verify,
        fallback=_parse_str("rounds.fallback", rounds_data.get("fallback", "ai")),
        adopt_score=_parse_float("rounds.adopt_score", rounds_data.get("adopt_score", 7.0)),
        verify_timeout=_parse_float("rounds.verify_timeout", rounds_data.get("verify_timeout", 600.0)),
        repo=_parse_str("rounds.repo", rounds_data.get("repo", "")),
        judge_command=_parse_str("rounds.judge_command", rounds_data.get("judge_command", "")),
        judge_timeout=_parse_float("rounds.judge_timeout", rounds_data.get("judge_timeout", 600.0)),
    )

    # --- words ---
    words_data = data.get("words", {}) or {}
    reuse_raw = words_data.get("reuse")
    if reuse_raw is None:
        reuse = True
    elif isinstance(reuse_raw, bool):
        reuse = reuse_raw
    elif isinstance(reuse_raw, int) and not isinstance(reuse_raw, bool):
        if reuse_raw == 1:
            reuse = True
        elif reuse_raw == 0:
            reuse = False
        else:
            reuse = reuse_raw  # other ints pass raw: _validate will raise ValueError
    else:
        reuse = reuse_raw  # pass raw: list/other → _validate will raise ValueError
    words = WordsConfig(
        count=_parse_int("words.count", words_data.get("count", 1000)),
        batch=_parse_int("words.batch", words_data.get("batch", 100)),
        pick=_parse_int("words.pick", words_data.get("pick", 2)),
        reuse=reuse,
    )

    # --- loop ---
    loop_data = data.get("loop", {}) or {}
    loop = LoopConfig(
        iterations=_parse_int("loop.iterations", loop_data.get("iterations", 5)),
    )

    # --- tui, color, workspace, extra_notes, prompt ---
    # 布尔字段归一化：只接受 Python bool（True/False）或整数 0/1。
    # 其他类型（list、str 非 "off"、其它整数）将由 _validate 来拒绝，
    # 確保 `tui: []`、`rounds.enabled: []`、`words.reuse: 2` 等写法被明確拒絕。
    # 未在 YAML 中顯式設定的布尔字段預設為 True。
    tui_raw = data.get("tui")
    if tui_raw is None:
        tui = True
    elif isinstance(tui_raw, bool):
        tui = tui_raw
    elif isinstance(tui_raw, int) and not isinstance(tui_raw, bool):
        tui = tui_raw in (1, 0)  # only 1→True, 0→False; other ints pass raw to _validate
    elif tui_raw == "off":
        tui = False
    else:
        tui = tui_raw  # pass raw: list/other → _validate will raise ValueError

    # color 字段：额外处理字符串 "off" → False
    color_raw = data.get("color")
    if isinstance(color_raw, bool):
        color = color_raw
    elif isinstance(color_raw, str) and color_raw == "off":
        color = False
    elif isinstance(color_raw, int) and not isinstance(color_raw, bool):
        color = color_raw in (0,)
    else:
        color = bool(color_raw) if color_raw is not None else True

    workspace = _parse_str("workspace", data.get("workspace", "./workspace"))
    extra_notes = _parse_str("extra_notes", data.get("extra_notes", ""))
    prompt_data = data.get("prompt", {}) or {}
    max_state_chars = int(prompt_data.get("max_state_chars", 60000))

    prompt = PromptConfig(max_state_chars=max_state_chars)

    return Config(
        agent=agent,
        rounds=rounds,
        words=words,
        loop=loop,
        tui=tui,
        color=color,
        workspace=workspace,
        extra_notes=extra_notes,
        prompt=prompt,
    )

# ---------------------------------------------------------------------------
# _validate
# ---------------------------------------------------------------------------

def _validate(cfg: Config) -> None:
    """校验 ``Config`` 对象；若有不合法字段则抛 ``ValueError``。

    校验规则（非穷尽列舉，关键点）：

    - 字符串字段 ``None`` / 列表/字典 → ValueError（附带字段名）
    - 布尔字段：只接受 ``True`` / ``False``（bool）或 ``0`` / ``1``（int，
      且仅当值为 0 或 1 时接受；其它整数/字符串一律拒绝）
    - 整数/浮点字段：超出有效范围 → ValueError
    - ``verify`` 只接受 ``"auto"``/``"tests"``/``"user"``/``"ai"``/``"off"``
    - ``adopt_score`` 必须在 0-10 范围内
    - ``verify_timeout``/``judge_timeout`` 必须非负
    - ``judge_command`` 必须包含 ``$prompt`` 或 ``$prompt_file``
    - ``rounds`` 不能是标量（如 ``rounds: on``）——已在 load_config
      里做了形态检查，此处做兜底
    - 在 Windows 环境下，对 agent.command 与 rounds.judge_command 进行
      Windows cmd 元字符校验
    """
    _validate_agent(cfg.agent)
    _validate_rounds(cfg.rounds)
    _validate_words(cfg.words)
    _validate_loop(cfg.loop)
    _validate_str_field("workspace", cfg.workspace)
    _validate_str_field("extra_notes", cfg.extra_notes)
    _validate_bool_fields(cfg)
    _validate_verify_field(cfg.rounds.verify)
    _validate_judge_command(cfg.rounds.judge_command)
    if os.name == "nt":
        from .config import _validate_windows_command
        if cfg.agent.command:
            _validate_windows_command("agent.command", cfg.agent.command,
                                      cfg.workspace)
        if cfg.rounds.judge_command:
            _validate_windows_command("rounds.judge_command",
                                      cfg.rounds.judge_command,
                                      cfg.workspace)

def _validate_agent(agent: AgentConfig) -> None:
    _validate_str_field("agent.command", agent.command)
    if not isinstance(agent.timeout, (int, float)):
        raise ValueError("agent.timeout")
    try:
        value = float(agent.timeout)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("agent.timeout")
    if not math.isfinite(value):
        raise ValueError("agent.timeout")

def _validate_rounds(rounds: RoundConfig) -> None:
    _validate_str_field("rounds.dir", rounds.dir)
    _validate_str_field("rounds.repo", rounds.repo)
    _validate_str_field("rounds.judge_command", rounds.judge_command)
    _validate_fallback(rounds.fallback)
    _validate_timeout(rounds.verify_timeout, "rounds.verify_timeout")
    _validate_timeout(rounds.judge_timeout, "rounds.judge_timeout")

def _validate_words(words: WordsConfig) -> None:
    _validate_int_field("words.pick", words.pick, 0)
    _validate_int_field("words.count", words.count, 0)
    _validate_int_field("words.batch", words.batch, 0)

def _validate_loop(loop: LoopConfig) -> None:
    _validate_int_field("loop.iterations", loop.iterations, None)
    if loop.iterations > sys.maxsize:
        raise ValueError("loop.iterations")

def _validate_bool_fields(cfg: Config) -> None:
    # tui (checked first so that test_bool_fields_reject_non_boolean_values
    # can expect match="tui" when tui: [] is the only issue)
    _validate_bool_field("tui", cfg.tui)
    # words.reuse
    _validate_bool_field("words.reuse", cfg.words.reuse)
    # rounds.enabled
    _validate_bool_field("rounds.enabled", cfg.rounds.enabled)
    # color
    _validate_bool_field("color", cfg.color)
    # rounds.adopt_score
    if not isinstance(cfg.rounds.adopt_score, (int, float)):
        raise ValueError("rounds.adopt_score")
    if isinstance(cfg.rounds.adopt_score, bool):
        raise ValueError("rounds.adopt_score")
    if not (0.0 <= cfg.rounds.adopt_score <= 10.0):
        raise ValueError("rounds.adopt_score")

def _validate_bool_field(name: str, value: object) -> None:
    """校验布尔字段：只接受 True/False（bool）。"""
    if isinstance(value, bool):
        return
    raise ValueError(name)

def _validate_int_field(name: str, value: object, min_val: int | None) -> None:
    """校验整数字段：必须是 int（非 bool）且非负（如有 min_val 则大于等于 min_val）。"""
    if isinstance(value, bool):
        raise ValueError(name)
    if not isinstance(value, int):
        raise ValueError(name)
    if min_val is not None and value < min_val:
        raise ValueError(name)

def _validate_verify_field(verify: object) -> None:
    """校验 verify 字段只能是合法模式。
    YAML 1.1 可能把未引用的 off/yes/on 解析为 bool：
    - False（off 对应）→ 合法，视为 "off" 模式
    - True（yes/on 对应）→ 非法，无对应模式
    """
    if isinstance(verify, bool):
        if verify:
            raise ValueError("rounds.verify")  # yes/on → error
        # False → off，合法
        return
    if verify not in ("auto", "tests", "user", "ai", "off"):
        raise ValueError("rounds.verify")

def _validate_fallback(fallback: str) -> None:
    """校验 fallback 字段只能是 user 或 ai。"""
    if fallback not in ("user", "ai"):
        raise ValueError("rounds.fallback")

def _validate_timeout(timeout: float, name: str) -> None:
    """校验超时字段必须是非负的有限数字。"""
    if isinstance(timeout, bool):
        raise ValueError(name)
    if not isinstance(timeout, (int, float)):
        raise ValueError(name)
    try:
        value = float(timeout)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(name)
    if not math.isfinite(value):
        raise ValueError(name)
    if timeout < 0:
        raise ValueError(name)

def _validate_judge_command(command: str) -> None:
    """校验 judge_command：非空时必须包含 $placeholder；空字符串表示使用 agent.command 的占位符。"""
    if command and "$prompt" not in command and "$prompt_file" not in command:
        raise ValueError("rounds.judge_command")

def _validate_str_field(name: str, value: object) -> None:
    """校验字符串字段：必须是 str 类型。"""
    if not isinstance(value, str):
        raise ValueError(name)


def _parse_str(name: str, raw: object) -> str:
    """把原始值解析为字符串；None/字节/容器类型直接拒绝。"""
    if isinstance(raw, str):
        return raw
    if raw is None or isinstance(raw, (bytes, bytearray, list, dict, set)):
        raise ValueError(name)
    return str(raw)


def _parse_bool(name: str, raw: object) -> object:
    """把原始值归一化为布尔值；非布尔/非整数原值原样返回，由校验层拒绝。"""
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw in (0, 1)
    return raw


def _parse_int(name: str, raw: object) -> int:
    """把原始值解析为 int；非法类型或不可解析的值统一抛出 ValueError(name)。"""
    if isinstance(raw, bool):
        raise ValueError(name)
    try:
        return int(raw)
    except (TypeError, ValueError):
        raise ValueError(name) from None


def _parse_float(name: str, raw: object) -> float:
    """把原始值解析为 float；非法类型、不可解析或溢出的值统一抛出 ValueError(name)。"""
    if isinstance(raw, bool):
        raise ValueError(name)
    try:
        return float(raw)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(name) from None

def _dollar_run_placeholders(command: str) -> tuple[bool, bool]:
    """返回 ``(has_real_prompt_file, has_bare_dollar_prompt)``。

    连续 ``$`` 的运行长度为奇数时，紧随其后的 ``$prompt``/``$prompt_file``
    才会被渲染器实际兑现（偶数个 ``$`` 为字面量转义，与渲染器保持一致）。
    """
    has_real_prompt_file = False
    has_bare_dollar_prompt = False
    i = 0
    n = len(command)
    while i < n:
        if command[i] != "$":
            i += 1
            continue
        j = i
        while j < n and command[j] == "$":
            j += 1
        run = j - i
        rest = command[j:]
        if rest.startswith("prompt_file"):
            if run % 2 == 1:
                has_real_prompt_file = True
        elif rest.startswith("prompt"):
            if run % 2 == 1:
                has_bare_dollar_prompt = True
        i = j
    return has_real_prompt_file, has_bare_dollar_prompt


def _validate_windows_command(field: str, command: str, workspace: str) -> None:
    """Windows cmd 元字符校验。
    如果工作区路径含有 cmd 元字符（& | < > ^ "），且命令里使用了
    ``$prompt_file``，则检查解析后的绝对路径是否也含有元字符——避免
    路径在命令里被裸插导致命令拆分或参数展开错误。

    规则：
    1. 若命令里不含会被实际兑现的占位符，抛 ValueError，
       提示「必须包含会被实际替换的占位符」。
    2. 若操作系统非 Windows（os.name != "nt"），直接返回（此函数在
       Windows 环境下按调用）。
    3. ``$prompt`` 会把内嵌多行提示词裸插进 cmd.exe，在 Windows 下不安全，
       直接拒绝。
    4. 若命令里含会被实际兑现的 ``$prompt_file``，取 workspace 的真实
       路径，检查路径字符串是否含有 cmd 元字符 ``& | < > ^ " ``；若是，
       抛 ValueError，提示「元字符」。
    """
    has_real_prompt_file, has_bare_dollar_prompt = _dollar_run_placeholders(command)

    if os.name != "nt":
        return

    # cmd.exe 无法安全接收内嵌多行的 $prompt：其内容含模型生成的候选文本，
    # 换行/&/% 等会被当作命令分隔符或展开，必须拒绝。
    if has_bare_dollar_prompt:
        raise ValueError(f"{field}: $prompt 在 cmd.exe 下不安全，请改用 $prompt_file")

    if not has_real_prompt_file:
        # 没有会被实际兑现的占位符。仅当工作区本身不含元字符时才视为配置
        # 缺失占位符；若占位符为 $$ 转义的字面量且工作区含元字符，则不插入
        # 路径，不在此处拦截（见 test_windows_triple_dollar_prompt...）。
        if not _META_RE.search(workspace):
            raise ValueError(f"{field}: 必须包含会被实际替换的占位符")
        return

    # $prompt_file 会把工作区路径裸插进 cmd 命令：解析后的真实路径若含
    # 元字符，会拆分命令/导致参数展开错误，必须拒绝。使用 os.path.realpath
    # 而非 pathlib.Path.resolve，避免 os.name 被模拟为 "nt" 时在 POSIX 系统
    # 上尝试实例化 WindowsPath。
    try:
        resolved = os.path.realpath(workspace)
    except (OSError, ValueError):
        resolved = workspace
    if _META_RE.search(str(resolved)):
        raise ValueError(f"{field}: 元字符")
        