from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from tenders.config import MSK, Settings
from tenders.db.base import init_db, make_engine, make_session_factory
from tenders.llm.fake import FakeLLM
from tenders.models import CompanyProfile, Constraints, Law, Tender
from tenders.profiles import load_profiles

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "data" / "samples"
PROFILES = ROOT / "profiles"
# real demo tenders were taken on 01.12.2026
NOW = datetime(2026, 12, 1, 12, 0, tzinfo=MSK)


@pytest.fixture
def now() -> datetime:
    return NOW


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url="sqlite://",
        llm_provider="fake",
        samples_dir=SAMPLES,
        profiles_dir=PROFILES,
        scheduler_enabled=False,
        demo_today=date(2026, 12, 1),
    )


@pytest.fixture
def session_factory():
    engine = make_engine("sqlite://")
    init_db(engine)
    yield make_session_factory(engine)
    engine.dispose()


@pytest.fixture
def session(session_factory):
    with session_factory() as s:
        yield s


@pytest.fixture
def profiles() -> list[CompanyProfile]:
    return load_profiles(PROFILES)


@pytest.fixture
def llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def profile() -> CompanyProfile:
    return CompanyProfile(
        id="test",
        name="Test LLC",
        okpd2=["62.01"],
        keywords=["разработк"],
        stop_words=["лицензий"],
        regions=["77"],
        nmck_min=Decimal("100000"),
        nmck_max=Decimal("5000000"),
        min_days_to_deadline=3,
        constraints=Constraints(max_bid_security_percent=5, max_contract_security_percent=10),
    )


def make_tender(**overrides) -> Tender:
    data = dict(
        source="test",
        number="T-1",
        law=Law.FZ44,
        title="Разработка веб-сайта",
        customer="Заказчик",
        region_code="77",
        region_name="г. Москва",
        okpd2=["62.01.11"],
        nmck=Decimal("1000000"),
        published_at=datetime(2026, 11, 25, 10, 0, tzinfo=MSK),
        deadline_at=datetime(2026, 12, 10, 9, 0, tzinfo=MSK),
        bid_security_percent=1.0,
        contract_security_percent=5.0,
    )
    data.update(overrides)
    return Tender(**data)


@pytest.fixture
def loaded(session, llm, now):
    """DB with demo profiles seeded and one full pipeline run over the samples."""
    from tenders.db import repo
    from tenders.pipeline.run import run_pipeline
    from tenders.sources.local import LocalSamplesSource

    repo.seed_profiles(session, PROFILES)
    session.commit()
    run_pipeline(
        session, LocalSamplesSource(SAMPLES), repo.list_profiles(session), llm, now, SAMPLES
    )
    return session
