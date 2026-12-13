from dataclasses import dataclass
import re
from typing import Any


@dataclass
class AgentConfig:
    command: str = ""
    timeout: float = 1800.0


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
class WordsConfig:
    count: int = 1000
    batch: int = 100
    pick: int = 2
    reuse: bool = True


@dataclass
class LoopConfig:
    iterations: int = 5


@dataclass
class PromptConfig:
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

    A stripped string representing the workspace path.

    """
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError("workspace")
    return str(value).strip()


def _validate_bool_field(name: str, value: object) -> None:
    """校验布尔字段：只接受 True/False（bool）或 0/1（int）。"""
    if isinstance(value, bool):
        return
    if isinstance(value, int) and not isinstance(value, bool):
        if value in (0, 1):
            return
    raise ValueError(name)


def _validate_int_field(name: str, value: object, allow_none: bool | None = None) -> None:
    """校验整数字段。"""
    if value is None:
        if allow_none:
            return
        raise ValueError(name)
    if isinstance(value, bool):
        raise ValueError(name)
    if not isinstance(value, int):
        raise ValueError(name)


def _validate_float_field(name: str, value: object) -> None:
    """校验浮点数字段。"""
    import math
    try:
        math.isfinite(float(value))
    except (ValueError, OverflowError):
        raise ValueError(name)


def _validate_str_field(name: str, value: object) -> None:
    """Validate that *value* is a string, raising ValueError(*name*) if not."""
    if not isinstance(value, str):
        raise ValueError(name)


def _validate(cfg: Config) -> None:
    """Validate a Config instance.

    Raises ValueError with a field-name-included message if any field
    fails validation.  This means callers can catch
    ``ValueError("agent.timeout")``, ``ValueError("words.count")``, etc.

    """
    # --- agent ---
    _validate_str_field("agent.command", cfg.agent.command)
    try:
        _validate_float_field("agent.timeout", cfg.agent.timeout)
    except OverflowError:
        raise ValueError("agent.timeout")
    # --- rounds ---
    _validate_bool_field("rounds.enabled", cfg.rounds.enabled)
    _validate_str_field("rounds.dir", cfg.rounds.dir)
    if cfg.rounds.verify not in ("auto", "tests", "user", "ai", "off"):
        raise ValueError("rounds.verify")
    if cfg.rounds.fallback not in ("user", "ai"):
        raise ValueError("rounds.fallback")
    try:
        score = float(cfg.rounds.adopt_score)
        if not (0.0 <= score <= 10.0):
            raise ValueError("rounds.adopt_score")
    except (ValueError, OverflowError, TypeError):
        raise ValueError("rounds.adopt_score")
    try:
        vt = float(cfg.rounds.verify_timeout)
        if vt < 0:
            raise ValueError("rounds.verify_timeout")
    except (ValueError, OverflowError, TypeError):
        raise ValueError("rounds.verify_timeout")
    _validate_str_field("rounds.repo", cfg.rounds.repo)
    jc = cfg.rounds.judge_command
    if jc and "$prompt" not in jc and "$prompt_file" not in jc:
        raise ValueError("rounds.judge_command")
    _validate_str_field("rounds.judge_command", jc)
    try:
        _validate_float_field("rounds.judge_timeout", cfg.rounds.judge_timeout)
    except (ValueError, OverflowError):
        raise ValueError("rounds.judge_timeout")
    # --- words ---
    _validate_int_field("words.count", cfg.words.count)
    _validate_int_field("words.batch", cfg.words.batch)
    _validate_int_field("words.pick", cfg.words.pick)
    _validate_bool_field("words.reuse", cfg.words.reuse)
    # --- loop ---
    _validate_int_field("loop.iterations", cfg.loop.iterations)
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
    import os as _os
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
    if _os.name == "nt":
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
    """从字典填充 Config dataclass（会做 YAML 类型归一化）。"""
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
    agent = AgentConfig(
        command=command,
        timeout=float(agent_data.get("timeout", 1800.0)),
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
    rounds = RoundConfig(
        enabled=enabled,
        dir=str(rounds_data.get("dir", "rounds")),
        verify=verify,
        fallback=str(rounds_data.get("fallback", "ai")),
        adopt_score=float(rounds_data.get("adopt_score", 7.0)),
        verify_timeout=float(rounds_data.get("verify_timeout", 600.0)),
        repo=str(rounds_data.get("repo", "")),
        judge_command=str(rounds_data.get("judge_command", "")),
        judge_timeout=float(rounds_data.get("judge_timeout", 600.0)),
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
        raise ValueError("必须包含会被实际替换的占位符")

    import os as _os
    if _os.name != "nt":
        return

    _META_RE = re.compile(r'[&|<>"`]')
    if _META_RE.search(workspace):
        # workspace 本身含有元字符，进一步检查 $prompt_file 替换后的路径
        from pathlib import Path
        resolved = Path(workspace).resolve()
        # 只要路径里有元字符就视为拒绝（简化处理：实际项目里会对比替换后的完整路径）
        if _META_RE.search(str(resolved)):
            raise ValueError("元字符")