"""Build a compact training set from prepare_edge.py and prepare_helmets.py outputs."""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import random

import cv2
import numpy as np
import yaml

from prepare_edge import NAMES, perceptual_hash

DATA = Path(__file__).resolve().parents[1] / "data"
ROOT = DATA / "head_mix"
SEED = 20261226


def read_manifest(source):
    with (DATA / source / "manifest.csv").open(encoding="utf-8", newline="") as f:
        return [dict(row, source=source) for row in csv.DictReader(f)]


def select_edge(rows):
    groups = defaultdict(list)
    for row in rows:
        if row["split"] == "train":
            groups[row["group"]].append(row)
    rng = random.Random(SEED)
    chosen = []
    for group in groups.values():
        rng.shuffle(group)
    while len(chosen) < 390:
        available = [k for k, group in groups.items() if group]
        if not available:
            raise ValueError("Insufficient EdgeVision train data")
        rng.shuffle(available)
        chosen.extend(groups[k].pop() for k in available[: 390 - len(chosen)])
    return chosen


def convert(row):
    src = row["source"]
    path = DATA / src / row["image"]
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != row["sha256"]:
        raise ValueError(f"Source file changed: {path}")
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Unreadable image: {path}")
    scale = min(1, 704 / max(image.shape[:2]))
    if scale < 1:
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    stem = f"{src}_{path.stem}"
    output = ROOT / "images" / "train" / f"{stem}.jpg"
    if not cv2.imwrite(str(output), image, [cv2.IMWRITE_JPEG_QUALITY, 95]):
        raise ValueError(f"Could not write {output}")
    boxes, classes = [], Counter()
    label_path = DATA / src / "labels" / "train" / f"{path.stem}.txt"
    mapping = [0, 1, 2] if src == "edge" else [0, 2, 1, None]
    for line in label_path.read_text().splitlines():
        cls, *coords = line.split()
        new = mapping[int(cls)]
        if new is not None:
            boxes.append(" ".join([str(new), *coords]))
            classes[NAMES[new]] += 1
    if not boxes:
        raise ValueError(f"No head or rider labels: {label_path}")
    (ROOT / "labels" / "train" / f"{stem}.txt").write_text("\n".join(boxes) + "\n")
    return (
        output.relative_to(ROOT).as_posix(),
        hashlib.sha256(output.read_bytes()).hexdigest(),
        classes,
        perceptual_hash(image),
    )


def main():
    edge, main_rows = read_manifest("edge"), read_manifest("helmets")
    held = [row for row in edge if row["split"] in ("val", "test")]
    train = select_edge(edge) + [row for row in main_rows if row["split"] == "train"]
    sources = Counter(row["source"] for row in train)
    if sources != {"edge": 390, "helmets": 103}:
        raise ValueError(f"Unexpected training sources: {sources}")
    split_groups, identities, reports = {}, set(), {}
    for source, names in [
        ("edge", NAMES),
        ("helmets", [NAMES[0], NAMES[2], NAMES[1], "license_plate"]),
    ]:
        directory = DATA / source
        if yaml.safe_load((directory / "data.yaml").read_text())["names"] != names:
            raise ValueError(f"Unexpected classes: {source}")
        reports[source] = json.loads((directory / "summary.json").read_text())
    for row in held + train:
        group = row["source"], row["group"]
        if (
            split_groups.setdefault(group, row["split"]) != row["split"]
            or row["sha256"] in identities
        ):
            raise ValueError(f"Overlapping group or duplicate source: {group}")
        identities.add(row["sha256"])
    for kind in ["images", "labels"]:
        (ROOT / kind / "train").mkdir(parents=True, exist_ok=True)
    counts = Counter(images=len(train))
    hashes = {row["sha256"] for row in held}
    held_phashes = [int(row["phash"], 16) for row in held]
    manifest = []
    cv2.setNumThreads(1)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for row, (image, digest, classes, phash) in zip(train, pool.map(convert, train)):
            if digest in hashes or any((phash ^ h).bit_count() <= 6 for h in held_phashes):
                raise ValueError(f"Potential duplicate: {image}")
            hashes.add(digest)
            counts.update(classes)
            manifest.append(
                (
                    "train",
                    row["source"],
                    row["group"],
                    row["image"],
                    image,
                    digest,
                    sum(classes.values()),
                )
            )
    for row in held:
        manifest.append(
            (
                row["split"],
                "edge",
                row["group"],
                row["image"],
                "../edge/" + row["image"],
                row["sha256"],
                row["boxes"],
            )
        )
    if {p.relative_to(ROOT).as_posix() for p in (ROOT / "images/train").glob("*")} != {
        r[4] for r in manifest if r[0] == "train"
    }:
        raise ValueError("Unexpected training files. Check data/head_mix/images/train.")
    with (ROOT / "manifest.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["split", "source", "group", "source_image", "image", "sha256", "boxes"])
        writer.writerows(manifest)
    summary = {
        "classes": NAMES,
        "seed": SEED,
        "train_sources": sources,
        "counts": {"train": counts, **{s: reports["edge"]["counts"][s] for s in ("val", "test")}},
        "sources": {
            k: {field: r[field] for field in ("source", "license")} for k, r in reports.items()
        },
        "notes": "Round-robin across shuffled EdgeVision train groups plus all main Kaggle train images. "
        "JPEG longest side <=704, plate labels dropped, head classes aligned with EdgeVision. "
        "See ../edge/LICENSE.txt for attribution. Evaluation reuses full EdgeVision val/test only. "
        "Group, SHA256 and perceptual checks cannot exclude all unseen scene overlap.",
    }
    (ROOT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (ROOT / "data.yaml").write_text(
        "train: images/train\nval: ../edge/images/val\ntest: ../edge/images/test\n"
        f"nc: 3\nnames: {json.dumps(NAMES)}\n"
    )
    print(summary["counts"])


if __name__ == "__main__":
    main()
