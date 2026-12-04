"""Baseline Quality Audit Skript (M2A.4) für output/video.mp4.
Prüft mit ffprobe Auflösung, Framerate, Dauer und Audio-Eigenschaften.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any


def audit_video(video_path: str | Path = "output/video.mp4") -> dict[str, Any]:
    path = Path(video_path)
    if not path.exists():
        return {"error": f"Video nicht gefunden unter {path}"}

    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
    except Exception as e:  # noqa: BLE001
        return {"error": f"ffprobe fehlgeschlagen: {e}"}

    format_info = data.get("format", {})
    streams = data.get("streams", [])

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})

    fps_str = video_stream.get("r_frame_rate", "30/1")
    fps_val = 30.0
    try:
        if "/" in fps_str:
            num, den = fps_str.split("/")
            fps_val = float(num) / float(den) if float(den) > 0 else 0.0
        else:
            fps_val = float(fps_str)
    except Exception:  # noqa: BLE001
        fps_val = 0.0

    audit_result = {
        "file": str(path),
        "size_bytes": int(format_info.get("size", 0)),
        "duration_sec": float(format_info.get("duration", 0.0)),
        "bitrate": format_info.get("bit_rate"),
        "video": {
            "codec": video_stream.get("codec_name"),
            "width": int(video_stream.get("width", 0)),
            "height": int(video_stream.get("height", 0)),
            "fps": fps_val,
        },
        "audio": {
            "codec": audio_stream.get("codec_name"),
            "sample_rate": audio_stream.get("sample_rate"),
            "channels": audio_stream.get("channels"),
        },
    }
    return audit_result


if __name__ == "__main__":
    res = audit_video()
    print(json.dumps(res, indent=2, ensure_ascii=False))
