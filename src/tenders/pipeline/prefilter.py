"""Cheap rule-based prefilter: only tenders that pass it are sent to the LLM."""

from datetime import datetime

from tenders.models import CompanyProfile, PrefilterResult, Tender
from tenders.text import norm

# machine-readable rejection reasons, used for the "why filtered out" breakdown on the site
REJECTION_LABELS: dict[str, str] = {
    "category": "нет совпадений по ОКПД2 и ключевым словам",
    "stop_words": "стоп-слова",
    "law": "закон",
    "region": "регион",
    "nmck_low": "НМЦК ниже диапазона",
    "nmck_high": "НМЦК выше диапазона",
    "deadline": "мало дней до подачи",
    "bid_security": "обеспечение заявки",
    "contract_security": "обеспечение контракта",
}


def _fmt_money(value) -> str:
    return f"{value:,.0f}".replace(',', ' ')


def prefilter(tender: Tender, profile: CompanyProfile, now: datetime) -> PrefilterResult:
    """Apply profile rules. Category = OKPD2 prefix OR keyword (customers often pick odd codes)."""
    rejections: list[str] = []
    codes: list[str] = []
    notes: list[str] = []

    def reject(code: str, text: str) -> None:
        codes.append(code)
        rejections.append(text)

    matched_okpd2 = [
        code for code in tender.okpd2 if any(code.startswith(prefix) for prefix in profile.okpd2)
    ]
    text = norm(f"{tender.title} {tender.description}")
    matched_keywords = [kw for kw in profile.keywords if norm(kw) in text]

    has_category_rules = bool(profile.okpd2 or profile.keywords)
    if has_category_rules and not (matched_okpd2 or matched_keywords):
        reject("category", REJECTION_LABELS["category"])

    title = norm(tender.title)
    hit_stop = [word for word in profile.stop_words if norm(word) in title]
    if hit_stop:
        reject("stop_words", f"стоп-слова в предмете: {', '.join(hit_stop)}")

    if profile.laws and tender.law not in profile.laws:
        reject("law", f"закон {tender.law.value} не входит в профиль")

    if profile.regions and tender.region_code not in profile.regions:
        reject("region", f"регион {tender.region_name or tender.region_code or '?'} вне профиля")

    if tender.nmck is None:
        notes.append("НМЦК не указана")
    elif profile.nmck_min is not None and tender.nmck < profile.nmck_min:
        reject("nmck_low", f"НМЦК {_fmt_money(tender.nmck)} ниже {_fmt_money(profile.nmck_min)}")
    elif profile.nmck_max is not None and tender.nmck > profile.nmck_max:
        reject("nmck_high", f"НМЦК {_fmt_money(tender.nmck)} выше {_fmt_money(profile.nmck_max)}")

    days_left = tender.days_to_deadline(now)
    if days_left is None:
        notes.append("срок подачи не указан")
    elif days_left < profile.min_days_to_deadline:
        reject(
            "deadline",
            f"до окончания подачи {max(days_left, 0):.1f} дн., "
            f"нужно не меньше {profile.min_days_to_deadline}",
        )

    limits = profile.constraints
    if (
        limits.max_bid_security_percent is not None
        and tender.bid_security_percent is not None
        and tender.bid_security_percent > limits.max_bid_security_percent
    ):
        reject(
            "bid_security",
            f"обеспечение заявки {tender.bid_security_percent:g}% > "
            f"{limits.max_bid_security_percent:g}%",
        )
    if (
        limits.max_contract_security_percent is not None
        and tender.contract_security_percent is not None
        and tender.contract_security_percent > limits.max_contract_security_percent
    ):
        reject(
            "contract_security",
            f"обеспечение контракта {tender.contract_security_percent:g}% > "
            f"{limits.max_contract_security_percent:g}%",
        )

    return PrefilterResult(
        passed=not rejections,
        matched_okpd2=matched_okpd2,
        matched_keywords=matched_keywords,
        rejections=rejections,
        rejection_codes=codes,
        notes=notes,
    )
