"""Short, opt-in voice turns. Never persist audio or relay upstream diagnostics."""
import asyncio
import base64
from io import BytesIO
from typing import Annotated, Literal
from uuid import UUID
import wave
from app.services.dialogue import spoken_text

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import AuthenticatedActor, get_current_actor, get_transactional_session
from app.models import AgentRun, Message

router = APIRouter(prefix="/speech", tags=["speech"])
Actor = Annotated[AuthenticatedActor, Depends(get_current_actor)]
DB = Annotated[Session, Depends(get_transactional_session)]
STT = "saaras:v4"
TTS = "bulbul:v4-flash"
CODES = {"English": "en-IN", "Hindi": "hi-IN", "Kannada": "kn-IN"}
VOICES = {
    "English": ["chaitra_kn_conversation", "simran_en_customer", "shubh_enhi_ads"],
    "Hindi": ["chaitra_kn_conversation", "kavya_hi_conversational", "shubh_enhi_ads"],
    "Hinglish": ["chaitra_kn_conversation", "shubh_enhi_ads"],
    "Kannada": ["chaitra_kn_conversation", "chetan_kn_conversation"],
}
MAX_BYTES = 1_500_000


def key(request):
    value = request.app.state.settings.sarvam_api_key
    return value.get_secret_value().strip() if value else ""


@router.get("")
def capabilities(request: Request, actor: Actor):
    return dict(configured=bool(key(request)), voices=VOICES, recognition=STT, synthesis=TTS)


def validate_audio(data: bytes, generated=False):
    try:
        with wave.open(BytesIO(data)) as stream:
            rate, frames = stream.getframerate(), stream.getnframes()
            if (stream.getnchannels() != 1 or stream.getsampwidth() != 2
                    or rate not in (8000, 16000, 22050, 24000, 32000, 44100, 48000)
                    or not 0 < frames <= rate * (360 if generated else 30)
                    or len(stream.readframes(frames)) != frames * 2):
                raise ValueError
    except Exception:
        raise HTTPException(502 if generated else 422,
                            "Speech unavailable" if generated else "Invalid recording") from None


async def sarvam(request, endpoint, **body):
    secret = key(request)
    if not secret:
        raise HTTPException(503, "Speech unavailable")
    try:
        async with asyncio.timeout(32), httpx.AsyncClient(timeout=15) as client:
            for attempt in range(2):
                try:
                    response = await client.post("https://api.sarvam.ai/" + endpoint,
                                                 headers={"api-subscription-key": secret}, **body)
                except httpx.ConnectError:
                    if attempt:
                        raise
                else:
                    if response.status_code not in (502, 503, 504) or attempt:
                        break
                await asyncio.sleep(0.35)
            if response.status_code in (402, 429):
                raise HTTPException(429, "Speech quota unavailable")
            if response.status_code in (401, 403):
                raise HTTPException(503, "Speech configuration unavailable")
            if response.status_code in (408, 504):
                raise HTTPException(504, "Speech request timed out")
            if response.status_code != 200:
                raise HTTPException(502, "Speech unavailable")
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError
            return payload
    except (TimeoutError, httpx.TimeoutException):
        raise HTTPException(504, "Speech request timed out") from None
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "Speech unavailable") from None


@router.post("/transcribe")
async def transcribe(request: Request, actor: Actor, consent: bool = False,
                     language: Literal["Auto", "English", "Hindi", "Kannada", "Hinglish"] = "Auto"):
    if not consent:
        raise HTTPException(403, "Speech consent required")
    if request.headers.get("content-type") != "audio/wav":
        raise HTTPException(415, "Invalid recording")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Invalid recording")
        data.extend(chunk)
    audio = bytes(data)
    validate_audio(audio)
    mixed = language == "Hinglish"
    result = await sarvam(request, "speech-to-text", files={"file": ("speech.wav", audio, "audio/wav")},
                          data={"model": STT, "mode": "codemix" if mixed else "transcribe",
                                "language_code": "hi-IN" if mixed else CODES.get(language, "unknown")})
    text = result.get("transcript")
    if not isinstance(text, str) or not text.strip() or len(text) > 2000:
        raise HTTPException(422, "No clear speech")
    detected = next((name for name, code in CODES.items() if result.get("language_code") == code), None)
    if not detected and language == "Auto":
        raise HTTPException(422, "Choose a speech language")
    return {"transcript": text.strip(), "language": detected or ("Hindi" if mixed else language),
            "model": STT}


@router.post("/speak/{message_id}")
async def synthesize(message_id: UUID, request: Request, actor: Actor, db: DB,
                     consent: bool = False, speaker: str | None = None):
    if not consent:
        raise HTTPException(403, "Speech consent required")
    message = db.scalar(select(Message).join(AgentRun, AgentRun.id == Message.agent_run_id).where(
        Message.id == message_id, Message.role == "assistant", Message.merchant_id == actor.merchant_id,
        AgentRun.merchant_id == actor.merchant_id, AgentRun.requested_by_user_id == actor.user.id))
    if not message:
        raise HTTPException(404, "Response unavailable")
    if message.language not in VOICES or len(message.content) > 2500:
        raise HTTPException(422, "Use browser playback")
    meta = message.agent_run.tool_metadata or {}
    style = meta.get("reply_language", message.language)
    voice = speaker or VOICES[style][0]
    if voice not in VOICES[style]:
        raise HTTPException(422, "Choose a speech language")
    text = spoken_text(message.content, style, meta.get("detail"))
    if not text or len(text) > 2500:
        raise HTTPException(422, "Use browser playback")
    payload = await sarvam(request, "text-to-speech", json={
        "model": TTS, "speaker": voice, "language_code": CODES[message.language], "text": text})
    try:
        audio = base64.b64decode(payload["audios"][0], validate=True)
    except (ValueError, TypeError, KeyError, IndexError):
        raise HTTPException(502, "Speech unavailable") from None
    validate_audio(audio, generated=True)
    return Response(audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})
