"""RawTender -> Tender. Tolerant to the formatting quirks of real notices."""

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from tenders.config import MSK
from tenders.models import DocumentRef, Law, Requirement, Tender
from tenders.sources.base import RawTender

_LAW_PATTERNS = (
    (re.compile(r"44"), Law.FZ44),
    (re.compile(r"223"), Law.FZ223),
)


class NormalizationError(ValueError):
    pass


def parse_law(value: Any) -> Law:
    text = str(value or "").strip()
    for pattern, law in _LAW_PATTERNS:
        if pattern.search(text):
            return law
    return Law.COMMERCIAL


def parse_money(value: Any) -> Decimal | None:
    """'2 400 000,50 руб.' -> Decimal('2400000.50')."""
    if value is None or value == "":
        return None
    if isinstance(value, int | float | Decimal):
        return Decimal(str(value))
    text = re.sub(r"[^\d,.\-]", "", str(value).replace("\xa0", ""))
    if text.count(',') == 1 and text.count('.') == 0:
        text = text.replace(',', '.')
    else:
        text = text.replace(',', "")
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def parse_percent(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, int | float):
        return float(value)
    match = re.search(r"\d+(?:[.,]\d+)?", str(value))
    return float(match.group().replace(',', '.')) if match else None


def parse_datetime(value: Any) -> datetime:
    """ISO datetime; naive values are treated as Moscow time (EIS convention)."""
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value).strip())
        except ValueError as exc:
            raise NormalizationError(f"bad datetime: {value!r}") from exc
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=MSK)


def parse_okpd2(value: Any) -> list[str]:
    """Accept ['62.01.11.000'] or [{'code': ...}]; keep codes without trailing zero groups."""
    codes: list[str] = []
    for item in value or []:
        code = item.get("code") if isinstance(item, dict) else item
        if not code:
            continue
        code = re.sub(r"(\.000)+$", "", str(code).strip())
        if code not in codes:
            codes.append(code)
    return codes


def normalize(raw: RawTender) -> Tender:
    p = raw.payload
    try:
        customer = p["customer"]
        region = p.get("region") or {}
        return Tender(
            source=raw.source,
            number=str(p["number"]),
            law=parse_law(p.get("law")),
            title=" ".join(str(p["title"]).split()),
            description=" ".join(str(p.get("description", "")).split()),
            customer=customer["name"] if isinstance(customer, dict) else str(customer),
            region_code=str(region["code"]) if region.get("code") else None,
            region_name=region.get("name"),
            okpd2=parse_okpd2(p.get("okpd2")),
            nmck=parse_money(p.get("nmck")),
            currency=p.get("currency", "RUB"),
            published_at=parse_datetime(p["published_at"]),
            deadline_at=parse_datetime(p["deadline_at"]) if p.get("deadline_at") else None,
            method=p.get("method", ""),
            bid_security_percent=parse_percent(p.get("bid_security")),
            contract_security_percent=parse_percent(p.get("contract_security")),
            url=p.get("url"),
            documents=[DocumentRef(**doc) for doc in raw.documents],
            status=p.get("status", "open"),
            synthetic=bool(p.get("synthetic", False)),
            platform=p.get("platform", ""),
            category=p.get("category") or _guess_category(p),
            price_min=parse_money(p.get("price_min")),
            price_text=p.get("price_text", ""),
            remote=p.get("remote"),
            requirements=[
                Requirement(text=r) if isinstance(r, str) else Requirement(**r)
                for r in p.get("requirements", [])
            ],
            warnings=list(p.get("warnings", [])),
            gaps=list(p.get("gaps", [])),
            source_note=p.get("source_note", ""),
        )
    except KeyError as exc:
        raise NormalizationError(f"{raw.source}:{raw.external_id}: missing field {exc}") from exc


def _guess_category(payload: dict) -> str:
    """Kind of work when the source does not say it (used by the "Специализация" filter)."""
    from tenders.matching import detect_categories  # local: matching imports pipeline modules

    found = detect_categories(f"{payload.get('title', '')} {payload.get('description', '')}")
    return found[0] if found else ""
