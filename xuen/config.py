"""配置管理模块：解析 YAML 配置文件、校验配置合法性、Windows cmd 元字符校验。

主要暴露接口：
- Config, AgentConfig, WordsConfig, LoopConfig, RoundConfig, PromptConfig：配置数据类
- load_config：从 YAML 文件路径加载配置
- _validate：校验配置对象是否合法
- _validate_windows_command：Windows cmd 元字符校验
"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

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
    # Windows 环境下的 cmd 元字符校验：load_config 后统一执行，
    # 保证命令模板在真实运行环境（os.name）下被检查。
    if os.name == "nt":
        # 额外检查：是否有"意图"占位符（如 $$prompt_file）但无有效占位符
        # 这种情况在配置加载时应明确拒绝，给出更明确的报错
        if cfg.agent.command:
            _validate_windows_command_intent("agent.command", cfg.agent.command)
            _validate_windows_command("agent.command", cfg.agent.command,
                                      cfg.workspace)
        if cfg.rounds.judge_command:
            _validate_windows_command_intent("rounds.judge_command", cfg.rounds.judge_command)
            _validate_windows_command("rounds.judge_command",
                                      cfg.rounds.judge_command,
                                      cfg.workspace)
    return cfg


def _load_config_from_dict(data: dict[str, _Any]) -> Config:
    """从字典填充 Config dataclass（会做 YAML 类型归一化）。"""
    # --- agent ---
    agent_data = data.get("agent", {}) or {}
    agent_command_raw = agent_data.get("command", "")
    if not isinstance(agent_command_raw, str):
        raise ValueError("agent.command")
    agent = AgentConfig(
        command=agent_command_raw,
        timeout=_parse_float_field("agent.timeout", agent_data.get("timeout", 1800.0), 1800.0),
    )

    # --- rounds ---
    rounds_data = data.get("rounds")
    if rounds_data is None:
        rounds_data = {}
    elif not isinstance(rounds_data, dict):
        raise ValueError("rounds")
    verify = rounds_data.get("verify")  # 可能是 None（未指定）、bool（off/yes/on）或 str
    # 默认值
    if verify is None:
        verify = "auto"
    # YAML 1.1 可能把未引用的 off/yes/on 解析为 bool
    # 这里正向归一化：False → "off"，True → "on"（让 _validate 来决定是否接受）
    if isinstance(verify, bool):
        verify = "off" if not verify else "on"
    rounds_dir_raw = rounds_data.get("dir", "rounds")
    if not isinstance(rounds_dir_raw, str):
        raise ValueError("rounds.dir")
    rounds_repo_raw = rounds_data.get("repo", "")
    if not isinstance(rounds_repo_raw, str):
        raise ValueError("rounds.repo")
    rounds_judge_command_raw = rounds_data.get("judge_command", "")
    if not isinstance(rounds_judge_command_raw, str):
        raise ValueError("rounds.judge_command")
    rounds_fallback_raw = rounds_data.get("fallback", "ai")
    if not isinstance(rounds_fallback_raw, str):
        raise ValueError("rounds.fallback")
    rounds = RoundConfig(
        enabled=_parse_bool_field("rounds.enabled", rounds_data.get("enabled"), True),
        dir=rounds_dir_raw,
        verify=verify,
        fallback=rounds_fallback_raw,
        adopt_score=_parse_float_field("rounds.adopt_score", rounds_data.get("adopt_score", 7.0), 7.0),
        verify_timeout=_parse_float_field("rounds.verify_timeout", rounds_data.get("verify_timeout", 600.0), 600.0),
        repo=rounds_repo_raw,
        judge_command=rounds_judge_command_raw,
        judge_timeout=_parse_float_field("rounds.judge_timeout", rounds_data.get("judge_timeout", 600.0), 600.0),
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
            reuse = reuse_raw == 1
        else:
            raise ValueError("words.reuse")
    else:
        raise ValueError("words.reuse")
    words = WordsConfig(
        count=_parse_int_field("words.count", words_data.get("count", 1000), 1000),
        batch=_parse_int_field("words.batch", words_data.get("batch", 100), 100),
        pick=_parse_int_field("words.pick", words_data.get("pick", 2), 2),
        reuse=reuse,
    )

    # --- loop ---
    loop_data = data.get("loop", {}) or {}
    loop = LoopConfig(
        iterations=_parse_int_field("loop.iterations", loop_data.get("iterations", 5), 5),
    )

    # --- tui, color, workspace, extra_notes, prompt ---
    # 布尔字段归一化：只接受 Python bool（True/False）或整数 0/1。
    # 其他类型（list、str、其它整数）将由 _validate 来拒绝。
    # 使用 _parse_bool_field 统一布尔字段的 YAML 类型归一化逻辑。
    tui_raw = data.get("tui")
    tui = _parse_bool_field("tui", tui_raw, True)
    color_raw = data.get("color")
    color = _parse_color_field("color", color_raw)

    workspace_raw = data.get("workspace", "./workspace")
    if isinstance(workspace_raw, int):
        workspace = str(workspace_raw)
    elif isinstance(workspace_raw, str):
        workspace = workspace_raw
    else:
        raise ValueError("workspace")
    extra_notes_raw = data.get("extra_notes", "")
    if not isinstance(extra_notes_raw, str):
        raise ValueError("extra_notes")
    extra_notes = extra_notes_raw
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

# ---------------------------------------------------------------------------
# _validate
# ---------------------------------------------------------------------------


def _parse_bool_field(name: str, raw: object, default: bool) -> bool:
    """校验并归一化布尔字段：只接受 Python bool（True/False）或整数 0/1。

    None（字段未提供）时使用默认值；非法类型（list/dict/str/其它整数）直接抛 ValueError。
    """
    if raw is None:
        return default
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, int) and not isinstance(raw, bool):
        if raw in (0, 1):
            return raw == 1
    raise ValueError(name)


def _parse_color_field(name: str, raw: object) -> bool:
    """校验并归一化 color 字段：接受 bool、'off' 字符串，或整数 0/1。

    None（字段未提供）时使用默认值 True；非法类型（list/dict/其它字符串/其它整数）直接抛 ValueError。
    """
    if raw is None:
        return True
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str) and raw == "off":
        return False
    if isinstance(raw, int) and not isinstance(raw, bool):
        if raw in (0, 1):
            return raw == 0
    raise ValueError(name)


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
    """
    _validate_agent(cfg.agent)
    _validate_rounds(cfg.rounds)
    _validate_words(cfg.words)
    _validate_loop(cfg.loop)
    _validate_bool_fields(cfg)
    _validate_verify_field(cfg.rounds.verify)
    _validate_judge_command(cfg.rounds.judge_command)
    _validate_str_field("extra_notes", cfg.extra_notes)
    _validate_str_field("workspace", cfg.workspace)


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
    """校验布尔字段：只接受 True/False（bool）。不接受 0/1（int）。

    YAML 解析阶段已由 _parse_bool_field/_parse_color_field 将 0/1 转为 bool，
    程序化构造 Config 时必须直接使用 True/False。
    """
    if isinstance(value, bool):
        return
    raise ValueError(name)


