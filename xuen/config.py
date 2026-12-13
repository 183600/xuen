"""配置模型、加载与校验。

配置文件为 YAML，顶层是若干映射段（agent / words / loop / prompt /
rounds）与标量字段（workspace / extra_notes / tui / color）。除
agent.command 外所有字段均可省略；省略或显式 null 一律取默认值。

解析（_parse_*）负责把 YAML 标量转换成 Python 类型并拒绝非法结构
（字符串字段收到 list/dict/bytes 等、布尔字段收到数字/容器、数字字段
收到带引号的非数字……），报错一律带字段名（如 ``rounds.adopt_score``），
多字段配置下能直接定位写错的字段；``_validate`` 在此之上做取值范围、
枚举与命令模板语义校验（程序化构造 Config 绕过 load_config 时同样生效）。

命令模板必须包含一个会被实际替换的占位符（$prompt / $prompt_file）。
是否「会被实际替换」不由正则近似判断，而是复用 agents.ShellAgent 的
真实渲染逻辑（dry_run 探测）：被 shell 转义的 \\$prompt 虽含 "$prompt"
子串但渲染时不会替换，提示词会被静默丢弃，正是配置校验要拦下的场景。
Windows（cmd.exe）另有两条硬约束：
  * $prompt 占位符整体拒绝（cmd 无法安全接收内嵌多行的提示词）；
  * $prompt_file 会把工作区内的提示词文件路径拼进命令，工作区路径
    （按 expanduser/resolve 解析后的真实路径）不得含 cmd 元字符。
"""
from __future__ import annotations

import math
import os
import os.path
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import yaml

# 复用与渲染器完全一致的占位符扫描（延迟导入，见 _validate_command_fields）
DEFAULT_CONFIG_PATH = "config.yaml"

# 与 xuen/rounds.py 的 VERIFY_MODES / FALLBACK_SCORERS 同口径
VERIFY_MODES = ("auto", "tests", "user", "ai", "off")
FALLBACK_SCORERS = ("user", "ai")


# ----------------------------------------------------------------------
# 配置模型
@dataclass
class AgentConfig:
    """agent 配置段：外部 agent 命令模板与单次调用超时。"""

    command: str = ""
    timeout: float = 1800.0


@dataclass
class WordsConfig:
    """words 配置段：领域词库规模、每批词数、每轮抽词数与复用开关。"""

    count: int = 1000
    batch: int = 100
    pick: int = 2
    reuse: bool = True


@dataclass
class LoopConfig:
    """loop 配置段：研究循环轮数（None 表示无限循环）。"""

    iterations: Any = 5


@dataclass
class PromptConfig:
    """prompt 配置段：拼进提示词的状态区块字符预算（0 = 不限制）。"""

    max_state_chars: int = 60000


@dataclass
class RoundsConfig:
    """rounds 配置段：轮次守卫（快照 / 验证 / 评分 / 还原）。"""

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
    """xuen 顶层配置。"""

    workspace: str = "./workspace"
    extra_notes: str = ""
    tui: bool = True
    color: bool = True
    agent: AgentConfig = field(default_factory=AgentConfig)
    words: WordsConfig = field(default_factory=WordsConfig)
    loop: LoopConfig = field(default_factory=LoopConfig)
    prompt: PromptConfig = field(default_factory=PromptConfig)
    rounds: RoundsConfig = field(default_factory=RoundsConfig)


# ----------------------------------------------------------------------
# 字段解析助手：转换类型 + 拒绝非法结构，报错一律带字段名
_CONTAINER_TYPES = (list, dict, bytes, bytearray, set, frozenset)


def _parse_workspace(value: Any) -> str:
    """Parse workspace config value to a string.

     Args:
         value: The raw config value for workspace.

              A stripped string representing the workspace path.

     """
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
         raise ValueError("workspace")
    return str(value).strip()


