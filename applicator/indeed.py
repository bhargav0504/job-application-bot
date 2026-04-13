"""Indeed application bot — uses saved browser session."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

from scrapers.base import JobListing
from applicator.form_filler import fill_common_fields, answer_question_with_ai, COMMON_ANSWERS
from utils.browser import get_persistent_context


async def apply_indeed_job(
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
                await page.query_selector('[data-testid="applyButton"]')
                or await page.query_selector('button:has-text("Apply now")')
                or await page.query_selector('a:has-text("Apply now")')
            )
            if not apply_btn:
                return False, "No Apply button found"

            await apply_btn.click()
            await asyncio.sleep(2)

            if "indeed.com" not in page.url:
                return False, f"Redirected externally: {page.url}"

            for step in range(8):
                await asyncio.sleep(1)

                if await page.query_selector('[data-testid="postApply-messageSection"]'):
                    return True, "Application submitted on Indeed"

                file_input = await page.query_selector('input[type="file"]')
                if file_input:
                    await file_input.set_input_files(str(actual_resume))
                    await asyncio.sleep(1)

                await fill_common_fields(page)

                for sel in await page.query_selector_all("select"):
                    try:
                        sel_id = await sel.get_attribute("id") or ""
                        lbl = await page.query_selector(f'label[for="{sel_id}"]')
                        label_text = (await lbl.inner_text()).lower() if lbl else ""
                        for keyword, answer in COMMON_ANSWERS.items():
                            if keyword in label_text:
                                for opt in await sel.query_selector_all("option"):
                                    if answer.lower() in (await opt.inner_text()).lower():
                                        await sel.select_option(label=await opt.inner_text())
                                        break
                                break
                    except Exception:
                        pass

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
                for label in ["Continue", "Next", "Submit", "Apply"]:
                    cont_btn = await page.query_selector(f'button:has-text("{label}")')
                    if cont_btn:
                        break

                if cont_btn:
                    txt = (await cont_btn.inner_text()).lower()
                    await cont_btn.click()
                    await asyncio.sleep(1.5)
                    if "submit" in txt or "apply" in txt:
                        return True, "Application submitted on Indeed"
                else:
                    break

            return False, "Could not complete Indeed application"

        except Exception as e:
            return False, f"Error: {e}"
        finally:
            await context.close()
