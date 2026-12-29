"""Page layout: which regions a page has, what each one is, and the order to read them in.

Uses PP-DocLayoutV4 (Apache-2.0, PaddlePaddle) through ONNX Runtime on the CPU, about 0.3 s per page.
"""
import hashlib
import os
import tempfile
import urllib.request
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

MODEL_URL = "https://huggingface.co/PaddlePaddle/PP-DocLayoutV4_onnx/resolve/beb3488e0d7f3a3610d5dc9c2277de8fbdf40d1c/inference.onnx"
MODEL_SHA256 = "47e158c877ba082674a00463e01a52aa84917f3ba5a2c77731688c85eb4b6e75"
SIDE = 800               # the network's fixed input size
MIN_SCORE = 0.5          # the model's own published threshold
FAINT = 0.1              # a vote below this says nothing
FILLED = 0.5             # of a box: what already stands in a found table or figure is not found again
PROSE = 0.2              # of a box: with more running text in it, it is no figure
PROSE_VOTE = 0.3         # and here a fair guess is enough
SAME = 0.7               # boxes overlapping this much are one region found under two labels
INSIDE = 0.8             # a box this far inside a table or figure is part of it
RENDER_DPI = 108
CORES = 2                # 0.28 s a page; every core of an M4 Pro takes 0.16 s but keeps seven of them busy

LABELS = ("abstract algorithm aside_text chart content display_formula doc_title figure_title footer footer_image "
          "footnote formula_number header header_image image inline_formula number paragraph_title reference "
          "reference_content seal table text vertical_text vision_footnote").split()
VISUAL = {"table", "chart", "image"}
RUNNING = {"abstract", "text", "reference", "reference_content"}


@dataclass(frozen=True)
class Region:
    label: str
    box: tuple            # view coordinates, points
    score: float
    order: int


def cache_dir():
    return Path(os.environ.get("PAPER2AI_CACHE") or Path.home() / ".cache" / "paper2ai")


def _model_file():
    return cache_dir() / "layout" / f"{MODEL_SHA256[:12]}.onnx"


def is_model_here():
    return _model_file().exists()


def model_path():
    """Path of the layout model; downloads it once (137 MB) and checks its hash."""
    target = _model_file()
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as part:
        try:
            with urllib.request.urlopen(MODEL_URL, timeout=60) as reply:
                while chunk := reply.read(1 << 20):
                    digest.update(chunk)
                    part.write(chunk)
            part.close()
            if digest.hexdigest() != MODEL_SHA256:
                raise RuntimeError("The downloaded layout model does not match its expected hash; nothing was installed.")
            os.replace(part.name, target)
        finally:
            Path(part.name).unlink(missing_ok=True)
    return target


class Layout:
    at_once = 4              # pages at the same time: half the time of one after the other. More cores for each page would
    #                          be as fast, but change the last digits of what the model says

    def __init__(self):
        import onnxruntime
        options = onnxruntime.SessionOptions()
        options.log_severity_level = 3
        options.intra_op_num_threads = CORES
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")     # waiting threads sleep
        self._session = onnxruntime.InferenceSession(str(model_path()), options, providers=["CPUExecutionProvider"])

    def regions(self, picture, width, height):
        """Regions of a page picture, in reading order, with boxes scaled to `width` x `height` points."""
        pixels = np.asarray(picture.resize((SIDE, SIDE), 2), np.float32).transpose(2, 0, 1)[None] / 255
        found, _, queries, precedence, successor, _ = self._session.run(None, {
            "image": pixels, "im_shape": np.array([[SIDE, SIDE]], np.float32),
            "scale_factor": np.array([[SIDE / height, SIDE / width]], np.float32)})
        votes = []
        for index in np.flatnonzero(found[:, 1] > FAINT):
            label, score, *corners = found[index].tolist()
            xs, ys = corners[::2], corners[1::2]
            box = (max(0.0, min(xs)), max(0.0, min(ys)), min(width, max(xs)), min(height, max(ys)))
            if box[2] > box[0] and box[3] > box[1]:
                votes.append(Region(LABELS[int(label)], box, score, int(index)))
        regions = with_split_votes(votes)
        if not regions:
            return []
        ranks = reading_ranks(queries[0][[r.order for r in regions]], precedence[0], successor[0])
        regions = [replace(r, order=int(rank)) for r, rank in zip(regions, ranks)]
        return tidy(regions)


