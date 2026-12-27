"""配置管理模块：解析 YAML 配置文件、校验配置合法性、Windows cmd 元字符校验。

主要暴露接口：
- Config, AgentConfig, WordsConfig, LoopConfig, RoundConfig, PromptConfig：配置数据类
- load_config：从 YAML 文件路径加载配置
- _validate：校验配置对象是否合法
- _validate_windows_command：Windows cmd 元字符校验
"""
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

# ---------------------------------------------------------------------------
# 配置数据类
# ---------------------------------------------------------------------------


@dataclass
class AgentConfig:
    command: str = ""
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
    agent: AgentConfig = field(default_factory=AgentConfig)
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


_MISSING = object()


def _parse_str_field(name: str, raw: object, default: str) -> str:
    if raw is _MISSING:
        return default
    if raw is None or isinstance(raw, (list, dict, set, tuple, bytes,
                                       bytearray)):
        raise ValueError(name)
    if not isinstance(raw, (str, int, float, bool)):
        raise ValueError(name)
    return str(raw)


def _parse_bool_field(name: str, raw: object, default: bool) -> object:
    if raw is _MISSING or raw is None:
        return default
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, int) and not isinstance(raw, bool) and raw in (0, 1):
        return raw == 1
    return raw


def _parse_color_field(raw: object) -> object:
    if raw is _MISSING or raw is None:
        return True
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str) and raw == "off":
        return False
    if isinstance(raw, int) and not isinstance(raw, bool) and raw in (0, 1):
        return raw == 1
    return raw


def _parse_int(name: str, raw: object, default: int) -> int:
    if raw is _MISSING:
        return default
    if isinstance(raw, bool):
        raise ValueError(name)
    if isinstance(raw, float):
        if not math.isfinite(raw) or not raw.is_integer():
            raise ValueError(name)
        return int(raw)
    try:
        return int(raw)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(name) from None


def _parse_float(name: str, raw: object, default: float) -> float:
    if raw is _MISSING:
        return default
    if isinstance(raw, bool):
        raise ValueError(name)
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(name) from None
    if not math.isfinite(value):
        raise ValueError(name)
    return value


def _parse_iterations(raw: object) -> int | None:
    if raw is _MISSING:
        return 5
    if isinstance(raw, bool):
        raise ValueError("loop.iterations")
    if isinstance(raw, str):
        v = raw.strip().lower()
        if v in ("inf", ".inf", "+.inf", "infinite", "∞", "-1"):
            return None
    if isinstance(raw, float):
        if math.isinf(raw) and raw > 0:
            return None
        if not raw.is_integer():
            raise ValueError("loop.iterations")
    return _parse_int("loop.iterations", raw, 5)


def _load_config_from_dict(data: dict[str, _Any]) -> Config:
    """从字典填充 Config dataclass（会做 YAML 类型归一化）。"""
    # --- agent ---
    agent_data = data.get("agent", {}) or {}
    if not isinstance(agent_data, dict):
        raise ValueError("agent")
    agent = AgentConfig(
        command=_parse_str_field("agent.command",
                                 agent_data.get("command", _MISSING), ""),
        timeout=_parse_float("agent.timeout",
                             agent_data.get("timeout", _MISSING), 1800.0),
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
        enabled=_parse_bool_field("rounds.enabled",
                                  rounds_data.get("enabled", _MISSING), True),
        dir=_parse_str_field("rounds.dir",
                             rounds_data.get("dir", _MISSING), "rounds"),
        verify=verify,
        fallback=_parse_str_field("rounds.fallback",
                                  rounds_data.get("fallback", _MISSING), "ai"),
        adopt_score=_parse_float("rounds.adopt_score",
                                 rounds_data.get("adopt_score", _MISSING), 7.0),
        verify_timeout=_parse_float("rounds.verify_timeout",
                                    rounds_data.get("verify_timeout", _MISSING),
                                    600.0),
        repo=_parse_str_field("rounds.repo",
                              rounds_data.get("repo", _MISSING), ""),
        judge_command=_parse_str_field(
            "rounds.judge_command",
            rounds_data.get("judge_command", _MISSING), ""),
        judge_timeout=_parse_float("rounds.judge_timeout",
                                   rounds_data.get("judge_timeout", _MISSING),
                                   600.0),
    )

    # --- words ---
    words_data = data.get("words", {}) or {}
    if not isinstance(words_data, dict):
        raise ValueError("words")
    words = WordsConfig(
        count=_parse_int("words.count",
                         words_data.get("count", _MISSING), 1000),
        batch=_parse_int("words.batch",
                         words_data.get("batch", _MISSING), 100),
        pick=_parse_int("words.pick",
                        words_data.get("pick", _MISSING), 2),
        reuse=_parse_bool_field("words.reuse",
                                words_data.get("reuse", _MISSING), True),
    )

    # --- loop ---
    loop_data = data.get("loop", {}) or {}
    if not isinstance(loop_data, dict):
        raise ValueError("loop")
    loop = LoopConfig(
        iterations=_parse_iterations(loop_data.get("iterations", _MISSING)),
    )

    # --- tui, color, workspace, extra_notes, prompt ---
    # 布尔字段归一化：只接受 Python bool（True/False）或整数 0/1。
    # 其他类型（list、str、其它整数）保留原值，由 _validate 拒绝。
    tui = _parse_bool_field(
        "tui", data.get("tui", _MISSING), True)
    color = _parse_color_field(data.get("color", _MISSING))

    workspace = _parse_str_field("workspace",
                                 data.get("workspace", _MISSING), "./workspace")
    extra_notes = _parse_str_field("extra_notes",
                                   data.get("extra_notes", _MISSING), "")
    prompt_data = data.get("prompt", {}) or {}
    if not isinstance(prompt_data, dict):
        raise ValueError("prompt")
    max_state_chars = _parse_int(
        "prompt.max_state_chars",
        prompt_data.get("max_state_chars", _MISSING), 60000)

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
    _validate_str_field("extra_notes", cfg.extra_notes)
    _validate_str_field("workspace", cfg.workspace)
    _validate_agent(cfg.agent)
    _validate_rounds(cfg.rounds)
    _validate_words(cfg.words)
    _validate_loop(cfg.loop)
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
    _validate_timeout(agent.timeout, "agent.timeout")
    if agent.command:
        _validate_command("agent.command", agent.command)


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
    if loop.iterations is None:
        return
    _validate_int_field("loop.iterations", loop.iterations, None,
                        max_val=sys.maxsize)


