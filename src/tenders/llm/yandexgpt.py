"""YandexGPT via Foundation Models REST API (synchronous completion)."""

import httpx

from tenders.llm.base import LLMError, LLMTask

COMPLETION_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"


class YandexGPT:
    name = "yandexgpt"

    def __init__(
        self,
        api_key: str,
        folder_id: str,
        model: str = "yandexgpt-lite/latest",
        timeout: float = 60.0,
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key or not folder_id:
            raise LLMError("YANDEX_API_KEY and YANDEX_FOLDER_ID are required for yandexgpt")
        self.model_uri = f"gpt://{folder_id}/{model}"
        self.client = client or httpx.Client(timeout=timeout)
        self.headers = {"Authorization": f"Api-Key {api_key}", "x-folder-id": folder_id}

    def complete(self, task: LLMTask) -> str:
        body = {
            "modelUri": self.model_uri,
            "completionOptions": {"stream": False, "temperature": 0.1, "maxTokens": "2000"},
            "messages": [
                {"role": "system", "text": task.system},
                {"role": "user", "text": task.user},
            ],
        }
        try:
            response = self.client.post(COMPLETION_URL, json=body, headers=self.headers)
            response.raise_for_status()
            return response.json()["result"]["alternatives"][0]["message"]["text"]
        except (httpx.HTTPError, KeyError, IndexError) as exc:
            raise LLMError(f"yandexgpt request failed: {exc}") from exc
