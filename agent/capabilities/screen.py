"""screen.capture capability (mss; degrades on headless hosts)."""
from __future__ import annotations

import io


def capture(params: dict, ctx: dict) -> dict:
    max_width = int(params.get("max_width", 1280))
    try:
        import mss
        import mss.tools

        with mss.mss() as sct:
            shot = sct.grab(sct.monitors[1])  # primary monitor
            png = mss.tools.to_png(shot.rgb, shot.size)
        if max_width and len(shot.rgb) and shot.width > max_width:
            from PIL import Image  # optional; skip scaling if absent

            try:
                img = Image.open(io.BytesIO(png))
                scale = max_width / img.width
                img = img.resize((max_width, int(img.height * scale)))
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                png = buf.getvalue()
            except ImportError:
                pass
        return {
            "status": "ok",
            "code": None,
            "meta": {"name": "screen.png", "mime": "image/png",
                     "width": shot.width, "height": shot.height},
            "data": png,
        }
    except Exception as e:
        return {"status": "error", "code": "capture_failed",
                "meta": {"error": f"{type(e).__name__}: {e}"},
                "data": None}
