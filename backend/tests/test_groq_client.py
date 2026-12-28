from types import SimpleNamespace

from app.core.llm_client import GroqClient


class FakeResponse:
    def __init__(self, content: str):
        self.content = content

    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict:
        return {"choices": [{"message": {"content": self.content}}]}


class FakeHttpClient:
    def __init__(self, requests: list[dict], timeout: float):
        self.requests = requests
        self.timeout = timeout

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def post(self, url: str, *, headers: dict, json: dict) -> FakeResponse:
        self.requests.append({"url": url, "headers": headers, "payload": json})
        return FakeResponse('{"intent":"PRODUCT_SEARCH"}')


def test_groq_client_uses_configured_api_and_model(monkeypatch) -> None:
    requests: list[dict] = []
    settings = SimpleNamespace(
        groq_configured=True,
        GROQ_API_KEY="test-key",
        GROQ_BASE_URL="https://api.groq.com/openai/v1",
        GROQ_MODEL="openai/gpt-oss-20b",
        GROQ_TIMEOUT_SECONDS=3.0,
    )
    monkeypatch.setattr("app.core.llm_client.get_settings", lambda: settings)
    monkeypatch.setattr(
        "app.core.llm_client.httpx.Client",
        lambda timeout: FakeHttpClient(requests, timeout),
    )

    result = GroqClient().chat_json("system", "user")

    assert result == {"intent": "PRODUCT_SEARCH"}
    request = requests[0]
    assert request["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert request["headers"]["Authorization"] == "Bearer test-key"
    assert request["payload"]["model"] == "openai/gpt-oss-20b"
    assert request["payload"]["response_format"] == {"type": "json_object"}
