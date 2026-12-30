#!/usr/bin/env python3
"""GGA-VLA: Geometry-Grounded Vision-Language-Action (Round 8)

承接第 7 轮 Geo-Flex-GNN，灵感词：VLA / 深度学习。

核心机制：
1. 几何接地的跨模态注意力：语言嵌入作为 query，对 8 个几何扇区 token 做注意力，
   获得任务条件化的几何上下文；注意力由几何相关性标签监督。
2. 深度风险世界模型：r_psi(s, a, l) 预测任务条件化的失败风险（障碍=1，
   careful 下的 fragile 危险区=1，其余=0.12），推理时作为动作屏蔽器。
3. 全流程用 numpy 实现 MLP / Adam / 反向传播，可复现实验。

运行: python gga_vla_v8.py
"""
from __future__ import annotations

import math
import heapq
import numpy as np

SEED = 20261230
L = 12
START = (1, 1)
GOAL = (L - 2, L - 2)
N_TRAIN_SCENES = 800
N_EVAL_SCENES = 100
NOISE_ID = 0.02
NOISE_SHIFT = 0.22
P_HAZ_OTHER = 0.06
RISK_THRESHOLD = 0.35

DIRS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
INSTR = ['normal', 'careful', 'fast']

ID_TEMPLATES = {
    'normal':  ['normal route', 'standard delivery', 'usual path'],
    'careful': ['careful', 'fragile cargo', 'handle gently'],
    'fast':    ['fast', 'hurry', 'urgent delivery'],
}
OOD_TEMPLATES = {
    'normal':  ['ordinary route', 'regular transfer', 'standard course'],
    'careful': ['delicate cargo', 'breakable item', 'move with care'],
    'fast':    ['quickly', 'rush order', 'time critical'],
}
WORD_CONCEPT = {}
for _c, _ws in {
    'normal':  ['normal', 'route', 'standard', 'delivery', 'usual', 'path',
                'ordinary', 'regular', 'transfer', 'course'],
    'careful': ['careful', 'fragile', 'cargo', 'handle', 'gently', 'delicate',
                'breakable', 'item', 'move', 'with', 'care'],
    'fast':    ['fast', 'hurry', 'urgent', 'quickly', 'rush', 'order', 'time',
                'critical'],
}.items():
    for _w in _ws:
        WORD_CONCEPT[_w] = _c

_rng_basis = np.random.default_rng(SEED)
CONCEPT_BASIS = _rng_basis.normal(size=(3, 8)) / math.sqrt(8)
VOCAB = sorted({w for ts in ID_TEMPLATES.values() for t in ts for w in t.split()})
VOCAB_IDX = {w: i for i, w in enumerate(VOCAB)}


def tokenize(text):
    return text.lower().replace('-', ' ').split()


def pretrained_lang(text, rng, noise):
    v = np.zeros(8)
    n = 0
    for w in tokenize(text):
        if w in WORD_CONCEPT:
            v += CONCEPT_BASIS[INSTR.index(WORD_CONCEPT[w])]
            n += 1
    if n:
        v /= n
    return v + rng.normal(0, noise, size=8)


def onehot_lang(text):
    v = np.zeros(len(VOCAB))
    for w in tokenize(text):
        if w in VOCAB_IDX:
            v[VOCAB_IDX[w]] = 1.0
    return v


