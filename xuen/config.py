"""配置管理模块：解析 YAML 配置文件、校验配置合法性、Windows 命令元字符校验。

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
    "_validate_bool_field",
]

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
    agent: AgentConfig = field(
        default_factory=lambda: AgentConfig(command=""))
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
    return cfg


_MISSING = object()


def _parse_section(name: str, value: object) -> dict[str, Any]:
    if value is _MISSING or value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(name)
    return value


def _parse_str(name: str, value: object, default: str) -> str:
    if value is _MISSING or value is None:
        return default
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    raise ValueError(name)


def _parse_bool(name: str, value: object, default: bool) -> bool:
    if value is _MISSING or value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("true", "yes", "on", "1"):
            return True
        if v in ("false", "no", "off", "0"):
            return False
    raise ValueError(name)


def _parse_int(name: str, value: object, default: int) -> int:
    if value is _MISSING or value is None:
        return default
    if isinstance(value, bool):
        raise ValueError(name)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isfinite(value) and value.is_integer():
            return int(value)
        raise ValueError(name)
    if isinstance(value, str):
        try:
            return int(value)
        except (ValueError, TypeError):
            raise ValueError(name)
    raise ValueError(name)


def _parse_float(name: str, value: object, default: float) -> float:
    if value is _MISSING or value is None:
        return default
    if isinstance(value, bool):
        raise ValueError(name)
    if isinstance(value, (int, float, str)):
        try:
            return float(value)
        except (ValueError, OverflowError, TypeError):
            raise ValueError(name)
    raise ValueError(name)


def _parse_iterations(name: str, value: object, default: int) -> int | None:
    if value is _MISSING or value is None:
        return default
    if isinstance(value, bool):
        raise ValueError(name)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isinf(value) and value > 0:
            return None
        if math.isfinite(value) and value.is_integer():
            return int(value)
        raise ValueError(name)
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("inf", ".inf", "+.inf", "infinite", "∞", "-1"):
            return None
        try:
            return int(v)
        except ValueError:
            raise ValueError(name)
    raise ValueError(name)


def _load_config_from_dict(data: dict[str, Any]) -> Config:
    """从字典填充 Config dataclass（会做 YAML 类型归一化）。

    YAML 解析器会根据内容类型自动将值转换为 Python 类型：
    - 未引用的 ``off``/``yes``/``on`` 被视为 bool
    - 整数可能超出预期范围
    - 字符串可能保持不变或被转换

    此函数会对这些 YAML 生成的类型进行正向归一化，确保后续的
    ``_validate`` 校验能得到一致的结果。
    """
    # --- agent ---
    agent_data = _parse_section("agent", data.get("agent", _MISSING))
    agent = AgentConfig(
        command=_parse_str("agent.command",
                           agent_data.get("command", _MISSING), ""),
        timeout=_parse_float("agent.timeout",
                             agent_data.get("timeout", _MISSING), 1800.0),
    )

    # --- rounds ---
    rounds_data = _parse_section("rounds", data.get("rounds", _MISSING))
    # YAML 1.1 可能把未引用的 off/yes/on 解析为 bool
    # 这里正向归一化：False → "off"，True → "on"（让 _validate 来决定是否接受）
    verify = rounds_data.get("verify", _MISSING)
    if verify is _MISSING or verify is None:
        verify = "auto"
    if isinstance(verify, bool):
        verify = "off" if not verify else "on"
    rounds = RoundConfig(
        enabled=_parse_bool("rounds.enabled",
                            rounds_data.get("enabled", _MISSING), True),
        dir=_parse_str("rounds.dir",
                       rounds_data.get("dir", _MISSING), "rounds"),
        verify=verify,
        fallback=_parse_str("rounds.fallback",
                            rounds_data.get("fallback", _MISSING), "ai"),
        adopt_score=_parse_float("rounds.adopt_score",
                                 rounds_data.get("adopt_score", _MISSING),
                                 7.0),
        verify_timeout=_parse_float(
            "rounds.verify_timeout",
            rounds_data.get("verify_timeout", _MISSING), 600.0),
        repo=_parse_str("rounds.repo",
                        rounds_data.get("repo", _MISSING), ""),
        judge_command=_parse_str(
            "rounds.judge_command",
            rounds_data.get("judge_command", _MISSING), ""),
        judge_timeout=_parse_float(
            "rounds.judge_timeout",
            rounds_data.get("judge_timeout", _MISSING), 600.0),
    )

    # --- words ---
    words_data = _parse_section("words", data.get("words", _MISSING))
    words = WordsConfig(
        count=_parse_int("words.count",
                         words_data.get("count", _MISSING), 1000),
        batch=_parse_int("words.batch",
                         words_data.get("batch", _MISSING), 100),
        pick=_parse_int("words.pick",
                        words_data.get("pick", _MISSING), 2),
        reuse=_parse_bool("words.reuse",
                          words_data.get("reuse", _MISSING), True),
    )

    # --- loop ---
    loop_data = _parse_section("loop", data.get("loop", _MISSING))
    loop = LoopConfig(
        iterations=_parse_iterations(
            "loop.iterations", loop_data.get("iterations", _MISSING), 5),
    )

    # --- tui, color, workspace, extra_notes, prompt ---
    tui = _parse_bool("tui", data.get("tui", _MISSING), True)
    color = _parse_bool("color", data.get("color", _MISSING), True)
    workspace = _parse_str("workspace",
                           data.get("workspace", _MISSING), "./workspace")
    extra_notes = _parse_str("extra_notes",
                             data.get("extra_notes", _MISSING), "")
    prompt_data = _parse_section("prompt", data.get("prompt", _MISSING))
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


def _command_receives_prompt(template: str) -> bool:
    from .agents import command_receives_prompt
    return command_receives_prompt(template)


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
    _validate_bool_fields(cfg)
    _validate_verify_field(cfg.rounds.verify)
    _validate_judge_command(cfg.rounds.judge_command)
    _validate_str_field("workspace", cfg.workspace)
    _validate_str_field("extra_notes", cfg.extra_notes)
    if (isinstance(cfg.prompt.max_state_chars, bool)
            or not isinstance(cfg.prompt.max_state_chars, int)
            or cfg.prompt.max_state_chars < 0):
        raise ValueError("prompt.max_state_chars")
    if os.name == "nt":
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
    if agent.command and not _command_receives_prompt(agent.command):
        raise ValueError("agent.command: 必须包含会被实际替换的占位符")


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
    _validate_int_field("loop.iterations", loop.iterations, None)
    if loop.iterations > sys.maxsize:
        raise ValueError("loop.iterations")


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
    try:
        finite = math.isfinite(cfg.rounds.adopt_score)
    except (OverflowError, TypeError):
        finite = False
    if not finite or not (0.0 <= cfg.rounds.adopt_score <= 10.0):
        raise ValueError("rounds.adopt_score")


def _validate_bool_field(name: str, value: object) -> None:
    """校验布尔字段：只接受 True/False（bool）或 0/1（int）。

    仅当整数值为 0 或 1 时接受；其它整数、字符串、列表、字典一律拒绝。
    这是为了防止 YAML 类型在程序意外间接转换为真/假值。

    Args:
        name: 字段名称，用于错误消息
        value: 待校验的值

    Raises:
        ValueError: 当值不符合布尔字段要求时抛出
    """
    if isinstance(value, bool):
        return
    raise ValueError(name)


def _validate_int_field(name: str, value: object, min_val: int | None) -> None:
    """校验整数字段：必须是 int（非 bool）且非负（如有 min_val 则大于等于 min_val）。

    Args:
        name: 字段名称，用于错误消息
        value: 待校验的值
        min_val: 可选的最小值；如果提供，则值必须 >= min_val

    Raises:
        ValueError: 当值不是有效整数时抛出
    """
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
    """校验超时字段必须非负。"""
    if not isinstance(timeout, (int, float)):
        raise ValueError(name)
    if isinstance(timeout, bool):
        raise ValueError(name)
    try:
        finite = math.isfinite(timeout)
    except (OverflowError, TypeError):
        finite = False
    if not finite or timeout < 0:
        raise ValueError(name)


def _validate_judge_command(command: str) -> None:
    """校验 judge_command：非空时必须包含 $placeholder；空字符串表示使用 agent.command 的占位符。

    judge_command 为空字符串时，守卫会回退使用 agent.command 的占位符，
    此时 agent.command 必须自行包含有效占位符。
    """
    if not command:
        return
    if not _command_receives_prompt(command):
        raise ValueError("rounds.judge_command: 必须包含会被实际替换的占位符")


def _validate_str_field(name: str, value: object) -> None:
    """校验字符串字段：不能是 None 也不能是 list/dict（str() 会把它们
    变成 Python repr，导致后期校验漏掉）。"""
    if not isinstance(value, str):
        raise ValueError(name)

# ---------------------------------------------------------------------------
# _validate_windows_command
# ---------------------------------------------------------------------------


def _validate_windows_command(field: str, command: str, workspace: str) -> None:
    """Windows cmd 元字符校验。

    如果工作区路径含有 cmd 元字符（& | < > ^ "），且命令里使用了
    ``$prompt_file``，则检查解析后的绝对路径是否也含有元字符——避免
    路径在命令里被裸插导致命令拆分或参数展开错误。

    规则：
    1. 若命令里不含 ``$prompt`` 也不含 ``$prompt_file``，抛 ValueError，
       提示「必须包含会被实际替换的占位符」。
    2. 若操作系统非 Windows（os.name != "nt"），直接返回（此函数在
       Windows 环境下按调用）。
    3. 若命令里含 ``$prompt_file``，取 workspace 的 ``Path.resolve()``
       结果，检查路径字符串是否含有 cmd 元字符 ``& | < > ^ " ``。
    4. 若路径含有元字符，进一步检查命令里 ``$prompt_file`` 替换后的路径
       是否也含有元字符；如果是，抛 ValueError，提示「元字符」。
    """
    if "$prompt" not in command and "$prompt_file" not in command:
        raise ValueError(f"{field}: 必须包含会被实际替换的占位符")

    if os.name != "nt":
        return

    from .agents import _windows_placeholder_starts
    has_prompt = any(True for _ in _windows_placeholder_starts(command, "$prompt"))
    has_prompt_file = any(
        True for _ in _windows_placeholder_starts(command, "$prompt_file"))
    if has_prompt:
        raise ValueError(
            f"{field}: Windows cmd 无法安全传递 $prompt，请改用 $prompt_file")
    if not has_prompt_file:
        return

    _META_RE = re.compile(r'[&|<>^"`]')
    resolved = os.path.realpath(os.path.expanduser(workspace))
    if _META_RE.search(resolved):
        raise ValueError(f"{field}: 工作区路径包含 Windows cmd 元字符")
