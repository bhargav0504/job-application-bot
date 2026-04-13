"""ZipRecruiter application bot — uses saved browser session."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

from scrapers.base import JobListing
from applicator.form_filler import fill_common_fields, answer_question_with_ai, COMMON_ANSWERS
from utils.browser import get_persistent_context


async def apply_ziprecruiter_job(
    job: JobListing,
    resume_path: Path,
    resume_text: str,
    tailored_resume_path: Path | None = None,
) -> tuple[bool, str]:
    actual_resume = tailored_resume_path or resume_path

    async with async_playwright() as pw:
        context = await get_persistent_context(pw)
        page = await context.new_page()

        try:
            await page.goto(job.url, wait_until="domcontentloaded")
            await asyncio.sleep(2)

            # Try 1-Click Apply first
            one_click = (
                await page.query_selector('[data-testid="1-click-apply-button"]')
                or await page.query_selector('button:has-text("1-Click Apply")')
                or await page.query_selector('.one_click_apply button')
            )
            if one_click:
                await one_click.click()
                await asyncio.sleep(2)
                confirm = (
                    await page.query_selector('button:has-text("Apply Now")')
                    or await page.query_selector('button:has-text("Confirm")')
                )
                if confirm:
                    await confirm.click()
                    await asyncio.sleep(2)
                return True, "1-Click Applied on ZipRecruiter"

            # Standard apply
            apply_btn = (
                await page.query_selector('[data-testid="apply-button"]')
                or await page.query_selector('button:has-text("Apply Now")')
                or await page.query_selector('button:has-text("Apply")')
            )
            if not apply_btn:
                return False, "No Apply button found"

            await apply_btn.click()
            await asyncio.sleep(2)

            if "ziprecruiter.com" not in page.url:
                return False, f"Redirected externally: {page.url}"

            for step in range(8):
                await asyncio.sleep(1)

                if await page.query_selector('.application_success'):
                    return True, "Application submitted on ZipRecruiter"

                file_input = await page.query_selector('input[type="file"]')
                if file_input:
                    await file_input.set_input_files(str(actual_resume))
                    await asyncio.sleep(1)

                await fill_common_fields(page)

                for ta in await page.query_selector_all("textarea"):
                    try:
                        if await ta.input_value():
                            continue
                        ta_id = await ta.get_attribute("id") or ""
                        lbl = await page.query_selector(f'label[for="{ta_id}"]')
                        q = (await lbl.inner_text()) if lbl else ""
                        if q:
                            await ta.fill(await answer_question_with_ai(q, resume_text, job.title, job.company))
                    except Exception:
                        pass

                cont_btn = None
                for label in ["Continue", "Next", "Submit Application", "Submit", "Apply"]:
                    cont_btn = await page.query_selector(f'button:has-text("{label}")')
                    if cont_btn:
                        break

                if cont_btn:
                    txt = (await cont_btn.inner_text()).lower()
                    await cont_btn.click()
                    await asyncio.sleep(1.5)
                    if "submit" in txt or "apply" in txt:
                        return True, "Application submitted on ZipRecruiter"
                else:
                    break

            return False, "Could not complete ZipRecruiter application"

        except Exception as e:
            return False, f"Error: {e}"
        finally:
            await context.close()
