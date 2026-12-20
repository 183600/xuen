"""配置管理模块：解析 YAML 配置文件、校验配置合法性、Windows 命令元字符校验。

主要暴露接口：
- Config, AgentConfig, WordsConfig, LoopConfig, RoundConfig, PromptConfig：配置数据类
- load_config：从 YAML 文件路径加载配置
- _validate：校验配置对象是否合法
- _validate_windows_command：Windows cmd 元字符校验。
"""

from __future__ import annotations

import math
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Any

import yaml

from .agents import _windows_placeholder_starts, command_receives_prompt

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
        if cfg.agent.command:
            _validate_windows_command("agent.command", cfg.agent.command,
                                      cfg.workspace)
        if cfg.rounds.judge_command:
            _validate_windows_command("rounds.judge_command",
                                      cfg.rounds.judge_command,
                                      cfg.workspace)
    return cfg


_INF_ITERATIONS = {"inf", ".inf", "+.inf", "infinite", "∞", "-1"}


def _parse_str(name: str, value: object) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (bool, int, float)):
        return str(value)
    raise ValueError(name)


def _parse_bool(name: str, value: object, default: bool = True) -> bool:
    if value is None:
        return bool(default)
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value in (0, 1):
            return bool(value)
        raise ValueError(name)
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("true", "yes", "on", "1"):
            return True
        if v in ("false", "no", "off", "0"):
            return False
    raise ValueError(name)


def _parse_int(name: str, value: object) -> int:
    if isinstance(value, bool):
        raise ValueError(name)
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.strip(), 10)
        except (ValueError, TypeError) as e:
            raise ValueError(f"{name}: 无效的整数 {value!r}") from e
    raise ValueError(name)


def _parse_float(name: str, value: object) -> float:
    if isinstance(value, bool):
        raise ValueError(name)
    if isinstance(value, (int, float)):
        try:
            return float(value)
        except (OverflowError, ValueError, TypeError) as e:
            raise ValueError(f"{name}: 无效的数值 {value!r}") from e
    if isinstance(value, str):
        try:
            return float(value.strip())
        except (ValueError, OverflowError, TypeError) as e:
            raise ValueError(f"{name}: 无效的数值 {value!r}") from e
    raise ValueError(name)


def _parse_iterations(name: str, value: object) -> int | None:
    if isinstance(value, bool):
        raise ValueError(name)
    if isinstance(value, str):
        v = value.strip().lower()
        if v in _INF_ITERATIONS:
            return None
        try:
            return int(v, 10)
        except (ValueError, TypeError) as e:
            raise ValueError(f"{name}: 无效的轮数 {value!r}") from e
    if isinstance(value, int):
        if value == -1:
            return None
        return value
    if isinstance(value, float):
        if math.isinf(value) and value > 0:
            return None
        if value == -1.0:
            return None
        if value.is_integer():
            return int(value)
        raise ValueError(name)
    raise ValueError(name)


def _section(data: dict[str, _Any], key: str) -> dict[str, _Any]:
    value = data.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(key)
    return value


def _load_config_from_dict(data: dict[str, _Any]) -> Config:
    """从字典填充 Config dataclass（会做 YAML 类型归一化）。"""
    if not isinstance(data, dict):
        raise ValueError("config")

    # --- agent ---
    agent_data = _section(data, "agent")
    agent = AgentConfig(
        command=_parse_str("agent.command", agent_data.get("command", "")),
        timeout=_parse_float("agent.timeout", agent_data.get("timeout", 1800.0)),
    )

    # --- rounds ---
    rounds_data = _section(data, "rounds")
    verify = rounds_data.get("verify")  # 可能是 None（未指定）、bool（off/yes/on）或 str
    # 默认值
    if verify is None:
        verify = "auto"
    # YAML 1.1 可能把未引用的 off/yes/on 解析为 bool
    # 这里正向归一化：False → "off"，True → "on"（让 _validate 来决定是否接受）
    if isinstance(verify, bool):
        verify = "off" if not verify else "on"
    rounds = RoundConfig(
        enabled=_parse_bool("rounds.enabled",
                            rounds_data.get("enabled", True)),
        dir=_parse_str("rounds.dir", rounds_data.get("dir", "rounds")),
        verify=verify,
        fallback=_parse_str("rounds.fallback",
                            rounds_data.get("fallback", "ai")),
        adopt_score=_parse_float("rounds.adopt_score",
                                 rounds_data.get("adopt_score", 7.0)),
        verify_timeout=_parse_float("rounds.verify_timeout",
                                    rounds_data.get("verify_timeout", 600.0)),
        repo=_parse_str("rounds.repo", rounds_data.get("repo", "")),
        judge_command=_parse_str("rounds.judge_command",
                                 rounds_data.get("judge_command", "")),
        judge_timeout=_parse_float("rounds.judge_timeout",
                                   rounds_data.get("judge_timeout", 600.0)),
    )

    # --- words ---
    words_data = _section(data, "words")
    reuse = _parse_bool("words.reuse", words_data.get("reuse", True))
    words = WordsConfig(
        count=_parse_int("words.count", words_data.get("count", 1000)),
        batch=_parse_int("words.batch", words_data.get("batch", 100)),
        pick=_parse_int("words.pick", words_data.get("pick", 2)),
        reuse=reuse,
    )

    # --- loop ---
    loop_data = _section(data, "loop")
    loop = LoopConfig(
        iterations=_parse_iterations("loop.iterations",
                                     loop_data.get("iterations", 5)),
    )

    # --- tui, color, workspace, extra_notes, prompt ---
    # 布尔字段归一化：接受 Python bool、整数 0/1 或常见字符串；
    # 其他类型（list、dict、其它整数）由 _parse_bool 拒绝
    tui = _parse_bool("tui", data.get("tui", True))

    # color 字段：额外处理字符串 "off" → False（由 _parse_bool 统一处理）
    color = _parse_bool("color", data.get("color", True))

    workspace = _parse_str("workspace", data.get("workspace", "./workspace"))
    extra_notes = _parse_str("extra_notes", data.get("extra_notes", ""))
    prompt_data = _section(data, "prompt")
    max_state_chars = _parse_int("prompt.max_state_chars",
                                 prompt_data.get("max_state_chars", 60000))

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
    - 布尔字段：只接受 ``True`` / ``False``（bool），解析阶段已把 0/1 归一化为 bool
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
    _validate_str_field("workspace", cfg.workspace)
    _validate_str_field("extra_notes", cfg.extra_notes)
    _validate_agent(cfg.agent)
    _validate_rounds(cfg.rounds)
    _validate_words(cfg.words)
    _validate_loop(cfg.loop)
    _validate_prompt(cfg.prompt)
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
    if agent.command and not command_receives_prompt(agent.command):
        raise ValueError(
            "agent.command：必须包含会被实际替换的提示词占位符"
            "（$prompt 或 $prompt_file）"
        )

