from core.chunker import chunk_pages, split_text

LONG = " ".join(f"Sentence number {i} explains one small idea about networks." for i in range(60))


def test_page_number_and_file_kept_on_every_chunk():
    pages = [{"file_name": "Notes.pdf", "page": 3, "text": LONG}, {"file_name": "Notes.pdf", "page": 4, "text": "Short page."}]
    chunks = chunk_pages(pages, chunk_size=300, overlap=50)
    assert {c["page"] for c in chunks} == {3, 4}
    assert all(c["file_name"] == "Notes.pdf" for c in chunks)
    assert len({c["chunk_id"] for c in chunks}) == len(chunks)  # ids are unique


def test_chunks_respect_size_limit():
    assert all(len(c) <= 300 for c in split_text(LONG, 300, 50))


def test_overlap_repeats_text_between_neighbours():
    chunks = split_text(LONG, 300, 80)
    assert len(chunks) > 2
    last_sentence = chunks[0].split(". ")[-1]
    assert last_sentence.split()[0] in chunks[1]


def test_empty_pages_are_skipped():
    assert chunk_pages([{"file_name": "a.pdf", "page": 1, "text": "   \n "}]) == []


def test_very_long_sentence_is_hard_split():
    pieces = split_text("word " * 500, 200, 20)
    assert len(pieces) > 1 and all(len(p) <= 200 for p in pieces)


def test_wrapped_lines_are_joined():
    assert split_text("A LAN connects\ncomputers in a\nlimited area.") == ["A LAN connects computers in a limited area."]
