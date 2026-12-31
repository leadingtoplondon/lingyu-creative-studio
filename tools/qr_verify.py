"""QR code quiet-zone, contrast, and decode verifier for Lingyu Creative Studio 8.0-next.

Never reports decode PASS unless an actual decoder (cv2, pyzbar, or zbarimg)
decoded the image and returned a payload.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Optional, Tuple

from PIL import Image


def _try_decode(image_path: Path) -> Tuple[str, Optional[str]]:
    """Attempt real QR decoding via available local backends."""
    try:
        import cv2  # type: ignore

        img = cv2.imread(str(image_path))
        if img is not None:
            detector = cv2.QRCodeDetector()
            data, _, _ = detector.detectAndDecode(img)
            if data:
                return "DECODED_CV2", data
            return "DECODE_FAILED_CV2", None
    except ImportError:
        pass

    try:
        from pyzbar.pyzbar import decode as zbar_decode  # type: ignore

        with Image.open(image_path) as im:
            results = zbar_decode(im)
            if results:
                return "DECODED_PYZBAR", results[0].data.decode("utf-8", errors="replace")
            return "DECODE_FAILED_PYZBAR", None
    except ImportError:
        pass

    if shutil.which("zbarimg"):
        proc = subprocess.run(
            ["zbarimg", "--quiet", "--raw", str(image_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return "DECODED_ZBARIMG", proc.stdout.strip().splitlines()[0]
        return "DECODE_FAILED_ZBARIMG", None

    return "UNTESTED_DECODER_MISSING", None


def inspect_qr(
    image_path: Path,
    expected_url: Optional[str] = None,
    box: Optional[Tuple[int, int, int, int]] = None,
) -> Dict[str, object]:
    with Image.open(image_path) as raw:
        im = raw.crop(box) if box else raw.copy()
        w, h = im.size
        gray = im.convert("L")
        px = list(gray.getdata())

    min_dim = min(w, h)
    # Check outer 4px border ring for quiet zone cleanliness
    border = min(4, max(1, min_dim // 20))
    border_vals = []
    for y in range(h):
        for x in range(w):
            if x < border or x >= w - border or y < border or y >= h - border:
                border_vals.append(px[y * w + x])

    border_min = min(border_vals) if border_vals else 0
    border_mean = round(sum(border_vals) / max(len(border_vals), 1), 2)
    quiet_zone_ok = border_mean >= 225.0 and border_min >= 180

    p_min = min(px) if px else 0
    p_max = max(px) if px else 0
    contrast_span = p_max - p_min
    contrast_ok = contrast_span >= 140

    target_path = image_path
    temp_crop: Optional[Path] = None
    if box:
        temp_crop = image_path.parent / f".tmp_qr_crop_{image_path.stem}.png"
        im.save(temp_crop)
        target_path = temp_crop

    try:
        decode_status, decoded_payload = _try_decode(target_path)
    finally:
        if temp_crop and temp_crop.exists():
            temp_crop.unlink()

    url_match: Optional[bool] = None
    if expected_url is not None and decoded_payload is not None:
        url_match = decoded_payload.strip() == expected_url.strip()

    return {
        "tool": "qr_verify.py",
        "version": "8.0.0-next",
        "file": str(image_path),
        "width": w,
        "height": h,
        "size_ok_min_120px": min_dim >= 120,
        "quiet_zone_border_px": border,
        "quiet_zone_mean_luma": border_mean,
        "quiet_zone_min_luma": border_min,
        "quiet_zone_ok": quiet_zone_ok,
        "contrast_span": contrast_span,
        "contrast_ok": contrast_ok,
        "decode_status": decode_status,
        "decoded_payload": decoded_payload,
        "expected_url": expected_url,
        "url_match": url_match,
        "human_scan_reminder": "Even after tool decode PASS, verify real mobile scan at target print/screen size.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect QR quiet zone, contrast, and decode target.")
    parser.add_argument("image", help="Path to QR image or full poster")
    parser.add_argument("--expected-url", default=None, help="Expected decoded URL")
    parser.add_argument("--box", default=None, help="Optional crop box x1,y1,x2,y2")
    args = parser.parse_args()

    crop_box = None
    if args.box:
        parts = [int(v.strip()) for v in args.box.split(",")]
        if len(parts) != 4:
            raise SystemExit("--box must have 4 integers: x1,y1,x2,y2")
        crop_box = (parts[0], parts[1], parts[2], parts[3])

    result = inspect_qr(Path(args.image), expected_url=args.expected_url, box=crop_box)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
