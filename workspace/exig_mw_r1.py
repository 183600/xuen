#!/usr/bin/env python3
"""ExIG-MW: Explainable Instruction-Grounded Generalization Middleware
灵感循环（第 1 轮，灵感词：可解释性 / 指令泛化）的验证脚本。

模拟内容：
1. 组合式指令解析 -> 原子（verb / attr / relation / ref / modifier）
2. 原子-场景图 grounding 的线性策略（ExIG）与基线对比
3. 未见组合（held-out atom pair）上的零样本指令泛化
4. 最小充分解释证书（FEC）的忠实度指标
5. 未知原子的 OOD 检测与主动澄清
"""

import json
import random
from collections import defaultdict
import numpy as np

SEED = 42
np.random.seed(SEED)
random.seed(SEED)

# ----------------------------- vocabulary -----------------------------
COLORS = ["red", "blue", "green"]
SHAPES = ["cube", "cylinder", "ball"]
SIZES = ["small", "large"]
ATTR_GROUPS = {
    "c": [f"c:{c}" for c in COLORS],
    "s": [f"s:{s}" for s in SHAPES],
    "z": [f"z:{z}" for z in SIZES],
}
ATTRS = [a for g in ATTR_GROUPS.values() for a in g]  # 9
RELS = ["r:left_of", "r:right_of", "r:near", "r:on"]  # 4
REFS = ["o:shelf", "o:drawer", "o:tray"]  # 3
VERBS = ["v:pick", "v:place", "v:push", "v:open"]  # 4
MODS = ["m:carefully", "m:quickly", "m:firmly", "m:gently"]  # 4
VOCAB_ATOMS = set(VERBS + ATTRS + RELS + REFS + MODS)
ATOM_INDEX = {a: i for i, a in enumerate(ATTRS + RELS)}
N_ATOM_FEATURES = len(ATTRS) + len(RELS)  # 13
N_OBJ = 6


def attr_holds(atom, obj):
    kind, val = atom.split(":")
    if kind == "c":
        return obj["color"] == val
    if kind == "s":
        return obj["shape"] == val
    if kind == "z":
        return obj["size"] == val
    raise ValueError(atom)


def rel_holds(rel, p, q):
    if rel == "r:left_of":
        return p[0] < q[0] - 0.5
    if rel == "r:right_of":
        return p[0] > q[0] + 0.5
    if rel == "r:near":
        return float(np.linalg.norm(p - q)) < 4.0
    if rel == "r:on":
        return float(np.linalg.norm(p - q)) < 2.5
    raise ValueError(rel)


def sample_scene(rng):
    colors = ["red", "red", "blue", "blue", "green", "green"]
    shapes = ["cube", "cube", "cylinder", "cylinder", "ball", "ball"]
    sizes = ["small", "large", "small", "large", "small", "large"]
    rng.shuffle(colors)
    rng.shuffle(shapes)
    rng.shuffle(sizes)
    objs = []
    for i in range(N_OBJ):
        # rejection-sample well-separated positions
        for _ in range(100):
            p = np.array([rng.uniform(1.0, 9.0), rng.uniform(1.0, 9.0)])
            if all(np.linalg.norm(p - o["pos"]) > 1.2 for o in objs):
                break
        objs.append({
            "id": i,
            "color": colors[i],
            "shape": shapes[i],
            "size": sizes[i],
            "pos": p,
        })
    landmarks = {}
    for name in ["shelf", "drawer", "tray"]:
        landmarks[f"o:{name}"] = np.array([rng.uniform(1.0, 9.0), rng.uniform(1.0, 9.0)])
    return {"objects": objs, "landmarks": landmarks}


def scene_valid_triples(scene):
    """Return dict (attr, rel) -> list of (ref, target_idx) unique resolutions."""
    out = defaultdict(list)
    objs = scene["objects"]
    for attr in ATTRS:
        matching = [o for o in objs if attr_holds(attr, o)]
        if len(matching) < 2:
            continue
        for rel in RELS:
            for ref in REFS:
                rp = scene["landmarks"][ref]
                cand = [o for o in matching if rel_holds(rel, o["pos"], rp)]
                if len(cand) == 1:
                    out[(attr, rel)].append((ref, cand[0]["id"]))
    return out


