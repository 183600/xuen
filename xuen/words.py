"""领域词库：由外部 agent 生成、解析、持久化、随机抽样。

抽样只使用 random.sample，不调用任何 LLM。
"""
from __future__ import annotations

import os
import random
import re
from pathlib import Path
from typing import Callable, List, Optional

from .atomic_io import atomic_write_text
from .ui import ui

_CJK_NUMERALS = "一二三四五六七八九十百千万亿零〇两"
_NUMERAL_MARKS = "①-⑳⓪⑴-⒇⒈-⒛㈠-㈩㊀-㊉"
_BULLET = re.compile(
    r"^(?:\d+\s*[\.\．](?!\d)\s*"
    r"|\d+\s*[、）)]\s*"
    r"|（\d+）\s*"
    r"|\(\d+\)\s*"
    r"|\[\d+\]\s*"
    r"|[-*•·](?!\d)\s*"
    r"|[" + _CJK_NUMERALS + r"]+\s*[、）)]\s*"
    r"|（[" + _CJK_NUMERALS + r"]+）\s*"
    r"|[" + _NUMERAL_MARKS + r"]\s*)"
)
_EDGE_CHARS = "`*_^~'\"“”‘’「」『』《》〈〉【】〔〕〖〗.、 \ufeff"


def _is_dot_term(w: str) -> bool:
    """词首的点是否是术语本身的一部分（如 ".NET" / ".env" / ".gitignore"）。

    点通常只是列表/装饰残留（".**词**"、".「术语」"、"." * N），必须剥掉；
    但点后紧跟 ASCII 字母/下划线时它是域名、文件名、框架名的语义前缀。
    只认字母/下划线：".5" 仍是残片（点后是数字），继续按非词拒绝。
    """
    return (len(w) > 1 and w[0] == '.'
            and w[1].isascii() and (w[1].isalpha() or w[1] == '_'))


def _strip_leading_edges(w: str) -> str:
    """逐个剥词首边缘字符，但保留语义前导点（见 _is_dot_term）。

    不能直接用 lstrip(_EDGE_CHARS)：它会把 "..NET" 的点一起吃掉；
    逐个剥离能在剥到 ".NET" 时停下。
    """
    while w and w[0] in _EDGE_CHARS:
        if _is_dot_term(w):
            break
        w = w[1:]
    return w


_EMPHASIS_PAIR = re.compile(r"^([*~`]{1,3})(?=\S)(.+?)\1")
_UNDERSCORE_PAIR = re.compile(r"^(_+)(?=\S)(.+?)\1(?=$|[^\w])")
_UNDERSCORE_CLOSE = re.compile(r"_(?=$|[^\w])")
_QUOTE_PAIRS = (
    ('"', '"'), ("'", "'"), ("“", "”"), ("‘", "’"), ("「", "」"),
    ("『", "』"), ("《", "》"), ("〈", "〉"), ("【", "】"), ("〔", "〕"),
    ("〖", "〗"),
)
_ANY_EMPHASIS_PAIR = re.compile(r"(?<![*~`])([*~`]{1,3})(?=\S)(.+?)\1(?![*~`])")


def _quote_pair_re(open_ch: str, close_ch: str) -> "re.Pattern":
    content = (r"(\S(?:[^" + re.escape(close_ch) + r"]*[^\s"
               + re.escape(close_ch) + r"])?)")
    return re.compile(re.escape(open_ch) + content + re.escape(close_ch))


_QUOTE_PAIR_RES = tuple(
    (open_ch, close_ch, _quote_pair_re(open_ch, close_ch))
    for open_ch, close_ch in _QUOTE_PAIRS
)
_EMPHASIS_CHARS = frozenset("*~`")
_ASCII_WORD_CHAR = re.compile(r"[0-9A-Za-z]")
_WORD_CHAR = re.compile(r"\w")
_PAIR_OPENERS = frozenset("*~`_" + "".join(open_ch for open_ch, _ in _QUOTE_PAIRS))
_PAIR_PARTICIPANTS = frozenset(
    "*~`_" + "".join(close_ch for _, close_ch in _QUOTE_PAIRS)
)


