"""Query-time vector search as a memory-mapped int8 matrix.

`sqlite-vec`'s vec0 has no ANN index, so every semantic query was a brute-force
scan of the 722 MB float32 blob inside SQLite: ~1.8 s. The same exhaustive
search as a blocked numpy matmul over an int8 copy is ~25x faster and a quarter
of the size, which matters most on Windows where the whole database ships to the
user's disk.

Measured on the 492 503-chunk index (384 dims, intfloat/multilingual-e5-small):

    sqlite-vec float32, k=900   recall 1.000   1830 ms   722 MB
    numpy     float32           recall 1.000     40 ms   756 MB
    numpy     int8              recall 0.947    ~60 ms   189 MB

Binary quantization was measured too and rejected: 384 dims is too few and e5
vectors are not centred (‖mean‖ = 0.94), so recall@100 came out at 0.018 raw and
0.220 after mean-centring, even with a float rescore pass.

The files live beside the database and are built by `vrhsudrs build-vectors`
from the existing chunks_vec table — no re-embedding.
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
from pathlib import Path

from . import config

log = logging.getLogger(__name__)

# Rows per matmul block. The int8 -> float32 conversion is the cost, it releases
# the GIL, and it is memory-bandwidth bound, so small blocks across a few threads
# beat one big serial pass: measured 231 ms serial vs 87 ms on 8 threads.
BLOCK = 8_192
BUILD_BLOCK = 32_768   # build streams from SQLite; bigger blocks amortize better
_SAMPLE = 50_000       # vectors sampled to pick the quantization scale
_HEADROOM = 1.02       # scale margin, so unsampled outliers clip instead of wrap


def _workers() -> int:
    env = os.environ.get("VRHSUDRS_SEARCH_THREADS")
    if env and env.isdigit() and int(env) > 0:
        return int(env)
    return max(1, min(8, (os.cpu_count() or 1)))


def paths(data_dir: Path | None = None) -> tuple[Path, Path, Path]:
    d = data_dir or config.DATA_DIR
    return d / "vectors.i8", d / "vectors.ids", d / "vectors.json"


def meta(data_dir: Path | None = None) -> dict | None:
    _, _, mp = paths(data_dir)
    try:
        return json.loads(mp.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def available(model: str | None = None, data_dir: Path | None = None) -> bool:
    """True when a usable sidecar exists (and matches `model`, if given)."""
    vp, ip, _ = paths(data_dir)
    m = meta(data_dir)
    if not m or not vp.exists() or not ip.exists():
        return False
    if model and m.get("model") != model:
        log.warning("vectors.i8 was built for %s, not %s; ignoring",
                    m.get("model"), model)
        return False
    return True


class Index:
    """Memory-mapped int8 matrix plus the chunk id for each row."""

    def __init__(self, data_dir: Path | None = None) -> None:
        import numpy as np

        vp, ip, _ = paths(data_dir)
        m = meta(data_dir)
        if m is None:
            raise FileNotFoundError(f"no vector sidecar metadata at {paths(data_dir)[2]}")
        self.meta = m
        self.dim = int(m["dim"])
        self.scale = float(m["scale"])
        self.count = int(m["count"])
        self.ids = np.memmap(ip, dtype=np.int64, mode="r", shape=(self.count,))
        self.mat = np.memmap(vp, dtype=np.int8, mode="r", shape=(self.count, self.dim))
        self._pool = None
        self._pool_lock = threading.Lock()

    def _executor(self):
        from concurrent.futures import ThreadPoolExecutor

        with self._pool_lock:
            if self._pool is None:
                self._pool = ThreadPoolExecutor(
                    _workers(), thread_name_prefix="vrhsudrs-knn")
            return self._pool

    def topk(self, q, n: int) -> list[tuple[int, float]]:
        """`n` nearest chunk ids by cosine, as (chunk_id, similarity).

        Query vectors are L2-normalized and the stored rows are a fixed-scale
        quantization of normalized vectors, so a plain dot product ranks
        identically to cosine; the scale only rescales every score equally.
        """
        import numpy as np

        qv = np.ascontiguousarray(q, dtype=np.float32).reshape(-1)
        if qv.shape[0] != self.dim:
            raise ValueError(f"query has {qv.shape[0]} dims, index has {self.dim}")
        scores = np.empty(self.count, dtype=np.float32)
        mat = self.mat

        def block(lo: int) -> None:
            hi = min(lo + BLOCK, self.count)
            np.dot(mat[lo:hi].astype(np.float32), qv, out=scores[lo:hi])

        offsets = range(0, self.count, BLOCK)
        if _workers() > 1:
            list(self._executor().map(block, offsets))
        else:
            for lo in offsets:
                block(lo)
        n = min(n, self.count)
        part = np.argpartition(-scores, n - 1)[:n]
        order = part[np.argsort(-scores[part])]
        f = self.scale / 127.0
        return [(int(self.ids[i]), float(scores[i]) * f) for i in order]


_index: Index | None = None


def index(data_dir: Path | None = None) -> Index:
    global _index
    if _index is None:
        _index = Index(data_dir)
    return _index


def build(conn: sqlite3.Connection, model: str, data_dir: Path | None = None) -> int:
    """Quantize chunks_vec into the int8 sidecar. Returns the number of vectors."""
    import numpy as np

    vp, ip, mp = paths(data_dir)
    vp.parent.mkdir(parents=True, exist_ok=True)

    count, dim = conn.execute(
        "SELECT count(*), max(length(embedding))/4 FROM chunks_vec").fetchone()
    if not count:
        raise RuntimeError("chunks_vec is empty; run `vrhsudrs index` first")
    dim = int(dim)

    # Pass 1: sample to fix the quantization scale.
    step = max(1, count // _SAMPLE)
    peak = 0.0
    for (blob,) in conn.execute(
            "SELECT embedding FROM chunks_vec WHERE rowid % ? = 0", (step,)):
        peak = max(peak, float(np.abs(np.frombuffer(blob, dtype=np.float32)).max()))
    scale = (peak or 1.0) * _HEADROOM
    log.info("sampled peak |component| = %.4f -> scale %.4f", peak, scale)

    # Pass 2: stream in rowid order, quantize, append.
    ids = np.empty(count, dtype=np.int64)
    written = 0
    with vp.open("wb") as fh:
        buf_ids: list[int] = []
        buf_vecs: list[bytes] = []

        def flush() -> None:
            nonlocal written
            if not buf_vecs:
                return
            block = np.frombuffer(b"".join(buf_vecs), dtype=np.float32).reshape(-1, dim)
            q = np.clip(np.rint(block / scale * 127.0), -127, 127).astype(np.int8)
            fh.write(q.tobytes())
            ids[written:written + len(buf_ids)] = buf_ids
            written += len(buf_ids)
            buf_ids.clear()
            buf_vecs.clear()

        for rowid, blob in conn.execute(
                "SELECT rowid, embedding FROM chunks_vec ORDER BY rowid"):
            buf_ids.append(rowid)
            buf_vecs.append(blob)
            if len(buf_vecs) >= BUILD_BLOCK:
                flush()
                log.info("quantized %d/%d", written, count)
        flush()

    ids[:written].tofile(ip)
    mp.write_text(json.dumps({
        "model": model, "dim": dim, "scale": scale, "count": written, "dtype": "int8",
    }, indent=2), encoding="utf-8")

    global _index
    _index = None
    log.info("wrote %s (%.0f MB) and %s", vp, vp.stat().st_size / 1e6, ip)
    return written
