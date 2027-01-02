"""研究循环 runner：驱动外部 agent 迭代，并在每轮后经轮次守卫验证。

每轮流程：
  1. 外部 agent 产出新状态（覆盖 research.md 的想法区/产物区）；
  2. 轮次守卫快照候选、验证（测试 / AI / 用户 / off）、晋升或还原；
  3. 守卫自身异常一律降级，绝不阻断研究循环。
"""
from __future__ import annotations

import itertools
import os
import re
from pathlib import Path
from typing import List, Optional, Tuple

from . import config, state, words
from .agents import PromptTooLongError, ShellAgent
from .rounds import RoundGuard
from .sink import ConsoleSink, Sink


def _prepare_words(cfg, task: str, agent: ShellAgent, words_path: Path,
                   regen_words: bool, sink: Sink) -> List[str]:
    """Prepare the word list for the current round.

    Logic priority:
    1. If words.pick=0 → directly skip, don't use inspiration words
    2. If disk word list exists → attempt to load; if damaged only regen_words or
       reuse=false should abandon, otherwise preserve old library to avoid silent loss
    3. If not regenerated and reuse=true → directly reuse disk library
    4. Otherwise external agent generates new word list in batches, decides whether to save
    5. If generation fails or insufficient, fallback according to config: preserve more
       complete old library or use temporarily
    """
    disk_words: List[str] = []
    if cfg.words.pick > 0:
        try:
            disk_words = words.load_words(words_path)
        except (OSError, UnicodeDecodeError) as e:
            # Word list file damaged (contains invalid encoding) - give clear message
            # instead of traceback; but --regen-words or reuse=false still regenerate,
            # old library won't be used, won't block the loop
            if not regen_words and cfg.words.reuse:
                raise SystemExit(f"词库读取失败：{e}")
            sink.warn(f"已有词库读取失败（{e}），将重新生成")
            disk_words = []

    # If explicitly requested to regenerate, start fresh (empty list); otherwise check disk
    word_list = disk_words if not regen_words else []
    if word_list and cfg.words.reuse:
        sink.ok(f"复用已有词库：{words_path}（{len(word_list)} 个词）")
    elif cfg.words.pick == 0:
        sink.info("words.pick=0：本轮循环不使用灵感词，跳过词库生成")
    else:
        try:
            sink.info(f"通过外部 agent 生成领域词库（目标 {cfg.words.count} 个，"
                      f"每批 {cfg.words.batch} 个）")
            word_list = words.generate_words_shell(
                agent, task, cfg.words.count, cfg.words.batch,
                info=sink.info, warn=sink.warn, stop=sink.should_stop,
            )
            # If generated result is empty, don't save to disk: avoid overwriting usable disk library with empty list
            # If generated list is incomplete, don't save either: otherwise next reuse will use incomplete list
            if word_list and len(word_list) < cfg.words.count and disk_words and len(word_list) < len(disk_words):
                if cfg.words.reuse and not regen_words:
                    sink.warn(f"词库生成未完成（{len(word_list)} 个），"
                              f"保留并复用磁盘上更完整的旧词库"
                              f"（{len(disk_words)} 个词）")
                    word_list = disk_words
                else:
                    # words.reuse=false and --regen-words explicitly reject reusing old library,
                    # but also can't overwrite with incomplete list; use temporary result
                    sink.warn(
                        f"词库生成未完成（{len(word_list)}/{cfg.words.count}），"
                        "本次临时使用，不覆盖磁盘上更完整的旧词库")
            elif word_list:
                words.save_words(words_path, word_list)
                sink.ok(f"词库已保存：{words_path}（{len(word_list)} 个词）")
            elif disk_words and not regen_words and cfg.words.reuse:
                # Generation failed but usable library exists on disk: fallback to reuse, not abort
                # words.reuse=false explicitly disables reuse, can't bypass old library
                word_list = disk_words
                sink.warn(f"词库生成失败，回退复用已有词库"
                          f"（{len(disk_words)} 个词）")
            elif disk_words and regen_words:
                # --regen-words explicitly ignores existing library: generation failure shouldn't
                # silently fall back to old library (user may need new words because old library is unusable);
                # keep empty library, explicit failure message below
                sink.warn("词库生成失败；--regen-words 已按请求忽略磁盘上的"
                          f"旧词库（{len(disk_words)} 个词）")
        except (OSError, ValueError) as e:
            # ValueError: prompt contains NUL bytes when Popen throws embedded null byte
            # (e.g. --task-file reads binary file); treat same as startup failure
            raise SystemExit(f"词库生成失败：{e}")

    # Empty word list doesn't mean "continue anyway"; if empty and words.pick>0 with no stop requested,
    # raise explicit failure to halt the loop
    if not word_list and cfg.words.pick > 0 and not sink.should_stop():
        raise SystemExit(f"词库为空，无法继续。文件：{words_path}")
    return word_list


def _build_prompt(task: str, word_list: List[str], idea: str,
                  artifact: str) -> str:
    """把任务、灵感词与当前状态拼成交给外部 agent 的提示词。"""
    lines: List[str] = [f"研究任务：{task}", ""]
    if word_list:
        lines.append("【本轮灵感词】")
        lines.extend(f"- {w}" for w in word_list)
        lines.append("")
    lines.append("【当前状态】")
    lines.append("--- 想法区 ---")
    lines.append(idea or "（暂无）")
    lines.append("--- 产物区 ---")
    lines.append(artifact or "（暂无）")
    return "\n".join(lines)


