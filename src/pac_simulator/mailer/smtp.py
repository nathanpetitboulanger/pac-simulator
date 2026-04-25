from email.message import EmailMessage

import aiosmtplib

from pac_simulator.schemas import SmtpConfig


def build_message(*, from_addr: str, to_addr: str, subject: str, body: str) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)
    return msg


async def send_email(
    cfg: SmtpConfig,
    *,
    from_addr: str,
    to_addr: str,
    subject: str,
    body: str,
    timeout: float = 30.0,
) -> None:
    msg = build_message(from_addr=from_addr, to_addr=to_addr, subject=subject, body=body)
    await aiosmtplib.send(
        msg,
        hostname=cfg.host,
        port=cfg.port,
        username=cfg.username or None,
        password=cfg.password or None,
        use_tls=cfg.use_tls,
        start_tls=cfg.use_starttls and not cfg.use_tls,
        timeout=timeout,
    )
