import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
RESUME_PATH = BASE_DIR / os.getenv("RESUME_PATH", "resume.pdf")
TAILORED_RESUMES_DIR = BASE_DIR / "tailored_resumes"
TAILORED_RESUMES_DIR.mkdir(exist_ok=True)
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)
DB_PATH = BASE_DIR / "jobs.db"
BROWSER_PROFILE_DIR = BASE_DIR / "browser_profile"
BROWSER_PROFILE_DIR.mkdir(exist_ok=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL", "")
LINKEDIN_PASSWORD = os.getenv("LINKEDIN_PASSWORD", "")

INDEED_EMAIL = os.getenv("INDEED_EMAIL", "")
INDEED_PASSWORD = os.getenv("INDEED_PASSWORD", "")

ZIPRECRUITER_EMAIL = os.getenv("ZIPRECRUITER_EMAIL", "")
ZIPRECRUITER_PASSWORD = os.getenv("ZIPRECRUITER_PASSWORD", "")

HANDSHAKE_EMAIL = os.getenv("HANDSHAKE_EMAIL", "")
HANDSHAKE_PASSWORD = os.getenv("HANDSHAKE_PASSWORD", "")

MAX_JOBS_PER_PLATFORM = int(os.getenv("MAX_JOBS_PER_PLATFORM", "10"))
MIN_DELAY = int(os.getenv("MIN_DELAY_SECONDS", "15"))
MAX_DELAY = int(os.getenv("MAX_DELAY_SECONDS", "45"))
BROWSER_TYPE = os.getenv("BROWSER_TYPE", "chromium")
HEADLESS = os.getenv("HEADLESS", "false").lower() == "true"

PHONE_NUMBER = os.getenv("PHONE_NUMBER", "")
FIRST_NAME = os.getenv("FIRST_NAME", "")
LAST_NAME = os.getenv("LAST_NAME", "")
CITY = os.getenv("CITY", "")
STATE = os.getenv("STATE", "")
COUNTRY = os.getenv("COUNTRY", "United States")
ZIP_CODE = os.getenv("ZIP_CODE", "")
LINKEDIN_PROFILE_URL = os.getenv("LINKEDIN_PROFILE_URL", "")
GITHUB_URL = os.getenv("GITHUB_URL", "")
PORTFOLIO_URL = os.getenv("PORTFOLIO_URL", "")

APPLICANT_PROFILE = {
    "first_name": FIRST_NAME,
    "last_name": LAST_NAME,
    "full_name": f"{FIRST_NAME} {LAST_NAME}".strip(),
    "phone": PHONE_NUMBER,
    "city": CITY,
    "state": STATE,
    "country": COUNTRY,
    "zip_code": ZIP_CODE,
    "linkedin": LINKEDIN_PROFILE_URL,
    "github": GITHUB_URL,
    "portfolio": PORTFOLIO_URL,
    "email": LINKEDIN_EMAIL or INDEED_EMAIL,
}
