"""Tariff hypotheses for the pilot (team financial model, 2026-12-02).

Not an offer and not billing: the prototype takes no payments. Every feature carries
a flag whether the prototype already does it, so the page cannot promise more than
the product shows (see docs/prototype-limitations.md).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Feature:
    text: str
    in_prototype: bool
    note: str = ""  # how the prototype differs, if it does


@dataclass(frozen=True)
class Tariff:
    id: str
    name: str
    price: int  # rubles
    period: str  # "мес." or "разово"
    features: tuple[Feature, ...]


TARIFFS: tuple[Tariff, ...] = (
    Tariff(
        "basic",
        "Basic",
        1490,
        "мес.",
        (
            Feature("Агрегатор закупок", False, "в прототипе — закупки, собранные вручную"),
            Feature("Поиск и фильтры", True),
            Feature("Избранное", True),
            Feature("Уведомления", True, "почта и Telegram, на реальных сервисах не проверены"),
        ),
    ),
    Tariff(
        "ai-pro",
        "AI Pro",
        2990,
        "мес.",
        (
            Feature("Полный агрегатор", False, "интеграций с площадками нет"),
            Feature("Профиль компании", True),
            Feature("Подбор закупок под профиль", True, "объяснимые правила, а не ИИ"),
            Feature(
                "Анализ документации", True, "выжимка с цитатами, проверена на тестовой модели"
            ),
            Feature("Оценка требований и рисков", True),
        ),
    ),
    Tariff(
        "bid-support",
        "Сопровождение заявки",
        4990,
        "разово",
        (
            Feature("Помощь специалиста", False, "в прототипе — заявка команде"),
            Feature("Проверка требований", True, "чек-лист и пункты ручной проверки"),
            Feature("Подготовка и проверка документов в согласованном объёме", False),
        ),
    ),
    Tariff(
        "market-entry",
        "Выход на рынок",
        24990,
        "разово",
        (
            Feature("Оценка готовности компании", False),
            Feature("Подбор площадок", True),
            Feature("Помощь с регистрацией", False),
            Feature("Сопровождение первых двух заявок", False),
        ),
    ),
)

TARIFFS_BY_ID = {tariff.id: tariff for tariff in TARIFFS}


def rubles(value: int) -> str:
    return f"{value:,}".replace(",", " ") + " ₽"