def _parse_str(value: Any, field_name: str) -> str:
    """字符串字段：拒绝容器与非标量，其余按 str() 收下。

    回归：``agent.command: [opencode, run, "$prompt"]``（按 argv 数组写）
    会被 str() 成 Python repr，占位符校验在 repr 里看到 $prompt 竟会放行；
    ``workspace: []`` 会直接创建名为 "[]" 的目录。容器必须报错。
    """
    if isinstance(value, _CONTAINER_TYPES):
        raise ValueError(
            f"{field_name} 必须是字符串，不能是 {type(value).__name__}：{value!r}"
            "（请检查缩进或改成带引号的标量）")
    if isinstance(value, (bool, int, float, complex)):
        # 标量数字照常收下（workspace: 2024 → "2024"），但 bool 会变成
        # "True"/"False" 并在后续占位符/路径校验处给出明确错误
        return str(value)
    if not isinstance(value, str):
        raise ValueError(
            f"{field_name} 必须是字符串，不能是 {type(value).__name__}：{value!r}")
    return value


def _parse_bool(value: Any, field_name: str) -> bool:
    """布尔字段：接受布尔、0/1 与常见字面量写法，其余报错。

    回归：_parse_bool 末尾直接 bool(value)——``tui: []``（缩进写错）会
    静默变成 False，``rounds.enabled: []`` 更会悄悄关掉轮次守卫。
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("true", "yes", "on"):
            return True
        if v in ("false", "no", "off"):
            return False
    raise ValueError(
        f"{field_name} 必须是布尔值（true/false），不能是 {value!r}")


def _parse_int(value: Any, field_name: str) -> int:
    """整数字段：拒绝布尔/浮点/带引号的非数字，报错带字段名。

    回归：_parse_int 直接 int()，原生 ValueError 只说 invalid literal
    for int()，多字段配置下无法定位是哪个字段写错。
    """
    if isinstance(value, bool):
        raise ValueError(
            f"{field_name} 必须是整数，不能是布尔值（{value!r}）")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            raise ValueError(
                f"{field_name} 必须是整数，{value!r} 无法解析成整数") from None
    raise ValueError(
        f"{field_name} 必须是整数，不能是 {type(value).__name__}：{value!r}")


def _parse_float(value: Any, field_name: str) -> float:
    """数字字段：转成 float；巨大整数/非数字字符串报带字段名的 ValueError。

    回归：超出 float 范围的整数（YAML 可解析成巨大 int）必须转成
    ValueError，不能从 float() 泄漏 OverflowError；带引号的非数字
    （"5.5"/"abc"）也要报出字段名。
    """
    if isinstance(value, bool):
        raise ValueError(
            f"{field_name} 必须是数字，不能是布尔值（{value!r}）")
    if isinstance(value, (int, float)):
        try:
            result = float(value)
        except OverflowError:
            raise ValueError(
                f"{field_name} 超出数字可表示范围：{value!r}") from None
    elif isinstance(value, str):
        try:
            result = float(value.strip())
        except ValueError:
            raise ValueError(
                f"{field_name} 必须是数字，{value!r} 无法解析成数字") from None
    else:
        raise ValueError(
            f"{field_name} 必须是数字，不能是 {type(value).__name__}：{value!r}")
    if not math.isfinite(result):
        raise ValueError(f"{field_name} 必须是有限数字，不能是 {value!r}")
    return result


def _parse_iterations(value: Any, field_name: str = "loop.iterations") -> Any:
    """轮数字段：正整数，或 None（无限循环）。

    与 cli --iterations 接受的字面量保持一致："inf" / ".inf" / "+.inf" /
    "infinite" / "∞" / "-1" 都表示无限。超出平台 range 上限的巨大整数
    在 _validate 里拒绝（不能让 runner 的 range() 抛 OverflowError）。
    """
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(
            f"{field_name} 必须是正整数或 inf，不能是布尔值（{value!r}）")
    if isinstance(value, float):
        if math.isinf(value):
            return None
        raise ValueError(
            f"{field_name} 必须是正整数或 inf，不能是浮点数（{value!r}）")
    if isinstance(value, int):
        n = value
    elif isinstance(value, str):
        v = value.strip().lower()
        if v in ("inf", ".inf", "+.inf", "infinite", "∞", "-1"):
            return None
        try:
            n = int(v)
        except ValueError:
            raise ValueError(
                f"{field_name} 必须是正整数或 inf，{value!r} 无法解析成整数"
                ) from None
    else:
        raise ValueError(
            f"{field_name} 必须是正整数或 inf，不能是 "
            f"{type(value).__name__}：{value!r}")
    if n < 1:
        raise ValueError(
            f"{field_name} 必须 >= 1（或 inf 表示无限循环），不能是 {n}")
    return n


def _parse_verify(value: Any, field_name: str = "rounds.verify") -> str:
    """验证方式字段：off 的 YAML 布尔 False 语义上正对应 "off" 模式。

    回归：YAML 1.1 把未加引号的 off 解析成布尔 False——绝不能经
    ``or 默认值`` 静默变成 auto；verify: yes（→ True → "on"）没有对应
    模式，必须报错而不是静默回退。
    """
    if value is None:
        return "auto"
    if isinstance(value, bool):
        if value is False:
            return "off"
        raise ValueError(
            f"{field_name} 不能是 true（没有 \"on\" 模式）；"
            f"可选值：{'/'.join(VERIFY_MODES)}")
    if isinstance(value, str) and value.strip() in VERIFY_MODES:
        return value.strip()
    raise ValueError(
        f"{field_name} 必须是 {'/'.join(VERIFY_MODES)} 之一，不能是 {value!r}")


def _parse_fallback(value: Any, field_name: str = "rounds.fallback") -> str:
    """兜底评分者字段：user / ai。"""
    if value is None:
        return "ai"
    if isinstance(value, str) and value.strip() in FALLBACK_SCORERS:
        return value.strip()
    raise ValueError(
        f"{field_name} 必须是 {'/'.join(FALLBACK_SCORERS)} 之一，"
        f"不能是 {value!r}")


def _config_value(section: Any, key: str, default: Any = None) -> Any:
    """读取配置段的字段值；字段缺失或显式 null 时返回 default。"""
    if not isinstance(section, Mapping):
        return default
    value = section.get(key, default)
    return default if value is None else value


def _section(raw: Mapping, name: str) -> Mapping:
    """取出顶层配置段；必须是映射（缩进写错成标量时明确报错）。"""
    value = raw.get(name)
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise ValueError(
            f"{name} 配置段必须是映射（key: value 形式），不能是 "
            f"{type(value).__name__}：{value!r}（请检查缩进）")
    return value


def _config_dict_to_obj(raw: Any) -> Config:
    """把解析后的 YAML 映射转成 Config（只做类型解析，不含 _validate）。"""
    if raw is None:
        raw = {}
    if not isinstance(raw, Mapping):
        raise ValueError(
            f"配置文件顶层必须是映射（key: value 形式），不能是 "
            f"{type(raw).__name__}：{raw!r}")
    agent_raw = _section(raw, "agent")
    words_raw = _section(raw, "words")
    loop_raw = _section(raw, "loop")
    prompt_raw = _section(raw, "prompt")
    rounds_raw = _section(raw, "rounds")
    return Config(
        workspace=_parse_workspace(_config_value(raw, "workspace", "./workspace")),
        extra_notes=_parse_str(_config_value(raw, "extra_notes", ""), "extra_notes"),
        tui=_parse_bool(_config_value(raw, "tui", True), "tui"),
        color=_parse_bool(_config_value(raw, "color", True), "color"),
        agent=AgentConfig(
            command=_parse_str(_config_value(agent_raw, "command", ""),
                               "agent.command"),
            timeout=_parse_float(_config_value(agent_raw, "timeout", 1800.0),
                                 "agent.timeout"),
        ),
        words=WordsConfig(
            count=_parse_int(_config_value(words_raw, "count", 1000),
                             "words.count"),
            batch=_parse_int(_config_value(words_raw, "batch", 100),
                             "words.batch"),
            pick=_parse_int(_config_value(words_raw, "pick", 2),
                            "words.pick"),
            reuse=_parse_bool(_config_value(words_raw, "reuse", True),
                              "words.reuse"),
        ),
        loop=LoopConfig(
            iterations=_parse_iterations(
                _config_value(loop_raw, "iterations", 5)),
        ),
        prompt=PromptConfig(
            max_state_chars=_parse_int(
                _config_value(prompt_raw, "max_state_chars", 60000),
                "prompt.max_state_chars"),
        ),
        rounds=RoundsConfig(
            enabled=_parse_bool(_config_value(rounds_raw, "enabled", True),
                                "rounds.enabled"),
            dir=_parse_str(_config_value(rounds_raw, "dir", "rounds"),
                           "rounds.dir"),
            verify=_parse_verify(_config_value(rounds_raw, "verify", "auto")),
            fallback=_parse_fallback(
                _config_value(rounds_raw, "fallback", "ai")),
            adopt_score=_parse_float(
                _config_value(rounds_raw, "adopt_score", 7.0),
                "rounds.adopt_score"),
            verify_timeout=_parse_float(
                _config_value(rounds_raw, "verify_timeout", 600.0),
                "rounds.verify_timeout"),
            repo=_parse_str(_config_value(rounds_raw, "repo", ""),
                            "rounds.repo"),
            judge_command=_parse_str(
                _config_value(rounds_raw, "judge_command", ""),
                "rounds.judge_command"),
            judge_timeout=_parse_float(
                _config_value(rounds_raw, "judge_timeout", 600.0),
                "rounds.judge_timeout"),
        ),
    )


def load_config(path: Any = None) -> Config:
    """加载并校验配置文件，返回 Config。

    path 为 None 时使用默认的 ./config.yaml；显式传入空字符串是
    「显式空路径」，不回退默认，直接报文件不存在。文件缺失抛
    FileNotFoundError，解析/校验失败抛 ValueError（cli 统一按
    退出码 2 处理）。
    """
    if path is None:
        path = DEFAULT_CONFIG_PATH
    # 用 os.path 而不是 pathlib.Path：测试会把 os.name patch 成 "nt"，
    # 届时再调用 pathlib.Path() 会派发到 WindowsPath（其 __new__ 在
    # 非 Windows 平台被根 conftest 重写），产生未正确初始化的实例
    expanded = os.path.expanduser(str(path))
    if not os.path.isfile(expanded):
        raise FileNotFoundError(f"配置文件不存在：{path}")
    try:
        with open(expanded, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise ValueError(f"无法读取配置文件 {path}：{e}") from e
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise ValueError(f"配置文件不是合法的 YAML：{path}（{e}）") from e
    cfg = _config_dict_to_obj(raw)
    _validate(cfg)
    return cfg


# ----------------------------------------------------------------------
# 校验：程序化构造 Config（绕过 load_config）时同样生效
def _check_str(value: Any, field_name: str) -> None:
    if isinstance(value, _CONTAINER_TYPES) or not isinstance(value, str):
        raise ValueError(
            f"{field_name} 必须是字符串，不能是 "
            f"{type(value).__name__}：{value!r}")


def _check_bool(value: Any, field_name: str) -> None:
    if not isinstance(value, bool):
        raise ValueError(
            f"{field_name} 必须是布尔值（true/false），不能是 {value!r}")


def _check_int(value: Any, field_name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(
            f"{field_name} 必须是整数，不能是 "
            f"{type(value).__name__}：{value!r}")


def _check_number(value: Any, field_name: str) -> None:
    """数字字段：拒绝布尔/非数字；巨大整数转成带字段名的 ValueError。

    math.isfinite 对超大整数会抛 OverflowError，不能让它外泄
    （多字段配置下无法定位是哪个字段）。
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"{field_name} 必须是数字，不能是 "
            f"{type(value).__name__}：{value!r}")
    try:
        finite = math.isfinite(value)
    except (OverflowError, TypeError, ValueError):
        raise ValueError(
            f"{field_name} 超出数字可表示范围：{value!r}") from None
    if not finite:
        raise ValueError(
            f"{field_name} 必须是有限数字，不能是 {value!r}")


