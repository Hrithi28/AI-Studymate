import os
import tempfile

# Tests use offline stand-ins (embedder + LLM) and temporary storage.
_tmp = tempfile.mkdtemp(prefix="studymate_test_")
os.environ["STUDYMATE_EMBEDDER"] = "fake"
os.environ["STUDYMATE_LLM"] = "fake"
os.environ["CHROMA_DIR"] = os.path.join(_tmp, "chroma")
os.environ["PROGRESS_DB"] = os.path.join(_tmp, "progress.sqlite")
