"""Handshake job scraper — uses saved browser session."""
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


async def search_handshake_jobs(
    query: str,
    location: str = "",
    max_results: int = 20,
    job_type: str = "",
    remote: bool = False,
) -> list[JobListing]:
    results: list[JobListing] = []

    async with async_playwright() as pw:
        context = await get_persistent_context(pw)
        page = await context.new_page()

        params = f"query={query.replace(' ', '+')}"
        if job_type:
            params += f"&job_type={job_type}"
        if remote:
            params += "&workplace_type[]=remote"

        await page.goto(f"https://app.joinhandshake.com/stu/jobs?{params}", wait_until="domcontentloaded")
        await asyncio.sleep(2)

        collected = 0
        scroll_count = 0

        while collected < max_results and scroll_count < 8:
            cards = await page.query_selector_all('[data-hook="jobs-card"]')
            if not cards:
                cards = await page.query_selector_all('.job-listing-item')

            for card in cards[collected:]:
                if collected >= max_results:
                    break
                try:
                    await card.click()
                    await asyncio.sleep(1.5)

                    job_id = await card.get_attribute("data-id") or str(collected)
                    title = await _safe_text(page, '[data-hook="job-title"]')
                    if not title:
                        title = await _safe_text(page, "h1")
                    company = await _safe_text(page, '[data-hook="employer-name"]')
                    loc = await _safe_text(page, '[data-hook="job-location"]')
                    description = await _safe_text(page, '[data-hook="job-description"]')
                    pay = await _safe_text(page, '[data-hook="compensation"]')
                    is_remote = "remote" in loc.lower()

                    results.append(JobListing(
                        platform="handshake", job_id=job_id,
                        title=title or query, company=company, location=loc,
                        description=description, url=page.url,
                        easy_apply=True, salary=pay or None, remote=is_remote,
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
