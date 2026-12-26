"""Decode short, raw 16 kHz mono S16LE clips in memory. No actions here."""

import asyncio

from fastapi import APIRouter, HTTPException, Request
from pocketsphinx import Decoder

router = APIRouter()
slot = asyncio.Semaphore(1)


def transcribe(samples):
    decoder = Decoder(loglevel="ERROR")
    decoder.start_utt()
    decoder.process_raw(samples, False, True)
    decoder.end_utt()
    hypothesis = decoder.hyp()
    return hypothesis.hypstr if hypothesis else ""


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
    return {"text": text[:320]}
