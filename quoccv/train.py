"""Train and evaluate the three detection heads independently."""

import argparse
import json
from pathlib import Path
import shutil

from . import ROOT

SETS = {"helmet": "helmets", "plate": "plates", "bike": "helmets/vn"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task", choices=SETS)
    p.add_argument("--data", type=Path)
    p.add_argument("--init", type=Path, default=ROOT / "weights/yolo11n.pt")
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--batch", type=int, default=12)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--device", default=None)
    p.add_argument("--workers", type=int, default=0)
    p.add_argument("--cache", action="store_true", help="Cache resized images in RAM")
    p.add_argument("--fraction", type=float, default=1.0)
    p.add_argument("--eval-only", action="store_true")
    p.add_argument("--run", help="Separate experiment name under runs/")
    args = p.parse_args()
    if args.run and (not args.run.isidentifier() or args.run in {"yolo11n", "ocr"}):
        p.error("--run must be a short, non-reserved experiment name")
    data = (args.data or ROOT / "data" / SETS[args.task] / "data.yaml").resolve()
    if not data.is_file():
        p.error(f"Missing {data}. Run the data preparation step first.")
    from ultralytics import YOLO

    folder = ROOT / "runs"
    name = args.run or args.task
    target = ROOT / "weights" / f"{name}.pt"
    target.parent.mkdir(exist_ok=True)
    common = dict(
        data=str(data),
        device=args.device,
        imgsz=args.imgsz,
        batch=args.batch,
        workers=args.workers,
        project=str(folder),
        plots=False,
        verbose=False,
    )
    if not args.eval_only:
        if not args.init.is_file():
            p.error("Provide a local YOLO checkpoint with --init.")
        model = YOLO(args.init)

        def progress(trainer):
            print(
                f"{name} {trainer.epoch + 1}/{args.epochs}: "
                f"val mAP50={trainer.metrics.get('metrics/mAP50(B)',0):.3f}",
                flush=True,
            )

        model.add_callback("on_fit_epoch_end", progress)
        model.train(
            **common,
            epochs=args.epochs,
            name=name,
            seed=42,
            patience=10,
            fraction=args.fraction,
            cache=args.cache,
            amp=False,
            optimizer="AdamW",
            lr0=0.001,
            warmup_epochs=min(args.epochs / 5, 2),
            fliplr=0 if args.task == "plate" else 0.5,
            mosaic=0.35,
            close_mosaic=min(5, args.epochs // 4),
            degrees=4,
            scale=0.25,
            translate=0.07,
            save=True,
            deterministic=True,
        )
        shutil.copy2(model.trainer.best, target)
    model = YOLO(target)
    results = model.val(**common, split="test", name=name + "_test")
    stats = {
        **{k: float(v) for k, v in results.results_dict.items()},
        "by_class": {
            model.names[int(c)]: dict(
                zip(
                    ("precision", "recall", "map50", "map50_95"),
                    map(float, results.box.class_result(i)),
                )
            )
            for i, c in enumerate(results.box.ap_class_index)
        },
    }
    (Path(results.save_dir) / "test.json").write_text(json.dumps(stats, indent=2), encoding="utf8")
    print(target, results.save_dir, stats)


if __name__ == "__main__":
    main()
