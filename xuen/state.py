"""research.md（想法区 + 产物区）的维护，以及供外部 agent 使用的写入助手脚本。"""
from __future__ import annotations

import os
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Tuple

from .atomic_io import atomic_write_text
from .section_markers import (
    SECTION_IDEA,
    SECTION_ARTIFACT,
    start_marker,
    end_marker,
    section_marker_pattern,
    section_marker_pattern_string,
)
from .section_utils import (
    compute_spans,
    compute_paired_spans,
    first_span,
    first_section as _first_section_impl,
    normalize_newlines,
    sanitize_section_content,
    strip_stray_markers,
    preserve_other_section,
)

HELPER_NAME = "write_section.py"


def scaffold(task: str) -> str:
    """Generate the initial scaffold for ``research.md``.

    The scaffold contains two cross-round persistent blocks:

    - ``IDEA``: for accumulating research ideas across rounds
    - ``ARTIFACT``: for accumulating schemes, pseudo-code, derivations,
      experimental designs, etc., across rounds

    Marker rows ``<!-- IDEA:START -->`` / ``<!-- IDEA:END -->`` and
    ``<!-- ARTIFACT:START -->`` / ``<!-- ARTIFACT:END -->`` must be
    preserved by any editor; otherwise subsequent writes will become
    invalid and lose cross-round context.

    The returned string has the structure:

    ``# 玄 · <任务描述>\n\n> 本文件由 xuen 维护：『想法区\",\"产物区』跨轮保留，
    每次写入会整体覆盖对应区块。编辑时请保留标记行。`` followed by the
    two marker-enclosed blocks with ``（暂无）`` as placeholder content.

    Args:
        task: The research task description; newlines and carriage returns
              are normalised to spaces.

    Returns:
        The initial ``research.md`` content string.
    """
    title_task = task.replace("\r", " ").replace("\n", " ")
    return (
        f"# 玄 · {title_task}\n\n"
        "> 本文件由 xuen 维护：『想法区\",\"产物区』跨轮保留，"
        "每次写入会整体覆盖对应区块。编辑时请保留标记行。\n\n"
        f"{start_marker(SECTION_IDEA)}\n（暂无）\n{end_marker(SECTION_IDEA)}\n\n"
        f"{start_marker(SECTION_ARTIFACT)}\n（暂无）\n{end_marker(SECTION_ARTIFACT)}\n"
    )


def read_state_file(path: Path) -> str:
    """Strictly read the state file; degenerate to replacement-character
    decoding and self-fix on invalid UTF-8.

    This function is shared by all read paths (startup pre-check, guard,
    research loop prompts/display).  A single bad byte will not cause the
    entire state to be read as empty/missing: if the idea/artifact blocks
    become ``（空）`` the agent loses all cross-round context, and the guard
    may discard the entire round's artifact.

    If the file contains invalid UTF-8, the read is retried under the
    file-lock (to pick up fixes applied by another instance or the write
    helper).  If the second read also fails, bad bytes are replaced with
    U+FFFD and the file is atomically written back so that the next read
    succeeds.  The returned text normalises line endings to ``\n``, so
    the caller sees the logical content regardless of the platform's native
    line endings.

    ``OSError`` (e.g. file not found) is raised as-is, and the caller
    decides whether to scaffold or degrade to empty state.

    After acquiring the lock, a second read is attempted; if another
    process or the helper has already repaired the file, its result is
    returned directly.
    """
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        with _locked_state(path):
            try:
                return path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                raw_text = _read_replacing_errors(path)
                text = normalize_newlines(raw_text)
                atomic_write_text(path, raw_text, newline="")
                return text


