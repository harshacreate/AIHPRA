"""Independent, local NLI replay for an atomic RAG claim and its source passages."""

import hashlib
import json
import threading
from .halluscope import ROOT

MODEL_ID = "cross-encoder/nli-deberta-v3-xsmall"
REVISION = "a150876415327c80daeff35ca6f68f5ed8cf5c24"
GATE = threading.BoundedSemaphore(2)
load_lock = threading.Lock()
runtime = None
THRESHOLD = 0.70


def load_model():
    global runtime
    with load_lock:
        if runtime is None:
            import onnxruntime as ort

            ort.disable_telemetry_events()
            from tokenizers import Tokenizer

            path = ROOT / "model"
            options = ort.SessionOptions()
            options.intra_op_num_threads = 2
            options.inter_op_num_threads = 1
            tok = Tokenizer.from_file(str(path / "tokenizer.json"))
            tok.enable_truncation(max_length=256)
            session = ort.InferenceSession(
                str(path / "model.onnx"), options, providers=["CPUExecutionProvider"]
            )
            runtime = (
                tok,
                session,
                json.loads((path / "config.json").read_text())["id2label"],
            )
    return runtime


def validate(data):
    passages, claim, citation = (data.get(k) for k in ("passages", "claim", "citation"))
    return (
        isinstance(passages, list)
        and 1 <= len(passages) <= 4
        and all(isinstance(p, str) and 0 < len(p.strip()) <= 1800 for p in passages)
        and isinstance(claim, str)
        and 0 < len(claim.strip()) <= 420
        and type(citation) is int
        and 0 <= citation < len(passages)
    )


def replay(data):
    import numpy as np

    tok, session, labels = load_model()
    rows = []
    for idx, passage in enumerate(data["passages"]):
        e = tok.encode(passage, data["claim"])
        features = {
            "input_ids": e.ids,
            "attention_mask": e.attention_mask,
            "token_type_ids": e.type_ids,
        }
        inputs = {
            node.name: np.array([features[node.name]], dtype=np.int64)
            for node in session.get_inputs()
        }
        logits = session.run(None, inputs)[0][0]
        weights = np.exp(logits - max(logits))
        probs = weights / weights.sum()
        i = int(np.argmax(probs))
        rows.append(
            {
                "passage": idx + 1,
                "label": labels[str(i)].lower(),
                "score": round(float(probs[i]), 4),
                "truncated": bool(e.overflowing),
            }
        )
    usable = [
        p["label"] if p["score"] >= THRESHOLD and not p["truncated"] else "uncertain"
        for p in rows
    ]
    cited = usable[data["citation"]]
    if "entailment" in usable and "contradiction" in usable:
        cause, verdict = "conflicting_context", "unresolved"
    elif cited == "entailment":
        cause, verdict = "grounded", "supported"
    elif "entailment" in usable:
        cause, verdict = "citation_drift", "unresolved"
    elif cited == "contradiction":
        cause, verdict = "contradiction", "contradicted"
    else:
        cause, verdict = "insufficient_evidence", "unresolved"
    signature = json.dumps(
        [REVISION, cause, cited, sorted(usable)], separators=(",", ":")
    )
    return {
        "model": MODEL_ID,
        "revision": REVISION,
        "verdict": verdict,
        "cause": cause,
        "pairs": rows,
        "threshold": THRESHOLD,
        "thresholdStatus": "historical engineering default; uncalibrated",
        "abstentionReasons": [
            name
            for name, flag in (
                ("truncated input", any(p["truncated"] for p in rows)),
                ("below threshold", any(p["score"] < THRESHOLD for p in rows)),
                ("neutral cited premise", cited == "neutral"),
                ("conflicting passages", cause == "conflicting_context"),
            )
            if flag
        ],
        "fingerprint": "NLI-"
        + hashlib.sha256(signature.encode()).hexdigest()[:12].upper(),
    }
