"""One small wrapper for the LLM API (Gemini or Groq), chosen with LLM_PROVIDER in .env.

Every feature calls `llm.generate(prompt, system, json_mode)`, so switching provider
needs no other code change. Set STUDYMATE_LLM=fake to use an offline stand-in (tests/demos).
"""
import json
import os
import re

from dotenv import load_dotenv

load_dotenv()


class LLMError(Exception):
    """A problem with the LLM that we can explain to the user."""


class GeminiLLM:
    def __init__(self):
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise LLMError("GEMINI_API_KEY is missing. Add it to your .env file and restart the app.")
        from google import genai
        self.client = genai.Client(api_key=key)
        self.model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.name = f"gemini/{self.model}"

    def generate(self, prompt: str, system: str | None = None, json_mode: bool = False) -> str:
        from google.genai import types
        config = types.GenerateContentConfig(
            system_instruction=system, temperature=0.2,
            response_mime_type="application/json" if json_mode else None,
        )
        try:
            response = self.client.models.generate_content(model=self.model, contents=prompt, config=config)
            text = response.text or ""
        except Exception as error:
            raise LLMError(f"Gemini request failed: {error}") from error
        if not text.strip():
            raise LLMError("Gemini returned an empty reply. Please try again.")
        return text


class GroqLLM:
    def __init__(self):
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise LLMError("GROQ_API_KEY is missing. Add it to your .env file and restart the app.")
        from groq import Groq
        self.client = Groq(api_key=key)
        self.model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        self.name = f"groq/{self.model}"

    def generate(self, prompt: str, system: str | None = None, json_mode: bool = False) -> str:
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        kwargs = {"response_format": {"type": "json_object"}} if json_mode else {}
        try:
            response = self.client.chat.completions.create(model=self.model, messages=messages, temperature=0.2, **kwargs)
            text = response.choices[0].message.content or ""
        except Exception as error:
            raise LLMError(f"Groq request failed: {error}") from error
        if not text.strip():
            raise LLMError("Groq returned an empty reply. Please try again.")
        return text


class FakeLLM:
    """Offline stand-in with canned, deterministic replies. For tests and demos only."""
    name = "fake-llm"

    def generate(self, prompt: str, system: str | None = None, json_mode: bool = False) -> str:
        pages = [int(p) for p in re.findall(r"\[Page (\d+)\]", prompt)] or [1]
        if "[TASK:QA]" in prompt:
            question = prompt.split("QUESTION:", 1)[1].lower()
            body = re.search(r"\[Page \d+\]\s*(.+?)(?:\n\n|\nQUESTION:)", prompt, re.S)
            if "world cup" in question or not body:
                return json.dumps({"found": False, "answer": "", "pages": []})
            first_sentence = re.split(r"(?<=[.!?])\s", body.group(1).strip())[0]
            return json.dumps({"found": True, "answer": first_sentence, "pages": [pages[0]]})
        if "[TASK:SUMMARY" in prompt:
            return json.dumps({
                "topics": [{"topic": "Main ideas", "points": ["First key idea from the notes.", "Second key idea."], "pages": f"{pages[0]}-{pages[-1]}"},
                           {"topic": "Key terms", "points": ["Important terms are defined in the notes."], "pages": str(pages[0])}],
                "revision_points": ["Revise the main ideas.", "Remember the key terms."]})
        if "[TASK:QUIZ]" in prompt:
            topics = ["Networks", "Devices", "Addressing", "Networks"]
            return json.dumps({"questions": [
                {"question": f"Sample question {i + 1} from the notes?", "options": ["Alpha", "Beta", "Gamma", "Delta"],
                 "answer_index": i % 4, "explanation": "Because the notes say so.", "topic": topics[i], "page": pages[i % len(pages)]}
                for i in range(4)]})
        return "{}"


def parse_json(text: str) -> dict:
    """Read a JSON object from an LLM reply, even if it is wrapped in ```json fences or extra words."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("The model did not return JSON.")
        try:
            value = json.loads(cleaned[start:end + 1])
        except json.JSONDecodeError as error:
            raise ValueError("The model returned invalid JSON.") from error
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object.")
    return value


def llm_status() -> tuple[str, bool]:
    """(provider name, is the API key set?) for the sidebar. Never returns the key itself."""
    if os.getenv("STUDYMATE_LLM", "").lower() == "fake":
        return "fake (offline demo)", True
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    key = os.getenv("GROQ_API_KEY" if provider == "groq" else "GEMINI_API_KEY")
    return provider, bool(key)


def get_llm():
    if os.getenv("STUDYMATE_LLM", "").lower() == "fake":
        return FakeLLM()
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    if provider == "gemini":
        return GeminiLLM()
    if provider == "groq":
        return GroqLLM()
    raise LLMError("LLM_PROVIDER must be 'gemini' or 'groq' in your .env file.")
