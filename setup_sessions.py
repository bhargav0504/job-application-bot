"""
One-time session setup.
Run this ONCE to log into all job platforms manually.
The bot will reuse your saved sessions forever after that.

Usage:
    python setup_sessions.py
"""
import asyncio
from playwright.async_api import async_playwright
from utils.browser import get_persistent_context

PLATFORMS = [
    ("LinkedIn",      "https://www.linkedin.com/login"),
    ("Indeed",        "https://secure.indeed.com/auth"),
    ("ZipRecruiter",  "https://www.ziprecruiter.com/login"),
    ("Handshake",     "https://app.joinhandshake.com/login"),
]


async def setup():
    print("=" * 60)
    print("  Job Bot — One-Time Login Setup")
    print("=" * 60)
    print()
    print("A browser window will open for each platform.")
    print("Log in manually, then come back here and press Enter.")
    print("Your sessions will be saved so you never log in again.")
    print()

    async with async_playwright() as pw:
        context = await get_persistent_context(pw)

        for name, url in PLATFORMS:
            print(f"[{name}] Opening login page...")
            page = await context.new_page()
            await page.goto(url, wait_until="domcontentloaded")

            print(f"  --> Log into {name} in the browser window.")
            input(f"  --> Press Enter here once you're logged into {name}... ")

            # Verify login by checking URL changed from login page
            current = page.url
            if "login" not in current and "signin" not in current and "auth" not in current:
                print(f"  [OK] {name} session saved!")
            else:
                print(f"  [!]  {name} might not be logged in — check the browser.")
            print()
            await page.close()

        # Save state by closing context (writes cookies to disk)
        await context.close()

    print("=" * 60)
    print("Sessions saved to browser_profile/")
    print("You can now run: python main.py")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(setup())