def _parse_int_field(name: str, raw: object, default: int) -> int:
    """解析整数字段：必须是 int（非 bool）或可转为 int 的字符串；其它类型抛 ValueError。"""
    if isinstance(raw, bool):
        raise ValueError(name)
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str):
        try:
            return int(raw)
        except ValueError:
            raise ValueError(name) from None
    raise ValueError(name)


def _parse_float_field(name: str, raw: object, default: float) -> float:
    """解析浮点数字段：必须是 int/float（非 bool）或可转为 float 的字符串；其它类型抛 ValueError。"""
    if isinstance(raw, bool):
        raise ValueError(name)
    if isinstance(raw, (int, float)):
        try:
            val = float(raw)
        except OverflowError:
            raise ValueError(name) from None
        if not math.isfinite(val):
            raise ValueError(name)
        return val
    if isinstance(raw, str):
        try:
            val = float(raw)
        except (ValueError, OverflowError):
            raise ValueError(name) from None
        if not math.isfinite(val):
            raise ValueError(name)
        return val
    raise ValueError(name)


def _validate_int_field(name: str, value: object, min_val: int | None) -> None:
    """校验整数字段：必须是 int（非 bool）且非负（如有 min_val 则大于等于 min_val）。"""
    if isinstance(value, bool):
        raise ValueError(name)
    if not isinstance(value, int):
        raise ValueError(name)
    if min_val is not None and value < min_val:
        raise ValueError(name)
    # 排除超大整数：Python range() 无法表示，会在 runner 抛 OverflowError
    if value > (1 << 30):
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
    """校验超时字段必须非负且在有限范围内。"""
    if isinstance(timeout, bool):
        raise ValueError(name)
    if not isinstance(timeout, (int, float)):
        raise ValueError(name)
    if timeout < 0:
        raise ValueError(name)
    # 排除超大数值：float() 会抛 OverflowError，math.isfinite 也会抛
    try:
        if not math.isfinite(float(timeout)):
            raise ValueError(name)
    except OverflowError:
        raise ValueError(name)


