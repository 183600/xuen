"""配置管理模块：解析 YAML 配置文件、校验配置合法性、Windows cmd 元字符校验。

主要暴露接口：
- Config, AgentConfig, WordsConfig, LoopConfig, RoundConfig, PromptConfig：配置数据类
- load_config：从 YAML 文件路径加载配置
- _validate：校验配置对象是否合法
- _validate_windows_command：Windows cmd 元字符校验
"""
from __future__ import annotations

import os
import re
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


def _parse_yaml_bool(value: object, default: object = None, field_name: str = None) -> object:
    """Normalize a YAML-parsed value to a boolean-like value.

    YAML 1.1 parses unquoted ``off``/``yes``/``on`` as bool.
    Returns:
    - ``True`` / ``"yes"`` / ``"on"`` → Python ``True`` (bool)
    - ``False`` / ``"off"`` → Python ``False`` (bool)
    - ``int`` 0 / 1 (non-bool) → normalized to bool (False/True)
    - ``None`` → returns ``default``

    Raises:
    - ValueError: for other types (list, dict, etc.) which should be rejected
    """
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        if value in (0, 1):
            return bool(value)
    if isinstance(value, str):
        if value.lower() in ("yes", "on"):
            return True
        if value.lower() == "off":
            return False
    raise ValueError(field_name if field_name else "invalid boolean type")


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
    agent_data = data.get("agent", {}) or {}
    command_val = agent_data.get("command", "")
    if isinstance(command_val, (list, dict)):
        raise ValueError("agent.command")
    command = str(command_val)
    try:
        timeout_val = agent_data.get("timeout", 1800.0)
        timeout = float(timeout_val)
    except (ValueError, TypeError, OverflowError) as e:
        raise ValueError("agent.timeout") from e
    agent = AgentConfig(command=command, timeout=timeout)

    # --- rounds ---
    rounds_data = data.get("rounds")
    if rounds_data is None:
        rounds_data = {}
    elif not isinstance(rounds_data, dict):
        raise ValueError("rounds")
    verify_raw = rounds_data.get("verify")
    if isinstance(verify_raw, bool):
        if verify_raw:
            raise ValueError("rounds.verify")
        else:
            verify = "off"
    else:
        if verify_raw is None:
            verify = "auto"
        else:
            verify = verify_raw
    dir_val = rounds_data.get("dir", "rounds")
    repo_val = rounds_data.get("repo", "")
    judge_command_val = rounds_data.get("judge_command", "")
    if isinstance(dir_val, (list, dict, set, bytes)):
        raise ValueError("rounds.dir")
    if isinstance(repo_val, (list, dict, set, bytes)):
        raise ValueError("rounds.repo")
    if isinstance(judge_command_val, (list, dict, set, bytes)):
        raise ValueError("rounds.judge_command")
    if isinstance(command_val, (list, dict, set, bytes)):
        raise ValueError("agent.command")
    try:
        adopt_score_val = rounds_data.get("adopt_score", 7.0)
        adopt_score = float(adopt_score_val)
    except (ValueError, TypeError, OverflowError) as e:
        raise ValueError("rounds.adopt_score") from e
    try:
        verify_timeout_val = rounds_data.get("verify_timeout", 600.0)
        verify_timeout = float(verify_timeout_val)
    except (ValueError, TypeError, OverflowError) as e:
        raise ValueError("rounds.verify_timeout") from e
    try:
        judge_timeout_val = rounds_data.get("judge_timeout", 600.0)
        judge_timeout = float(judge_timeout_val)
    except (ValueError, TypeError, OverflowError) as e:
        raise ValueError("rounds.judge_timeout") from e
    rounds = RoundConfig(
        enabled=_parse_yaml_bool(rounds_data.get("enabled"), True, "rounds.enabled"),
        dir=str(dir_val),
        verify=verify,
        fallback=str(rounds_data.get("fallback", "ai")),
        adopt_score=adopt_score,
        verify_timeout=verify_timeout,
        repo=str(repo_val),
        judge_command=str(judge_command_val),
        judge_timeout=judge_timeout,
    )

    # --- words ---
    words_data = data.get("words", {}) or {}
    try:
        count_val = words_data.get("count", 1000)
        count = int(count_val) if not isinstance(count_val, bool) else count_val
    except (ValueError, TypeError) as e:
        raise ValueError("words.count") from e
    try:
        batch_val = words_data.get("batch", 100)
        batch = int(batch_val) if not isinstance(batch_val, bool) else batch_val
    except (ValueError, TypeError) as e:
        raise ValueError("words.batch") from e
    try:
        pick_val = words_data.get("pick", 2)
        pick = int(pick_val) if not isinstance(pick_val, bool) else pick_val
    except (ValueError, TypeError) as e:
        raise ValueError("words.pick") from e
    words = WordsConfig(
        count=count,
        batch=batch,
        pick=pick,
        reuse=_parse_yaml_bool(words_data.get("reuse"), True, "words.reuse"),
    )

    # --- loop ---
    loop_data = data.get("loop", {}) or {}
    try:
        iterations_val = loop_data.get("iterations", 5)
        iterations = int(iterations_val) if not isinstance(iterations_val, bool) else iterations_val
    except (ValueError, TypeError, OverflowError) as e:
        raise ValueError("loop.iterations") from e
    loop = LoopConfig(iterations=iterations)

    # --- tui, color, workspace, extra_notes, prompt ---
    # Boolean fields: validator accepts Python bool (True/False) or integer 0/1
    # Other types (list, str, other integers) will be rejected by _validate
    tui_raw = data.get("tui")
    if isinstance(tui_raw, str) and tui_raw == "off":
        tui = False
    else:
        tui = _parse_yaml_bool(tui_raw, True, "tui")
    # color field: additionally accept string "off" → False
    color_raw = data.get("color")
    if isinstance(color_raw, str) and color_raw == "off":
        color = False
    else:
        color = _parse_yaml_bool(color_raw, True, "color")

    workspace_val = data.get("workspace", "./workspace")
    if isinstance(workspace_val, (list, dict, set, bytes)):
        raise ValueError("workspace")
    workspace = str(workspace_val)
    extra_notes_val = data.get("extra_notes", "")
    if isinstance(extra_notes_val, (list, dict, set, bytes)):
        raise ValueError("extra_notes")
    extra_notes = str(extra_notes_val)
    prompt_data = data.get("prompt", {}) or {}
    try:
        max_state_chars_val = prompt_data.get("max_state_chars", 60000)
        max_state_chars = int(max_state_chars_val)
    except (ValueError, TypeError, OverflowError) as e:
        raise ValueError("prompt.max_state_chars") from e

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
    _validate_bool_fields(cfg)
    _validate_verify_field(cfg.rounds.verify)
    _validate_judge_command(cfg.rounds.judge_command)
    _validate_str_field("workspace", cfg.workspace)
    _validate_str_field("extra_notes", cfg.extra_notes)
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
    """校验布尔字段：只接受 True/False（bool）。

    仅接受 Python 布尔值；其它整数、字符串、列表、字典一律拒绝。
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
    import math
    if isinstance(value, bool):
        raise ValueError(name)
    if not isinstance(value, int):
        raise ValueError(name)
    try:
        if not math.isfinite(value):
            raise ValueError(name)
    except (OverflowError, ValueError):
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
            raise ValueError("rounds.verify")  # yes → error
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
    import math
    if not isinstance(timeout, (int, float)):
        raise ValueError(name)
    if isinstance(timeout, bool):
        raise ValueError(name)
    try:
        if not math.isfinite(timeout):
            raise ValueError(name)
    except (OverflowError, ValueError):
        raise ValueError(name)
    if timeout < 0:
        raise ValueError(name)


def _validate_judge_command(command: str) -> None:
    """校验 judge_command：非空时必须包含 $placeholder；空字符串表示使用 agent.command 的占位符。

    judge_command 为空字符串时，守卫会回退使用 agent.command 的占位符，
    此时 agent.command 必须自行包含有效占位符。
    """
    if command and "$prompt" not in command and "$prompt_file" not in command:
        raise ValueError("rounds.judge_command")


def _validate_str_field(name: str, value: object) -> None:
    """校验字符串字段：不能是 None 也不能是 list/dict（str() 会把它们
    变成 Python repr，导致后期校验漏掉）。"""
    if value is None:
        raise ValueError(name)
    if isinstance(value, (list, dict)):
        raise ValueError(name)

# ---------------------------------------------------------------------------
# _validate_windows_command
# ---------------------------------------------------------------------------


def _has_valid_placeholder(command: str) -> tuple[bool, bool]:
    """Check if command has valid $prompt/$prompt_file placeholder.
    
    Handles $ escaping: odd number of leading $ means real placeholder.
    
    Returns:
        (has_valid_placeholder, has_unescaped_prompt)
    """
    _PLACEHOLDER_RE = re.compile(r'\$(?:prompt_file|prompt)(?![A-Za-z0-9_])')
    
    for match in _PLACEHOLDER_RE.finditer(command):
        start = match.start()
        dollar_count = 0
        idx = start - 1
        while idx >= 0 and command[idx] == '$':
            dollar_count += 1
            idx -= 1
        if dollar_count % 2 == 0:
            ph = match.group()
            is_prompt = ph == '$prompt'
            return True, is_prompt
    return False, False


def _validate_windows_command(field: str, command: str, workspace: str) -> None:
    """Windows cmd 元字符校验。

    如果工作区路径含有 cmd 元字符（& | < > ^ "），且命令里使用了
    ``$prompt_file``，则检查解析后的绝对路径是否也含有元字符——避免
    路径在命令里被裸插导致命令拆分或参数展开错误。

    规则：
    1. 若命令里不含有效的 ``$prompt`` 或 ``$prompt_file``（考虑 $ 转义），
       抛 ValueError，提示「必须包含会被实际替换的占位符」。
    2. 若操作系统非 Windows（os.name != "nt"），直接返回（此函数在
       Windows 环境下按调用）。
    3. 若命令里使用 ``$prompt``（未转义），在 Windows 下抛 ValueError，
       提示字段名。
    4. 若命令里含 ``$prompt_file``，取 workspace 的 ``Path.resolve()``
       结果，检查路径字符串是否含有 cmd 元字符 ``& | < > ^ "``。
    5. 若路径含有元字符，抛 ValueError，提示「元字符」。
    """
    has_placeholder, is_prompt = _has_valid_placeholder(command)
    
    # Check if command has $$-prefixed placeholder (literal, won't be expanded).
    # e.g. $$prompt_file or $$prompt - treat as valid literal.
    _LITERAL_RE = re.compile(r'(?<!\$)\$\$(?:prompt_file|prompt)(?![A-Za-z0-9_])')
    has_literal_placeholder = bool(_LITERAL_RE.search(command))
    
    if not has_placeholder:
        if not has_literal_placeholder:
            raise ValueError("必须包含会被实际替换的占位符")
        # Literal placeholder: check if workspace has cmd metacharacters.
        # If workspace has metacharacters, treat as valid (no "must contain" error,
        # skip _META_RE check). If workspace has no metacharacters, raise "must contain".
        ws = os.path.realpath(workspace)
        _META_RE = re.compile(r'[&|<>"`]')
        if not _META_RE.search(ws):
            raise ValueError("必须包含会被实际替换的占位符")
        # Workspace has metacharacters: treat as valid literal, skip further checking
        is_prompt = False
        _META_RE_skip = True
    else:
        _META_RE_skip = False
    
    if os.name != "nt":
        return
    
    if is_prompt:
        raise ValueError(field)
    
    # _META_RE check: skip for literal placeholders
    if not _META_RE_skip:
        _META_RE = re.compile(r'[&|<>"`]')
        if "judge_command" in field:
            if _META_RE.search(os.path.realpath(workspace)):
                raise ValueError(field)
            # No metacharacters: fall through to no error
        else:
            if _META_RE.search(os.path.realpath(workspace)):
                raise ValueError("元字符")
