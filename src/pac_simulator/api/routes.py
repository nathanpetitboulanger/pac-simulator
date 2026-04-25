from __future__ import annotations

import asyncio
import random

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlmodel import Session, desc, select

from pac_simulator.api.jobs import run_simulation
from pac_simulator.db import get_session
from pac_simulator.generator import list_templates, render, render_template
from pac_simulator.models import Job, SentEmail
from pac_simulator.schemas import (
    EmailDraft,
    JobDetail,
    JobOut,
    PreviewRequest,
    SentEmailOut,
    SimulateRequest,
    SimulateResponse,
    TemplateInfo,
    TemplatesResponse,
)

router = APIRouter()


@router.get("/templates", response_model=TemplatesResponse)
def get_templates() -> TemplatesResponse:
    return TemplatesResponse(
        pac=[TemplateInfo(name=n, category="pac") for n in list_templates("pac")],
        noise=[TemplateInfo(name=n, category="noise") for n in list_templates("noise")],
    )


@router.post("/preview", response_model=EmailDraft)
def preview(req: PreviewRequest) -> EmailDraft:
    try:
        if req.template:
            draft = render_template(req.category, req.template)
        else:
            draft = render(req.category)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    return EmailDraft(
        category=draft.category,
        template_name=draft.template_name,
        subject=draft.subject,
        body=draft.body,
    )


@router.post("/simulate", response_model=SimulateResponse)
def simulate(
    req: SimulateRequest,
    background: BackgroundTasks,
    session: Session = Depends(get_session),
) -> SimulateResponse:
    if req.count_max < req.count_min:
        raise HTTPException(status_code=422, detail="count_max must be >= count_min")

    count = random.randint(req.count_min, req.count_max)
    job = Job(
        target_email=str(req.target_email),
        from_email=str(req.from_email),
        count=count,
        pac_ratio=req.pac_ratio,
        status="pending",
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    assert job.id is not None

    smtp = req.smtp.model_copy()
    from_addr = str(req.from_email)
    to_addr = str(req.target_email)
    job_id = job.id
    pac_ratio = req.pac_ratio

    def _runner() -> None:
        asyncio.run(
            run_simulation(
                job_id=job_id,
                smtp=smtp,
                from_addr=from_addr,
                to_addr=to_addr,
                count=count,
                pac_ratio=pac_ratio,
            )
        )

    background.add_task(_runner)
    return SimulateResponse(job_id=job_id, count=count)


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(
    limit: int = 20,
    session: Session = Depends(get_session),
) -> list[Job]:
    stmt = select(Job).order_by(desc(Job.created_at)).limit(limit)
    return list(session.exec(stmt))


@router.get("/jobs/{job_id}", response_model=JobDetail)
def get_job(job_id: int, session: Session = Depends(get_session)) -> JobDetail:
    job = session.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    emails = list(
        session.exec(
            select(SentEmail).where(SentEmail.job_id == job_id).order_by(SentEmail.id)
        )
    )
    return JobDetail(
        id=job.id,  # type: ignore[arg-type]
        created_at=job.created_at,
        target_email=job.target_email,
        from_email=job.from_email,
        count=job.count,
        pac_ratio=job.pac_ratio,
        status=job.status,
        sent_count=job.sent_count,
        failed_count=job.failed_count,
        error_message=job.error_message,
        emails=[SentEmailOut.model_validate(e, from_attributes=True) for e in emails],
    )
