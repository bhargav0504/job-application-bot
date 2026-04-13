"""
One-time setup script.
Run this once after installing requirements.
"""
import subprocess
import sys
import shutil
from pathlib import Path

def main():
    print("=" * 50)
    print("  Job Application Bot — Setup")
    print("=" * 50)

    # Check Python
    version = sys.version_info
    if version < (3, 10):
        print(f"[ERROR] Python 3.10+ required. You have {version.major}.{version.minor}")
        sys.exit(1)
    print(f"[OK] Python {version.major}.{version.minor}.{version.micro}")

    # Install requirements
    print("\nInstalling Python packages...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
    print("[OK] Packages installed")

    # Install Playwright browsers
    print("\nInstalling Playwright browsers (this may take a few minutes)...")
    subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
    print("[OK] Playwright Chromium installed")

    # Create .env if it doesn't exist
    env_path = Path(".env")
    if not env_path.exists():
        shutil.copy(".env.example", ".env")
        print("\n[OK] Created .env from .env.example")
        print("[ACTION] Edit .env and fill in your credentials and API key")
    else:
        print("\n[OK] .env already exists")

    # Check resume
    resume_path = Path("resume.pdf")
    if resume_path.exists():
        print(f"[OK] Resume found: {resume_path}")
    else:
        print("[ACTION] Drop your resume PDF in this folder as 'resume.pdf'")

    print("\n" + "=" * 50)
    print("Setup complete!")
    print("\nNext steps:")
    print("  1. Get a FREE Gemini API key: https://aistudio.google.com/app/apikey")
    print("  2. Set GEMINI_API_KEY=... in your .env file")
    print("  3. Add your resume PDF as 'resume.pdf'")
    print("  4. Fill in your credentials (email/password) in .env")
    print("  5. Run: python main.py")
    print("=" * 50)


if __name__ == "__main__":
    main()
