from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


class SmtpConfig(BaseModel):
    host: str
    port: int = 587
    username: str
    password: str
    use_tls: bool = False  # SMTPS (port 465)
    use_starttls: bool = True  # STARTTLS (port 587)


class SimulateRequest(BaseModel):
    smtp: SmtpConfig
    from_email: EmailStr
    target_email: EmailStr
    count_min: int = Field(ge=1, le=500)
    count_max: int = Field(ge=1, le=500)
    pac_ratio: float = Field(ge=0.0, le=1.0, default=0.5)


class SimulateResponse(BaseModel):
    job_id: int
    count: int


class PreviewRequest(BaseModel):
    category: Literal["pac", "noise"]
    template: Optional[str] = None


class EmailDraft(BaseModel):
    category: Literal["pac", "noise"]
    template_name: str
    subject: str
    body: str


class TemplateInfo(BaseModel):
    name: str
    category: Literal["pac", "noise"]


class TemplatesResponse(BaseModel):
    pac: list[TemplateInfo]
    noise: list[TemplateInfo]


class SentEmailOut(BaseModel):
    id: int
    category: str
    template_name: str
    subject: str
    to_addr: str
    from_addr: str
    sent_at: datetime
    status: str
    error_message: Optional[str]
    body_preview: str


class JobOut(BaseModel):
    id: int
    created_at: datetime
    target_email: str
    from_email: str
    count: int
    pac_ratio: float
    status: str
    sent_count: int
    failed_count: int
    error_message: Optional[str]


class JobDetail(JobOut):
    emails: list[SentEmailOut]
