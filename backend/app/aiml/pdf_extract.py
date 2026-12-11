from dataclasses import dataclass
import logging

import pymupdf


logger = logging.getLogger(__name__)


class PipelineError(Exception):
    pass


@dataclass(frozen=True)
class ExtractedPDF:
    text: str
    pages: tuple[str, ...]
    page_count: int


def extract_pdf(pdf_bytes: bytes, max_pages: int = 40) -> ExtractedPDF:
    try:
        document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as error:
        logger.exception("Could not read uploaded PDF")
        raise PipelineError("The PDF could not be read.") from error

    try:
        page_count = len(document)
        if page_count > max_pages:
            raise PipelineError(f"Document exceeds the {max_pages} page limit.")

        pages = tuple(page.get_text() for page in document)
    finally:
        document.close()

    text = "\n\n".join(pages).strip()
    if not text:
        raise PipelineError("No extractable text found in the PDF.")
    return ExtractedPDF(text=text, pages=pages, page_count=page_count)