def sample_program(scene, valid, allowed_pairs, rng, unknown_attr=None):
    pool = []
    for pair in allowed_pairs:
        for ref, tgt in valid.get(pair, []):
            pool.append((pair[0], pair[1], ref, tgt))
    if not pool:
        return None
    attr, rel, ref, tgt = pool[rng.randrange(len(pool))]
    verb = VERBS[rng.randrange(len(VERBS))]
    n_mods = rng.randint(1, 2)
    mods = rng.sample(MODS, n_mods)
    atoms = [verb, attr, rel, ref] + mods
    if unknown_attr is not None:
        atoms[1] = unknown_attr
    return {
        "atoms": atoms,
        "verb": verb,
        "attr": attr,
        "rel": rel,
        "ref": ref,
        "mods": mods,
        "target": tgt,
    }


def sample_dataset(n, allowed_pairs, rng, unknown_attr=None, max_scenes=20000):
    data = []
    attempts = 0
    while len(data) < n and attempts < max_scenes:
        attempts += 1
        scene = sample_scene(rng)
        valid = scene_valid_triples(scene)
        if unknown_attr is not None:
            # Synthetic OOD atom: behave like a held-out symbol whose
            # geometric semantics is not in the training vocabulary.
            valid = scene_valid_triples(scene)
        prog = sample_program(scene, valid, allowed_pairs, rng,
                              unknown_attr=unknown_attr)
        if prog is None:
            continue
        data.append((scene, prog))
    return data


def object_features(scene, prog, obj):
    """phi(T, G, o) in R^13: [attr matches | relation matches]."""
    f = np.zeros(N_ATOM_FEATURES, dtype=np.float64)
    a = prog["attr"]
    if a in ATOM_INDEX and attr_holds(a, obj):
        f[ATOM_INDEX[a]] = 1.0
    r = prog["rel"]
    ref = prog["ref"]
    if r in ATOM_INDEX:
        rp = scene["landmarks"][ref]
        if rel_holds(r, obj["pos"], rp):
            f[ATOM_INDEX[r]] = 1.0
    return f


def feature_matrix(scene, prog):
    return np.stack([object_features(scene, prog, o)
                     for o in scene["objects"]], axis=0)  # (N_OBJ, F)


# ----------------------------- models -----------------------------
def softmax(x):
    x = x - np.max(x)
    e = np.exp(x)
    return e / (e.sum() + 1e-12)


class AdditiveGrounding:
    """Compositional model: one shared weight per atom, additive across atoms."""

    def __init__(self, dim=N_ATOM_FEATURES, lr=0.04, epochs=12, only_attr=False):
        self.w = np.zeros(dim)
        self.lr = lr
        self.epochs = epochs
        self.only_attr = only_attr

    def scores(self, phi):
        if self.only_attr:
            s = phi[:, :len(ATTRS)] @ self.w[:len(ATTRS)]
        else:
            s = phi @ self.w
        return s

    def fit(self, data):
        for _ in range(self.epochs):
            idx = np.arange(len(data))
            np.random.shuffle(idx)
            for k in idx:
                scene, prog = data[k]
                phi = feature_matrix(scene, prog)
                p = softmax(self.scores(phi))
                y = np.zeros(N_OBJ)
                y[prog["target"]] = 1.0
                grad = (p - y) @ phi  # per-sample grad
                if self.only_attr:
                    self.w[:len(ATTRS)] -= self.lr * grad[:len(ATTRS)]
                else:
                    self.w -= self.lr * grad
        return self

    def predict(self, scene, prog):
        phi = feature_matrix(scene, prog)
        return int(np.argmax(self.scores(phi)))


