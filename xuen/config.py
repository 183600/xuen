"""配置定义、加载与校验。

配置查找顺序：-c/--config 指定路径 → ./config.yaml。除 agent.command
外，其余字段均可省略（省略时用下方 dataclass 的默认值）。

两层校验：

* load 路径（YAML 原始值 → 严格类型）：_parse_str/_parse_bool/_parse_int/
  _parse_float/_parse_iterations/_parse_workspace 把标量写法（数字 0/1、
  带引号的 "off"……）与 YAML 1.1 的布尔兼容写法（未加引号的 on/off/yes/no）
  归一化；结构化值（list/dict/bytes/set……）一律带字段名报 ValueError，
  绝不 str() 成 Python repr 静默带进下游。
* _validate（程序化构造 / CLI 覆盖后的复查）：对 Config 各字段做严格类型
  与取值范围检查；agent.command / rounds.judge_command 必须包含「会被
  渲染器实际替换」的占位符（$$prompt_file 这类字面量不算），Windows 下
  另经 _validate_windows_command 拦截 cmd 元字符与内嵌 $prompt。
"""
from __future__ import annotations

import math
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import yaml

VERIFY_MODES = ("auto", "tests", "user", "ai", "off")
FALLBACK_SCORERS = ("user", "ai")


def _parse_workspace(value: Any) -> str:
    """Parse workspace config value to a string.

     Args:
         value: The raw config value for workspace.

              A stripped string representing the workspace path.

     """
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
         raise ValueError("workspace")
    return str(value).strip()


# ----------------------------------------------------------------------
# YAML 原始值 → 严格类型（load 路径）
def _parse_str(name: str, value: Any) -> str:
    """字符串字段：标量照常接受；结构化值带字段名报错，不能 str() 成 repr。

    YAML 1.1 会把未加引号的 on/off/yes/no 解析成布尔：映射回 "on"/"off"
    字符串（rounds.verify: off 语义上正对应 "off" 模式，绝不能静默变成
    默认值或被 str() 成 "False"）。
    """
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
        raise ValueError(f"{name}: 应是字符串，不能是 {type(value).__name__}")
    if isinstance(value, bool):
        return "on" if value else "off"
    return str(value).strip()


_TRUE_SPELLINGS = {"true", "yes", "on", "1"}
_FALSE_SPELLINGS = {"false", "no", "off", "0"}


def _parse_bool(name: str, value: Any) -> bool:
    """布尔字段：布尔照常；常见标量写法（0/1、"off"/"on"……）归一化；
    其余（list、2、"maybe"……）带字段名报错，不能静默取真值。"""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        spelling = value.strip().lower()
        if spelling in _TRUE_SPELLINGS:
            return True
        if spelling in _FALSE_SPELLINGS:
            return False
    raise ValueError(f"{name}: 应是布尔值（true/false），不能是 {value!r}")


def _parse_int(name: str, value: Any) -> int:
    """整数字段：True/1.5/"2" 之类一律带字段名报错，不能让比较运算先抛
    TypeError，或把 1.5/True 静默带进下游。"""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name}: 应是整数，不能是 {value!r}")
    return value


