"""Exercise video export and privacy using the public clip and controlled detections."""

import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import cv2

from quoccv import ROOT
from quoccv.events import Box
from quoccv.infer import run


class Scenario:
    def step(self, image, reviews, index):
        bike = Box((500, 250, 790, 940), "bike", 0.90, 7)
        head = Box((581, 145, 651, 225), "without_helmet", 0.87)
        plate = Box((601, 640, 710, 718), "plate", 0.9)
        # The strongest frame is before the third vote. Its original timestamp is required.
        score = [0.83, 0.95, 0.91, 0.85][index]
        return [bike], [head], {7: ("bare", score)}, {7: [plate]}, {7: ("29AB12345", 0.91)}


@unittest.skipUnless((ROOT / "data/samples/saigon.webm").exists(), "Fetch demo assets first")
class VideoReport(unittest.TestCase):
    def test_anonymized_event_with_source_timestamp_and_playable_video(self):
        with TemporaryDirectory() as temp, patch("quoccv.infer.Pipeline", return_value=Scenario()):
            output = Path(temp)
            args = SimpleNamespace(
                source=ROOT / "data/samples/saigon.webm",
                out=output,
                limit=4,
                stride=3,
                private=False,
                helmet=Path("head.pt"),
                plate=Path("plate.pt"),
                ocr=Path("ocr.pt"),
                bike=Path("bike.pt"),
                device="cpu",
                threshold=0.5,
                imgsz=640,
                bike_imgsz=960,
            )
            run(args)
            with (output / "events.csv").open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["frame"], "3")
            self.assertEqual(float(rows[0]["seconds"]), 0.1)
            self.assertEqual(rows[0]["plate_votes"], "4")
            self.assertTrue((output / rows[0]["evidence"]).is_file())
            self.assertEqual(json.loads((output / "summary.json").read_text())["alerts"], 1)
            for name in ("index.html", "events.csv", "summary.json"):
                self.assertNotIn("29AB12345", (output / name).read_text(encoding="utf8"))
            cap = cv2.VideoCapture(str(output / "preview.mp4"))
            try:
                self.assertEqual(cap.get(cv2.CAP_PROP_FRAME_COUNT), 4)
                self.assertAlmostEqual(cap.get(cv2.CAP_PROP_FPS), 10, places=2)
                self.assertTrue(cap.read()[0])
            finally:
                cap.release()
