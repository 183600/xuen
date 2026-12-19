from dataclasses import dataclass
import os
import re
import sys
from typing import Any


@dataclass
class AgentConfig:
    """Configuration for the external agent call.

    Attributes:
        command: Shell command template with ``$prompt`` or ``$prompt_file`` placeholder.
        timeout: Maximum seconds to wait for a single agent invocation.
    """

    command: str = ""
    timeout: float = 1800.0


@dataclass
class RoundConfig:
    """Configuration for the round guard (snapshot / verification / adoption)."""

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
class WordsConfig:
    """Configuration for the domain word library.

    Attributes:
        count: Target number of words in the library.
        batch: Number of words to request per agent invocation.
        pick: Number of words to randomly extract each round (0 = disabled).
        reuse: If ``True``, reuse the existing ``words.txt`` when present.
    """

    count: int = 1000
    batch: int = 100
    pick: int = 2
    reuse: bool = True


@dataclass
class LoopConfig:
    """Configuration for the research loop iteration count.

    Use ``inf``, ``.inf``, ``+.inf``, ``infinite``, or ``∞`` for unlimited loops.
    """

    iterations: int = 5


@dataclass
class PromptConfig:
    """Configuration for prompt character budget.

    Attributes:
        max_state_chars: Maximum characters of the prompt sent to the agent.
            Content beyond this limit is truncated at the head/tail in the prompt.
            Use ``0`` to disable truncation (not recommended, may cause execution
            failures due to long commands).
    """

    max_state_chars: int = 60000


@dataclass
class Config:
    agent: AgentConfig = None  # type: ignore
    rounds: RoundConfig = None  # type: ignore
    words: WordsConfig = None  # type: ignore
    loop: LoopConfig = None  # type: ignore
    tui: bool = True
    color: bool = True
    workspace: str = "./workspace"
    extra_notes: str = ""
    prompt: PromptConfig = None  # type: ignore

    def __post_init__(self):
        if self.agent is None:
            self.agent = AgentConfig()
        if self.rounds is None:
            self.rounds = RoundConfig()
        if self.words is None:
            self.words = WordsConfig()
        if self.loop is None:
            self.loop = LoopConfig()
        if self.prompt is None:
            self.prompt = PromptConfig()


def _parse_workspace(value: Any) -> str:
    """Parse workspace config value to a string.

    Args:
        value: The raw config value for workspace.

    Returns:
        A stripped string representing the workspace path.
    Raises ValueError if *value* is a container type (list, dict, etc.).

    """
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError("workspace")
    return str(value).strip()


def _parse_string_field(name: str, value: Any) -> str:
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError(name)
    try:
        return str(value)
    except Exception:
        raise ValueError(name) from None


def _parse_float_field(name: str, value: Any) -> float:
    if isinstance(value, bool):
        raise ValueError(name)
    try:
        return float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(name) from None


def _parse_int_field(name: str, value: Any) -> int:
    if isinstance(value, bool):
        raise ValueError(name)
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError(name)
    if isinstance(value, float) and not value.is_integer():
        raise ValueError(name)
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(name) from None


def _parse_iterations(value: Any) -> int | None:
    if isinstance(value, str):
        raw = value.strip().lower()
        if raw in ("inf", ".inf", "+.inf", "infinite", "∞", "-1"):
            return None
    return _parse_int_field("loop.iterations", value)


def _validate_bool_field(name: str, value: object) -> None:

    """Validate that *value* is a boolean, raising ``ValueError(*name*)`` if not."""

    if not isinstance(value, bool):
        raise ValueError(name)


def _validate_int_field(name: str, value: object, allow_none: bool | None = None) -> None:
    """Validate an integer field.

    Args:
        name: The field name, used in raised ``ValueError`` messages.
        value: The value to validate.
        allow_none: If ``True``, ``None`` is accepted without error.

    Raises:
        ``ValueError(name)``: If *value* is ``None`` (and *allow_none* is not
            ``True``), a ``bool``, or not an ``int``.
    """
    if value is None:
        if allow_none:
            return
        raise ValueError(name)
    if isinstance(value, bool):
        raise ValueError(name)
    if not isinstance(value, int):
        raise ValueError(name)


def _validate_float_field(name: str, value: object) -> None:
    """Validate a finite numeric float field.

    Args:
        name: The field name, used in raised ``ValueError`` messages.
        value: The value to validate.

    Raises:
        ``ValueError(name)``: If *value* is not a finite ``int`` or ``float``.
    """
    import math
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name)
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(name) from None
    if not math.isfinite(number):
        raise ValueError(name)