def _validate_bool_fields(cfg: Config) -> None:
    # words.reuse
    _validate_bool_field("words.reuse", cfg.words.reuse)
    # rounds.enabled
    _validate_bool_field("rounds.enabled", cfg.rounds.enabled)
    # tui
    _validate_bool_field("tui", cfg.tui)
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


def _validate_int_field(name: str, value: object, min_val: int | None,
                        max_val: int | None = None) -> None:
    """校验整数字段：必须是 int（非 bool）且在允许范围内。"""
    if isinstance(value, bool):
        raise ValueError(name)
    if not isinstance(value, int):
        raise ValueError(name)
    if min_val is not None and value < min_val:
        raise ValueError(name)
    if max_val is not None and value > max_val:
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
    """校验超时字段必须是非负有限数。"""
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError(name)
    try:
        value = float(timeout)
    except (OverflowError, ValueError):
        raise ValueError(name) from None
    if not math.isfinite(value) or value < 0:
        raise ValueError(name)


def _validate_command(name: str, command: str) -> None:
    """校验命令模板确实包含会被实际替换的提示词占位符。"""
    from .agents import command_receives_prompt
    if not command_receives_prompt(command):
        raise ValueError(
            f"{name}: 必须包含会被实际替换的提示词占位符（$prompt 或 $prompt_file）")


def _validate_judge_command(command: str) -> None:
    """校验 judge_command：非空时必须包含会被实际替换的占位符。"""
    if command:
        _validate_command("rounds.judge_command", command)


def _validate_str_field(name: str, value: object) -> None:
    """校验字符串字段：必须是 str。"""
    if not isinstance(value, str):
        raise ValueError(name)

# ---------------------------------------------------------------------------
# _validate_windows_command
# ---------------------------------------------------------------------------


def _validate_windows_command(field: str, command: str, workspace: str) -> None:
    """Windows cmd 元字符校验。

    如果工作区路径含有 cmd 元字符（& | < > ^ " %），且命令里使用了
    ``$prompt_file``，则检查解析后的绝对路径是否也含有元字符——避免
    路径在命令里被裸插导致命令拆分或参数展开错误。

    规则：
    1. 若命令里不含 ``$prompt`` 也不含 ``$prompt_file``，抛 ValueError，
       提示「必须包含会被实际替换的占位符」。
    2. 若操作系统非 Windows（os.name != "nt"），直接返回（此函数在
       Windows 环境下按调用）。
    3. 若命令里含会被实际替换的 ``$prompt``，抛 ValueError（cmd.exe
       无法安全接收多行提示词，应改用 ``$prompt_file``）。
    4. 若命令里含会被实际替换的 ``$prompt_file``，取 workspace 的
       ``Path.resolve()`` 结果，检查路径字符串是否含有 cmd 元字符。
    """
    if "$prompt" not in command and "$prompt_file" not in command:
        raise ValueError(f"{field}: 必须包含会被实际替换的占位符")

    if os.name != "nt":
        return

    from .agents import _windows_placeholder_starts
    prompt_starts = list(_windows_placeholder_starts(command, "$prompt"))
    prompt_file_starts = list(
        _windows_placeholder_starts(command, "$prompt_file"))
    if prompt_starts:
        raise ValueError(
            f"{field}: Windows 下不能使用 $prompt（cmd.exe 无法安全传递"
            "多行提示词），请改用 $prompt_file")
    if not prompt_file_starts:
        return

    _META_RE = re.compile(r'[&|<>^"%]')
    try:
        resolved = os.path.realpath(os.path.expanduser(workspace))
    except (OSError, ValueError, RuntimeError):
        raise ValueError(f"{field}: 工作区路径无效") from None
    if _META_RE.search(resolved):
        raise ValueError(
            f"{field}: 工作区路径含 cmd 元字符，无法安全传递 $prompt_file")
