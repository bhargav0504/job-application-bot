"""Indeed job scraper — uses saved browser session."""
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


async def search_indeed_jobs(
    query: str,
    location: str = "",
    max_results: int = 20,
    remote: bool = False,
    job_type: str = "",
) -> list[JobListing]:
    results: list[JobListing] = []

    async with async_playwright() as pw:
        context = await get_persistent_context(pw)
        page = await context.new_page()

        loc_param = "Remote" if remote else location
        url = (
            f"https://www.indeed.com/jobs"
            f"?q={query.replace(' ', '+')}"
            f"&l={loc_param.replace(' ', '+')}"
            f"&sort=date"
        )

        await page.goto(url, wait_until="domcontentloaded")
        await asyncio.sleep(2)

        collected = 0

        while collected < max_results:
            cards = await page.query_selector_all('[data-jk]')
            if not cards:
                break

            for card in cards[collected:]:
                if collected >= max_results:
                    break
                try:
                    job_id = await card.get_attribute("data-jk") or str(collected)
                    await card.click()
                    await asyncio.sleep(1.5)

                    title = await _safe_text(page, '[data-testid="jobsearch-JobInfoHeader-title"]')
                    if not title:
                        title = await _safe_text(page, "h1.jobsearch-JobInfoHeader-title")
                    company = await _safe_text(page, '[data-testid="inlineHeader-companyName"]')
                    loc = await _safe_text(page, '[data-testid="job-location"]')
                    description = await _safe_text(page, "#jobDescriptionText")
                    salary = await _safe_text(page, '[data-testid="attribute_snippet_testid"]')
                    is_remote = "remote" in loc.lower() or "remote" in title.lower()

                    results.append(JobListing(
                        platform="indeed", job_id=job_id,
                        title=title or query, company=company, location=loc,
                        description=description,
                        url=f"https://www.indeed.com/viewjob?jk={job_id}",
                        easy_apply=True, salary=salary or None, remote=is_remote,
                    ))
                    collected += 1
                except Exception:
                    collected += 1
                    continue

            next_btn = await page.query_selector('[data-testid="pagination-page-next"]')
            if not next_btn or collected >= max_results:
                break
            await next_btn.click()
            await asyncio.sleep(2)

        await context.close()

    return results
