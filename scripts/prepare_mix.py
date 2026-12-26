"""Adapt to close crops and varied backgrounds using only training partitions."""

from pathlib import Path
import csv
import json
import random
import shutil

import cv2
import yaml

BASE = Path(__file__).resolve().parents[1] / "data"


def build():
    out = BASE / "plate_mix"
    images = out / "images/train"
    labels = out / "labels/train"
    for folder in (images, labels):
        folder.mkdir(exist_ok=True, parents=True)
    rng = random.Random(42)
    paths = sorted((BASE / "plates/images/train").glob("*.jpg"))
    rows = []
    # Subsample the dominant single camera. Also show the plate at a wider range of scales.
    for src in rng.sample(paths, min(290, len(paths))):
        txt = BASE / "plates/labels/train" / f"{src.stem}.txt"
        _, cx, cy, bw, bh = map(float, txt.read_text().split())
        shutil.copyfile(src, images / src.name)
        shutil.copyfile(txt, labels / txt.name)
        rows.append((src.name, src.relative_to(BASE).as_posix(), "original"))
        im = cv2.imread(str(src))
        h, w = im.shape[:2]
        side = min(w, h, round(max(bw * w, bh * h) * rng.uniform(1.6, 4.0)))
        x = min(w - side, max(0, round(cx * w - side * rng.uniform(0.35, 0.65))))
        y = min(h - side, max(0, round(cy * h - side * rng.uniform(0.35, 0.65))))
        coords = ((cx * w - x) / side, (cy * h - y) / side, bw * w / side, bh * h / side)
        if any(min(c, 1 - c) < extent / 2 for c, extent in zip(coords[:2], coords[2:])):
            continue
        name = "close_" + src.name
        if not cv2.imwrite(str(images / name), im[y : y + side, x : x + side]):
            raise IOError(name)
        (labels / ("close_" + txt.name)).write_text("0 " + " ".join(map(str, coords)) + "\n")
        rows.append((name, src.relative_to(BASE).as_posix(), f"{x},{y},{side}"))
    # Single-class supervision only. Do not label faces, helmets or riders as plates.
    for src in sorted((BASE / "helmets/images/train").glob("*")):
        txt = BASE / "helmets/labels/train" / f"{src.stem}.txt"
        boxes = [
            "0 " + line.split(maxsplit=1)[1]
            for line in txt.read_text().splitlines()
            if line.startswith("3 ")
        ]
        if not boxes:
            continue
        name = "road_" + src.name
        shutil.copyfile(src, images / name)
        (labels / ("road_" + txt.name)).write_text("\n".join(boxes) + "\n")
        rows.append((name, src.relative_to(BASE).as_posix(), "original"))
    with (out / "manifest.csv").open("w", newline="", encoding="utf8") as f:
        wr = csv.writer(f)
        wr.writerow(["name", "source", "crop_xy_side"])
        wr.writerows(rows)
    config = {
        "train": "images/train",
        "val": "../plates/images/val",
        "test": "../plates/images/test",
        "names": ["plate"],
    }
    (out / "data.yaml").write_text(yaml.safe_dump(config), encoding="utf8")
    print(json.dumps({"training_views": len(rows), "source_images": len({row[1] for row in rows})}))


if __name__ == "__main__":
    build()