class FlatSignatureModel:
    """Flat model: each (attr, rel) pair has its own grounding weights.
    Cannot share atom semantics across unseen compositions."""

    def __init__(self, lr=0.2, epochs=8):
        self.W = {}
        self.lr = lr
        self.epochs = epochs

    def _pf(self, scene, prog):
        sig = (prog["attr"], prog["rel"])
        phi = feature_matrix(scene, prog)
        return sig, phi

    def scores(self, scene, prog):
        sig, phi = self._pf(scene, prog)
        if sig not in self.W:
            return np.zeros(N_OBJ)
        return phi @ self.W[sig]

    def fit(self, data):
        for _ in range(self.epochs):
            for scene, prog in data:
                sig, phi = self._pf(scene, prog)
                if sig not in self.W:
                    self.W[sig] = np.zeros(N_ATOM_FEATURES)
                p = softmax(phi @ self.W[sig])
                y = np.zeros(N_OBJ)
                y[prog["target"]] = 1.0
                grad = (p - y) @ phi
                self.W[sig] -= self.lr * grad
        return self

    def predict(self, scene, prog):
        return int(np.argmax(self.scores(scene, prog)))


# ----------------------------- explanation -----------------------------
def model_scores_subset(scene, prog, model, selected_atoms):
    """Scores when only evidence of selected instruction atoms is available."""
    phi = feature_matrix(scene, prog)
    keep = np.zeros(N_ATOM_FEATURES)
    for a in selected_atoms:
        if a in ATOM_INDEX:
            keep[ATOM_INDEX[a]] = 1.0
    if model.only_attr:
        keep[len(ATTRS):] = 0.0
    return (phi * keep) @ model.w


def greedy_certificate(scene, prog, model):
    """FEC: minimal sufficient explanation certificate over instruction atoms."""
    all_atoms = list(prog["atoms"])
    full_scores = model_scores_subset(scene, prog, model, all_atoms)
    target = int(np.argmax(full_scores))
    S = set(all_atoms)
    # remove atoms that are not needed, preferring irrelevant/modifier atoms
    order = sorted(S, key=lambda a: (a in ATOM_INDEX, a))
    for a in order:
        trial = S - {a}
        s = model_scores_subset(scene, prog, model, trial)
        if int(np.argmax(s)) == target:
            S = trial
    return sorted(S), target


def eval_explanations(data, model):
    suff_exig, comp_exig, size_exig = [], [], []
    suff_full, comp_full, size_full = [], [], []
    suff_top1, comp_top1, size_top1 = [], [], []
    suff_rand, comp_rand, size_rand = [], [], []

    for scene, prog in data:
        atoms = list(prog["atoms"])
        full_scores = model_scores_subset(scene, prog, model, atoms)
        p_full = softmax(full_scores)
        target = int(np.argmax(full_scores))

        def metrics(S):
            s = model_scores_subset(scene, prog, model, S)
            suff = float(int(np.argmax(s)) == target)
            p_comp = softmax(model_scores_subset(
                scene, prog, model, [a for a in atoms if a not in S]))
            comp = float(p_full[target] - p_comp[target])
            return suff, max(0.0, comp), len(S)

        # ExIG FEC
        S_cert, _ = greedy_certificate(scene, prog, model)
        su, co, sz = metrics(S_cert)
        suff_exig.append(su); comp_exig.append(co); size_exig.append(sz)

        # Full explanation (all atoms)
        su, co, sz = metrics(atoms)
        suff_full.append(su); comp_full.append(co); size_full.append(sz)

        # Attention top-1: pick atom with largest |weight|
        cand = [a for a in atoms if a in ATOM_INDEX]
        if cand:
            top = max(cand, key=lambda a: abs(model.w[ATOM_INDEX[a]]))
            S_top = [top]
        else:
            S_top = []
        su, co, sz = metrics(S_top)
        suff_top1.append(su); comp_top1.append(co); size_top1.append(sz)

        # Random subset of same size as FEC
        rng = random.Random(hash((scene["objects"][0]["pos"][0],
                                  prog["attr"], prog["rel"])) & 0xFFFF)
        S_rand = rng.sample(atoms, min(len(S_cert), len(atoms)))
        su, co, sz = metrics(S_rand)
        suff_rand.append(su); comp_rand.append(co); size_rand.append(sz)

    def avg(x):
        return float(np.mean(x))

    return {
        "ExIG-FEC": {"suff": avg(suff_exig), "comp": avg(comp_exig),
                     "size": avg(size_exig)},
        "Full": {"suff": avg(suff_full), "comp": avg(comp_full),
                 "size": avg(size_full)},
        "Attn-Top1": {"suff": avg(suff_top1), "comp": avg(comp_top1),
                      "size": avg(size_top1)},
        "Random": {"suff": avg(suff_rand), "comp": avg(comp_rand),
                   "size": avg(size_rand)},
    }


