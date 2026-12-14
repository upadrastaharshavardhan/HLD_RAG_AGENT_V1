"""Generic Microsoft 365 Copilot Studio / Direct Line client (v2 – more robust)."""
import httpx
import time
import logging
from typing import Optional, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential
from backend.app.core.config import settings

logger = logging.getLogger(__name__)


class M365AgentClient:
    def __init__(self, secret: Optional[str] = None, endpoint: Optional[str] = None):
        self.secret = secret or settings.m365_direct_line_secret
        self.endpoint = (endpoint or settings.m365_direct_line_endpoint).rstrip("/")
        self._client: Optional[httpx.AsyncClient] = None

    @property
    def is_configured(self) -> bool:
        return bool(self.secret and self.secret not in ("", "YOUR_DIRECT_LINE_SECRET_HERE"))

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=90.0,
                headers={
                    "Authorization": f"Bearer {self.secret}",
                    "Content-Type": "application/json",
                },
            )
        return self._client

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    async def start_conversation(self) -> str:
        if not self.is_configured:
            raise RuntimeError(
                "M365 Agent not configured. Set M365_DIRECT_LINE_SECRET in .env"
            )
        client = await self._get_client()
        resp = await client.post(f"{self.endpoint}/conversations")
        resp.raise_for_status()
        data = resp.json()
        cid = data.get("conversationId")
        if not cid:
            raise RuntimeError(f"No conversationId: {data}")
        return cid

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    async def send_activity(self, conversation_id: str, text: str, user_id: str = "user"):
        client = await self._get_client()
        payload = {"type": "message", "from": {"id": user_id}, "text": text}
        resp = await client.post(
            f"{self.endpoint}/conversations/{conversation_id}/activities",
            json=payload,
        )
        resp.raise_for_status()

    async def get_activities(self, conversation_id: str, watermark: Optional[str] = None):
        client = await self._get_client()
        url = f"{self.endpoint}/conversations/{conversation_id}/activities"
        if watermark:
            url += f"?watermark={watermark}"
        resp = await client.get(url)
        resp.raise_for_status()
        data = resp.json()
        return data.get("activities", []), data.get("watermark")

    async def ask(
        self,
        question: str,
        conversation_id: Optional[str] = None,
        user_id: str = "user",
        max_wait_seconds: int = 50,
        poll_interval: float = 1.0,
    ) -> Tuple[str, str, int]:
        start = time.time()
        if not conversation_id:
            conversation_id = await self.start_conversation()

        await self.send_activity(conversation_id, question, user_id=user_id)

        watermark = None
        deadline = time.time() + max_wait_seconds
        import asyncio

        while time.time() < deadline:
            activities, watermark = await self.get_activities(conversation_id, watermark)
            for act in reversed(activities):
                if act.get("type") != "message":
                    continue
                from_id = (act.get("from") or {}).get("id", "")
                if from_id and from_id != user_id and act.get("text"):
                    latency = int((time.time() - start) * 1000)
                    return act["text"], conversation_id, latency
            await asyncio.sleep(poll_interval)

        latency = int((time.time() - start) * 1000)
        return (
            "The agent did not return a response in time. Please try again.",
            conversation_id,
            latency,
        )


_client: Optional[M365AgentClient] = None


def get_agent_client() -> M365AgentClient:
    global _client
    if _client is None:
        _client = M365AgentClient()
    return _client