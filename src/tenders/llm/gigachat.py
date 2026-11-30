"""GigaChat REST API with OAuth token refresh.

GigaChat endpoints use certificates issued by the Russian Trusted Root CA; pass its
bundle via GIGACHAT_CA_BUNDLE instead of disabling TLS verification.
"""

import time
import uuid

import httpx

from tenders.llm.base import LLMError, LLMTask

OAUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
CHAT_URL = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"


class GigaChat:
    name = "gigachat"

    def __init__(
        self,
        credentials: str,
        scope: str = "GIGACHAT_API_PERS",
        model: str = "GigaChat",
        ca_bundle: str | None = None,
        timeout: float = 60.0,
        client: httpx.Client | None = None,
    ) -> None:
        if not credentials:
            raise LLMError("GIGACHAT_CREDENTIALS is required for gigachat")
        self.credentials = credentials
        self.scope = scope
        self.model = model
        self.client = client or httpx.Client(timeout=timeout, verify=ca_bundle or True)
        self._token: str | None = None
        self._token_expires_at = 0.0

    def _access_token(self) -> str:
        # refresh a minute before expiry
        if self._token and time.time() < self._token_expires_at - 60:
            return self._token
        response = self.client.post(
            OAUTH_URL,
            headers={
                "Authorization": f"Basic {self.credentials}",
                "RqUID": str(uuid.uuid4()),
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={"scope": self.scope},
        )
        response.raise_for_status()
        payload = response.json()
        self._token = payload["access_token"]
        self._token_expires_at = payload.get("expires_at", 0) / 1000 or time.time() + 1500
        return self._token

    def complete(self, task: LLMTask) -> str:
        try:
            response = self.client.post(
                CHAT_URL,
                headers={"Authorization": f"Bearer {self._access_token()}"},
                json={
                    "model": self.model,
                    "temperature": 0.1,
                    "messages": [
                        {"role": "system", "content": task.system},
                        {"role": "user", "content": task.user},
                    ],
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError) as exc:
            raise LLMError(f"gigachat request failed: {exc}") from exc
