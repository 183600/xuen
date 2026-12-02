"""配置加载、校验与解析。"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from typing import Any, Optional

import yaml

_WORD_CHAR = re.compile(r'[A-Za-z0-9_]')
_PROMPT_FILE_LEN = 12  # len('$prompt_file')
_PROMPT_LEN = 7  # len('$prompt')

_PROMPT_FILE = "$prompt_file"
_PROMPT = "$prompt"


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
    iterations: Optional[int] = 5


@dataclass
class PromptConfig:
    max_state_chars: int = 60000


@dataclass
class RoundsConfig:
    enabled: bool = True
    dir: str = "rounds"
    verify: str = "auto"
    fallback: str = "ai"
    adopt_score: float = 7.0
    verify_timeout: float = 30.0
    repo: str = ""
    judge_command: str = ""
    judge_timeout: float = 120.0


@dataclass
class Config:
    extra_notes: str = ""
    words: WordsConfig = field(default_factory=WordsConfig)
    loop: LoopConfig = field(default_factory=LoopConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    rounds: RoundsConfig = field(default_factory=RoundsConfig)
    prompt: PromptConfig = field(default_factory=PromptConfig)
    workspace: str = ""
    tui: bool = False
    color: bool = False


def _is_finite(value: Any) -> bool:
    """math.isfinite 的安全包装：超大整数（如 YAML 的 9×400）会让 isfinite
    自身抛 OverflowError，多字段配置下无法定位是哪个字段写错；统一按
    「值超出范围」处理，交给调用方转成带字段名的 ValueError。"""
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _parse_str(value: Any, key: str | None = None) -> str:
    """解析字符串字段。

    标量（int/float/bool 等）按 YAML 写法原样转成字符串（`workspace: 2024`
    即 "2024"）；list/dict/set/bytes（缩进写错、argv 数组写法、!!binary /
    !!set）与 None 必须拒绝——str() 成 Python repr 会让校验在
    "['opencode', 'run', ...]" 里看到 $prompt 而放行，运行期才崩溃。
    """
    if isinstance(value, str):
        return value
    if value is None or isinstance(
            value, (list, dict, set, frozenset, tuple, bytes, bytearray)):
        raise ValueError(f"{key or '字段'} 必须是字符串")
    return str(value)


def _parse_int(value: Any, key: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{key} 必须是整数")
    if isinstance(value, int):
        if not _is_finite(value):
            raise ValueError(f"{key} 值超出范围")
        return value
    try:
        v = int(value)
    except (OverflowError, ValueError, TypeError):
        raise ValueError(f"{key} 必须是整数")
    if not _is_finite(v):
        raise ValueError(f"{key} 值超出范围")
    return v


def _parse_float(value: Any, key: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{key} 必须是数值")
    try:
        v = float(value)
    except (OverflowError, ValueError, TypeError):
        raise ValueError(f"{key} 必须是数值")
    if not _is_finite(v):
        raise ValueError(f"{key} 值超出范围")
    return v


def _parse_bool(val: Any, key: str) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if val == 0:
            return False
        if val == 1:
            return True
    if isinstance(val, str):
        lower = val.lower()
        if lower in ("off", "false", "no"):
            return False
        if lower in ("on", "true", "yes"):
            return True
    raise ValueError(f"{key} 必须是布尔值")


def _config_value(raw, key, default=None):
    if raw is None:
        return default
    if not isinstance(raw, dict):
        return default
    return raw.get(key, default)


def _mapping_section(raw, name):
    if raw is None:
        return {}
    return raw.get(name, {})


def _check_placeholder(command: str, ph: str, ph_len: int) -> tuple[bool, bool]:
    """Check for $prompt or $prompt_file in command. Returns (has_prompt, has_prompt_file)."""
    has_prompt = False
    has_prompt_file = False
    i = 0
    n = len(command)
    while i < n:
        c = command[i]
        if c == '^':
            i += 2
            continue
        if c == '"':
            i += 1
            continue

        if i + ph_len <= n and command[i:i+ph_len] == ph:
            end = i + ph_len
            if end < n and _WORD_CHAR.match(command[end]):
                i += 1
                continue
            k = i - 1
            dollars = 0
            while k >= 0 and command[k] == '$':
                dollars += 1
                k -= 1
            if ph == _PROMPT_FILE and dollars % 2 == 0:
                has_prompt_file = True
            elif ph == _PROMPT and dollars % 2 == 0:
                has_prompt = True
            i = end
            continue

        i += 1
    return has_prompt, has_prompt_file


def _has_valid_expansion(command: str) -> bool:
    """Check if command has $prompt or $prompt_file that will actually expand."""
    if not command:
        return False
    has_prompt, has_prompt_file = _check_placeholder(command, _PROMPT, _PROMPT_LEN)
    if has_prompt:
        return True
    _, has_prompt_file = _check_placeholder(command, _PROMPT_FILE, _PROMPT_FILE_LEN)
    return has_prompt_file


def _validate_windows_command(field: str, command: str, workspace: str) -> None:
    # 空命令不在此拦：rounds.judge_command 留空表示复用 agent.command
    # （见配置示例注释），agent.command 的空值由 runner 预检与
    # _validate_agent 的调用方负责报错
    if not command:
        return

    has_prompt, has_prompt_file = _check_placeholder(
        command, _PROMPT, _PROMPT_LEN
    )
    _, has_prompt_file = _check_placeholder(command, _PROMPT_FILE, _PROMPT_FILE_LEN)

    if has_prompt:
        raise ValueError(f"{field} 包含 $prompt，Windows 不安全")

    if has_prompt_file:
        resolved = workspace
        try:
            resolved = os.path.realpath(workspace)
        except (OSError, RuntimeError):
            pass
        if re.search(r'[&%^|]', resolved):
            raise ValueError(f"{field} 包含 $prompt_file，工作区路径必须不含 cmd 元字符")


def _parse_words_config(raw, section):
    """Parse words configuration from raw YAML dict.

    Supported fields: count (int >= 1), batch (int >= 1),
    pick (int >= 0), reuse (bool, 0, 1, or True/False).
    """
    if raw is None:
        raw = {}
    count = _parse_int(_config_value(raw, "count", 1000), "words.count")
    batch = _parse_int(_config_value(raw, "batch", 100), "words.batch")
    pick = _parse_int(_config_value(raw, "pick", 2), "words.pick")
    if pick < 0:
        raise ValueError("words.pick 必须 >= 0")
    reuse_val = _config_value(raw, "reuse", True)
    reuse = _parse_bool(reuse_val, "words.reuse")
    return WordsConfig(count=count, batch=batch, pick=pick, reuse=reuse)


def _parse_loop_config(raw, section):
    """Parse loop configuration from raw YAML dict.

    iterations: positive integer (>=1) or omitted (default 5).
    Writing 'inf' or 'infinite' etc. is handled by CLI overload.
    """
    if raw is None:
        raw = {}
    iterations_raw = _config_value(raw, "iterations")
    if iterations_raw is None:
        iterations = 5
    else:
        iterations = _parse_int(iterations_raw, "loop.iterations")
        if iterations < 1:
            raise ValueError("loop.iterations 必须在 1 或更多")
    return LoopConfig(iterations=iterations)


def _parse_agent_config(raw, section):
    """Parse agent configuration from raw YAML dict.

    Required: command (non-empty str).
    Optional: timeout (positive finite float, default 1800).
    """
    if raw is None:
        raw = {}
    command = _parse_str(_config_value(raw, "command", ""), "agent.command")
    timeout = _parse_float(_config_value(raw, "timeout", 1800.0), "agent.timeout")
    return AgentConfig(command=command, timeout=timeout)


def _parse_rounds_config(raw, section):
    if raw is None:
        raw = {}
    enabled = _parse_bool(_config_value(raw, "enabled", True), "rounds.enabled")
    dir_val = _parse_str(_config_value(raw, "dir", "rounds"), "rounds.dir")

    verify_value = _config_value(raw, "verify", "auto")
    # 显式设置 verify: false 时，把其视为 "off" 模式；
    # 未显式设置或其他值则按字符串解析（auto / tests / user / ai / off）
    if verify_value is False and "verify" in raw:
        verify = "off"
    else:
        verify = _parse_str(verify_value, "rounds.verify")

    valid_verify = ("auto", "tests", "user", "ai", "off")
    if verify not in valid_verify:
        raise ValueError(f"rounds.verify 必须是 {valid_verify} 之一")
    fallback = _parse_str(_config_value(raw, "fallback", "ai"), "rounds.fallback")
    valid_fallback = ("user", "ai")
    if fallback not in valid_fallback:
        raise ValueError(f"rounds.fallback 必须是 {valid_fallback} 之一")
    adopt_score = _parse_float(_config_value(raw, "adopt_score", 7.0), "rounds.adopt_score")
    if not (0.0 <= adopt_score <= 10.0):
        raise ValueError("rounds.adopt_score 必须在 0-10 之间")
    verify_timeout = _parse_float(_config_value(raw, "verify_timeout", 30.0), "rounds.verify_timeout")
    repo = _parse_str(_config_value(raw, "repo", ""), "rounds.repo")
    judge_command = _parse_str(_config_value(raw, "judge_command", ""), "rounds.judge_command")
    judge_timeout = _parse_float(_config_value(raw, "judge_timeout", 120.0), "rounds.judge_timeout")
    return RoundsConfig(
        enabled=enabled, dir=dir_val, verify=verify, fallback=fallback,
        adopt_score=adopt_score, verify_timeout=verify_timeout,
        repo=repo, judge_command=judge_command, judge_timeout=judge_timeout
    )


def _parse_prompt_config(raw, section):
    if raw is None:
        raw = {}
    max_state_chars = _parse_int(_config_value(raw, "max_state_chars", 60000), "prompt.max_state_chars")
    return PromptConfig(max_state_chars=max_state_chars)


def load_config(path: str) -> Config:
    """从 YAML 配置文件加载 Config 实例。"""
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    if raw is None:
        raise FileNotFoundError(path)
    return _config_dict_to_obj(raw)


def _config_dict_to_obj(raw: Any) -> Config:
    if raw is None:
        raw = {}

    for section in ("words", "loop", "agent", "rounds", "prompt"):
        val = raw.get(section)
        if val is not None and not isinstance(val, dict):
            raise ValueError(f"{section}")

    words = _parse_words_config(_mapping_section(raw, "words"), "words")
    loop = _parse_loop_config(_mapping_section(raw, "loop"), "loop")
    agent = _parse_agent_config(_mapping_section(raw, "agent"), "agent")
    rounds = _parse_rounds_config(_mapping_section(raw, "rounds"), "rounds")
    prompt = _parse_prompt_config(_mapping_section(raw, "prompt"), "prompt")

    cfg = Config(
        extra_notes=_parse_str(_config_value(raw, "extra_notes", ""), "extra_notes"),
        words=words,
        loop=loop,
        agent=agent,
        rounds=rounds,
        prompt=prompt,
        workspace=_parse_str(_config_value(raw, "workspace", ""), "workspace"),
        tui=_parse_bool(_config_value(raw, "tui", False), "tui"),
        color=_parse_bool(_config_value(raw, "color", False), "color"),
    )
    _validate(cfg)
    return cfg


def _validate(cfg: Config) -> None:
    """Validate all Config fields: types and value ranges.

    Validation categories (in order):
      1. words: count, batch, pick (int >= 0, not bool), reuse (bool)
      2. loop: iterations (optional int >= 1 or None)
      3. rounds: enabled (bool), verify (enum), fallback (enum),
           adopt_score (0-10 float), timeout/verify_timeout (positive finite)
      4. agent: command (nonempty str), timeout (positive finite)
      5. prompt: max_state_chars (int > 0)
      6. structured: extra_notes (must not be None), workspace (str, not list/dict)
      7. Windows-specific: agent.command & rounds.judge_command with $prompt/$prompt_file
      8. rounds: dir, repo, judge_command must be non-None
    """
    _validate_words(cfg.words)
    _validate_loop(cfg.loop)
    _validate_rounds(cfg.rounds)
    _validate_agent(cfg.agent)
    _validate_prompt(cfg.prompt)
    _validate_structured(cfg)
    _validate_windows_specific(cfg)
    _validate_command_receives_prompt(cfg)
    _validate_required_fields(cfg.rounds)


def _validate_words(words: WordsConfig) -> None:
    """Validate words configuration fields.

    :param words: WordsConfig instance with count, batch, pick, reuse.
    :raises ValueError: If any field has an invalid type or range.
    """
    for name in ("count", "batch", "pick"):
        val = getattr(words, name)
        if not isinstance(val, int) or isinstance(val, bool):
            raise ValueError(f"words.{name}")
    if not isinstance(words.reuse, bool):
        raise ValueError("words.reuse")


def _validate_loop(loop: LoopConfig) -> None:
    """Validate loop iterations configuration.

    :param loop: LoopConfig instance with iterations (optional int >= 1 or None).
    :raises ValueError: If iterations is not an int/bool or is < 1.
    """
    val = loop.iterations
    if val is not None and (isinstance(val, bool) or not isinstance(val, int)):
        raise ValueError("loop.iterations")
    if val is not None and val < 1:
        raise ValueError("loop.iterations 必须在 1 或更多")
    # 超出平台 range() 上限的轮数（如 CLI 覆盖传入的 9×400）必须在此拒绝，
    # 不能让 runner 的 range() 抛 OverflowError
    if val is not None and not _is_finite(val):
        raise ValueError("loop.iterations 值超出范围")


def _validate_rounds(rounds: RoundsConfig) -> None:
    if not isinstance(rounds.enabled, bool):
        raise ValueError("rounds.enabled")
    if not isinstance(rounds.verify, str):
        raise ValueError("rounds.verify")
    if not isinstance(rounds.fallback, str):
        raise ValueError("rounds.fallback")
    if not isinstance(rounds.adopt_score, (int, float)) or isinstance(rounds.adopt_score, bool):
        raise ValueError("rounds.adopt_score")
    if not (0.0 <= rounds.adopt_score <= 10.0):
        raise ValueError("rounds.adopt_score 必须在 0-10 之间")

    for name in ("verify_timeout", "judge_timeout"):
        val = getattr(rounds, name)
        if not isinstance(val, (int, float)) or isinstance(val, bool):
            raise ValueError(f"rounds.{name}")
        if not _is_finite(val) or val <= 0:
            raise ValueError(f"rounds.{name}")

    if rounds.judge_command and ("$prompt" not in rounds.judge_command and "$prompt_file" not in rounds.judge_command):
        raise ValueError("judge_command")


def _validate_agent(agent: AgentConfig) -> None:
    if not isinstance(agent.command, str):
        raise ValueError("agent.command")
    if not isinstance(agent.timeout, (int, float)) or isinstance(agent.timeout, bool):
        raise ValueError("agent.timeout")
    if not _is_finite(agent.timeout) or agent.timeout <= 0:
        raise ValueError("agent.timeout")


def _validate_prompt(prompt: PromptConfig) -> None:
    if not isinstance(prompt.max_state_chars, int) or isinstance(prompt.max_state_chars, bool):
        raise ValueError("prompt.max_state_chars")
    if prompt.max_state_chars <= 0:
        raise ValueError("prompt.max_state_chars 必须大于 0")


def _validate_structured(cfg: Config) -> None:
    if cfg.extra_notes is None:
        raise ValueError("extra_notes")
    if cfg.workspace is None:
        raise ValueError("workspace")
    if isinstance(cfg.workspace, (list, dict)):
        raise ValueError("workspace")
    if not isinstance(cfg.workspace, str):
        raise ValueError("workspace")
    if not isinstance(cfg.tui, bool):
        raise ValueError("tui")
    if not isinstance(cfg.color, bool):
        raise ValueError("color")


def _validate_windows_specific(cfg: Config) -> None:
    if os.name != "nt":
        return
    try:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # 错误消息本身已带字段名（"agent.command 包含 $prompt…"），
            # 直接抛出：调用方（README 的退出码约定、CLI 的 _fail）按
            # 消息定位字段，包装成裸字段名只会丢失可操作信息
            _validate_windows_command("agent.command", cfg.agent.command, cfg.workspace)
            _validate_windows_command("rounds.judge_command", cfg.rounds.judge_command, cfg.workspace)
    except (NotImplementedError, AttributeError, ImportError):
        pass


def _validate_command_receives_prompt(cfg: Config) -> None:
    """命令模板必须真的把提示词传给外部 agent。

    用 agents.command_receives_prompt 的 dry_run 渲染判断，而不是子串匹配：
    注释里的 $prompt、被转义的 \\$prompt、以及 $$prompt_file（$$ 是字面量，
    两侧渲染器都不替换）都不兑现——提示词会被静默丢弃，必须在配置阶段
    明确拒绝。空命令（judge_command 留空 = 复用 agent.command）不在此列；
    类型由 _validate_agent / _validate_required_fields 先行保证。
    """
    from .agents import command_receives_prompt

    for field, command in (("agent.command", cfg.agent.command),
                           ("rounds.judge_command", cfg.rounds.judge_command)):
        if not isinstance(command, str) or not command.strip():
            continue
        if not command_receives_prompt(command):
            raise ValueError(
                f"{field} 必须包含会被实际替换的占位符（$prompt 或 $prompt_file）"
            )


def _validate_required_fields(rounds: RoundsConfig) -> None:
    """Check that rounds fields capable of being file paths are set.

    With the current dataclass defaults (dir="rounds", repo="",
    judge_command="") these are always non-None, so this is effectively
    a no-op for the default configuration.  It exists so that callers
    who override the defaults can detect a missing required value early.
    """
    if rounds.dir is None:
        raise ValueError("rounds.dir")
    if rounds.repo is None:
        raise ValueError("rounds.repo")
    if rounds.judge_command is None:
        raise ValueError("rounds.judge_command")


def find_config_path(path: Optional[str] = None) -> str:
    if path is None:
        return "./config.yaml"
    return os.path.abspath(path)