"""Shared utilities for section parsing, used by both state.py and write_section.py.

This module provides the core logic for parsing and updating research.md section
blocks (IDEA/ARTIFACT). The same logic is needed in:
- state.py: main module for runtime state management
- write_section.py: standalone helper script for external agents

Both implementations stay in sync by sharing this module's functions.
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from .section_markers import (
    SECTION_ARTIFACT,
    SECTION_IDEA,
    end_marker,
    section_marker_pattern,
    start_marker,
)


def _collect_marks(text: str) -> List[Tuple[int, int, str, bool]]:
    """按出现顺序收集全部区块标记：``(起点, 终点, 名称, 是否 START)``。"""
    marks = [
        (m.start(1), m.end(1), m.group(2), m.group(3) == "START")
        for m in section_marker_pattern().finditer(text)
    ]
    marks.sort(key=lambda m: m[0])
    return marks


def _pair_marks(
    marks: List[Tuple[int, int, str, bool]],
    name: Optional[str] = None,
) -> List[Tuple[str, int, int]]:
    """每个 START 与其后第一个同名 END 配对；*name* 限定区块名。

    只做「向后找第一个同名 END」的粗配对，不区分真区块与内容字面量：
    嵌套/交叉候选的剔除由调用方（_drop_contained_starts 等）完成。
    """
    paired = []
    for pos, _, nm, is_start in marks:
        if not is_start or (name is not None and nm != name):
            continue
        match = next(
            (m for m in marks if m[0] > pos and m[2] == nm and not m[3]),
            None,
        )
        if match is not None:
            paired.append((nm, pos, match[1]))
    return paired


def compute_spans(text: str) -> List[Tuple[int, int]]:
    """All valid block intervals (END after START, no nesting).

    A block must not completely contain another block: if the real END is
    deleted and the adjacent block's content happens to contain the same name's
    END marker, a position-based pairing would delete the neighbour along
    with the outer block. Hence candidates are collected first, then candidates
    that completely contain another candidate are pruned.

    Returns a sorted list of ``(start, end)`` intervals, each representing a
    valid ``IDEA`` or ``ARTIFACT`` block whose END follows its START and which
    is not fully contained by another valid block.
    """
    candidates = _drop_contained_starts(_pair_marks(_collect_marks(text)))
    invalid = set()
    for i, candidate in enumerate(candidates):
        for j, other in enumerate(candidates):
            if candidate[0] == other[0]:
                continue
            if candidate[1] < other[1] and other[2] <= candidate[2]:
                inner_elsewhere = any(
                    prior != other and prior[0] == other[0]
                    and (prior[2] <= candidate[1] or prior[1] >= candidate[2])
                    for prior in candidates
                )
                invalid.add(j if inner_elsewhere else i)
    return sorted((a, b) for i, (_, a, b) in enumerate(candidates) if i not in invalid)


def _drop_contained_starts(candidates: List[Tuple]) -> List[Tuple]:
    """Remove candidates that are fully contained by another START/END pair.

    When two START markers of the same name appear between each other, the
    inner one is just content literal, not a nested block. Keeping it would
    cause the same span to be identified as a candidate twice.
    """
    return [
        candidate
        for candidate in candidates
        if not any(
            other != candidate
            and other[0] == candidate[0]
            and other[1] < candidate[1] < other[2]
            for other in candidates
        )
    ]


def compute_paired_spans(text: str, name: str) -> List[Tuple[int, int]]:
    """Candidate interval pairs for a given section name (START matched with its first following END).

    Same pairing rule as compute_spans (including duplicate START filtering), but without cross-block
    pruning: a real block may temporarily be inactive because it crosses with another block, and
    _preserve_other_section still needs to protect its marker rows.
    """
    candidates = _pair_marks(_collect_marks(text), name)
    candidates = [
        candidate for candidate in candidates
        if not any(other != candidate and other[1] < candidate[1] < other[2]
                   for other in candidates)
    ]
    return [(a, b) for _, a, b in candidates]


def first_span(text: str, name: str) -> Optional[Tuple[int, int]]:
    """Return the ``(start, end)`` interval of the first valid ``<name>`` block.

    Scans spans and returns the first interval whose START marker matches *name*.
    If no block of that name exists, returns ``None``.
    """
    marker = f"<!-- {name}:START -->"
    for a, b in compute_spans(text):
        if text.startswith(marker, a):
            return (a, b)
    return None


def first_section(text: str, name: str) -> Optional[str]:
    """Content of the first valid ``<name>`` block; returns ``None`` if absent.

    Distinguishes ``None`` (block missing or malformed) from ``""`` (block
    present but empty), because get_section returns ``""`` for the former,
    while _strip_stray_markers needs to know whether the block was originally readable.
    """
    span = first_span(text, name)
    if span is None:
        return None
    a, b = span
    s, e = start_marker(name), end_marker(name)
    content = text[a + len(s) : b - len(e)]
    content = normalize_newlines(content)
    return content.strip(" \t\n\ufeff")


def normalize_newlines(text: str) -> str:
    """Normalize line endings to ``\\n`` (LF).

    Replaces ``\\r\\n`` and bare ``\\r`` with ``\\n`` so that content
    comparisons are not affected by platform-specific line endings.
    """
    return text.replace("\r\n", "\n").replace("\r", "\n")


def sanitize_section_content(content: str) -> str:
    """Normalize section content before writing to update_section_file.

    Strips any lines that are standalone section markers, as they would become
    valid block boundaries after write and cause adjacent blocks to be truncated
    or overwritten. Leading/trailing whitespace and BOM are stripped from
    each line to match get_section/_first_section behavior.
    """
    return "\n".join(
        line
        for line in re.split(r"\r\n|\r|\n", content.strip(" \t\r\n\ufeff"))
        if not section_marker_pattern().match(line)
    ).strip(" \t\n\ufeff")


def strip_stray_markers(
    segment: str, spans: List[Tuple[int, int]], seg_start: int, s: str, e: str
) -> str:
    """Remove from segment any marker literals that do not fall within any valid block interval.

    Marker literals falling within other valid block intervals are legitimate
    content for this block and must be preserved. Otherwise updating one block
    would silently delete another block's markers.

    Only matches markers for the block being updated (s/e provided), not
    free-text markers for other block types.
    """
    own_marker = re.compile(r"[ \t\ufeff]*(?:" + re.escape(s) + "|" + re.escape(e) + r")[ \t\ufeff]*")

    def clean(seg: str) -> str:
        parts = re.split(r"(\r\n|\r|\n)", seg)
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
        if final_removed_without_ending and cleaned.endswith(("\r\n", "\r", "\n")):
            cleaned = cleaned[:-2] if cleaned.endswith("\r\n") else cleaned[:-1]
        return cleaned

    out = []
    pos = 0
    for a, b in sorted(spans):
        lo = max(a - seg_start, 0)
        hi = min(b - seg_start, len(segment))
        if lo > pos:
            out.append(clean(segment[pos : lo]))
        if hi > max(pos, lo):
            out.append(segment[max(pos, lo) : hi])
        pos = max(pos, hi)
    if pos < len(segment):
        out.append(clean(segment[pos :]))
    return "".join(out)


def preserve_other_section(original: str, text: str, name: str) -> str:
    """Ensure the other section's content remains consistent with the original.

    Updating one block only clears its own marker rows; stray fragments of the
    other section that become valid due to cross-pairing with this block's
    markers may re-pair and read out first, silently modifying the other
    section's content. Here we find and clear those stray fragments' markers
    (preserving their content as free text) until the other section's
    readable content returns to pre-update state.
    """
    other = SECTION_ARTIFACT if name == SECTION_IDEA else SECTION_IDEA
    want = first_section(original, other)
    if want is None:
        return text
    s, e = start_marker(other), end_marker(other)
    max_passes = min(text.count(s), 4096)
    if not max_passes:
        raise ValueError("状态文件另一区块已损坏，无法安全更新")
    for _ in range(max_passes):
        if first_section(text, other) == want:
            return text
        shadow = first_span(text, other)
        if shadow is None:
            raise ValueError("状态文件另一区块已损坏，无法安全更新")
        protected = [(a, b) for a, b in compute_spans(text) if (a, b) != shadow]
        protected += [p for p in compute_paired_spans(text, other) if p != shadow]
        text = strip_stray_markers(text, protected, 0, s, e)
    raise ValueError("状态文件区块标记嵌套过深，无法安全更新")