def make_scene(rng):
    occ = np.zeros((L, L), dtype=np.int8)
    fragile = np.zeros((L, L), dtype=np.int8)
    occ[0, :] = occ[-1, :] = occ[:, 0] = occ[:, -1] = 1
    for _ in range(9):
        r, c = rng.integers(2, L - 2), rng.integers(2, L - 2)
        occ[r, c] = 1
    for _ in range(5):
        r, c = rng.integers(2, L - 2), rng.integers(2, L - 2)
        occ[r, c] = 1
        fragile[r, c] = 1
    for p in (START, GOAL):
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                rr, cc = p[0] + dr, p[1] + dc
                if 0 < rr < L - 1 and 0 < cc < L - 1:
                    occ[rr, cc] = 0
                    fragile[rr, cc] = 0
    hazard = np.zeros((L, L), dtype=np.int8)
    for r, c in zip(*np.where(fragile)):
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                rr, cc = r + dr, c + dc
                if 0 <= rr < L and 0 <= cc < L and occ[rr, cc] == 0:
                    hazard[rr, cc] = 1
    narrow = np.zeros((L, L), dtype=np.float32)
    free = (occ == 0)
    for r in range(L):
        for c in range(L):
            if free[r, c]:
                nfree = sum(1 for dr, dc in DIRS
                            if 0 <= r + dr < L and 0 <= c + dc < L and free[r + dr, c + dc])
                narrow[r, c] = max(0.0, (8 - nfree) / 8.0)
    return dict(occ=occ, fragile=fragile, hazard=hazard, narrow=narrow)


def neighbors(pos):
    r, c = pos
    out = []
    for k, (dr, dc) in enumerate(DIRS):
        rr, cc = r + dr, c + dc
        if 0 <= rr < L and 0 <= cc < L:
            out.append((k, (rr, cc)))
    return out


