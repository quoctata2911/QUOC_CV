"""Fetch the official initialization weights and optional HCMC test samples."""

from pathlib import Path
import argparse
import hashlib
import shutil
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    "weights/yolo11n.pt": (
        "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt",
        "0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1",
    ),
    "data/samples/saigon.webm": (
        "https://upload.wikimedia.org/wikipedia/commons/c/c6/Saigon_traffic-oVbn3HeLDA0.webm",
        "a132616757361db084f10de228163d2d75ed93c9fd5fc1e28ef942e74c01ae5f",
    ),
    "data/samples/hcmc.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/4/4e/Motorcycles_in_Ho_Chi_Minh_City.jpg",
        "536425fc7fffd325fa547dd8b7a187850fa205b9fbf674df8ae9a287a4020888",
    ),
    "data/samples/smile.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/9/96/Smile_in_Traffic.jpg",
        "30611af1c3c1c495bd48ea5757f7cf17a548aa26d823aa1bd55667e04a217f4c",
    ),
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--weights-only", action="store_true")
    args = p.parse_args()
    for name, (url, digest) in ASSETS.items():
        if args.weights_only and not name.startswith("weights/"):
            continue
        dest = ROOT / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        temp = dest.with_suffix(".part")
        if not dest.is_file():
            req = Request(
                url, headers={"User-Agent": "QUOC-CV/1.0 (local research data preparation)"}
            )
            with urlopen(req, timeout=120) as response, temp.open("wb") as out:
                shutil.copyfileobj(response, out)
        check = dest if dest.is_file() else temp
        with check.open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != digest:
                raise ValueError(f"File changed, check before use: {check}")
        if check != dest:
            check.replace(dest)
        print(f"Verified {name}")


if __name__ == "__main__":
    main()
