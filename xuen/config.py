"""配置加载与校验：config.yaml → Config 数据类。

配置查找顺序：``-c/--config`` 指定的路径 → ./config.yaml。
配置文件自身必须存在；除 agent.command 外，其余字段均可省略，
省略时使用各数据类的默认值。命令行参数的优先级高于配置文件。

校验分两层：

  * 解析层（_config_dict_to_obj）：把 YAML 标量转成强类型字段，
    非法类型/结构一律带字段名抛 ValueError，绝不静默取真值；
  * 校验层（_validate）：对最终 Config（含 CLI 覆盖后的结果）做
    类型与取值范围复核，程序化构造 Config 绕过解析层时同样兜底。

agent.command / rounds.judge_command 的占位符校验复用
agents.command_receives_prompt 的 dry-run 渲染：只有会被实际替换的
$prompt / $prompt_file 才算数（注释里、被转义的 \\$prompt、$$prompt
都不算），与渲染器行为完全一致。
"""
from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import yaml

# 轮次守卫的候选验证方式 / 兜底评分者（与 xuen.rounds 的常量保持一致）
VERIFY_MODES = ("auto", "tests", "user", "ai", "off")
FALLBACK_SCORERS = ("user", "ai")

# Windows cmd 元字符：$prompt_file 会把工作区路径裸插进命令，含这些
# 字符的路径会拆命令/展开变量/改变引号语境（见 _validate_windows_command）
_CMD_METACHARS = frozenset('&|<>^%"!')

_DEFAULT_CONFIG_PATH = "./config.yaml"

# 「无限轮数」的合法写法（cli --iterations 与本模块保持同一口径）
_INFINITE_ITERATIONS = ("inf", ".inf", "+.inf", "infinite", "∞", "-1")


# ----------------------------------------------------------------------
# 配置对象
@dataclass
class AgentConfig:
    """外部 agent：每轮实际执行研究的命令模板与单次调用超时（秒）。"""
    command: str = ""
    timeout: float = 1800.0


@dataclass
class PromptConfig:
    """提示词拼装：传给 agent 的状态副本最大字符数（0 表示不限制）。"""
    max_state_chars: int = 60000


@dataclass
class WordsConfig:
    """领域词库：生成目标规模 / 每批词数 / 每轮抽取词数 / 是否复用旧库。"""
    count: int = 1000
    batch: int = 100
    pick: int = 2
    reuse: bool = True


@dataclass
class LoopConfig:
    """研究循环：轮数（正整数）；None 表示无限循环。"""
    iterations: Optional[int] = 5


@dataclass
class RoundsConfig:
    """轮次守卫：快照目录、验证方式、评分阈值与 AI 评审命令。"""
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
    """完整配置（字段均可省略；agent.command 是唯一必填项）。"""
    workspace: str = "./workspace"
    extra_notes: str = ""
    prompt: PromptConfig = field(default_factory=PromptConfig)
    words: WordsConfig = field(default_factory=WordsConfig)
    loop: LoopConfig = field(default_factory=LoopConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    rounds: RoundsConfig = field(default_factory=RoundsConfig)
    tui: bool = True
    color: bool = True


# ----------------------------------------------------------------------
# 标量解析（YAML 值 → 强类型；非法值带字段名报 ValueError）
def _parse_workspace(value: Any) -> str:
    """Parse workspace config value to a string.

     Args:
         value: The raw config value for workspace.

              A stripped string representing the workspace path.

     """
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
         raise ValueError("workspace")
    return str(value).strip()


def _parse_str(name: str, value: Any) -> str:
    """字符串字段：拒绝 list/dict/二进制/集合（不能 str() 成 Python repr）。"""
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError(
            f"{name} 必须是字符串（标量），得到 {type(value).__name__}")
    return value if isinstance(value, str) else str(value)


def _parse_bool(name: str, value: Any) -> bool:
    """布尔字段：拒绝非布尔类型，不能静默取真值（`tui: []` 曾变成 False）。"""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)  # 常见标量写法：数字 0/1
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("true", "yes", "on"):
            return True
        if v in ("false", "no", "off"):
            return False
    raise ValueError(f"{name} 必须是布尔值（true/false），得到 {value!r}")


