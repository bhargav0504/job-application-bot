#!/usr/bin/env python3
"""
Job Application Bot
=====================
Reads your resume, finds jobs on LinkedIn / Indeed / Glassdoor / Handshake,
tailors your resume per job, and auto-applies — all from the terminal.

Usage:
    python main.py
"""
import asyncio
import random
import sys
import time
from pathlib import Path

from rich import print as rprint
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm, IntPrompt
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.text import Text
from rich.columns import Columns
from rich.rule import Rule

from config import (
    RESUME_PATH, GROQ_API_KEY, MAX_JOBS_PER_PLATFORM,
    MIN_DELAY, MAX_DELAY, APPLICANT_PROFILE
)
from resume.reader import read_resume_pdf
from resume.analyzer import analyze_resume, get_job_search_queries
from resume.tailor import tailor_resume, save_tailored_resume_pdf
from utils.tracker import init_db, save_job, already_applied, record_application, get_stats

console = Console()


# ─── Banner ───────────────────────────────────────────────────────────────────

def show_banner():
    console.print(Panel.fit(
        "[bold cyan]Job Application Bot[/bold cyan]\n"
        "[dim]Powered by Gemini AI + Playwright[/dim]",
        border_style="cyan",
        padding=(1, 4),
    ))
    console.print()


# ─── Platform selector ────────────────────────────────────────────────────────

def select_platforms() -> list[str]:
    console.print("[bold]Select platforms to search:[/bold]")
    platforms = {
        "1": ("linkedin", "LinkedIn"),
        "2": ("indeed", "Indeed"),
        "3": ("ziprecruiter", "ZipRecruiter"),
        "4": ("handshake", "Handshake (students/new grads)"),
    }
    for key, (_, name) in platforms.items():
        console.print(f"  [{key}] {name}")
    console.print("  [5] All platforms")
    console.print()

    choice = Prompt.ask("Enter numbers (comma-separated, e.g. 1,2)", default="1,2")
    selected = []
    if "5" in choice:
        return [v[0] for v in platforms.values()]
    for c in choice.split(","):
        c = c.strip()
        if c in platforms:
            selected.append(platforms[c][0])
    return selected or ["linkedin", "indeed"]


# ─── Job search ───────────────────────────────────────────────────────────────

async def run_search(platform: str, queries: list[dict], max_results: int) -> list:
    jobs = []
    try:
        if platform == "linkedin":
            from scrapers.linkedin import search_linkedin_jobs
            for q in queries[:3]:
                console.print(f"  [cyan]LinkedIn:[/cyan] searching '{q['title']}'...")
                found = await search_linkedin_jobs(q["title"], q.get("location", ""), max_results)
                jobs.extend(found)

        elif platform == "indeed":
            from scrapers.indeed import search_indeed_jobs
            for q in queries[:3]:
                console.print(f"  [cyan]Indeed:[/cyan] searching '{q['title']}'...")
                found = await search_indeed_jobs(q["title"], q.get("location", ""), max_results)
                jobs.extend(found)

        elif platform == "ziprecruiter":
            from scrapers.ziprecruiter import search_ziprecruiter_jobs
            for q in queries[:3]:
                console.print(f"  [cyan]ZipRecruiter:[/cyan] searching '{q['title']}'...")
                found = await search_ziprecruiter_jobs(q["title"], q.get("location", ""), max_results)
                jobs.extend(found)

        elif platform == "handshake":
            from scrapers.handshake import search_handshake_jobs
            for q in queries[:3]:
                console.print(f"  [cyan]Handshake:[/cyan] searching '{q['title']}'...")
                found = await search_handshake_jobs(q["title"], q.get("location", ""), max_results)
                jobs.extend(found)

    except Exception as e:
        console.print(f"  [red]Error searching {platform}: {e}[/red]")

    # Deduplicate by job_id
    seen = set()
    unique = []
    for j in jobs:
        if j.job_id not in seen:
            seen.add(j.job_id)
            unique.append(j)
    return unique


# ─── Display jobs ─────────────────────────────────────────────────────────────

