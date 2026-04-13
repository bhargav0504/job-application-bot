# Job Application Bot

An AI-powered bot that reads your resume, searches LinkedIn / Indeed / Glassdoor / Handshake, tailors your resume per job, and auto-applies — all from your terminal.

## Features

| Feature | Details |
|---|---|
| Resume parsing | Reads your PDF resume with OCR-quality extraction |
| AI analysis | Claude analyzes your skills and recommends best-fit job titles |
| Multi-platform search | LinkedIn, Indeed, Glassdoor, Handshake |
| Auto-apply | Fills forms, answers questions, uploads resume automatically |
| Resume tailoring | Claude rewrites your resume for each specific job |
| Tailored PDF export | Saves a custom PDF per application to `tailored_resumes/` |
| Job tracker | SQLite database logs every job found and every application |
| Human-like pacing | Random delays between applications to avoid bot detection |

## Quick Start

### 1. Install

```bash
cd "AI applicator"
python setup.py
```

### 2. Add your resume

Drop your resume as `resume.pdf` in the project folder.

### 3. Configure credentials

Edit `.env`:

```env
ANTHROPIC_API_KEY=sk-ant-...

LINKEDIN_EMAIL=you@email.com
LINKEDIN_PASSWORD=yourpassword

INDEED_EMAIL=you@email.com
INDEED_PASSWORD=yourpassword

GLASSDOOR_EMAIL=you@email.com
GLASSDOOR_PASSWORD=yourpassword

HANDSHAKE_EMAIL=you@email.com
HANDSHAKE_PASSWORD=yourpassword

FIRST_NAME=Your
LAST_NAME=Name
PHONE_NUMBER=+1234567890
CITY=New York
STATE=NY
```

### 4. Run

```bash
python main.py
```

## How it works

1. **Resume read** — `pdfplumber` extracts your resume text
2. **AI analysis** — Claude reads your resume and suggests job titles, skills, keywords
3. **You customize** — optionally override which job titles to search
4. **Search** — Playwright scrapes LinkedIn/Indeed/Glassdoor/Handshake for matching jobs
5. **Tailor** — Claude rewrites your resume for each specific job + saves a new PDF
6. **Apply** — Playwright fills the application form and submits
7. **Track** — SQLite records every application with status

## Project Structure

```
AI applicator/
├── main.py                   # Main CLI — run this
├── setup.py                  # One-time setup
├── config.py                 # All settings (reads from .env)
├── requirements.txt
├── .env                      # Your credentials (git-ignored)
├── resume.pdf                # YOUR RESUME — place here
├── jobs.db                   # Auto-created: application history
├── tailored_resumes/         # Auto-created: AI-tailored PDFs per job
├── resume/
│   ├── reader.py             # PDF text extraction
│   ├── analyzer.py           # Claude resume analysis
│   └── tailor.py             # Claude resume tailoring + PDF generation
├── scrapers/
│   ├── base.py               # JobListing dataclass
│   ├── linkedin.py           # LinkedIn job search
│   ├── indeed.py             # Indeed job search
│   ├── glassdoor.py          # Glassdoor job search
│   └── handshake.py          # Handshake job search
├── applicator/
│   ├── form_filler.py        # Smart form filling + AI Q&A
│   ├── linkedin.py           # LinkedIn Easy Apply bot
│   ├── indeed.py             # Indeed application bot
│   ├── glassdoor.py          # Glassdoor application bot
│   └── handshake.py          # Handshake application bot
└── utils/
    └── tracker.py            # SQLite job tracker
```

## Notes & Limitations

- **LinkedIn Easy Apply only** — LinkedIn blocks automation on non-Easy-Apply jobs (requires external ATS)
- **Indeed direct apply** — Works well; some jobs redirect to external sites
- **Glassdoor** — Usually redirects to company site; bot opens the page and fills what it can
- **Handshake** — Requires a valid student/alumni account
- **CAPTCHAs** — If a platform shows a CAPTCHA, set `HEADLESS=false` in `.env` to solve it manually
- **Rate limits** — Increase `MIN_DELAY_SECONDS` and `MAX_DELAY_SECONDS` if you get blocked
- **Terms of Service** — Use responsibly; high-volume automation may violate platform TOS

## .env Reference

```env
ANTHROPIC_API_KEY=          # Required — get from console.anthropic.com
LINKEDIN_EMAIL=             # Optional — only needed for LinkedIn
LINKEDIN_PASSWORD=
INDEED_EMAIL=               # Optional — only needed for Indeed
INDEED_PASSWORD=
GLASSDOOR_EMAIL=            # Optional
GLASSDOOR_PASSWORD=
HANDSHAKE_EMAIL=            # Optional
HANDSHAKE_PASSWORD=
MAX_JOBS_PER_PLATFORM=10    # Safety cap per search session
MIN_DELAY_SECONDS=15        # Min wait between applications
MAX_DELAY_SECONDS=45        # Max wait between applications
HEADLESS=false              # false = see browser; true = invisible
BROWSER_TYPE=chromium       # chromium | firefox | webkit
RESUME_PATH=resume.pdf      # Path to your resume
FIRST_NAME=
LAST_NAME=
PHONE_NUMBER=
CITY=
STATE=
ZIP_CODE=
LINKEDIN_PROFILE_URL=
GITHUB_URL=
PORTFOLIO_URL=
```
