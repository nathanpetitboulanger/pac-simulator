"""Background job runner: generates and sends a batch of emails."""

from __future__ import annotations

import asyncio
import random
from typing import TYPE_CHECKING

from sqlmodel import Session

from pac_simulator.config import settings
from pac_simulator.db import engine
from pac_simulator.generator import render
from pac_simulator.mailer.smtp import send_email
from pac_simulator.models import Job, SentEmail

if TYPE_CHECKING:
    from pac_simulator.schemas import SmtpConfig


async def _send_one(
    sem: asyncio.Semaphore,
    *,
    job_id: int,
    smtp: "SmtpConfig",
    from_addr: str,
    to_addr: str,
    category: str,
) -> tuple[str, str | None, str, str, str]:
    """Generate + send one email, persist a SentEmail row, return (status, err, ...)."""
    rng = random.Random()
    # category is determined by caller; here we just generate and send
    draft = render(category, seed=rng.randint(0, 2**31 - 1))  # type: ignore[arg-type]
    status = "sent"
    err: str | None = None
    async with sem:
        try:
            await send_email(
                smtp,
                from_addr=from_addr,
                to_addr=to_addr,
                subject=draft.subject,
                body=draft.body,
                timeout=settings.request_timeout_s,
            )
        except Exception as e:  # noqa: BLE001
            status = "failed"
            err = f"{type(e).__name__}: {e}"

    # Persist row in its own short-lived session.
    with Session(engine) as session:
        row = SentEmail(
            job_id=job_id,
            category=category,
            template_name=draft.template_name,
            subject=draft.subject,
            to_addr=to_addr,
            from_addr=from_addr,
            status=status,
            error_message=err,
            body_preview=draft.body[:500],
        )
        session.add(row)
        job = session.get(Job, job_id)
        if job is not None:
            if status == "sent":
                job.sent_count += 1
            else:
                job.failed_count += 1
            session.add(job)
        session.commit()

    return (status, err, draft.template_name, draft.subject, category)


async def run_simulation(
    *,
    job_id: int,
    smtp: "SmtpConfig",
    from_addr: str,
    to_addr: str,
    count: int,
    pac_ratio: float,
) -> None:
    with Session(engine) as session:
        job = session.get(Job, job_id)
        if job is None:
            return
        job.status = "running"
        session.add(job)
        session.commit()

    rng = random.Random()
    categories = ["pac" if rng.random() < pac_ratio else "noise" for _ in range(count)]

    sem = asyncio.Semaphore(settings.send_concurrency)
    tasks = [
        _send_one(
            sem,
            job_id=job_id,
            smtp=smtp,
            from_addr=from_addr,
            to_addr=to_addr,
            category=cat,
        )
        for cat in categories
    ]
    final_status = "done"
    final_err: str | None = None
    try:
        await asyncio.gather(*tasks)
    except Exception as e:  # noqa: BLE001
        final_status = "error"
        final_err = f"{type(e).__name__}: {e}"

    with Session(engine) as session:
        job = session.get(Job, job_id)
        if job is None:
            return
        job.status = final_status
        if final_err:
            job.error_message = final_err
        session.add(job)
        session.commit()