def display_jobs_table(jobs: list) -> None:
    table = Table(title=f"Found {len(jobs)} Jobs", show_lines=True)
    table.add_column("#", style="dim", width=4)
    table.add_column("Platform", style="cyan", width=10)
    table.add_column("Title", style="bold white")
    table.add_column("Company", style="green")
    table.add_column("Location", style="yellow")
    table.add_column("Salary", style="magenta")
    table.add_column("Tags", style="blue")

    for i, job in enumerate(jobs, 1):
        tags = []
        if job.easy_apply:
            tags.append("[green]Easy Apply[/green]")
        if job.remote:
            tags.append("[blue]Remote[/blue]")
        table.add_row(
            str(i),
            job.platform.capitalize(),
            job.title[:45],
            job.company[:30],
            job.location[:25],
            job.salary or "—",
            " ".join(tags) or "—",
        )

    console.print(table)


# ─── Apply to jobs ────────────────────────────────────────────────────────────

async def apply_to_job(
    job,
    resume_path: Path,
    resume_text: str,
    profile: dict,
    tailor: bool = True,
) -> tuple[bool, str]:
    """Apply to a single job, optionally tailoring the resume first."""
    tailored_path = None

    if tailor and job.description:
        try:
            console.print(f"  [dim]Tailoring resume for {job.title} @ {job.company}...[/dim]")
            tailored_data = tailor_resume(resume_text, job.title, job.description, job.company)
            tailored_path = save_tailored_resume_pdf(profile, tailored_data, job.title, job.company)
            console.print(f"  [dim]Saved tailored resume: {tailored_path.name}[/dim]")
        except Exception as e:
            console.print(f"  [yellow]Resume tailoring failed: {e} — using original[/yellow]")

    try:
        if job.platform == "linkedin":
            from applicator.linkedin import apply_linkedin_easy_apply
            success, msg = await apply_linkedin_easy_apply(job, resume_path, resume_text, tailored_path)

        elif job.platform == "indeed":
            from applicator.indeed import apply_indeed_job
            success, msg = await apply_indeed_job(job, resume_path, resume_text, tailored_path)

        elif job.platform == "ziprecruiter":
            from applicator.ziprecruiter import apply_ziprecruiter_job
            success, msg = await apply_ziprecruiter_job(job, resume_path, resume_text, tailored_path)

        elif job.platform == "handshake":
            from applicator.handshake import apply_handshake_job
            success, msg = await apply_handshake_job(job, resume_path, resume_text, tailored_path)

        else:
            return False, f"Unknown platform: {job.platform}"

        return success, msg

    except Exception as e:
        return False, str(e)


# ─── Stats display ────────────────────────────────────────────────────────────

def show_stats():
    stats = get_stats()
    console.print(Rule("[bold cyan]Session Stats[/bold cyan]"))

    stat_table = Table(show_header=False, box=None)
    stat_table.add_column("Key", style="bold")
    stat_table.add_column("Value", style="cyan")
    stat_table.add_row("Total jobs found", str(stats["total_jobs_found"]))
    stat_table.add_row("Applications sent", str(stats["total_applied"]))
    stat_table.add_row("Failed attempts", str(stats["total_failed"]))
    if stats["by_platform"]:
        for platform, count in stats["by_platform"].items():
            stat_table.add_row(f"  {platform.capitalize()}", str(count))
    console.print(stat_table)

    if stats["recent_applications"]:
        console.print("\n[bold]Recent Applications:[/bold]")
        for app in stats["recent_applications"][:5]:
            console.print(
                f"  [green]✓[/green] {app['job_title']} @ {app['company']} "
                f"[dim]({app['platform']}) {app['applied_at'][:16]}[/dim]"
            )
    console.print()


# ─── Main flow ────────────────────────────────────────────────────────────────