def _validate_str_field(name: str, value: object) -> None:
    """Validate that *value* is a string, raising ``ValueError(*name*)`` if not."""
    if not isinstance(value, str):
        raise ValueError(name)


def _validate_command_placeholder(name: str, command: str) -> None:
    if not command:
        return
    from .agents import command_receives_prompt
    if not command_receives_prompt(command):
        raise ValueError(f"{name}: 必须包含会被实际替换的占位符")


def _validate(cfg: Config) -> None:
    """Validate a Config instance.

    Raises ``ValueError`` with a field-name-included message if any field
    fails validation.  Callers can catch specific fields, e.g.
    ``ValueError("agent.timeout")``, ``ValueError("words.count")``, etc.

    Validation covers all config sections: agent, rounds, words, loop,
    tui, color, workspace, extra_notes, and prompt.
    """
    # --- agent ---
    _validate_str_field("agent.command", cfg.agent.command)
    _validate_command_placeholder("agent.command", cfg.agent.command)
    _validate_float_field("agent.timeout", cfg.agent.timeout)
    # --- rounds ---
    _validate_bool_field("rounds.enabled", cfg.rounds.enabled)
    _validate_str_field("rounds.dir", cfg.rounds.dir)
    if cfg.rounds.verify not in ("auto", "tests", "user", "ai", "off"):
        raise ValueError("rounds.verify")
    if cfg.rounds.fallback not in ("user", "ai"):
        raise ValueError("rounds.fallback")
    _validate_float_field("rounds.adopt_score", cfg.rounds.adopt_score)
    if not 0.0 <= cfg.rounds.adopt_score <= 10.0:
        raise ValueError("rounds.adopt_score")
    _validate_float_field("rounds.verify_timeout", cfg.rounds.verify_timeout)
    if cfg.rounds.verify_timeout < 0:
        raise ValueError("rounds.verify_timeout")
    _validate_str_field("rounds.repo", cfg.rounds.repo)
    jc = cfg.rounds.judge_command
    _validate_str_field("rounds.judge_command", jc)
    _validate_command_placeholder("rounds.judge_command", jc)
    _validate_float_field("rounds.judge_timeout", cfg.rounds.judge_timeout)
    if cfg.rounds.judge_timeout < 0:
        raise ValueError("rounds.judge_timeout")
    # --- words ---
    _validate_int_field("words.count", cfg.words.count)
    _validate_int_field("words.batch", cfg.words.batch)
    _validate_int_field("words.pick", cfg.words.pick)
    _validate_bool_field("words.reuse", cfg.words.reuse)
    # --- loop ---
    _validate_int_field("loop.iterations", cfg.loop.iterations, allow_none=True)
    # runner 以 range(1, iterations + 1) 生成轮次序列：超出平台 range
    # 上限（C ssize_t）的巨大正整数语义上合法，但 range/len 无法表示，
    # 会让 runner 抛 OverflowError——必须在配置阶段按带字段名的
    # ValueError 拒绝，不能拖到运行期才失败
    if cfg.loop.iterations is not None and cfg.loop.iterations > sys.maxsize:
        raise ValueError("loop.iterations")
    # --- tui, color, workspace, extra_notes, prompt ---
    _validate_bool_field("tui", cfg.tui)
    _validate_bool_field("color", cfg.color)
    _validate_str_field("workspace", cfg.workspace)
    _validate_str_field("extra_notes", cfg.extra_notes)
    _validate_int_field("prompt.max_state_chars", cfg.prompt.max_state_chars)
    if cfg.prompt.max_state_chars < 0:
        raise ValueError("prompt.max_state_chars")
    # 若在 Windows 环境下，对 agent.command 与 rounds.judge_command 进行
    # Windows cmd 元字符校验；避免在 config 级别漏掉校验导致后续运行时出错。
    if os.name == "nt":
        if cfg.agent.command:
            _validate_windows_command("agent.command", cfg.agent.command,
                                      cfg.workspace)
        if cfg.rounds.judge_command:
            _validate_windows_command("rounds.judge_command",
                                      cfg.rounds.judge_command,
                                      cfg.workspace)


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
    if not path.strip():
        raise FileNotFoundError(f"配置文件路径为空: {path!r}")
    try:
        raw = open(path, encoding="utf-8-sig").read()
    except FileNotFoundError:
        raise FileNotFoundError(f"配置文件未找到: {path!r}")
    if not raw.strip():
        raise FileNotFoundError(f"配置文件为空: {path!r}")
    import yaml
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