def reading_ranks(queries, precedence, successor):
    """Reading position of each box. The model scores "j directly follows i" (`successor`) and "i comes before j"
    (`precedence`) for every pair. Follow the direct links, strongest first and never into a loop, then order the
    resulting chains by precedence. Same result as PaddleX's `compute_reading_order`, which defines the model's output."""
    unique, back = np.unique(queries, return_inverse=True)
    n = len(unique)
    links = successor[np.ix_(unique, unique)]
    before = 1 / (1 + np.exp(-np.clip(precedence[np.ix_(unique, unique)].astype(np.float64), -500, 500)))
    np.fill_diagonal(before, 0)
    follows = [set() for _ in range(n)]
    chain = list(range(n))

    def reaches(start, goal):
        stack, seen = [start], set()
        while stack:
            node = stack.pop()
            if node == goal:
                return True
            if node not in seen:
                seen.add(node)
                stack.extend(follows[node])
        return False

    pairs = [(float(links[i, j]), i, j) for i in range(n) for j in range(n) if i != j and links[i, j] > 0]
    for _, i, j in sorted(pairs, key=lambda p: -p[0]):
        if not reaches(j, i):
            follows[i].add(j)
            old, new = chain[j], chain[i]
            chain = [new if c == old else c for c in chain]

    votes = before.sum(axis=0)
    chains = sorted(set(chain), key=lambda c: np.mean([votes[i] for i in range(n) if chain[i] == c]))
    order = []
    for c in chains:
        waiting = {i for i in range(n) if chain[i] == c}
        while waiting:
            free = [i for i in sorted(waiting) if not any(i in follows[k] for k in waiting)]
            best = max(free, key=lambda i: sum(before[i, k] for k in free if k != i))
            order.append(best)
            waiting.discard(best)
    ranks = np.empty(n, dtype=int)
    ranks[order] = np.arange(n)
    return ranks[back]


def area(box):
    return max(0, box[2] - box[0]) * max(0, box[3] - box[1])


def overlap(a, b):
    return area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def _is_same(a, b):
    shared = overlap(a.box, b.box)
    return shared > SAME * (area(a.box) + area(b.box) - shared)


def with_split_votes(votes):
    """What the model is sure of, and the tables and figures it is only unsure how to name: it calls one place a chart and an
    image, whole and in parts, each under its limit. The votes for one place are added up. The largest comes first, so a
    figure is kept whole, and only where nothing was found."""
    kept = [v for v in votes if v.score > MIN_SCORE]
    prose = [v for v in votes if v.label in RUNNING and v.score > PROSE_VOTE]
    faint = [v for v in votes if v.score <= MIN_SCORE and v.label in VISUAL]
    for vote in sorted(faint, key=lambda v: -area(v.box)):
        best = {}
        for other in (v for v in votes if v.label in VISUAL and _is_same(v, vote)):
            best[other.label] = max(other.score, best.get(other.label, 0))
        filled = sum(overlap(vote.box, k.box) for k in kept if k.label in VISUAL)
        text = sum(overlap(vote.box, k.box) for k in prose)
        if sum(best.values()) > MIN_SCORE and filled < FILLED * area(vote.box) and text < PROSE * area(vote.box):
            kept.append(replace(vote, label=max(best, key=best.get)))
    return kept


def tidy(regions):
    """Drop doubles and the parts of tables, figures and formulas, and number what is left in reading order."""
    kept = []
    for region in sorted((r for r in regions if r.label != "inline_formula"), key=lambda r: -r.score):
        if not any(_is_same(region, k) for k in kept):
            kept.append(region)
    outer = [r for r in kept if r.label in VISUAL or r.label == "display_formula"]
    kept = [r for r in kept if r.label == "formula_number" or not any(
        o is not r and area(o.box) > area(r.box) and overlap(r.box, o.box) > INSIDE * area(r.box) for o in outer)]
    return [replace(r, order=i) for i, r in enumerate(sorted(kept, key=lambda r: r.order))]