async def main():
    show_banner()
    init_db()

    # 1. Load resume
    console.print(Rule("[bold]Step 1: Resume[/bold]"))
    if not GROQ_API_KEY:
        console.print("[red]GROQ_API_KEY is not set in your .env file.[/red]")
        console.print("[yellow]Get a free key at: https://console.groq.com/keys[/yellow]")
        sys.exit(1)

    if not RESUME_PATH.exists():
        console.print(f"[red]Resume not found at: {RESUME_PATH}[/red]")
        console.print("[yellow]Please drop your resume PDF in the project folder as 'resume.pdf'[/yellow]")
        console.print("[yellow]or set RESUME_PATH in your .env file[/yellow]")
        sys.exit(1)

    with console.status("[bold green]Reading resume..."):
        resume_text = read_resume_pdf(RESUME_PATH)
    console.print(f"[green]✓[/green] Resume loaded ({len(resume_text)} chars)")

    # 2. Analyze resume
    console.print()
    console.print(Rule("[bold]Step 2: AI Analysis[/bold]"))
    with console.status("[bold green]Analyzing resume with Claude AI..."):
        profile = analyze_resume(resume_text)

    console.print(f"[green]✓[/green] Analyzed: [bold]{profile.get('name', 'Unknown')}[/bold]")
    console.print(f"  Experience: [cyan]{profile.get('years_of_experience', '?')} years[/cyan]  |  "
                  f"Level: [cyan]{profile.get('seniority_level', '?')}[/cyan]")

    console.print("\n[bold]Recommended job titles from your resume:[/bold]")
    for i, title in enumerate(profile.get("recommended_job_titles", []), 1):
        console.print(f"  [{i}] {title}")

    # 3. Let user customize focus
    console.print()
    custom = Prompt.ask(
        "Enter job titles to focus on (comma-separated) or press Enter to use AI recommendations",
        default=""
    )
    if custom.strip():
        user_focus = [t.strip() for t in custom.split(",") if t.strip()]
    else:
        user_focus = None

    # 4. Platform selection
    console.print()
    console.print(Rule("[bold]Step 3: Platform Selection[/bold]"))
    platforms = select_platforms()
    console.print(f"[green]✓[/green] Selected: {', '.join(p.capitalize() for p in platforms)}")

    # 5. Settings
    console.print()
    max_per_platform = IntPrompt.ask(
        "Max jobs to apply per platform",
        default=MAX_JOBS_PER_PLATFORM
    )
    tailor_resumes = Confirm.ask("Tailor resume for each job? (recommended)", default=True)
    remote_only = Confirm.ask("Remote jobs only?", default=False)

    # 6. Search jobs
    console.print()
    console.print(Rule("[bold]Step 4: Searching Jobs[/bold]"))
    queries = get_job_search_queries(profile, user_focus)

    all_jobs = []
    for platform in platforms:
        found = await run_search(platform, queries, max_per_platform)
        all_jobs.extend(found)
        for job in found:
            save_job(job)

    if not all_jobs:
        console.print("[red]No jobs found. Try different titles or check your credentials.[/red]")
        return

    console.print(f"\n[green]✓[/green] Found [bold]{len(all_jobs)}[/bold] jobs total")
    console.print()
    display_jobs_table(all_jobs)

    # 7. Filter already-applied
    new_jobs = [j for j in all_jobs if not already_applied(j.platform, j.job_id)]
    skipped = len(all_jobs) - len(new_jobs)
    if skipped:
        console.print(f"[dim]Skipping {skipped} already-applied jobs[/dim]")
    console.print(f"[bold]{len(new_jobs)}[/bold] new jobs to apply to")

    if not new_jobs:
        console.print("[yellow]All found jobs have already been applied to.[/yellow]")
        show_stats()
        return

    # 8. Confirm before applying
    console.print()
    if not Confirm.ask(f"Start applying to {len(new_jobs)} jobs?", default=True):
        console.print("[yellow]Cancelled.[/yellow]")
        return

    # 9. Apply
    console.print()
    console.print(Rule("[bold]Step 5: Applying[/bold]"))
    applied = 0
    failed = 0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Applying...", total=len(new_jobs))

        for job in new_jobs:
            progress.update(task, description=f"Applying: [cyan]{job.title[:30]}[/cyan] @ [green]{job.company[:20]}[/green]")

            success, msg = await apply_to_job(
                job, RESUME_PATH, resume_text, profile, tailor=tailor_resumes
            )

            status = "applied" if success else "failed"
            record_application(
                job,
                status=status,
                resume_used=str(RESUME_PATH),
                notes=msg,
            )

            if success:
                applied += 1
                console.print(f"  [green]✓[/green] {job.title} @ {job.company} [dim]({job.platform})[/dim]")
            else:
                failed += 1
                console.print(f"  [red]✗[/red] {job.title} @ {job.company} — [dim]{msg[:80]}[/dim]")

            progress.advance(task)

            # Human-like delay between applications
            if applied + failed < len(new_jobs):
                delay = random.randint(MIN_DELAY, MAX_DELAY)
                await asyncio.sleep(delay)

    # 10. Summary
    console.print()
    console.print(Panel(
        f"[bold green]Applied: {applied}[/bold green]  |  "
        f"[bold red]Failed: {failed}[/bold red]  |  "
        f"[bold]Total attempted: {applied + failed}[/bold]",
        title="Session Complete",
        border_style="green" if applied > 0 else "yellow",
    ))
    show_stats()


# ─── Entry points ─────────────────────────────────────────────────────────────

def run():
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
        show_stats()


if __name__ == "__main__":
    run()