def ensure_state_file(path: Path, task: str) -> str:
    """Initialise (or restore) ``research.md`` if it does not exist.

    The function is serialized with the same side‑car lock used by
    ``update_section_file`` and the write‑section helper, so that concurrent
    instances do not clobber each other's progress.

    ``exists()`` and the actual write are atomic under the lock: if another
    instance has already created or updated the file, the existing content
    is preserved and returned — ``scaffold`` is never written over live data.

    If the file does not exist, a minimal scaffold is generated from *task*
    and written atomically; any interruption during that write leaves no
    half‑finished file because ``atomic_write_text`` uses a tmp + ``os.replace``
    pattern.

    Returns the (possibly newly written) file content as a string.
    """
    with _locked_state(path):
        if not path.exists():
            atomic_write_text(path, scaffold(task))
    return read_state_file(path)


def _read_replacing_errors(path: Path) -> str:
    """Read a file as UTF-8, replacing bad bytes with U+FFFD.

    The original line endings are preserved (``newline="``) so that the
    subsequent ``atomic_write_text`` call can normalise them consistently.
    Individual bad bytes become U+FFFD; the overall text schema is unchanged.
    """
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        return f.read()


def get_section(text: str, name: str) -> str:
    """Extract a section block's content.

    Only recognises ``<name>`` blocks that are validly paired (START...END)
    and do not overlap with another valid block of the same name.  A same-name
    marker that falls inside another block's interval is treated as legitimate
    content of that block; otherwise the read content would spill into the
    neighbour block.

    If no valid block of *name* exists, an empty string is returned
    (callers such as ``update_section_file`` distinguish this from ``None``
    indicating a missing/malformed block).

    Args:
        text: The full file content.
        name: The section name (``"IDEA"`` or ``"ARTIFACT"``).

    Returns:
        The section's content string, or ``""`` if no valid block exists.
    """
    content = first_section(text, name)
    return "" if content is None else content


def first_section(text: str, name: str) -> str | None:
    """Return the content of the first valid ``<name>`` block, or ``None`` if absent.

    Distinguishes ``None`` (block missing or malformed) from ``""`` (block
    present but empty). This is the public wrapper around the shared
    implementation in ``section_utils`` (imported as ``_first_section_impl``;
    the public name here is shadowed by this very function).

    Args:
        text: The full file content.
        name: The section name (``"IDEA"`` or ``"ARTIFACT"``).

    Returns:
        The block's normalised content string, or ``None`` if no valid block
        of that name exists.
    """
    return _first_section_impl(text, name)