def _parse_int(name: str, value: Any) -> int:
    """整数字段：解析失败时必须报出字段名（原生 ValueError 无法定位）。"""
    if isinstance(value, bool):
        raise ValueError(f"{name} 必须是整数，得到 {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if value.is_integer():
            return int(value)
        raise ValueError(f"{name} 必须是整数，得到 {value!r}")
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            pass
    raise ValueError(f"{name} 必须是整数，得到 {value!r}")


def _parse_float(name: str, value: Any) -> float:
    """数字字段：带引号的非数字/超大整数都要报出字段名（不能泄漏
    OverflowError——float(10**400) 会溢出，多字段配置无法定位）。"""
    if isinstance(value, bool):
        raise ValueError(f"{name} 必须是数字，得到 {value!r}")
    if isinstance(value, (int, float)):
        try:
            return float(value)
        except OverflowError:
            raise ValueError(f"{name} 数值超出可表示范围（{value}）") from None
    if isinstance(value, str):
        try:
            return float(value.strip())
        except (ValueError, OverflowError):
            pass
    raise ValueError(f"{name} 必须是数字，得到 {value!r}")


def _parse_iterations(value: Any) -> Optional[int]:
    """轮数：正整数，或 inf / .inf / +.inf / infinite / ∞ / -1 → None（无限）。"""
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"loop.iterations 必须是正整数或 inf，得到 {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isinf(value) and value > 0:
            return None
        if value.is_integer():
            return int(value)
        raise ValueError(f"loop.iterations 必须是正整数或 inf，得到 {value!r}")
    if isinstance(value, str):
        v = value.strip().lower()
        if v in _INFINITE_ITERATIONS:
            return None
        try:
            return int(v)
        except ValueError:
            pass
    raise ValueError(f"loop.iterations 必须是正整数或 inf，得到 {value!r}")


def _parse_verify(value: Any) -> str:
    """候选验证方式。YAML 1.1 把未加引号的 off 解析成布尔 False：
    语义上正对应 "off" 模式；yes/on（→ True）没有对应模式，必须报错。"""
    if value is False:
        return "off"
    if isinstance(value, str) and value in VERIFY_MODES:
        return value
    raise ValueError(
        f"rounds.verify 必须是 {'/'.join(VERIFY_MODES)} 之一，得到 {value!r}")


def _parse_fallback(value: Any) -> str:
    """兜底评分者：user / ai。"""
    if isinstance(value, str) and value in FALLBACK_SCORERS:
        return value
    raise ValueError(
        f"rounds.fallback 必须是 {'/'.join(FALLBACK_SCORERS)} 之一，"
        f"得到 {value!r}")


def _config_value(raw: Any, key: str, default: Any = None) -> Any:
    """读取映射里的配置键；缺失或为 null 时返回默认值。"""
    if not isinstance(raw, dict):
        return default
    value = raw.get(key, default)
    return default if value is None else value


# ----------------------------------------------------------------------
# 配置段 → Config
def _config_dict_to_obj(raw: Any) -> Config:
    """把解析后的 YAML 映射转成 Config；未知键忽略，非法段带字段名报错。"""
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ValueError("配置文件顶层必须是键值映射")
    cfg = Config()

    value = _config_value(raw, "workspace")
    if value is not None:
        cfg.workspace = _parse_workspace(value)

    value = _config_value(raw, "extra_notes")
    if value is not None:
        if not isinstance(value, str):
            raise ValueError(
                f"extra_notes 必须是字符串（建议用 | 块），得到 {value!r}")
        cfg.extra_notes = value

    value = _config_value(raw, "tui")
    if value is not None:
        cfg.tui = _parse_bool("tui", value)
    value = _config_value(raw, "color")
    if value is not None:
        cfg.color = _parse_bool("color", value)

    value = _config_value(raw, "prompt")
    if value is not None:
        if not isinstance(value, dict):
            raise ValueError("prompt 配置段必须是键值映射")
        sub = _config_value(value, "max_state_chars")
        if sub is not None:
            cfg.prompt.max_state_chars = _parse_int("prompt.max_state_chars", sub)

    value = _config_value(raw, "words")
    if value is not None:
        if not isinstance(value, dict):
            raise ValueError("words 配置段必须是键值映射")
        sub = _config_value(value, "count")
        if sub is not None:
            cfg.words.count = _parse_int("words.count", sub)
        sub = _config_value(value, "batch")
        if sub is not None:
            cfg.words.batch = _parse_int("words.batch", sub)
        sub = _config_value(value, "pick")
        if sub is not None:
            cfg.words.pick = _parse_int("words.pick", sub)
        sub = _config_value(value, "reuse")
        if sub is not None:
            cfg.words.reuse = _parse_bool("words.reuse", sub)

    value = _config_value(raw, "loop")
    if value is not None:
        if not isinstance(value, dict):
            raise ValueError("loop 配置段必须是键值映射")
        sub = _config_value(value, "iterations")
        if sub is not None:
            cfg.loop.iterations = _parse_iterations(sub)

    value = _config_value(raw, "agent")
    if value is not None:
        if not isinstance(value, dict):
            raise ValueError("agent 配置段必须是键值映射")
        sub = _config_value(value, "command")
        if sub is not None:
            cfg.agent.command = _parse_str("agent.command", sub)
        sub = _config_value(value, "timeout")
        if sub is not None:
            cfg.agent.timeout = _parse_float("agent.timeout", sub)

    value = _config_value(raw, "rounds")
    if value is not None:
        if not isinstance(value, dict):
            raise ValueError("rounds 配置段必须是键值映射")
        sub = _config_value(value, "enabled")
        if sub is not None:
            cfg.rounds.enabled = _parse_bool("rounds.enabled", sub)
        sub = _config_value(value, "dir")
        if sub is not None:
            cfg.rounds.dir = _parse_str("rounds.dir", sub)
        sub = _config_value(value, "verify")
        if sub is not None:
            cfg.rounds.verify = _parse_verify(sub)
        sub = _config_value(value, "fallback")
        if sub is not None:
            cfg.rounds.fallback = _parse_fallback(sub)
        sub = _config_value(value, "adopt_score")
        if sub is not None:
            cfg.rounds.adopt_score = _parse_float("rounds.adopt_score", sub)
        sub = _config_value(value, "verify_timeout")
        if sub is not None:
            cfg.rounds.verify_timeout = _parse_float("rounds.verify_timeout", sub)
        sub = _config_value(value, "repo")
        if sub is not None:
            cfg.rounds.repo = _parse_str("rounds.repo", sub)
        sub = _config_value(value, "judge_command")
        if sub is not None:
            cfg.rounds.judge_command = _parse_str("rounds.judge_command", sub)
        sub = _config_value(value, "judge_timeout")
        if sub is not None:
            cfg.rounds.judge_timeout = _parse_float("rounds.judge_timeout", sub)
    return cfg


def load_config(path: Optional[str] = None) -> Config:
    """加载配置文件并完成校验。

    ``path`` 为 None 时使用 ./config.yaml；``""`` 是显式传入的空路径，
    不能静默回退到默认路径（open 直接抛 FileNotFoundError）。
    """
    if path is None:
        path = _DEFAULT_CONFIG_PATH
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    cfg = _config_dict_to_obj(raw)
    if not cfg.agent.command.strip():
        raise ValueError(
            "agent.command 是唯一必填项：请在配置文件设置，例如：\n"
            "  agent:\n    command: 'opencode run \"$prompt\"'")
    _validate(cfg)
    return cfg


# ----------------------------------------------------------------------
# 校验（load_config 之后与 CLI 覆盖之后都会调用）
def _check_int(name: str, value: Any) -> int:
    """整数字段类型检查：bool 是 int 子类，必须先排除。"""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} 必须是整数，得到 {value!r}")
    return value