def _emph_repl(m: "re.Match") -> str:
    if (m.group(1) == "*" and m.start() > 0
            and _WORD_CHAR.match(m.string[m.start() - 1])):
        return m.group(0)
    return m.group(2)


def _quote_repl(m: "re.Match", open_ch: str) -> str:
    if (open_ch in "\"'" and m.start() > 0
            and _ASCII_WORD_CHAR.match(m.string[m.start() - 1])):
        return m.group(0)
    return m.group(1)


def _strip_pairs(w: str) -> str:
    """剥掉词中任意位置完整成对的装饰符（循环到不动点）。"""
    changed = True
    while changed:
        before = w
        if not _EMPHASIS_CHARS.isdisjoint(w):
            w = _ANY_EMPHASIS_PAIR.sub(_emph_repl, w)
        for open_ch, close_ch, rx in _QUOTE_PAIR_RES:
            if open_ch not in w or close_ch not in w:
                continue
            w = rx.sub(lambda m, _open=open_ch: _quote_repl(m, _open), w)
        changed = w != before
    return w


def _unwrap_pair(w: str) -> str:
    """Strip paired decoration markers from a word.

    Process priority:
      1. Strip leading emphasis pair (``*``/``~``/`````...``*``/``~``/`````),
         if the character before the opening marker is a word character, keep the
         original (don't strip emphasis that merges with preceding word).
      2. Strip leading underscore pair (``_``...``_``) if a closing underscore
         exists somewhere in the word.
      3. Strip leading quote pair (``"``...``"``, ``'``...``'``, ````...````,
         ``「...」``, ``『...』``, ``《...》``, ``【...】``, ``〔...〕``, ``〖...〗``).
         If the first character after the closing quote is alphanumeric or ``_``,
         do NOT strip (the quote is part of the term).
      4. If none of the above matched, strip all inner decoration pairs
         repeatedly via ``_strip_pairs`` until no more changes occur.  If the
         result is the same as the input, return the input unchanged (this
         handles cases where decoration symbols are embedded in the term itself,
         e.g. ``*args``, ``C*代数``, ``_private_var``).

    The loop always strictly shortens the word, so convergence is guaranteed.

    Args:
        w: The word string to strip decorations from.

    Returns:
        The word with decoration markers removed, or the original word if no
        decoration pair could be identified and stripped.
    """
    while True:
        m = _EMPHASIS_PAIR.match(w)
        if m:
            w = (m.group(2) + w[m.end():]).strip()
            continue
        m = None
        if w.startswith('_') and _UNDERSCORE_CLOSE.search(w):
            m = _UNDERSCORE_PAIR.match(w)
        if m:
            w = (m.group(2) + w[m.end():]).strip()
            continue
        for open_ch, close_ch in _QUOTE_PAIRS:
            if not w.startswith(open_ch):
                continue
            rest = w[len(open_ch):]
            if not rest or rest[0].isspace():
                continue
            end = rest.find(close_ch)
            if end < 0:
                continue
            tail = rest[end + len(close_ch):]
            if tail[:1].isalnum() or tail.startswith('_'):
                continue
            w = (rest[:end] + tail).strip()
            break
        else:
            stripped = _strip_pairs(w)
            if stripped == w:
                return w
            w = stripped


_PURE_NUMBER = re.compile(r"^[+-]?\d+(?:[.．]\d+)?$")
_CJK_INDEX = re.compile("^[" + _CJK_NUMERALS + "]+$")


