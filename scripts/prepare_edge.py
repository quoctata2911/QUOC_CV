"""Build YOLO helmet data from Gajjar et al., EdgeVision Dataset v1 (CC BY 4.0)."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
from urllib.request import Request, urlopen
from zipfile import ZipFile

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1] / "data" / "edge"
URL = "https://data.mendeley.com/public-api/zip/j82bnw7gsr/download/1"
BASE = "EdgeVision Dataset/EdgeVision-Dataset/"
NAMES = ["rider", "without_helmet", "with_helmet"]
SPLITS = ["train", "val", "test"]
ARCHIVE_SHA256 = "fb4b86679833c5222bee846b361c75492517554cdc42e2d52c1025f77b6aa37d"


def fetch(root):
    archive = root / "source.zip"
    part = root / "source.zip.part"
    if not archive.is_file():
        offset = part.stat().st_size if part.exists() else 0
        request = Request(URL, headers={"Range": f"bytes={offset}-"} if offset else {})
        with urlopen(request, timeout=120) as response:
            mode = "ab" if response.status == 206 else "wb"
            with part.open(mode) as output:
                shutil.copyfileobj(response, output, 1024 * 1024)
    source = archive if archive.exists() else part
    with source.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != ARCHIVE_SHA256:
            raise ValueError(f"Verify EdgeVision v1 archive before proceeding: {source}")
    if source == part:
        part.replace(archive)
    return archive


def boxes_for(rows, width, height):
    # COCO has pixel coordinates. Only repair minor edge overshoots.
    boxes, clipped = [], 0
    for row in rows:
        c = row["category_id"] - 1
        x, y, w, h = row["bbox"]
        if c not in range(3) or not all(map(math.isfinite, (x, y, w, h))):
            raise ValueError("Invalid category or non-finite coordinates")
        left, top, right, bottom = max(0, x), max(0, y), min(width, x + w), min(height, y + h)
        overshoot = max(-x, -y, x + w - width, y + h - height)
        if overshoot > 3 or left >= right or top >= bottom:
            raise ValueError("Empty box or more than 3 px beyond frame")
        clipped += overshoot > 0
        coords = (
            (left + right) / (2 * width),
            (top + bottom) / (2 * height),
            (right - left) / width,
            (bottom - top) / height,
        )
        boxes.append(f"{c} " + " ".join(f"{v:.9f}" for v in coords))
    classes = {int(box[0]) for box in boxes}
    if 0 not in classes or not classes.intersection({1, 2}):
        raise ValueError("Missing bike or helmet status labels")
    return sorted(set(boxes)), clipped


def perceptual_hash(image):
    small = cv2.resize(image, (32, 32), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
    spectrum = cv2.dct(gray)[:8, :8].ravel()
    return int.from_bytes(np.packbits(spectrum > np.median(spectrum)).tobytes(), "big")


def decode(archive, stage, info, rows):
    idx = info["id"]
    name = f"Image_{idx:05d}.jpg"
    if info["file_name"] != name:
        raise ValueError(f"Unexpected filename for image {idx}")
    width, height = info["width"], info["height"]
    try:
        boxes, clipped = boxes_for(rows, width, height)
    except ValueError as exc:
        return name, str(exc)
    raw = archive.read(BASE + "images/" + name)
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if image is None or image.shape[:2] != (height, width):
        return name, "Unreadable JPEG or dimension mismatch"
    with Image.open(io.BytesIO(raw)) as src:
        exif = src.getexif()
        date, camera = exif.get(306), exif.get(272)
    session = (camera, date[:10]) if camera and date else None
    # Strip embedded GPS/EXIF and vendor trailers from training images.
    out = image
    if max(width, height) > 1920:
        scale = 1920 / max(width, height)
        out = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    ok, encoded = cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 95])
    if not ok:
        raise ValueError(f"Cannot encode {name}")
    (stage / name).write_bytes(encoded.tobytes())
    return name, dict(
        name=name,
        block=(idx - 1) // 20,
        boxes=boxes,
        clipped=clipped,
        sha256=hashlib.sha256(encoded).hexdigest(),
        phash=perceptual_hash(image),
        session=session,
        width=out.shape[1],
        height=out.shape[0],
    )


def assign_splits(samples):
    # Join blocks of 20 source IDs on matching camera/date or similar images.
    parent = {}

    def group(block):
        parent.setdefault(block, block)
        while parent[block] != block:
            parent[block] = parent[parent[block]]
            block = parent[block]
        return block

    for i, sample in enumerate(samples):
        for j in range(i):
            other = samples[j]
            same_day = sample["session"] and sample["session"] == other["session"]
            if same_day or (sample["phash"] ^ other["phash"]).bit_count() <= 6:
                a, b = group(sample["block"]), group(other["block"])
                parent[max(a, b)] = min(a, b)
    groups = defaultdict(list)
    for sample in samples:
        groups[group(sample["block"])].append(sample)
    # Balance both image and object counts without ever splitting a group.
    stats = {}
    for key, items in groups.items():
        counts = Counter(int(box[0]) for item in items for box in item["boxes"])
        stats[key] = np.array([len(items), counts[0], counts[1], counts[2]])
    target = np.array([0.8, 0.1, 0.1])[:, None] * sum(stats.values())
    current = np.zeros_like(target)
    for key in sorted(groups, key=lambda k: (-len(groups[k]), k)):
        delta = ((current + stats[key] - target) ** 2 - (current - target) ** 2) / target
        split = int(np.argmin(delta.sum(axis=1)))
        current[split] += stats[key]
        for item in groups[key]:
            item.update(split=SPLITS[split], group=key)
    if (current <= 0).any():
        raise ValueError("One or more splits lack a class")
    return len(groups)


def prepare(root):
    root.mkdir(parents=True, exist_ok=True)
    skipped, seen, samples = {}, {}, []
    counts = {s: Counter() for s in SPLITS}
    with ZipFile(fetch(root)) as archive:
        annotation = json.loads(archive.read(BASE + "labels/coco/annotations.json"))
        if [(c["id"], c["name"]) for c in annotation["categories"]] != [
            (1, "BikeWithRider"),
            (2, "NoHelmet"),
            (3, "Helmet"),
        ]:
            raise ValueError("Unexpected source classes")
        raw_boxes = defaultdict(list)
        for row in annotation["annotations"]:
            raw_boxes[row["image_id"]].append(row)
        stage = root / ".staging"
        stage.mkdir(exist_ok=True)
        cv2.setNumThreads(1)
        with ThreadPoolExecutor(max_workers=4) as pool:
            images = sorted(annotation["images"], key=lambda x: x["id"])
            for name, item in pool.map(
                lambda x: decode(archive, stage, x, raw_boxes[x["id"]]), images
            ):
                if isinstance(item, str):
                    skipped[name] = item
                elif item["sha256"] in seen:
                    skipped[name] = "Duplicate of " + seen[item["sha256"]]
                    (stage / name).unlink()
                else:
                    seen[item["sha256"]] = name
                    samples.append(item)
        n_groups = assign_splits(samples)
        for s in SPLITS:
            for folder in ("images", "labels"):
                (root / folder / s).mkdir(parents=True, exist_ok=True)
        with (root / "manifest.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "split",
                    "group",
                    "archive_entry",
                    "image",
                    "sha256",
                    "width",
                    "height",
                    "boxes",
                    "phash",
                    "clipped",
                ]
            )
            for sample in samples:
                s, name = sample["split"], sample["name"]
                relative = f"images/{s}/{name}"
                entry = BASE + "images/" + name
                (stage / name).replace(root / relative)
                label = root / "labels" / s / Path(name).with_suffix(".txt")
                label.write_text("\n".join(sample["boxes"]) + "\n", encoding="utf-8")
                counts[s]["images"] += 1
                counts[s].update(NAMES[int(box[0])] for box in sample["boxes"])
                writer.writerow(
                    [
                        s,
                        sample["group"],
                        entry,
                        relative,
                        sample["sha256"],
                        sample["width"],
                        sample["height"],
                        len(sample["boxes"]),
                        f"{sample['phash']:016x}",
                        sample["clipped"],
                    ]
                )
        (root / "LICENSE.txt").write_bytes(archive.read(BASE + "LICENSE.txt"))
    summary = {
        "source": "https://data.mendeley.com/datasets/j82bnw7gsr/1",
        "citation": "Gajjar et al. (2026), EdgeVision Dataset v1, doi:10.17632/j82bnw7gsr.1",
        "license": "CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ (see LICENSE.txt)",
        "archive_sha256": ARCHIVE_SHA256,
        "classes": NAMES,
        "counts": counts,
        "skipped": skipped,
        "groups": n_groups,
        "clipped_boxes": sum(s["clipped"] for s in samples),
        "notes": (
            "Class 0 is the entire bike with rider(s). No plate labels. Not verified as Vietnamese. "
            "COCO boxes converted to YOLO, duplicate boxes removed, edge overshoots up to 3 px clipped. "
            "Discarded invalid or incomplete frames and identical output images. "
            "Re-encoded JPEG quality 95, capped longer side at 1920 px and removed EXIF. "
            "Grouped consecutive blocks of 20 IDs, then linked matching camera/day metadata "
            "where available and 64-bit pHash distance <=6. "
            "Heuristic only: vehicle identities and full recording sessions are unknown."
        ),
    }
    (root / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    config = "".join(f"{s}: images/{s}\n" for s in SPLITS)
    (root / "data.yaml").write_text(
        config + f"nc: 3\nnames: {json.dumps(NAMES)}\n", encoding="utf-8"
    )
    print(json.dumps(counts), "skipped", len(skipped), "groups", n_groups)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    prepare(parser.parse_args().root.resolve())
