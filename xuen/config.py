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

_MISSING = object()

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
    "_validate_str_field",
    "_parse_yaml_bool",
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
    return cfg


def _parse_yaml_bool(value: object, default: object = None) -> object:
    """Normalize a YAML-parsed value to a boolean when it is a recognized form.

    YAML 1.1 parses unquoted ``off``/``yes``/``on`` as bool, and quoted
    variants such as ``"off"`` should keep the same meaning for boolean
    fields. Unrecognized values are returned unchanged so the validator can
    reject them instead of silently treating them as truthy/falsy.
    """
    if value is None or value is _MISSING:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        if value in (0, 1):
            return bool(value)
        return value
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("yes", "on", "true"):
            return True
        if low in ("off", "no", "false"):
            return False
        return value
    return value


def _parse_str(value: object, default: str) -> object:
    """Coerce scalar YAML values to str; keep non-scalars for validation."""
    if value is _MISSING:
        return default
    if isinstance(value, str):
        return value
    if isinstance(value, (bool, int, float)):
        return str(value)
    return value


def _parse_int(name: str, value: object, default: int) -> object:
    """Parse an integer field, raising ValueError with its field name."""
    if value is _MISSING:
        return default
    if isinstance(value, bool):
        raise ValueError(name)
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.strip())
        except (TypeError, ValueError):
            raise ValueError(name) from None
    raise ValueError(name)


def _parse_float(name: str, value: object, default: float) -> object:
    """Parse a float field, raising ValueError with its field name."""
    if value is _MISSING:
        return default
    if isinstance(value, bool):
        raise ValueError(name)
    try:
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            return float(value.strip())
    except (OverflowError, TypeError, ValueError):
        raise ValueError(name) from None
    raise ValueError(name)


def _parse_iterations(value: object, default: int = 5) -> object:
    """Parse loop.iterations; ``inf`` (or -1) means unlimited (None)."""
    if value is _MISSING or value is None:
        return default
    if isinstance(value, bool):
        raise ValueError("loop.iterations")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isinf(value) and value > 0:
            return None
        raise ValueError("loop.iterations")
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("inf", ".inf", "+.inf", "infinite", "∞", "-1"):
            return None
        try:
            return int(low)
        except ValueError:
            raise ValueError("loop.iterations") from None
    raise ValueError("loop.iterations")


def _load_config_from_dict(data: dict[str, Any]) -> Config:
    """从字典填充 Config dataclass（会做 YAML 类型归一化）。"""
    # --- agent ---
    agent_data = data.get("agent")
    if agent_data is None:
        agent_data = {}
    elif not isinstance(agent_data, dict):
        raise ValueError("agent")
    agent = AgentConfig(
        command=_parse_str(agent_data.get("command", _MISSING), ""),
        timeout=_parse_float("agent.timeout",
                             agent_data.get("timeout", _MISSING), 1800.0),
    )

    # --- rounds ---
    rounds_data = data.get("rounds")
    if rounds_data is None:
        rounds_data = {}
    elif not isinstance(rounds_data, dict):
        raise ValueError("rounds")
    # YAML 1.1 may parse unquoted off/yes/on as bool; normalize verify field
    verify_raw = rounds_data.get("verify", _MISSING)
    if verify_raw is _MISSING or verify_raw is None:
        verify = "auto"
    elif isinstance(verify_raw, bool):
        verify = "off" if not verify_raw else "on"
    else:
        verify = verify_raw
    rounds = RoundConfig(
        enabled=_parse_yaml_bool(rounds_data.get("enabled", _MISSING), True),
        dir=_parse_str(rounds_data.get("dir", _MISSING), "rounds"),
        verify=verify,
        fallback=_parse_str(rounds_data.get("fallback", _MISSING), "ai"),
        adopt_score=_parse_float("rounds.adopt_score",
                                 rounds_data.get("adopt_score", _MISSING), 7.0),
        verify_timeout=_parse_float(
            "rounds.verify_timeout",
            rounds_data.get("verify_timeout", _MISSING), 600.0),
        repo=_parse_str(rounds_data.get("repo", _MISSING), ""),
        judge_command=_parse_str(
            rounds_data.get("judge_command", _MISSING), ""),
        judge_timeout=_parse_float(
            "rounds.judge_timeout",
            rounds_data.get("judge_timeout", _MISSING), 600.0),
    )

    # --- words ---
    words_data = data.get("words")
    if words_data is None:
        words_data = {}
    elif not isinstance(words_data, dict):
        raise ValueError("words")
    words = WordsConfig(
        count=_parse_int("words.count",
                         words_data.get("count", _MISSING), 1000),
        batch=_parse_int("words.batch",
                         words_data.get("batch", _MISSING), 100),
        pick=_parse_int("words.pick",
                        words_data.get("pick", _MISSING), 2),
        reuse=_parse_yaml_bool(words_data.get("reuse", _MISSING), True),
    )

    # --- loop ---
    loop_data = data.get("loop")
    if loop_data is None:
        loop_data = {}
    elif not isinstance(loop_data, dict):
        raise ValueError("loop")
    loop = LoopConfig(
        iterations=_parse_iterations(loop_data.get("iterations", _MISSING)),
    )

    # --- tui, color, workspace, extra_notes, prompt ---
    tui = _parse_yaml_bool(data.get("tui", _MISSING), True)
    color = _parse_yaml_bool(data.get("color", _MISSING), True)

    workspace = _parse_str(data.get("workspace", _MISSING), "./workspace")
    extra_notes = _parse_str(data.get("extra_notes", _MISSING), "")
    prompt_data = data.get("prompt")
    if prompt_data is None:
        prompt_data = {}
    elif not isinstance(prompt_data, dict):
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
    """校验 ``Config`` 对象；若有不合法字段则抛 ``ValueError``。"""
    _validate_str_field("workspace", cfg.workspace)
    _validate_str_field("extra_notes", cfg.extra_notes)
    _validate_agent(cfg.agent)
    _validate_rounds(cfg.rounds)
    _validate_words(cfg.words)
    _validate_loop(cfg.loop)
    _validate_bool_fields(cfg)
    _validate_verify_field(cfg.rounds.verify)
    _validate_judge_command(cfg.rounds.judge_command)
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
        raise ValueError(
            "agent.command：必须包含会被实际替换的占位符"
            "（$prompt 或 $prompt_file）")


