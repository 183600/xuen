"""Configuration parsing, validation, and data structures."""
from __future__ import annotations

import math
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import yaml


# ----------------------------------------------------------------------
# Helpers for test environment where os.name is monkeypatched to "nt" on Linux
# ----------------------------------------------------------------------
def _is_real_windows() -> bool:
    """Check if actually running on Windows (not just os.name monkeypatch)."""
    return sys.platform == "win32"


def _safe_expanduser(path: str) -> str:
    """Expand ~ without pathlib when os.name is monkeypatched."""
    if path.startswith("~"):
        home = os.path.expanduser("~")
        return os.path.join(home, path[2:]) if len(path) > 1 else home
    return path


def _safe_is_file(path: str) -> bool:
    """Check if file exists without pathlib when os.name is monkeypatched."""
    return os.path.isfile(path)


def _safe_resolve(path: str) -> str:
    """Resolve path without pathlib when os.name is monkeypatched."""
    try:
        return os.path.realpath(os.path.expanduser(path))
    except Exception:
        return path


# ----------------------------------------------------------------------
# Parsing helpers
# ----------------------------------------------------------------------
def _parse_bool(value: Any, field_name: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value == 0:
            return False
        if value == 1:
            return True
        raise ValueError(f"{field_name}: 布尔字段只接受 0/1，得到 {value!r}")
    if isinstance(value, float):
        raise ValueError(f"{field_name}: 布尔字段不能是浮点数")
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("true", "yes", "on", "1"):
            return True
        if v in ("false", "no", "off", "0"):
            return False
    raise ValueError(f"{field_name}: 需要布尔值，得到 {value!r}")


def _parse_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{field_name}: 整数字段不能是布尔值")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError(f"{field_name}: 需要整数，得到 {value!r}")
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            raise ValueError(f"{field_name}: 需要整数，得到 {value!r}")
    raise ValueError(f"{field_name}: 需要整数，得到 {value!r}")


def _parse_float(value: Any, field_name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field_name}: 数值字段不能是布尔值")
    if isinstance(value, int):
        try:
            return float(value)
        except OverflowError:
            raise ValueError(f"{field_name}: 数值超出范围")
    if isinstance(value, float):
        return value
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            raise ValueError(f"{field_name}: 需要数值，得到 {value!r}")
        except OverflowError:
            raise ValueError(f"{field_name}: 数值超出范围")
    raise ValueError(f"{field_name}: 需要数值，得到 {value!r}")


def _parse_iterations(value: Any) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("loop.iterations: 不能是布尔值")
    if isinstance(value, int):
        if value < 1:
            raise ValueError("loop.iterations: 必须 >= 1 或 inf")
        if value > sys.maxsize:
            raise ValueError("loop.iterations: 数值超出范围")
        return value
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError("loop.iterations: 必须是整数或 inf")
        v = int(value)
        if v < 1:
            raise ValueError("loop.iterations: 必须 >= 1 或 inf")
        if v > sys.maxsize:
            raise ValueError("loop.iterations: 数值超出范围")
        return v
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("inf", ".inf", "+.inf", "infinite", "∞", "-1"):
            return None
        try:
            iv = int(v)
        except ValueError:
            raise ValueError("loop.iterations: 必须是整数或 inf")
        if iv < 1:
            raise ValueError("loop.iterations: 必须 >= 1 或 inf")
        if iv > sys.maxsize:
            raise ValueError("loop.iterations: 数值超出范围")
        return iv
    raise ValueError("loop.iterations: 必须是整数或 inf")


def _parse_workspace(value: Any) -> str:
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError("workspace")
    if value is None:
        raise ValueError("workspace")
    return str(value).strip()


def _parse_string(value: Any, field_name: str) -> str:
    if value is None:
        raise ValueError(f"{field_name}: 不能为空")
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError(f"{field_name}: 必须是字符串，得到 {type(value).__name__}")
    return str(value).strip()


_P_PROMPT = re.compile(r"(?<![A-Za-z0-9_$])\$prompt(?:_file)?\b")


def _command_receives_prompt(cmd: str) -> bool:
    return bool(_P_PROMPT.search(cmd))


def _validate_prompt_placeholder(cmd: str, field_name: str) -> None:
    if not _command_receives_prompt(cmd):
        raise ValueError(
            f"{field_name}: 命令模板必须包含会被实际替换的 $prompt 或 $prompt_file"
        )


# Windows-specific validation
_WIN_METACHARS = re.compile(r"[&%^|<>]")

# Regex to find $prompt_file with any number of leading $ signs
# Captures the leading $ signs in group 1
_PROMPT_FILE_RE = re.compile(r"(\$*)\$prompt_file\b")


def _validate_windows_command(field_name: str, command: str, workspace: str) -> None:
    if os.name != "nt":
        return
    # Check for $prompt (not $prompt_file) - must reject
    # But allow $$prompt (escaped literal) and $$$prompt (third $ resolves)
    if "$prompt" in command and "$prompt_file" not in command:
        if re.search(r"(?<!\$)\$prompt\b", command):
            raise ValueError(
                f"{field_name}: Windows 下 $prompt 无法安全传递多行提示词，请改用 $prompt_file"
            )
    # Check $prompt_file occurrences: count leading $ signs
    # Odd number (1, 3, 5...) = resolves to placeholder, check workspace metachars
    # Even number (2, 4, 6...) = literal, no metachar check needed
    check_ws = _safe_resolve(workspace)
    has_resolving_placeholder = False
    for match in _PROMPT_FILE_RE.finditer(command):
        leading_dollars = match.group(1)
        # Total $ signs = len(leading_dollars) + 1 (the one before prompt_file)
        total_dollars = len(leading_dollars) + 1
        if total_dollars % 2 == 1:  # odd = resolves
            has_resolving_placeholder = True
    if has_resolving_placeholder and _WIN_METACHARS.search(check_ws):
        raise ValueError(
            f"{field_name}: 工作区路径含 cmd 元字符（& % ^ | < >），"
            f"无法安全拼入 $prompt_file。请更换工作区或在配置中显式指定无元字符路径。"
        )


# ----------------------------------------------------------------------
# Config dataclasses
# ----------------------------------------------------------------------
@dataclass
class AgentConfig:
    command: str = 'agent "$prompt"'
    timeout: float = 1800.0


@dataclass
class PromptConfig:
    max_state_chars: int = 60000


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
class RoundsConfig:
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
class Config:
    agent: AgentConfig = field(default_factory=AgentConfig)
    extra_notes: str = ""
    prompt: PromptConfig = field(default_factory=PromptConfig)
    words: WordsConfig = field(default_factory=WordsConfig)
    loop: LoopConfig = field(default_factory=LoopConfig)
    rounds: RoundsConfig = field(default_factory=RoundsConfig)
    tui: bool = True
    color: bool = True
    workspace: str = "./workspace"


# ----------------------------------------------------------------------
# YAML loading
# ----------------------------------------------------------------------
def _load_yaml(path: str) -> dict:
    # Use os.path functions to avoid pathlib issues when os.name is monkeypatched
    expanded = _safe_expanduser(path)
    if not _safe_is_file(expanded):
        raise FileNotFoundError(path)
    with open(expanded, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError("配置文件顶层必须是映射")
    return data


def _get_mapping(data: dict, key: str) -> dict:
    val = data.get(key, {})
    if not isinstance(val, dict):
        raise ValueError(f"{key}: 必须是映射")
    return val


# ----------------------------------------------------------------------
# Validation
# ----------------------------------------------------------------------
_VERIFY_MODES = ("auto", "tests", "user", "ai", "off")
_FALLBACK_SCORERS = ("user", "ai")


def _validate(cfg: Config) -> None:
    # agent
    if not isinstance(cfg.agent, AgentConfig):
        raise ValueError("agent: 必须是映射")
    if not isinstance(cfg.agent.command, str):
        raise ValueError("agent.command: 必须是字符串")
    if not cfg.agent.command.strip():
        raise ValueError("agent.command: 不能为空")
    _validate_prompt_placeholder(cfg.agent.command, "agent.command")
    if os.name == "nt":
        _validate_windows_command("agent.command", cfg.agent.command, cfg.workspace)
    if not isinstance(cfg.agent.timeout, (int, float)) or isinstance(cfg.agent.timeout, bool):
        raise ValueError("agent.timeout: 必须是数值")
    cfg.agent.timeout = _parse_float(cfg.agent.timeout, "agent.timeout")
    if not math.isfinite(cfg.agent.timeout) or cfg.agent.timeout <= 0:
        raise ValueError("agent.timeout: 必须是有限正数")

    # extra_notes
    if not isinstance(cfg.extra_notes, str):
        raise ValueError("extra_notes: 必须是字符串")
    cfg.extra_notes = _parse_string(cfg.extra_notes, "extra_notes")

    # prompt
    if not isinstance(cfg.prompt, PromptConfig):
        raise ValueError("prompt: 必须是映射")
    if not isinstance(cfg.prompt.max_state_chars, int) or isinstance(cfg.prompt.max_state_chars, bool):
        raise ValueError("prompt.max_state_chars: 必须是整数")
    cfg.prompt.max_state_chars = _parse_int(cfg.prompt.max_state_chars, "prompt.max_state_chars")
    if cfg.prompt.max_state_chars < 0:
        raise ValueError("prompt.max_state_chars: 不能为负")

    # words
    if not isinstance(cfg.words, WordsConfig):
        raise ValueError("words: 必须是映射")
    for fname in ("count", "batch", "pick"):
        val = getattr(cfg.words, fname)
        if not isinstance(val, int) or isinstance(val, bool):
            raise ValueError(f"words.{fname}: 必须是整数")
    cfg.words.count = _parse_int(cfg.words.count, "words.count")
    if cfg.words.count < 1:
        raise ValueError("words.count: 必须 >= 1")
    cfg.words.batch = _parse_int(cfg.words.batch, "words.batch")
    if cfg.words.batch < 1:
        raise ValueError("words.batch: 必须 >= 1")
    cfg.words.pick = _parse_int(cfg.words.pick, "words.pick")
    if cfg.words.pick < 0:
        raise ValueError("words.pick: 不能为负")
    if not isinstance(cfg.words.reuse, bool):
        raise ValueError("words.reuse: 必须是布尔值")
    cfg.words.reuse = _parse_bool(cfg.words.reuse, "words.reuse")

    # loop
    if not isinstance(cfg.loop, LoopConfig):
        raise ValueError("loop: 必须是映射")
    if cfg.loop.iterations is not None:
        if not isinstance(cfg.loop.iterations, int) or isinstance(cfg.loop.iterations, bool):
            raise ValueError("loop.iterations: 必须是整数或 inf")
    cfg.loop.iterations = _parse_iterations(cfg.loop.iterations)

    # rounds
    if not isinstance(cfg.rounds, RoundsConfig):
        raise ValueError("rounds: 必须是映射")
    if not isinstance(cfg.rounds.enabled, bool):
        raise ValueError("rounds.enabled: 必须是布尔值")
    cfg.rounds.enabled = _parse_bool(cfg.rounds.enabled, "rounds.enabled")
    if not isinstance(cfg.rounds.dir, str):
        raise ValueError("rounds.dir: 必须是字符串")
    cfg.rounds.dir = _parse_string(cfg.rounds.dir, "rounds.dir")
    if not cfg.rounds.dir:
        raise ValueError("rounds.dir: 不能为空")
    # Handle YAML 1.1 boolean parsing: off -> False, on/yes -> True
    if isinstance(cfg.rounds.verify, bool):
        cfg.rounds.verify = "off" if cfg.rounds.verify is False else "on"
    if not isinstance(cfg.rounds.verify, str):
        raise ValueError("rounds.verify: 必须是字符串")
    cfg.rounds.verify = _parse_string(cfg.rounds.verify, "rounds.verify").lower()
    if cfg.rounds.verify not in _VERIFY_MODES:
        raise ValueError(f"rounds.verify: 必须是 {_VERIFY_MODES} 之一")
    if isinstance(cfg.rounds.fallback, bool):
        cfg.rounds.fallback = "user" if cfg.rounds.fallback is False else "ai"
    if not isinstance(cfg.rounds.fallback, str):
        raise ValueError("rounds.fallback: 必须是字符串")
    cfg.rounds.fallback = _parse_string(cfg.rounds.fallback, "rounds.fallback").lower()
    if cfg.rounds.fallback not in _FALLBACK_SCORERS:
        raise ValueError(f"rounds.fallback: 必须是 {_FALLBACK_SCORERS} 之一")
    if not isinstance(cfg.rounds.adopt_score, (int, float)) or isinstance(cfg.rounds.adopt_score, bool):
        raise ValueError("rounds.adopt_score: 必须是数值")
    cfg.rounds.adopt_score = _parse_float(cfg.rounds.adopt_score, "rounds.adopt_score")
    if not math.isfinite(cfg.rounds.adopt_score) or not (0.0 <= cfg.rounds.adopt_score <= 10.0):
        raise ValueError("rounds.adopt_score: 必须是 0-10 之间的有限数值")
    if not isinstance(cfg.rounds.verify_timeout, (int, float)) or isinstance(cfg.rounds.verify_timeout, bool):
        raise ValueError("rounds.verify_timeout: 必须是数值")
    cfg.rounds.verify_timeout = _parse_float(cfg.rounds.verify_timeout, "rounds.verify_timeout")
    if not math.isfinite(cfg.rounds.verify_timeout) or cfg.rounds.verify_timeout <= 0:
        raise ValueError("rounds.verify_timeout: 必须是有限正数")
    if not isinstance(cfg.rounds.repo, str):
        raise ValueError("rounds.repo: 必须是字符串")
    cfg.rounds.repo = _parse_string(cfg.rounds.repo, "rounds.repo")
    if not isinstance(cfg.rounds.judge_command, str):
        raise ValueError("rounds.judge_command: 必须是字符串")
    cfg.rounds.judge_command = _parse_string(cfg.rounds.judge_command, "rounds.judge_command")
    if cfg.rounds.judge_command:
        _validate_prompt_placeholder(cfg.rounds.judge_command, "rounds.judge_command")
        if os.name == "nt":
            _validate_windows_command("rounds.judge_command", cfg.rounds.judge_command, cfg.workspace)
    if not isinstance(cfg.rounds.judge_timeout, (int, float)) or isinstance(cfg.rounds.judge_timeout, bool):
        raise ValueError("rounds.judge_timeout: 必须是数值")
    cfg.rounds.judge_timeout = _parse_float(cfg.rounds.judge_timeout, "rounds.judge_timeout")
    if not math.isfinite(cfg.rounds.judge_timeout) or cfg.rounds.judge_timeout <= 0:
        raise ValueError("rounds.judge_timeout: 必须是有限正数")

    # tui, color
    if not isinstance(cfg.tui, bool):
        raise ValueError("tui: 必须是布尔值")
    cfg.tui = _parse_bool(cfg.tui, "tui")
    if not isinstance(cfg.color, bool):
        raise ValueError("color: 必须是布尔值")
    cfg.color = _parse_bool(cfg.color, "color")

    # workspace
    if not isinstance(cfg.workspace, str):
        raise ValueError("workspace: 必须是字符串")
    cfg.workspace = _parse_workspace(cfg.workspace)
    if not cfg.workspace:
        raise ValueError("workspace: 不能为空")


# ----------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------
def load_config(path: str) -> Config:
    """Load configuration from YAML file."""
    data = _load_yaml(path)

    cfg = Config()

    # agent
    agent_data = _get_mapping(data, "agent")
    cfg.agent.command = _parse_string(agent_data.get("command", ""), "agent.command")
    if "timeout" in agent_data:
        cfg.agent.timeout = _parse_float(agent_data["timeout"], "agent.timeout")

    # extra_notes
    if "extra_notes" in data:
        cfg.extra_notes = _parse_string(data["extra_notes"], "extra_notes")

    # prompt
    prompt_data = _get_mapping(data, "prompt")
    if "max_state_chars" in prompt_data:
        cfg.prompt.max_state_chars = _parse_int(prompt_data["max_state_chars"], "prompt.max_state_chars")

    # words
    words_data = _get_mapping(data, "words")
    if "count" in words_data:
        cfg.words.count = _parse_int(words_data["count"], "words.count")
    if "batch" in words_data:
        cfg.words.batch = _parse_int(words_data["batch"], "words.batch")
    if "pick" in words_data:
        cfg.words.pick = _parse_int(words_data["pick"], "words.pick")
    if "reuse" in words_data:
        cfg.words.reuse = _parse_bool(words_data["reuse"], "words.reuse")

    # loop
    loop_data = _get_mapping(data, "loop")
    if "iterations" in loop_data:
        cfg.loop.iterations = _parse_iterations(loop_data["iterations"])

    # rounds
    rounds_data = _get_mapping(data, "rounds")
    if "enabled" in rounds_data:
        cfg.rounds.enabled = _parse_bool(rounds_data["enabled"], "rounds.enabled")
    if "dir" in rounds_data:
        cfg.rounds.dir = _parse_string(rounds_data["dir"], "rounds.dir")
    if "verify" in rounds_data:
        cfg.rounds.verify = rounds_data["verify"]
    if "fallback" in rounds_data:
        cfg.rounds.fallback = rounds_data["fallback"]
    if "adopt_score" in rounds_data:
        cfg.rounds.adopt_score = _parse_float(rounds_data["adopt_score"], "rounds.adopt_score")
    if "verify_timeout" in rounds_data:
        cfg.rounds.verify_timeout = _parse_float(rounds_data["verify_timeout"], "rounds.verify_timeout")
    if "repo" in rounds_data:
        cfg.rounds.repo = _parse_string(rounds_data["repo"], "rounds.repo")
    if "judge_command" in rounds_data:
        cfg.rounds.judge_command = _parse_string(rounds_data["judge_command"], "rounds.judge_command")
    if "judge_timeout" in rounds_data:
        cfg.rounds.judge_timeout = _parse_float(rounds_data["judge_timeout"], "rounds.judge_timeout")

    # tui, color
    if "tui" in data:
        cfg.tui = _parse_bool(data["tui"], "tui")
    if "color" in data:
        cfg.color = _parse_bool(data["color"], "color")

    # workspace
    if "workspace" in data:
        cfg.workspace = _parse_workspace(data["workspace"])

    _validate(cfg)
    return cfg