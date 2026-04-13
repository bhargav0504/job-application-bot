"""LinkedIn job scraper — uses saved browser session."""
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


async def search_linkedin_jobs(
    query: str,
    location: str = "",
    max_results: int = 20,
    easy_apply_only: bool = False,
    remote: bool = False,
) -> list[JobListing]:
    results: list[JobListing] = []

    async with async_playwright() as pw:
        context = await get_persistent_context(pw)
        page = await context.new_page()

        params = f"keywords={query.replace(' ', '%20')}"
        if location:
            params += f"&location={location.replace(' ', '%20')}"
        if easy_apply_only:
            params += "&f_LF=f_AL"
        if remote:
            params += "&f_WT=2"

        url = f"https://www.linkedin.com/jobs/search/?{params}&sortBy=DD"
        await page.goto(url, wait_until="domcontentloaded")
        await asyncio.sleep(2)

        collected = 0
        scroll_attempts = 0

        while collected < max_results and scroll_attempts < 8:
            cards = await page.query_selector_all("li.jobs-search-results__list-item")
            if not cards:
                cards = await page.query_selector_all('[data-occludable-job-id]')

            for card in cards[collected:]:
                if collected >= max_results:
                    break
                try:
                    await card.click()
                    await asyncio.sleep(1.5)

                    job_id = await card.get_attribute("data-occludable-job-id") or str(collected)
                    title = await _safe_text(page, ".job-details-jobs-unified-top-card__job-title")
                    if not title:
                        title = await _safe_text(page, "h1.t-24")
                    company = await _safe_text(page, ".job-details-jobs-unified-top-card__company-name")
                    loc = await _safe_text(page, ".job-details-jobs-unified-top-card__bullet")
                    description = await _safe_text(page, ".jobs-description__content")
                    salary_el = await page.query_selector(".job-details-jobs-unified-top-card__job-insight span")
                    salary = (await salary_el.inner_text()).strip() if salary_el else None
                    is_easy = bool(await page.query_selector("button.jobs-apply-button--top-card"))
                    is_remote = "remote" in loc.lower() or "remote" in title.lower()

                    results.append(JobListing(
                        platform="linkedin", job_id=job_id,
                        title=title or query, company=company, location=loc,
                        description=description,
                        url=f"https://www.linkedin.com/jobs/view/{job_id}",
                        easy_apply=is_easy, salary=salary, remote=is_remote,
                    ))
                    collected += 1
                except Exception:
                    collected += 1
                    continue

            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(2)
            scroll_attempts += 1

        await context.close()

    return results
