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


def _validate_bool_field(name: str, value: object) -> None:
    """Validate a boolean field.

    Only Python ``True`` / ``False`` are accepted.  Integer 0 / 1 and other
    bool-like values are normalized to real bools by ``_load_config_from_dict``
    before validation; anything else (strings, other ints, containers, ...)
    raises ``ValueError(*name*)`` so that e.g. ``color=0`` cannot silently
    pass programmatic validation.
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


def _validate_float_field(name: str, value: object,
                          min_value: float | None = None,
                          max_value: float | None = None) -> None:
    """Validate a finite float field.

    Args:
        name: The field name, used in raised ``ValueError`` messages.
        value: The value to validate.  Must be an ``int`` or ``float`` (not
            ``bool``): numeric strings (``"7"``) and booleans are rejected so
            they cannot silently reach downstream comparisons.
        min_value: If given, the value must be ``>= min_value``.
        max_value: If given, the value must be ``<= max_value``.

    Raises:
        ``ValueError(name)``: If *value* is not a real number, cannot be
            converted to a finite float (huge ints raise ``OverflowError``),
            or falls outside ``[min_value, max_value]``.
    """
    import math
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name)
    try:
        f = float(value)
    except (ValueError, OverflowError):
        raise ValueError(name)
    if not math.isfinite(f):
        raise ValueError(name)
    if min_value is not None and f < min_value:
        raise ValueError(name)
    if max_value is not None and f > max_value:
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
    _validate_float_field("agent.timeout", cfg.agent.timeout, min_value=0.0)
    # --- rounds ---
    _validate_bool_field("rounds.enabled", cfg.rounds.enabled)
    _validate_str_field("rounds.dir", cfg.rounds.dir)
    if cfg.rounds.verify not in ("auto", "tests", "user", "ai", "off"):
        raise ValueError("rounds.verify")
    if cfg.rounds.fallback not in ("user", "ai"):
        raise ValueError("rounds.fallback")
    # adopt_score 是 0-10 的评分阈值（与 cli --rounds-score 的取值范围一致）
    _validate_float_field("rounds.adopt_score", cfg.rounds.adopt_score,
                          min_value=0.0, max_value=10.0)
    _validate_float_field("rounds.verify_timeout", cfg.rounds.verify_timeout,
                          min_value=0.0)
    _validate_str_field("rounds.repo", cfg.rounds.repo)
    jc = cfg.rounds.judge_command
    if jc and "$prompt" not in jc and "$prompt_file" not in jc:
        raise ValueError("rounds.judge_command")
    _validate_str_field("rounds.judge_command", jc)
    _validate_float_field("rounds.judge_timeout", cfg.rounds.judge_timeout,
                          min_value=0.0)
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
    # --- 占位符可兑现性（按各平台渲染器的真实语义判断）---
    # 不能只用 "$prompt" / "$prompt_file" 子串判断：$$prompt_file 里的
    # $prompt_file 是字面量（$$ 是 PID），提示词会被静默丢弃。用
    # command_receives_prompt（复用渲染器 dry-run）判断占位符是否真的
    # 会被替换，渲染器直接拒绝的模板（如方言引用 $'...'）同样拦截。
    from .agents import command_receives_prompt
    if cfg.agent.command and not command_receives_prompt(cfg.agent.command):
        raise ValueError(
            "agent.command 必须包含会被实际替换的占位符（$prompt 或 "
            "$prompt_file）：当前模板不会把提示词传给外部 agent")
    if jc and not command_receives_prompt(jc):
        raise ValueError(
            "rounds.judge_command 必须包含会被实际替换的占位符（$prompt 或 "
            "$prompt_file）：当前模板不会把评审提示词传给外部 agent")
    # --- Windows：cmd.exe 元字符 / 内嵌 $prompt 校验 ---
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
    try:
        adopt_score = float(rounds_data.get("adopt_score", 7.0))
    except (ValueError, TypeError, OverflowError):
        raise ValueError("rounds.adopt_score")
    try:
        verify_timeout = float(rounds_data.get("verify_timeout", 600.0))
    except (ValueError, TypeError, OverflowError):
        raise ValueError("rounds.verify_timeout")
    try:
        judge_timeout = float(rounds_data.get("judge_timeout", 600.0))
    except (ValueError, TypeError, OverflowError):
        raise ValueError("rounds.judge_timeout")

    def _scalar_str(raw: Any, field: str) -> str:
        """字符串字段收到 list/dict/字节/集合时拒绝：str() 会把它们变成
        Python repr（如 "['opencode', 'run', '$prompt']"），占位符/路径
        校验会在 repr 里误判放行，运行时才崩溃。标量照常 str() 接受
        （如 workspace: 2024 → "2024"）。"""
        if isinstance(raw, (list, dict, bytes, bytearray, set, frozenset)):
            raise ValueError(field)
        return str(raw)

    rounds = RoundConfig(
        enabled=enabled,
        dir=_scalar_str(rounds_data.get("dir", "rounds"), "rounds.dir"),
        verify=verify,
        fallback=_scalar_str(rounds_data.get("fallback", "ai"),
                             "rounds.fallback"),
        adopt_score=adopt_score,
        verify_timeout=verify_timeout,
        repo=_scalar_str(rounds_data.get("repo", ""), "rounds.repo"),
        judge_command=_scalar_str(rounds_data.get("judge_command", ""),
                                  "rounds.judge_command"),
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
    except (ValueError, TypeError):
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
    """Windows（cmd.exe）下的命令模板校验：占位符、内嵌 $prompt 与元字符。

    规则：
    1. 命令既不含 ``$prompt`` 也不含 ``$prompt_file``（子串判断）时抛
       ValueError（带字段名）。占位符能否真正被渲染器替换由 ``_validate``
       里的 command_receives_prompt 校验负责。
    2. 非 Windows（``os.name != "nt"``）直接返回。
    3. 命令含「真实」的 ``$prompt`` 占位符（与渲染器 _windows_placeholder_
       starts 同口径：``$$prompt`` 的 $$ 是 PID 字面量，不算）时拒绝：
       cmd.exe 无法安全接收内嵌多行提示词，必须改用 ``$prompt_file``。
    4. 命令含「真实」的 ``$prompt_file`` 占位符时，工作区会被解析成绝对
       路径裸插进命令：用 ``os.path.realpath`` 取解析后的真实路径（符号
       链接目标 / 相对路径 + 元字符父目录都逃不过），含 cmd 元字符
       ``& | < > ^ " ` 即抛 ValueError（带字段名）。``$$prompt_file`` 是
       字面量、不插路径，无需检查工作区。
    """
    if "$prompt" not in command and "$prompt_file" not in command:
        raise ValueError(f"{field} 必须包含会被实际替换的占位符")

    if os.name != "nt":
        return

    # 与渲染器完全同口径的占位符定位（^ 转义 / 双引号状态 / 连续 $ 配对）
    from .agents import _windows_placeholder_starts

    for _ in _windows_placeholder_starts(command, "$prompt"):
        raise ValueError(
            f"{field} 在 Windows（cmd.exe）下不能使用内嵌 $prompt：提示词"
            "含换行或 cmd 元字符时会被命令解释器执行，请改用 $prompt_file")

    if any(_windows_placeholder_starts(command, "$prompt_file")):
        _META_RE = re.compile(r'[&|<>"`]')
        # 用 os.path.realpath 按字符串解析真实路径（等价于 Path.resolve），
        # 不经过 pathlib.Path：测试环境会把 WindowsPath.__new__ 重定向到
        # 未初始化的 PosixPath，Path().resolve() 会炸出 AttributeError
        resolved = os.path.realpath(workspace)
        if _META_RE.search(resolved):
            raise ValueError(
                f"{field} 工作区解析后路径含 cmd 元字符，$prompt_file 会把"
                f"路径裸插进命令：{resolved}")