"""Decode short, raw 16 kHz mono S16LE clips in memory. No actions here."""

import asyncio
from functools import lru_cache

from fastapi import APIRouter, HTTPException, Request

from scripts.voice_model import FILES, ROOT, verified

router = APIRouter()
slot = asyncio.Semaphore(1)


def voice_ready():
    return all((ROOT / name).is_file() for name in FILES)


@lru_cache(maxsize=1)
def recognizer():
    from faster_whisper import WhisperModel

    if not all(verified(ROOT / name, digest) for name, digest in FILES.items()):
        raise RuntimeError("Run python scripts/voice_model.py")
    return WhisperModel(
        str(ROOT),
        device="cpu",
        compute_type="int8",
        cpu_threads=4,
        local_files_only=True,
    )


def transcribe(samples):
    import numpy as np

    pcm = np.frombuffer(samples, dtype="<i2").astype(np.float32) / 32768
    if len(pcm) < 4000 or np.max(np.abs(pcm)) < 0.006:
        return ""
    segments, _ = recognizer().transcribe(
        pcm,
        language="en",
        beam_size=5,
        temperature=0.0,
        condition_on_previous_text=False,
        vad_filter=True,
        vad_parameters={"min_speech_duration_ms": 180, "speech_pad_ms": 300},
        hotwords="annual leave, sick leave, VPN, password, remote work, department, helpdesk",
    )
    parts = []
    for part in segments:
        if part.no_speech_prob > 0.65 or part.avg_logprob < -0.85:
            return ""
        parts.append(part.text.strip())
    return " ".join(parts).strip()


@router.post("/transcribe")
async def clip(request: Request):
    if request.headers.get("content-type") != "application/octet-stream":
        raise HTTPException(415)
    samples = bytearray()
    async for block in request.stream():
        if len(samples) + len(block) > 320000:
            raise HTTPException(413)
        samples.extend(block)
    if len(samples) < 3200 or len(samples) % 2:
        raise HTTPException(422)
    try:
        async with slot:
            text = await asyncio.to_thread(transcribe, bytes(samples))
    except Exception:
        raise HTTPException(503) from None
    return {"text": text if len(text) <= 320 else ""}
