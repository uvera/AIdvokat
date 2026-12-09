"""Dense embeddings, with two backends.

Indexing uses `sentence-transformers` (extra `[embed]`, which drags in torch).
Queries prefer a local ONNX export of the same checkpoint, because the torch
stack costs ~9 s of imports and model load on the first search and ~1 GB of
install — unaffordable in the Windows bundle, which until now simply shipped
without semantic search at all.

Measured cold cost of one query encoder:

    import torch                   2.65 s
    import sentence_transformers   5.15 s
    SentenceTransformer(...)       3.73 s   (plus an HF hub network round-trip)
    ----------------------------------------
    import onnxruntime             0.24 s
    import tokenizers              0.01 s
    tokenizer.json (17 MB) parse   0.78 s

`vrhsudrs build-onnx` writes the ONNX backend's files into data/model/ by
exporting the already-cached checkpoint, so query vectors come from the same
weights that produced the stored index.
"""

from __future__ import annotations

import logging
import os
import sqlite3
from functools import lru_cache
from pathlib import Path

from . import config
from .db import get_state, set_state, vec_table_exists

log = logging.getLogger(__name__)

MODEL_DIR = Path(os.environ.get("VRHSUDRS_MODEL_DIR", config.DATA_DIR / "model"))
ONNX_FILE = "model.onnx"
TOKENIZER_FILE = "tokenizer.json"
META_FILE = "model.json"


