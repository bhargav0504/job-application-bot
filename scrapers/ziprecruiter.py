"""ZipRecruiter job scraper — uses saved browser session."""
import asyncio
from playwright.async_api import async_playwright, Page

from scrapers.base import JobListing
from utils.browser import get_persistent_context


async def _safe_text(page: Page, selector: str, default: str = "") -> str:
    try:
        el = await page.query_selector(selector)
        return (await el.inner_text()).strip() if el else default
    except Exception:
        return default


async def search_ziprecruiter_jobs(
    query: str,
    location: str = "",
    max_results: int = 20,
    remote: bool = False,
) -> list[JobListing]:
    results: list[JobListing] = []

    async with async_playwright() as pw:
        context = await get_persistent_context(pw)
        page = await context.new_page()

        loc_param = "Remote" if remote else location
        url = (
            f"https://www.ziprecruiter.com/jobs-search"
            f"?search={query.replace(' ', '+')}"
            f"&location={loc_param.replace(' ', '+')}"
            f"&days=7"
        )
        await page.goto(url, wait_until="domcontentloaded")
        await asyncio.sleep(2)

        collected = 0
        scroll_count = 0

        while collected < max_results and scroll_count < 8:
            cards = await page.query_selector_all('[data-testid="job-card"]')
            if not cards:
                cards = await page.query_selector_all('article[class*="job_result"]')

            for card in cards[collected:]:
                if collected >= max_results:
                    break
                try:
                    await card.click()
                    await asyncio.sleep(1.5)

                    job_id = await card.get_attribute("data-job-id") or str(collected)
                    title = await _safe_text(page, '[data-testid="job-title"]')
                    if not title:
                        title = await _safe_text(page, ".job_title")
                    company = await _safe_text(page, '[data-testid="job-employer"]')
                    if not company:
                        company = await _safe_text(page, ".hiring_company_text")
                    loc = await _safe_text(page, '[data-testid="job-location"]')
                    if not loc:
                        loc = await _safe_text(page, ".location")
                    description = await _safe_text(page, '[data-testid="job-description"]')
                    if not description:
                        description = await _safe_text(page, ".job_description")
                    salary = await _safe_text(page, ".salary")
                    one_click = bool(
                        await page.query_selector('[data-testid="1-click-apply-button"]')
                        or await page.query_selector('button:has-text("1-Click")')
                    )
                    is_remote = "remote" in loc.lower() or "remote" in title.lower()

                    results.append(JobListing(
                        platform="ziprecruiter", job_id=job_id or f"zr_{collected}",
                        title=title or query, company=company, location=loc,
                        description=description, url=page.url,
                        easy_apply=one_click, salary=salary or None, remote=is_remote,
                    ))
                    collected += 1
                except Exception:
                    collected += 1
                    continue

            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(2)
            scroll_count += 1

        await context.close()

    return results
