from dataclasses import dataclass

try:
    from docx import Document
except ImportError:
    Document = None

from app.aiml.pdf_extract import PipelineError


@dataclass(frozen=True)
class ExtractedDOCX:
    text: str
    pages: tuple[str, ...]
    page_count: int


def extract_docx(docx_bytes: bytes, max_pages: int = 40) -> ExtractedDOCX:
    if Document is None:
        raise PipelineError("DOCX support is unavailable.")
    try:
        from io import BytesIO
        document = Document(BytesIO(docx_bytes))
    except Exception as error:
        raise PipelineError("The DOCX could not be read.") from error

    parts = []
    body_items = list(document.element.body)
    for item in body_items:
        if item.tag.endswith("}p"):
            text = "".join(node.text or "" for node in item.iter() if node.tag.endswith("}t") and node.text)
            if text.strip():
                parts.append(text.strip())
        elif item.tag.endswith("}tbl"):
            table = next((table for table in document.tables if table._tbl is item), None)
            if table is not None:
                for row in table.rows:
                    parts.append(" ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))

    page_texts = []
    for start in range(0, len(parts), 40):
        page_texts.append("\n".join(parts[start:start + 40]))
    if not page_texts:
        page_texts = ["\n".join(paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip())]

    text = "\n\n".join(page_texts).strip()
    if not text:
        raise PipelineError("No extractable text found in the DOCX.")
    page_count = min(len(page_texts), max_pages)
    if len(page_texts) > max_pages:
        raise PipelineError("Document exceeds the 40 page limit.")
    return ExtractedDOCX(text=text, pages=tuple(page_texts), page_count=page_count)