def _load_config_from_dict(data: dict[str, Any]) -> Config:
    """从字典填充 Config dataclass（会做 YAML 类型归一化）。

    此函数会还原 YAML 类型（如把 ``true``/``false`` 还原为 Python bool，
    将数字字符串还原为 int/float 等），确保填入 dataclass 后的字段类型
    与预期一致。
    """
        # --- agent ---
    agent_data = data.get("agent", {}) or {}
    command_raw = agent_data.get("command")
    if command_raw is None:
        command = ""
    elif isinstance(command_raw, str):
        command = command_raw
    elif isinstance(command_raw, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError("agent.command")
    else:
        command = _parse_string_field("agent.command", command_raw)
    # float 字段：超出 float 范围的巨大整数（YAML 可解析成巨大 int）会让
    # float() 抛 OverflowError，统一转成带字段名的 ValueError（与下面
    # int 字段的解析口径一致），否则多字段配置无法定位出错字段
    timeout = _parse_float_field("agent.timeout",
                                 agent_data.get("timeout", 1800.0))
    agent = AgentConfig(
        command=command,
        timeout=timeout,
    )

    # --- rounds ---
    rounds_data = data.get("rounds")
    if rounds_data is None:
        rounds_data = {}
    elif not isinstance(rounds_data, dict):
        raise ValueError("rounds")
    verify = rounds_data.get("verify")
    if verify is None:
        verify = "auto"
    # YAML 1.1 可能把未引用的 off/yes/on 解析为 bool
    # 将 False 解释为 "off" 语义，True 将被校验拒绝
    if isinstance(verify, bool) and not verify:
        verify = "off"
    # enabled 字段：有效值转 Python bool，无效值透传给 _validate_bool_field
    enabled_raw = rounds_data.get("enabled")
    if enabled_raw is None:
        enabled = True
    elif isinstance(enabled_raw, bool):
        enabled = enabled_raw
    elif isinstance(enabled_raw, int) and not isinstance(enabled_raw, bool):
        if enabled_raw in (0, 1):
            enabled = bool(enabled_raw)
        else:
            enabled = enabled_raw
    else:
        enabled = enabled_raw
    adopt_score = _parse_float_field(
        "rounds.adopt_score", rounds_data.get("adopt_score", 7.0))
    verify_timeout = _parse_float_field(
        "rounds.verify_timeout", rounds_data.get("verify_timeout", 600.0))
    judge_timeout = _parse_float_field(
        "rounds.judge_timeout", rounds_data.get("judge_timeout", 600.0))
    dir_raw = rounds_data.get("dir")
    if isinstance(dir_raw, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError("rounds.dir")
    dir = str(dir_raw) if dir_raw is not None else "rounds"
    repo_raw = rounds_data.get("repo")
    if isinstance(repo_raw, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError("rounds.repo")
    repo = str(repo_raw) if repo_raw is not None else ""
    fallback_raw = rounds_data.get("fallback")
    fallback = (str(fallback_raw) if fallback_raw is not None else "ai")
    judge_command_raw = rounds_data.get("judge_command")
    if isinstance(judge_command_raw,
                  (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError("rounds.judge_command")
    judge_command = (str(judge_command_raw)
                     if judge_command_raw is not None else "")
    rounds = RoundConfig(
        enabled=enabled,
        dir=dir,
        verify=verify,
        fallback=fallback,
        adopt_score=adopt_score,
        verify_timeout=verify_timeout,
        repo=repo,
        judge_command=judge_command,
        judge_timeout=judge_timeout,
    )

    # --- words ---
    words_data = data.get("words", {}) or {}
    reuse_raw = words_data.get("reuse")
    if reuse_raw is None:
        reuse = True
    elif isinstance(reuse_raw, bool):
        reuse = reuse_raw
    elif isinstance(reuse_raw, int) and not isinstance(reuse_raw, bool):
        if reuse_raw in (0, 1):
            reuse = bool(reuse_raw)
        else:
            reuse = reuse_raw
    else:
        reuse = reuse_raw
    # Parse integer fields with field-name-included ValueError
    count = _parse_int_field("words.count", words_data.get("count", 1000))
    batch = _parse_int_field("words.batch", words_data.get("batch", 100))
    pick = _parse_int_field("words.pick", words_data.get("pick", 2))
    words = WordsConfig(
        count=count,
        batch=batch,
        pick=pick,
        reuse=reuse,
    )

    # --- loop ---
    loop_data = data.get("loop", {}) or {}
    # Parse iterations with field-name-included ValueError
    iterations = _parse_iterations(loop_data.get("iterations", 5))
    loop = LoopConfig(
        iterations=iterations,
    )

    # --- tui, color, workspace, extra_notes, prompt ---
    def _normalize_bool(raw, field_name):
        """Normalize a boolean-like value from YAML.

        YAML may parse unquoted ``off``/``yes``/``on`` as booleans.
        This function maps ``False`` / ``0`` → ``False``, and any other
        truthy value (including ``True``) stays as-is; the caller's
        ``_validate_bool_field`` will then reject non‑boolean/non-0/1 ints.
        ``None`` defaults to ``True``.
        """
        if raw is None:
            return True
        if isinstance(raw, bool):
            return raw
        if isinstance(raw, int) and not isinstance(raw, bool):
            if raw in (0, 1):
                return raw in (1,)
        return raw

    tui_raw = data.get("tui")
    tui = _normalize_bool(tui_raw, "tui")

    color_raw = data.get("color")
    if isinstance(color_raw, str) and color_raw == "off":
        color = False
    elif isinstance(color_raw, bool):
        color = color_raw
    elif isinstance(color_raw, int) and not isinstance(color_raw, bool):
        if color_raw in (0,):
            color = False
        else:
            color = _normalize_bool(color_raw, "color")
    else:
        color = _normalize_bool(color_raw, "color")

    workspace_raw = data.get("workspace")
    if isinstance(workspace_raw, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError("workspace")
    workspace = (_parse_workspace(workspace_raw)
                 if workspace_raw is not None else "./workspace")

    extra_notes_raw = data.get("extra_notes")
    extra_notes = ("" if extra_notes_raw is None
                   else _parse_string_field("extra_notes", extra_notes_raw))
    prompt_data = data.get("prompt", {}) or {}
    max_state_chars = _parse_int_field(
        "prompt.max_state_chars", prompt_data.get("max_state_chars", 60000))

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


def _validate_windows_command(field: str, command: str, workspace: str) -> None:
    """Validate Windows cmd metacharacters in a command template.

    If the workspace path contains cmd metacharacters (``& | < > ^ "``)
    and the command uses ``$prompt_file``, check that the resolved absolute
    path also does not contain metacharacters — otherwise the path would be
    inserted raw into the command, potentially splitting arguments or
    triggering unintended expansion.

    Rules:
    1. If the command contains neither ``$prompt`` nor ``$prompt_file``,
       raise ValueError: "{field}: 必须包含会被实际替换的占位符".
    2. On non‑Windows systems, the remaining checks are skipped
       (return immediately).
    3. If the command contains a ``$prompt`` placeholder that would
       actually be substituted (``$$`` pairs are cmd's literal PID, not
       placeholders; pairing mirrors agents._windows_placeholder_starts),
       raise ValueError: cmd.exe cannot safely receive an inline prompt.
    4. If the command contains a ``$prompt_file`` placeholder that would
       actually be substituted, resolve the workspace path
       (expanduser + realpath) and check whether the resolved path contains
       any cmd metacharacters ``& | < > ^ " ``; if so, raise
       ValueError: "{field}: 元字符".
    """
    if not command:
        return
    if "$prompt" not in command and "$prompt_file" not in command:
        raise ValueError(f"{field}: 必须包含会被实际替换的占位符")

    if os.name != "nt":
        return

    from .agents import _windows_placeholder_starts
    prompt_starts = list(_windows_placeholder_starts(command, "$prompt"))
    pfile_starts = list(_windows_placeholder_starts(command, "$prompt_file"))
    if prompt_starts:
        raise ValueError(
            f"{field}: Windows cmd.exe 无法安全接收内嵌 $prompt"
            f"（提示词可能含换行、& 等字符），请改用 $prompt_file")
    if not pfile_starts:
        return

    _META_RE = re.compile(r'[&|<>"`]')
    resolved = os.path.realpath(os.path.expanduser(workspace))
    if _META_RE.search(resolved):
        raise ValueError(f"{field}: 元字符")