def _validate_rounds(rounds: RoundConfig) -> None:
    _validate_str_field("rounds.dir", rounds.dir)
    _validate_str_field("rounds.repo", rounds.repo)
    _validate_str_field("rounds.judge_command", rounds.judge_command)
    _validate_fallback(rounds.fallback)
    _validate_timeout(rounds.verify_timeout, "rounds.verify_timeout")
    _validate_timeout(rounds.judge_timeout, "rounds.judge_timeout")

def _validate_words(words: WordsConfig) -> None:
    _validate_int_field("words.pick", words.pick, 0)
    _validate_int_field("words.count", words.count, 1)
    _validate_int_field("words.batch", words.batch, 1)

def _validate_loop(loop: LoopConfig) -> None:
    if loop.iterations is None:
        return
    _validate_int_field("loop.iterations", loop.iterations, 1)
    if loop.iterations > sys.maxsize:
        raise ValueError("loop.iterations")

def _validate_prompt(prompt: PromptConfig) -> None:
    _validate_int_field("prompt.max_state_chars", prompt.max_state_chars, 0)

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
    if not isinstance(score, (int, float)) or isinstance(score, bool):
        raise ValueError("rounds.adopt_score")
    try:
        finite = math.isfinite(score)
    except (OverflowError, TypeError):
        finite = False
    if not finite or not (0.0 <= score <= 10.0):
        raise ValueError("rounds.adopt_score")

def _validate_bool_field(name: str, value: object) -> None:
    """校验布尔字段：只接受 True/False（bool）。"""
    if not isinstance(value, bool):
        raise ValueError(name)

def _validate_int_field(name: str, value: object, min_val: int | None) -> None:
    """校验整数字段：必须是 int（非 bool）且非负（如有 min_val 则大于等于 min_val）。"""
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
    """校验超时字段必须非负且有限。"""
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
    """校验 judge_command：非空时必须真正能把提示词送达 agent；
    空字符串表示使用 agent.command 的占位符。"""
    if command and not command_receives_prompt(command):
        raise ValueError(
            "rounds.judge_command：必须包含会被实际替换的提示词占位符"
            "（$prompt 或 $prompt_file）"
        )

def _validate_str_field(name: str, value: object) -> None:
    """校验字符串字段：只接受 str，拒绝 None / list / dict / bytes / set 等。"""
    if not isinstance(value, str):
        raise ValueError(name)

def _validate_windows_command(field: str, command: str, workspace: str) -> None:
    """Windows cmd 元字符校验。
    如果工作区路径含有 cmd 元字符（& | < > ^ " % `），且命令里真正使用了
    ``$prompt_file``，则检查解析后的绝对路径是否也含有元字符——避免
    路径在命令里被裸插导致命令拆分或参数展开错误；同时 Windows 下
    拒绝使用 ``$prompt``（cmd 无法安全传递内嵌多行的整段提示词）。
    """
    if "$prompt" not in command and "$prompt_file" not in command:
        raise ValueError(
            f"{field}：必须包含会被实际替换的提示词占位符"
            "（$prompt 或 $prompt_file）"
        )

    if os.name != "nt":
        return

    if any(_windows_placeholder_starts(command, "$prompt")):
        raise ValueError(
            f"{field}：Windows cmd 无法安全传递 $prompt，请改用 $prompt_file"
        )

    if not any(_windows_placeholder_starts(command, "$prompt_file")):
        return

    _META_RE = re.compile(r'[&|<>^"%`]')
    resolved = os.path.realpath(os.path.expanduser(workspace))
    if _META_RE.search(workspace) or _META_RE.search(resolved):
        raise ValueError(
            f"{field}：工作区路径包含 Windows cmd 元字符，"
            f"无法安全传递 $prompt_file 路径：{resolved!r}"
        )
