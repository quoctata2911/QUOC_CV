"""Download pinned Kaggle archives and prepare two separate YOLO detection datasets."""

import argparse
import csv
import hashlib
import io
import json
import math
import re
import shutil
from collections import Counter
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1] / "data" / "helmets"
SOURCES = {
    "main": (
        "aneesarom/rider-with-helmet-without-helmet-number-plate",
        3,
        "71b086522c66f7a60178cd320723a59dbe2d59de7853df39cd1da08da66fe05f",
        "Apache 2.0 (Kaggle metadata, underlying online images may carry other rights)",
        ["rider", "with_helmet", "without_helmet", "license_plate"],
        [1, 2, 0, 3],
    ),
    "vn": (
        "hquan345/helmet-person-motorbike",
        1,
        "8efdbb2f835f0c6dcc937cd806f90d9031c2f96fe61819adc41457151ceac297",
        "Community Data License Agreement - Sharing - Version 1.0 (Kaggle metadata)",
        ["person", "motorcycle", "helmet"],
        [0, 1, 2],
    ),
}


def fetch(root, slug, version, expected):
    archive = root / "raw" / f"{slug.split('/')[0]}_v{version}.zip"
    archive.parent.mkdir(exist_ok=True, parents=True)
    source = archive
    if not archive.exists():
        url = (
            f"https://www.kaggle.com/api/v1/datasets/download/{slug}?datasetVersionNumber={version}"
        )
        source = archive.with_suffix(".zip.part")
        with urlopen(url, timeout=120) as response, source.open("wb") as output:
            shutil.copyfileobj(response, output, length=1024 * 1024)
    digest = hashlib.sha256()
    with source.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(
            f"Unexpected archive checksum: {source}. Check the downloaded file and version."
        )
    if source != archive:
        source.replace(archive)
    return archive


def split_for(key, filename):
    stem = Path(filename).stem
    if key == "vn":
        # A clip's frame numbers follow IMG_NNNN_. Keep the whole sequence together.
        group = re.fullmatch(r"(IMG_\d{4})(?:_\d+)?", stem)[1]
        if group in {"IMG_8106", "IMG_8107"}:
            return "val", group
        if group in {"IMG_8112", "IMG_8113"}:
            return "test", group
        return "train", group
    # The original validation partition contains a stock-photo series also found
    # in train (new51, new92, new137). Keep these images in the same partition.
    if stem in {"new51", "new92", "new137"}:
        return "train", "series_51"
    if filename.startswith("train/"):
        return "train", stem
    test_ids = {0, 4, 28, 47, 56, 74, 86, 94, 113, 127}
    return ("test" if int(stem[3:]) in test_ids else "val"), stem


def parse_boxes(raw, remap):
    boxes = []
    for line in raw.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        label, cx, cy, w, h = line.split()
        label = int(label)
        x, y, width, height = map(float, (cx, cy, w, h))
        valid = all(math.isfinite(v) for v in (x, y, width, height))
        margin = min(x - width / 2, y - height / 2, 1 - x - width / 2, 1 - y - height / 2)
        if not valid or not 0 <= label < len(remap) or min(width, height) <= 0 or margin < -1e-5:
            raise ValueError(f"Corrupt or out of bounds annotation: {line}")
        boxes.append(f"{remap[label]} {cx} {cy} {w} {h}")
    return list(dict.fromkeys(boxes))


def prepare(root, key):
    slug, version, digest, license_name, names, remap = SOURCES[key]
    archive = fetch(root, slug, version, digest)
    dst = root if key == "main" else root / key
    splits = ("train", "val", "test")
    counts = {s: Counter() for s in splits}
    seen, groups, skipped, manifest = set(), {}, {}, []
    with ZipFile(archive) as files:
        if key == "main" and files.read("classes.txt").decode().splitlines() != [
            "with helmet",
            "without helmet",
            "rider",
            "number plate",
        ]:
            raise ValueError("Unexpected label vocabulary")
        for entry in sorted(files.namelist()):
            if "/images/" not in entry or entry.endswith("/"):
                continue
            stem = Path(entry).stem
            if not re.fullmatch(r"[A-Za-z0-9_]+", stem):
                raise ValueError(f"Invalid filename: {entry}")
            if key == "main" and stem in {"new3", "new128"}:
                skipped[entry] = "GIF/AVIF with .jpg extension; inconsistent decoder support"
                continue
            label = Path(entry.replace("/images/", "/labels/")).with_suffix(".txt").as_posix()
            boxes = parse_boxes(files.read(label), remap)
            if not boxes:
                skipped[entry] = "No annotations; background not verified"
                continue
            raw = files.read(entry)
            sha = hashlib.sha256(raw).hexdigest()
            if sha in seen:
                skipped[entry] = "Duplicate image"
                continue
            seen.add(sha)
            # Some files marked JPG actually contain PNG or WebP. Preserve bytes.
            with Image.open(io.BytesIO(raw)) as image:
                ext = {"PNG": "png", "JPEG": "jpg", "WEBP": "webp"}[image.format]
                width, height = image.size
                image.verify()
            decoded = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
            if decoded is None or decoded.shape[:2] != (height, width) or min(height, width) < 10:
                raise ValueError(f"Unreadable image or unexpected orientation: {entry}")
            split, group = split_for(key, entry)
            if groups.setdefault(group, split) != split:
                raise ValueError(f"Group crosses splits: {group}")
            image_path = dst / "images" / split / f"{stem}.{ext}"
            label_path = dst / "labels" / split / f"{stem}.txt"
            image_path.parent.mkdir(parents=True, exist_ok=True)
            label_path.parent.mkdir(parents=True, exist_ok=True)
            image_path.write_bytes(raw)
            label_path.write_text("\n".join(boxes) + "\n", encoding="utf-8")
            counts[split]["images"] += 1
            counts[split].update(names[int(box.split()[0])] for box in boxes)
            manifest.append(
                (
                    split,
                    group,
                    entry,
                    image_path.relative_to(dst).as_posix(),
                    sha,
                    width,
                    height,
                    len(boxes),
                )
            )
    for split in splits:
        if not all(counts[split][name] for name in names):
            raise ValueError(f"Missing classes: {split}")
    with (dst / "manifest.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(
            ["split", "group", "archive_entry", "image", "sha256", "width", "height", "boxes"]
        )
        writer.writerows(manifest)
    summary = {
        "source": "https://www.kaggle.com/datasets/" + slug,
        "version": version,
        "archive_sha256": digest,
        "license": license_name,
        "classes": names,
        "counts": counts,
        "skipped": skipped,
        "notes": (
            "Whole rider + bike groups, head status and plate boxes. No OCR strings. Online source "
            "photos; original validation subdivided, known shared stock series moved to train. "
            "No reliable scene IDs. Small exploratory validation/test only."
            if key == "main"
            else "IDs inferred from box positions and visual inspection; no source class map. "
            "Samples show Vietnamese traffic, no geolocation metadata verified. Split by file prefix, "
            "not necessarily by camera. No negative helmet labels; missing boxes are not violations."
        ),
    }
    (dst / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    # Without 'path', Ultralytics resolves relative paths from the YAML's parent.
    config = "".join(f"{s}: images/{s}\n" for s in splits)
    config += f"nc: {len(names)}\nnames: {json.dumps(names)}\n"
    (dst / "data.yaml").write_text(config, encoding="utf-8")
    print(key, json.dumps(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--dataset", choices=("main", "vn", "both"), default="both")
    args = parser.parse_args()
    for dataset in SOURCES if args.dataset == "both" else [args.dataset]:
        prepare(args.root.resolve(), dataset)
