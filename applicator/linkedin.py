"""LinkedIn Easy Apply bot — uses saved browser session."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

from scrapers.base import JobListing
from applicator.form_filler import fill_common_fields, answer_question_with_ai, COMMON_ANSWERS
from utils.browser import get_persistent_context
import random
from config import MIN_DELAY, MAX_DELAY


async def apply_linkedin_easy_apply(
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

            easy_apply_btn = await page.query_selector("button.jobs-apply-button--top-card")
            if not easy_apply_btn:
                easy_apply_btn = await page.query_selector('[aria-label*="Easy Apply" i]')
            if not easy_apply_btn:
                return False, "No Easy Apply button found"

            await easy_apply_btn.click()
            await asyncio.sleep(1.5)

            for step in range(10):
                await asyncio.sleep(1)

                # Success?
                if await page.query_selector('[data-test-modal="easy-apply-success"]'):
                    return True, "Applied successfully"

                # Upload resume
                file_input = await page.query_selector('input[type="file"]')
                if file_input:
                    await file_input.set_input_files(str(actual_resume))
                    await asyncio.sleep(1)

                await fill_common_fields(page)

                # Radio buttons
                for group in await page.query_selector_all('fieldset'):
                    try:
                        legend = await group.query_selector('legend span')
                        label_text = (await legend.inner_text()).lower() if legend else ""
                        answer = next((v for k, v in COMMON_ANSWERS.items() if k in label_text), None)
                        if answer:
                            for lbl in await group.query_selector_all('label'):
                                if (await lbl.inner_text()).strip().lower() == answer.lower():
                                    await lbl.click()
                                    break
                    except Exception:
                        pass

                # Textareas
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

                # Next / Submit
                next_btn = None
                for aria in ["Continue to next step", "Review your application", "Submit application"]:
                    next_btn = await page.query_selector(f'button[aria-label="{aria}"]')
                    if next_btn:
                        break
                if not next_btn:
                    for btn in await page.query_selector_all("button"):
                        if (await btn.inner_text()).lower().strip() in ["next", "continue", "review", "submit"]:
                            next_btn = btn
                            break

                if next_btn:
                    label = (await next_btn.get_attribute("aria-label") or await next_btn.inner_text()).lower()
                    await next_btn.click()
                    await asyncio.sleep(1)
                    if "submit" in label:
                        await asyncio.sleep(2)
                        return True, "Application submitted"
                else:
                    break

            return False, "Could not complete application flow"

        except Exception as e:
            return False, f"Error: {e}"
        finally:
            await context.close()
