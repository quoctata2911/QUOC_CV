"""Head-level transfer check on complete annotated test images + partial HCMC panel."""

import argparse
import json
from pathlib import Path

import cv2
import yaml
from ultralytics import YOLO

from . import ROOT
from .events import Box, iou
from .vision import auxiliary_detections, detect


def check_panel(model, args):
    panel = json.loads((ROOT / "docs/vn-audit.json").read_text(encoding="utf8"))
    bike = YOLO(args.bike) if args.bike else None
    matches = []
    for sample in panel["samples"]:
        path = str(ROOT / sample["path"])
        if sample["frame"] is None:
            image = cv2.imread(path)
        else:
            cap = cv2.VideoCapture(path)
            cap.set(cv2.CAP_PROP_POS_FRAMES, sample["frame"])
            ok, image = cap.read()
            cap.release()
            if not ok:
                raise OSError(path)
        h, w = image.shape[:2]
        if [w, h] != sample["size"]:
            raise ValueError("Panel image resolution mismatch")
        predictions = detect(model, image, args.imgsz, args.device, 0.3)
        if bike:
            _, covered = auxiliary_detections(bike, image, args.bike_imgsz, args.device)
            predictions.extend(covered)
        for group in sample["groups"]:
            for head in group["heads"]:
                if head["status"] == "uncertain":
                    continue
                ref = Box(head["box"], head["status"], 1.0)
                options = [
                    (iou(ref, b), b.label)
                    for b in predictions
                    if b.label in ("without_helmet", "with_helmet")
                    and b.score >= (0.5 if b.label == "without_helmet" else 0.3)
                ]
                overlap, label = max(options, default=(0.0, "miss"))
                matches.append(
                    {
                        "source": sample["path"],
                        "frame": sample["frame"],
                        "reference": ref.label,
                        "pred": label if overlap >= 0.5 else "miss",
                        "iou": round(overlap, 3),
                    }
                )
    return matches


def check_edge(model, args):
    base = ROOT / "data/edge"
    names = yaml.safe_load((base / "data.yaml").read_text())["names"]
    counts = {label: dict(tp=0, fp=0, fn=0) for label in ("with_helmet", "without_helmet")}
    files = sorted((base / "images" / args.split).glob("*.jpg"))
    if not files:
        raise FileNotFoundError("Prepare EdgeVision first")
    for path in files:
        image = cv2.imread(str(path))
        h, w = image.shape[:2]
        targets = []
        for line in (base / "labels" / args.split / (path.stem + ".txt")).read_text().splitlines():
            cls, x, y, a, b = map(float, line.split())
            tag = names[int(cls)]
            if tag in counts:
                targets.append(
                    Box(
                        ((x - a / 2) * w, (y - b / 2) * h, (x + a / 2) * w, (y + b / 2) * h),
                        tag,
                        1.0,
                    )
                )
        pred = detect(model, image, args.imgsz, args.device, 0.3)
        for candidate in sorted(pred, key=lambda b: -b.score):
            tag = candidate.label
            if tag not in counts or (tag == "without_helmet" and candidate.score < 0.5):
                continue
            overlap, index = max(
                ((iou(candidate, t), i) for i, t in enumerate(targets) if t.label == tag),
                default=(0.0, -1),
            )
            if overlap >= 0.5:
                targets.pop(index)
                counts[tag]["tp"] += 1
            else:
                counts[tag]["fp"] += 1
        for target in targets:
            counts[target.label]["fn"] += 1
    for row in counts.values():
        row["precision"] = row["tp"] / max(1, row["tp"] + row["fp"])
        row["recall"] = row["tp"] / max(1, row["tp"] + row["fn"])
    return {"images": len(files), "by_class": counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--helmet", type=Path, default=ROOT / "weights/head_mix.pt")
    parser.add_argument("--imgsz", type=int, default=512)
    parser.add_argument("--bike-imgsz", type=int, default=960)
    parser.add_argument("--split", choices=["val", "test"], default="test")
    parser.add_argument("--bike", type=Path, help="Extra helmet boxes for the HCMC panel only")
    parser.add_argument("--device", default=None)
    parser.add_argument("--panel-only", action="store_true")
    args = parser.parse_args()
    model = YOLO(args.helmet)
    report = {
        "model": args.helmet.name,
        "imgsz": args.imgsz,
        "split": args.split,
        "panel": check_panel(model, args) if args.split == "test" else [],
        "bike_imgsz": args.bike_imgsz,
        "panel_auxiliary": args.bike.name if args.bike else None,
    }
    if not args.panel_only:
        report["edge"] = check_edge(model, args)
    dest = ROOT / "runs" / (args.helmet.stem + "_audit")
    dest.mkdir(exist_ok=True, parents=True)
    filename = f"{'panel' if args.panel_only else 'audit'}_{args.split}_{args.imgsz}.json"
    (dest / filename).write_text(json.dumps(report, indent=2))
    print(report)


if __name__ == "__main__":
    main()
