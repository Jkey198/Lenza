"""Pick an LLM provider from settings."""

from tenders.config import Settings
from tenders.llm.base import LLMError, LLMProvider


def make_llm(settings: Settings) -> LLMProvider:
    provider = settings.llm_provider.strip().lower()
    if provider == "fake":
        from tenders.llm.fake import FakeLLM

        return FakeLLM()
    if provider == "yandexgpt":
        from tenders.llm.yandexgpt import YandexGPT

        return YandexGPT(settings.yandex_api_key, settings.yandex_folder_id, settings.yandex_model)
    if provider == "gigachat":
        from tenders.llm.gigachat import GigaChat

        return GigaChat(
            settings.gigachat_credentials,
            scope=settings.gigachat_scope,
            model=settings.gigachat_model,
            ca_bundle=settings.gigachat_ca_bundle or None,
        )
    raise LLMError(f"unknown LLM_PROVIDER: {settings.llm_provider}")