@contextmanager
def _locked_state(path: Path) -> Iterator[None]:
    """跨进程串行化 research.md 的读-改-写。
    
    使用 sidecar 锁文件确保串行访问，与 write_section.py 共享同一锁机制。
    Windows 使用 msvcrt.locking，Unix 使用 fcntl.flock，避免与 os.replace 冲突。
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(path.name + ".lock")
    with open(lock_path, "a+b") as lock:
        if os.name == "nt":
            import msvcrt
            # Windows: 确保锁定有效
            lock.seek(0)
            if not lock.read(1):
                lock.write(b"\0")
                lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            # Unix: 使用标准 file locking
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def _read_back_section(candidate: str, name: str) -> str | None:
    """按 get_section 的规则回读 candidate 中指定区块，供写盘后校验。

    返回 None 表示区块缺失或交叉失效（区别于写入空内容）。
    读出的内容按同一规整形态规范化后再返回，确保与 get_section 结果一致。
    """
    s, e = start_marker(name), end_marker(name)
    back = next(
        (candidate[a + len(s): b - len(e)].strip("\r\n")
         for a, b in compute_spans(candidate)
         if candidate.startswith(s, a)),
        None,
    )
    return None if back is None else normalize_newlines(back)


def update_section_file(path: Path, name: str, content: str) -> Tuple[str, str]:
    """整体覆盖某个区块，返回 (旧内容, 新内容)。

    调用 _locked_state 确保串行化读-改-写，防止并发实例互相覆盖。
    写入前通过 atomic_write_text 发布，保证读端永远不会看到半截内容。
    """
    with _locked_state(path):
        if not path.exists():
            original = scaffold("")
        else:
            try:
                with open(path, encoding="utf-8", newline="") as f:
                    original = f.read()
            except UnicodeDecodeError:
                original = _read_replacing_errors(path)
        text = original
        old = get_section(text, name)

        s, e = start_marker(name), end_marker(name)
        new = sanitize_section_content(content)
        first_nl = re.search(r"\r\n|\r|\n", original)
        nl = first_nl.group(0) if first_nl else "\n"
        body = nl + new.replace("\n", nl) + nl
        spans = compute_spans(text)
        own = next(((a, b) for a, b in spans if text.startswith(s, a)), None)
        if own is not None:
            i_s, i_span_end = own
            other_spans = [(a, b) for a, b in spans if not text.startswith(s, a)]
            prefix = strip_stray_markers(text[:i_s], other_spans, 0, s, e)
            suffix = strip_stray_markers(text[i_span_end:], other_spans,
                                           i_span_end, s, e)
            candidate = prefix + s + body + e + suffix
            back = _read_back_section(candidate, name)
            if back != new:
                candidate = (f"{s}{body}{e}{nl}{nl}"
                             + (prefix + suffix).lstrip("\r\n"))
            text = candidate
        else:
            text = strip_stray_markers(text, spans, 0, s, e)
            block = f"{s}{body}{e}"
            other = SECTION_ARTIFACT if name == SECTION_IDEA else SECTION_IDEA
            anchor = next((m.start(1) for m in section_marker_pattern().finditer(text)
                           if m.group(2) == other and m.group(3) == "START"),
                           None)
            if anchor is not None:
                line_start = max(text.rfind("\n", 0, anchor),
                                 text.rfind("\r", 0, anchor)) + 1
                candidate = (text[:line_start] + block + nl + nl
                             + text[line_start:])
            else:
                candidate = text.rstrip("\r\n") + nl + nl + block + nl
            back = _read_back_section(candidate, name)
            if back != new:
                candidate = f"{block}{nl}{nl}" + text.lstrip("\r\n")
            text = candidate

        text = preserve_other_section(original, text, name)

        atomic_write_text(path, text, newline="")
        return old, new


# ----------------------------------------------------------------
# 生成到工作区的独立小脚本：shell 模式下外部 agent 用它直接写文件，
# 从而实现「生成想法 / 生成产物」这两个工具（覆盖对应区块）。
# ----------------------------------------------------------------
HELPER_TEMPLATE = '''#!/usr/bin/env python3
"""xuen 区块写入助手（供外部 agent 通过 shell 调用）。

用法:
  cat new.md | python write_section.py idea       # 用 stdin 内容覆盖『想法区』
  cat new.md | python write_section.py artifact   # 用 stdin 内容覆盖『产物区』
  python write_section.py show                    # 打印整个状态文件
