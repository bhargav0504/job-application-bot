"""
Smart form filler — handles common application form fields using Playwright.
Uses Groq (free) to answer free-text questions intelligently.
"""
from groq import Groq
from playwright.async_api import Page
from config import GROQ_API_KEY, GROQ_MODEL, APPLICANT_PROFILE

_client = Groq(api_key=GROQ_API_KEY)

COMMON_ANSWERS = {
    "authorized": "Yes",
    "sponsorship": "No",
    "visa": "No",
    "legally authorized": "Yes",
    "18 years": "Yes",
    "agree to background": "Yes",
    "drug test": "Yes",
    "felony": "No",
    "disability": "Decline to self identify",
    "veteran": "I am not a protected veteran",
    "gender": "Male",
    "race": "Decline to self identify",
    "ethnicity": "Decline to self identify",
}


async def fill_text_field(page: Page, selector: str, value: str):
    try:
        await page.fill(selector, value)
    except Exception:
        try:
            el = await page.query_selector(selector)
            if el:
                await el.click()
                await el.type(value, delay=50)
        except Exception:
            pass


async def answer_question_with_ai(question: str, resume_text: str, job_title: str, company: str) -> str:
    """Use Groq/Llama to answer a free-text application question."""
    response = _client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{
            "role": "user",
            "content": (
                f"Write a concise professional job application answer for:\n\n"
                f"Role: {job_title} at {company}\n"
                f"Resume highlights:\n{resume_text[:1000]}\n\n"
                f"Question: {question}\n\n"
                "Answer in 2-4 sentences, be specific:"
            )
        }],
        temperature=0.4,
        max_tokens=300,
    )
    return response.choices[0].message.content.strip()


async def fill_common_fields(page: Page, profile: dict = None):
    """Fill common personal info fields on a form."""
    p = profile or APPLICANT_PROFILE
    field_map = {
        'input[name*="first" i][type="text"]': p.get("first_name", ""),
        'input[name*="last" i][type="text"]': p.get("last_name", ""),
        'input[name*="fname" i]': p.get("first_name", ""),
        'input[name*="lname" i]': p.get("last_name", ""),
        'input[name*="email" i][type="email"]': p.get("email", ""),
        'input[type="email"]': p.get("email", ""),
        'input[name*="phone" i]': p.get("phone", ""),
        'input[name*="mobile" i]': p.get("phone", ""),
        'input[name*="city" i]': p.get("city", ""),
        'input[name*="state" i]': p.get("state", ""),
        'input[name*="zip" i]': p.get("zip_code", ""),
        'input[name*="postal" i]': p.get("zip_code", ""),
        'input[name*="linkedin" i]': p.get("linkedin", ""),
        'input[name*="github" i]': p.get("github", ""),
    }
    for selector, value in field_map.items():
        if value:
            try:
                el = await page.query_selector(selector)
                if el:
                    current = await el.input_value()
                    if not current:
                        await fill_text_field(page, selector, value)
            except Exception:
                pass
