"""Associate observations conservatively. All coordinates are full-frame xyxy."""

from collections import Counter, deque
from dataclasses import dataclass, field
import re


@dataclass(frozen=True)
class Box:
    xyxy: tuple[float, float, float, float]
    label: str
    score: float
    track: int = -1

    @property
    def width(self):
        return self.xyxy[2] - self.xyxy[0]

    @property
    def height(self):
        return self.xyxy[3] - self.xyxy[1]

    @property
    def mid(self):
        return self.xyxy[0] + self.width / 2, self.xyxy[1] + self.height / 2


def iou(a, b):
    x1, y1, x2, y2 = a.xyxy
    u1, v1, u2, v2 = b.xyxy
    inter = max(0, min(x2, u2) - max(x1, u1)) * max(0, min(y2, v2) - max(y1, v1))
    return inter / max(1, a.width * a.height + b.width * b.height - inter)


def associate(bikes, observations, *, plates=False, groups=False, margin=0.16):
    """Drop a match if two motorcycles are nearly equally plausible owners."""
    matched = {b.track: [] for b in bikes}
    for item in observations:
        candidates = []
        for b in bikes:
            if min(b.width, b.height) < 5:
                continue
            dx = abs(item.mid[0] - b.mid[0]) / b.width
            dy = (item.mid[1] - b.xyxy[1]) / b.height
            if plates:
                if (
                    dx > 0.42
                    or not (0.43 if groups else 0.22) <= dy <= 1.02
                    or not 0.06 <= item.width / b.width <= 0.85
                ):
                    continue
                cost = dx + 0.6 * abs(dy - (0.73 if groups else 0.58))
            else:
                ymin, ymax, expected = (0, 0.56, 0.19) if groups else (-1.6, 0.37, -0.5)
                if (
                    dx > 0.51
                    or not ymin <= dy <= ymax
                    or not 0.08 <= item.width / b.width <= 0.9
                    or item.height < 0.06 * b.height
                ):
                    continue
                cost = dx + (0.85 if groups else 0.32) * abs(dy - expected)
            if cost <= (0.48 if plates else 0.52):
                candidates.append((cost, b.track))
        candidates.sort()
        if candidates and (len(candidates) == 1 or candidates[1][0] - candidates[0][0] >= margin):
            matched[candidates[0][1]].append(item)
    if plates:
        # Two distinct plates on one track usually imply overlapping vehicles.
        for key, found in matched.items():
            if len(found) > 1:
                matched[key] = []
    return matched


def helmet_observation(heads):
    """One vote per bike/frame. A passenger may differ from the driver."""
    covered = [h for h in heads if h.label == "with_helmet"]
    bare = [h for h in heads if h.label == "without_helmet"]
    positive = [h.score for h in bare if not any(iou(h, c) > 0.35 for c in covered)]
    if positive:
        return "bare", max(positive)
    if covered and not bare:
        return "visible", max(h.score for h in covered)
    return "unknown", 0.0


def in_scope(text):
    """OCR training coverage, not a determination of registration validity."""
    return bool(re.fullmatch(r"[0-9]{2}(?:[A-Z][A-Z0-9]|MĐ[0-9])[0-9]{4,5}", text))


@dataclass
class Review:
    track: int
    # Keep the previous 7 processed frames, not 7 detections spread over a long clip.
    recent: deque = field(default_factory=lambda: deque(maxlen=7))
    reads: deque = field(default_factory=lambda: deque(maxlen=12))
    evidence_reads: list = field(default_factory=list)
    first_alert: int | None = None
    best_frame: int | None = None
    peak: float = 0.0
    positives: int = 0
    last: int = -1
    closed: bool = False

    def update(self, frame, status, score, reading=None):
        if frame <= self.last:
            raise ValueError("Each track can only vote once per frame")
        if self.last >= 0 and frame - self.last > 2:
            self.recent.clear()
            self.reads.clear()
            if self.first_alert is not None:
                self.closed = True
            else:
                self.positives = 0
        self.last = frame
        if self.closed:
            return False
        self.recent.append((frame, status, score))
        self.positives += int(status == "bare")
        if reading is not None:
            text, confidence = reading
            if in_scope(text) and confidence >= 0.65:
                self.reads.append((frame, text, confidence))
        hits = [(i, s) for i, label, s in self.recent if label == "bare" and i > frame - 7]
        if len(hits) >= 3 and len(hits) > sum(
            label == "visible" and i > frame - 7 for i, label, _ in self.recent
        ):
            if self.first_alert is None:
                self.first_alert = frame
            strongest = max(hits, key=lambda h: h[1])
            if strongest[1] > self.peak:
                self.best_frame, self.peak = strongest
                self.evidence_reads = list(self.reads)
        if (
            self.best_frame is not None
            and frame <= self.best_frame + 15
            and self.reads
            and self.reads[-1][0] == frame
            and (not self.evidence_reads or self.evidence_reads[-1][0] != frame)
        ):
            self.evidence_reads.append(self.reads[-1])
        return self.first_alert is not None

    def plate(self):
        if not self.evidence_reads or self.first_alert is None:
            return "", 0
        votes = Counter(
            text for frame, text, _ in self.evidence_reads if abs(frame - self.best_frame) <= 15
        )
        if not votes:
            return "", 0
        text, n = votes.most_common(1)[0]
        if n < 2 or n / sum(votes.values()) < 0.6:
            return "", 0
        return text, n