def _check_iterations(value: Any) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(
            f"loop.iterations 必须是正整数或 None（inf），不能是 "
            f"{type(value).__name__}：{value!r}")
    if value < 1:
        raise ValueError(
            f"loop.iterations 必须 >= 1（或 inf 表示无限循环），不能是 {value}")
    if value > sys.maxsize:
        # 正整数语义上合法，但 Python range 无法表示：在配置阶段拒绝，
        # 不能让 runner 的 range() 抛 OverflowError
        raise ValueError(
            f"loop.iterations={value} 超出 range 可表示上限（{sys.maxsize}），"
            "请减小轮数或改用 inf")


def _check_positive_seconds(value: Any, field_name: str) -> None:
    if value <= 0:
        raise ValueError(
            f"{field_name} 必须 > 0（秒），不能是 {value}")


# cmd 元字符：路径（含解析后的真实路径）裸插进 cmd 命令时会被当成
# 命令分隔符/重定向/变量展开（& % ^ < > | "）；! 在延迟变量展开开启
# 时同样危险。出现任一即拒绝。
_CMD_METACHARS = re.compile(r'[%&<>^|!"]')


def _validate_windows_command(field_name: str, template: str,
                              workspace: Any) -> None:
    """Windows：$prompt_file 会把工作区内的提示词文件路径拼进 cmd 命令。

    工作区按 expanduser/resolve 解析后再检查：原始字符串不含元字符、
    解析后的真实路径含元字符（相对路径 + 元字符父目录、符号链接目标）
    时同样要拒绝——路径裸插进 cmd 命令后会拆命令/丢字符。占位符的
    连续 $ 配对与渲染器（agents._windows_placeholder_starts）一致：
    $prompt_file / $$$prompt_file 兑现，$$prompt_file 是字面量。
    """
    from .agents import _windows_placeholder_starts

    if not any(_windows_placeholder_starts(template, "$prompt_file")):
        # 模板不会把（内含工作区路径的）提示词文件拼进命令：无需检查
        return
    try:
        # expanduser + realpath 与 runner 的 expanduser/resolve 同口径：
        # 解析符号链接与相对路径，拿到真实路径再检查元字符
        resolved = os.path.realpath(os.path.expanduser(str(workspace)))
    except (OSError, ValueError, RuntimeError) as e:
        raise ValueError(
            f"{field_name} 的工作区路径无法解析：{workspace!r}（{e}）") from e
    m = _CMD_METACHARS.search(resolved)
    if m:
        raise ValueError(
            f"{field_name}：工作区路径含 cmd 元字符 {m.group(0)!r}"
            f"（解析后：{resolved}）。$prompt_file 会把该路径拼进 cmd 命令，"
            "元字符会被当成命令分隔符/变量展开，无法安全传递提示词；"
            "请更换工作区路径")


