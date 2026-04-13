"""
Shared persistent browser context.
All scrapers and applicators use this so sessions are shared across platforms.
The browser_profile/ folder stores cookies and login sessions permanently.
"""
from playwright.async_api import async_playwright, BrowserContext
from config import BROWSER_PROFILE_DIR, BROWSER_TYPE, HEADLESS

# Realistic Chrome user agent
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


async def get_persistent_context(playwright) -> BrowserContext:
    """
    Launch a persistent browser context that saves cookies/sessions to disk.
    Login once via setup_sessions.py — subsequent runs reuse the saved session.
    """
    browser_type = getattr(playwright, BROWSER_TYPE)
    context = await browser_type.launch_persistent_context(
        user_data_dir=str(BROWSER_PROFILE_DIR),
        headless=HEADLESS,
        user_agent=USER_AGENT,
        viewport={"width": 1280, "height": 800},
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
        ],
    )
    # Hide webdriver flag to avoid bot detection
    await context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3] });
    """)
    return context
