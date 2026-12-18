import asyncio
import json

import pytest
from fastapi.websockets import WebSocketDisconnect
from app.api.v1 import realtime
from app.services.dialogue import spoken_text
from tests.test_api_v1 import api_client, _auth


def test_conversational_turns(api_client):
    client, _, _, token = api_client
    client.headers.update(_auth(token))
    cid = None

    def ask(question, **args):
        nonlocal cid
        result = client.post("/api/v1/chat", json=dict(question=question, conversation_id=cid, **args))
        result.raise_for_status()
        data = result.json()
        assert not data["failed"]
        cid = data["conversation_id"]
        return data

    for q, language, phrase in [
        ("What is my current cash balance?", "English", "cash balance"),
        ("ನನ್ನ ಬಳಿ ಎಷ್ಟು ನಗದು ಇದೆ?", "Kannada", "ನಗದು"),
        ("मेरा कैश बैलेंस कितना है?", "Hindi", "बैलेंस"),
        ("Mera cash balance kitna hai?", "Hinglish", "hai"),
        ("ನಗದು ಎಷ್ಟು?", "Kannada", "ನಗದು"),
        ("Nanna bali eshtu nagadu ide?", "Kannada", "ನಗದು"),
    ]:
        turn = ask(q, heard="English")
        assert turn["language"] == language and phrase in turn["answer"]
        assert list(turn["results"]) == ["finance"] and "₹50,000" in turn["answer"]
        assert turn["answer"].count("₹") == 1 and len(turn["answer"]) < 160
    assert "70,000" in ask("ಹೌದು")["answer"]
    assert ask("cash balance", language="Hindi")["language"] == "Hindi"
    assert set(ask("cash balance and settlement discrepancies")["results"]) == {"finance","reconciliation"}
    assert len(ask("business overview")["results"]) == 5
    for term in ("expenses", "revenue", "profit"):
        turn = ask("What are my " + term + "?")
        assert set(turn["results"]) == {"finance"} and turn["answer"].count("₹") == 1
    history = client.get("/api/v1/conversations/" + cid).json()["messages"]
    assert history[7]["language"] == "Hinglish"
    assert history[1]["details"]


def test_spoken_amounts():
    assert spoken_text("₹1,23,45,678.05", "English") == "1 crore 23 lakh 45 thousand 678 rupees 5 paise"
    assert spoken_text("₹50,000.", "Kannada") == "50 ಸಾವಿರ ರೂಪಾಯಿ."
    assert "12 दिसंबर 2026" in spoken_text("2026-12-12", "Hindi")
    assert "DEMO" not in spoken_text("Compare DEMO-123-ABC", "English")


def test_stream_boundary(api_client, monkeypatch):
    client, _, _, token = api_client
    origin = {"origin": "http://127.0.0.1:5173"}
    path = "/api/v1/speech/live"
    monkeypatch.setattr(realtime, "key", lambda _: "test")

    class Provider:
        async def __aenter__(self):
            self.queue = asyncio.Queue()
            return self

        async def __aexit__(self, *args):
            pass

        async def recv(self):
            return '{"event":"session.begin"}'

        def __aiter__(self):
            return self

        async def __anext__(self):
            return await self.queue.get()

        async def send(self, payload):
            assert json.loads(payload)["event"] == "audio_input"
            event = "partial" if not hasattr(self, "received") else "final"
            self.received = True
            await self.queue.put(json.dumps(dict(event="transcript." + event,
                text="ನಗದು", language="kn-IN", utterance_idx=0)))

    monkeypatch.setattr(realtime, "connect", lambda *a, **kw: Provider())
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(path, headers={"origin": "https://example.org"}):
            pass
    for credential, consent in [("invalid", True), (token, False)]:
        with client.websocket_connect(path, headers=origin) as ws:
            ws.send_json(dict(token=credential, consent=consent))
            with pytest.raises(WebSocketDisconnect):
                ws.receive_json()
    with client.websocket_connect(path, headers=origin) as ws:
        ws.send_json(dict(token=token, consent=True))
        assert ws.receive_json()["event"] == "ready"
        ws.send_bytes(bytes(3200))
        assert ws.receive_json()["event"] == "transcript.partial"
        ws.send_text("stop")
        assert ws.receive_json()["language"] == "Kannada"
        assert ws.receive_json()["event"] == "done"
