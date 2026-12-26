"""Build the Vietnamese motorcycle subsets. Read ZIP members without extracting paths."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1] / "data"
SPLITS = ("train", "val", "test")
SOURCES = {
    "plates": (
        "miahuynh04/vietnamese-license-plate-detection",
        "detection-v1.zip",
        "10554393d6daf331525b627926426417d33867d59a3dcc11c181008acfa7f66f",
    ),
    "ocr": (
        "wirqhuy/vietnamese-license-plate-ocr",
        "ocr-v1.zip",
        "eb3661f23e051af4e632ec7bfcec3daad534e0a353c16c0888dc9dfe84c814a8",
    ),
}


def archive(task: str, download: bool) -> zipfile.ZipFile:
    slug, filename, expected = SOURCES[task]
    path = ROOT / task / "raw" / filename
    if not path.exists():
        if not download:
            raise FileNotFoundError(f"Missing {path}. Run with --download")
        path.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://www.kaggle.com/api/v1/datasets/download/{slug}?datasetVersionNumber=1"
        temp = path.with_suffix(".partial")
        with urllib.request.urlopen(url, timeout=120) as response, temp.open("wb") as out:
            shutil.copyfileobj(response, out)
        if not zipfile.is_zipfile(temp):
            raise ValueError(f"Expected ZIP from {url}. Check the Kaggle dataset page.")
        temp.replace(path)
    digest = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError(f"{path}: archive differs from the inspected v1. Verify before reusing.")
    return zipfile.ZipFile(path)


def decode(blob: bytes, name: str) -> np.ndarray:
    image = cv2.imdecode(np.frombuffer(blob, np.uint8), cv2.IMREAD_GRAYSCALE)
    if image is None or min(image.shape) < 4:
        raise ValueError(f"Invalid image: {name}")
    return image


def feature(crop: np.ndarray) -> np.ndarray:
    # High normalized pixel correlation is a warning for near-identical crops,
    # not a substitute for shared ground-truth vehicle IDs.
    small = cv2.resize(crop, (32, 24), interpolation=cv2.INTER_AREA).astype(np.float32)
    small -= small.mean()
    return small.ravel() / max(float(np.linalg.norm(small)), 1e-6)


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def report(task, **metrics):
    slug, _, digest = SOURCES[task]
    info = {
        "source": f"https://www.kaggle.com/datasets/{slug}",
        "version": 1,
        "sha256": digest,
        "license_as_listed_by_uploader": "MIT",
        **metrics,
    }
    (ROOT / task / "report.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(task, metrics["images"])


def prepare_detection(z: zipfile.ZipFile):
    out = ROOT / "plates"
    for folder in ("images", "labels"):
        for split in SPLITS:
            (out / folder / split).mkdir(parents=True, exist_ok=True)
    rows, features, sets, seen = [], [], [], set()
    counts, boxes = Counter(), Counter()
    for name in sorted(z.namelist()):
        # Exclude cars, unrelated plate types, and artificially padded copies.
        hit = re.fullmatch(r"xemay(BigPlate)?([0-9]+)\.jpg", Path(name).name)
        if not hit:
            continue
        big, index = hit[1], int(hit[2])
        if not big and index >= 1740:
            continue
        # Fixed camera in train. Hold out two contiguous outdoor image series.
        split = ("val" if index >= 184 else "test") if big else "train"
        blob = z.read(name)
        image = decode(blob, name)
        digest = hashlib.sha256(image.tobytes()).hexdigest()
        if digest in seen:
            raise ValueError(f"Duplicate detection image: {name}")
        seen.add(digest)
        height, width = image.shape
        label = name.replace("/images/", "/labels/")[:-4] + ".txt"
        lines = z.read(label).decode().splitlines()
        if not lines:
            raise ValueError(f"Unexpected missing box: {name}")
        for line in lines:
            cls, x, y, w, h = map(float, line.split())
            left, right = (x - w / 2), (x + w / 2)
            top, bottom = (y - h / 2), (y + h / 2)
            if not (
                cls == 0 and -1e-6 <= left < right <= 1.000001 and -1e-6 <= top < bottom <= 1.000001
            ):
                raise ValueError(f"Invalid YOLO annotation in {label}")
            patch = image[
                round(top * height) : round(bottom * height),
                round(left * width) : round(right * width),
            ]
            features.append(feature(patch))
            sets.append(split)
        key = Path(name).stem
        (out / "images" / split / f"{key}.jpg").write_bytes(blob)
        (out / "labels" / split / f"{key}.txt").write_text(
            "\n".join(lines) + "\n", encoding="ascii"
        )
        counts[split] += 1
        boxes[split] += len(lines)
        rows.append((split, key, name, digest))
    # Omitting path makes Ultralytics resolve relative to this file's directory.
    (out / "data.yaml").write_text(
        "train: images/train\nval: images/val\ntest: images/test\nnc: 1\nnames: [plate]\n",
        encoding="utf-8",
    )
    write_csv(out / "manifest.csv", ["split", "id", "source", "decoded_sha256"], rows)
    report(
        "plates",
        images=counts,
        boxes=boxes,
        source_images=8259,
        excluded_padded=750,
        split_rule="Train xemay0..1739 (gate), val xemayBigPlate184..243, "
        "test xemayBigPlate0..183 (outdoor parked motorcycles).",
        limitation="No plate text or vehicle IDs. Not a road traffic benchmark.",
    )
    return np.stack(features), np.asarray(sets)


def prepare_ocr(z: zipfile.ZipFile, detection):
    out = ROOT / "ocr"
    (out / "images").mkdir(parents=True, exist_ok=True)
    prefix = "lp_ocr_dataset_vi/"
    candidates = defaultdict(list)
    rejected = Counter()
    for old_split in ("train", "val"):
        raw = z.read(prefix + "labels/" + old_split + ".txt").decode("utf-8")
        for line in raw.splitlines():
            name, transcription = line.split("\t")
            text = "".join(transcription.upper().split())
            family = Path(name).stem.split("_")[0]
            if not (family in {"mb", "type2", "type6"} or (family == "type3" and "MĐ" in text)):
                rejected["other_groups"] += 1
                continue
            # A dataset scope, not a legal validity check on model outputs.
            if not re.fullmatch(r"[0-9]{2}(?:[A-Z][A-Z0-9]|MĐ[0-9])[0-9]{4,5}", text):
                rejected["outside_target_format"] += 1
                continue
            blob = z.read(prefix + name)
            image = decode(blob, name)
            key = hashlib.sha256(image.tobytes()).hexdigest()
            candidates[key].append((name, text, feature(image)))
    entries = []
    for group in candidates.values():
        if len({g[1] for g in group}) > 1:
            rejected["conflicting_labels"] += len(group)
            continue
        rejected["duplicate_pixels"] += len(group) - 1
        entries.append(group[0])
    det, det_sets = detection
    scores = np.stack([e[2] for e in entries]) @ det.T
    # Keep the entire mb_ series (similar gate camera) on the training side.
    # Group all OCR variants by plate text. If a close crop match is found
    # across tasks, respect the detector's partition too.
    forced = defaultdict(set)
    for idx, (name, text, _) in enumerate(entries):
        if Path(name).name.startswith("mb_"):
            forced[text].add("train")
        forced[text].update(det_sets[scores[idx] >= 0.90].tolist())
    splits, manifest = defaultdict(list), []
    for name, text, _ in entries:
        if len(forced[text]) > 1:
            rejected["cross_task_conflict"] += 1
            continue
        bucket = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16) % 100
        split = next(
            iter(forced[text]), "test" if bucket < 15 else "val" if bucket < 30 else "train"
        )
        filename = "images/" + Path(name).name
        (out / filename).write_bytes(z.read(prefix + name))
        splits[split].append((filename, text))
        manifest.append((split, filename, name))
    for split in SPLITS:
        write_csv(out / f"{split}.csv", ["image", "text"], sorted(splits[split]))
    write_csv(out / "manifest.csv", ["split", "image", "source"], manifest)
    report(
        "ocr",
        images={s: len(splits[s]) for s in SPLITS},
        rejected=rejected,
        unique_plates={s: len({t for _, t in splits[s]}) for s in SPLITS},
        source_images=6643,
        matching_crops_at_0_90=int((scores.max(axis=1) >= 0.90).sum()),
        split_rule="Plate text grouped. mb_ gate-like crops kept in train. "
        "Highly correlated detector crops constrain matching OCR groups.",
        limitation="No shared vehicle IDs. Image similarity does not exclude all overlap. "
        "OCR labels are source transcriptions and may contain errors.",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Fetch missing Kaggle v1 ZIPs")
    args = parser.parse_args()
    with archive("plates", args.download) as z:
        detection = prepare_detection(z)
    with archive("ocr", args.download) as z:
        prepare_ocr(z, detection)


if __name__ == "__main__":
    main()
