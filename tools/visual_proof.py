"""P1/P2 visual proofing helper for Lingyu Creative Studio 8.0-next.

Generates 160px grayscale silhouette blind-check boards, 360px mobile readability
boards, and objective luminance/centroid separation reports for A/B/C drafts.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter


def is_9_16(width: int, height: int, tolerance: float = 0.02) -> bool:
    if width <= 0 or height <= 0:
        return False
    ratio = width / height
    return abs(ratio - (9.0 / 16.0)) <= tolerance


def compute_centroids(img: Image.Image) -> Dict[str, float]:
    """Compute bright-mass and dark-mass centroids in 0-100% canvas coordinates."""
    gray = img.convert("L").resize((90, 160), Image.Resampling.BILINEAR)
    pixels = list(gray.getdata())
    w, h = gray.size

    bright_sum = 0.0
    bx = by = 0.0
    dark_sum = 0.0
    dx = dy = 0.0

    for idx, val in enumerate(pixels):
        x = (idx % w) / (w - 1) * 100.0
        y = (idx // w) / (h - 1) * 100.0
        b_weight = val / 255.0
        d_weight = 1.0 - b_weight
        bright_sum += b_weight
        bx += x * b_weight
        by += y * b_weight
        dark_sum += d_weight
        dx += x * d_weight
        dy += y * d_weight

    mean_luma = sum(pixels) / len(pixels)
    top_rows = int(h * 0.06)
    top_pixels = pixels[: top_rows * w]
    top_mean = sum(top_pixels) / max(len(top_pixels), 1)

    return {
        "bright_cx_pct": round(bx / bright_sum, 2) if bright_sum else 50.0,
        "bright_cy_pct": round(by / bright_sum, 2) if bright_sum else 50.0,
        "dark_cx_pct": round(dx / dark_sum, 2) if dark_sum else 50.0,
        "dark_cy_pct": round(dy / dark_sum, 2) if dark_sum else 50.0,
        "mean_luminance": round(mean_luma, 2),
        "top_6pct_mean_luminance": round(top_mean, 2),
    }


def make_blind_160(img: Image.Image) -> Image.Image:
    """160px wide grayscale silhouette check with light blur to strip fine detail."""
    w, h = img.size
    target_w = 160
    target_h = max(1, round(h * (target_w / w)))
    gray = img.convert("L").resize((target_w, target_h), Image.Resampling.LANCZOS)
    return gray.filter(ImageFilter.GaussianBlur(radius=0.8)).convert("RGB")


def make_read_360(img: Image.Image) -> Image.Image:
    """360px wide color mobile readability check."""
    w, h = img.size
    target_w = 360
    target_h = max(1, round(h * (target_w / w)))
    return img.convert("RGB").resize((target_w, target_h), Image.Resampling.LANCZOS)


def _stitch_board(panels: List[Tuple[str, Image.Image]], bg=(242, 242, 242)) -> Image.Image:
    gap = 16
    header_h = 28
    max_h = max(p.height for _, p in panels)
    total_w = sum(p.width for _, p in panels) + gap * (len(panels) + 1)
    total_h = max_h + header_h + gap * 2

    board = Image.new("RGB", (total_w, total_h), bg)
    draw = ImageDraw.Draw(board)
    cursor_x = gap
    for label, panel in panels:
        draw.text((cursor_x + 4, gap // 2), label, fill=(25, 25, 25))
        board.paste(panel, (cursor_x, header_h + gap))
        cursor_x += panel.width + gap
    return board


def _centroid_distance(a: Dict[str, float], b: Dict[str, float]) -> float:
    return round(
        math.hypot(a["dark_cx_pct"] - b["dark_cx_pct"], a["dark_cy_pct"] - b["dark_cy_pct"]),
        2,
    )


def build_proof_pack(draft_paths: List[Path], out_dir: Path) -> Dict[str, object]:
    if len(draft_paths) != 3:
        raise ValueError("P1 visual proofing requires exactly 3 independent drafts (A, B, C).")

    out_dir.mkdir(parents=True, exist_ok=True)
    labels = ["A", "B", "C"]
    blind_panels: List[Tuple[str, Image.Image]] = []
    read_panels: List[Tuple[str, Image.Image]] = []
    draft_reports: Dict[str, Dict[str, object]] = {}

    for label, path in zip(labels, draft_paths):
        with Image.open(path) as raw:
            w, h = raw.size
            metrics = compute_centroids(raw)
            blind_img = make_blind_160(raw)
            read_img = make_read_360(raw)

            blind_img.save(out_dir / f"draft_{label}_blind_160.png")
            read_img.save(out_dir / f"draft_{label}_read_360.png")

            blind_panels.append((f"{label} (160px blind)", blind_img))
            read_panels.append((f"{label} (360px read)", read_img))
            draft_reports[label] = {
                "file": str(path),
                "width": w,
                "height": h,
                "is_9_16": is_9_16(w, h),
                "metrics": metrics,
            }

    blind_board = _stitch_board(blind_panels)
    read_board = _stitch_board(read_panels)
    blind_board_path = out_dir / "board_blind_160.png"
    read_board_path = out_dir / "board_read_360.png"
    blind_board.save(blind_board_path)
    read_board.save(read_board_path)

    pair_distances = {
        "A_vs_B": _centroid_distance(draft_reports["A"]["metrics"], draft_reports["B"]["metrics"]),
        "B_vs_C": _centroid_distance(draft_reports["B"]["metrics"], draft_reports["C"]["metrics"]),
        "A_vs_C": _centroid_distance(draft_reports["A"]["metrics"], draft_reports["C"]["metrics"]),
    }
    warnings = [
        f"{pair} dark-mass centroid shift is only {dist}% (< 5%): check silhouette distinction."
        for pair, dist in pair_distances.items()
        if dist < 5.0
    ]

    report = {
        "tool": "visual_proof.py",
        "version": "8.0.0-next",
        "drafts": draft_reports,
        "pairwise_dark_centroid_distance_pct": pair_distances,
        "warnings": warnings,
        "outputs": {
            "blind_160_board": str(blind_board_path),
            "read_360_board": str(read_board_path),
        },
        "note": "Automated silhouette metrics do not replace human aesthetic or blind-reader review.",
    }
    report_path = out_dir / "proof_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate 160px blind-check and 360px readability boards.")
    parser.add_argument("--drafts", nargs=3, required=True, help="Paths to drafts A, B, C")
    parser.add_argument("--out", required=True, help="Output directory")
    args = parser.parse_args()

    report = build_proof_pack([Path(p) for p in args.drafts], Path(args.out))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
