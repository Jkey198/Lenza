# Graph Report - tenders  (2026-12-02)

## Corpus Check
- 210 files · ~56,673 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 3, .example 1, .ini 1)

## Summary
- 1678 nodes · 3514 edges · 155 communities (128 shown, 27 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 335 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5796af1d`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- models.py
- make_tender
- repo.py
- normalize.py
- Tender
- app
- LLMTask
- documents.py
- app.py
- run_once
- example.yaml
- cleaning.yaml
- events-video.yaml
- infosec.yaml
- it-dev.yaml
- htmx-2.0.4.min.js
- deps.py
- editor.py
- Settings
- Идея продукта
- Tenders — контекст проекта для Claude Code
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Техническое задание
- Карта клиентского пути (CJM) — «как будет»
- run.py
- search.py
- Проект договора
- Проект договора
- Проект договора
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- Проект контракта
- norm
- MVP (несколько дней)
- Профиль компании = фильтр категории
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- Требования к содержанию и составу заявки
- webstudio.yaml
- Конкуренты (проверить актуальные тарифы и функции перед интервью с клиентами)
- summary_v1.md
- first-prompt.md
- team.md
- tenders
- search_tenders
- cli.py
- Сценарий тестирования прототипа
- config.py
- conftest.py
- matching.py
- gen_samples.py
- pages.py
- session
- Техническое задание
- LocalSamplesSource
- Требования к содержанию и составу заявки
- test_site.py
- pytest
- test_notifications.py
- tenders/support.py
- Tenders
- Источники данных
- web/support.py
- match
- sqlalchemy
- test_support.py
- Бэклог MVP
- profiles.py
- dataclasses
- test_pipeline.py

## God Nodes (most connected - your core abstractions)
1. `CompanyProfile` - 51 edges
2. `Tender` - 42 edges
3. `match()` - 34 edges
4. `Settings` - 34 edges
5. `session()` - 29 edges
6. `search_tenders()` - 29 edges
7. `ne()` - 28 edges
8. `make_tender()` - 27 edges
9. `De()` - 27 edges
10. `se()` - 27 edges

## Surprising Connections (you probably didn't know these)
- `День 3` --references--> `LLMProvider`  [INFERRED]
  docs/tasks.md → src/tenders/llm/base.py
- `Где лежат данные` --references--> `LocalSamplesSource`  [INFERRED]
  docs/demo-data.md → src/tenders/sources/local.py
- `LLM` --references--> `ground()`  [EXTRACTED]
  README.md → src/tenders/pipeline/summarize.py
- `Журнал решений` --references--> `LocalSamplesSource`  [INFERRED]
  docs/decisions.md → src/tenders/sources/local.py
- `День 1` --references--> `LocalSamplesSource`  [INFERRED]
  docs/tasks.md → src/tenders/sources/local.py

## Import Cycles
- 2-file cycle: `src/tenders/db/base.py -> src/tenders/db/tables.py -> src/tenders/db/base.py`

## Communities (155 total, 27 thin omitted)

### Community 0 - "models.py"
Cohesion: 0.16
Nodes (15): Constraints, DocumentRef, Requirement, SourceRef, SummaryDraft, SummaryItem, _find_chunk(), ground() (+7 more)

### Community 1 - "make_tender"
Cohesion: 0.21
Nodes (14): _fmt_money(), prefilter(), make_tender(), test_rejection_codes(), test_deadline_too_close(), test_empty_profile_accepts_everything(), test_keyword_alone_is_enough(), test_nmck_range() (+6 more)

### Community 2 - "repo.py"
Cohesion: 0.08
Nodes (34): Base, confirm_subscription(), delete_profile(), enqueue_notification(), get_latest_summary(), get_mark(), get_participation(), get_profile_row() (+26 more)

### Community 3 - "normalize.py"
Cohesion: 0.13
Nodes (10): NormalizationError, normalize(), parse_datetime(), parse_law(), parse_money(), parse_okpd2(), parse_percent(), RawTender (+2 more)

### Community 4 - "Tender"
Cohesion: 0.13
Nodes (9): get_score(), save_match(), tender_search_text(), upsert_tender(), SearchItem, ScoreRow, PrefilterResult, Tender (+1 more)

### Community 5 - "app"
Cohesion: 0.06
Nodes (40): build, condition, depends_on, env_file, environment, healthcheck, ports, volumes (+32 more)

### Community 6 - "LLMTask"
Cohesion: 0.12
Nodes (6): ask_json(), LLMError, LLMTask, make_llm(), GigaChat, YandexGPT

### Community 7 - "documents.py"
Cohesion: 0.15
Nodes (17): DocChunk, _docx_sections(), extract_chunks(), extract_tender_chunks(), _is_heading(), _pdf_sections(), resolve_document(), _split_long() (+9 more)

### Community 8 - "app.py"
Cohesion: 0.08
Nodes (13): Аудит прототипа (раздел 1 плана адаптации), _enable_sqlite_fk(), init_db(), make_engine(), make_session_factory(), SchemaOutdated, create_app(), _setup_logging() (+5 more)

### Community 9 - "run_once"
Cohesion: 0.31
Nodes (4): ensure_seeded(), make_source(), rescore(), run_once()

### Community 10 - "example.yaml"
Cohesion: 0.12
Nodes (16): capabilities, constraints, max_bid_security_percent, max_contract_security_percent, description, keywords, laws, min_days_to_deadline (+8 more)

### Community 11 - "cleaning.yaml"
Cohesion: 0.12
Nodes (15): capabilities, constraints, max_bid_security_percent, max_contract_security_percent, description, keywords, min_days_to_deadline, name (+7 more)

### Community 12 - "events-video.yaml"
Cohesion: 0.12
Nodes (15): capabilities, constraints, max_bid_security_percent, max_contract_security_percent, description, keywords, min_days_to_deadline, name (+7 more)

### Community 13 - "infosec.yaml"
Cohesion: 0.12
Nodes (15): capabilities, constraints, max_bid_security_percent, max_contract_security_percent, description, keywords, min_days_to_deadline, name (+7 more)

### Community 14 - "it-dev.yaml"
Cohesion: 0.12
Nodes (15): capabilities, constraints, max_bid_security_percent, max_contract_security_percent, description, keywords, min_days_to_deadline, name (+7 more)

### Community 15 - "htmx-2.0.4.min.js"
Cohesion: 0.08
Nodes (101): A(), ae(), an(), at(), B(), be(), bn(), bt() (+93 more)

### Community 16 - "deps.py"
Cohesion: 0.06
Nodes (24): Адаптация 2026-12-01: площадки и объяснимая оценка, Архитектура, Ключевые принципы, Сайт (после итерации «сайт как основа»), Сопровождение (2026-12-02), Структура репозитория, get_profile(), normalize_email() (+16 more)

### Community 17 - "editor.py"
Cohesion: 0.07
Nodes (26): _lines(), _num(), parse_profile_form(), preview(), Preview, profile_to_values(), ProfileForm, slugify() (+18 more)

### Community 18 - "Settings"
Cohesion: 0.09
Nodes (18): Settings, list_profiles(), _row_to_profile(), CompanyProfile, ConsoleSender, Email, EmailSender, make_sender() (+10 more)

### Community 19 - "Идея продукта"
Cohesion: 0.25
Nodes (7): Для кого (сегменты), Идея продукта, Кандидаты в нишу, Монетизация (после MVP), Проблема, Решение, Ценность vs конкуренты

### Community 20 - "Tenders — контекст проекта для Claude Code"
Cohesion: 0.29
Nodes (6): Tenders — контекст проекта для Claude Code, Контекст команды, Открытые решения (спросить у команды, если не зафиксировано в docs/decisions.md), Правила работы, Текущий статус, Что строим

### Community 21 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 22 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 23 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 24 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 25 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 26 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 27 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 28 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 29 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 30 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 31 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 32 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 33 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 34 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 35 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 36 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 37 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 38 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 39 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 40 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 41 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 42 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 43 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 44 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 45 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём услуг, 3. Сроки, 4. Требования к исполнителю, 5. Порядок приёмки, Техническое задание

### Community 46 - "Карта клиентского пути (CJM) — «как будет»"
Cohesion: 0.29
Nodes (6): ① Персона, ② Фокус внимания, ④ Стадии и ③ шаги, ⑤ Описание, ⑥ раскадровка и ⑦ эмоции по шагам, Карта клиентского пути (CJM) — «как будет», Что из карты уже есть в MVP

### Community 47 - "run.py"
Cohesion: 0.16
Nodes (12): Технические решения по умолчанию (можно пересмотреть — фиксировать в docs/decisions.md), Журнал решений, LLMProvider, ChunkCache, ingest(), PipelineReport, process_profile(), ProfileReport (+4 more)

### Community 48 - "search.py"
Cohesion: 0.16
Nodes (15): is_open(), open_tenders(), ranked_tenders(), row_to_tender(), to_utc(), touch_viewed(), feed_stats(), FeedStats (+7 more)

### Community 49 - "Проект договора"
Cohesion: 0.33
Nodes (5): 1. Предмет договора, 4. Порядок оплаты, 5. Обеспечение исполнения договора, 7. Ответственность сторон, Проект договора

### Community 50 - "Проект договора"
Cohesion: 0.33
Nodes (5): 1. Предмет договора, 4. Порядок оплаты, 5. Обеспечение исполнения договора, 7. Ответственность сторон, Проект договора

### Community 51 - "Проект договора"
Cohesion: 0.33
Nodes (5): 1. Предмет договора, 4. Порядок оплаты, 5. Обеспечение исполнения договора, 7. Ответственность сторон, Проект договора

### Community 52 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 53 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 54 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 55 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 56 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 57 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 58 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 59 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 60 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 61 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 62 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 63 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 64 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 65 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 66 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 67 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 68 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 69 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 70 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 71 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 72 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 73 - "Проект контракта"
Cohesion: 0.33
Nodes (5): 1. Предмет контракта, 4. Порядок оплаты, 5. Обеспечение исполнения контракта, 7. Ответственность сторон, Проект контракта

### Community 74 - "norm"
Cohesion: 0.13
Nodes (9): FakeLLM, detect_technologies(), _Sources, format_chunks(), weight(), contains(), norm(), split_sentences() (+1 more)

### Community 75 - "MVP (несколько дней)"
Cohesion: 0.33
Nodes (5): MVP (несколько дней), Входит, Критерии готовности, Не входит в MVP, Цель демо

### Community 76 - "Профиль компании = фильтр категории"
Cohesion: 0.33
Nodes (5): Блоки профиля (форма на сайте), Демо-профили (синтетические), Как работает фильтр, Поля (старый формат YAML, всё ещё поддерживается), Профиль компании = фильтр категории

### Community 77 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 78 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 79 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 80 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 81 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 82 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 83 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 84 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 85 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 86 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 87 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 88 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 89 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 90 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 91 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 92 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 93 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 94 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 95 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 96 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 97 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 98 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 99 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 100 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 101 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 102 - "webstudio.yaml"
Cohesion: 0.08
Nodes (23): constraints, max_bid_security_percent, max_contract_security_percent, customer_types, description, employees, experience_years, industry (+15 more)

### Community 113 - "search_tenders"
Cohesion: 0.14
Nodes (15): search_tenders(), SearchResult, _status_filter(), TenderQuery, Law, MarkStatus, numbers(), test_delete_profile_removes_derived_rows() (+7 more)

### Community 115 - "cli.py"
Cohesion: 0.18
Nodes (9): main(), _now(), EvalReport, evaluate_labels(), export_labels(), Label, load_labels(), Mismatch (+1 more)

### Community 116 - "Сценарий тестирования прототипа"
Cohesion: 0.08
Nodes (20): Где лежат данные, Демонстрационные данные (раздел 6 плана адаптации), Как собраны реальные закупки, Набор закупок, Данные, Исследование, Ограничения прототипа, Оценка соответствия (+12 more)

### Community 117 - "config.py"
Cohesion: 0.18
Nodes (3): run_migrations_offline(), run_migrations_online(), get_settings()

### Community 118 - "conftest.py"
Cohesion: 0.33
Nodes (6): llm(), loaded(), now(), profile(), profiles(), settings()

### Community 119 - "matching.py"
Cohesion: 0.10
Nodes (13): Check, Criterion, _days_label(), detect_categories(), Evidence, add(), money(), profile_categories() (+5 more)

### Community 120 - "gen_samples.py"
Cohesion: 0.33
Nodes (5): application_doc(), contract_doc(), main(), notice(), tz_doc()

### Community 121 - "pages.py"
Cohesion: 0.12
Nodes (17): get_sources(), get_tender(), recommend(), is_partial(), parse_query(), remember_company(), all_tenders(), feed() (+9 more)

### Community 122 - "session"
Cohesion: 0.10
Nodes (22): build_router(), do_subscribe(), list_profiles(), profiles_by_id(), start(), subscribe(), top(), unsubscribe() (+14 more)

### Community 123 - "Техническое задание"
Cohesion: 0.33
Nodes (5): 1. Предмет закупки, 2. Объём работ, 3. Сроки, 4. Требования к исполнителю, Техническое задание

### Community 124 - "LocalSamplesSource"
Cohesion: 0.19
Nodes (8): День 2, LocalSamplesSource, test_local_source_reads_all_samples(), test_local_source_since_filter(), test_normalize_real_tender_without_deadline(), test_normalize_sample(), test_parse_money(), test_real_tenders_keep_their_sources()

### Community 125 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 126 - "test_site.py"
Cohesion: 0.10
Nodes (3): client(), test_sources_drive_the_feed(), ws()

### Community 128 - "pytest"
Cohesion: 0.14
Nodes (6): extract_json(), Reply, ScriptedLLM, test_ask_json_gives_up(), test_ask_json_retries_on_invalid_reply(), test_extract_json_from_fenced_reply()

### Community 129 - "test_notifications.py"
Cohesion: 0.07
Nodes (12): test_new_form_prefilled_from_filters(), test_mark_via_htmx_and_toggle_off(), client(), confirm_link(), sender(), test_digest_and_html_escaping(), test_double_opt_in_flow(), test_normalize_email() (+4 more)

### Community 132 - "tenders/support.py"
Cohesion: 0.20
Nodes (11): MatchResult, build_plan(), cover_letter(), _evidence(), ParticipationPlan, PlanItem, Readiness, readiness() (+3 more)

### Community 133 - "Tenders"
Cohesion: 0.25
Nodes (7): Docker, LLM, Tenders, Быстрый старт без Docker (SQLite), Документы, Разработка, Уведомления

### Community 134 - "Источники данных"
Cohesion: 0.33
Nodes (5): ЕИС (zakupki.gov.ru) — госзакупки по 44-ФЗ и 223-ФЗ, Источники данных, Классификаторы, План Б для MVP, Электронные торговые площадки и коммерческие торги

### Community 137 - "web/support.py"
Cohesion: 0.29
Nodes (5): _context(), save_letter(), save_outcome(), support_page(), toggle_item()

### Community 142 - "match"
Cohesion: 0.26
Nodes (11): match(), Verdict, site(), test_budget_above_company_is_a_financial_limit(), test_good_site_fits_with_explanation(), test_licence_is_a_stop_factor_regardless_of_score(), test_licence_present_is_a_reason(), test_missing_technologies_and_portfolio() (+3 more)

### Community 143 - "sqlalchemy"
Cohesion: 0.22
Nodes (6): upgrade(), downgrade(), upgrade(), downgrade(), upgrade(), upgrade()

### Community 144 - "test_support.py"
Cohesion: 0.33
Nodes (7): ids(), plan_for(), test_commercial_plan(), test_cover_letter_uses_only_known_facts(), test_open_questions_become_manual_checks(), test_readiness_counts_required_items(), test_state_procurement_plan_and_stop_factor()

### Community 145 - "Бэклог MVP"
Cohesion: 0.22
Nodes (8): Адаптация прототипа (план участника №4, 2026-12-01), Бэклог MVP, День 1, День 3, День 4, Итерация «сайт как основа» (2026-11-30), План разработки и защиты (участник №4, 2026-12-02), После MVP

### Community 146 - "profiles.py"
Cohesion: 0.33
Nodes (3): load_profile(), load_profiles(), profile_hash()

### Community 148 - "test_pipeline.py"
Cohesion: 0.60
Nodes (5): run(), test_end_to_end_on_samples(), test_eval_on_synthetic_labels(), test_notifications_only_for_subscribers(), test_second_run_is_idempotent_and_cached()

## Knowledge Gaps
- **1 isolated node(s):** `tenders`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 846 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `CompanyProfile` connect `Settings` to `models.py`, `make_tender`, `repo.py`, `Tender`, `tenders/support.py`, `run_once`, `match`, `run.py`, `deps.py`, `editor.py`, `profiles.py`, `cli.py`, `conftest.py`, `matching.py`, `pages.py`, `session`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Are the 23 inferred relationships involving `CompanyProfile` (e.g. with `format_digest()` and `format_profiles()`) actually correct?**
  _`CompanyProfile` has 23 INFERRED edges - model-reasoned connections that need verification._
- **What connects `tenders` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `repo.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08145363408521303 - nodes in this community are weakly interconnected._
- **Why does `Tender` connect `Tender` to `models.py`, `make_tender`, `repo.py`, `normalize.py`, `tenders/support.py`, `LLMTask`, `documents.py`, `norm`, `MVP (несколько дней)`, `match`, `run.py`, `search.py`, `editor.py`, `matching.py`, `pages.py`, `session`, `LocalSamplesSource`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `Tender` (e.g. with `Входит` and `День 2`) actually correct?**
  _`Tender` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `normalize.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12643678160919541 - nodes in this community are weakly interconnected._