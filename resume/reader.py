import pdfplumber
from pathlib import Path


def read_resume_pdf(pdf_path: str | Path) -> str:
    """Extract all text from a resume PDF."""
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(
            f"Resume not found at: {pdf_path}\n"
            "Please place your resume PDF in the project folder and update RESUME_PATH in .env"
        )

    text_parts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

    full_text = "\n\n".join(text_parts).strip()
    if not full_text:
        raise ValueError("Could not extract text from resume PDF. Make sure it is not image-only.")

    return full_text
