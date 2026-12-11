from collections import Counter
import logging
import re


logger = logging.getLogger(__name__)
_HYPHENATED_LINE = re.compile(r"(\w)-\n(\w)")
_MULTIPLE_SPACES = re.compile(r"[ \t]+")
_MULTIPLE_NEWLINES = re.compile(r"\n{3,}")
_QUOTE_DASH_TRANSLATION = str.maketrans(
    {
        "“": '"',
        "”": '"',
        "„": '"',
        "«": '"',
        "»": '"',
        "‘": "'",
        "’": "'",
        "‚": "'",
        "–": "-",
        "—": "-",
        "−": "-",
    }
)


def _normalize_page(text: str) -> str:
    text = text.translate(_QUOTE_DASH_TRANSLATION).replace("\r\n", "\n").replace("\r", "\n")
    text = _HYPHENATED_LINE.sub(r"\1\2", text)
    lines = []
    for line in text.splitlines():
        line = _MULTIPLE_SPACES.sub(" ", line).strip()
        if len(line) >= 3:
            lines.append(line)
    return _MULTIPLE_NEWLINES.sub("\n\n", "\n".join(lines)).strip()


def clean_pages(pages: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    normalized_pages = [_normalize_page(page) for page in pages]
    if len(normalized_pages) > 1:
        line_pages = [
            {line for line in page.splitlines() if line}
            for page in normalized_pages
        ]
        counts = Counter(line for lines in line_pages for line in lines)
        repeated = {
            line
            for line, count in counts.items()
            if count / len(normalized_pages) > 0.6
        }
        if repeated:
            normalized_pages = [
                "\n".join(line for line in page.splitlines() if line not in repeated)
                for page in normalized_pages
            ]
    return tuple(normalized_pages)


def clean_text(text: str, pages: tuple[str, ...] | list[str] | None = None) -> str:
    normalized_pages = clean_pages(pages if pages is not None else [text])
    cleaned = "\n\n".join(page for page in normalized_pages if page)
    original_length = len(text)
    if original_length and (original_length - len(cleaned)) / original_length > 0.15:
        logger.warning(
            "Text cleaning removed %.1f%% of extracted characters",
            (original_length - len(cleaned)) / original_length * 100,
        )
    return cleaned.strip()