def _validate_command_fields(cfg: Config) -> None:
    """命令模板语义校验：非空、占位符会被实际替换、Windows 硬约束。"""
    from .agents import _windows_placeholder_starts, command_receives_prompt

    if not cfg.agent.command.strip():
        raise ValueError(
            "agent.command 不能为空：请在配置文件设置外部 agent 命令，例如\n"
            "  agent:\n    command: 'opencode run \"$prompt_file\"'")
    if not command_receives_prompt(cfg.agent.command):
        raise ValueError(
            "agent.command 必须包含会被实际替换的占位符（$prompt 或 "
            f"$prompt_file），当前模板 {cfg.agent.command!r} 不会把提示词"
            "传给外部 agent（被转义/配对的 $ 不会兑现）；请改用 "
            "'opencode run \"$prompt_file\"' 这类写法")
    if cfg.rounds.judge_command.strip():
        if not command_receives_prompt(cfg.rounds.judge_command):
            raise ValueError(
                "rounds.judge_command 必须包含会被实际替换的占位符"
                f"（$prompt 或 $prompt_file），当前模板 "
                f"{cfg.rounds.judge_command!r} 不会把提示词传给评审员；"
                "留空表示复用 agent.command")
    if os.name == "nt":
        # cmd.exe 无法安全接收内嵌多行的提示词：$prompt 整体拒绝
        if any(_windows_placeholder_starts(cfg.agent.command, "$prompt")):
            raise ValueError(
                "agent.command 在 Windows 下不能使用 $prompt 占位符："
                "cmd.exe 无法安全接收内嵌多行的提示词；请改用 $prompt_file"
                "（提示词写入工作区文件、命令只传路径）")
        if cfg.rounds.judge_command.strip() and any(
                _windows_placeholder_starts(cfg.rounds.judge_command,
                                            "$prompt")):
            raise ValueError(
                "rounds.judge_command 在 Windows 下不能使用 $prompt 占位符："
                "cmd.exe 无法安全接收内嵌多行的提示词；请改用 $prompt_file")
        _validate_windows_command("agent.command", cfg.agent.command,
                                  cfg.workspace)
        if cfg.rounds.judge_command.strip():
            _validate_windows_command("rounds.judge_command",
                                      cfg.rounds.judge_command,
                                      cfg.workspace)


