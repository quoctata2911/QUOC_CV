"""Read one Vietnamese motorcycle plate, in top-row then bottom-row order."""

import argparse
import csv
import json
import random
from pathlib import Path

import cv2
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from . import ROOT

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZĐ"
WIDTH, HEIGHT = 128, 64


def preprocess(image):
    if image is None or not image.size:
        raise ValueError("Empty plate crop")
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    return cv2.resize(gray, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)


class Reader(nn.Module):
    """Pool two text lines separately, then apply a shared sequence recognizer."""

    def __init__(self):
        super().__init__()
        blocks = []
        inp = 1
        for out in (32, 64, 96, 128):
            blocks.extend(
                [
                    nn.Conv2d(inp, out, 3, padding=1, bias=False),
                    nn.BatchNorm2d(out),
                    nn.SiLU(),
                    nn.Conv2d(out, out, 3, padding=1, bias=False),
                    nn.BatchNorm2d(out),
                    nn.SiLU(),
                    nn.MaxPool2d((2, 2 if out < 128 else 1)),
                ]
            )
            inp = out
        self.features = nn.Sequential(*blocks)
        self.rnn = nn.GRU(256, 96, num_layers=2, bidirectional=True, batch_first=True, dropout=0.15)
        self.classify = nn.Linear(192, len(ALPHABET) + 1)

    def forward(self, x):
        x = (x - x.mean((2, 3), keepdim=True)) / x.std((2, 3), keepdim=True).clamp_min(0.05)
        # [B,C,4,16] -> two rows of sixteen steps, retaining vertical detail.
        f = self.features(x).reshape(x.size(0), 128, 2, 2, 16)
        seq = f.permute(0, 2, 4, 1, 3).reshape(x.size(0), 32, 256)
        return self.classify(self.rnn(seq)[0])


def decode(logits):
    scores, indices = logits.softmax(-1).max(-1)
    for ids, conf in zip(indices.tolist(), scores.tolist()):
        chars, probs = [], []
        prev = 0
        for index, score in zip(ids, conf):
            if index and index != prev:
                chars.append(ALPHABET[index - 1])
                probs.append(score)
            prev = index
        # Weakest selected symbol, not a calibrated probability of the whole string.
        yield "".join(chars), min(probs, default=0.0)


class PlateOCR:
    def __init__(self, path, device):
        checkpoint = torch.load(path, weights_only=True, map_location="cpu")
        if checkpoint["alphabet"] != ALPHABET:
            raise ValueError("OCR alphabet mismatch")
        self.model = Reader()
        self.model.load_state_dict(checkpoint["model"])
        self.device = device
        self.model.to(device).eval()

    @torch.inference_mode()
    def __call__(self, crops):
        if not crops:
            return []
        x = torch.as_tensor(np.stack([preprocess(im) for im in crops]), device=self.device)
        return list(decode(self.model(x[:, None].float() / 255)))


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, char in enumerate(a, 1):
        nxt = [i]
        for j, other in enumerate(b, 1):
            nxt.append(min(row[j] + 1, nxt[-1] + 1, row[j - 1] + (char != other)))
        row = nxt
    return row[-1]


def load_data(folder, split, device):
    images, texts = [], []
    with (folder / f"{split}.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            text = row["text"]
            if not text or any(c not in ALPHABET for c in text) or len(text) > 16:
                raise ValueError(f"Unsupported label in {row['image']}")
            image = cv2.imdecode(np.fromfile(folder / row["image"], np.uint8), cv2.IMREAD_GRAYSCALE)
            images.append(preprocess(image))
            texts.append(text)
    if not texts:
        raise ValueError(f"No examples in {split}")
    x = torch.as_tensor(np.stack(images), device=device)[:, None].float() / 255
    y = nn.utils.rnn.pad_sequence(
        [torch.tensor([ALPHABET.index(c) + 1 for c in t]) for t in texts], batch_first=True
    ).to(device)
    return x, y, torch.tensor(list(map(len, texts))), texts


def augment(x):
    # Small camera roll, translation and crop jitter. Never mirror text.
    theta = torch.eye(2, 3, device=x.device).expand(len(x), -1, -1)
    theta = theta + torch.randn_like(theta) * 0.035
    grid = F.affine_grid(theta, x.shape, align_corners=False)
    x = F.grid_sample(x, grid, padding_mode="border", align_corners=False)
    return (x + torch.randn_like(x) * 0.018).clamp(0, 1)


@torch.inference_mode()
def measure(net, dataset, batch):
    net.eval()
    x, _, _, labels = dataset
    pred = [text for chunk in x.split(batch) for text, _ in decode(net(chunk))]
    return {
        "samples": len(labels),
        "exact": sum(a == b for a, b in zip(pred, labels)) / len(labels),
        "cer": sum(distance(a, b) for a, b in zip(pred, labels)) / sum(map(len, labels)),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=ROOT / "data/ocr")
    p.add_argument("--output", type=Path, default=ROOT / "weights/ocr.pt")
    p.add_argument("--epochs", type=int, default=50)
    p.add_argument("--batch", type=int, default=64)
    p.add_argument("--eval-only", action="store_true")
    p.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = p.parse_args()
    device = torch.device(args.device)
    random.seed(42)
    torch.manual_seed(42)
    folder = ROOT / "runs" / args.output.stem
    folder.mkdir(exist_ok=True, parents=True)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    if not args.eval_only:
        train = load_data(args.data, "train", device)
        val = load_data(args.data, "val", device)
        net = Reader().to(device)
        optimizer = torch.optim.AdamW(net.parameters(), lr=0.002)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
            optimizer, args.epochs, eta_min=0.0001
        )
        crit = nn.CTCLoss()
        best = (-1, -float("inf"))
        x, y, lengths, _ = train
        with (folder / "results.csv").open("w", encoding="utf8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["epoch", "loss", "val_exact", "val_cer"])
            for epoch in range(1, args.epochs + 1):
                net.train()
                total = 0.0
                for ix in torch.randperm(len(x)).split(args.batch):
                    optimizer.zero_grad(set_to_none=True)
                    out = net(augment(x[ix])).log_softmax(-1).transpose(0, 1)
                    loss = crit(out, y[ix], torch.full((len(ix),), out.size(0)), lengths[ix])
                    loss.backward()
                    nn.utils.clip_grad_norm_(net.parameters(), 5.0)
                    optimizer.step()
                    total += loss.item() * len(ix)
                scheduler.step()
                metrics = measure(net, val, args.batch)
                rank = (metrics["exact"], -metrics["cer"])
                if rank > best:
                    best = rank
                    torch.save(
                        {"model": net.state_dict(), "alphabet": ALPHABET, "epoch": epoch},
                        args.output,
                    )
                writer.writerow([epoch, total / len(x), metrics["exact"], metrics["cer"]])
                f.flush()
                print(epoch, round(total / len(x), 4), metrics, flush=True)
    net = PlateOCR(args.output, device).model
    results = measure(net, load_data(args.data, "test", device), args.batch)
    (folder / "test.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    print("test", results)


if __name__ == "__main__":
    main()
