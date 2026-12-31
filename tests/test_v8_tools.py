"""Unit tests for Lingyu Creative Studio 8.0-next visual, QR, and video tools."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import qr_verify  # noqa: E402
import video_roughcut  # noqa: E402
import visual_proof  # noqa: E402


class TestVisualProof(unittest.TestCase):
    def _make_draft(self, path: Path, block_box: tuple[int, int, int, int]) -> None:
        img = Image.new("RGB", (540, 960), (245, 245, 245))
        draw = ImageDraw.Draw(img)
        draw.rectangle(block_box, fill=(20, 20, 20))
        img.save(path)

    def test_distinct_drafts_generate_boards_without_similarity_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            a, b, c = tdir / "a.png", tdir / "b.png", tdir / "c.png"
            self._make_draft(a, (20, 100, 260, 350))
            self._make_draft(b, (280, 420, 520, 680))
            self._make_draft(c, (40, 700, 500, 920))

            report = visual_proof.build_proof_pack([a, b, c], tdir / "out")
            self.assertEqual(report["warnings"], [])
            self.assertTrue(Path(report["outputs"]["blind_160_board"]).exists())
            self.assertTrue(Path(report["outputs"]["read_360_board"]).exists())
            self.assertTrue(report["drafts"]["A"]["is_9_16"])

    def test_identical_drafts_trigger_silhouette_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            a, b, c = tdir / "a.png", tdir / "b.png", tdir / "c.png"
            self._make_draft(a, (100, 200, 440, 500))
            self._make_draft(b, (100, 200, 440, 500))
            self._make_draft(c, (40, 700, 500, 920))

            report = visual_proof.build_proof_pack([a, b, c], tdir / "out")
            self.assertTrue(any("A_vs_B" in w for w in report["warnings"]))


class TestQrVerify(unittest.TestCase):
    def test_clean_quiet_zone_vs_eaten_quiet_zone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            clean = tdir / "clean_qr.png"
            im = Image.new("RGB", (180, 180), (255, 255, 255))
            draw = ImageDraw.Draw(im)
            draw.rectangle((30, 30, 150, 150), fill=(15, 15, 15))
            im.save(clean)

            res_clean = qr_verify.inspect_qr(clean)
            self.assertTrue(res_clean["size_ok_min_120px"])
            self.assertTrue(res_clean["quiet_zone_ok"])
            self.assertTrue(res_clean["contrast_ok"])

            eaten = tdir / "eaten_qr.png"
            im2 = Image.new("RGB", (180, 180), (30, 30, 30))
            draw2 = ImageDraw.Draw(im2)
            draw2.rectangle((30, 30, 150, 150), fill=(250, 250, 250))
            im2.save(eaten)

            res_eaten = qr_verify.inspect_qr(eaten)
            self.assertFalse(res_eaten["quiet_zone_ok"])


class TestVideoRoughcut(unittest.TestCase):
    def test_environment_probe_is_honest(self) -> None:
        env = video_roughcut.probe_environment()
        self.assertIn(env["status"], {"READY", "ENVIRONMENT_MISSING_FFMPEG"})
        if env["status"] == "ENVIRONMENT_MISSING_FFMPEG":
            res = video_roughcut.validate_roughcut_trio([Path("a.mp4"), Path("b.mp4"), Path("c.mp4")])
            self.assertFalse(res["checked"])
            self.assertEqual(res["status"], "ENVIRONMENT_MISSING_FFMPEG")


if __name__ == "__main__":
    unittest.main()
