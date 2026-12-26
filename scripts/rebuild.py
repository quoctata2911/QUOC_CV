"""Reproduce local data and baseline models. Run from a Python 3.11/3.12 venv."""

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def launch(*args):
    print("Running", *args, flush=True)
    subprocess.run([sys.executable, "-u", *args], cwd=ROOT, check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["data", "train", "all"])
    p.add_argument("--device", default=None, help="0 for CUDA, cpu for CPU")
    p.add_argument(
        "--baselines", action="store_true", help="Also train the single-camera plate detector"
    )
    args = p.parse_args()
    if args.stage in {"data", "all"}:
        launch("scripts/fetch_assets.py")
        launch("scripts/prepare_helmets.py")
        launch("scripts/prepare_plates.py", "--download")
        launch("scripts/prepare_edge.py")
        launch("scripts/prepare_mix.py")
        launch("scripts/prepare_head_mix.py")
    if args.stage in {"train", "all"}:
        device = ["--device", args.device] if args.device else []
        ocr_device = "cuda:" + args.device if args.device and args.device.isdigit() else args.device
        launch(
            "-m", "quoccv.ocr", "--epochs", "55", *(["--device", ocr_device] if ocr_device else [])
        )

        def fit(task, epochs, size, batch, *extra):
            launch(
                "-m",
                "quoccv.train",
                task,
                "--epochs",
                str(epochs),
                "--imgsz",
                str(size),
                "--batch",
                str(batch),
                *device,
                *extra
            )

        fit("helmet", 32, 640, 8)
        fit("bike", 12, 640, 8)
        if args.baselines:
            fit("plate", 12, 448, 16)
        fit("plate", 12, 384, 16, "--run", "plate_mix", "--data", "data/plate_mix/data.yaml")
        fit(
            "helmet",
            10,
            512,
            12,
            "--run",
            "head_mix",
            "--data",
            "data/head_mix/data.yaml",
            "--init",
            "weights/helmet.pt",
        )
        launch(
            "-m",
            "quoccv.audit",
            "--helmet",
            "weights/head_mix.pt",
            "--bike",
            "weights/bike.pt",
            *device
        )


if __name__ == "__main__":
    main()