def _is_plain_index(t: str) -> bool:
    """词段是否只是整数/汉字数字序号（小数除外）。

    "_PURE_NUMBER" 也会匹配 "3.14" / "2.5"：混在术语列表里的真实小数
    术语不能被当序号丢弃（"卷积、3.14、池化" -> "卷积、池化"），
    "3.14、2.718" 这类纯小数列表同样是真实术语列表，不能被整行丢弃
    规则误伤。因此段级与整行判定统一排除含小数点的值。
    """
    t = t.strip()
    if not t:
        return False
    if _CJK_INDEX.match(t):
        return True
    return bool(_PURE_NUMBER.match(t)) and "." not in t and "．" not in t


_HAS_WORD_CHAR = re.compile(r"[^\W_]", re.UNICODE)
_SEGMENT_SEP = re.compile(r"([、,，;；])")

def _strip_head_decorations(text: str) -> str:
    """单次剥掉词首的成对装饰与列表符号：先解包装饰，再剥序号。

    两步顺序不能反：_BULLET 的列表符会先吃掉装饰头的一个 "*"
    （"**词**" -> "*词**"），使收尾符失去配对而残留。
    """
    text = _unwrap_pair(text)
    return _unwrap_pair(_BULLET.sub("", text).strip())


def _clean_segment_head(core: str) -> str:
    """反复剥掉词段开头的装饰与序号，直到不再变化。

    同一顺序会被 _clean_once 复用（见 _strip_head_decorations）：先按
    成对装饰剥（"**词**" -> "词"），再剥序号（"2. **词**" -> "**词**"
    -> "词"），因此两种清洗入口得到一致结果。
    """
    while True:
        nxt = _strip_head_decorations(core)
        if nxt == core:
            return core
        core = nxt


def _is_list_index_sep(parts: List[str], i: int) -> bool:
    """序号段（parts[i]，纯数字或汉字数字）的相邻分隔符是否把它标记为列表序号。

    "1、卷积" 的中文顿号与 "1, 卷积" 的 ", "（分隔符后跟空白）是列表
    排版；而 "1,2-丙二醇"、"2,4-D" 里紧贴数字的 ASCII 逗号/分号是术语
    内部的连接符——列表序号极少这样写（常见写法 "1. " / "1) " / "1、"
    已由 _BULLET 与顿号规则处理），按序号丢弃会把术语悄悄截成另一个词。
    """
    if i + 1 < len(parts):
        sep, after = (parts[i + 1], parts[i + 2])
    else:
        sep, after = (parts[i - 1], parts[i])
    if sep in "、；，":
        return True
    return sep in ",;" and after[:1].isspace()


