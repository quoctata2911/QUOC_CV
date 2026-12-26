"""Inspect a local traffic video or still image with trained models."""

import argparse
from collections import deque
import csv
import json
from pathlib import Path
import time

import cv2
import imageio_ffmpeg
import numpy as np

from . import ROOT
from .events import Review
from .vision import Pipeline

FIELDS = ["track", "frame", "seconds", "score", "positives", "plate", "plate_votes", "evidence"]
COLORS = {"visible": (135, 219, 59), "bare": (42, 136, 255), "unknown": (206, 197, 170)}


def paint(image, bikes, heads, status, plates, reviews, private, seconds):
    h, w = image.shape[:2]
    scale = min(1.0, 1280 / w)
    width, height = int(w * scale) // 2 * 2, int(h * scale) // 2 * 2
    if not private:
        # Obscure the whole scene, including objects that the detectors missed.
        reduced = min(72, max(1, w // 14))
        image = cv2.resize(
            image, (reduced, max(1, round(h / w * reduced))), interpolation=cv2.INTER_AREA
        )
    canvas = cv2.resize(image, (width, height), interpolation=cv2.INTER_LINEAR)

    def draw(obj, color, caption="", thickness=2):
        x, y, u, v = [round(val * scale) for val in obj.xyxy]
        if not private and obj.label != "bike":
            cv2.rectangle(canvas, (x, y), (u, v), (45, 48, 50), -1)
        cv2.rectangle(canvas, (x, y), (u, v), color, thickness, cv2.LINE_AA)
        if caption:
            tw = cv2.getTextSize(caption, cv2.FONT_HERSHEY_SIMPLEX, 0.46, 1)[0][0]
            x, y = max(0, min(width - tw - 8, x)), max(20, y)
            cv2.rectangle(canvas, (x, y - 19), (x + tw + 8, y), color, -1)
            cv2.putText(
                canvas,
                caption,
                (x + 4, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.46,
                (24, 28, 30),
                1,
                cv2.LINE_AA,
            )

    for head in heads:
        draw(head, COLORS["bare" if head.label == "without_helmet" else "visible"])
    for bike in bikes:
        key = bike.track
        state = status[key][0]
        flag = reviews[key].first_alert is not None and not reviews[key].closed
        label = "REVIEW" if flag else {"visible": "HELMET", "bare": "CHECK", "unknown": "?"}[state]
        draw(bike, (55, 76, 255) if flag else COLORS[state], f"#{key} {label}")
        for plate in plates[key]:
            draw(plate, (255, 201, 95))
    cv2.rectangle(canvas, (0, 0), (min(385, width), 30), (34, 32, 26), -1)
    cv2.putText(
        canvas,
        f"QUOC CV   /   {seconds:.2f}s   /   {len(bikes)} tracks",
        (10, 21),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        1,
        cv2.LINE_AA,
    )
    return canvas


def write_jpg(file, image):
    ok, data = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not ok:
        raise OSError(f"Could not encode {file}")
    data.tofile(file)


def run(args):
    src, folder = args.source, args.out
    if not src.is_file():
        raise FileNotFoundError(src)
    still = src.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    cap = None if still else cv2.VideoCapture(str(src))
    fps = 1.0 if still else cap.get(cv2.CAP_PROP_FPS)
    if not np.isfinite(fps) or fps <= 0:
        raise ValueError("Cannot read video or invalid FPS")
    if folder.exists() and any(folder.iterdir()):
        raise FileExistsError(f"Choose a new --out directory, {folder} already has files")
    model = Pipeline(
        args.helmet,
        args.plate,
        args.ocr,
        args.bike,
        fps / args.stride,
        args.imgsz,
        args.threshold,
        args.device,
        args.bike_imgsz,
    )
    (folder / "evidence").mkdir(parents=True, exist_ok=True)
    history = deque(maxlen=7)
    reviews = {}
    video = None
    count, best_count = 0, -1
    start = time.perf_counter()
    try:
        while not args.limit or count < args.limit:
            if still:
                image = cv2.imdecode(np.fromfile(src, np.uint8), cv2.IMREAD_COLOR)
            else:
                ok, image = cap.read()
                if not ok:
                    break
            if image is None:
                raise ValueError("Unreadable image")
            bikes, heads, status, chosen, readings = model.step(image, reviews, count)
            updated = []
            for b in bikes:
                rec = reviews.setdefault(b.track, Review(b.track))
                previous = rec.best_frame
                rec.update(count, *status[b.track], readings.get(b.track))
                if rec.best_frame != previous:
                    updated.append(rec)
            annotated = paint(
                image,
                bikes,
                heads,
                status,
                chosen,
                reviews,
                args.private,
                count * args.stride / fps,
            )
            history.append((count, annotated))
            for rec in updated:
                write_jpg(
                    folder / "evidence" / f"{rec.track:04d}.jpg", dict(history)[rec.best_frame]
                )
            if len(bikes) > best_count:
                best_count = len(bikes)
                write_jpg(folder / "cover.jpg", annotated)
            if still:
                # Single-frame diagnostics are not temporal alerts.
                observations = [
                    {
                        "track": b.track,
                        "status": status[b.track][0],
                        "head_score": round(status[b.track][1], 4),
                        "plate_proposal": bool(chosen[b.track]),
                        "ocr_candidate": (
                            readings[b.track][0] if args.private and b.track in readings else ""
                        ),
                    }
                    for b in bikes
                ]
                (folder / "observations.json").write_text(
                    json.dumps(observations, indent=2, ensure_ascii=False), encoding="utf8"
                )
                count = 1
                break
            if video is None:
                video = imageio_ffmpeg.write_frames(
                    str(folder / "preview.mp4"),
                    (annotated.shape[1], annotated.shape[0]),
                    fps=fps / args.stride,
                    codec="libx264",
                    pix_fmt_in="bgr24",
                    macro_block_size=2,
                    output_params=[
                        "-preset",
                        "veryfast",
                        "-threads",
                        "2",
                        "-movflags",
                        "+faststart",
                    ],
                )
                video.send(None)
            video.send(annotated)
            count += 1
            for _ in range(args.stride - 1):
                if not cap.grab():
                    break
    finally:
        if cap is not None:
            cap.release()
        if video is not None:
            video.close()
    if not count:
        raise ValueError("No decodable frames")
    events = []
    for rec in reviews.values():
        if rec.first_alert is None:
            continue
        text, votes = rec.plate()
        frame = rec.best_frame * args.stride
        events.append(
            dict(
                track=rec.track,
                frame=frame,
                seconds=round(frame / fps, 3),
                score=round(rec.peak, 4),
                positives=rec.positives,
                plate=text if args.private else ("********" if text else ""),
                plate_votes=votes,
                evidence=f"evidence/{rec.track:04d}.jpg",
            )
        )
    events.sort(key=lambda event: event["frame"])
    with (folder / "events.csv").open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(events)
    public_name = (
        src.name if src.resolve() == (ROOT / "data/samples/saigon.webm").resolve() else "camera"
    )
    summary = dict(
        video=src.name if args.private else public_name,
        fps=fps,
        frames=count,
        tracks=len(reviews),
        alerts=len(events),
        plates_confirmed=sum(bool(e["plate"]) for e in events),
        stride=args.stride,
        private=args.private,
        elapsed_seconds=round(time.perf_counter() - start, 2),
        helmet=args.helmet.name,
        bike=args.bike.name if args.bike else "rider",
        plate=args.plate.name,
        ocr=args.ocr.name,
        threshold=args.threshold,
        imgsz=args.imgsz,
        bike_imgsz=args.bike_imgsz,
    )
    (folder / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf8"
    )
    if not still:
        from .report import write_report

        write_report(folder, summary, events)
    print(json.dumps(summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--out", type=Path, default=ROOT / "outputs" / time.strftime("%Y%m%d-%H%M%S")
    )
    for name, filename in (("helmet", "head_mix"), ("plate", "plate_mix"), ("ocr", "ocr")):
        parser.add_argument("--" + name, type=Path, default=ROOT / "weights" / f"{filename}.pt")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--bike", type=Path, default=ROOT / "weights/bike.pt", help="Separate motorcycle model"
    )
    mode.add_argument(
        "--groups",
        dest="bike",
        action="store_const",
        const=None,
        help="Track enclosing rider groups from the head detector instead",
    )
    parser.add_argument("--imgsz", type=int, default=512, help="Head detector input size")
    parser.add_argument("--bike-imgsz", type=int, default=960, help="Bike detector input size")
    parser.add_argument("--device", help="cpu, 0 or cuda:0")
    parser.add_argument("--threshold", type=float, default=0.5, help="Minimum bare-head score")
    parser.add_argument("--stride", type=int, default=1, help="Process every Nth frame")
    parser.add_argument("--limit", type=int, default=0, help="Maximum processed frames, 0 = all")
    parser.add_argument(
        "--private", action="store_true", help="Include visible source images and full plate text"
    )
    args = parser.parse_args()
    if args.device and args.device.isdigit():
        args.device = "cuda:" + args.device
    if (
        args.stride < 1
        or args.limit < 0
        or min(args.imgsz, args.bike_imgsz) < 32
        or not 0.1 <= args.threshold <= 1
    ):
        parser.error("Check stride, limit, image size and threshold")
    run(args)


if __name__ == "__main__":
    main()
