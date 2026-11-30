# Graph Report - tenders  (2026-11-30)

## Corpus Check
- 187 files · ~40,768 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 3, .example 1, .ini 1)

## Summary
- 1472 nodes · 3072 edges · 143 communities (122 shown, 21 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 320 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- models.py
- make_tender
- repo.py
- normalize.py
- profiles.py
- app
- LLMTask
- documents.py
- main.py
- services.py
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
- scoring_v1.md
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
- scoring.py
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
- Архитектура
- Конкуренты (проверить актуальные тарифы и функции перед интервью с клиентами)
- summary_v1.md
- first-prompt.md
- team.md
- tenders
- search.py
- evaluation.py
- test_llm_scoring.py
- LLMProvider
- conftest.py
- sqlalchemy
- CompanyProfile
- pages.py
- session
- norm
- LocalSamplesSource
- notifications.py
- api.py
- TenderMarkRow
- test_notifications.py
- local.py
- tables.py
- test_normalize.py
- Tenders
- Источники данных

## God Nodes (most connected - your core abstractions)
1. `CompanyProfile` - 47 edges
2. `Tender` - 39 edges
3. `Settings` - 32 edges
4. `ne()` - 28 edges
5. `search_tenders()` - 27 edges
6. `se()` - 27 edges
7. `ue()` - 27 edges
8. `De()` - 27 edges
9. `e()` - 26 edges
10. `run_once()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `День 3` --references--> `LLMProvider`  [INFERRED]
  docs/tasks.md → src/tenders/llm/base.py
- `Входит` --references--> `Tender`  [INFERRED]
  docs/mvp.md → src/tenders/models.py
- `День 2` --references--> `Tender`  [INFERRED]
  docs/tasks.md → src/tenders/models.py
- `Сайт (после итерации «сайт как основа»)` --references--> `notifications()`  [INFERRED]
  docs/architecture.md → src/tenders/web/notifications.py
- `Технические решения по умолчанию (можно пересмотреть — фиксировать в docs/decisions.md)` --references--> `LLMProvider`  [INFERRED]
  CLAUDE.md → src/tenders/llm/base.py

## Import Cycles
- 2-file cycle: `src/tenders/db/base.py -> src/tenders/db/tables.py -> src/tenders/db/base.py`

## Communities (143 total, 21 thin omitted)

### Community 0 - "models.py"
Cohesion: 0.19
Nodes (14): Constraints, RelevanceScore, SourceRef, Summary, SummaryDraft, SummaryItem, _find_chunk(), ground() (+6 more)

### Community 1 - "make_tender"
Cohesion: 0.19
Nodes (13): _fmt_money(), prefilter(), make_tender(), test_rejection_codes(), test_deadline_too_close(), test_empty_profile_accepts_everything(), test_keyword_alone_is_enough(), test_nmck_range() (+5 more)

### Community 2 - "repo.py"
Cohesion: 0.10
Nodes (31): confirm_subscription(), delete_profile(), enqueue_notification(), get_latest_summary(), get_subscription(), get_summary(), get_tender(), is_rescoring() (+23 more)

### Community 3 - "normalize.py"
Cohesion: 0.23
Nodes (8): NormalizationError, normalize(), parse_datetime(), parse_law(), parse_money(), parse_okpd2(), parse_percent(), test_parse_misc()

### Community 4 - "profiles.py"
Cohesion: 0.17
Nodes (8): application_doc(), contract_doc(), main(), notice(), tz_doc(), load_profile(), load_profiles(), profile_hash()

### Community 5 - "app"
Cohesion: 0.06
Nodes (40): build, condition, depends_on, env_file, environment, healthcheck, ports, volumes (+32 more)

### Community 6 - "LLMTask"
Cohesion: 0.15
Nodes (5): LLMError, LLMTask, make_llm(), GigaChat, YandexGPT

### Community 7 - "documents.py"
Cohesion: 0.16
Nodes (16): DocumentRef, _docx_sections(), extract_chunks(), extract_tender_chunks(), _is_heading(), _pdf_sections(), resolve_document(), _split_long() (+8 more)

### Community 8 - "main.py"
Cohesion: 0.09
Nodes (11): run_migrations_offline(), run_migrations_online(), main(), run_bot(), main(), _now(), get_settings(), _enable_sqlite_fk() (+3 more)

### Community 9 - "services.py"
Cohesion: 0.11
Nodes (8): ensure_seeded(), get_profiles(), run_once(), create_app(), client(), client(), client(), client()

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
Cohesion: 0.13
Nodes (6): region_name(), get_session(), get_settings(), money(), parse_seen(), query_url()

### Community 17 - "editor.py"
Cohesion: 0.07
Nodes (27): get_profile_row(), _lines(), _num(), parse_profile_form(), preview(), Preview, profile_to_values(), ProfileForm (+19 more)

### Community 18 - "Settings"
Cohesion: 0.10
Nodes (17): Settings, RankedTender, subscriptions(), SubscriptionRow, ConsoleSender, Email, EmailSender, make_sender() (+9 more)

### Community 19 - "Идея продукта"
Cohesion: 0.25
Nodes (7): Для кого (сегменты), Идея продукта, Кандидаты в нишу, Монетизация (после MVP), Проблема, Решение, Ценность vs конкуренты

### Community 20 - "Tenders — контекст проекта для Claude Code"
Cohesion: 0.25
Nodes (7): Tenders — контекст проекта для Claude Code, Контекст команды, Открытые решения (спросить у команды, если не зафиксировано в docs/decisions.md), Правила работы, Текущий статус, Технические решения по умолчанию (можно пересмотреть — фиксировать в docs/decisions.md), Что строим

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
Cohesion: 0.21
Nodes (8): ChunkCache, ingest(), PipelineReport, process_profile(), ProfileReport, rescore_profile(), run_pipeline(), test_rescore_after_edit_touches_only_that_profile()

### Community 48 - "scoring_v1.md"
Cohesion: 0.29
Nodes (6): system, user, Выдержки из документации, Закупка, Профиль компании, Результат префильтра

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

### Community 74 - "scoring.py"
Cohesion: 0.13
Nodes (12): PrefilterResult, Tender, DocChunk, doc_excerpt(), evaluate_tender(), _money(), _percent(), RelevanceScorer (+4 more)

### Community 75 - "MVP (несколько дней)"
Cohesion: 0.33
Nodes (5): MVP (несколько дней), Входит, Критерии готовности, Не входит в MVP, Цель демо

### Community 76 - "Профиль компании = фильтр категории"
Cohesion: 0.40
Nodes (4): Демо-профили (синтетические), Как работает фильтр, Поля, Профиль компании = фильтр категории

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

### Community 102 - "Архитектура"
Cohesion: 0.40
Nodes (4): Архитектура, Ключевые принципы, Сайт (после итерации «сайт как основа»), Структура репозитория

### Community 113 - "search.py"
Cohesion: 0.12
Nodes (15): open_regions(), _order(), search_tenders(), SearchResult, SortKey, TenderQuery, _llm(), numbers() (+7 more)

### Community 115 - "evaluation.py"
Cohesion: 0.11
Nodes (13): EvalReport, evaluate_labels(), export_labels(), Label, load_labels(), Mismatch, test_export_labels_feeds_eval(), test_mark_via_htmx_and_toggle_off() (+5 more)

### Community 116 - "test_llm_scoring.py"
Cohesion: 0.17
Nodes (8): ask_json(), extract_json(), ScriptedLLM, test_ask_json_gives_up(), test_ask_json_retries_on_invalid_reply(), test_evaluate_uses_cache(), test_extract_json_from_fenced_reply(), test_rejected_tender_does_not_call_llm()

### Community 117 - "LLMProvider"
Cohesion: 0.22
Nodes (4): LLMProvider, Summarizer, InventingLLM, test_summarizer_never_returns_invented_facts()

### Community 118 - "conftest.py"
Cohesion: 0.14
Nodes (8): lifespan(), llm(), loaded(), now(), profile(), profiles(), session_factory(), settings()

### Community 119 - "sqlalchemy"
Cohesion: 0.36
Nodes (3): upgrade(), downgrade(), upgrade()

### Community 120 - "CompanyProfile"
Cohesion: 0.15
Nodes (7): card_url(), format_digest(), format_profiles(), format_tender(), _money(), CompanyProfile, test_bot_messages_escape_html()

### Community 121 - "pages.py"
Cohesion: 0.20
Nodes (11): list_profiles(), SearchItem, is_partial(), all_tenders(), dashboard(), _profile_or_404(), profile_tenders(), ProfileCard (+3 more)

### Community 122 - "session"
Cohesion: 0.18
Nodes (12): build_router(), do_subscribe(), list_profiles(), profiles_by_id(), start(), subscribe(), top(), unsubscribe() (+4 more)

### Community 123 - "norm"
Cohesion: 0.17
Nodes (7): FakeLLM, format_chunks(), weight(), contains(), norm(), split_sentences(), test_fake_summary_on_sample_is_grounded()

### Community 124 - "LocalSamplesSource"
Cohesion: 0.16
Nodes (12): План Б для MVP, Журнал решений, Бэклог MVP, День 1, День 2, День 3, День 4, Итерация «сайт как основа» (2026-11-30) (+4 more)

### Community 125 - "notifications.py"
Cohesion: 0.28
Nodes (8): get_profile(), normalize_email(), confirm(), notifications(), _page(), subscribe_email(), unsubscribe(), unsubscribe_page()

### Community 127 - "api.py"
Cohesion: 0.19
Nodes (3): api_tenders(), health(), parse_query()

### Community 128 - "TenderMarkRow"
Cohesion: 0.21
Nodes (6): get_mark(), set_mark(), _status_filter(), TenderMarkRow, MarkStatus, mark_tender()

### Community 129 - "test_notifications.py"
Cohesion: 0.19
Nodes (7): client(), confirm_link(), sender(), test_digest_and_html_escaping(), test_double_opt_in_flow(), test_normalize_email(), test_unsubscribe_needs_post()

### Community 131 - "tables.py"
Cohesion: 0.27
Nodes (5): Base, get_score(), save_score(), ScoreRow, utcnow()

### Community 132 - "test_normalize.py"
Cohesion: 0.29
Nodes (5): test_local_source_reads_all_samples(), test_local_source_since_filter(), test_normalize_missing_field(), test_normalize_sample(), test_parse_money()

### Community 133 - "Tenders"
Cohesion: 0.25
Nodes (7): Docker, LLM, Tenders, Быстрый старт без Docker (SQLite), Документы, Разработка, Уведомления

### Community 134 - "Источники данных"
Cohesion: 0.40
Nodes (4): ЕИС (zakupki.gov.ru) — госзакупки по 44-ФЗ и 223-ФЗ, Источники данных, Классификаторы, Электронные торговые площадки и коммерческие торги

## Knowledge Gaps
- **1 isolated node(s):** `tenders`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 747 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `CompanyProfile` connect `CompanyProfile` to `models.py`, `make_tender`, `repo.py`, `profiles.py`, `services.py`, `scoring.py`, `run.py`, `editor.py`, `Settings`, `evaluation.py`, `conftest.py`, `pages.py`, `notifications.py`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Are the 29 inferred relationships involving `CompanyProfile` (e.g. with `format_digest()` and `format_profiles()`) actually correct?**
  _`CompanyProfile` has 29 INFERRED edges - model-reasoned connections that need verification._
- **What connects `tenders` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `repo.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09528214616096208 - nodes in this community are weakly interconnected._
- **Why does `Tender` connect `scoring.py` to `models.py`, `make_tender`, `repo.py`, `normalize.py`, `MVP (несколько дней)`, `run.py`, `search.py`, `Settings`, `editor.py`, `LLMProvider`, `CompanyProfile`, `pages.py`, `norm`, `LocalSamplesSource`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `Tender` (e.g. with `Входит` and `День 2`) actually correct?**
  _`Tender` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `app` be split into smaller, more focused modules?**
  _Cohesion score 0.05975609756097561 - nodes in this community are weakly interconnected._