"""
import os
import re
import sys
from contextlib import contextmanager

try:
    # Windows 控制台常使用本地代码页（如 GBK）；xuen 的状态文件固定为 UTF-8，
    # show 子命令若按 locale 编码输出会出现乱码或 UnicodeEncodeError。
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, OSError):
    pass

STATE_FILE = __STATE_FILE__
SCAFFOLD = __SCAFFOLD__
NAMES = {"idea": "IDEA", "artifact": "ARTIFACT"}


_SECTION_MARKER_RE = re.compile(__SECTION_MARKER_PATTERN__)


def _spans(text):
    """所有有效区块（END 在 START 之后配对）的 (start, end) 区间。

    标记必须独占一行；区块不能完整吞掉另一区块，否则损坏的外层 END 会
    与相邻区块内容中的字面量错误配对，并把相邻区块一起覆盖。"""
    marks = [
        (m.start(1), m.end(1), m.group(2), m.group(3) == "START")
        for m in _SECTION_MARKER_RE.finditer(text)
    ]
    marks.sort(key=lambda m: m[0])
    candidates = []
    for pos, _, nm, is_start in marks:
        if not is_start:
            continue
        match = next((m for m in marks if m[0] > pos and m[2] == nm and not m[3]),
                     None)
        if match is not None:
            candidates.append((nm, pos, match[1]))
    candidates = [
        candidate for candidate in candidates
        if not any(
            other != candidate and other[0] == candidate[0]
            and other[1] < candidate[1] < other[2]
            for other in candidates
        )
    ]
    invalid = set()
    for i, candidate in enumerate(candidates):
        for j, other in enumerate(candidates):
            if candidate[0] == other[0]:
                continue
            if candidate[1] < other[1] and other[2] <= candidate[2]:
                inner_elsewhere = any(
                    prior != other and prior[0] == other[0]
                    and (prior[2] <= candidate[1]
                         or prior[1] >= candidate[2])
                    for prior in candidates
                )
                invalid.add(j if inner_elsewhere else i)
            elif candidate[1] < other[1] < candidate[2] < other[2]:
                invalid.update((i, j))
    return sorted((a, b) for i, (_, a, b) in enumerate(candidates)
                  if i not in invalid)


def _strip_stray(segment, spans, seg_start, s, e):
    """清除 segment 中不落在任何有效区块内的标记字面量；
    落在其他有效区块区间内的是该区块的合法内容，必须保留。"""
    # 与 xuen.state._strip_stray_markers 一致：只匹配本区块（s/e 传入的
    # 区块）的标记，不能误删自由文本中另一类区块的标记字面量
    own_marker = re.compile(
        r"[ \\t\\ufeff]*(?:" + re.escape(s) + "|" + re.escape(e) + r")[ \\t\\ufeff]*"
    )

    def clean(seg):
        # 只删除独占整行的标记，行内提及的标记文本是普通内容，必须保留。
        # 按 CR/LF/CRLF 拆分并逐行保留原有行尾，与 xuen.state 一致：
        # CR-only 文件里的孤立标记同样会被清掉。
        parts = re.split(r"(\\r\\n|\\r|\\n)", seg)
        out = []
        final_removed_without_ending = False
        for i in range(0, len(parts), 2):
            line = parts[i]
            ending = parts[i + 1] if i + 1 < len(parts) else ""
            if own_marker.fullmatch(line):
                if not ending and i == len(parts) - 1:
                    final_removed_without_ending = True
                continue
            out.append(line)
            out.append(ending)
        cleaned = "".join(out)
        if final_removed_without_ending and cleaned.endswith(
                ("\\r\\n", "\\r", "\\n")):
            cleaned = cleaned[:-2] if cleaned.endswith("\\r\\n") else cleaned[:-1]
        return cleaned

    out = []
    pos = 0
    for a, b in sorted(spans):
        lo = max(a - seg_start, 0)
        hi = min(b - seg_start, len(segment))
        if lo > pos:
            out.append(clean(segment[pos:lo]))
        if hi > max(pos, lo):
            out.append(segment[max(pos, lo):hi])
        pos = max(pos, hi)
    if pos < len(segment):
        out.append(clean(segment[pos:]))
    return "".join(out)


def _paired_spans(text, name):
    """指定区块名的候选配对区间（START 配其后第一个同名 END）。

    与 _spans 的配对规则一致（含重复 START 过滤），但不做跨区块的交叉
    剔除：真实区块可能因与另一区块交叉配对而暂时失效，
    _preserve_other_section 仍须保护它的标记行。
    与 xuen.state._paired_spans 保持一致。"""
    marks = [
        (m.start(1), m.end(1), m.group(2), m.group(3) == "START")
        for m in _SECTION_MARKER_RE.finditer(text)
    ]
    marks.sort(key=lambda m: m[0])
    candidates = []
    for pos, _, nm, is_start in marks:
        if nm != name or not is_start:
            continue
        match = next((m for m in marks if m[0] > pos and m[2] == nm
                      and not m[3]), None)
        if match is not None:
            candidates.append((pos, match[1]))
    return [candidate for candidate in candidates
            if not any(other != candidate and other[0] < candidate[0] < other[1]
                       for other in candidates)]





def _first_span(text, name):
    """区块「当前会被读出」的区间：第一个有效同名区块，无则 None。"""
    marker = f"<!-- {name}:START -->"
    for a, b in _spans(text):
        if text.startswith(marker, a):
            return (a, b)
    return None


def _first_section(text, name):
    """第一个有效区块的内容；无有效区块返回 None（与空内容区分）。"""
    span = _first_span(text, name)
    if span is None:
        return None
    a, b = span
    s, e = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
    content = text[a + len(s):b - len(e)]
    return content.replace("\\r\\n", "\\n").replace("\\r", "\\n").strip(" \\t\\n\\ufeff")


def _preserve_other_section(original, text, name):
    """保证另一类区块读出的内容与更新前（original）一致。

    更新一个区块只清除本区块的标记行；原先因与本区块标记「交叉配对」
    而失效的另一类区块残片，可能因此重新配对，抢在真实区块前面被读出，
    使另一区块读出的内容被悄悄改写。这里检出抢先配对的残片并清除其
    标记行（残片区间内的正文保留为自由文本），直到读出内容回到更新前。
    与 xuen.state._preserve_other_section 保持一致。"""
    other = "ARTIFACT" if name == "IDEA" else "IDEA"
    want = _first_section(original, other)
    if want is None:
        # 另一区块原本就不可读，没有需要保护的内容；若修复后变得可读，
        # 属于顺带修复，不应回退
        return text
    s, e = f"<!-- {other}:START -->", f"<!-- {other}:END -->"
    # 与 xuen.state._preserve_other_section 一致：按标记数限制轮数，
    # 固定 64 轮会静默放弃保护、改写另一区块。
    max_passes = min(text.count(s), 4096)
    if not max_passes:
        raise ValueError("状态文件另一区块已损坏，无法安全更新")
    for _ in range(max_passes):
        if _first_section(text, other) == want:
            return text
        shadow = _first_span(text, other)
        if shadow is None:
            raise ValueError("状态文件另一区块已损坏，无法安全更新")
        # 保护除抢先配对残片外的所有有效区块，只清除残片的标记行
        protected = [(a, b) for a, b in _spans(text) if (a, b) != shadow]
        # 真实区块也可能因交叉配对、当前不是「有效区块」；它的候选配对
        # 区间同样要保护，避免把真实区块的标记行一并清除
        # （与 xuen.state._preserve_other_section 保持一致）
        protected += [p for p in _paired_spans(text, other) if p != shadow]
        text = _strip_stray(text, protected, 0, s, e)
    raise ValueError("状态文件区块标记嵌套过深，无法安全更新")


@contextmanager
def _locked():
    """与 xuen.state.update_section_file 使用同一个 sidecar 锁，
    防止两个 agent/进程并发读-改-写时互相覆盖他人的更新。"""
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE + ".lock", "a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            if not lock.read(1):
                lock.write(b"\\0")
                lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def main() -> int:
    argv = [a for a in sys.argv[1:] if not a.startswith("-")]
    if not argv or argv[0].lower() in ("help", "h"):
        print(__doc__.strip())
        return 0
    cmd = argv[0].lower()
    if cmd == "show":
        try:
            # 与写入路径同一口径：非法 UTF-8 按替换符降级输出（U+FFFD），
            # 而不是 traceback——状态文件正因写盘事故损坏时，show 正是
            # 查看现状的通道，严格解码会让它当场崩溃
            with open(STATE_FILE, encoding="utf-8", errors="replace") as f:
                sys.stdout.write(f.read())
        except OSError as e:
            print(f"状态文件读取失败：{e}", file=sys.stderr)
            return 1
        return 0
    if cmd not in NAMES:
        print(f"未知区块 {cmd!r}，可用: idea / artifact / show", file=sys.stderr)
        return 2
    name = NAMES[cmd]
    try:
        # stdin 固定按 UTF-8 解码：sys.stdin.read() 在本地代码页控制台
        # （典型为中文 Windows 的 GBK）会无法接收 UTF-8 管道内容。
        # errors="replace" 保证坏输入也只是降级为替换符，而非整段 traceback。
        content = sys.stdin.buffer.read().decode("utf-8", "replace")
        with _locked():
            s, e = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
            if os.path.exists(STATE_FILE):
                try:
                    with open(STATE_FILE, encoding="utf-8", newline="") as f:
                        text = f.read()
                except UnicodeDecodeError:
                    # 与 xuen.state.update_section_file 保持一致：非法 UTF-8
                    # 时按替换符降级读取，本次写入顺带把坏字节修复成 U+FFFD，
                    # 而不是永远读不出文件、区块再也写不进去
                    with open(STATE_FILE, encoding="utf-8",
                              errors="replace", newline="") as f:
                        text = f.read()
            else:
                # 状态文件在运行过程中被删除时，与 xuen.state.update_section_file
                # 保持一致：从完整 scaffold 恢复，而不是只追加一个孤立区块
                text = SCAFFOLD
            original = text  # 更新前的文本（_preserve_other_section 比对用）
            # 与本区块 END 一样，任何独成一行的区块标记都会参与 _spans 配对：
            # 若作为内容原样写入，会被当成真实区块边界，导致相邻区块被截断
            # 甚至覆盖。行内提及不受影响；仅清除独占一行的标记。
            # 与 xuen.state.update_section_file 保持一致：剥掉标记行后首/尾行
            # 残留的空白/BOM 也要一并规整（get_section 读出时同样会剥掉），
            # 否则落盘内容与读取结果不一致
            cleaned = "\\n".join(
                line for line in re.split(
                    r"\\r\\n|\\r|\\n", content.strip(" \\t\\r\\n\\ufeff"))
                if not _SECTION_MARKER_RE.match(line)
            ).strip(" \\t\\n\\ufeff")
            first_nl = re.search(r"\\r\\n|\\r|\\n", original)
            nl = first_nl.group(0) if first_nl else "\\n"
            body = nl + cleaned.replace("\\n", nl) + nl
            # 区块定位须跳过落在其他有效区块区间内的同名标记字面量（那是该区块
            # 的合法内容），否则会替换到错误位置、破坏相邻区块
            spans = _spans(text)
            own = next(((a, b) for a, b in spans if text.startswith(s, a)), None)
            if own is not None:  # END 必须在 START 之后配对才算有效区块
                i_s, i_span_end = own
                # 区块外孤立残留标记要清除；但其他有效区块区间内的标记字面量
                # 是该区块的合法内容，必须原样保留。重复的同名区块不算「其他
                # 区块」：保护它的标记会让永远读不到/更新不到的死数据残留
                other = [(a, b) for a, b in spans if not text.startswith(s, a)]
                prefix = _strip_stray(text[:i_s], other, 0, s, e)
                suffix = _strip_stray(text[i_span_end:], other, i_span_end, s, e)
                candidate = prefix + s + body + e + suffix
                # 与 else 分支同理必须回读校验：其他有效区块内部「受保护」的
                # 同名孤立 START 会抢先与新写入的 END 交叉配对，导致刚写入的
                # 区块立即读不出来、且相邻区块一并失效。
                back = next(
                    (candidate[a + len(s): b - len(e)].strip("\\r\\n")
                     for a, b in _spans(candidate) if candidate.startswith(s, a)),
                    None,
                )
                if back is not None:
                    back = back.replace("\\r\\n", "\\n").replace("\\r", "\\n")
                if back != cleaned:
                    # 与模块实现一致：舍弃刚插入的区块（prefix/suffix 已按
                    # 原有有效区块清好），把新区块放到文件开头
                    candidate = (f"{s}{body}{e}{nl}{nl}"
                                 + (prefix + suffix).lstrip("\\r\\n"))
                text = candidate
            else:  # 标记缺失/错乱：清除该区块所有残留标记，再补一对干净的。
                # 与 if 分支同理：落在其他有效区块区间内的标记字面量是该区块的
                # 合法内容，必须原样保留，不能全局 replace 误删
                text = _strip_stray(text, spans, 0, s, e)
                block = s + body + e
                # 与模块实现一致：新区块插到另一区块的所有同名标记之前，
                # 避免另一区块内容里的孤立同名 START 抢走新区块的 END
                other = "ARTIFACT" if name == "IDEA" else "IDEA"
                anchor = next(
                    (m.start(1) for m in _SECTION_MARKER_RE.finditer(text)
                     if m.group(2) == other and m.group(3) == "START"),
                    None,
                )
                if anchor is not None:
                    line_start = max(text.rfind("\\n", 0, anchor),
                                     text.rfind("\\r", 0, anchor)) + 1
                    candidate = (text[:line_start] + block + nl + nl
                                 + text[line_start:])
                else:
                    candidate = text.rstrip("\\r\\n") + nl + nl + block + nl
                back = next(
                    (candidate[a + len(s): b - len(e)].strip("\\r\\n")
                     for a, b in _spans(candidate) if candidate.startswith(s, a)),
                    None,
                )
                if back is not None:
                    back = back.replace("\\r\\n", "\\n").replace("\\r", "\\n")
                if back != cleaned:
                    # 极端场景：其他有效区块内部「受保护」的同名孤立 START
                    # （本身无配对 END，是损坏残留）会抢先与新插入的 END
                    # 交叉配对。与模块实现一致：不再二次清除（交叉失效会
                    # 误删另一区块区间内的合法正文），直接把新区块放到
                    # 文件开头：START 在前必与自身 END 配对
                    candidate = f"{block}{nl}{nl}" + text.lstrip("\\r\\n")
                text = candidate
            # 与 xuen.state.update_section_file 一致：清除本区块标记后，
            # 另一类区块原先失效的残片可能重新配对并抢先被读出；写盘前
            # 校验另一区块读出的内容未被本次更新悄悄改写
            text = _preserve_other_section(original, text, name)
            tmp = STATE_FILE + f".{os.getpid()}.tmp"
            try:
                with open(tmp, "w", encoding="utf-8", newline="") as f:
                    f.write(text)
                os.replace(tmp, STATE_FILE)
            except BaseException:
                # 与 xuen.state.update_section_file 一致：除了写入/替换
                # 失败，被 Ctrl+C / SystemExit 中断时也要清理半成品临时
                # 文件，避免外部 agent 重复调用后在工作区堆积垃圾。
                # 临时名带 PID：并发实例（或残留文件）绝不互踩同一个 .tmp
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                raise
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"状态文件写入失败：{exc}", file=sys.stderr)
        return 1
    print(f"[write_section] 已覆盖 {cmd} 区（{len(content)} 字符）", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def write_helper_script(workspace: Path, state_path: Path) -> Path:
    helper = workspace / HELPER_NAME
    # 用 repr() 生成路径字面量：r-string 拼接在路径含连续双引号 /
    # 换行（POSIX 合法）时会生成语法损坏的脚本，repr() 总能安全转义
    state_abs = os.path.abspath(str(state_path))
    content = (
        HELPER_TEMPLATE
        .replace("__SCAFFOLD__", repr(scaffold("")))
        .replace("__STATE_FILE__", repr(state_abs))
        .replace("__SECTION_MARKER_PATTERN__",
                 repr(section_marker_pattern_string()))
    )
    # 原子替换：写入途中被 kill 时不会留下语法损坏的半成品脚本，
    # 否则外部 agent 执行 write_section.py 会直接 SyntaxError
    atomic_write_text(helper, content)
    return helper