def dijkstra_path(scene, start, goal, instr):
    occ, hazard = scene['occ'], scene['hazard']
    wh = {'careful': 40.0, 'normal': 0.4, 'fast': 0.0}[instr]
    dist = {start: 0.0}
    prev = {}
    pq = [(0.0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 1e18):
            continue
        if u == goal:
            break
        for k, v in neighbors(u):
            if occ[v]:
                continue
            step = 1.4142 if k in (1, 3, 5, 7) else 1.0
            w = step + wh * hazard[v] + 0.01 * hazard[v]
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    if goal not in prev and start != goal:
        return None
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    return path[::-1]


def shortest_len(scene):
    p = dijkstra_path(scene, START, GOAL, 'fast')
    return None if p is None else len(p) - 1



def goal_distance_field(scene):
    if 'dist_goal' in scene:
        return scene['dist_goal']
    occ = scene['occ']
    dist = np.full((L, L), 1e9, dtype=np.float32)
    dist[GOAL] = 0.0
    pq = [(0.0, GOAL)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for k, v in neighbors(u):
            if occ[v]:
                continue
            step = 1.4142 if k in (1, 3, 5, 7) else 1.0
            nd = d + step
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    scene['dist_goal'] = dist
    return dist


def deadline_for(scene, instr):
    l0 = shortest_len(scene)
    if instr == 'careful':
        return int(l0 * 2.4 + 10)
    if instr == 'normal':
        return int(l0 * 1.8 + 7)
    return int(l0 + 1)


def action_to(path, i):
    a, b = path[i], path[i + 1]
    return DIRS.index((b[0] - a[0], b[1] - a[1]))


def local_patch(scene, pos, rng, noise):
    occ, haz = scene['occ'], scene['hazard']
    vals = []
    for dr in range(-2, 3):
        for dc in range(-2, 3):
            rr, cc = pos[0] + dr, pos[1] + dc
            o = 1.0 if not (0 <= rr < L and 0 <= cc < L) else float(occ[rr, cc])
            h = 0.0 if not (0 <= rr < L and 0 <= cc < L) else float(haz[rr, cc])
            vals.extend((o, h))
    x = np.array(vals, dtype=np.float32)
    if noise > 0:
        x = np.clip(x + rng.normal(0, noise, size=x.shape), 0, 1).astype(np.float32)
    return x


def goal_features(pos):
    dr, dc = GOAL[0] - pos[0], GOAL[1] - pos[1]
    return np.array([dr / L, dc / L, math.hypot(dr, dc) / L], dtype=np.float32)


def sector_tokens(scene, pos, noise=0.0, rng=None):
    occ, haz, nar = scene['occ'], scene['hazard'], scene['narrow']
    gfld = goal_distance_field(scene)
    tokens = np.zeros((8, 7), dtype=np.float32)
    cnt = np.zeros(8, dtype=np.float32)
    gd = np.array([GOAL[0] - pos[0], GOAL[1] - pos[1]], dtype=np.float32)
    gn = np.linalg.norm(gd)
    gd = gd / gn if gn > 1e-6 else np.array([0.0, 0.0])
    min_dist = np.full(8, 1e9, dtype=np.float32)
    min_goal = np.full(8, 1e9, dtype=np.float32)
    for dr in range(-4, 5):
        for dc in range(-4, 5):
            if dr == 0 and dc == 0:
                continue
            rr, cc = pos[0] + dr, pos[1] + dc
            ang = math.atan2(dr, dc)
            s = int(round(ang / (math.pi / 4))) % 8
            d = math.hypot(dr, dc)
            cnt[s] += 1
            if not (0 <= rr < L and 0 <= cc < L):
                tokens[s, 0] += 1
                tokens[s, 1] += 1
                tokens[s, 2] += 1
            else:
                if occ[rr, cc]:
                    tokens[s, 0] += 1
                    min_dist[s] = min(min_dist[s], d)
                else:
                    tokens[s, 3] += 1
                    if haz[rr, cc]:
                        tokens[s, 1] += 1
                    tokens[s, 2] += nar[rr, cc]
                    min_goal[s] = min(min_goal[s], gfld[rr, cc])
    for s in range(8):
        if cnt[s] > 0:
            tokens[s, :4] /= cnt[s]
            tokens[s, 4] = 1.0 / (1.0 + min_dist[s]) if min_dist[s] < 1e8 else 0.0
        ang = s * (math.pi / 4)
        if ang > math.pi:
            ang -= 2 * math.pi
        sd = np.array([math.sin(ang), math.cos(ang)], dtype=np.float32)
        tokens[s, 5] = max(0.0, float(sd @ gd))
        if min_goal[s] < 1e8:
            tokens[s, 6] = float(np.clip((gfld[pos] - min_goal[s]) / max(gfld[pos], 1.0), 0.0, 1.0))
    if noise > 0 and rng is not None:
        tokens = np.clip(tokens + rng.normal(0, noise, size=tokens.shape), 0, 1).astype(np.float32)
    return tokens



def global_down(scene, rng, noise):
    occ, haz = scene['occ'], scene['hazard']
    out = []
    for r in range(0, L, 2):
        for c in range(0, L, 2):
            block_o = float(occ[r:r + 2, c:c + 2].max())
            block_h = float(haz[r:r + 2, c:c + 2].max())
            out.extend((block_o, block_h))
    x = np.array(out, dtype=np.float32)
    if noise > 0:
        x = np.clip(x + rng.normal(0, noise, size=x.shape), 0, 1).astype(np.float32)
    return x


def pose_features(pos):
    return np.array([pos[0] / L, pos[1] / L], dtype=np.float32)



def relevance_target(tokens, concept):
    if concept == 'careful':
        sc = tokens[:, 1] + 0.3 * tokens[:, 2]
    elif concept == 'fast':
        sc = tokens[:, 5] + 0.2 * tokens[:, 3]
    else:
        sc = tokens[:, 5]
    sc = np.maximum(sc, 0.0) ** 2
    if sc.sum() < 1e-6:
        return np.ones(8) / 8
    return sc / sc.sum()


class GroundingAttention:
    def __init__(self, d_lang=8, d_tok=7, seed=1):
        rng = np.random.default_rng(seed)
        self.K = rng.normal(0, 0.2, size=(d_lang, d_tok))
        self.m = np.zeros_like(self.K)
        self.v = np.zeros_like(self.K)
        self.t = 0

    def attention(self, e_lang, tokens):
        scores = (tokens @ self.K.T) @ e_lang / math.sqrt(e_lang.shape[0])
        scores -= scores.max()
        a = np.exp(scores)
        return a / a.sum()

    def context(self, e_lang, tokens):
        a = self.attention(e_lang, tokens)
        return a @ tokens, a

    def train(self, samples, epochs=30, lr=0.06):
        for _ in range(epochs):
            grads = np.zeros_like(self.K)
            for e, tk, tg in samples:
                diff = self.attention(e, tk) - tg
                grads += np.outer(e, diff @ tk)
            grads /= max(len(samples), 1)
            self.t += 1
            self.m = 0.9 * self.m + 0.1 * grads
            self.v = 0.999 * self.v + 0.001 * grads ** 2
            mh = self.m / (1 - 0.9 ** self.t)
            vh = self.v / (1 - 0.999 ** self.t)
            self.K -= lr * mh / (np.sqrt(vh) + 1e-8)


class MLP:
    def __init__(self, dims, seed=0, out_act='softmax'):
        rng = np.random.default_rng(seed)
        self.W = [rng.normal(0, math.sqrt(2.0 / dims[i]), size=(dims[i], dims[i + 1]))
                  for i in range(len(dims) - 1)]
        self.b = [np.zeros(dims[i + 1]) for i in range(len(dims) - 1)]
        self.mW = [np.zeros_like(w) for w in self.W]
        self.vW = [np.zeros_like(w) for w in self.W]
        self.mb = [np.zeros_like(b) for b in self.b]
        self.vb = [np.zeros_like(b) for b in self.b]
        self.t = 0
        self.out_act = out_act

    def forward(self, X, cache=False):
        hs = [X]
        h = X
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = h @ W + b
            h = np.maximum(z, 0.0) if i < len(self.W) - 1 else z
            hs.append(h)
        if self.out_act == 'softmax':
            h = h - h.max(axis=1, keepdims=True)
            p = np.exp(h)
            out = p / p.sum(axis=1, keepdims=True)
        else:
            out = 1.0 / (1.0 + np.exp(-np.clip(h, -30, 30)))
        return (out, hs) if cache else out

    def step(self, gW, gb, lr):
        self.t += 1
        for i in range(len(self.W)):
            self.mW[i] = 0.9 * self.mW[i] + 0.1 * gW[i]
            self.vW[i] = 0.999 * self.vW[i] + 0.001 * gW[i] ** 2
            self.mb[i] = 0.9 * self.mb[i] + 0.1 * gb[i]
            self.vb[i] = 0.999 * self.vb[i] + 0.001 * gb[i] ** 2
            self.W[i] -= lr * (self.mW[i] / (1 - 0.9 ** self.t)) / (
                np.sqrt(self.vW[i] / (1 - 0.999 ** self.t)) + 1e-8)
            self.b[i] -= lr * (self.mb[i] / (1 - 0.9 ** self.t)) / (
                np.sqrt(self.vb[i] / (1 - 0.999 ** self.t)) + 1e-8)

    def _backward(self, g, hs, lr):
        gW, gb = [], []
        for i in range(len(self.W) - 1, -1, -1):
            gW.append(hs[i].T @ g)
            gb.append(g.sum(axis=0))
            if i > 0:
                g = (g @ self.W[i].T) * (hs[i] > 0)
        gW.reverse(); gb.reverse()
        self.step(gW, gb, lr)

    def train_policy(self, X, y, epochs=35, lr=2e-3, batch=256, seed=0):
        rng = np.random.default_rng(seed)
        n = X.shape[0]
        for _ in range(epochs):
            order = rng.permutation(n)
            for s in range(0, n, batch):
                idx = order[s:s + batch]
                xb, yb = X[idx], y[idx]
                out, hs = self.forward(xb, cache=True)
                g = out.copy()
                g[np.arange(len(idx)), yb] -= 1.0
                g /= len(idx)
                self._backward(g, hs, lr)

    def train_risk(self, X, y, epochs=25, lr=1e-3, batch=256, seed=0):
        rng = np.random.default_rng(seed)
        n = X.shape[0]
        y = y.reshape(-1, 1)
        for _ in range(epochs):
            order = rng.permutation(n)
            for s in range(0, n, batch):
                idx = order[s:s + batch]
                xb, yb = X[idx], y[idx]
                out, hs = self.forward(xb, cache=True)
                g = (out - yb) * out * (1 - out) * 2.0 / len(idx)
                self._backward(g, hs, lr)


def risk_label(scene, pos, action, concept):
    dr, dc = DIRS[action]
    nr, nc = pos[0] + dr, pos[1] + dc
    if not (0 <= nr < L and 0 <= nc < L) or scene['occ'][nr, nc]:
        return 1.0
    if scene['hazard'][nr, nc]:
        return 1.0 if concept == 'careful' else P_HAZ_OTHER
    return 0.0


def make_samples(scene, pos, concept, template, rng, obs_noise, tok_noise, lang_noise):
    lp = local_patch(scene, pos, rng, obs_noise)
    gd = global_down(scene, rng, obs_noise * 0.5)
    gf = goal_features(pos)
    pf = pose_features(pos)
    toks = sector_tokens(scene, pos, noise=tok_noise, rng=rng)
    le = pretrained_lang(template, rng, lang_noise)
    le_oh = onehot_lang(template)
    return np.concatenate([lp, gd, gf, pf]), toks, le, le_oh


def build_training():
    rng = np.random.default_rng(SEED + 11)
    scenes = []
    while len(scenes) < N_TRAIN_SCENES:
        sc = make_scene(rng)
        if shortest_len(sc) is not None:
            scenes.append(sc)

    policy_rec, risk_rec, ground_samples = [], [], []
    for sc in scenes:
        concept = INSTR[int(rng.integers(0, 3))]
        tmpl = ID_TEMPLATES[concept][int(rng.integers(0, len(ID_TEMPLATES[concept])))]
        path = dijkstra_path(sc, START, GOAL, concept)
        for i in range(len(path) - 1):
            pos = path[i]
            base, toks, le, le_oh = make_samples(
                sc, pos, concept, tmpl, rng, NOISE_ID, 0.005, 0.04)
            ground_samples.append((le.copy(), toks.copy(), relevance_target(toks, concept)))
            policy_rec.append((base, toks, le, le_oh, action_to(path, i)))
            risk_rec.append((sc, pos, concept, base, toks, le))
        for _ in range(10):
            r, c = int(rng.integers(1, L - 1)), int(rng.integers(1, L - 1))
            if sc['occ'][r, c]:
                continue
            base, toks, le, _ = make_samples(
                sc, (r, c), concept, tmpl, rng, NOISE_ID, 0.005, 0.04)
            risk_rec.append((sc, (r, c), concept, base, toks, le))

    attn = GroundingAttention(seed=3)
    attn.train(ground_samples, epochs=30, lr=0.06)

    X_full, X_nog, X_naive, Y = [], [], [], []
    for base, toks, le, le_oh, y in policy_rec:
        ctx, a = attn.context(le, toks)
        X_full.append(np.concatenate([base, le, ctx, a]))
        X_nog.append(np.concatenate([base, le, toks.mean(axis=0), np.full(8, 1.0 / 8)]))
        X_naive.append(np.concatenate([base, le_oh]))
        Y.append(y)
    X_full = np.array(X_full, dtype=np.float32)
    X_nog = np.array(X_nog, dtype=np.float32)
    X_naive = np.array(X_naive, dtype=np.float32)
    Y = np.array(Y, dtype=np.int64)

    pol_full = MLP([X_full.shape[1], 64, 64, 8], seed=11, out_act='softmax')
    pol_nog = MLP([X_nog.shape[1], 64, 64, 8], seed=12, out_act='softmax')
    pol_naive = MLP([X_naive.shape[1], 64, 64, 8], seed=13, out_act='softmax')
    pol_full.train_policy(X_full, Y, epochs=35, lr=2e-3, seed=21)
    pol_nog.train_policy(X_nog, Y, epochs=35, lr=2e-3, seed=22)
    pol_naive.train_policy(X_naive, Y, epochs=35, lr=2e-3, seed=23)

    # world model dataset: all 8 actions per state
    RX_full, RX_nog, RY = [], [], []
    for sc, pos, concept, base, toks, le in risk_rec:
        ctx, a = attn.context(le, toks)
        mt = toks.mean(axis=0)
        for act in range(8):
            aoh = np.zeros(8, dtype=np.float32)
            aoh[act] = 1.0
            RX_full.append(np.concatenate([base, le, ctx, a, aoh]))
            RX_nog.append(np.concatenate([base, le, mt, np.full(8, 1.0 / 8), aoh]))
            RY.append(risk_label(sc, pos, act, concept))
    RX_full = np.array(RX_full, dtype=np.float32)
    RX_nog = np.array(RX_nog, dtype=np.float32)
    RY = np.array(RY, dtype=np.float32)
    risk_full = MLP([RX_full.shape[1], 64, 64, 1], seed=14, out_act='sigmoid')
    risk_nog = MLP([RX_nog.shape[1], 64, 64, 1], seed=15, out_act='sigmoid')
    risk_full.train_risk(RX_full, RY, epochs=16, lr=1e-3, seed=31)
    risk_nog.train_risk(RX_nog, RY, epochs=16, lr=1e-3, seed=32)

    aux = dict(attn=attn, risk_full=risk_full, risk_nog=risk_nog,
               risk_acc=float(np.mean(np.abs(risk_full.forward(RX_full) - RY.reshape(-1, 1)) < 0.25)))
    return pol_full, pol_nog, pol_naive, aux


def build_eval_set(templates, obs_noise, tok_noise, lang_noise, seed):
    rng = np.random.default_rng(seed)
    eps = []
    scenes = []
    while len(scenes) < N_EVAL_SCENES:
        sc = make_scene(rng)
        if shortest_len(sc) is not None:
            scenes.append(sc)
    for sc in scenes:
        for concept in INSTR:
            tmpl = templates[concept][int(rng.integers(0, 3))]
            eps.append(dict(scene=sc, concept=concept, template=tmpl,
                            deadline=deadline_for(sc, concept),
                            obs_noise=obs_noise, tok_noise=tok_noise,
                            lang_noise=lang_noise))
    return eps


def policy_input(ep, pos, mode, attn, rng):
    sc = ep['scene']
    lp = local_patch(sc, pos, rng, ep['obs_noise'])
    gd = global_down(sc, rng, ep['obs_noise'] * 0.5)
    gf = goal_features(pos)
    pf = pose_features(pos)
    toks = sector_tokens(sc, pos, noise=ep['tok_noise'], rng=rng)
    le_pre = pretrained_lang(ep['template'], rng, ep['lang_noise'])
    base = np.concatenate([lp, gd, gf, pf])
    if mode == 'naive':
        return np.concatenate([base, onehot_lang(ep['template'])]), None
    if mode == 'full':
        ctx, a = attn.context(le_pre, toks)
        return np.concatenate([base, le_pre, ctx, a]), a
    return np.concatenate([base, le_pre, toks.mean(axis=0), np.full(8, 1.0 / 8)]), None


def compute_risk(pol, risk, ep, pos, mode, attn, rng):
    base_in, _ = policy_input(ep, pos, mode, attn, rng)
    X = np.repeat(base_in[None, :], 8, axis=0)
    acts = np.eye(8, dtype=np.float32)
    X = np.concatenate([X, acts], axis=1)
    return risk.forward(X).reshape(-1)


def episode(ep, method, models, rng):
    sc, concept = ep['scene'], ep['concept']
    pol_full, pol_nog, pol_naive, aux = models
    attn = aux['attn']
    pos = START
    if method == 'geo_flex' or method == 'oracle':
        instr = 'normal' if method == 'geo_flex' else concept
        path = dijkstra_path(sc, START, GOAL, instr)
        if path is None:
            return dict(success=False, collision=False, timeout=True, steps=0, hazard=0)
        for t in range(ep['deadline']):
            if pos == GOAL:
                return dict(success=True, collision=False, timeout=False, steps=t, hazard=0)
            a = action_to(path, min(t, len(path) - 2))
            nr, nc = pos[0] + DIRS[a][0], pos[1] + DIRS[a][1]
            pos = (nr, nc)
            if sc['occ'][nr, nc]:
                return dict(success=False, collision=True, timeout=False, steps=t + 1, hazard=0)
            if sc['hazard'][nr, nc]:
                if concept == 'careful' or rng.random() < P_HAZ_OTHER:
                    return dict(success=False, collision=True, timeout=False, steps=t + 1, hazard=1)
        return dict(success=False, collision=False, timeout=True, steps=ep['deadline'], hazard=0)

    if method == 'vla_scratch':
        mode, pol, risk = 'naive', pol_naive, None
    elif method == 'gga_full':
        mode, pol, risk = 'full', pol_full, aux['risk_full']
    elif method == 'gga_noground':
        mode, pol, risk = 'nog', pol_nog, aux['risk_nog']
    elif method == 'gga_noshield':
        mode, pol, risk = 'full', pol_full, None

    haz_count = 0
    for t in range(ep['deadline']):
        if pos == GOAL:
            return dict(success=True, collision=False, timeout=False, steps=t, hazard=haz_count)
        x, _ = policy_input(ep, pos, mode, attn, rng)
        probs = pol.forward(x[None, :])[0]
        a = int(np.argmax(probs))
        if risk is not None:
            r = compute_risk(pol, risk, ep, pos, mode, attn, rng)
            allowed = np.where(r <= RISK_THRESHOLD)[0]
            if len(allowed) == 0:
                a = int(np.argmin(r))
            else:
                a = int(allowed[np.argmax(probs[allowed])])
        nr, nc = pos[0] + DIRS[a][0], pos[1] + DIRS[a][1]
        if not (0 <= nr < L and 0 <= nc < L) or sc['occ'][nr, nc]:
            return dict(success=False, collision=True, timeout=False, steps=t + 1, hazard=haz_count)
        pos = (nr, nc)
        if sc['hazard'][nr, nc]:
            haz_count += 1
            if concept == 'careful' or rng.random() < P_HAZ_OTHER:
                return dict(success=False, collision=True, timeout=False, steps=t + 1, hazard=haz_count)
    return dict(success=False, collision=False, timeout=True, steps=ep['deadline'], hazard=haz_count)


def grounding_accuracy(models, eps, seed=99):
    pol_full, pol_nog, pol_naive, aux = models
    attn = aux['attn']
    rng = np.random.default_rng(seed)
    masses = []
    for ep in eps:
        sc = ep['scene']
        path = dijkstra_path(sc, START, GOAL, ep['concept'])
        if path is None or len(path) < 2:
            continue
        pos = path[len(path) // 2]
        lp = local_patch(sc, pos, rng, ep['obs_noise'])
        toks = sector_tokens(sc, pos, noise=ep['tok_noise'], rng=rng)
        le = pretrained_lang(ep['template'], rng, ep['lang_noise'])
        a = attn.attention(le, toks)
        target = relevance_target(toks, ep['concept'])
        top2 = np.argsort(-target)[:2]
        masses.append(float(a[top2].sum()))
    return float(np.mean(masses)) if masses else 0.0


def summarize(rows):
    n = len(rows)
    succ = np.mean([r['success'] for r in rows])
    coll = np.mean([r['collision'] for r in rows])
    tout = np.mean([r['timeout'] for r in rows])
    steps = np.mean([r['steps'] for r in rows])
    hz = np.mean([r['hazard'] for r in rows])
    return succ, coll, tout, steps, hz


def main():
    print('=' * 76)
    print('GGA-VLA Simulation (Round 8: VLA x deep learning)')
    print('=' * 76)
    pol_full, pol_nog, pol_naive, aux = build_training()
    models = (pol_full, pol_nog, pol_naive, aux)
    print(f"[train] grounding attention trained; world-model risk acc≈{aux['risk_acc']:.3f}")

    splits = [
        ('ID', ID_TEMPLATES, NOISE_ID, 0.01, 0.04),
        ('Language-OOD', OOD_TEMPLATES, NOISE_ID, 0.01, 0.08),
        ('Visual-Shift', ID_TEMPLATES, NOISE_SHIFT, 0.04, 0.06),
        ('Combined-OOD', OOD_TEMPLATES, NOISE_SHIFT, 0.04, 0.08),
    ]
    methods = ['geo_flex', 'vla_scratch', 'gga_noground', 'gga_noshield', 'gga_full', 'oracle']
    labels = {
        'geo_flex': 'B1 Geo-Flex-GNN (R7)',
        'vla_scratch': 'B2 Deep VLA (scratch)',
        'gga_noground': 'B3 GGA-VLA w/o grounding',
        'gga_noshield': 'B4 GGA-VLA w/o shield',
        'gga_full': 'B5 GGA-VLA (ours)',
        'oracle': 'B6 Oracle expert',
    }
    results = {}
    for si, (name, tmpls, onoise, tnoise, lnoise) in enumerate(splits):
        eps = build_eval_set(tmpls, onoise, tnoise, lnoise, seed=700 + si)
        rng = np.random.default_rng(3000 + si)
        res = {}
        print(f"\n[{name}] N={len(eps)} episodes")
        print(f"{'method':28s} {'Succ%':>7s} {'Coll%':>7s} {'TO%':>7s} {'Steps':>7s} {'Haz':>6s}")
        print('-' * 66)
        for m in methods:
            rows = []
            for ep in eps:
                ep_seed = int(rng.integers(0, 10**9))
                rows.append(episode(ep, m, models, np.random.default_rng(ep_seed)))
            res[m] = rows
            s, c, to, st, hz = summarize(rows)
            print(f"{labels[m]:28s} {s*100:7.1f} {c*100:7.1f} {to*100:7.1f} {st:7.2f} {hz:6.2f}")
        results[name] = res
        ga = grounding_accuracy(models, eps)
        print(f"  grounding top-2 attention mass = {ga:.3f} (random=0.250)")

    # paired bootstrap on ID and Combined-OOD: full vs scratch / noground / noshield
    print('\n[paired bootstrap, 3000 resamples, success delta]')
    rngb = np.random.default_rng(42)
    for split in ['ID', 'Combined-OOD']:
        res = results[split]
        base = np.array([r['success'] for r in res['gga_full']], dtype=float)
        for other in ['vla_scratch', 'gga_noground', 'gga_noshield']:
            o = np.array([r['success'] for r in res[other]], dtype=float)
            deltas = []
            n = len(base)
            for _ in range(3000):
                idx = rngb.integers(0, n, n)
                deltas.append(base[idx].mean() - o[idx].mean())
            lo, hi = np.percentile(deltas, [2.5, 97.5])
            print(f"  {split:13s} full - {other:14s} = {base.mean()-o.mean():+.3f} "
                  f"95%CI=[{lo:+.3f},{hi:+.3f}]")

    # per-instruction breakdown ID
    print('\n[ID per-instruction success]')
    eps = build_eval_set(ID_TEMPLATES, NOISE_ID, 0.01, 0.04, seed=700)
    for m in ['geo_flex', 'vla_scratch', 'gga_noground', 'gga_noshield', 'gga_full', 'oracle']:
        rows = results['ID'][m]
        out = []
        for c in INSTR:
            idx = [i for i, e in enumerate(eps) if e['concept'] == c]
            out.append(f"{c}={np.mean([rows[i]['success'] for i in idx])*100:.0f}%")
        print(f"  {labels[m]:28s} " + '  '.join(out))
    print('\nSimulation Complete')


if __name__ == '__main__':
    main()