def onnx_available(name: str | None = None) -> bool:
    """True when data/model/ holds an ONNX export (of `name`, if given)."""
    import json

    try:
        meta = json.loads((MODEL_DIR / META_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not (MODEL_DIR / ONNX_FILE).exists() or not (MODEL_DIR / TOKENIZER_FILE).exists():
        return False
    if name and meta.get("model") != name:
        log.warning("data/model/ holds %s, not %s; ignoring", meta.get("model"), name)
        return False
    try:
        import onnxruntime  # noqa: F401
        import tokenizers  # noqa: F401
    except ImportError:
        return False
    return True


def torch_available() -> bool:
    """Whether the indexing backend can be used. Does not import it."""
    import importlib.util

    return importlib.util.find_spec("sentence_transformers") is not None


def available(name: str | None = None) -> bool:
    """Whether any backend can produce embeddings.

    Deliberately import-free: this used to `import sentence_transformers`
    merely to answer the question, paying 5 s on a code path that then often
    did nothing.
    """
    return onnx_available(name) or torch_available()


@lru_cache(maxsize=2)
def _model(name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(name, device="cpu")


class _Onnx:
    """Tokenizer + ONNX session + mean pooling, without torch."""

    def __init__(self, directory: Path) -> None:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        import json

        self.tok = Tokenizer.from_file(str(directory / TOKENIZER_FILE))
        self.tok.enable_truncation(512)
        # XLM-R pads with id 1, not 0. Attention masking makes the choice
        # invisible here, but a wrong pad id is a trap for any later change.
        try:
            pad_id = int(json.loads(
                (directory / META_FILE).read_text(encoding="utf-8")).get("pad_id", 1))
        except (OSError, ValueError, TypeError):
            pad_id = 1
        self.tok.enable_padding(pad_id=pad_id, pad_token="<pad>")
        opts = ort.SessionOptions()
        # Queries are a handful of tokens; spinning up one thread per core costs
        # more than the matmuls save.
        opts.intra_op_num_threads = int(os.environ.get("VRHSUDRS_ONNX_THREADS", "2"))
        opts.inter_op_num_threads = 1
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.sess = ort.InferenceSession(
            str(directory / ONNX_FILE), opts, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}

    def encode(self, texts: list[str]):
        import numpy as np

        enc = self.tok.encode_batch(texts)
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self.inputs:
            feed["token_type_ids"] = np.zeros_like(ids)
        hidden = self.sess.run(None, {k: v for k, v in feed.items()
                                      if k in self.inputs})[0]
        m = mask[..., None].astype(np.float32)
        pooled = (hidden * m).sum(1) / np.clip(m.sum(1), 1e-9, None)
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        return pooled / np.clip(norms, 1e-12, None)


@lru_cache(maxsize=2)
def _onnx(directory: str) -> _Onnx:
    return _Onnx(Path(directory))


def _prefixes(name: str) -> tuple[str, str]:
    """(query_prefix, passage_prefix) required by some model families."""
    n = name.lower()
    if "e5" in n:
        return "query: ", "passage: "
    return "", ""


def warm(name: str = config.EMBED_MODEL) -> None:
    """Load whichever backend queries will use, so the first search does not."""
    try:
        encode(["warm"], name, query=True)
    except Exception as e:  # noqa: BLE001 — warming is best-effort
        log.warning("encoder warm-up failed: %s", e)


def encode(texts: list[str], name: str, *, query: bool,
           prefer_onnx: bool = True) -> list[list[float]]:
    qp, pp = _prefixes(name)
    pre = qp if query else pp
    body = [pre + t for t in texts]
    if prefer_onnx and onnx_available(name):
        return _onnx(str(MODEL_DIR)).encode(body).tolist()
    m = _model(name)
    return m.encode(body, normalize_embeddings=True,
                    batch_size=32, show_progress_bar=False).tolist()


@lru_cache(maxsize=512)
def _encode_query_cached(text: str, name: str) -> tuple[float, ...]:
    return tuple(encode([text], name, query=True)[0])


def encode_query(text: str, name: str) -> list[float]:
    """Encode one query, memoized — repeated searches are common in a session."""
    return list(_encode_query_cached(text, name))


def export_onnx(name: str = config.EMBED_MODEL, out: Path | None = None,
                quantize: bool = True) -> Path:
    """Export the cached sentence-transformers checkpoint to int8 ONNX.

    Exporting locally (rather than downloading someone's ONNX) guarantees the
    query encoder and the 492k stored vectors come from identical weights.
    Needs the `[build]` extra: torch and onnx.
    """
    import shutil

    import torch

    out = out or MODEL_DIR
    out.mkdir(parents=True, exist_ok=True)
    st = _model(name)
    hf = st[0].auto_model.eval()
    tok_src = Path(st[0].tokenizer.name_or_path if hasattr(st[0], "tokenizer") else "")

    class _Wrapper(torch.nn.Module):
        """Pins the two inputs and the one output we want.

        Exporting `hf` directly produced a graph whose hidden states differed
        from torch's by up to 0.79 (cosine 0.79 after pooling): it also exported
        the pooler, and `torch.ones` as dummy input_ids is a sequence of XLM-R
        <pad> tokens, which the exporter specialized on.
        """

        def __init__(self, m) -> None:
            super().__init__()
            self.m = m

        def forward(self, input_ids, attention_mask):
            return self.m(input_ids=input_ids,
                          attention_mask=attention_mask).last_hidden_state

    # Realistic dummies: in-vocabulary ids, two rows, and genuine right padding,
    # so nothing about shape or masking gets folded away.
    dummy_ids = torch.randint(5, 100_000, (2, 13), dtype=torch.long)
    dummy_mask = torch.ones(2, 13, dtype=torch.long)
    dummy_mask[1, 10:] = 0

    fp32 = out / "model.fp32.onnx"
    torch.onnx.export(
        _Wrapper(hf).eval(), (dummy_ids, dummy_mask), str(fp32),
        input_names=["input_ids", "attention_mask"],
        output_names=["last_hidden_state"],
        dynamic_axes={"input_ids": {0: "b", 1: "t"},
                      "attention_mask": {0: "b", 1: "t"},
                      "last_hidden_state": {0: "b", 1: "t"}},
        opset_version=17, do_constant_folding=True,
    )
    target = out / ONNX_FILE
    if quantize:
        from onnxruntime.quantization import QuantType, quantize_dynamic

        # per_channel keeps a scale per output column instead of one per tensor.
        # Measured against the fp32 export (which is itself exact, cosine
        # 1.00000): tensor-wide int8 drifts to cosine 0.9877, per-channel to
        # 0.9964, for the same 118 MB. fp32 would be 470 MB.
        quantize_dynamic(str(fp32), str(target), weight_type=QuantType.QInt8,
                         per_channel=True)
    else:
        # A fp32 export of this size keeps its weights in a sidecar .data file
        # that the graph references by name, so it cannot simply be renamed.
        import onnx

        onnx.save_model(onnx.load(str(fp32)), str(target),
                        save_as_external_data=False)
    for extra in out.glob("model.fp32.onnx*"):
        extra.unlink()

    # The tokenizer.json next to the checkpoint in the HF cache.
    src = None
    for cand in ([tok_src / TOKENIZER_FILE] if tok_src else []):
        if cand.exists():
            src = cand
    if src is None:
        from huggingface_hub import hf_hub_download

        src = Path(hf_hub_download(name, TOKENIZER_FILE))
    shutil.copyfile(src, out / TOKENIZER_FILE)

    import json

    tokenizer = getattr(st[0], "tokenizer", None)
    (out / META_FILE).write_text(json.dumps({
        "model": name,
        "dim": st.get_sentence_embedding_dimension(),
        "quantized": quantize,
        "pad_id": getattr(tokenizer, "pad_token_id", 1),
        "prefixes": dict(zip(("query", "passage"), _prefixes(name))),
    }, indent=2), encoding="utf-8")
    log.info("wrote %s (%.0f MB)", target, target.stat().st_size / 1e6)
    return target


def ensure_vec_table(conn: sqlite3.Connection, name: str) -> None:
    """Create chunks_vec for this model; rebuild if the model changed."""
    dim = _model(name).get_sentence_embedding_dimension()
    current = get_state(conn, "embed_model")
    if vec_table_exists(conn) and current == name:
        return
    if vec_table_exists(conn):
        log.warning("embedding model changed %s -> %s; rebuilding vectors", current, name)
        conn.execute("DROP TABLE chunks_vec")
        conn.execute("UPDATE chunks SET embedded=0")
    conn.execute(f"CREATE VIRTUAL TABLE chunks_vec USING vec0(embedding float[{dim}] distance_metric=cosine)")
    set_state(conn, "embed_model", name)
    conn.commit()


def embed_pending(conn: sqlite3.Connection, name: str = config.EMBED_MODEL,
                  batch: int = 256, limit: int | None = None) -> int:
    import sqlite_vec

    if not getattr(conn, "vec_ok", False):
        raise RuntimeError("sqlite-vec extension not loadable")
    ensure_vec_table(conn, name)
    done = 0
    total = conn.execute("SELECT count(*) FROM chunks WHERE embedded=0").fetchone()[0]
    if limit:
        total = min(total, limit)
    while done < total:
        rows = conn.execute(
            "SELECT id, text FROM chunks WHERE embedded=0 ORDER BY id LIMIT ?",
            (min(batch, total - done),)).fetchall()
        if not rows:
            break
        # prefer_onnx=False on purpose: the stored index was built with the
        # torch weights, and mixing in int8-ONNX passage vectors (cosine 0.9976
        # against torch, not 1.0) would make the index subtly inconsistent with
        # itself. The ONNX backend is for queries only.
        vecs = encode([r["text"] for r in rows], name, query=False, prefer_onnx=False)
        for r, v in zip(rows, vecs):
            conn.execute("DELETE FROM chunks_vec WHERE rowid=?", (r["id"],))
            conn.execute("INSERT INTO chunks_vec(rowid, embedding) VALUES(?,?)",
                         (r["id"], sqlite_vec.serialize_float32(v)))
            conn.execute("UPDATE chunks SET embedded=1 WHERE id=?", (r["id"],))
        conn.commit()
        done += len(rows)
        log.info("embedded %d/%d", done, total)
    return done
