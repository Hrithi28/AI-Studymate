# AI StudyMate

Document Q&A and learning companion (DevNest.code GenAI Internship).

Progress so far
- Day 1: project setup, LLM key test, PDF upload and page-wise extraction
- Session 3: full Streamlit frontend (placeholder answers, quiz, summary, progress)
- Session 4: backend setup. Chunking with page metadata, embeddings, ChromaDB storage, redesigned UI/UX
- Session 5: RAG Q&A with page citations, LLM summary, LLM quiz, SQLite progress tracking

## Setup
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env  (then add your API key)
```
The first time you process a PDF, the embedding model (about 90 MB) is downloaded once from HuggingFace.
After that it works offline.

## Run
```bash
streamlit run app.py            # the app
python llm_check.py             # checks the LLM API key
pytest                          # all tests (use an offline stand-in embedder)
```

## How the backend works
```
PDF -> core/pdf_extractor.py  text + page number for every page
    -> core/chunker.py         ~800-character chunks, 120 overlap, page number kept on each chunk
    -> core/embedder.py        sentence-transformers all-MiniLM-L6-v2 turns each chunk into a vector
    -> core/vector_store.py    ChromaDB (saved in chroma_db/) stores vector + text + page
    -> core/indexer.py         runs the steps above in order
```
The **Document index** tab shows the chunks and lets you test the search (the retrieval step used next).

## How the features work
- **Chat Q&A** (`core/rag.py`): the question is embedded, ChromaDB returns the closest chunks, and the LLM must answer only from them.
  If nothing relevant is found, or the LLM says the notes do not contain the answer, the app shows:
  "Sorry, this is not in the uploaded notes." Page numbers come from chunk metadata, never from the model.
- **Summary** (`core/learning.py`): all chunks go to the LLM (long PDFs are summarised in parts, then merged).
- **Quiz** (`core/learning.py`): MCQs are generated from chunks spread across the PDF, validated, then graded in the app.
- **Progress** (`core/progress_db.py`): every quiz is saved in SQLite (`studymate.sqlite`). Topics under 60% accuracy are weak areas.

## Project structure
```
app.py              main page: sidebar + 5 tabs
core/               extraction, chunking, embeddings, vector store, llm, rag, learning, progress_db
ui/                 Streamlit screens (chat, summary, quiz, progress, index)
.streamlit/         theme settings
tests/              pytest tests
```
Never commit `.env`, `chroma_db/` or `*.sqlite`. Only `.env.example` goes to GitHub.
