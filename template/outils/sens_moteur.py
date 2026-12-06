"""Runs inside the private meaning-index venv (numpy, onnxruntime, tokenizers). Called by sens.py, not by hand.

Input: a JSON file {question, passages: [{id, texte}], modele, cache}. Output on stdout: {id: similarity}.
Embeds passages not yet in the cache (bibliotheque/index-sens/), keeps only current passages, then scores the question.
multilingual-e5 expects "query: " and "passage: " prefixes, mean pooling and L2 normalisation.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

LOT = 16


def charger(modele):
    tok = Tokenizer.from_file(str(Path(modele) / "tokenizer.json"))
    tok.enable_truncation(max_length=512)
    tok.enable_padding(pad_id=1, pad_token="<pad>")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = os.cpu_count() or 4
    sess = ort.InferenceSession(str(Path(modele) / "onnx" / "model_quantized.onnx"), opts, providers=["CPUExecutionProvider"])
    return tok, sess


def vecteurs(tok, sess, textes):
    noms = {i.name for i in sess.get_inputs()}
    out = []
    for i in range(0, len(textes), LOT):
        enc = tok.encode_batch(textes[i:i + LOT])
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        masque = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": masque}
        if "token_type_ids" in noms:
            feed["token_type_ids"] = np.zeros_like(ids)
        h = sess.run(None, feed)[0]
        m = masque[..., None].astype(np.float32)
        v = (h * m).sum(1) / np.maximum(m.sum(1), 1e-9)
        out.append(v / np.linalg.norm(v, axis=1, keepdims=True))
    return np.vstack(out).astype(np.float32) if out else np.zeros((0, 384), np.float32)


def main():
    e = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    cache = Path(e["cache"])
    f_ids, f_vec = cache / "ids.json", cache / "vecteurs.npy"
    anciens = json.loads(f_ids.read_text(encoding="utf-8")) if f_ids.exists() else []
    vec = np.load(f_vec) if f_vec.exists() and anciens else np.zeros((0, 384), np.float32)
    pos = {i: n for n, i in enumerate(anciens)}
    tok, sess = charger(e["modele"])
    nouveaux = [p for p in e["passages"] if p["id"] not in pos]
    if nouveaux:
        print(f"indexing {len(nouveaux)} new passages", file=sys.stderr, flush=True)
        nv = vecteurs(tok, sess, ["passage: " + p["texte"] for p in nouveaux])
    else:
        nv = np.zeros((0, vec.shape[1] if len(vec) else 384), np.float32)
    ids = [p["id"] for p in e["passages"]]
    neuf = {p["id"]: n for n, p in enumerate(nouveaux)}
    lignes = [vec[pos[i]] if i in pos else nv[neuf[i]] for i in ids]
    matrice = np.vstack(lignes).astype(np.float32) if lignes else np.zeros((0, 384), np.float32)
    if nouveaux or len(ids) != len(anciens):  # keep only the current passages
        np.save(f_vec, matrice)
        f_ids.write_text(json.dumps(ids), encoding="utf-8")
    q = vecteurs(tok, sess, ["query: " + e["question"]])[0] if e.get("question") else None
    sims = (matrice @ q).tolist() if q is not None and len(matrice) else []
    print(json.dumps({i: round(s, 4) for i, s in zip(ids, sims)}))


if __name__ == "__main__":
    main()