def _validate(cfg: Config) -> None:
    """校验 Config 的字段类型、取值范围与命令模板语义。

    违规抛 ValueError，消息一律带字段名（如 ``rounds.adopt_score``），
    便于多字段配置下直接定位。先做全量类型检查（程序化构造的 Config
    可能任意字段类型都错），再做范围/枚举检查，最后做命令模板校验。
    """
    # ---- 类型 ----
    _check_str(cfg.workspace, "workspace")
    _check_str(cfg.extra_notes, "extra_notes")
    _check_bool(cfg.tui, "tui")
    _check_bool(cfg.color, "color")
    _check_str(cfg.agent.command, "agent.command")
    _check_number(cfg.agent.timeout, "agent.timeout")
    _check_int(cfg.words.pick, "words.pick")
    _check_int(cfg.words.count, "words.count")
    _check_int(cfg.words.batch, "words.batch")
    _check_bool(cfg.words.reuse, "words.reuse")
    _check_iterations(cfg.loop.iterations)
    _check_int(cfg.prompt.max_state_chars, "prompt.max_state_chars")
    _check_bool(cfg.rounds.enabled, "rounds.enabled")
    _check_str(cfg.rounds.dir, "rounds.dir")
    _check_str(cfg.rounds.repo, "rounds.repo")
    _check_str(cfg.rounds.judge_command, "rounds.judge_command")
    _check_number(cfg.rounds.verify_timeout, "rounds.verify_timeout")
    _check_number(cfg.rounds.judge_timeout, "rounds.judge_timeout")
    _check_number(cfg.rounds.adopt_score, "rounds.adopt_score")
    if cfg.rounds.verify not in VERIFY_MODES:
        raise ValueError(
            f"rounds.verify 必须是 {'/'.join(VERIFY_MODES)} 之一，"
            f"不能是 {cfg.rounds.verify!r}")
    if cfg.rounds.fallback not in FALLBACK_SCORERS:
        raise ValueError(
            f"rounds.fallback 必须是 {'/'.join(FALLBACK_SCORERS)} 之一，"
            f"不能是 {cfg.rounds.fallback!r}")

    # ---- 范围 ----
    if cfg.words.pick < 0:
        raise ValueError(f"words.pick 必须 >= 0，不能是 {cfg.words.pick}")
    if cfg.words.count < 1:
        raise ValueError(f"words.count 必须 >= 1，不能是 {cfg.words.count}")
    if cfg.words.batch < 1:
        raise ValueError(f"words.batch 必须 >= 1，不能是 {cfg.words.batch}")
    if cfg.prompt.max_state_chars < 0:
        raise ValueError(
            f"prompt.max_state_chars 必须 >= 0（0 表示不限制），"
            f"不能是 {cfg.prompt.max_state_chars}")
    _check_positive_seconds(cfg.agent.timeout, "agent.timeout")
    _check_positive_seconds(cfg.rounds.verify_timeout, "rounds.verify_timeout")
    _check_positive_seconds(cfg.rounds.judge_timeout, "rounds.judge_timeout")
    if not 0.0 <= cfg.rounds.adopt_score <= 10.0:
        raise ValueError(
            f"rounds.adopt_score 必须在 0-10 之间，不能是 "
            f"{cfg.rounds.adopt_score}")

    # ---- 命令模板 ----
    _validate_command_fields(cfg)