def _unwrap_segments(w: str) -> str:
    """对分隔符分开的每一段分别剥词头装饰/序号并清理两端。"""
    parts = _SEGMENT_SEP.split(w)
    cleaned = []
    for i in range(0, len(parts), 2):
        part = parts[i]
        core = part.strip()
        if not core:
            cleaned.append(part)
            continue
        lead = part[:len(part) - len(part.lstrip())]
        trail = part[len(part.rstrip()):]
        core = _clean_segment_head(core)
        while core and core[0] in _EDGE_CHARS:
            if _is_dot_term(core):
                break
            core = _clean_segment_head(core[1:])
        core = core.rstrip(_EDGE_CHARS).strip()
        cleaned.append(lead + core + trail)
    is_index = [_is_plain_index(t) for t in cleaned]
    has_word = any(t.strip() and not idx
                   for t, idx in zip(cleaned, is_index))
    index_only = all(idx for t, idx in zip(cleaned, is_index) if t.strip())
    list_format = all(
        _is_list_index_sep(parts, i)
        for i in range(0, len(parts), 2)
        if cleaned[i // 2].strip()
    )
    if not has_word and index_only and list_format:
        return ""
    out = []
    i = 0
    while i < len(parts):
        t = cleaned[i // 2]
        if i % 2 == 0 and has_word and is_index[i // 2]:
            if not _is_list_index_sep(parts, i):
                out.append(t)
                i += 1
                continue
            if i + 1 < len(parts):
                i += 2
            else:
                if out:
                    out.pop()
                i += 1
            continue
        out.append(t if i % 2 == 0 else parts[i])
        i += 1
    return "".join(out)


def _is_invalid_word(w: str) -> bool:
    """Check whether a word is invalid: empty, too long, or clearly not a term.

    A word is considered invalid if any of the following holds:
      - Empty string.
      - Length exceeds 60 characters.
      - Starts with a title/sign marker: ``#``, ``>``, ``|``, ``=``.
      - Consists entirely of plain integer/Han numeral (e.g. ``123``, ``一二三``)
        as determined by ``_is_plain_index``.
      - Contains no word-character (``[^\W_]``), meaning no alphanumeric or
        underscore characters -- effectively no substantive text.

    Args:
        w: The word candidate to check.

    Returns:
        ``True`` if the word is invalid, ``False`` otherwise.
    """
    return (
        not w or len(w) > 60
        or w.startswith(("#", ">", "|", "="))
        or _is_plain_index(w)
        or _HAS_WORD_CHAR.search(w) is None
    )


def _clean_once(line: str) -> str | None:
    """Clean a word by stripping edge decorations and numbering.

    Steps (each applied iteratively until fixed point):
      1. Strip head decorations (emphasis pairs, quote pairs, bullet markers).
      2. Strip leading edge characters (``_EDGE_CHARS``), preserving a leading
         ``.`` that is a term prefix (e.g. ``.NET``, ``.env``) per ``_is_dot_term``.
      3. If the remainder contains no opening/closing decoration participants,
         strip a single layer of leading edge chars and stop.
      4. Otherwise unwrap a full decoration pair (emphasis or quotes) from
         any position and repeat from step 1.
      5. Unwrap segment-internal decorations (bullet numbers) recursively.
      6. Strip trailing edge characters and whitespace.
      7. Validate the result: reject if empty, >60 chars, plain index, has no
         word-char, contains ``://`` or ``：//``.
      8. Collapse colon-separated head (e.g. ``"prefix:definition"`` →
         ``"definition"``), keeping only the head if it is non-empty and ≤30
         chars; otherwise reject.
      9. Strip trailing CJK punctuation and whitespace.
     10. Final edge/leading-char strip and validation.

    Each full iteration strictly shortens the word; therefore the loop
    converges.

    Args:
        line: A raw line from the word list file.

    Returns:
        The cleaned word, or ``None`` if the word is invalid.
    """
    w = _strip_head_decorations(line.strip())
    while w and w[0] in _EDGE_CHARS:
        if _is_dot_term(w):
            break
        rest = w[1:]
        if _PAIR_OPENERS.isdisjoint(rest) or _PAIR_PARTICIPANTS.isdisjoint(rest):
            w = _strip_leading_edges(w)
            break
        w = _unwrap_pair(rest)
    w = _unwrap_segments(w)
    w = w.rstrip(_EDGE_CHARS).strip()
    if _is_invalid_word(w):
        return None
    if "://" in w or "：//" in w:
        return None
    while "：" in w or ":" in w:
        for sep in ("：", ":"):
            if sep in w:
                head, _, _ = w.partition(sep)
                head = head.strip()
                if not head or len(head) > 30:
                    continue
                w = head
                break
        else:
            return None
    w = w.rstrip(".。,，;；!！?？ ")
    w = _strip_leading_edges(w).rstrip(_EDGE_CHARS).strip()
    if _is_invalid_word(w):
        return None
    return w


_MAX_CLEAN_LEN = 256
_LINE_SPLIT = re.compile(r"\r\n|\r|\n")


def _clean_line(line: str) -> Optional[str]:
    """Clean a line to a fixed point by repeatedly stripping edge characters.

    Single-pass cleaning may miss edge cases (e.g. circled numbers that are
    only revealed after quote stripping), causing word-list drift between
    save and load rounds.  Each effective cleaning strictly shortens the word,
    so the loop must converge.

    Args:
        line: A raw line from the word list file.

    Returns:
        The cleaned word, or ``None`` if the word is invalid (empty, too long,
        or fails validation checks).
    """
    if len(line) > _MAX_CLEAN_LEN:
        return None
    w = line
    for _ in range(64):
        nxt = _clean_once(w)
        if nxt is None:
            return None
        if nxt == w:
            return w
        w = nxt
    return w


def parse_word_lines(text: str) -> List[str]:
    """Parse a text block into a deduplicated word list.

    Splits the input on line boundaries, cleans each line via ``_clean_line``,
    and collects unique words (case-insensitive dedup using ``str.casefold``).

    Args:
        text: Raw text potentially containing word-list content (one word per
            line, possibly with numbering, decorations, or bullet markers).

    Returns:
        A list of unique cleaned words, in the order of first appearance.
    """
    out: List[str] = []
    seen = set()
    for line in _LINE_SPLIT.split(text):
        word = _clean_line(line)
        if not word:
            continue
        key = word.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(word)
    return out


def load_words(path: Path) -> List[str]:
    """读取磁盘词库并清洗去重；文件不存在时返回空列表。"""
    if not path.exists():
        return []
    return parse_word_lines(path.read_text(encoding="utf-8-sig"))


def save_words(path: Path, wlist: List[str]) -> None:
    """原子保存词库（每行一个词），写入前先建好父目录。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(path, "\n".join(wlist) + "\n")


def sample_words(wlist: List[str], n: int) -> List[str]:
    """纯随机抽样，不调用 LLM。"""
    if n <= 0 or not wlist:
        return []
    return random.sample(wlist, min(n, len(wlist)))


def generate_words_shell(
    shell_agent,
    task: str,
    count: int,
    batch: int,
    info: Callable[[str], None] = ui.info,
    warn: Callable[[str], None] = ui.warn,
    stop: Optional[Callable[[], bool]] = None,
) -> List[str]:
    """通过外部 agent（如 opencode）分批生成领域词库。

    每次调用 agent 会请求一批术语，通过 ``parse_word_lines`` 清洗去重后累积。
    ``stop`` 为可选的停止回调（如 TUI 按 q），当前批次的 agent 被外部 kill
    后，如未检查停止标志循环仍会为剩余批次继续拉起新 agent 进程。

    Args:
        shell_agent：已配好的 ShellAgent 实例，用于运行 agent 命令。
        task：研究任务描述，会在提示词中告知 agent 研究方向。
        count：目标词库规模（正整数）；生成时的目标词数。
        batch：每批向外部 agent 请求的词数。
        info：日志回调，用于报告生成进度。
        warn：警告回调，用于报告生成问题（如词表不再增长）。
        stop：可选的停止标志回调。轮次中途被中断时若返回 ``True``，
            将提前终止生成循环。

    Returns:
        提取好的词列表，长度不超过 ``count``。若生成失败返回空列表。
    """
    word_list: List[str] = []
    seen = set()
    max_batches = max(2, count // max(batch, 1) + 3)
    for batch_no in range(max_batches):
        if len(word_list) >= count:
            break
        if stop is not None and stop():
            info("收到停止请求，中断词库生成")
            break
        request_count = min(batch, count - len(word_list) + 20)
        info(f"通过外部 agent 生成词库 {len(word_list)}/{count}"
             f"（第 {batch_no + 1} 批）")
        prompt = (
            f"请为研究方向「{task}」列出 {request_count} 个紧密相关的术语/关键词。\n"
            "要求：每行一个词；不要编号、不要解释、不要输出任何多余内容；"
            "只输出词表本身。"
        )
        out = shell_agent.run(prompt) or ""
        if (getattr(shell_agent, "timed_out", False)
                or getattr(shell_agent, "returncode", 0)):
            if stop is not None and stop():
                break
            warn("词库生成批次执行失败（超时或非零退出），停止生成")
            break
        added = 0
        for word in parse_word_lines(out):
            key = word.casefold()
            if key not in seen:
                seen.add(key)
                word_list.append(word)
                added += 1
        if added == 0:
            warn("词表不再增长，提前结束收集")
            break
    return word_list[:count]
