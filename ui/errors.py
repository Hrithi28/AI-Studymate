"""Turn exceptions into friendly messages."""
from core.llm import LLMError


def friendly(error: Exception) -> str:
    if isinstance(error, LLMError):
        return str(error)
    if isinstance(error, ValueError):
        return str(error)
    return f"Something went wrong: {error}"