def _check_finite_number(name: str, value: Any) -> float:
    """数字字段类型检查：非 bool 的 int/float，可转有限 float。

    math.isfinite 对超出 float 范围的整数十**1000 会抛 OverflowError，
    必须转成带字段名的 ValueError（程序化构造 Config 的兜底口径）。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} 必须是数字，得到 {value!r}")
    try:
        f = float(value)
    except OverflowError:
        raise ValueError(f"{name} 数值超出可表示范围（{value}）") from None
    if not math.isfinite(f):
        raise ValueError(f"{name} 必须是有限数字，得到 {value!r}")
    return f


def _validate_windows_command(field_name: str, command: str,
                              workspace: str) -> None:
    """Windows（cmd.exe）专属校验，仅 os.name == "nt" 时调用。

    $prompt 会被整段塞进单个 cmd 参数，内嵌的换行与 & % ^ 等会被 cmd
    当作命令语法执行——整体拒绝，请改用 $prompt_file。$prompt_file 会把
    工作区路径裸插进命令：工作区（按 expanduser/resolve 后的真实路径，
    覆盖符号链接改写窗口）不得含 cmd 元字符。连续 $ 的配对与渲染器
    （agents._windows_placeholder_starts）一致：$$prompt_file 不兑现
    （cmd 不展开 $，残留的 $+路径会让 agent 拿到坏路径）、
    $$$prompt_file 的第三个 $ 才是占位符。"""
    from .agents import _windows_placeholder_starts  # 延迟导入：加快 --help

    for _ in _windows_placeholder_starts(command, "$prompt"):
        raise ValueError(
            f"{field_name}: Windows cmd.exe 无法安全接收内嵌多行的 $prompt"
            "（换行与 & % ^ 等会被 cmd 当作命令语法执行）；请改用 $prompt_file")
    if not any(_windows_placeholder_starts(command, "$prompt_file")):
        return  # 占位符不会兑现 → 路径不会被插进命令，无需检查工作区
    try:
        # 用 os.path 而不是 pathlib.Path：测试会把 os.name patch 成 "nt"，
        # 此时 pathlib 的 Path() 会派发到 WindowsPath（其行为在 POSIX 上
        # 不可用）；os.path.realpath 与 runner 侧 Path.resolve 同为
        # 「解析真实路径」口径，覆盖符号链接改写窗口
        resolved = os.path.realpath(os.path.expanduser(workspace))
    except (OSError, ValueError, RuntimeError) as e:
        raise ValueError(
            f"{field_name}: 工作区路径无法解析：{workspace!r}（{e}）") from None
    found = "".join(sorted({ch for ch in resolved if ch in _CMD_METACHARS}))
    if found:
        raise ValueError(
            f"{field_name}: 工作区路径含 cmd 元字符（{found}），路径会被"
            f"裸插进命令：{resolved}；请更换不含元字符的工作区路径")


def _validate(cfg: Config) -> None:
    """校验 Config；所有错误都带字段名抛 ValueError，绝不外泄
    AttributeError/TypeError/OverflowError（程序化构造 Config 绕过
    load_config 时同样兜底）。"""
    # ---- 字符串字段 ----
    for name, value in (
        ("workspace", cfg.workspace),
        ("extra_notes", cfg.extra_notes),
        ("agent.command", cfg.agent.command),
        ("rounds.dir", cfg.rounds.dir),
        ("rounds.repo", cfg.rounds.repo),
        ("rounds.judge_command", cfg.rounds.judge_command),
    ):
        if not isinstance(value, str):
            raise ValueError(
                f"{name} 必须是字符串，得到 {type(value).__name__}")

    # ---- 布尔字段（`if "false"` 会把字符串当成真）----
    for name, value in (
        ("words.reuse", cfg.words.reuse),
        ("rounds.enabled", cfg.rounds.enabled),
        ("tui", cfg.tui),
        ("color", cfg.color),
    ):
        if not isinstance(value, bool):
            raise ValueError(f"{name} 必须是布尔值（true/false），得到 {value!r}")

    # ---- 整数字段（比较运算前先拒掉 1.5/True/字符串）----
    for name, value in (
        ("words.count", cfg.words.count),
        ("words.batch", cfg.words.batch),
        ("words.pick", cfg.words.pick),
        ("prompt.max_state_chars", cfg.prompt.max_state_chars),
    ):
        _check_int(name, value)
    if cfg.words.count < 1:
        raise ValueError(f"words.count 必须是正整数，得到 {cfg.words.count!r}")
    if cfg.words.batch < 1:
        raise ValueError(f"words.batch 必须是正整数，得到 {cfg.words.batch!r}")
    if cfg.words.pick < 0:
        raise ValueError(f"words.pick 必须 >= 0，得到 {cfg.words.pick!r}")
    if cfg.prompt.max_state_chars < 0:
        raise ValueError(
            f"prompt.max_state_chars 必须 >= 0（0 表示不限制），"
            f"得到 {cfg.prompt.max_state_chars!r}")

    # ---- 轮数：正整数或 None（无限）；巨大整数会让 range 溢出 ----
    iterations = cfg.loop.iterations
    if iterations is not None:
        _check_int("loop.iterations", iterations)
        if iterations < 1:
            raise ValueError(
                f"loop.iterations 必须是正整数或 inf，得到 {iterations!r}")
        if iterations > sys.maxsize:
            raise ValueError(
                f"loop.iterations 超出 range 可表示范围（> {sys.maxsize}）；"
                "请用较小的轮数，或改用 inf 表示无限循环")

    # ---- 数字字段 ----
    timeout = _check_finite_number("agent.timeout", cfg.agent.timeout)
    if timeout <= 0:
        raise ValueError(f"agent.timeout 必须大于 0，得到 {cfg.agent.timeout!r}")
    verify_timeout = _check_finite_number(
        "rounds.verify_timeout", cfg.rounds.verify_timeout)
    if verify_timeout <= 0:
        raise ValueError(
            f"rounds.verify_timeout 必须大于 0，得到 {cfg.rounds.verify_timeout!r}")
    judge_timeout = _check_finite_number(
        "rounds.judge_timeout", cfg.rounds.judge_timeout)
    if judge_timeout <= 0:
        raise ValueError(
            f"rounds.judge_timeout 必须大于 0，得到 {cfg.rounds.judge_timeout!r}")
    adopt_score = _check_finite_number(
        "rounds.adopt_score", cfg.rounds.adopt_score)
    if not 0.0 <= adopt_score <= 10.0:
        raise ValueError(
            f"rounds.adopt_score 必须在 0-10 之间，得到 {cfg.rounds.adopt_score!r}")

    # ---- 枚举字段 ----
    if cfg.rounds.verify not in VERIFY_MODES:
        raise ValueError(
            f"rounds.verify 必须是 {'/'.join(VERIFY_MODES)} 之一，"
            f"得到 {cfg.rounds.verify!r}")
    if cfg.rounds.fallback not in FALLBACK_SCORERS:
        raise ValueError(
            f"rounds.fallback 必须是 {'/'.join(FALLBACK_SCORERS)} 之一，"
            f"得到 {cfg.rounds.fallback!r}")

    # ---- 命令模板：必须包含会被实际替换的占位符 ----
    # 空 command 在 load_config 里按「唯一必填项」报错；程序化构造的
    # Config() 允许为空（由 runner 的预检给出友好提示），这里直接跳过。
    for field_name, command in (
        ("agent.command", cfg.agent.command),
        ("rounds.judge_command", cfg.rounds.judge_command),
    ):
        if not command.strip():
            continue
        from .agents import command_receives_prompt  # 延迟导入：加快 --help
        if not command_receives_prompt(command):
            raise ValueError(
                f"{field_name} 必须包含会被实际替换的占位符"
                f"（$prompt 或 $prompt_file）：{command!r}")
        if os.name == "nt":
            _validate_windows_command(field_name, command, cfg.workspace)