def _command_receives_prompt(command: str) -> bool:
    from .agents import command_receives_prompt
    return command_receives_prompt(command)


def _validate_rounds(rounds: RoundConfig) -> None:
    _validate_str_field("rounds.dir", rounds.dir)
    _validate_str_field("rounds.repo", rounds.repo)
    _validate_str_field("rounds.judge_command", rounds.judge_command)
    _validate_str_field("rounds.fallback", rounds.fallback)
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
                        sys.maxsize - 1)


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
    score = cfg.rounds.adopt_score
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError("rounds.adopt_score")
    try:
        finite = math.isfinite(float(score))
    except (OverflowError, ValueError):
        raise ValueError("rounds.adopt_score") from None
    if not finite or not (0.0 <= score <= 10.0):
        raise ValueError("rounds.adopt_score")


def _validate_bool_field(name: str, value: object) -> None:
    """校验布尔字段：只接受 True/False（bool）。"""
    if not isinstance(value, bool):
        raise ValueError(name)


def _validate_int_field(name: str, value: object, min_val: int | None,
                        max_val: int | None = None) -> None:
    """校验整数字段：必须是 int（非 bool）且在给定范围内。"""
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
    """校验超时字段必须是非负有限数值。"""
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError(name)
    try:
        finite = math.isfinite(float(timeout))
    except (OverflowError, ValueError):
        raise ValueError(name) from None
    if not finite or timeout < 0:
        raise ValueError(name)


def _validate_judge_command(command: str) -> None:
    """校验 judge_command：非空时必须包含会被实际替换的占位符。"""
    if command and not _command_receives_prompt(command):
        raise ValueError(
            "rounds.judge_command：必须包含会被实际替换的占位符"
            "（$prompt 或 $prompt_file）")


def _validate_str_field(name: str, value: object) -> None:
    """校验字符串字段必须是 str。"""
    if not isinstance(value, str):
        raise ValueError(name)

# ---------------------------------------------------------------------------
# _validate_windows_command
# ---------------------------------------------------------------------------

_WORD_CHAR_RE = re.compile(r"[A-Za-z0-9_]")


def _has_active_windows_placeholder(command: str, placeholder: str) -> bool:
    """Return whether ``placeholder`` is an active (unpaired-$) placeholder.

    Mirrors ``agents._windows_placeholder_starts``: ``^`` escapes outside
    quotes, double quotes toggle quoting state, and consecutive ``$`` pair up
    so ``$$prompt_file`` is literal while ``$$$prompt_file`` is active.
    """
    i = 0
    in_quotes = False
    n = len(command)
    while i < n:
        ch = command[i]
        if ch == "^" and not in_quotes:
            i += 2
            continue
        if ch == '"':
            in_quotes = not in_quotes
            i += 1
            continue
        if not command.startswith(placeholder, i):
            i += 1
            continue
        end = i + len(placeholder)
        if end < n and _WORD_CHAR_RE.match(command[end]):
            i += 1
            continue
        k = i - 1
        dollars = 0
        while k >= 0 and command[k] == "$":
            dollars += 1
            k -= 1
        if dollars % 2 == 0:
            return True
        i = end
    return False


def _validate_windows_command(field: str, command: str, workspace: str) -> None:
    """Windows cmd 元字符校验。

    在 Windows 下：
    - 拒绝使用 ``$prompt``（多行提示词无法安全嵌入 cmd 命令）；
    - 若命令使用了 ``$prompt_file``，检查工作区解析后的绝对路径是否含
      cmd 元字符（& | < > ^ "），避免路径被裸插导致命令拆分或参数展开错误。
    """
    if os.name != "nt":
        return

    if _has_active_windows_placeholder(command, "$prompt"):
        raise ValueError(
            f"{field}：Windows 下不支持 $prompt 占位符（请改用 $prompt_file）")

    if not _has_active_windows_placeholder(command, "$prompt_file"):
        return

    meta_re = re.compile(r'[&|<>^"]')
    resolved = os.path.realpath(os.path.expanduser(str(workspace)))
    if meta_re.search(resolved):
        raise ValueError(
            f"{field}：解析后的工作区路径包含 Windows cmd 元字符：{resolved}")
