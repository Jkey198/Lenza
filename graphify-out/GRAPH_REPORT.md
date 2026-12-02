# Graph Report - tenders  (2026-12-02)

## Corpus Check
- 218 files · ~61,808 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 3, .example 1, .ini 1)

## Summary
- 1749 nodes · 3662 edges · 167 communities (131 shown, 36 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 383 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a4ab306f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- models.py
- make_tender
- repo.py
- normalize.py
- ScoreRow
- app
- LLMTask
- documents.py
- cli.py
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
- notifications.py
- TenderSource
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
- app.py
- Требования к содержанию и составу заявки
- test_site.py
- session
- models.py
- test_notifications.py
- web/support.py
- Tenders
- Источники данных
- test_support_site.py
- pilot_report
- match
- sqlalchemy
- tables.py
- Бэклог MVP
- CompanyProfile
- test_marks.py
- test_pipeline.py
- api_tenders
- Техническое задание
- Архитектура
- Требования к содержанию и составу заявки
- _setup_logging
- EvalReport
- summary_v2.md

## God Nodes (most connected - your core abstractions)
1. `CompanyProfile` - 51 edges
2. `match()` - 44 edges
3. `Tender` - 44 edges
4. `Settings` - 34 edges
5. `session()` - 30 edges
6. `make_tender()` - 30 edges
7. `search_tenders()` - 29 edges
8. `ne()` - 28 edges
9. `De()` - 27 edges
10. `se()` - 27 edges

## Surprising Connections (you probably didn't know these)
- `Где лежат данные` --references--> `LocalSamplesSource`  [INFERRED]
  docs/demo-data.md → src/tenders/sources/local.py
- `Доработки по CustDev (2026-12-02, docs/custdev.md)` --references--> `service_hits()`  [INFERRED]
  docs/architecture.md → src/tenders/matching.py
- `Входит` --references--> `Tender`  [INFERRED]
  docs/mvp.md → src/tenders/models.py
- `День 2` --references--> `Tender`  [INFERRED]
  docs/tasks.md → src/tenders/models.py
- `LLM` --references--> `ground()`  [EXTRACTED]
  README.md → src/tenders/pipeline/summarize.py

## Import Cycles
- 2-file cycle: `src/tenders/db/base.py -> src/tenders/db/tables.py -> src/tenders/db/base.py`

## Communities (167 total, 36 thin omitted)

### Community 0 - "models.py"
Cohesion: 0.15
Nodes (14): SourceRef, SummaryDraft, SummaryItem, _find_chunk(), ground(), load_prompt(), Prompt, InventingLLM (+6 more)

### Community 1 - "make_tender"
Cohesion: 0.13
Nodes (22): _fmt_money(), prefilter(), make_tender(), test_rejection_codes(), test_deadline_too_close(), test_empty_profile_accepts_everything(), test_keyword_alone_is_enough(), test_nmck_range() (+14 more)

### Community 2 - "repo.py"
Cohesion: 0.08
Nodes (36): Base, confirm_subscription(), delete_profile(), enqueue_notification(), get_latest_summary(), get_mark(), get_participation(), get_subscription() (+28 more)

### Community 3 - "normalize.py"
Cohesion: 0.09
Nodes (20): День 2, Law, _guess_category(), normalize(), parse_datetime(), parse_law(), parse_money(), parse_okpd2() (+12 more)

### Community 4 - "ScoreRow"
Cohesion: 0.25
Nodes (6): get_score(), RankedTender, save_match(), SearchItem, ScoreRow, PrefilterResult

### Community 5 - "app"
Cohesion: 0.06
Nodes (40): build, condition, depends_on, env_file, environment, healthcheck, ports, volumes (+32 more)

### Community 6 - "LLMTask"
Cohesion: 0.07
Nodes (14): ask_json(), extract_json(), LLMError, LLMTask, make_llm(), FakeLLM, GigaChat, YandexGPT (+6 more)

### Community 7 - "documents.py"
Cohesion: 0.16
Nodes (16): DocumentRef, _docx_sections(), extract_chunks(), extract_tender_chunks(), _is_heading(), _pdf_sections(), resolve_document(), _split_long() (+8 more)

### Community 8 - "cli.py"
Cohesion: 0.15
Nodes (8): main(), _now(), _enable_sqlite_fk(), init_db(), make_engine(), make_session_factory(), SchemaOutdated, test_outdated_local_db_gives_a_clear_error()

### Community 9 - "services.py"
Cohesion: 0.17
Nodes (7): ensure_seeded(), run_once(), create_app(), client(), client(), client(), help_client()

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
Nodes (7): region_name(), days_left(), deadline(), get_session(), get_settings(), money(), query_url()

### Community 17 - "editor.py"
Cohesion: 0.07
Nodes (26): get_profile_row(), _num(), profile_to_values(), ProfileForm, slugify(), rescore(), create_profile(), delete_profile() (+18 more)

### Community 18 - "Settings"
Cohesion: 0.19
Nodes (9): Settings, Email, confirm_email(), digest_email(), _links(), _render(), request_subscription(), send_email_digest() (+1 more)

### Community 19 - "Идея продукта"
Cohesion: 0.25
Nodes (7): Для кого (сегменты), Идея продукта, Кандидаты в нишу, Монетизация (после MVP), Проблема, Решение, Ценность vs конкуренты

### Community 20 - "Tenders — контекст проекта для Claude Code"
Cohesion: 0.15
Nodes (10): Tenders — контекст проекта для Claude Code, Контекст команды, Открытые решения (спросить у команды, если не зафиксировано в docs/decisions.md), Правила работы, Текущий статус, Технические решения по умолчанию (можно пересмотреть — фиксировать в docs/decisions.md), Что строим, Журнал решений (+2 more)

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
Cohesion: 0.19
Nodes (9): NormalizationError, ChunkCache, ingest(), PipelineReport, process_profile(), ProfileReport, rescore_profile(), run_pipeline() (+1 more)

### Community 48 - "search.py"
Cohesion: 0.14
Nodes (17): is_open(), is_rescoring(), open_tenders(), ranked_tenders(), row_to_tender(), to_utc(), touch_viewed(), feed_stats() (+9 more)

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

### Community 74 - "notifications.py"
Cohesion: 0.18
Nodes (9): get_profile(), normalize_email(), _current_company(), confirm(), notifications(), _page(), subscribe_email(), unsubscribe() (+1 more)

### Community 75 - "TenderSource"
Cohesion: 0.17
Nodes (8): План Б для MVP, MVP (несколько дней), Входит, Критерии готовности, Не входит в MVP, Цель демо, make_source(), TenderSource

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
Nodes (25): constraints, max_bid_security_percent, max_contract_security_percent, customer_types, description, employees, experience_years, industry (+17 more)

### Community 113 - "search_tenders"
Cohesion: 0.16
Nodes (13): search_tenders(), SearchResult, TenderQuery, MarkStatus, numbers(), test_delete_profile_removes_derived_rows(), test_marks_and_status_filter(), test_new_and_viewed() (+5 more)

### Community 115 - "cli.py"
Cohesion: 0.30
Nodes (6): evaluate_labels(), export_labels(), Label, load_labels(), Mismatch, test_export_labels_feeds_eval()

### Community 116 - "Сценарий тестирования прототипа"
Cohesion: 0.07
Nodes (24): CustDev: три интервью и что из них взято в прототип, Инсайты и что с ними сделано, Респонденты (смоделированные), Чего не хватает в самих интервью, Где лежат данные, Демонстрационные данные (раздел 6 плана адаптации), Как собраны реальные закупки, Набор закупок (+16 more)

### Community 117 - "config.py"
Cohesion: 0.18
Nodes (3): run_migrations_offline(), run_migrations_online(), get_settings()

### Community 118 - "conftest.py"
Cohesion: 0.31
Nodes (7): lifespan(), llm(), loaded(), now(), profile(), session_factory(), settings()

### Community 119 - "matching.py"
Cohesion: 0.07
Nodes (23): Доработки по CustDev (2026-12-02, docs/custdev.md), Check, Criterion, _days_label(), detect_categories(), detect_technologies(), Evidence, add() (+15 more)

### Community 120 - "gen_samples.py"
Cohesion: 0.22
Nodes (5): application_doc(), contract_doc(), main(), notice(), tz_doc()

### Community 121 - "pages.py"
Cohesion: 0.09
Nodes (21): get_sources(), get_tender(), recommend(), Recommendation, Feature, rubles(), Tariff, parse_query() (+13 more)

### Community 122 - "session"
Cohesion: 0.13
Nodes (10): main(), run_bot(), send_digest(), send_pending(), card_url(), format_digest(), format_profiles(), format_tender() (+2 more)

### Community 123 - "Техническое задание"
Cohesion: 0.33
Nodes (5): 1. Предмет закупки, 2. Объём работ, 3. Сроки, 4. Требования к исполнителю, Техническое задание

### Community 124 - "app.py"
Cohesion: 0.15
Nodes (4): ConsoleSender, EmailSender, make_sender(), SmtpSender

### Community 125 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

### Community 126 - "test_site.py"
Cohesion: 0.09
Nodes (3): client(), test_sources_drive_the_feed(), ws()

### Community 127 - "session"
Cohesion: 0.28
Nodes (12): build_router(), do_subscribe(), list_profiles(), profiles_by_id(), start(), subscribe(), top(), unsubscribe() (+4 more)

### Community 128 - "models.py"
Cohesion: 0.16
Nodes (6): Constraints, Tender, _lines(), parse_profile_form(), preview(), Preview

### Community 129 - "test_notifications.py"
Cohesion: 0.13
Nodes (8): client(), confirm_link(), sender(), test_bot_sends_only_telegram_channel(), test_digest_and_html_escaping(), test_double_opt_in_flow(), test_normalize_email(), test_unsubscribe_needs_post()

### Community 132 - "web/support.py"
Cohesion: 0.12
Nodes (18): MatchResult, build_plan(), cover_letter(), _evidence(), ParticipationPlan, PlanItem, Readiness, readiness() (+10 more)

### Community 133 - "Tenders"
Cohesion: 0.25
Nodes (7): Docker, LLM, Tenders, Быстрый старт без Docker (SQLite), Документы, Разработка, Уведомления

### Community 134 - "Источники данных"
Cohesion: 0.40
Nodes (4): ЕИС (zakupki.gov.ru) — госзакупки по 44-ФЗ и 223-ФЗ, Источники данных, Классификаторы, Электронные торговые площадки и коммерческие торги

### Community 138 - "pilot_report"
Cohesion: 0.22
Nodes (4): pilot_report(), PilotStats, test_pilot_report_counts_decisions_and_minutes(), test_pilot_report_without_activity()

### Community 142 - "match"
Cohesion: 0.23
Nodes (20): match(), Verdict, Requirement, DocChunk, site(), test_budget_above_company_is_a_financial_limit(), test_contract_experience_as_share_of_nmck(), test_contract_experience_below_requirement_is_a_stop_factor() (+12 more)

### Community 143 - "sqlalchemy"
Cohesion: 0.22
Nodes (6): upgrade(), downgrade(), upgrade(), downgrade(), upgrade(), upgrade()

### Community 145 - "Бэклог MVP"
Cohesion: 0.25
Nodes (8): CustDev (cnt.pdf, 2026-12-02), Адаптация прототипа (план участника №4, 2026-12-01), Бэклог MVP, День 1, День 4, Итерация «сайт как основа» (2026-11-30), План разработки и защиты (участник №4, 2026-12-02), После MVP

### Community 146 - "CompanyProfile"
Cohesion: 0.18
Nodes (6): CompanyProfile, evaluate_tender(), load_profile(), load_profiles(), profile_hash(), profiles()

### Community 148 - "test_pipeline.py"
Cohesion: 0.39
Nodes (5): run(), test_end_to_end_on_samples(), test_eval_on_synthetic_labels(), test_notifications_only_for_subscribers(), test_second_run_is_idempotent_and_cached()

### Community 152 - "Техническое задание"
Cohesion: 0.29
Nodes (6): 1. Предмет закупки, 2. Объём работ, 3. Сроки, 4. Порядок оплаты, 5. Ответственность сторон, Техническое задание

### Community 155 - "Архитектура"
Cohesion: 0.29
Nodes (6): Адаптация 2026-12-01: площадки и объяснимая оценка, Архитектура, Ключевые принципы, Сайт (после итерации «сайт как основа»), Сопровождение (2026-12-02), Структура репозитория

### Community 156 - "Требования к содержанию и составу заявки"
Cohesion: 0.50
Nodes (3): 1. Требования к участникам закупки, 2. Обеспечение заявки, Требования к содержанию и составу заявки

## Knowledge Gaps
- **1 isolated node(s):** `tenders`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 879 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **36 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `CompanyProfile` connect `CompanyProfile` to `models.py`, `models.py`, `repo.py`, `make_tender`, `web/support.py`, `services.py`, `notifications.py`, `match`, `run.py`, `editor.py`, `Settings`, `cli.py`, `conftest.py`, `matching.py`, `pages.py`, `session`, `session`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._
- **Are the 28 inferred relationships involving `CompanyProfile` (e.g. with `format_digest()` and `format_profiles()`) actually correct?**
  _`CompanyProfile` has 28 INFERRED edges - model-reasoned connections that need verification._
- **What connects `tenders` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `make_tender` be split into smaller, more focused modules?**
  _Cohesion score 0.12903225806451613 - nodes in this community are weakly interconnected._
- **Why does `Tender` connect `models.py` to `models.py`, `make_tender`, `repo.py`, `normalize.py`, `ScoreRow`, `web/support.py`, `LLMTask`, `TenderSource`, `match`, `run.py`, `search.py`, `CompanyProfile`, `matching.py`, `pages.py`, `session`, `.id`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `match()` (e.g. with `CompanyProfile` and `Law`) actually correct?**
  _`match()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `repo.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0780399274047187 - nodes in this community are weakly interconnected._