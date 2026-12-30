"""Split extracted page text into small chunks, keeping the page number on every chunk.

Design choices (easy to explain in a review):
- Chunks never cross a page boundary, so the page number on a chunk is always exact.
- We split on paragraphs and sentences first, so chunks rarely cut a sentence in half.
- A small overlap repeats the end of one chunk at the start of the next, so an idea that
  sits on a boundary is still found.
"""
import re

DEFAULT_CHUNK_SIZE = 800   # maximum characters per chunk (to be tuned with sample PDFs)
DEFAULT_OVERLAP = 120      # characters repeated between neighbouring chunks


def _slug(file_name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", file_name.lower().rsplit(".", 1)[0]).strip("-") or "doc"


def clean_text(text: str) -> str:
    """Tidy PDF text: join wrapped lines, keep blank lines as paragraph breaks."""
    text = text.replace("\r", "")
    text = re.sub(r"-\n(?=[a-z])", "", text)           # re-join words hyphenated at line end
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)       # single newline = wrapped line
    text = re.sub(r"\n{2,}", "\n\n", text)
    return text.strip()


def _hard_split(piece: str, size: int, overlap: int) -> list[str]:
    """Fallback for one very long sentence: cut it into windows."""
    step = max(size - overlap, 1)
    return [piece[i:i + size].strip() for i in range(0, len(piece), step) if piece[i:i + size].strip()]


def _units(text: str, size: int, overlap: int) -> list[str]:
    """Break text into sentence-sized units, each at most `size` characters."""
    units = []
    for paragraph in text.split("\n\n"):
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph.strip()):
            if not sentence:
                continue
            units.extend([sentence] if len(sentence) <= size else _hard_split(sentence, size, overlap))
    return units


def split_text(text: str, size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_OVERLAP) -> list[str]:
    if overlap >= size:
        raise ValueError("overlap must be smaller than chunk size")
    text = clean_text(text)
    if not text:
        return []
    if len(text) <= size:
        return [text]

    chunks, current, length = [], [], 0
    for unit in _units(text, size, overlap):
        if current and length + len(unit) + 1 > size:
            chunks.append(" ".join(current))
            # start the next chunk with the last few sentences of this one (the overlap)
            tail, tail_len = [], 0
            for previous in reversed(current):
                if tail_len + len(previous) + 1 > overlap:
                    break
                tail.insert(0, previous)
                tail_len += len(previous) + 1
            while tail and tail_len + len(unit) + 1 > size:
                tail_len -= len(tail.pop(0)) + 1
            current, length = tail, tail_len
        current.append(unit)
        length += len(unit) + 1
    if current:
        chunks.append(" ".join(current))
    return chunks


def chunk_pages(pages: list[dict], chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_OVERLAP) -> list[dict]:
    """pages: [{file_name, page, text}] -> chunks: [{chunk_id, file_name, page, chunk_index, text}]"""
    chunks = []
    for page in pages:
        for index, piece in enumerate(split_text(page["text"], chunk_size, overlap)):
            chunks.append({
                "chunk_id": f"{_slug(page['file_name'])}-p{page['page']}-c{index}",
                "file_name": page["file_name"],
                "page": page["page"],
                "chunk_index": index,
                "text": piece,
            })
    return chunks
