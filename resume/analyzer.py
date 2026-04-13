import json
from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL

_client = Groq(api_key=GROQ_API_KEY)


def _ask(prompt: str) -> str:
    response = _client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=2000,
    )
    return response.choices[0].message.content.strip()


def analyze_resume(resume_text: str) -> dict:
    """Use Groq/Llama to analyze the resume and extract structured profile data."""
    prompt = f"""You are an expert career counselor and ATS specialist.

Analyze the following resume and return a JSON object with this exact structure:
{{
  "name": "Full name",
  "email": "email if present",
  "phone": "phone if present",
  "location": "city/state if present",
  "summary": "2-3 sentence professional summary",
  "years_of_experience": <integer>,
  "education": [
    {{"degree": "...", "field": "...", "school": "...", "year": "..."}}
  ],
  "skills": {{
    "technical": ["list of technical skills"],
    "soft": ["list of soft skills"],
    "tools": ["software, tools, frameworks"],
    "languages": ["programming languages if applicable"]
  }},
  "experience": [
    {{
      "title": "Job title",
      "company": "Company name",
      "duration": "e.g. 2021-2023",
      "highlights": ["key achievement 1", "key achievement 2"]
    }}
  ],
  "certifications": ["list of certifications"],
  "recommended_job_titles": [
    "5-8 specific job titles this person should apply for, ordered by best fit"
  ],
  "recommended_industries": ["industries that match this profile"],
  "seniority_level": "Entry Level | Mid Level | Senior | Lead | Manager | Director",
  "keywords": ["20-30 ATS keywords from this resume"]
}}

Return ONLY valid JSON. No explanation, no markdown fences, just the raw JSON object.

RESUME:
{resume_text}"""

    raw = _ask(prompt)
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


def get_job_search_queries(profile: dict, user_focus: list[str] | None = None) -> list[dict]:
    """Generate job search queries from the analyzed profile."""
    titles = user_focus if user_focus else profile.get("recommended_job_titles", [])
    skills_top = profile.get("skills", {}).get("technical", [])[:3]
    keywords_str = " ".join(skills_top)
    queries = []
    for title in titles[:8]:
        queries.append({
            "title": title,
            "keywords": keywords_str,
            "location": profile.get("location", ""),
            "experience_level": profile.get("seniority_level", ""),
        })
    return queries
