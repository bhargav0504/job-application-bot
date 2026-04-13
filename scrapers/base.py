from dataclasses import dataclass, field
from typing import Optional


@dataclass
class JobListing:
    platform: str
    job_id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    easy_apply: bool = False
    salary: Optional[str] = None
    posted_date: Optional[str] = None
    job_type: Optional[str] = None  # full-time, part-time, internship, contract
    remote: bool = False
    extra: dict = field(default_factory=dict)

    def __str__(self):
        remote_tag = " [REMOTE]" if self.remote else ""
        easy_tag = " [EASY APPLY]" if self.easy_apply else ""
        salary_tag = f" | {self.salary}" if self.salary else ""
        return (
            f"[{self.platform.upper()}]{easy_tag}{remote_tag} "
            f"{self.title} @ {self.company} — {self.location}{salary_tag}"
        )
