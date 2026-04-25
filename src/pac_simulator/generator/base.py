"""Email content generator: Jinja2 templates + Faker context.

Each template lives at `templates/<category>/<name>.j2`. The first line of the
template is parsed as a subject hint:

    {# subject: <jinja-rendered subject line> #}

The body is everything after that line.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cache
from pathlib import Path
from typing import Literal

from faker import Faker
from jinja2 import Environment, FileSystemLoader, StrictUndefined, Template

Category = Literal["pac", "noise"]

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
SUBJECT_RE = re.compile(r"^\s*\{#\s*subject:\s*(.+?)\s*#\}\s*", re.DOTALL)


@dataclass
class EmailDraft:
    category: Category
    template_name: str
    subject: str
    body: str


@cache
def _env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
    )


def list_templates(category: Category) -> list[str]:
    cat_dir = TEMPLATES_DIR / category
    return sorted(p.stem for p in cat_dir.glob("*.j2"))


def _extract_subject_src(raw: str) -> str:
    m = SUBJECT_RE.match(raw)
    if not m:
        raise ValueError("Template missing `{# subject: ... #}` header")
    return m.group(1)


def _faker_context(rng: random.Random) -> dict[str, object]:
    fake = Faker("fr_FR")
    fake.seed_instance(rng.randint(0, 2**31 - 1))
    today = date.today()
    campagne = today.year if today.month >= 5 else today.year - 1
    siret = "".join(str(rng.randint(0, 9)) for _ in range(14))
    pacage = "".join(str(rng.randint(0, 9)) for _ in range(9))
    surface = round(rng.uniform(12.5, 320.0), 2)
    montant = round(rng.uniform(1500.0, 45000.0), 2)
    deadline = today + timedelta(days=rng.randint(7, 60))
    return {
        "fake": fake,
        "rng": rng,
        "today": today,
        "campagne": campagne,
        "siret": siret,
        "pacage": pacage,
        "surface_ha": surface,
        "montant_eur": montant,
        "deadline": deadline,
        "nom": fake.last_name().upper(),
        "prenom": fake.first_name(),
        "exploitation": f"EARL {fake.last_name()}",
        "commune": fake.city(),
        "departement": fake.department_name(),
        "code_postal": fake.postcode(),
        "telephone": fake.phone_number(),
        "email": fake.email(),
    }


def render_template(category: Category, name: str, *, seed: int | None = None) -> EmailDraft:
    env = _env()
    template_path = f"{category}/{name}.j2"
    src = (TEMPLATES_DIR / category / f"{name}.j2").read_text(encoding="utf-8")
    subject_src = _extract_subject_src(src)

    rng = random.Random(seed)
    ctx = _faker_context(rng)

    subject = Template(subject_src, undefined=StrictUndefined).render(**ctx).strip()
    body = env.get_template(template_path).render(**ctx)
    # Trim leading whitespace introduced by the subject comment removal.
    body = body.lstrip("\n")
    return EmailDraft(category=category, template_name=name, subject=subject, body=body)


def render(category: Category, *, seed: int | None = None) -> EmailDraft:
    rng = random.Random(seed)
    name = rng.choice(list_templates(category))
    return render_template(category, name, seed=rng.randint(0, 2**31 - 1))
