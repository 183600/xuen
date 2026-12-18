import os
from dataclasses import dataclass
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


def _validate_bool_field(name: str, value: object) -> None:
    """Validate a boolean field.

    Accept only Python ``True`` / ``False``.
    Any other type (including integers, strings, etc.)
    raises ``ValueError(*name*)``.
    """

    if isinstance(value, bool):
        return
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
    """Validate a finite float field.

    Args:
        name: The field name, used in raised ``ValueError`` messages.
        value: The value to validate.

    Raises:
        ``ValueError(name)``: If *value* cannot be converted to a finite float.
    """
    import math
    if isinstance(value, bool):
        raise ValueError(name)
    if isinstance(value, (int, float)):
        try:
            if not math.isfinite(value):
                raise ValueError(name)
        except OverflowError:
            raise ValueError(name)
        return
    raise ValueError(name)


def _validate_str_field(name: str, value: object) -> None:
    """Validate that *value* is a string, raising ``ValueError(*name*)`` if not."""
    if not isinstance(value, str):
        raise ValueError(name)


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
    _validate_float_field("agent.timeout", cfg.agent.timeout)
    # --- rounds ---
    _validate_bool_field("rounds.enabled", cfg.rounds.enabled)
    _validate_str_field("rounds.dir", cfg.rounds.dir)
    if cfg.rounds.verify not in ("auto", "tests", "user", "ai", "off"):
        raise ValueError("rounds.verify")
    if cfg.rounds.fallback not in ("user", "ai"):
        raise ValueError("rounds.fallback")
    _validate_float_field("rounds.adopt_score", cfg.rounds.adopt_score)
    if not (0 <= cfg.rounds.adopt_score <= 10):
        raise ValueError("rounds.adopt_score")
    _validate_float_field("rounds.verify_timeout", cfg.rounds.verify_timeout)
    if cfg.rounds.verify_timeout <= 0:
        raise ValueError("rounds.verify_timeout")
    _validate_str_field("rounds.repo", cfg.rounds.repo)
    jc = cfg.rounds.judge_command
    if jc and "$prompt" not in jc and "$prompt_file" not in jc:
        raise ValueError("rounds.judge_command")
    _validate_str_field("rounds.judge_command", jc)
    _validate_float_field("rounds.judge_timeout", cfg.rounds.judge_timeout)
    if cfg.rounds.judge_timeout <= 0:
        raise ValueError("rounds.judge_timeout")
    # --- words ---
    _validate_int_field("words.count", cfg.words.count)
    _validate_int_field("words.batch", cfg.words.batch)
    _validate_int_field("words.pick", cfg.words.pick)
    _validate_bool_field("words.reuse", cfg.words.reuse)
    # --- loop ---
    _validate_int_field("loop.iterations", cfg.loop.iterations)
    # runner 以 range(1, iterations + 1) 生成轮次序列：超出平台 range
    # 上限（C ssize_t）的巨大正整数语义上合法，但 range/len 无法表示，
    # 会让 runner 抛 OverflowError——必须在配置阶段按带字段名的
    # ValueError 拒绝，不能拖到运行期才失败
    if cfg.loop.iterations > sys.maxsize:
        raise ValueError("loop.iterations")
    # --- tui, color, workspace, extra_notes, prompt ---
    _validate_bool_field("tui", cfg.tui)
    _validate_bool_field("color", cfg.color)
    _validate_str_field("workspace", cfg.workspace)
    _validate_str_field("extra_notes", cfg.extra_notes)
    _validate_str_field("prompt.max_state_chars", str(cfg.prompt.max_state_chars))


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
        try:
            command = str(command_raw)
        except Exception:
            raise ValueError("agent.command")
    # float 字段：超出 float 范围的巨大整数（YAML 可解析成巨大 int）会让
    # float() 抛 OverflowError，统一转成带字段名的 ValueError（与下面
    # int 字段的解析口径一致），否则多字段配置无法定位出错字段
    try:
        timeout = float(agent_data.get("timeout", 1800.0))
    except (ValueError, TypeError, OverflowError):
        raise ValueError("agent.timeout")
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
    # 将 False 解释为 "off" 语义，True 会被 _validate 里的 _validate_str_field 拒绝
    if isinstance(verify, bool):
        if not verify:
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

    if isinstance(rounds_data.get("dir"), (list, dict)):
        raise ValueError("rounds.dir")
    dir_val = rounds_data.get("dir", "rounds")
    if not isinstance(dir_val, str):
        dir_val = str(dir_val)
    try:
        adopt_score = float(rounds_data.get("adopt_score", 7.0))
    except (ValueError, TypeError, OverflowError):
        raise ValueError("rounds.adopt_score")
    if not (0 <= adopt_score <= 10):
        raise ValueError("rounds.adopt_score")
    try:
        verify_timeout = float(rounds_data.get("verify_timeout", 600.0))
    except (ValueError, TypeError, OverflowError):
        raise ValueError("rounds.verify_timeout")
    if verify_timeout <= 0:
        raise ValueError("rounds.verify_timeout")
    try:
        judge_timeout = float(rounds_data.get("judge_timeout", 600.0))
    except (ValueError, TypeError, OverflowError):
        raise ValueError("rounds.judge_timeout")
    if isinstance(rounds_data.get("repo"), (list, dict)):
        raise ValueError("rounds.repo")
    if isinstance(rounds_data.get("judge_command"), (list, dict)):
        raise ValueError("rounds.judge_command")
    rounds = RoundConfig(
        enabled=enabled,
        dir=dir_val,
        verify=verify,
        fallback=str(rounds_data.get("fallback", "ai")),
        adopt_score=adopt_score,
        verify_timeout=verify_timeout,
        repo=str(rounds_data.get("repo", "")),
        judge_command=str(rounds_data.get("judge_command", "")),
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
    try:
        count = int(words_data.get("count", 1000))
    except (ValueError, TypeError):
        raise ValueError("words.count")
    try:
        batch = int(words_data.get("batch", 100))
    except (ValueError, TypeError):
        raise ValueError("words.batch")
    try:
        pick = int(words_data.get("pick", 2))
    except (ValueError, TypeError):
        raise ValueError("words.pick")
    words = WordsConfig(
        count=count,
        batch=batch,
        pick=pick,
        reuse=reuse,
    )

    # --- loop ---
    loop_data = data.get("loop", {}) or {}
    # Parse iterations with field-name-included ValueError
    try:
        iterations = int(loop_data.get("iterations", 5))
    except ValueError:
        raise ValueError("loop.iterations")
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
        if raw := color_raw in (0,):
            color = False
        else:
            color = _normalize_bool(color_raw, "color")
    else:
        color = _normalize_bool(color_raw, "color")

    workspace_raw = data.get("workspace")
    if isinstance(workspace_raw, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError("workspace")
    workspace = str(workspace_raw) if workspace_raw is not None else "./workspace"

    extra_notes = str(data.get("extra_notes", ""))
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


def _validate_windows_command(field: str, command: str, workspace: str) -> None:
    """Validate Windows cmd metacharacters in a command template.

    If the workspace path contains cmd metacharacters (``& | < > ^ "``)
    and the command uses ``$prompt_file``, check that the resolved absolute
    path also does not contain metacharacters — otherwise the path would be
    inserted raw into the command, potentially splitting arguments or
    triggering unintended expansion.

    Rules:
    1. If the command contains neither ``$prompt`` nor ``$prompt_file``,
       raise ValueError: "必须包含会被实际替换的占位符".
    2. On non‑Windows systems, this check is skipped (return immediately).
    3. On Windows, commands using ``$prompt`` (not ``$prompt_file``) are
       rejected because the substituted content may contain newlines that
       cmd.exe cannot handle.
    4. If the command contains an unescaped ``$prompt_file``, resolve the
       workspace path and check whether it contains any cmd metacharacters
       ``& | < > ^ " ``.
    5. If the workspace path contains metacharacters, further check whether
       the command with ``$prompt_file`` substituted still contains them;
       if so, raise ValueError: "元字符".

    An unescaped placeholder starts with an odd number of ``$`` characters
    (1, 3, 5, ...), while an even number (``$$``, `$$$$`, ...) represents
    a literal ``$`` (PID character in Windows cmd context).
    """
    if "$prompt" not in command and "$prompt_file" not in command:
        raise ValueError("必须包含会被实际替换的占位符")

    if os.name != "nt":
        return

    def _has_unescaped_placeholder(placeholder: str) -> bool:
        """Check for unescaped $placeholder (preceded by odd number of $)."""
        rest = re.escape(placeholder[1:])
        for m in re.finditer(r'(\$*)(?:' + rest + r')', command):
            if len(m.group(1)) % 2 == 1:
                return True
        return False

    def _has_unescaped_prompt() -> bool:
        """Check for unescaped $prompt (not followed by _file, odd # of $)."""
        for m in re.finditer(r'\$+prompt(?![a-z_])', command, re.IGNORECASE):
            if len(m.group()) % 2 == 1:
                return True
        return False

    if _has_unescaped_prompt():
        raise ValueError(field)

    if _has_unescaped_placeholder('$prompt_file'):
        _META_RE = re.compile(r'[&|<>"`]')
        if _META_RE.search(workspace):
            raise ValueError(field)
        try:
            resolved = os.path.realpath(workspace)
            if _META_RE.search(str(resolved)):
                raise ValueError("元字符")
        except (OSError, ValueError):
            raise ValueError(field)
    elif _has_unescaped_placeholder('$prompt'):
        raise ValueError("必须包含会被实际替换的占位符")