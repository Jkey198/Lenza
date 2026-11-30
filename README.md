# Tenders

Сайт, который находит закупки (44-ФЗ / 223-ФЗ), подходящие профилю компании, ставит каждой оценку 0–100 с причинами
и красными флагами, делает выжимку документации со ссылками на источник, а о новых подходящих закупках сообщает
на почту и в Telegram. Одной ниши у сервиса нет: что считать «нашим», задаёт профиль компании (`docs/profiles.md`).

На сайте:
- **Подборки** (`/`) — профили компаний со счётчиками «подходят / новые / срочные»;
- **подборка профиля** — список по оценке с фильтрами (поиск, закон, регион, НМЦК, сроки, оценка, отметки), URL с фильтрами можно отправить коллеге;
- **Все закупки** — поиск по всей базе без профиля и «Создать профиль из этих фильтров»;
- **редактор профиля** — форма с живым превью «сколько закупок подходит и почему отсеяны остальные», после сохранения подборка пересчитывается;
- **карточка** — оценка, красные флаги, выжимка с цитатами, отметки «в избранное / участвуем / не участвуем» с заметкой;
- **уведомления** — почта (с подтверждением подписки) и ссылка на Telegram-бота.

> Сейчас сервис работает на **синтетических** образцах (`data/samples/`, номера `SYN-…`). Живой источник данных — задача T1.

## Быстрый старт без Docker (SQLite)

```bash
uv sync
export DATABASE_URL=sqlite:///./tenders.db DEMO_TODAY=2026-11-28
uv run tenders run-once          # загрузка → префильтр → оценка → выжимка → очередь уведомлений
uv run tenders top infosec       # лучшие закупки профиля в консоли
uv run tenders eval              # совпадение с разметкой data/samples/labels.csv
uv run uvicorn tenders.web.app:create_app --factory --reload   # http://localhost:8000
uv run tenders export-labels     # отметки с сайта -> data/labels/site-labels.csv для eval
uv run tenders seed-profiles     # добавить в БД профили из profiles/*.yaml, которых там нет
```

`DEMO_TODAY` подменяет «сегодня», чтобы у образцов с фиксированными датами не истекли сроки подачи. Для реальных данных оставьте переменную пустой.

## Docker

```bash
cp .env.example .env     # необязательно: без .env поднимется с fake-LLM и без бота
docker compose up --build
```

Сервисы: `db` (Postgres 16 + pgvector), `app` (миграции Alembic, сайт на :8000, планировщик загрузки и отправка писем),
`bot` (Telegram; без `TELEGRAM_BOT_TOKEN` сразу завершается с кодом 0).

## Уведомления

- Почта: по умолчанию `EMAIL_BACKEND=console` — письма пишутся в лог. Для реальной отправки: `EMAIL_BACKEND=smtp`,
  `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM`, `WEB_BASE_URL` (ссылки в письмах).
- Telegram: `TELEGRAM_BOT_TOKEN` и `TELEGRAM_BOT_USERNAME` — на странице уведомлений появится ссылка `t.me/<бот>?start=<профиль>`.

## LLM

`LLM_PROVIDER=fake` по умолчанию: детерминированные правила, ключи не нужны. Для реальной модели задайте в `.env`:
- `LLM_PROVIDER=yandexgpt`, `YANDEX_API_KEY`, `YANDEX_FOLDER_ID`;
- `LLM_PROVIDER=gigachat`, `GIGACHAT_CREDENTIALS`, `GIGACHAT_CA_BUNDLE` (сертификат НУЦ Минцифры).

Выжимка никогда не показывает пункт без дословной цитаты из документа: это проверяется кодом (`pipeline/summarize.py::ground`).

## Разработка

```bash
uv run ruff check . && uv run ruff format --check . && uv run pytest
uv run python scripts/gen_samples.py   # пересоздать синтетические образцы
```

## Документы

- Контекст для Claude Code: `CLAUDE.md`
- Продукт и MVP: `docs/idea.md`, `docs/mvp.md`; карта клиентского пути: `docs/cjm.md` (печать: `docs/cjm.html`, `docs/cjm.pdf`)
- Архитектура: `docs/architecture.md`; профили: `docs/profiles.md`; данные: `docs/data-sources.md`
- Бэклог: `docs/tasks.md`; решения: `docs/decisions.md`; роли: `docs/team.md`
