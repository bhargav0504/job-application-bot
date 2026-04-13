"""Handshake application bot — uses saved browser session."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

from scrapers.base import JobListing
from applicator.form_filler import fill_common_fields, answer_question_with_ai
from utils.browser import get_persistent_context


async def apply_handshake_job(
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

            apply_btn = (
                await page.query_selector('[data-hook="apply-button"]')
                or await page.query_selector('button:has-text("Apply")')
            )
            if not apply_btn:
                return False, "No Apply button found on Handshake"

            await apply_btn.click()
            await asyncio.sleep(2)

            file_input = await page.query_selector('input[type="file"]')
            if file_input:
                await file_input.set_input_files(str(actual_resume))
                await asyncio.sleep(1)

            await fill_common_fields(page)

            for qc in await page.query_selector_all('[data-hook="question-container"]'):
                try:
                    q_el = await qc.query_selector('[data-hook="question-text"]')
                    q_text = (await q_el.inner_text()) if q_el else ""
                    if not q_text:
                        continue
                    ta = await qc.query_selector("textarea")
                    if ta and not await ta.input_value():
                        answer = await answer_question_with_ai(q_text, resume_text, job.title, job.company)
                        await ta.fill(answer)
                except Exception:
                    pass

            for label in ["Submit Application", "Submit", "Apply"]:
                btn = await page.query_selector(f'button:has-text("{label}")')
                if btn:
                    await btn.click()
                    await asyncio.sleep(2)
                    return True, "Application submitted on Handshake"

            return False, "Could not find submit button"

        except Exception as e:
            return False, f"Error: {e}"
        finally:
            await context.close()