def _read_current_sections(state_path: Path) -> Tuple[str, str]:
    """读取 research.md 中的想法区与产物区；读失败则视为空内容。

    供研究循环内每轮构建提示词、以及循环结束后读取最终状态使用，
    两处保持同一读取与降级口径。
    """
    try:
        current = state.read_state_file(state_path)
    except (OSError, UnicodeDecodeError):
        current = ""
    idea = state.get_section(current, state.SECTION_IDEA) or ""
    artifact = state.get_section(current, state.SECTION_ARTIFACT) or ""
    return idea, artifact


def run(cfg, task: str, regen_words: bool = False,
        sink: Optional[Sink] = None) -> int:
    """Run the research loop.

    Args:
        cfg: 已校验的 Config 对象（可由 load_config 或直接构造获得）。
        task: 研究任务描述。
        regen_words: 是否忽略磁盘词库、强制重新生成。
        sink: 展示通道；缺省使用 ConsoleSink。

    Returns:
        0 表示正常完成；异常路径通过 SystemExit / KeyboardInterrupt 向上传播。
    """
    if sink is None:
        sink = ConsoleSink()

    # --- 任务 UTF-8 校验（在写入任何状态文件前拒绝孤立代理字符） ---
    try:
        task.encode("utf-8")
    except UnicodeEncodeError:
        raise SystemExit(
            "任务包含无法用 UTF-8 编码的字符（终端传入的非法字节），请重新输入")

    # --- 工作区校验 ---
    try:
        workspace = Path(cfg.workspace)
        resolved = workspace.resolve()
    except (ValueError, RuntimeError) as e:
        raise SystemExit(f"工作区不可用：{e}")
    if "\0" in cfg.workspace or "\0" in str(resolved):
        raise SystemExit("工作区不可用：路径含空字符")

    # Windows cmd 元字符纵深防御（直接构造 Config 绕过 load_config 时仍要复核）
    if os.name == "nt" and "$prompt_file" in cfg.agent.command:
        _META_RE = re.compile(r"[&|<>`\"]")
        resolved_str = str(resolved)
        if _META_RE.search(cfg.workspace) or _META_RE.search(resolved_str):
            raise SystemExit(
                f"工作区不可用：路径含 cmd 元字符（{cfg.workspace!r}）")

    state_path = resolved / "research.md"
    words_path = resolved / "words.txt"

    # 确保状态文件存在
    try:
        state.ensure_state_file(state_path, task)
    except (OSError, RuntimeError) as e:
        raise SystemExit(f"工作区不可用：{e}")

    # --- 轮次守卫（启动失败一律降级，绝不阻断研究循环） ---
    guard: Optional[RoundGuard] = None
    if cfg.rounds.enabled:
        try:
            guard = RoundGuard(cfg, task, state_path, resolved, sink)
            guard.start()
        except Exception:
            guard = None

    # --- 外部 agent ---
    try:
        agent = ShellAgent(
            cfg.agent.command, resolved,
            timeout=cfg.agent.timeout,
            on_output=sink.agent_output,
            on_stderr=sink.agent_stderr,
        )
    except Exception:
        agent = None

    # --- 词库准备 ---
    word_list: List[str] = []
    if cfg.words.pick > 0 and agent is not None:
        try:
            word_list = _prepare_words(cfg, task, agent, words_path,
                                       regen_words, sink)
        except KeyboardInterrupt:
            if guard is not None:
                guard.finish()
            raise

    try:
        iterations = cfg.loop.iterations
        if iterations is None:
            round_numbers = itertools.count(1)
        else:
            round_numbers = range(1, iterations + 1)

        for i in round_numbers:
            if sink.should_stop():
                break
            sink.round_header(i, task[:40])

            # 读取当前状态，拼进本轮提示词
            idea, artifact = _read_current_sections(state_path)
            prompt = _build_prompt(task, word_list, idea, artifact)

            try:
                agent.run(prompt)
            except KeyboardInterrupt:
                # 中断：半截内容不能留下，还原最佳后向上传播
                if guard is not None:
                    try:
                        guard.on_round_failed(i, "被中断，轮次未完成")
                    except Exception:
                        pass
                raise
            except PromptTooLongError as e:
                # 提示词过长：本轮记跳过并兑现汇总，终止循环（退出码 1）
                if guard is not None:
                    guard.on_round_failed(
                        i, f"提示词过长（E2BIG）：{e}")
                raise SystemExit(1)
            except (OSError, ValueError) as e:
                # 外部 agent 启动/执行失败：不留候选，记账并还原，继续下一轮
                if guard is not None:
                    try:
                        guard.on_round_failed(i, f"外部 agent 失败：{e}")
                    except Exception:
                        pass
                continue

            # 用户终止（agent 被 kill）：本轮不留候选，还原最佳
            if agent.user_killed:
                if guard is not None:
                    try:
                        guard.on_round_failed(i, "用户终止外部 agent")
                    except Exception:
                        pass
                continue

            if guard is not None:
                try:
                    guard.on_round_end(i)
                except Exception:
                    # 守卫异常降级：记账并还原，继续循环
                    try:
                        guard.on_round_failed(i, "守卫异常")
                    except Exception:
                        pass
    finally:
        if guard is not None:
            guard.finish()

    # 读取最终状态（guard.finish() 可能已把补评采纳的内容写回 research.md）
    idea, artifact = _read_current_sections(state_path)

    sink.finish(idea, artifact)
    return 0
