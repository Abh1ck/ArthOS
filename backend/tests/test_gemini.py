from contextlib import nullcontext
from io import BytesIO
from types import SimpleNamespace

import pytest
from PIL import Image
from google import genai
from pydantic import SecretStr

from app.services.providers import Gemini
from tests.test_api_v1 import api_client, _auth


def stub(monkeypatch, result):
    calls = []

    def generate_content(**kwargs):
        calls.append(kwargs)
        if isinstance(result, Exception):
            raise result
        return SimpleNamespace(text=result)

    models = SimpleNamespace(generate_content=generate_content)
    monkeypatch.setattr(genai, "Client", lambda **kwargs: nullcontext(SimpleNamespace(models=models)))
    return calls


@pytest.mark.parametrize("error,status,count", [
    (503, "unavailable", 2), (429, "quota", 1), (403, "credentials", 1),
    (404, "unsupported", 1), (400, "unsupported", 1), (ConnectionError(), "network", 2),
    (TimeoutError(), "timeout", 1), ('{"agents":["transfer"]}', "invalid_response", 1),
])
def test_bounded_failure(monkeypatch, error, status, count):
    if isinstance(error, int):
        error = type("ProviderError", (Exception,), {"code": error})()
    calls = stub(monkeypatch, error)
    ai = Gemini(SimpleNamespace(gemini_api_key=SecretStr("stub"), gemini_model="stub"))
    assert ai.route("cash Alice 9000 secret@example.com", "English") is None
    assert ai.status == status and len(calls) == count
    assert calls[0]["contents"] == "cash"


def test_provider_boundary(api_client, monkeypatch):
    client, _, other, token = api_client
    client.headers.update(_auth(token))
    settings = client.app.state.settings
    monkeypatch.setattr(settings, "gemini_api_key", SecretStr("stub"))
    monkeypatch.setattr(settings, "gemini_model", "stub")
    calls = stub(monkeypatch, TimeoutError())
    response = client.post("/api/v1/chat", json={"question":"cash", "conversation_id": str(other)})
    assert response.status_code == 404 and not calls
    turn = client.post("/api/v1/chat", json={"question":"cash"}).json()
    assert turn["provider_status"] == "timeout" and turn["mode"] == "deterministic"
    assert turn["results"]["finance"]["week"]["cash_balance_paise"] == 5000000
    image = BytesIO()
    Image.new("RGB", (10,10)).save(image, "PNG")

    def upload(query=""):
        return client.post("/api/v1/receipts/extract" + query, content=image.getvalue(),
                           headers={"Content-Type":"image/png"})

    assert upload().status_code == 403 and len(calls) == 1
    assert upload("?synthetic=true").headers["X-Provider-Status"] == "timeout"
    stub(monkeypatch, '{"sender":"DEMO"}')
    result = upload("?synthetic=true").json()
    assert result["outcome"] == "incomplete" and not result["verified"] and not result["candidates"]
    assert "reference" in result["missing"] and "amount_paise" in result["missing"]