# ----------------------------- OOD detection -----------------------------
def ood_report(known_data, ood_data, model):
    def coverage_score(prog):
        unknown = [a for a in prog["atoms"] if a not in VOCAB_ATOMS]
        return len(unknown) / len(prog["atoms"])

    scores = [coverage_score(p) for _, p in known_data] + \
             [coverage_score(p) for _, p in ood_data]
    labels = [0] * len(known_data) + [1] * len(ood_data)
    # AUROC via pairwise comparison
    pos = [s for s, y in zip(scores, labels) if y == 1]
    neg = [s for s, y in zip(scores, labels) if y == 0]
    wins = sum(1.0 if p > n else 0.5 if p == n else 0.0
               for p in pos for n in neg)
    auroc = wins / (len(pos) * len(neg))
    tp = sum(1 for s in pos if s > 0)
    fp = sum(1 for s in neg if s > 0)
    precision = tp / max(tp + fp, 1)
    recall = tp / max(len(pos), 1)
    return {"auroc": float(auroc), "precision": float(precision),
            "recall": float(recall)}


def accuracy(data, model):
    return float(np.mean([model.predict(scene, prog) == prog["target"]
                          for scene, prog in data]))


def main():
    all_pairs = [(a, r) for a in ATTRS for r in RELS]  # 9*4 = 36
    # Held-out attribute-relation compositions (every atom still seen in train)
    heldout = {
        ("c:red", "r:left_of"),
        ("c:blue", "r:on"),
        ("c:green", "r:near"),
        ("s:cube", "r:near"),
        ("s:cylinder", "r:left_of"),
        ("s:ball", "r:on"),
        ("z:large", "r:right_of"),
        ("z:small", "r:near"),
    }
    train_pairs = [p for p in all_pairs if p not in heldout]
    test_pairs = sorted(heldout)

    rng = random.Random(SEED)
    train = sample_dataset(1200, train_pairs, rng)
    test_seen = sample_dataset(300, train_pairs, rng)
    test_unseen = sample_dataset(300, test_pairs, rng)
    ood = sample_dataset(150, train_pairs, rng, unknown_attr="c:purple")

    print(f"[data] train={len(train)} test_seen={len(test_seen)} "
          f"test_unseen={len(test_unseen)} ood={len(ood)}")

    flat = FlatSignatureModel().fit(train)
    attr_only = AdditiveGrounding(only_attr=True).fit(train)
    exig = AdditiveGrounding(only_attr=False).fit(train)

    results = {
        "flat_seen": accuracy(test_seen, flat),
        "flat_unseen": accuracy(test_unseen, flat),
        "attr_only_seen": accuracy(test_seen, attr_only),
        "attr_only_unseen": accuracy(test_unseen, attr_only),
        "exig_seen": accuracy(test_seen, exig),
        "exig_unseen": accuracy(test_unseen, exig),
    }
    print(json.dumps(results, indent=2))

    # per-atom learned weights sanity check
    print("[weights attr]", np.round(exig.w[:len(ATTRS)], 3))
    print("[weights rel ]", np.round(exig.w[len(ATTRS):], 3))

    expl = eval_explanations(test_unseen[:150], exig)
    print(json.dumps(expl, indent=2))

    ood_res = ood_report(test_seen, ood, exig)
    print(json.dumps(ood_res, indent=2))

    # selective prediction: abstain on unknown atoms
    sel_known = []
    for scene, prog in test_seen:
        if all(a in VOCAB_ATOMS for a in prog["atoms"]):
            sel_known.append(exig.predict(scene, prog) == prog["target"])
    print("selective known accuracy:", float(np.mean(sel_known)))


if __name__ == "__main__":
    main()
