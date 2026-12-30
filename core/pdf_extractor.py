"""PDF text extraction with page numbers (PyMuPDF)."""
import pymupdf  # PyMuPDF


def extract_pages(pdf_bytes: bytes, file_name: str) -> list[dict]:
    """Return one record per page: file name, page number (1-based) and text."""
    pages = []
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        for index, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            pages.append({"file_name": file_name, "page": index, "text": text})
    return pages
