"""Run this to test if your Groq API key works."""
import os
from dotenv import load_dotenv
load_dotenv()

key = os.getenv("GROQ_API_KEY", "")
model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

print(f"Key loaded: {key[:10]}...{key[-4:] if len(key) > 14 else '???'}")
print(f"Model: {model}")
print()

try:
    from groq import Groq
    client = Groq(api_key=key)
    print("Trying generate...")
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Say hello in one word."}],
        max_tokens=10,
    )
    print(f"SUCCESS: {response.choices[0].message.content.strip()}")
except Exception as e:
    print(f"FAILED: {e}")
