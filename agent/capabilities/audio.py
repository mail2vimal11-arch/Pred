"""audio.record capability (sounddevice; degrades without an audio device)."""
from __future__ import annotations

import io
import wave


def record(params: dict, ctx: dict) -> dict:
    seconds = min(int(params.get("seconds", 10)), 300)
    try:
        import numpy as np
        import sounddevice as sd

        samplerate = 44100
        frames = int(samplerate * seconds)
        with sd.InputStream(samplerate=samplerate, channels=1,
                            dtype="float32") as stream:
            audio = stream.record(frames)
        pcm16 = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(samplerate)
            w.writeframes(pcm16)
        return {
            "status": "ok",
            "code": None,
            "meta": {"name": "audio.wav", "mime": "audio/wav",
                     "seconds": seconds, "samplerate": samplerate},
            "data": buf.getvalue(),
        }
    except Exception as e:
        return {"status": "error", "code": "record_failed",
                "meta": {"error": f"{type(e).__name__}: {e}"},
                "data": None}
