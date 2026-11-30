"""Profile editor support: form parsing/validation, ids, and the live rules-only preview."""

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal

from pydantic import ValidationError

from tenders.models import CompanyProfile, Constraints, Law, Tender
from tenders.pipeline.normalize import parse_money
from tenders.pipeline.prefilter import REJECTION_LABELS, prefilter

OKPD2_RE = re.compile(r"^\d{2}(\.\d{1,3}){0,3}$")
PREVIEW_SAMPLE = 10

_TRANSLIT = dict(
    zip(
        "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
        [
            "a",
            "b",
            "v",
            "g",
            "d",
            "e",
            "e",
            "zh",
            "z",
            "i",
            "y",
            "k",
            "l",
            "m",
            "n",
            "o",
            "p",
            "r",
            "s",
            "t",
            "u",
            "f",
            "kh",
            "ts",
            "ch",
            "sh",
            "shch",
            "",
            "y",
            "",
            "e",
            "yu",
            "ya",
        ],
        strict=True,
    )
)


def slugify(text: str, taken: set[str]) -> str:
    """Latin slug for the profile URL, unique among `taken`."""
    latin = "".join(_TRANSLIT.get(ch, ch) for ch in text.lower())
    base = re.sub(r"[^a-z0-9]+", "-", latin).strip('-')[:40].strip('-') or "profile"
    slug, index = base, 2
    while slug in taken or slug in {"new", "preview"}:
        slug = f"{base}-{index}"
        index += 1
    return slug


def _lines(value: str) -> list[str]:
    """Textarea input: one item per line (commas also split), duplicates removed."""
    items: list[str] = []
    for part in re.split(r"[\n,;]+", value or ""):
        part = part.strip()
        if part and part not in items:
            items.append(part)
    return items


@dataclass
class ProfileForm:
    """Raw form values (to re-render the form) plus validation errors."""

    values: dict = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    profile: CompanyProfile | None = None


def profile_to_values(profile: CompanyProfile) -> dict:
    return {
        "name": profile.name,
        "niche": profile.niche,
        "description": profile.description,
        "okpd2": "\n".join(profile.okpd2),
        "keywords": "\n".join(profile.keywords),
        "stop_words": "\n".join(profile.stop_words),
        "regions": list(profile.regions),
        "laws": [law.value for law in profile.laws],
        "nmck_min": "" if profile.nmck_min is None else f"{profile.nmck_min:f}",
        "nmck_max": "" if profile.nmck_max is None else f"{profile.nmck_max:f}",
        "min_days_to_deadline": str(profile.min_days_to_deadline),
        "max_bid_security_percent": _num(profile.constraints.max_bid_security_percent),
        "max_contract_security_percent": _num(profile.constraints.max_contract_security_percent),
        "capabilities": "\n".join(profile.capabilities),
        "score_threshold": str(profile.score_threshold),
    }


def _num(value: float | None) -> str:
    return "" if value is None else f"{value:g}"


DEFAULT_VALUES = profile_to_values(
    CompanyProfile(
        id="new",
        name="",
        nmck_min=None,
        min_days_to_deadline=3,
        constraints=Constraints(max_bid_security_percent=5, max_contract_security_percent=10),
    )
)


def parse_profile_form(form, profile_id: str, *, require_name: bool = True) -> ProfileForm:
    """Validate editor input. Returns values for re-rendering and a profile when valid.

    The live preview passes require_name=False: filters can be tried before naming.
    """
    values = {
        key: (form.getlist(key) if key in ("regions", "laws") else (form.get(key) or "").strip())
        for key in DEFAULT_VALUES
    }
    errors: dict[str, str] = {}

    if not values["name"] and require_name:
        errors["name"] = "Укажите название компании"
    elif len(values["name"]) > 200:
        errors["name"] = "Слишком длинное название"

    okpd2 = _lines(values["okpd2"])
    bad_codes = [code for code in okpd2 if not OKPD2_RE.match(code)]
    if bad_codes:
        errors["okpd2"] = (
            f"Неверный формат кода: {', '.join(bad_codes)} (пример: 62.01 или 81.21.10)"
        )

    nmck: dict[str, Decimal | None] = {}
    for key in ("nmck_min", "nmck_max"):
        nmck[key] = parse_money(values[key]) if values[key] else None
        if values[key] and (nmck[key] is None or nmck[key] < 0):
            errors[key] = "Введите сумму в рублях"
    if nmck.get("nmck_min") and nmck.get("nmck_max") and nmck["nmck_min"] > nmck["nmck_max"]:
        errors["nmck_max"] = "Верхняя граница меньше нижней"

    numbers: dict[str, float | None] = {}
    limits = {
        "min_days_to_deadline": (0, 365),
        "max_bid_security_percent": (0, 100),
        "max_contract_security_percent": (0, 100),
        "score_threshold": (0, 100),
    }
    for key, (low, high) in limits.items():
        raw = values[key].replace(',', '.')
        if not raw:
            numbers[key] = None
            continue
        try:
            numbers[key] = float(raw)
        except ValueError:
            errors[key] = "Введите число"
            continue
        if not low <= numbers[key] <= high:
            errors[key] = f"Допустимо от {low} до {high}"

    laws = [law for law in values["laws"] if law in {item.value for item in Law}]
    if errors:
        return ProfileForm(values, errors)

    try:
        profile = CompanyProfile(
            id=profile_id,
            name=values["name"] or "preview",
            niche=values["niche"],
            description=values["description"],
            okpd2=okpd2,
            keywords=_lines(values["keywords"]),
            stop_words=_lines(values["stop_words"]),
            regions=sorted(set(values["regions"])),
            laws=[Law(law) for law in laws],
            nmck_min=nmck["nmck_min"],
            nmck_max=nmck["nmck_max"],
            min_days_to_deadline=int(numbers["min_days_to_deadline"] or 0),
            capabilities=_lines(values["capabilities"]),
            constraints=Constraints(
                max_bid_security_percent=numbers["max_bid_security_percent"],
                max_contract_security_percent=numbers["max_contract_security_percent"],
            ),
            score_threshold=int(
                numbers["score_threshold"] if numbers["score_threshold"] is not None else 70
            ),
        )
    except ValidationError as exc:
        for err in exc.errors():
            errors[str(err["loc"][0])] = err["msg"]
        return ProfileForm(values, errors)
    return ProfileForm(values, errors, profile)


@dataclass
class Preview:
    total: int
    passed: list[Tender]
    passed_last_week: int
    breakdown: list[tuple[str, int]]  # (label, count), most common first
    no_category: bool

    @property
    def sample(self) -> list[Tender]:
        return self.passed[:PREVIEW_SAMPLE]


def preview(profile: CompanyProfile, tenders: list[Tender], now: datetime) -> Preview:
    """Rules-only dry run over open tenders: instant, no LLM calls."""
    passed: list[Tender] = []
    codes: Counter[str] = Counter()
    for tender in tenders:
        result = prefilter(tender, profile, now)
        if result.passed:
            passed.append(tender)
        else:
            codes.update(set(result.rejection_codes))
    week_ago = now - timedelta(days=7)
    return Preview(
        total=len(tenders),
        passed=sorted(passed, key=lambda t: t.deadline_at),
        passed_last_week=sum(1 for t in passed if t.published_at >= week_ago),
        breakdown=[(REJECTION_LABELS[code], count) for code, count in codes.most_common()],
        no_category=not (profile.okpd2 or profile.keywords),
    )
