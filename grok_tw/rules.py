"""The deterministic pass: Taiwan wording, full width punctuation, no fillers.

The rules protect quoted speech, URLs, inline code and proper nouns, so a
term is only replaced when the writer really used the word.
"""
from __future__ import annotations

import re

from .terms import CONNECTIVES, DISCUSSION_MARKERS, FILLERS, PROTECTED_TERMS, TERM_MAP

# Spans that are never touched: fenced code, inline code, links, quoted
# speech and book titles.
PROTECT_RE = re.compile(
    r"(```.*?```|`[^`\n]+`|https?://\S+|「[^」]*」|『[^』]*』|《[^》]*》"
    r"|“[^”]*”|\"[^\"\n]{2,}\")",
    re.S,
)

HALFWIDTH_TO_FULLWIDTH = {
    ",": "，",
    ":": "：",
    ";": "；",
    "!": "！",
    "?": "？",
    "(": "（",
    ")": "）",
}

CJK_RANGES = (
    (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF),
    (0x3000, 0x303F), (0xFF00, 0xFFEF),
)

# Longest first, so "短視頻" is handled before "視頻".
_ORDERED_TERMS = sorted(TERM_MAP.items(), key=lambda item: -len(item[0]))
_PROTECTED_NAMES = sorted(PROTECTED_TERMS, key=len, reverse=True)

_PLACEHOLDER = "\x00{}\x00"


def is_cjk(char: str) -> bool:
    if not char:
        return False
    code = ord(char)
    for low, high in CJK_RANGES:
        if low <= code <= high:
            return True
    return False


def _segments(text: str):
    """Split the text into (is_protected, chunk) pairs."""
    parts = PROTECT_RE.split(text or "")
    out = []
    for index, part in enumerate(parts):
        if not part:
            continue
        out.append((index % 2 == 1, part))
    return out


def _replace_in_segment(segment: str) -> str:
    """Apply the term table to one unprotected segment."""
    names: dict[str, str] = {}

    def hide(match):
        key = match.group(0)
        names[key] = _PLACEHOLDER.format(len(names))
        return names[key]

    if _PROTECTED_NAMES:
        segment = re.sub("|".join(re.escape(name) for name in _PROTECTED_NAMES),
                         hide, segment)

    def swap(match):
        source = match.group(0)
        replacement = TERM_MAP[source]
        tail = segment[match.end():match.end() + 6]
        if any(marker in tail for marker in DISCUSSION_MARKERS):
            return source
        return replacement

    for source, _ in _ORDERED_TERMS:
        if source in segment:
            segment = re.sub(re.escape(source), swap, segment)

    for key, token in names.items():
        segment = segment.replace(token, key)
    return segment


def localize_terms(text: str) -> str:
    """Replace mainland wording with Taiwan wording."""
    out = []
    for protected, part in _segments(text or ""):
        out.append(part if protected else _replace_in_segment(part))
    return "".join(out)


def fix_punctuation(text: str) -> str:
    """Use full width punctuation inside Chinese sentences."""
    out = []
    for protected, part in _segments(text or ""):
        if protected:
            out.append(part)
            continue
        chars = list(part)
        built: list[str] = []
        index = 0
        while index < len(chars):
            char = chars[index]
            if char not in HALFWIDTH_TO_FULLWIDTH:
                built.append(char)
                index += 1
                continue
            before = chars[index - 1] if index > 0 else ""
            after = chars[index + 1] if index + 1 < len(chars) else ""
            thousands = char == "," and before.isdigit() and after.isdigit()
            if thousands or not (is_cjk(before) or is_cjk(after)):
                built.append(char)
                index += 1
                continue
            built.append(HALFWIDTH_TO_FULLWIDTH[char])
            index += 1
            # A full width mark already carries the space, drop the old one.
            if index < len(chars) and chars[index] == " ":
                index += 1
        out.append("".join(built))
    return "".join(out)


def strip_fillers(text: str) -> str:
    """Drop empty phrases and paragraph padding."""
    out = []
    for protected, part in _segments(text or ""):
        if protected:
            out.append(part)
            continue
        for filler in FILLERS:
            part = re.sub(re.escape(filler) + r"[，,、：:；;]?\s*", "", part)
        for connective in CONNECTIVES:
            part = re.sub(r"(?m)^" + re.escape(connective) + r"[，,、]?\s*",
                          "", part)
        out.append(part)
    return "".join(out)


def rewrite_offline(text: str) -> str:
    """Run the whole deterministic pass."""
    result = strip_fillers(text or "")
    result = localize_terms(result)
    result = fix_punctuation(result)
    return result


def changes(text: str) -> list[str]:
    """A short list of what the offline pass did, for the CLI output."""
    notes: list[str] = []
    source = text or ""
    for bad, good in _ORDERED_TERMS:
        if bad in source:
            notes.append("%s -> %s" % (bad, good))
    for filler in FILLERS:
        if filler in source:
            notes.append("removed filler: %s" % filler)
    return notes
