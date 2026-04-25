from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Job(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)
    target_email: str
    from_email: str
    count: int
    pac_ratio: float
    status: str = Field(default="pending", index=True)
    sent_count: int = 0
    failed_count: int = 0
    error_message: Optional[str] = None


class SentEmail(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    job_id: int = Field(foreign_key="job.id", index=True)
    category: str
    template_name: str
    subject: str
    to_addr: str
    from_addr: str
    sent_at: datetime = Field(default_factory=utcnow)
    status: str
    error_message: Optional[str] = None
    body_preview: str
