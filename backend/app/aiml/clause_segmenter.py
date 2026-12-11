from bisect import bisect_right
import re


_HEADING_RE = re.compile(
    r"(?mi)^(?P<heading>\s*(?:(?:section|article|clause|exhibit|appendix)\s*)?"
    r"(?:\d{1,3}(?:\.\d+){0,3}|\([a-z]\))(?:\s*[.)]?)?\s+"
    r"(?P<title>.{0,80}?))$"
)
_PARAGRAPH_BREAK = re.compile(r"(?m)(?:\n\s*){2,}")


def snippet(text: str) -> str:
    return text[:120]


def _page_number(position: int, page_starts: list[int] | tuple[int, ...] | None) -> int | None:
    if not page_starts:
        return None
    return bisect_right(page_starts, position)


def segment_clauses(
    text: str,
    min_length: int = 25,
    page_starts: list[int] | tuple[int, ...] | None = None,
) -> list[dict]:
    headings = list(_HEADING_RE.finditer(text))
    sections: list[tuple[str | None, str, int]] = []
    if headings:
        for index, match in enumerate(headings):
            start = match.end()
            end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
            sections.append((match.group("title").strip(), text[start:end], start))
    else:
        boundaries = [0]
        boundaries.extend(match.end() for match in _PARAGRAPH_BREAK.finditer(text))
        ends = [match.start() for match in _PARAGRAPH_BREAK.finditer(text)] + [len(text)]
        sections = [
            (None, text[start:end], start)
            for start, end in zip(boundaries, ends)
        ]

    clauses = []
    for heading, body, start in sections:
        clause_text = body.strip()
        if len(clause_text) < min_length:
            continue
        clauses.append(
            {
                "clause_id": f"clause_{len(clauses) + 1:03d}",
                "clause_number": str(len(clauses) + 1),
                "heading": heading,
                "text": clause_text,
                "page_number": _page_number(start, page_starts),
            }
        )
    return clauses
