"""Detector adapters. Keep class names explicit across datasets with different ID orders."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch
from ultralytics import YOLO
from ultralytics.trackers.byte_tracker import BYTETracker

from .events import Box, associate, helmet_observation, iou
from .ocr import PlateOCR


def detect(model, image, size, device, threshold, classes=None):
    result = model.predict(
        image, imgsz=size, device=device, conf=threshold, classes=classes, verbose=False, iou=0.5
    )[0]
    return [
        Box(tuple(row[:4]), model.names[int(row[5])], row[4])
        for row in result.boxes.data.cpu().tolist()
    ]


def get_crop(image, box, pad=0.03):
    height, width = image.shape[:2]
    x, y, u, v = box.xyxy
    x, y = max(0, round(x - pad * box.width)), max(0, round(y - pad * box.height))
    u, v = min(width, round(u + pad * box.width)), min(height, round(v + pad * box.height))
    return image[y:v, x:u], x, y


def tracker(frame_rate):
    params = SimpleNamespace(
        track_high_thresh=0.25,
        track_low_thresh=0.10,
        new_track_thresh=0.30,
        track_buffer=22,
        match_thresh=0.8,
        fuse_score=True,
    )
    result = BYTETracker(params, frame_rate=max(2, int(frame_rate)))
    # Do not revive the same ID after a long occlusion between two vehicles.
    result.max_time_lost = min(2, result.max_time_lost)
    return result


def auxiliary_detections(model, frame, size, device):
    ids = [i for i, name in model.names.items() if name in {"motorcycle", "helmet"}]
    values = detect(model, frame, size, device, 0.1, ids)
    bikes = [b for b in values if b.label == "motorcycle"]
    covered = [
        Box(b.xyxy, "with_helmet", b.score)
        for b in values
        if b.label == "helmet" and b.score >= 0.30
    ]
    return bikes, covered


class Pipeline:
    def __init__(
        self, helmet, plate, reader, bike, fps, size=512, threshold=0.5, device=None, bike_size=960
    ):
        files = [helmet, plate, reader] + ([bike] if bike else [])
        for path in files:
            if not Path(path).is_file():
                raise FileNotFoundError(f"Missing local model {path}")
        self.device = device or ("cuda:0" if torch.cuda.is_available() else "cpu")
        self.helmet = YOLO(helmet)
        self.bike = YOLO(bike) if bike else None
        self.plate = YOLO(plate)
        self.reader = PlateOCR(reader, torch.device(self.device))
        self.tracker = tracker(fps)
        self.size, self.threshold = size, threshold
        self.bike_size = bike_size
        if not {"rider", "with_helmet", "without_helmet"}.issubset(self.helmet.names.values()):
            raise ValueError("Helmet model requires rider, with_helmet, without_helmet")
        if not set(self.plate.names.values()) & {"plate", "license_plate"}:
            raise ValueError("Plate detector vocabulary is incorrect")
        if self.bike:
            self.bike_ids = [i for i, name in self.bike.names.items() if name == "motorcycle"]
            if not self.bike_ids:
                raise ValueError("Motorcycle model requires a motorcycle class")

    def tracks(self, frame, detections):
        from ultralytics.engine.results import Boxes

        values = np.asarray([(*b.xyxy, b.score, 0) for b in detections], dtype=np.float32)
        tracked = self.tracker.update(Boxes(values.reshape(-1, 6), frame.shape[:2]))
        return [Box(tuple(map(float, r[:4])), "bike", float(r[5]), int(r[4])) for r in tracked]

    def find_plates(self, frame, bikes, objects):
        # Detect on the higher-resolution original ROIs. Merge overlapping proposals
        # before ownership matching, including any from the full-frame helmet model.
        proposals = [o for o in objects if o.label == "license_plate" and o.score >= 0.4]
        for bike in bikes:
            crop, x, y = get_crop(frame, bike, 0.12)
            if min(crop.shape[:2]) < 36:
                continue
            for item in detect(self.plate, crop, 384, self.device, 0.35):
                if item.label in {"license_plate", "plate"}:
                    left, top, right, bottom = item.xyxy
                    proposals.append(
                        Box((x + left, y + top, x + right, y + bottom), "plate", item.score)
                    )
        keep = []
        for item in sorted(proposals, key=lambda a: -a.score):
            if all(iou(item, k) < 0.4 for k in keep):
                keep.append(item)
        return keep

    def step(self, image, reviews, index):
        objects = detect(self.helmet, image, self.size, self.device, 0.1)
        heads = [
            b
            for b in objects
            if b.label in {"with_helmet", "without_helmet"}
            and b.score >= (self.threshold if b.label == "without_helmet" else 0.30)
        ]
        if self.bike:
            detections, covered = auxiliary_detections(
                self.bike, image, self.bike_size, self.device
            )
            heads.extend(covered)
        else:
            detections = [obj for obj in objects if obj.label == "rider"]
        bikes = self.tracks(image, detections)
        grouped = self.bike is None
        owners = associate(bikes, heads, groups=grouped)
        status = {k: helmet_observation(h) for k, h in owners.items()}
        # Avoid reading unrelated plates. Retain a short post-alert window for a clearer view.
        wanted = [
            b
            for b in bikes
            if status[b.track][0] == "bare"
            or (
                b.track in reviews
                and not reviews[b.track].closed
                and reviews[b.track].best_frame is not None
                and index - reviews[b.track].best_frame <= 15
            )
        ]
        plates = self.find_plates(image, wanted, objects) if wanted else []
        chosen = associate(bikes, plates, plates=True, groups=grouped)
        readers = {}
        for b in wanted:
            if not chosen[b.track]:
                continue
            if any(h.mid[1] >= chosen[b.track][0].xyxy[1] for h in owners[b.track]):
                chosen[b.track] = []
                continue
            crop = get_crop(image, chosen[b.track][0], 0.015)[0]
            h, w = crop.shape[:2]
            if w >= 38 and h >= 24 and 0.65 <= w / h <= 2.3:
                readers[b.track] = crop
        readings = dict(zip(readers, self.reader(list(readers.values()))))
        return bikes, heads, status, chosen, readings
