import base64
from io import BytesIO
import wave
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException
from pydantic import SecretStr
from types import SimpleNamespace

from app.api.v1 import speech
from tests.test_api_v1 import api_client, _auth


def wav(seconds=1):
    buffer = BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", ""))
        audio.writeframes(bytes(32000 * seconds))
    return buffer.getvalue()


def test_voice_round_trip(api_client, monkeypatch):
    client, _, _, token = api_client
    path = "/api/v1/speech"
    assert client.get(path).status_code == 401
    assert client.post(path + "/transcribe").status_code == 401
    client.headers.update(_auth(token))
    monkeypatch.setattr(client.app.state.settings, "sarvam_api_key", SecretStr("mock"))
    assert client.get(path).json()["configured"]
    calls = []

    async def post(self, url, **kw):
        calls.append(kw)
        payload = ({"transcript": "Settlement discrepancy", "language_code": "en-IN"}
                   if "files" in kw else {"audios": [base64.b64encode(wav()).decode()]})
        return httpx.Response(200, json=payload)
    monkeypatch.setattr(httpx.AsyncClient, "post", post)

    def upload(data, mime="audio/wav"):
        return client.post(path + "/transcribe?consent=true", content=data, headers={"content-type": mime})

    assert client.post(path + "/transcribe").status_code == 403
    assert upload(b"bad", "text/plain").status_code == 415
    assert upload(wav(31)).status_code == upload(wav()[:-10]).status_code == 422
    assert upload(bytes(speech.MAX_BYTES + 1)).status_code == 413
    assert not calls
    transcript = upload(wav()).json()
    assert transcript["language"] == "English" and calls[-1]["data"]["language_code"] == "unknown"
    turn = client.post("/api/v1/chat", json={"question": transcript["transcript"]}).json()
    assert "reconciliation" in turn["results"]
    speak = path + "/speak/" + turn["message_id"]
    assert client.post(speak).status_code == 403
    assert client.post(speak + "?consent=true&speaker=invalid").status_code == 422
    assert client.post(path + "/speak/" + str(uuid4()) + "?consent=true").status_code == 404
    audio = client.post(speak + "?consent=true")
    assert audio.content == wav() and audio.headers["cache-control"] == "no-store"
    assert "2 thousand 500 rupees" in calls[-1]["json"]["text"] and "2,500.00" in turn["answer"]
    assert calls[-1]["json"]["language_code"] == "en-IN"
    account = client.post("/api/v1/auth/register", json={
        "email": "separate@example.org", "password": "test-only-password",
        "profile": {"name": "Separate", "shop": "Shop", "phone": "9000000000"}})
    client.headers.update(_auth(account.json()["access_token"]))
    assert client.post(speak + "?consent=true").status_code == 404
    assert len(calls) == 2


@pytest.mark.parametrize("error,expected,count", [
    (401, 503, 1), (402, 429, 1), (429, 429, 1), (503, 502, 2),
    (httpx.ConnectError("offline"), 502, 2), (httpx.ReadTimeout("timeout"), 504, 1),
    (200, 502, 1),
])
def test_voice_failures(monkeypatch, error, expected, count):
    import asyncio
    calls = []

    async def fail(*args, **kwargs):
        calls.append(True)
        if isinstance(error, Exception):
            raise error
        return httpx.Response(error, content=b"invalid")

    monkeypatch.setattr(httpx.AsyncClient, "post", fail)
    monkeypatch.setattr(speech, "key", lambda _: "mock")
    with pytest.raises(HTTPException) as caught:
        asyncio.run(speech.sarvam(SimpleNamespace(), "speech-to-text"))
    assert caught.value.status_code == expected and len(calls) == count
