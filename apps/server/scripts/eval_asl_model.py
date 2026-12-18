"""How well does the 250-sign ASL model name our own recorded webcam signs?

Run from apps/server: uv run python scripts/eval_asl_model.py
Prints, per recorded gloss, how often the model is right and how confident it is when wrong, then
how many wrong answers and resting-hand (PAUSE) takes each threshold lets through.
"""
import json, glob, os, collections
from signbridge.recognizer.kaggle_asl import frames_to_input, _runner, _labels, _softmax, _lock
import numpy as np
root = "../../data/signs/ASL"
labels = _labels(); names = set(labels.values())
rows = []
for d in sorted(os.listdir(root)):
    p = os.path.join(root, d)
    if not os.path.isdir(p): continue
    for f in sorted(glob.glob(p + "/*.json")):
        fr = json.load(open(f))
        x = frames_to_input(fr)
        if len(x) < 4: continue
        with _lock:
            lg = np.asarray(_runner()(inputs=x)["outputs"], dtype=np.float32)
        pr = _softmax(lg); i = int(pr.argmax())
        rows.append((d, labels[i], float(pr[i]), d in names))
by = collections.defaultdict(list)
for r in rows: by[r[0]].append(r)
print("gloss  in250  n  top-1 correct  conf of correct  conf of wrong (max)")
for g, rs in by.items():
    ok = [c for _, p, c, _ in rs if p == g]; bad = [(p, round(c, 2)) for _, p, c, _ in rs if p != g]
    print(f"{g:10} {str(rs[0][3]):5} {len(rs):3} {len(ok):3}  {[round(c,2) for c in ok][:6]}  wrong max {max([c for _,c in bad], default=0):.2f} e.g. {bad[:3]}")
neg = [c for g, p, c, _ in rows if g == "PAUSE"]
wrong = sorted(c for g, p, c, _ in rows if p != g)
right = sorted(c for g, p, c, _ in rows if p == g)
for t in (0.05, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
    print(f"t={t}: wrong accepted {sum(c>=t for c in wrong)}/{len(wrong)}, right kept {sum(c>=t for c in right)}/{len(right)}, PAUSE accepted {sum(c>=t for c in neg)}/{len(neg)}")
