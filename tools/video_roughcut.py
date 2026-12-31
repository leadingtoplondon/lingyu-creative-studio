"""V3 video roughcut validator and QA frame extractor for Lingyu Creative Studio 8.0-next.

Checks equal duration, 9:16 vertical aspect ratio, audio presence, and extracts
first/mid/last frames for redaction & mute-readability inspection via ffmpeg/ffprobe.
Reports ENVIRONMENT_MISSING_FFMPEG honestly if ffmpeg is not installed.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List


def probe_environment() -> Dict[str, object]:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    ready = bool(ffmpeg and ffprobe)
    return {
        "status": "READY" if ready else "ENVIRONMENT_MISSING_FFMPEG",
        "ffmpeg": ffmpeg,
        "ffprobe": ffprobe,
        "install_hint": None if ready else "brew install ffmpeg",
    }


def _ffprobe_video(path: Path) -> Dict[str, object]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=codec_type,width,height",
        "-of",
        "json",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path}: {proc.stderr.strip()}")
    data = json.loads(proc.stdout)
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    width = int(v_stream["width"]) if v_stream else 0
    height = int(v_stream["height"]) if v_stream else 0
    duration = float(data.get("format", {}).get("duration", 0.0))
    ratio_ok = width > 0 and height > 0 and abs((width / height) - (9.0 / 16.0)) <= 0.02
    return {
        "file": str(path),
        "width": width,
        "height": height,
        "is_9_16": ratio_ok,
        "duration_sec": round(duration, 3),
        "has_audio": has_audio,
    }


def validate_roughcut_trio(video_paths: List[Path], max_duration_diff: float = 0.25) -> Dict[str, object]:
    env = probe_environment()
    if env["status"] != "READY":
        return {
            "tool": "video_roughcut.py",
            "version": "8.0.0-next",
            **env,
            "checked": False,
        }
    if len(video_paths) != 3:
        raise ValueError("V3 roughcut comparison requires exactly 3 videos (A, B, C).")

    labels = ["A", "B", "C"]
    clips = {label: _ffprobe_video(path) for label, path in zip(labels, video_paths)}
    durations = [c["duration_sec"] for c in clips.values()]
    spread = round(max(durations) - min(durations), 3)
    return {
        "tool": "video_roughcut.py",
        "version": "8.0.0-next",
        "status": "CHECKED",
        "checked": True,
        "clips": clips,
        "duration_spread_sec": spread,
        "equal_duration_ok": spread <= max_duration_diff,
        "all_9_16_ok": all(c["is_9_16"] for c in clips.values()),
    }


def extract_qa_frames(video_path: Path, out_dir: Path) -> Dict[str, object]:
    env = probe_environment()
    if env["status"] != "READY":
        return {"tool": "video_roughcut.py", "version": "8.0.0-next", **env, "extracted": []}

    info = _ffprobe_video(video_path)
    duration = info["duration_sec"]
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamps = [
        ("00_first.png", 0.0),
        ("01_mid.png", max(0.0, duration / 2.0)),
        ("02_last.png", max(0.0, duration - 0.1)),
    ]
    extracted = []
    for name, ts in timestamps:
        dest = out_dir / name
        subprocess.run(
            ["ffmpeg", "-y", "-ss", f"{ts:.3f}", "-i", str(video_path), "-frames:v", "1", str(dest)],
            capture_output=True,
            check=False,
        )
        if dest.exists():
            extracted.append(str(dest))
    return {
        "tool": "video_roughcut.py",
        "version": "8.0.0-next",
        "status": "EXTRACTED",
        "video": info,
        "extracted": extracted,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate V3 roughcut trio or extract QA frames.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("env", help="Check ffmpeg/ffprobe availability")
    p_trio = sub.add_parser("trio", help="Validate 3 roughcut clips A B C")
    p_trio.add_argument("videos", nargs=3)
    p_frames = sub.add_parser("frames", help="Extract first/mid/last QA frames")
    p_frames.add_argument("video")
    p_frames.add_argument("--out", required=True)

    args = parser.parse_args()
    if args.cmd == "env":
        out = probe_environment()
    elif args.cmd == "trio":
        out = validate_roughcut_trio([Path(v) for v in args.videos])
    else:
        out = extract_qa_frames(Path(args.video), Path(args.out))
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