def _validate_judge_command(command: str) -> None:
    """校验 judge_command：非空时必须包含 $placeholder；空字符串表示使用 agent.command 的占位符。"""
    if command and "$prompt" not in command and "$prompt_file" not in command:
        raise ValueError("rounds.judge_command")


def _validate_str_field(name: str, value: object) -> None:
    """校验字符串字段：必须是 str；None/list/dict/其它类型均拒绝。"""
    if not isinstance(value, str):
        raise ValueError(name)

# ---------------------------------------------------------------------------
# _validate_windows_command
# ---------------------------------------------------------------------------


def _validate_windows_command_intent(field: str, command: str) -> None:
    """Windows 配置加载时的额外意图检查：拒绝看起来像占位符但无效的写法。

    例如 $$prompt_file 在 cmd 中是字面量 $$ + prompt_file，不会被展开为路径，
    但用户可能误以为是转义后的 $prompt_file。配置加载时明确拒绝，给出明确报错。
    """
    if os.name != "nt":
        return
    has_valid_prompt_file = _has_valid_prompt_file_placeholder(command)
    has_intended_prompt_file = _has_intended_placeholder(command, "$prompt_file")
    if has_intended_prompt_file and not has_valid_prompt_file:
        raise ValueError(f"{field}: 必须包含会被实际替换的 $prompt_file 占位符")


def _validate_windows_command(field: str, command: str, workspace: str) -> None:
    """Windows cmd 元字符校验。

    cmd.exe 无法安全接收内嵌多行的 $prompt（提示词随轮次增长包含换行、
    &、% 等会被 cmd 解释/执行），必须使用 $prompt_file（写入临时文件、
    命令只接收路径）。

    占位符识别规则（与渲染器一致）：
    - $prompt_file / $prompt 必须是完整词（不被单词字符包围）
    - 连续 $ 两两配对：$$ 为 PID 字面量，$ 开启展开
      * $prompt_file / $prompt → 有效占位符
      * $$prompt_file / $$prompt → 无效（$$ 是 PID）
      * $$$prompt_file / $$$prompt → 有效（第三个 $ 开启展开）

    规则：
    1. 若操作系统非 Windows（os.name != "nt"），直接返回。
    2. 若命令里含有效 $prompt（无 $prompt_file），抛 ValueError，提示
       「cmd.exe 无法安全接收 $prompt，请改用 $prompt_file」。
    3. 若命令里含有效 $prompt_file，取 workspace 的 ``Path.resolve()``
       结果，检查路径字符串是否含有 cmd 元字符 ``& | < > ^ " ``。
       同时也检查解析后的路径（符号链接目标）。
    4. 若路径含有元字符，抛 ValueError，提示「元字符」。

    注意：若命令不含有效占位符，不做元字符校验（路径不会被插入）。
    但若含有效 $prompt 而无 $prompt_file，仍报错（不安全）。
    """
    if os.name != "nt":
        return

    # 检查是否有有效占位符（$prompt 或 $prompt_file，按 Windows 规则）
    has_valid_prompt = _has_valid_prompt_placeholder(command)
    has_valid_prompt_file = _has_valid_prompt_file_placeholder(command)

    # cmd.exe 无法安全接收内嵌多行的 $prompt：提示词包含换行、&、% 等
    # 会被 cmd 解释/执行，必须改用 $prompt_file（写入临时文件、命令只接收路径）
    if has_valid_prompt and not has_valid_prompt_file:
        raise ValueError(f"{field}: cmd.exe 无法安全接收 $prompt，请改用 $prompt_file")

    # 只有包含有效 $prompt_file 才做元字符校验（路径会被插入）
    if not has_valid_prompt_file:
        return

    _META_RE = re.compile(r'[&|<>"`]')
    # 检查原始 workspace 与解析后的路径
    paths_to_check = [workspace]
    # 使用 os.path.realpath 获取解析后的真实路径（跨平台、不受 os.name 影响）
    try:
        resolved = os.path.realpath(workspace)
        paths_to_check.append(resolved)
    except Exception:
        pass
    # 兜底：如果 realpath 失败，尝试手动检查符号链接（使用 os.path，不受 pathlib 类型影响）
    try:
        if os.path.islink(workspace):
            target = os.readlink(workspace)
            target_path = os.path.join(os.path.dirname(workspace), target)
            paths_to_check.append(target_path)
    except Exception:
        pass
    for path in paths_to_check:
        if _META_RE.search(path):
            raise ValueError(f"{field}: 元字符")


