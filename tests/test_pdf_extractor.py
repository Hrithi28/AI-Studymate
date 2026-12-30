import pymupdf
from core.pdf_extractor import extract_pages


def make_pdf(texts):
    doc = pymupdf.open()
    for t in texts:
        doc.new_page().insert_text((72, 72), t)
    data = doc.tobytes()
    doc.close()
    return data


def test_page_numbers_and_text():
    pages = extract_pages(make_pdf(["First page", "Second page"]), "notes.pdf")
    assert [p["page"] for p in pages] == [1, 2]
    assert pages[1]["text"] == "Second page"
    assert pages[0]["file_name"] == "notes.pdf"
