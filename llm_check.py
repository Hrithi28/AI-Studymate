"""Quick check that your API key works. Run: python llm_check.py"""
import os
from dotenv import load_dotenv

load_dotenv()
provider = os.getenv("LLM_PROVIDER", "gemini").lower()
prompt = "Reply with one short sentence: say hello to a student."

if provider == "gemini":
    from google import genai
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), contents=prompt
    )
    print(response.text)
elif provider == "groq":
    from groq import Groq
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    response = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        messages=[{"role": "user", "content": prompt}],
    )
    print(response.choices[0].message.content)
else:
    raise SystemExit("LLM_PROVIDER must be 'gemini' or 'groq'")