def _has_valid_prompt_placeholder(command: str) -> bool:
    """检查命令是否包含有效的 $prompt 占位符（Windows 规则）。"""
    return _has_valid_placeholder(command, "$prompt")


def _has_valid_prompt_file_placeholder(command: str) -> bool:
    """检查命令是否包含有效的 $prompt_file 占位符（Windows 规则）。"""
    return _has_valid_placeholder(command, "$prompt_file")


def _has_valid_placeholder(command: str, placeholder: str) -> bool:
    """按 Windows cmd 规则检查占位符是否有效。

    规则：连续 $ 两两配对（$$ = PID 字面量），单个 $ 开启变量展开。
    占位符必须是完整词（不被单词字符包围）。
    placeholder 应为 "prompt_file" 或 "prompt"（不含 $ 前缀）。
    """
    import re
    _WORD_CHAR = re.compile(r"[A-Za-z0-9_]")
    # 占位符名称（不含 $）
    name = placeholder[1:] if placeholder.startswith("$") else placeholder
    i = 0
    n = len(command)
    while i < n:
        # 找 name 的出现位置
        if not command.startswith(name, i):
            i += 1
            continue
        # 检查右边界：必须是词边界
        end = i + len(name)
        if end < n and _WORD_CHAR.match(command[end]):
            i += 1
            continue
        # 检查左边界：name 前必须是 $，且 $ 的个数为奇数
        if i == 0 or command[i - 1] != "$":
            i += 1
            continue
        # 统计 name 前连续 $ 的个数
        dollar_count = 0
        j = i - 1
        while j >= 0 and command[j] == "$":
            dollar_count += 1
            j -= 1
        # 奇数个 $ → 最后一个 $ 开启展开，占位符有效
        # 偶数个 $ → 所有 $ 配对为 PID，占位符无效
        if dollar_count % 2 == 1:
            # 检查 $ 前的字符不能是单词字符
            if j >= 0 and _WORD_CHAR.match(command[j]):
                i += 1
                continue
            return True
        i = end
    return False


def _has_intended_placeholder(command: str, placeholder: str) -> bool:
    """检查命令是否包含"意图"占位符（至少有一个 $ 前缀，无论奇偶）。

    用于检测类似 $$prompt_file 这种看起来像占位符但因 $ 配对
    而不会被实际展开的情况，以便给出更明确的报错信息。
    """
    import re
    _WORD_CHAR = re.compile(r"[A-Za-z0-9_]")
    name = placeholder[1:] if placeholder.startswith("$") else placeholder
    i = 0
    n = len(command)
    while i < n:
        if not command.startswith(name, i):
            i += 1
            continue
        end = i + len(name)
        if end < n and _WORD_CHAR.match(command[end]):
            i += 1
            continue
        if i == 0 or command[i - 1] != "$":
            i += 1
            continue
        # 只要前面有 $ 就算作"意图"占位符
        j = i - 1
        while j >= 0 and command[j] == "$":
            j -= 1
        # 检查 $ 前的字符不能是单词字符
        if j >= 0 and _WORD_CHAR.match(command[j]):
            i += 1
            continue
        return True
        i = end
    return False