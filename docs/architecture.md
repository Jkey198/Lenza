# Архитектура

```
TenderSource (адаптеры: EisSource, LocalSamplesSource, ...)
        │  fetch_new(since) -> list[RawTender]
        ▼
Normalizer  -> Tender (pydantic) -> PostgreSQL
        ▼
Prefilter (правила: ОКПД2, ключевые/стоп-слова, регион, НМЦК, сроки; + эмбеддинги pgvector)
        ▼
RelevanceScorer (LLMProvider) -> score 0–100, reasons[], red_flags[]
        ▼
DocumentPipeline: скачать -> извлечь текст (pdf/docx/xlsx) -> чанки -> Summarizer (LLMProvider)
        ▼
Delivery: Сайт (FastAPI + Jinja2 + HTMX) — основной интерфейс
          уведомления: почта (outbox в app) | Telegram (outbox в bot)
Scheduler (APScheduler): загрузка каждые N минут, ежедневная сводка
```

## Структура репозитория
```
src/tenders/
  config.py            # pydantic-settings, .env
  models.py            # Tender, CompanyProfile, Score, Summary
  db/                  # SQLAlchemy модели, сессии; миграции в alembic/
  sources/base.py      # TenderSource
  sources/local.py     # LocalSamplesSource
  sources/eis.py       # EisSource (после T1)
  pipeline/normalize.py
  pipeline/prefilter.py
  pipeline/scoring.py
  pipeline/documents.py  # извлечение текста
  pipeline/summarize.py
  llm/base.py          # LLMProvider
  llm/yandexgpt.py, llm/gigachat.py, llm/fake.py
  web/                 # FastAPI app, шаблоны
  bot/                 # aiogram
  scheduler.py         # фактически: APScheduler в lifespan web/app.py, рассылка — в bot/main.py
  services.py          # сборка зависимостей из настроек (источник, профили, LLM)
  evaluation.py        # сравнение вердиктов с разметкой (tenders eval)
  cli.py               # tenders init-db | run-once | eval | top
  text.py              # нормализация текста для фильтров и проверки цитат
profiles/              # профили компаний (YAML)
data/samples/          # образцы закупок (не коммитить большие файлы)
tests/
docker-compose.yml, Dockerfile, .env.example, pyproject.toml
```

## Ключевые принципы
- Каждый этап — чистая функция/класс с понятным входом и выходом, тестируется отдельно.
- LLM-ответы — строго в JSON по схеме (pydantic), с валидацией и повтором при ошибке.
- Кэшировать результаты LLM по (tender_id, profile_id, версия промпта), чтобы не платить дважды.
- Промпты хранить в файлах (src/tenders/prompts/), версионировать.

## Сопровождение (2026-12-02)
- `support.py` — план участия по правилам: документы (по закону, площадке, найденным требованиям), шаги, ручные проверки, демо-напоминание, расчёт готовности, черновик письма по шаблону.
- Прогресс хранится в `participation_plans`: отмеченные пункты, отредактированное письмо, результат и обратная связь (миграция 0004).
- Страница `/tenders/{id}/support` (`web/support.py`): отметки и письмо через HTMX, OOB-обновление блока готовности.

## Доработки по CustDev (2026-12-02, docs/custdev.md)
- `matching.py`: требование об опыте по сумме договора (`CONTRACT_SUM`, `CONTRACT_PCT`) → стоп-фактор; оплата после приёмки и штрафы (`PAYMENT_DELAY`, `PENALTY`) → риски; профили без технологий сравниваются по услугам (`service_hits`).
- Выжимка: поле `payment`, промпт `summary_v2`.
- `pricing.py` + `GET /pricing` — гипотезы тарифов; `POST /tenders/{id}/support/help` — письмо команде (`TEAM_EMAIL`), без хранения.
- `pilot.py` + `tenders pilot-report` — минуты от открытия разбора до решения по `tender_marks`.

## Адаптация 2026-12-01: площадки и объяснимая оценка
- `matching.py` — оценка соответствия: 6 взвешенных критериев, 3 вердикта, стоп-факторы, подтверждения (цитата + источник). Заменила LLM-оценку в `pipeline/scoring.py`. Пересчитывается при каждом прогоне.
- `platforms.py` — каталог площадок и правила рекомендаций; выбранные компанией источники хранятся в `profiles.sources`.
- Закупка получила поля `platform`, `category`, `remote`, `requirements`, `warnings`, `gaps`, `source_note`; срок подачи стал необязательным (миграция 0003).
- Страницы: `/` (главная компании), `/profiles/{id}` (лента), `/profiles/{id}/platforms`, `/profiles/{id}/edit`, `/tenders/{id}` (анализ). Текущая компания — cookie `company`.

## Сайт (после итерации «сайт как основа»)
- `web/app.py` — фабрика приложения, планировщик (загрузка, отправка писем, сводка); `web/deps.py` — шаблоны, сессии, разбор фильтров.
- `web/pages.py` — дашборд `/`, подборка `/profiles/{id}`, «Все закупки» `/tenders`, карточка и отметки; `web/editor.py` — создание/правка/удаление профиля, превью `/profiles/preview`, статус пересчёта; `web/notifications.py` — подписки; `web/api.py` — `/health`, `/api/tenders`.
- Фильтры — один GET-запрос (`db/search.py::TenderQuery`): полная страница при обычном запросе и только фрагмент `#results` при `HX-Request`, поэтому URL с фильтрами можно отправить коллеге.
- Профили и отметки хранятся в БД (`profiles`, `tender_marks`); правка профиля запускает фоновый пересчёт только этого профиля (`pipeline/run.py::rescore_profile`).
- Уведомления: таблицы `subscriptions` и `notifications` с полем `channel` (`email` | `telegram`); пайплайн ставит в очередь, письма отправляет app (`notify/emails.py`), Telegram — бот.
