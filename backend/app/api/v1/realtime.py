"""Authenticated microphone relay. Neither credentials nor audio go into URLs."""
import asyncio
import base64
import json
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.security import HTTPAuthorizationCredentials
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from app.api.dependencies import get_current_actor
from app.api.v1.speech import CODES, STT, key

router = APIRouter()


async def relay(socket, provider):
    drained = asyncio.Event()
    finalized = set()

    async def upload():
        total = 0
        while True:
            frame = await socket.receive()
            if frame["type"] == "websocket.disconnect":
                return
            if frame.get("text") == "stop":
                # Flush belongs to manual endpointing. Give server VAD a
                # quiet tail when Stop cuts off the natural pause.
                quiet = json.dumps({"event": "audio_input", "audio": base64.b64encode(bytes(3200)).decode()})
                for _ in range(12):
                    await provider.send(quiet)
                try:
                    await asyncio.wait_for(drained.wait(), 3)
                except TimeoutError:
                    pass
                await socket.send_json({"event": "done"})
                return
            data = frame.get("bytes")
            if not data or len(data) > 16000 or len(data) % 2:
                raise ValueError
            total += len(data)
            if total > 960000:
                raise ValueError
            await provider.send(json.dumps({"event": "audio_input", "audio": base64.b64encode(data).decode()}))

    async def download():
        async for raw in provider:
            item = json.loads(raw)
            event = item.get("event")
            if event == "error":
                raise ValueError
            if event == "vad.speech_start":
                drained.clear()
            if event not in ("transcript.partial", "transcript.final"):
                continue
            index = int(item["utterance_idx"])
            if index in finalized:
                continue
            final = event == "transcript.final"
            if final:
                finalized.add(index)
            language = next((name for name, code in CODES.items() if code == item.get("language")), None)
            await socket.send_json(dict(event=event, index=index, text=item["text"][:2000], language=language))
            if final:
                drained.set()
            else:
                drained.clear()
        raise ValueError

    tasks = [asyncio.create_task(upload()), asyncio.create_task(download())]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


@router.websocket("/speech/live")
async def realtime(socket: WebSocket):
    if socket.headers.get("origin") not in socket.app.state.settings.cors_origins:
        await socket.close(code=1008)
        return
    await socket.accept()
    try:
        auth = await asyncio.wait_for(socket.receive_json(), 5)
        token = auth.get("token")
        language = auth.get("language", "Auto")
        if (auth.get("consent") is not True or not isinstance(token, str) or not 1 <= len(token) <= 4096
                or language not in (*CODES, "Auto", "Hinglish")):
            raise HTTPException(403)
        with socket.app.state.session_factory() as db:
            get_current_actor(socket, db, HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))
        if not key(socket):
            raise ValueError
        params = urlencode(dict(model=STT, stream_type="fast", encoding="linear16", sample_rate=16000,
                                language_code="hi-IN" if language == "Hinglish" else CODES.get(language, "auto"),
                                mode="codemix" if language == "Hinglish" else "transcribe", endpointing="vad"))
        async with asyncio.timeout(45), connect(
            "wss://api.sarvam.ai/speech-to-text-realtime/ws?" + params,
            additional_headers={"api-subscription-key": key(socket)}, open_timeout=6, close_timeout=1,
        ) as upstream:
            initial = json.loads(await asyncio.wait_for(upstream.recv(), 5))
            if initial.get("event") != "session.begin":
                raise ValueError
            await socket.send_json({"event": "ready"})
            await relay(socket, upstream)
        await socket.close()
    except HTTPException:
        await socket.close(code=1008)
    except WebSocketDisconnect:
        return
    except (OSError, WebSocketException, ValueError, TypeError, AttributeError, KeyError, RuntimeError):
        try:
            await socket.close(code=1011)
        except (RuntimeError, WebSocketDisconnect):
            pass