def _parse_float(name: str, value: Any) -> float:
    """浮点字段：带引号的非数字与巨大整数都要报出字段名。

    超出 float 范围的整数（YAML 可解析成巨大 int）必须转成带字段名的
    ValueError，不能从 float() 泄漏 OverflowError；NaN/inf 同样拒绝。
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name}: 应是数字，不能是 {value!r}")
    try:
        result = float(value)
    except OverflowError:
        raise ValueError(f"{name}: 数值超出可表示范围") from None
    if not math.isfinite(result):
        raise ValueError(f"{name}: 数值超出可表示范围")
    return result


def _parse_iterations(value: Any) -> Optional[int]:
    """loop.iterations：正整数或 None（无限循环，YAML 写 inf）。

    超出平台 range 上限的轮数必须在配置阶段拒绝（正整数语义上合法，
    但 Python range 无法表示）；带引号的 "5"、1.5、True 一律报错。
    """
    name = "loop.iterations"
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{name}: 应是正整数或 inf，不能是 {value!r}")
    if isinstance(value, float):
        if math.isinf(value) and value > 0:
            return None
        if not value.is_integer():
            raise ValueError(f"{name}: 应是正整数或 inf，不能是 {value!r}")
        value = int(value)
    if not isinstance(value, int):
        raise ValueError(f"{name}: 应是正整数或 inf，不能是 {value!r}")
    if value < 1:
        raise ValueError(f"{name}: 应是正整数或 inf，不能是 {value!r}")
    if value > sys.maxsize:
        raise ValueError(f"{name}: 轮数超出平台 range 可表示范围")
    return value


# ----------------------------------------------------------------------
# 配置对象
@dataclass
class AgentConfig:
    """外部 agent：每轮研究思考由这条命令完成（唯一必填项 command）。"""
    command: str = ""
    timeout: float = 1800.0


@dataclass
class WordsConfig:
    """领域词库：首次由外部 agent 分批生成，每轮纯随机抽取灵感词。"""
    count: int = 1000
    batch: int = 100
    pick: int = 2
    reuse: bool = True


@dataclass
class LoopConfig:
    """研究循环：iterations 为 None 表示无限循环（配置写 inf）。"""
    iterations: Optional[int] = 5


@dataclass
class RoundsConfig:
    """轮次守卫：每轮快照、候选/最佳分离、自动验证与评分。"""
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
    """提示词预算：max_state_chars 控制提示词副本的最大字符数（0 不限）。"""
    max_state_chars: int = 60000


@dataclass
class Config:
    """完整配置对象（dataclass 字段即可直接程序化构造与覆盖）。"""
    workspace: str = "./workspace"
    extra_notes: str = ""
    tui: bool = True
    color: bool = True
    agent: AgentConfig = field(default_factory=AgentConfig)
    prompt: PromptConfig = field(default_factory=PromptConfig)
    words: WordsConfig = field(default_factory=WordsConfig)
    loop: LoopConfig = field(default_factory=LoopConfig)
    rounds: RoundsConfig = field(default_factory=RoundsConfig)


def _config_dict_to_obj(raw: Dict[str, Any]) -> Config:
    """YAML 解析出的原始 dict → Config（严格类型归一化，见各 _parse_*）。

    段落（agent/prompt/words/loop/rounds）必须是映射，标量（如 `rounds: on`
    被 YAML 1.1 解析成布尔）一律带段名报错。
    """
    cfg = Config()

    if raw.get("workspace") is not None:
        cfg.workspace = _parse_workspace(raw["workspace"])
    if raw.get("extra_notes") is not None:
        cfg.extra_notes = _parse_str("extra_notes", raw["extra_notes"])
    if raw.get("tui") is not None:
        cfg.tui = _parse_bool("tui", raw["tui"])
    if raw.get("color") is not None:
        cfg.color = _parse_bool("color", raw["color"])

    section = raw.get("agent")
    if section is not None:
        if not isinstance(section, dict):
            raise ValueError("agent: agent 段必须是映射")
        if section.get("command") is not None:
            cfg.agent.command = _parse_str("agent.command", section["command"])
        if section.get("timeout") is not None:
            cfg.agent.timeout = _parse_float("agent.timeout", section["timeout"])

    section = raw.get("prompt")
    if section is not None:
        if not isinstance(section, dict):
            raise ValueError("prompt: prompt 段必须是映射")
        if section.get("max_state_chars") is not None:
            cfg.prompt.max_state_chars = _parse_int(
                "prompt.max_state_chars", section["max_state_chars"])

    section = raw.get("words")
    if section is not None:
        if not isinstance(section, dict):
            raise ValueError("words: words 段必须是映射")
        for key in ("count", "batch", "pick"):
            if section.get(key) is not None:
                setattr(cfg.words, key,
                        _parse_int(f"words.{key}", section[key]))
        if section.get("reuse") is not None:
            cfg.words.reuse = _parse_bool("words.reuse", section["reuse"])

    section = raw.get("loop")
    if section is not None:
        if not isinstance(section, dict):
            raise ValueError("loop: loop 段必须是映射")
        if section.get("iterations") is not None:
            cfg.loop.iterations = _parse_iterations(section["iterations"])

    section = raw.get("rounds")
    if section is not None:
        if not isinstance(section, dict):
            raise ValueError("rounds: rounds 段必须是映射")
        if section.get("enabled") is not None:
            cfg.rounds.enabled = _parse_bool("rounds.enabled",
                                             section["enabled"])
        if section.get("dir") is not None:
            cfg.rounds.dir = _parse_str("rounds.dir", section["dir"])
        if section.get("verify") is not None:
            cfg.rounds.verify = _parse_str("rounds.verify", section["verify"])
        if section.get("fallback") is not None:
            cfg.rounds.fallback = _parse_str("rounds.fallback",
                                             section["fallback"])
        if section.get("adopt_score") is not None:
            cfg.rounds.adopt_score = _parse_float("rounds.adopt_score",
                                                  section["adopt_score"])
        if section.get("verify_timeout") is not None:
            cfg.rounds.verify_timeout = _parse_float(
                "rounds.verify_timeout", section["verify_timeout"])
        if section.get("repo") is not None:
            cfg.rounds.repo = _parse_str("rounds.repo", section["repo"])
        if section.get("judge_command") is not None:
            cfg.rounds.judge_command = _parse_str(
                "rounds.judge_command", section["judge_command"])
        if section.get("judge_timeout") is not None:
            cfg.rounds.judge_timeout = _parse_float(
                "rounds.judge_timeout", section["judge_timeout"])
    return cfg


# ----------------------------------------------------------------------
# 占位符探测（与渲染器口径一致）
# 单词字符：与 agents 渲染器的占位符边界一致（$prompt_out / $prompt_filex
# 只是普通变量名拼接，不是完整占位符）
_WORD_CHAR = re.compile(r"[A-Za-z0-9_]")


def _has_live_placeholder(template: str, placeholder: str) -> bool:
    """template 里是否存在会被渲染器实际替换的占位符。

    与渲染器口径一致：
    * 占位符必须是完整词（前后不能紧贴 [A-Za-z0-9_]）；
    * 前置连续 $ 必须成对（$$ 是字面量/PID 不兑现；$prompt_file、
      $$$prompt_file 的最后一个 $ 才开启真正替换）。
    """
    n, plen = len(template), len(placeholder)
    for i in range(n - plen + 1):
        if not template.startswith(placeholder, i):
            continue
        end = i + plen
        if end < n and _WORD_CHAR.match(template[end]):
            continue
        if i > 0 and _WORD_CHAR.match(template[i - 1]):
            continue
        dollars = 0
        k = i - 1
        while k >= 0 and template[k] == "$":
            dollars += 1
            k -= 1
        if dollars % 2 == 0:
            return True
    return False


def _receives_prompt(template: str) -> bool:
    """命令模板是否会把提示词真正传给外部 agent。

    复用渲染器的 dry_run 探测（command_receives_prompt）而不是正则近似：
    被 shell 转义的转义 $prompt 虽含 "$prompt" 子串但渲染时并不替换。
    延迟导入避免加载顺序耦合。
    """
    from .agents import command_receives_prompt
    return command_receives_prompt(template)


# cmd.exe 的特殊字符：路径裸插进命令时会拆命令/丢字符/触发变量展开
_CMD_METACHARS = "%^&|<>()!\""


def _resolved_workspace_text(workspace: str) -> str:
    """工作区路径 expanduser/realpath 后的文本；解析失败时退回原始字符串。

    runner 拼进 $prompt_file 的是 expanduser/resolve 后的绝对路径，只校验
    配置里的原始字符串会被「相对路径 + 元字符父目录」或符号链接目标绕过。
    用 os.path 而不是 pathlib：测试会把 os.name 补丁成 "nt"，pathlib 的
    平台分派在补丁下行为不可靠，os.path 是纯字符串运算不受影响。
    """
    try:
        return os.path.realpath(os.path.expanduser(str(workspace)))
    except (OSError, ValueError, RuntimeError):
        return str(workspace)


def _validate_windows_command(name: str, command: str, workspace: str) -> None:
    """Windows（cmd.exe）下的命令模板与工作区路径校验；非 Windows 直接返回。

    * cmd.exe 无法安全接收内嵌多行的 $prompt（换行与 & % ^ 等会被 cmd
      执行）：含会被实际替换的 $prompt 的命令一律拒绝（$$prompt 是
      字面量，两侧渲染器都不替换，放行）。
    * $prompt_file 会把工作区内的提示词文件路径拼进命令：工作区路径
      （原始与 resolve 后）含 cmd 元字符时拒绝。
    """
    if os.name != "nt":
        return
    if _has_live_placeholder(command, "$prompt"):
        raise ValueError(
            f"{name}: Windows cmd.exe 无法安全接收内嵌多行的 $prompt，"
            "请改用 $prompt_file")
    if not _has_live_placeholder(command, "$prompt_file"):
        return
    seen = str(workspace)
    resolved = _resolved_workspace_text(workspace)
    for candidate in dict.fromkeys((seen, resolved)):
        bad = sorted({ch for ch in candidate if ch in _CMD_METACHARS})
        if bad:
            raise ValueError(
                f"{name}: 工作区路径 {candidate!r} 含 cmd 元字符 "
                f"{''.join(bad)!r}，无法安全拼进命令")


# ----------------------------------------------------------------------
# 校验（程序化构造与 CLI 覆盖后的复查共用）
def _validate(cfg: Config) -> None:
    """校验 Config 的字段类型与取值范围，违规一律带字段名抛 ValueError。

    布尔字段严格要求 bool 类型（程序化调用把 "false"/0 当布尔会让
    `if cfg.rounds.enabled:` 把 "false" 当成真）；数值字段经 _parse_int/
    _parse_float 复查（巨大整数转成带字段名的 ValueError，不能让
    math.isfinite/float() 泄漏 OverflowError）。"""
    if not isinstance(cfg.workspace, str) or not cfg.workspace.strip():
        raise ValueError("workspace: 工作区路径必须是非空字符串")
    if not isinstance(cfg.extra_notes, str):
        raise ValueError("extra_notes: 必须是字符串")
    if not isinstance(cfg.tui, bool):
        raise ValueError("tui: 必须是布尔值")
    if not isinstance(cfg.color, bool):
        raise ValueError("color: 必须是布尔值")

    agent = cfg.agent
    if not isinstance(agent.command, str):
        raise ValueError("agent.command: 必须是字符串")
    if _parse_float("agent.timeout", agent.timeout) <= 0:
        raise ValueError("agent.timeout: 必须大于 0")

    words = cfg.words
    if _parse_int("words.count", words.count) < 1:
        raise ValueError("words.count: 必须是正整数")
    if _parse_int("words.batch", words.batch) < 1:
        raise ValueError("words.batch: 必须是正整数")
    if _parse_int("words.pick", words.pick) < 0:
        raise ValueError("words.pick: 必须 >= 0")
    if not isinstance(words.reuse, bool):
        raise ValueError("words.reuse: 必须是布尔值")

    _parse_iterations(cfg.loop.iterations)

    if cfg.prompt.max_state_chars != _parse_int(
            "prompt.max_state_chars", cfg.prompt.max_state_chars) \
            or cfg.prompt.max_state_chars < 0:
        raise ValueError("prompt.max_state_chars: 必须是非负整数")

    rc = cfg.rounds
    if not isinstance(rc.enabled, bool):
        raise ValueError("rounds.enabled: 必须是布尔值")
    if not isinstance(rc.dir, str):
        raise ValueError("rounds.dir: 必须是字符串")
    if not isinstance(rc.verify, str) or rc.verify not in VERIFY_MODES:
        raise ValueError(
            f"rounds.verify: 必须是 {'/'.join(VERIFY_MODES)} 之一")
    if not isinstance(rc.fallback, str) or rc.fallback not in FALLBACK_SCORERS:
        raise ValueError(
            f"rounds.fallback: 必须是 {'/'.join(FALLBACK_SCORERS)} 之一")
    if not (0.0 <= _parse_float("rounds.adopt_score", rc.adopt_score) <= 10.0):
        raise ValueError("rounds.adopt_score: 必须在 0-10 之间")
    if _parse_float("rounds.verify_timeout", rc.verify_timeout) <= 0:
        raise ValueError("rounds.verify_timeout: 必须大于 0")
    if not isinstance(rc.repo, str):
        raise ValueError("rounds.repo: 必须是字符串")
    if not isinstance(rc.judge_command, str):
        raise ValueError("rounds.judge_command: 必须是字符串")
    if _parse_float("rounds.judge_timeout", rc.judge_timeout) <= 0:
        raise ValueError("rounds.judge_timeout: 必须大于 0")

    # 占位符校验：空命令留给 runner 的预检给友好提示（程序化 Config()
    # 的默认命令就是空串）；非空命令必须包含会被实际替换的占位符，
    # 否则提示词会被静默丢弃。
    command = agent.command.strip()
    if command and not _receives_prompt(command):
        raise ValueError(
            "agent.command: 命令模板必须包含会被实际替换的占位符"
            "（$prompt 或 $prompt_file）")
    judge_command = rc.judge_command.strip()
    if judge_command and not _receives_prompt(judge_command):
        raise ValueError(
            "rounds.judge_command: 命令模板必须包含会被实际替换的占位符"
            "（$prompt 或 $prompt_file）")

    # Windows：cmd 元字符与内嵌 $prompt 校验（runner 会在 resolve 后复核）
    if os.name == "nt":
        _validate_windows_command("agent.command", command, cfg.workspace)
        if judge_command:
            _validate_windows_command("rounds.judge_command", judge_command,
                                      cfg.workspace)


# ----------------------------------------------------------------------
# 加载入口
def load_config(path: Optional[str] = None) -> Config:
    """加载并校验配置文件，返回 Config。

    path 为 None 时使用 ./config.yaml；显式传入的空字符串按字面路径
    处理（不存在时抛 FileNotFoundError，不能静默回退到默认路径）。
    """
    if path is None:
        path = "./config.yaml"
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ValueError("配置文件顶层必须是键值映射")
    cfg = _config_dict_to_obj(raw)
    if not cfg.agent.command.strip():
        raise ValueError(
            "agent.command: 缺少外部 agent 命令。请在配置文件设置，例如：\n"
            "  agent:\n    command: 'opencode run \"$prompt\"'")
    _validate(cfg)
    return cfg
